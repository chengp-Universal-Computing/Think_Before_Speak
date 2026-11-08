"""Git operations for continuous delivery.

Rules this module enforces:
* never force-push, never rewrite history, never delete branches;
* tags are created only if absent locally and on the remote, and never moved; a tag that exists
  only locally at the expected commit is pushed (runner defect R2, Cycle 05);
* a push is only reported as done after the remote ref is read back and
  matches the local commit.
"""

from __future__ import annotations

import fnmatch
import subprocess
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
        out = self.run("status", "--porcelain", "-uall").stdout.splitlines()
        files = []
        for line in out:
            path = line[3:]
            if " -> " in path:
                path = path.split(" -> ", 1)[1]
            files.append(path.strip('"'))
        return files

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

    # ---- commit --------------------------------------------------------
    def commit_all(self, message: str, exclude: list[str] | None = None, skip: set[str] | frozenset[str] = frozenset()) -> str | None:
        """Stage everything except excluded globs and the exact paths in ``skip``, and commit. Returns sha or None."""
        exclude = exclude or []
        files = [f for f in self.changed_files()
                 if f not in skip and not any(fnmatch.fnmatch(f, pat) for pat in exclude)]
        if not files:
            return None
        self.run("add", "-A", "--", *files)
        if not self.run("diff", "--cached", "--name-only").stdout.strip():
            return None
        self.run("commit", "-m", message)
        return self.head()

    def commit_to_candidate(self, candidate: str, message: str, exclude: list[str] | None = None,
                            skip: set[str] | frozenset[str] = frozenset()) -> str | None:
        """Move uncommitted work onto a candidate branch, then return to the original branch with a
        clean tree. Nothing is discarded. An existing branch (one a killed runner had already
        created) is reused, not recreated."""
        base = self.branch()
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
