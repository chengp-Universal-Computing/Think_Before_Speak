"""Reviewer probes for runner patch P01 (Cycle 05, topic p01). Scratch only; never added to a tree.

Run from a clone's root:  PYTHONPATH=$PWD python3 -B /path/to/probe_titles.py
Each probe drives a Runner for one 3-hour FakeClock cycle with a scripted stand-in agent and
prints the commit titles of the scripted sessions, so the same probe can run on the unpatched
and the patched runner and the outputs can be compared. Probes do not assert; they print.
"""
import json
import os
import sys
from pathlib import Path

from orchestrator.agent import SessionResult
from orchestrator.clock import FakeClock
from orchestrator.runner import Runner, _GateReport, _GateResult
from tests.helpers import git, make_repo_with_remote

BRANCH = "dev/tbs-autonomous-research"


class Scripted:
    """Call i follows script[i]; calls past the script do ordinary work (exit 0, one file, 1 h)."""

    def __init__(self, clock, script):
        self.clock, self.script, self.calls = clock, script, 0

    def __call__(self, command, prompt, cwd, timeout_s, env):
        self.calls += 1
        start = self.clock.now()
        kind = self.script[self.calls - 1] if self.calls <= len(self.script) else "work"
        cwd = Path(cwd)
        msg = cwd / "orchestrator/state/commit_message.txt"
        if kind == "auth_fail":
            self.clock.advance(2)
            return SessionResult(1, start, self.clock.now(), is_error=True, result_text="Failed to authenticate")
        if kind == "timeout_nomsg":
            self.clock.advance(timeout_s)
            return SessionResult(None, start, self.clock.now(), timed_out=True)
        if kind == "usage_limit":
            self.clock.advance(5)
            return SessionResult(1, start, self.clock.now(), is_error=True, usage_limited=True,
                                 reset_at=self.clock.now() + 600)
        if kind == "interrupted":
            self.clock.advance(60)
            return SessionResult(None, start, self.clock.now(), interrupted=True, usage_complete=False)
        if kind == "no_result":
            self.clock.advance(30)
            return SessionResult(0, start, self.clock.now(), no_result=True)
        if kind == "fail_with_files":
            self.clock.advance(30)
            (cwd / "work").mkdir(exist_ok=True)
            (cwd / f"work/partial{self.calls:03d}.txt").write_text("partial\n")
            return SessionResult(1, start, self.clock.now(), is_error=True)
        if kind == "fail_with_msg":  # wrote its title early ("early rather than last"), then failed
            self.clock.advance(30)
            msg.parent.mkdir(parents=True, exist_ok=True)
            msg.write_text(f"Session {self.calls}: implemented the feature and verified it\n")
            return SessionResult(1, start, self.clock.now(), is_error=True)
        if kind == "work_msg_gatefail":  # works, writes a title, but its change fails the gates
            self.clock.advance(min(3600, timeout_s))
            msg.parent.mkdir(parents=True, exist_ok=True)
            msg.write_text(f"Session {self.calls}: added the GATEFAIL work\n")
            (cwd / "work").mkdir(exist_ok=True)
            (cwd / "work/GATEFAIL.txt").write_text("x\n")
            return SessionResult(0, start, self.clock.now(), usage={"input_tokens": 10, "output_tokens": 1})
        # ordinary work
        self.clock.advance(min(3600, timeout_s))
        (cwd / "work").mkdir(exist_ok=True)
        (cwd / f"work/s{self.calls:03d}.txt").write_text(f"call {self.calls}\n")
        return SessionResult(0, start, self.clock.now(), usage={"input_tokens": 1000, "output_tokens": 100})


def gates(repo, changed, h, champion):
    bad = [f for f in changed if "GATEFAIL" in f]
    return _GateReport([_GateResult("unit_tests", not bad, "stand-in")])


PROBES = {
    "A_auth_fail": ["auth_fail"],
    "B_timeout_no_message": ["timeout_nomsg"],
    "C_usage_limited": ["usage_limit"],
    "D_failed_with_files": ["fail_with_files"],
    "E_interrupted": ["interrupted"],
    "F_no_result_exit0": ["no_result"],
    "G_failed_but_wrote_title_early": ["fail_with_msg"],
    "H_stale_title_from_gatefailed_session": ["work_msg_gatefail", "auth_fail"],
    "I_all_working": [],
}


def run_probe(name, script):
    tmp, repo, remote = make_repo_with_remote()
    try:
        (repo / ".gitignore").write_text("orchestrator/state/\n")
        git(repo, "add", "-A")
        git(repo, "commit", "-m", "ignore")
        git(repo, "checkout", "-b", BRANCH)
        clock = FakeClock(1_800_000_000)
        agent = Scripted(clock, script)
        r = Runner(repo, config={"poll_seconds": 300, "final_push_backoff_seconds": 10, "cycles": 1,
                                 "cycle_hours": 3}, clock=clock, session_fn=agent, gates_fn=gates,
                   log=lambda m: None)
        r.init()
        r.run()
        titles = git(repo, "log", "--reverse", "--format=%s", BRANCH).splitlines()
        cands = git(repo, "for-each-ref", "--format=%(refname:short) %(subject)", "refs/heads/candidate").splitlines()
        recs = [{k: s.get(k) for k in ("n", "ok", "exit_code", "timed_out", "usage_limited", "interrupted",
                                         "integrated")} for s in r.state["sessions"]]
        return {"probe": name, "titles": titles, "candidates": cands, "session_records": recs}
    finally:
        tmp.cleanup()


def main():
    os.environ.pop("TBS_RUNNER_CHILD", None)
    os.environ.pop("ANTHROPIC_API_KEY", None)
    only = sys.argv[1:]
    for name, script in PROBES.items():
        if only and name not in only:
            continue
        try:
            print(json.dumps(run_probe(name, script), sort_keys=True), flush=True)
        except Exception as e:  # report, do not hide
            print(json.dumps({"probe": name, "error": f"{type(e).__name__}: {e}"}), flush=True)


if __name__ == "__main__":
    main()
