"""Probe H in detail: print the full message and file list of each session commit (scratch only).

Run from a clone's root:  PYTHONPATH=$PWD python3 -B /path/to/probe_h_body.py
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import probe_titles as pt  # noqa: E402
from orchestrator.clock import FakeClock  # noqa: E402
from orchestrator.runner import Runner  # noqa: E402
from tests.helpers import git, make_repo_with_remote  # noqa: E402


def main():
    os.environ.pop("TBS_RUNNER_CHILD", None)
    os.environ.pop("ANTHROPIC_API_KEY", None)
    tmp, repo, remote = make_repo_with_remote()
    try:
        (repo / ".gitignore").write_text("orchestrator/state/\n")
        git(repo, "add", "-A")
        git(repo, "commit", "-m", "ignore")
        git(repo, "checkout", "-b", pt.BRANCH)
        clock = FakeClock(1_800_000_000)
        r = Runner(repo, config={"poll_seconds": 300, "final_push_backoff_seconds": 10, "cycles": 1,
                                 "cycle_hours": 3}, clock=clock,
                   session_fn=pt.Scripted(clock, ["work_msg_gatefail", "auth_fail"]), gates_fn=pt.gates,
                   log=lambda m: None)
        r.init()
        r.run()
        shas = git(repo, "log", "--reverse", "--format=%H", pt.BRANCH).splitlines()
        for sha in shas[2:4]:
            print("=== commit", sha[:10])
            print(git(repo, "log", "-1", "--format=%B", sha).strip())
            print("--- files:", git(repo, "show", "--name-only", "--format=", sha).split())
        print("=== candidate branch tip")
        print(git(repo, "log", "-1", "--format=%B", "refs/heads/candidate/c01-s0001").strip())
        print("--- files:", git(repo, "show", "--name-only", "--format=", "refs/heads/candidate/c01-s0001").split())
    finally:
        tmp.cleanup()


if __name__ == "__main__":
    main()
