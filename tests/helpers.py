import subprocess
import tempfile
from pathlib import Path


def git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def make_repo_with_remote():
    """Temp working repo cloned from a temp bare remote. Returns (tmpdir, repo, remote)."""
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    remote = root / "remote.git"
    git(root, "init", "--bare", "-b", "main", str(remote))
    repo = root / "work"
    git(root, "clone", str(remote), str(repo))
    git(repo, "config", "user.email", "test@example.com")
    git(repo, "config", "user.name", "Test")
    git(repo, "config", "commit.gpgsign", "false")
    git(repo, "config", "tag.gpgsign", "false")
    (repo / "README.md").write_text("seed\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-m", "seed")
    git(repo, "push", "-u", "origin", "main")
    return tmp, repo, remote
