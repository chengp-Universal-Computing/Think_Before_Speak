"""Run candidate code (agent-written tests and ``tbs/``) without the runner's privileges (Cycle 05.1, G08 F2).

The ``unit_tests`` and benchmark gates must execute code the session wrote. Before Cycle 05.1 they did
so in a plain subprocess of the unsandboxed runner, with its network, git credentials and write access
(``research/review/c05/sandbox/REVIEW.md`` F2). Now each such run gets:

- **a disposable copy** of the tree under a fresh private directory: every tracked or untracked,
  non-ignored file that is a regular file with exactly one link (a hard link could name a file the
  agent's sandbox denies), and symbolic links as links. ``__pycache__`` folders and ``.pyc`` files are
  never copied. At most ``MAX_FILE_BYTES`` per file (larger ones are left out and listed) and
  ``MAX_TOTAL_BYTES`` and ``MAX_FILES`` in all (beyond them the gate fails closed). The copy's ``.git`` is
  a gitdir file that points at the repository's git directory, which the sandbox lets it read but not
  write. That directory is the one the caller names (the runner names its repository's), or a real
  ``.git`` directory inside the tree being copied; a ``.git`` file or link in the tree is never
  followed, so the tree cannot choose what the sandbox may read (review g08 round 2, R2-B);
- **a macOS Seatbelt profile** (``/usr/bin/sandbox-exec``): no network at all except local unix
  sockets; writes only inside the private directory (the copy, a private ``HOME`` and ``TMPDIR``);
  no reads under the real home directory except the private directory itself (in a real run it lies
  in the runner's trusted directory, under the home directory) and that git directory (and the
  metadata of its parent folders, which git needs to resolve it); no Mach service lookups at all, so neither the
  Keychain (``com.apple.SecurityServer``) nor launchd, LaunchServices or any other system service can
  be asked to act outside the sandbox; and no signals to processes outside it (before Cycle 05.1's
  review, ``(allow default)`` let sandboxed code signal the runner itself);
- **a clean environment**: a minimal ``PATH``, the private ``HOME`` and ``TMPDIR``, no ``PYTHON*``
  variables from the runner, ``-B``/``PYTHONDONTWRITEBYTECODE`` and an empty
  ``PYTHONPYCACHEPREFIX``, so no ``.pyc`` is read from or written to any ``__pycache__`` (F3).

Without ``sandbox-exec`` (another OS) the gate fails closed: ``SandboxUnavailable``. The one exception is
a process that already runs inside this sandbox (``TBS_GATE_SANDBOXED=1``, set for every sandboxed child),
where Seatbelt cannot be applied a second time: there the copy's code runs under the outer sandbox, which
already confines it (the pinned ``tests/test_gates.py`` calls the benchmark gate from inside the suite).
"""

from __future__ import annotations

import os
import shutil
import stat
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

SANDBOX_EXEC = "/usr/bin/sandbox-exec"
KEYCHAIN_SERVICES = ("com.apple.SecurityServer", "com.apple.securityd", "com.apple.security.agent",
                     "com.apple.secd", "com.apple.trustd.agent")


class SandboxUnavailable(RuntimeError):
    pass


class CopyRefused(RuntimeError):
    """The working tree is too large to copy for gating (review g08 F-INFO-2); the gate fails closed."""


MAX_FILE_BYTES = 64 * 1024 * 1024        # a larger file is not copied (and the copy notes it)
MAX_TOTAL_BYTES = 2 * 1024 * 1024 * 1024  # a larger tree is refused
MAX_FILES = 100_000


_AVAILABLE: bool | None = None


def available() -> bool:
    """Whether a sandbox can be applied here (not, for example, from inside another sandbox)."""
    global _AVAILABLE
    if _AVAILABLE is None:
        _AVAILABLE = False
        if sys.platform == "darwin" and os.path.exists(SANDBOX_EXEC):
            try:
                cp = subprocess.run([SANDBOX_EXEC, "-p", "(version 1)(allow default)", "/usr/bin/true"],
                                    capture_output=True, timeout=30)
                _AVAILABLE = cp.returncode == 0
            except (OSError, subprocess.TimeoutExpired):
                _AVAILABLE = False
    return _AVAILABLE


def _q(path: str | Path) -> str:
    s = str(path)
    if '"' in s or "\\" in s or "\n" in s:
        raise ValueError(f"path not allowed in a sandbox profile: {s!r}")
    return f'"{s}"'


def profile(private: Path, home: Path, readable: list[Path]) -> str:
    """The Seatbelt profile (SBPL). The last matching rule wins, so the allows follow the denies."""
    lines = [
        "(version 1)",
        "(allow default)",
        "(deny network*)",
        "(allow network* (remote unix-socket))",
        "(deny file-write*)",
        f"(allow file-write* (subpath {_q(private)}) (literal \"/dev/null\") (literal \"/dev/zero\")"
        " (regex #\"^/dev/fd/\") (regex #\"^/dev/tty\") (literal \"/dev/dtracehelper\"))",
        f"(deny file-read* (subpath {_q(home)}))",
    ]
    if readable:
        lines.append("(allow file-read* " + " ".join(f"(subpath {_q(p)})" for p in readable) + ")")
        # git resolves its directory's real path, which needs the metadata (never the contents) of its parents
        parents = sorted({str(a) for p in readable for a in Path(p).parents if str(a).startswith(str(home))})
        if parents:
            lines.append("(allow file-read-metadata " + " ".join(f"(literal {_q(a)})" for a in parents) + ")")
    lines += ["(deny mach-lookup)",          # every service, the Keychain's included (KEYCHAIN_SERVICES)
              "(deny signal)",
              "(allow signal (target same-sandbox))"]
    return "\n".join(lines) + "\n"


def _listed(repo: Path, gitdir: Path | None = None) -> list[str]:
    """Tracked and untracked, non-ignored files of ``repo`` (with ``gitdir``); every file without one."""
    if gitdir is not None:
        cp = subprocess.run(["git", f"--git-dir={gitdir}", f"--work-tree={repo}", "ls-files", "-z", "--cached",
                             "--others", "--exclude-standard"], cwd=repo, capture_output=True, check=True)
        return sorted({p for p in cp.stdout.decode("utf-8", "surrogateescape").split("\0") if p})
    out = []
    for d, dirs, files in os.walk(repo):
        dirs[:] = [x for x in dirs if x not in (".git", "__pycache__")]
        out += [os.path.relpath(os.path.join(d, f), repo) for f in files]
    return sorted(out)


def copy_tree(repo: Path, dest: Path, gitdir: Path | None = None) -> list[str]:
    """Copy the working tree's files into ``dest`` (see the module docstring). Returns what was skipped.
    Raises CopyRefused past ``MAX_FILES`` files or ``MAX_TOTAL_BYTES`` bytes."""
    skipped = []
    total = 0
    listed = _listed(repo, gitdir)
    if len(listed) > MAX_FILES:
        raise CopyRefused(f"the working tree lists {len(listed)} files; the gates copy at most {MAX_FILES}")
    for rel in listed:
        parts = rel.split("/")
        if "__pycache__" in parts or rel.endswith((".pyc", ".pyo")) or ".git" in parts:
            continue
        src = repo / rel
        try:
            st = os.lstat(src)
        except OSError:
            continue  # deleted in the working tree
        out = dest / rel
        if stat.S_ISLNK(st.st_mode):
            out.parent.mkdir(parents=True, exist_ok=True)
            os.symlink(os.readlink(src), out)
            continue
        if not stat.S_ISREG(st.st_mode):
            skipped.append(f"{rel}: not a regular file")
            continue
        if st.st_nlink != 1:
            skipped.append(f"{rel}: {st.st_nlink} hard links")
            continue
        if st.st_size > MAX_FILE_BYTES:
            skipped.append(f"{rel}: {st.st_size} bytes, over the {MAX_FILE_BYTES}-byte bound")
            continue
        total += st.st_size
        if total > MAX_TOTAL_BYTES:
            raise CopyRefused(f"the working tree is over {MAX_TOTAL_BYTES} bytes; the gates refuse to copy it")
        try:
            fd = os.open(src, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        except OSError as e:
            skipped.append(f"{rel}: {e.strerror}")
            continue
        try:
            st2 = os.fstat(fd)
            if not stat.S_ISREG(st2.st_mode) or st2.st_nlink != 1 or (st2.st_ino, st2.st_dev) != (st.st_ino, st.st_dev):
                skipped.append(f"{rel}: changed while being copied")
                continue
            out.parent.mkdir(parents=True, exist_ok=True)
            with os.fdopen(os.dup(fd), "rb") as fin, open(out, "wb") as fout:
                shutil.copyfileobj(fin, fout, length=1 << 20)
                if fout.tell() > MAX_FILE_BYTES:  # it grew after the stat
                    raise CopyRefused(f"{rel} grew past {MAX_FILE_BYTES} bytes while being copied")
            os.chmod(out, stat.S_IMODE(st.st_mode) | stat.S_IRUSR | stat.S_IWUSR)
        finally:
            os.close(fd)
    return skipped


@dataclass
class Workspace:
    root: Path        # the private directory (all the sandboxed run may write)
    tree: Path        # the disposable copy (the run's working directory)
    home: Path
    tmp: Path
    pycache: Path
    profile_path: Path
    skipped: list[str]
    nested: bool = False   # already inside the gates' sandbox: run under the outer one

    def run(self, argv: list[str], timeout: float, stdin: str | None = None,
            pass_fds: tuple[int, ...] = ()) -> subprocess.CompletedProcess:
        env = {
            "PATH": os.pathsep.join(dict.fromkeys([str(Path(sys.executable).parent), "/usr/bin", "/bin", "/usr/sbin", "/sbin"])),
            "HOME": str(self.home), "TMPDIR": str(self.tmp) + "/", "LANG": "en_US.UTF-8", "LC_ALL": "en_US.UTF-8",
            "PYTHONDONTWRITEBYTECODE": "1", "PYTHONPYCACHEPREFIX": str(self.pycache), "PYTHONNOUSERSITE": "1",
            "PYTHONHASHSEED": "0", "GIT_CONFIG_NOSYSTEM": "1", "GIT_TERMINAL_PROMPT": "0", "TBS_GATE_SANDBOXED": "1",
        }
        cmd = list(argv) if self.nested else [SANDBOX_EXEC, "-f", str(self.profile_path), *argv]
        return subprocess.run(cmd, cwd=self.tree, env=env, input=stdin, capture_output=True, text=True, timeout=timeout,
                              pass_fds=pass_fds)

    def close(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)

    def __enter__(self) -> "Workspace":
        return self

    def __exit__(self, *exc) -> None:
        self.close()


def _own_gitdir(repo: Path) -> Path | None:
    """A real ``.git`` directory inside ``repo`` (not a file, not a link), or None."""
    g = repo / ".git"
    return g if g.is_dir() and not g.is_symlink() else None


def workspace(repo: Path, gitdir: Path | None = None) -> Workspace:
    """A fresh disposable copy of ``repo`` and the profile that confines code run in it. ``gitdir`` is the git
    directory the copy may read (default: ``repo``'s own real ``.git`` directory, if it has one)."""
    nested = False
    if not available():
        if os.environ.get("TBS_GATE_SANDBOXED") != "1":
            raise SandboxUnavailable("sandbox-exec is not available; candidate code is not run unsandboxed")
        nested = True  # already confined by the gates' sandbox (see the module docstring)
    repo = Path(os.path.realpath(repo))
    root = Path(os.path.realpath(tempfile.mkdtemp(prefix="tbs-gate-")))
    try:
        tree, home, tmp, pycache = root / "tree", root / "home", root / "tmp", root / "pycache"
        for d in (tree, home, tmp, pycache):
            d.mkdir()
        gitdir = Path(os.path.realpath(gitdir)) if gitdir is not None else _own_gitdir(repo)
        if gitdir is not None and not gitdir.is_dir():
            gitdir = None
        skipped = copy_tree(repo, tree, gitdir)
        readable = [root]  # the private directory may itself be under the home directory (the runner's trusted dir)
        if gitdir is not None:
            gitdir = Path(os.path.realpath(gitdir))
            (tree / ".git").write_text(f"gitdir: {gitdir}\n")
            readable.append(gitdir)
        real_home = Path(os.path.realpath(os.path.expanduser("~")))
        prof = root / "profile.sb"
        prof.write_text(profile(root, real_home, readable))
        return Workspace(root, tree, home, tmp, pycache, prof, skipped, nested)
    except BaseException:
        shutil.rmtree(root, ignore_errors=True)
        raise
