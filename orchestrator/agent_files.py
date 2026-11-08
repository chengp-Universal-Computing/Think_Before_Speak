"""Safe access to files a sandboxed agent can write (Cycle 05.1, the P02 redesign).

The runner runs unsandboxed. It reads ``orchestrator/state/{commit_message.txt,handoff.md,
handoff.json,REQUEST_FINISH}``, reads and rewrites the cycle report, and commits whatever the
session left in the tree. An agent can make any of these paths a symbolic link, a hard link, a
directory, a FIFO or a very large file. With plain ``read_text``/``write_text`` the runner then read
a file the sandbox denies the agent (into a pushed commit title, the next prompt or the pushed
report), wrote through a link outside the repository, blocked on a FIFO, or crashed on a directory
(the P02 review, ``research/review/c05/p02/REVIEW.md``).

Rules this module enforces:

- **No links on the path.** Every directory on the way is opened with ``O_NOFOLLOW|O_DIRECTORY``
  relative to the one before (``dir_fd``), and the final name with ``O_NOFOLLOW``, so a symbolic
  link anywhere on the path is refused. Because each step uses the descriptor of the previous one,
  swapping a component for a link after it was checked has no effect (no check-then-use race).
- **Only a regular file with one link, within a size bound, is read.** The final open uses
  ``O_NONBLOCK``, so a FIFO cannot block it; ``fstat`` on the open descriptor then refuses anything
  that is not a regular file, any file with ``st_nlink != 1`` (a hard link can name a file outside
  the agent's reach) and any file above the bound. The read itself stops at the bound.
- **Writes never go through a link.** A new file is written beside the target under a fresh name
  (``O_CREAT|O_EXCL|O_NOFOLLOW``), synced, and renamed over the target with ``os.replace``, which
  replaces a link or a hard link's directory entry without touching the file it named. A directory
  in the target's place is refused and the temporary file removed.
- **Never an exception for the caller.** Every refusal or ``OSError`` comes back as a short problem
  text; the runner records it as an ``agent_file_refused`` event and carries on.

Paths are relative to a root the runner chose (the repository); absolute paths, ``..`` and empty
names are refused.
"""

from __future__ import annotations

import os
import stat
from pathlib import Path

DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | getattr(os, "O_CLOEXEC", 0)
READ_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOCTTY", 0)
WRITE_FLAGS = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | getattr(os, "O_CLOEXEC", 0)


class _Refused(Exception):
    pass


def _parts(rel: str) -> list[str]:
    if not rel or rel.startswith("/") or "\0" in rel:
        raise _Refused(f"not a relative path: {rel!r}")
    parts = [p for p in rel.split("/") if p not in ("", ".")]
    if not parts or any(p == ".." for p in parts):
        raise _Refused(f"path leaves the repository: {rel!r}")
    return parts


def _kind(mode: int) -> str:
    for test, name in ((stat.S_ISDIR, "a directory"), (stat.S_ISLNK, "a symbolic link"), (stat.S_ISFIFO, "a FIFO"),
                       (stat.S_ISSOCK, "a socket"), (stat.S_ISCHR, "a character device"), (stat.S_ISBLK, "a block device")):
        if test(mode):
            return name
    return "not a regular file"


def _link_error(e: OSError, what: str) -> _Refused:
    import errno
    if e.errno in (errno.ELOOP, errno.EMLINK):
        return _Refused(f"{what} is a symbolic link")
    if e.errno == errno.ENOTDIR:
        return _Refused(f"{what} is a symbolic link or not a directory")
    return _Refused(f"{what}: {e.strerror or e}")


def _open_parent(root: Path, parts: list[str], create: bool = False) -> int:
    """A descriptor of the directory that holds ``parts[-1]``. FileNotFoundError if it is missing."""
    fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | getattr(os, "O_CLOEXEC", 0))
    try:
        for i, name in enumerate(parts[:-1]):
            what = "/".join(parts[:i + 1])
            try:
                nxt = os.open(name, DIR_FLAGS, dir_fd=fd)
            except FileNotFoundError:
                if not create:
                    raise
                os.mkdir(name, 0o755, dir_fd=fd)
                nxt = os.open(name, DIR_FLAGS, dir_fd=fd)
            except OSError as e:
                raise _link_error(e, what) from None
            os.close(fd)
            fd = nxt
        return fd
    except BaseException:
        os.close(fd)
        raise


def read_text(root: Path | str, rel: str, max_bytes: int) -> tuple[str | None, str | None]:
    """``(text, None)`` for a safe regular file; ``(None, None)`` if absent; ``(None, problem)`` if refused."""
    try:
        parts = _parts(rel)
        try:
            dfd = _open_parent(Path(root), parts)
        except FileNotFoundError:
            return None, None
        try:
            try:
                fd = os.open(parts[-1], READ_FLAGS, dir_fd=dfd)
            except FileNotFoundError:
                return None, None
            except OSError as e:
                raise _link_error(e, rel) from None
            try:
                st = os.fstat(fd)
                if not stat.S_ISREG(st.st_mode):
                    raise _Refused(f"{rel} is not a regular file ({_kind(st.st_mode)})")
                if st.st_nlink != 1:
                    raise _Refused(f"{rel} has {st.st_nlink} hard links")
                if st.st_size > max_bytes:
                    raise _Refused(f"{rel} is too large ({st.st_size} bytes; the bound is {max_bytes})")
                chunks, got = [], 0
                while got <= max_bytes:
                    b = os.read(fd, min(1 << 16, max_bytes + 1 - got))
                    if not b:
                        break
                    chunks.append(b)
                    got += len(b)
                if got > max_bytes:
                    raise _Refused(f"{rel} is too large (it grew past {max_bytes} bytes while being read)")
                return b"".join(chunks).decode("utf-8", errors="replace"), None
            finally:
                os.close(fd)
        finally:
            os.close(dfd)
    except _Refused as e:
        return None, str(e)
    except OSError as e:
        return None, f"{rel}: {e.strerror or e}"


def present(root: Path | str, rel: str) -> bool:
    """Whether anything at all (a file, a link, a directory, a FIFO) is at ``rel``; follows no link."""
    try:
        return os.path.lexists(Path(root) / "/".join(_parts(rel)))
    except _Refused:
        return False


def remove(root: Path | str, rel: str) -> str | None:
    """Remove ``rel`` (a link itself, never its target). A directory is left in place. None on success or if absent."""
    try:
        parts = _parts(rel)
        try:
            dfd = _open_parent(Path(root), parts)
        except FileNotFoundError:
            return None
        try:
            try:
                st = os.stat(parts[-1], dir_fd=dfd, follow_symlinks=False)
            except FileNotFoundError:
                return None
            if stat.S_ISDIR(st.st_mode):
                return f"{rel} is a directory; left in place"
            os.unlink(parts[-1], dir_fd=dfd)
            return None
        finally:
            os.close(dfd)
    except _Refused as e:
        return str(e)
    except OSError as e:
        return f"{rel}: {e.strerror or e}"


def write_text(root: Path | str, rel: str, text: str) -> str | None:
    """Write ``text`` to ``rel`` atomically without following any link. None on success, else the problem."""
    tmp = None
    dfd = None
    try:
        parts = _parts(rel)
        dfd = _open_parent(Path(root), parts, create=True)
        try:
            st = os.stat(parts[-1], dir_fd=dfd, follow_symlinks=False)
            if stat.S_ISDIR(st.st_mode):
                return f"{rel} is a directory; not written"
        except FileNotFoundError:
            pass
        tmp = f".{parts[-1]}.tbs-{os.getpid()}-{os.urandom(4).hex()}.tmp"
        fd = os.open(tmp, WRITE_FLAGS, 0o644, dir_fd=dfd)
        try:
            data = text.encode("utf-8")
            view = memoryview(data)
            while view:
                view = view[os.write(fd, view):]
            os.fsync(fd)
        finally:
            os.close(fd)
        os.replace(tmp, parts[-1], src_dir_fd=dfd, dst_dir_fd=dfd)
        tmp = None
        return None
    except _Refused as e:
        return str(e)
    except OSError as e:
        return f"{rel}: {e.strerror or e}"
    finally:
        if tmp is not None and dfd is not None:
            try:
                os.unlink(tmp, dir_fd=dfd)
            except OSError:
                pass
        if dfd is not None:
            os.close(dfd)


def commit_problems(root: Path | str, rels: list[str]) -> dict[str, str]:
    """Changed paths the runner must not commit: regular files with more than one hard link.

    ``git add`` reads a hard link's content, which may belong to a file the sandbox denies the agent.
    A symbolic link is committed as its link text (git never follows it), so it is not listed here.
    """
    out: dict[str, str] = {}
    for rel in rels:
        try:
            st = os.lstat(Path(root) / rel)
        except OSError:
            continue
        if stat.S_ISREG(st.st_mode) and st.st_nlink != 1:
            out[rel] = f"{rel} has {st.st_nlink} hard links; not committed"
    return out
