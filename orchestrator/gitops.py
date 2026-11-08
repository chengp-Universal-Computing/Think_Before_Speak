"""Git operations for continuous delivery.

Rules this module enforces:
* never force-push, never rewrite history, never delete branches;
* tags are created only if absent locally and on the remote, and never moved; a tag that exists
  only locally at the expected commit is pushed (runner defect R2, Cycle 05);
* a push is only reported as done after the remote ref is read back and
  matches the local commit;
* (Cycle 05.1) files are staged through ``stage``: a regular file's bytes are read through one
  descriptor opened without following a link, and only if the file has a single link, so no
  check-then-``git add`` window lets a hard link or a swapped file into a commit. The runner gates
  an export of the staged tree and commits exactly that tree (``write_tree``, ``export_tree``,
  ``commit_tree_as_head``). Agents cannot write ``.git``, so the index cannot change under it.
"""

from __future__ import annotations

import fnmatch
import io
import os
import stat
import subprocess
import tarfile
from dataclasses import dataclass
from pathlib import Path


class GitError(RuntimeError):
    pass


@dataclass
class PushResult:
    ok: bool
    local_sha: str
    remote_sha: str | None
    attempts: int
    error: str = ""


class Git:
    def __init__(self, repo: Path, remote: str = "origin", sleep=None):
        self.repo = Path(repo)
        self.remote = remote
        self._sleep = sleep or (lambda s: None)

    def run(self, *args: str, check: bool = True, timeout: int = 120) -> subprocess.CompletedProcess:
        if args and args[0] == "push" and any(
                a in ("--force", "-f", "--force-with-lease", "--mirror", "--delete", "-d", "--prune")
                or a.startswith(("+", ":", "--force")) for a in args[1:]):
            raise GitError("force push, deleting refspecs and pruning are forbidden")
        cp = subprocess.run(["git", *args], cwd=self.repo, capture_output=True, text=True, timeout=timeout)
        if check and cp.returncode != 0:
            raise GitError(f"git {' '.join(args)} failed: {cp.stderr.strip() or cp.stdout.strip()}")
        return cp

    # ---- inspection ----------------------------------------------------
    def head(self) -> str:
        return self.run("rev-parse", "HEAD").stdout.strip()

    def branch(self) -> str:
        return self.run("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()

    def is_dirty(self) -> bool:
        return bool(self.run("status", "--porcelain").stdout.strip())

    def changed_files(self) -> list[str]:
        """Every changed, deleted or untracked (non-ignored) path, exactly as named on disk.

        Parsed from ``git status --porcelain -z``: NUL-separated and never quoted or escaped, so a name with
        non-ASCII letters, a tab, a newline, a quote, a backslash or `` -> `` is returned as it is (the line
        format quoted such names, and they were silently left out of commits: review p02 round 2, F-B1). A
        rename lists both the new and the old path. Names that are not valid UTF-8 round-trip through
        ``os.fsdecode``/``os.fsencode``."""
        raw = self._git_bytes("status", "--porcelain", "-z", "-uall")
        fields = raw.split(b"\0")
        files: list[str] = []
        i = 0
        while i < len(fields):
            entry = fields[i]
            i += 1
            if len(entry) < 4:
                continue
            status, path = entry[:2], entry[3:]
            files.append(os.fsdecode(path))
            if status[:1] in (b"R", b"C") and i < len(fields):  # the next field is the original path
                files.append(os.fsdecode(fields[i]))
                i += 1
        return list(dict.fromkeys(files))

    def remote_sha(self, ref: str) -> str | None:
        cp = self.run("ls-remote", self.remote, ref, check=False, timeout=60)
        if cp.returncode != 0:
            return None
        for line in cp.stdout.splitlines():
            sha, name = line.split("\t", 1)
            if name in (ref, f"refs/heads/{ref}", f"refs/tags/{ref}"):
                return sha
        return None

    # ---- branch --------------------------------------------------------
    def ensure_branch(self, name: str) -> None:
        if self.branch() == name:
            return
        exists = self.run("rev-parse", "--verify", "--quiet", f"refs/heads/{name}", check=False).returncode == 0
        if exists:
            self.run("checkout", name)
        else:
            self.run("checkout", "-b", name)

    def branch_exists(self, name: str) -> bool:
        return self.run("rev-parse", "--verify", "--quiet", f"refs/heads/{name}", check=False).returncode == 0

    def unique_branch(self, base: str) -> str:
        name, i = base, 2
        while self.branch_exists(name):
            name, i = f"{base}-{i}", i + 1
        return name

    # ---- staging (Cycle 05.1) ------------------------------------------
    def _git_bytes(self, *args: str, data: bytes = b"", timeout: int = 120) -> bytes:
        cp = subprocess.run(["git", *args], cwd=self.repo, input=data, capture_output=True, timeout=timeout)
        if cp.returncode != 0:
            raise GitError(f"git {' '.join(args)} failed: {cp.stderr.decode('utf-8', 'replace').strip()}")
        return cp.stdout

    def stage(self, paths: list[str]) -> list[str]:
        """Stage exactly ``paths`` from the working tree, without a check-then-use window.

        A regular file is opened once (``O_NOFOLLOW|O_NONBLOCK``); ``fstat`` on that descriptor must show a
        regular file with one link, and the bytes staged are the bytes read from it. A symbolic link is staged
        as its link text (git never follows it). A missing path is removed from the index. Anything else (a
        FIFO, a socket, a hard link, a directory) is not staged. Returns the problems, one per path not staged."""
        problems: list[str] = []
        lines: list[bytes] = []
        missing: list[str] = []
        for rel in paths:
            full = self.repo / rel
            try:
                st = os.lstat(full)
            except FileNotFoundError:
                missing.append(rel)
                lines.append(b"0 " + b"0" * 40 + b"\t" + os.fsencode(rel) + b"\0")
                continue
            except OSError as e:
                problems.append(f"{rel}: {e.strerror}; not staged")
                continue
            if stat.S_ISLNK(st.st_mode):
                target = os.readlink(os.fsencode(full))
                sha = self._git_bytes("hash-object", "-w", "--stdin", data=target).strip()
                lines.append(b"120000 " + sha + b"\t" + os.fsencode(rel) + b"\0")
                continue
            if not stat.S_ISREG(st.st_mode):
                problems.append(f"{rel}: not a regular file; not staged")
                continue
            try:
                fd = os.open(full, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            except OSError as e:
                problems.append(f"{rel}: {e.strerror}; not staged")
                continue
            try:
                st2 = os.fstat(fd)
                if not stat.S_ISREG(st2.st_mode) or st2.st_nlink != 1:
                    problems.append(f"{rel}: {'has %d hard links' % st2.st_nlink if stat.S_ISREG(st2.st_mode) else 'not a regular file'}; not staged")
                    continue
                chunks = []
                while True:
                    b = os.read(fd, 1 << 20)
                    if not b:
                        break
                    chunks.append(b)
            finally:
                os.close(fd)
            sha = self._git_bytes("hash-object", "-w", "--stdin", data=b"".join(chunks)).strip()
            mode = b"100755" if st2.st_mode & 0o111 else b"100644"
            lines.append(mode + b" " + sha + b"\t" + os.fsencode(rel) + b"\0")
        if missing:  # a path neither on disk nor in the index was named wrongly: say so (g03 round 2, N3)
            # the names are compared here, never handed to git as pathspecs: an agent-chosen name such as ':(foo)'
            # is pathspec magic, and a long list could pass the argument limit (p02 round 3, N1). Reporting only:
            # this step never raises
            try:
                known = set(self._git_bytes("ls-files", "-z").split(b"\0"))
            except (GitError, OSError, subprocess.SubprocessError):
                known = None
            if known is not None:
                problems += [f"{rel}: not in the working tree or the index; not staged" for rel in missing
                             if os.fsencode(rel) not in known]
        if lines:
            self._git_bytes("update-index", "-z", "--add", "--remove", "--index-info", data=b"".join(lines))
        return problems

    def write_tree(self) -> str:
        return self.run("write-tree").stdout.strip()

    def export_tree(self, tree: str, dest: Path) -> list[str]:
        """Extract ``tree`` into ``dest`` (outside the working tree) with a gitdir file, for the gates to read.
        A member the tar ``data`` filter refuses (a link pointing outside, an absolute path) is skipped, never
        fatal, so a committed link to ``/etc/passwd`` cannot stop gating. Returns the skipped members."""
        data = self._git_bytes("archive", "--format=tar", tree, timeout=600)
        dest.mkdir(parents=True, exist_ok=True)
        skipped: list[str] = []

        def keep(member, path):
            try:
                return tarfile.data_filter(member, path)
            except tarfile.FilterError as e:
                skipped.append(f"{member.name}: {e}")
                return None
        with tarfile.open(fileobj=io.BytesIO(data)) as tf:
            tf.extractall(dest, filter=keep)
        gitdir = (self.repo / ".git").resolve()
        if gitdir.is_dir():
            (dest / ".git").write_text(f"gitdir: {gitdir}\n")
        return skipped

    def commit_tree_as_head(self, tree: str, message: str) -> str | None:
        """Commit exactly ``tree`` on the current branch (the index is set to it first). None if it equals HEAD's."""
        self.run("read-tree", tree)
        if not self.run("diff", "--cached", "--name-only").stdout.strip():
            return None
        self.run("commit", "-q", "-m", message)
        return self.head()

    # ---- commit --------------------------------------------------------
    def commit_all(self, message: str, exclude: list[str] | None = None, skip: set[str] | frozenset[str] = frozenset()) -> str | None:
        """Stage everything except excluded globs and the exact paths in ``skip`` (safely: ``stage``), and commit.
        Returns sha or None."""
        exclude = exclude or []
        files = [f for f in self.changed_files()
                 if f not in skip and not any(fnmatch.fnmatch(f, pat) for pat in exclude)]
        if not files:
            return None
        self.stage(files)
        if not self.run("diff", "--cached", "--name-only").stdout.strip():
            return None
        self.run("commit", "-m", message)
        return self.head()

    def commit_paths(self, message: str, paths: list[str]) -> str | None:
        """Stage only ``paths`` (safely) and commit them; nothing else in the tree is included."""
        self.run("reset", "-q")
        self.stage(paths)
        if not self.run("diff", "--cached", "--name-only").stdout.strip():
            return None
        self.run("commit", "-q", "-m", message)
        return self.head()

    def commit_to_candidate(self, candidate: str, message: str, exclude: list[str] | None = None,
                            skip: set[str] | frozenset[str] = frozenset()) -> str | None:
        """Move uncommitted work onto a candidate branch, then return to the original branch with a
        clean tree. Nothing is discarded. An existing branch (one a killed runner had already
        created) is reused, not recreated."""
        base = self.branch()
        self.run("reset", "-q")  # unstage anything staged for gating; the working tree is untouched
        if self.branch_exists(candidate):
            self.run("checkout", candidate)
        else:
            self.run("checkout", "-b", candidate)
        try:
            sha = self.commit_all(message, exclude, skip) if skip else self.commit_all(message, exclude)
        finally:
            self.run("checkout", base)
        return sha

    # ---- push ----------------------------------------------------------
    def push(self, branch: str, retries: int = 4) -> PushResult:
        local = self.head() if self.branch() == branch else self.run("rev-parse", branch).stdout.strip()
        err = ""
        delay = 2.0
        for attempt in range(1, retries + 2):
            cp = self.run("push", "-u", self.remote, branch, check=False, timeout=180)
            if cp.returncode == 0:
                remote = self.remote_sha(f"refs/heads/{branch}")
                if remote == local:
                    return PushResult(True, local, remote, attempt)
                err = f"remote ref {remote} does not match local {local}"
            else:
                err = (cp.stderr or cp.stdout).strip()
                if "rejected" in err or "non-fast-forward" in err:
                    break  # retrying will not help, and we never force
            if attempt <= retries:
                self._sleep(delay)
                delay *= 2
        return PushResult(False, local, self.remote_sha(f"refs/heads/{branch}"), attempt, err)

    def tip_message(self, ref: str) -> tuple[str, str] | None:
        """(sha, full message) of ``ref``'s tip commit, or None if ``ref`` does not exist."""
        cp = self.run("log", "-1", "--format=%H%n%B", ref, "--", check=False)
        if cp.returncode != 0 or not cp.stdout.strip():
            return None
        sha, _, msg = cp.stdout.partition("\n")
        return sha.strip(), msg

    # ---- tags ----------------------------------------------------------
    def local_tag_commit(self, tag: str) -> str | None:
        cp = self.run("rev-parse", "--verify", "--quiet", f"refs/tags/{tag}^{{commit}}", check=False)
        return cp.stdout.strip() or None if cp.returncode == 0 else None

    def remote_tag_commit(self, tag: str) -> str | None:
        """The commit a remote tag points at (peeled), or None if the remote has no such tag."""
        cp = self.run("ls-remote", self.remote, f"refs/tags/{tag}", f"refs/tags/{tag}^{{}}", check=False, timeout=60)
        if cp.returncode != 0:
            raise GitError(f"ls-remote failed: {cp.stderr.strip()}")
        found = dict(reversed(line.split("\t", 1)) for line in cp.stdout.splitlines() if "\t" in line)
        return found.get(f"refs/tags/{tag}^{{}}") or found.get(f"refs/tags/{tag}")

    def ensure_tag(self, tag: str, commit: str, message: str) -> str:
        """Make ``tag`` exist on the remote at ``commit`` without ever moving a tag.

        Returns ``verified`` (the remote tag points at ``commit``), or raises GitError naming the
        conflict or the push failure. A tag that exists locally at ``commit`` but not on the
        remote is pushed (R2); a tag at another commit, locally or remotely, is left alone."""
        remote = self.remote_tag_commit(tag)
        if remote is not None:
            if remote != commit:
                raise GitError(f"tag {tag} exists on the remote at {remote[:10]}, not {commit[:10]}; not moved")
            return "verified"
        local = self.local_tag_commit(tag)
        if local is None:
            self.run("tag", "-a", tag, "-m", message, commit)
        elif local != commit:
            raise GitError(f"tag {tag} exists locally at {local[:10]}, not {commit[:10]}; not moved")
        cp = self.run("push", self.remote, f"refs/tags/{tag}", check=False, timeout=120)
        if cp.returncode != 0:
            raise GitError(f"tag {tag} push failed: {(cp.stderr or cp.stdout).strip()[:300]}")
        if self.remote_tag_commit(tag) != commit:
            raise GitError(f"tag {tag} pushed but the remote does not show it at {commit[:10]}")
        return "verified"

    def tag_exists(self, tag: str) -> bool:
        local = self.run("rev-parse", "--verify", "--quiet", f"refs/tags/{tag}", check=False).returncode == 0
        return local or self.remote_sha(f"refs/tags/{tag}") is not None

    def create_tag(self, tag: str, message: str) -> bool:
        """Create and push an annotated tag. Returns False if it already exists."""
        if self.tag_exists(tag):
            return False
        self.run("tag", "-a", tag, "-m", message)
        cp = self.run("push", self.remote, f"refs/tags/{tag}", check=False, timeout=120)
        if cp.returncode != 0:
            raise GitError(f"tag {tag} created locally but push failed: {cp.stderr.strip()}")
        return True
