"""Reproductions for the runner review (topic `runner`): run from the reviewer's clean copy.

    cd "$TMPDIR/c05rev-runner/tree" && python3 <this file> > <review folder>/repro_failed_session_and_pauses.out 2>&1

Uses the runner at bf3ad7f in-process (FakeClock, stand-in agent, stand-in gates) on a temporary
repository with a disposable bare remote. Nothing outside $TMPDIR is written.

A. (live run, sessions 1 and 2) An agent that fails at once (exit 1, no work, like the
   authentication failures) is still gated and committed, under the default title
   "Cycle N session n: verified progress"; the commit holds only the runner's own ledger rows,
   the session record says integrated=committed, and the cycle report counts it among the
   sessions "committed after passing gates".
B. A failure-backoff pause and a later runner outage overlap; both are appended to `pauses` and
   `cycle_accounting` sums them, so paused time is counted twice and active + paused exceeds the
   wall clock.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.getcwd())
os.environ.pop("TBS_RUNNER_CHILD", None)  # only for this in-process stand-in runner on a temp repo
os.environ.pop("ANTHROPIC_API_KEY", None)

from orchestrator.agent import SessionResult  # noqa: E402
from orchestrator.clock import FakeClock  # noqa: E402
from orchestrator.runner import Runner, _GateReport, _GateResult  # noqa: E402

BRANCH = "dev/tbs-autonomous-research"


def git(cwd, *a):
    return subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def make_repo(root: Path):
    remote, repo = root / "remote.git", root / "work"
    git(root, "init", "--bare", "-q", "-b", "main", str(remote))
    git(root, "clone", "-q", str(remote), str(repo))
    for k, v in (("user.email", "r@example.com"), ("user.name", "R"), ("commit.gpgsign", "false"), ("tag.gpgsign", "false")):
        git(repo, "config", k, v)
    (repo / "README.md").write_text("seed\n")
    (repo / ".gitignore").write_text("orchestrator/state/\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "seed")
    git(repo, "push", "-q", "-u", "origin", "main")
    git(repo, "checkout", "-q", "-b", BRANCH)
    return repo, remote


def gates_ok(repo, changed, h, champion):
    return _GateReport([_GateResult("unit_tests", True, "stand-in")])


class Failing:
    """Fails at once with exit 1 and does no work (like an authentication failure)."""

    def __init__(self, clock, fail_calls=None, seconds=2, ok_minutes=60, on_call=None):
        self.clock, self.calls, self.fail_calls, self.seconds, self.ok_minutes = clock, 0, fail_calls, seconds, ok_minutes
        self.on_call = on_call

    def __call__(self, command, prompt, cwd, timeout_s, env):
        self.calls += 1
        start = self.clock.now()
        fail = self.fail_calls is None or self.calls in self.fail_calls
        self.clock.advance(self.seconds if fail else min(self.ok_minutes * 60, timeout_s))
        if not fail:
            (Path(cwd) / "work").mkdir(exist_ok=True)
            (Path(cwd) / f"work/s{self.calls:03d}.txt").write_text("work\n")
        if self.on_call:
            self.on_call(self.calls, Path(cwd))
        return SessionResult(1 if fail else 0, start, self.clock.now(), usage={"input_tokens": 0 if fail else 10,
                                                                             "output_tokens": 0 if fail else 1})


def part_a():
    print("== A: an agent that fails at once is committed as 'verified progress'")
    with tempfile.TemporaryDirectory(prefix="c05rev-runner-A-") as t:
        repo, remote = make_repo(Path(t))
        clock = FakeClock(1_800_000_000)
        agent = Failing(clock)
        r = Runner(repo, config={"cycles": 1, "cycle_hours": 1, "poll_seconds": 300, "failure_backoff_seconds": 300,
                                 "final_push_backoff_seconds": 5}, clock=clock, session_fn=agent, gates_fn=gates_ok,
                   log=lambda m: None)
        r.init()
        out = r.run()
        st = r.state
        print("run ->", out, "| agent calls", agent.calls)
        for s in st["sessions"]:
            print(f"  session {s['n']}: ok={s.get('ok')} exit={s.get('exit_code')} integrated={s.get('integrated')}")
        log = git(repo, "log", "--format=%h %s", BRANCH).splitlines()
        sess_commits = [l for l in log if re.search(r"session \d+: verified progress", l)]
        print("  commits titled 'verified progress':", len(sess_commits))
        for l in sess_commits[:3]:
            sha = l.split()[0]
            files = git(repo, "show", "--name-only", "--format=", sha).splitlines()
            print(f"    {l}  files={files}")
        rep = (repo / "reports/CYCLE_01.md").read_text()
        m = re.search(r"- Sessions: .*", rep)
        print("  cycle report:", m.group(0) if m else None)
        failed = sum(1 for s in st["sessions"] if s.get("ok") is False)
        print(f"  failed sessions {failed}; of them recorded integrated=committed:",
              sum(1 for s in st["sessions"] if s.get("ok") is False and s.get("integrated") == "committed"))


def part_b():
    print("== B: a failure-backoff pause and a later outage are both counted")
    with tempfile.TemporaryDirectory(prefix="c05rev-runner-B-") as t:
        repo, remote = make_repo(Path(t))
        clock = FakeClock(1_800_000_000)
        stop_flag = repo / "orchestrator/state/runner/STOP"

        def on_call(n, cwd):
            if n == 1:  # the operator asks for a graceful stop while session 1 runs (as at 06:39:35Z live)
                stop_flag.parent.mkdir(parents=True, exist_ok=True)
                stop_flag.write_text("stop\n")

        agent = Failing(clock, fail_calls={1}, ok_minutes=60, on_call=on_call)
        cfg = {"cycles": 1, "cycle_hours": 4, "poll_seconds": 300, "failure_backoff_seconds": 1800,
               "heartbeat_gap_seconds": 600, "final_push_backoff_seconds": 5}
        mk = lambda: Runner(repo, config=dict(cfg), clock=clock, session_fn=agent, gates_fn=gates_ok, log=lambda m: None)
        r = mk()
        r.init()
        print("first run ->", r.run())
        clock.advance(1500)  # relaunched 25 min later, inside the 30-min failure backoff
        r2 = mk()
        print("second run ->", r2.run(max_iterations=1), "| agent calls", agent.calls)
        st = r2.state
        for p in st["pauses"]:
            print(f"  pause {p['start'] - st['started_at']:.0f}s .. {p['end'] - st['started_at']:.0f}s  {p['reason']}")
        now = clock.now()
        acct = r2.cycle_accounting(1, until=now)
        iv = sorted((p["start"], min(p["end"], now)) for p in st["pauses"])
        union, cur = 0.0, None
        for a, b in iv:
            if cur is None or a > cur[1]:
                if cur: union += cur[1] - cur[0]
                cur = [a, b]
            else:
                cur[1] = max(cur[1], b)
        if cur: union += cur[1] - cur[0]
        print(f"  wall {acct['wall_seconds']:.0f}s active {acct['active_seconds']:.0f}s paused (sum) {acct['paused_seconds']:.0f}s "
              f"paused (union) {union:.0f}s")
        print("  active + paused <= wall:", acct["active_seconds"] + acct["paused_seconds"] <= acct["wall_seconds"] + 1)


if __name__ == "__main__":
    part_a()
    part_b()
