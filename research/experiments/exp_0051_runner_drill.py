"""EXP-0051, part A: the in-process recovery drill for runner v2 (Cycle 05). No model calls.

    python3 -m research.experiments.exp_0051_runner_drill [--point P] [--policy stop|charge] [--json FILE]

Built like EXP-0038's drill (``exp_0038_recovery_drill.py``, which now runs against the frozen runner
v1 in ``orchestrator/controls/runner_c04``), at the same five kill points, but against the repaired
runner (``orchestrator/runner.py``). It stops the runner abruptly by raising ``Kill``, a
``BaseException`` no ``except Exception`` catches, then restores what a real SIGKILL leaves: the
state file as it was on disk at the kill, the branch git was on, and a lock file naming a dead
process. After 30 minutes of fake downtime a new ``Runner`` resumes as ``python -m orchestrator run``
does (``ensure_branch``, then ``run``) and runs the window to its end.

Kill points:
- ``session``: the stand-in agent has written its work, but the runner never gets the result and
  no log reached disk (the worst case; a real agent's output goes to a file the runner reads back);
- ``gates``: the session's result and usage are recorded, and gating has started;
- ``push``: the session's work is committed, the push has not completed;
- ``checkpoint_tag``: cycle 1's checkpoint commit exists and its tag exists locally, unpushed;
- ``candidate``: the session failed its gates, the runner checked out the candidate branch and is
  committing there.

What the drill checks after each (``observe``): no reused session number (R1); the cycle tags on
the remote at the recorded checkpoint commits, one checkpoint commit per cycle (R2, D5); the
failed verdict and the candidate branch recorded and pushed (R3); active plus paused time within
the wall (R5); each cycle's work commit is a work commit, not a checkpoint commit (E6); the cycle
report counts every committed session (E7); and the remote branch equals HEAD at the end (E9).
At the ``session`` point the killed call's usage is unknown, so with ``--policy stop`` (the
default) the resumed runner integrates that session's work once and then stops dispatching
(``usage_unknown``); with ``--policy charge`` it charges the open item and runs to the end.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any
from unittest import mock

from orchestrator.agent import SessionResult
from orchestrator.clock import FakeClock
from orchestrator.gitops import Git
from orchestrator.runner import Runner, _GateReport, _GateResult

CONFIG = {"cycles": 2, "cycle_hours": 4, "session_timeout_minutes": 60, "poll_seconds": 300,
          "final_push_backoff_seconds": 5}
BRANCH = "dev/tbs-autonomous-research"
POINTS = ("session", "gates", "push", "checkpoint_tag", "candidate")
KILL_AT = 2
START = 1_800_000_000
DOWNTIME = 1800


class Kill(BaseException):
    """An abrupt stop, not an Exception, so the runner's own handlers do not catch it."""


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def make_repo(root: Path) -> tuple[Path, Path]:
    remote, repo = root / "remote.git", root / "work"
    _git(root, "init", "--bare", "-b", "main", str(remote))
    _git(root, "clone", "-q", str(remote), str(repo))
    for key, value in (("user.email", "drill@example.com"), ("user.name", "Drill"),
                       ("commit.gpgsign", "false"), ("tag.gpgsign", "false")):
        _git(repo, "config", key, value)
    (repo / "README.md").write_text("seed\n")
    (repo / ".gitignore").write_text("orchestrator/state/\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "seed")
    _git(repo, "push", "-q", "-u", "origin", "main")
    _git(repo, "checkout", "-q", "-b", BRANCH)
    return repo, remote


def dead_pid() -> int:
    p = subprocess.Popen([sys.executable, "-c", "pass"])
    p.wait()
    return p.pid


class StandIn:
    def __init__(self, clock: FakeClock, minutes: int = 60):
        self.clock, self.minutes, self.calls = clock, minutes, 0
        self.on_call = None

    def __call__(self, command, prompt, cwd, timeout_s, env):
        self.calls += 1
        start = self.clock.now()
        self.clock.advance(min(self.minutes * 60, timeout_s))
        work = Path(cwd) / "work"
        work.mkdir(exist_ok=True)
        (work / f"call{self.calls:03d}.txt").write_text(f"call {self.calls}\n")
        if self.on_call:
            self.on_call(self.calls)
        return SessionResult(0, start, self.clock.now(), usage={"input_tokens": 1000, "output_tokens": 100})


def report(passed: bool = True) -> _GateReport:
    return _GateReport([_GateResult("unit_tests", passed, "stand-in"),
                        _GateResult("benchmark_non_regression", True, "stand-in", {"f1": 0.5, "benchmark": "stand-in"})])


@contextlib.contextmanager
def _runner_env():
    saved = {s: signal.getsignal(s) for s in (signal.SIGINT, signal.SIGTERM)}
    try:
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("TBS_RUNNER_CHILD", None)
            os.environ.pop("ANTHROPIC_API_KEY", None)
            yield
    finally:
        for s, h in saved.items():
            signal.signal(s, h)


def drill(point: str, policy: str = "stop") -> dict[str, Any]:
    if point not in POINTS:
        raise ValueError(f"unknown point {point}")
    with tempfile.TemporaryDirectory(prefix="tbs-c05-drill-") as tmp, _runner_env():
        repo, remote = make_repo(Path(tmp))
        clock = FakeClock(START)
        agent = StandIn(clock)
        counts = {"gates": 0, "push": 0}
        killed: dict[str, Any] = {}
        cfg = dict(CONFIG, usage_policy=policy, usage_charge_per_open_item=10_000 if policy == "charge" else 0)

        def snapshot_and_kill(where: str) -> None:
            state_file = repo / "orchestrator/state/runner/run_state.json"
            killed["state_bytes"] = state_file.read_bytes()
            killed["branch"] = _git(repo, "rev-parse", "--abbrev-ref", "HEAD")
            killed["where"] = where
            raise Kill(where)

        def gates_fn(_repo, _changed, _hash, _champ):
            counts["gates"] += 1
            if point == "gates" and counts["gates"] == KILL_AT and not killed:
                snapshot_and_kill("gates")
            if point == "candidate" and counts["gates"] == KILL_AT:
                return report(passed=False)
            return report()

        real_push, real_run, real_commit_all = Git.push, Git.run, Git.commit_all

        def push(self, branch, retries=4):
            if branch == BRANCH:
                counts["push"] += 1
                if point == "push" and counts["push"] == KILL_AT and not killed:
                    snapshot_and_kill("push")
            return real_push(self, branch, retries)

        def run(self, *args, **kw):
            if (point == "checkpoint_tag" and not killed and args[:1] == ("push",)
                    and any(a.startswith("refs/tags/tbs-cycle-01") for a in args)):
                snapshot_and_kill("checkpoint_tag")
            return real_run(self, *args, **kw)

        def commit_all(self, message, exclude=None):
            if point == "candidate" and not killed and self.branch().startswith("candidate/"):
                snapshot_and_kill("candidate")
            return real_commit_all(self, message, exclude)

        if point == "session":
            agent.on_call = lambda n: snapshot_and_kill("session") if n == KILL_AT and not killed else None

        def make() -> Runner:
            return Runner(repo, config=dict(cfg), clock=clock, session_fn=agent, gates_fn=gates_fn, log=lambda m: None)

        r = make()
        r.init()
        outcome_before = None
        with mock.patch.object(Git, "push", push), mock.patch.object(Git, "run", run), \
                mock.patch.object(Git, "commit_all", commit_all):
            try:
                r.git.ensure_branch(BRANCH)
                outcome_before = r.run()
            except Kill:
                pass
        if killed:  # restore what a real kill leaves
            (repo / "orchestrator/state/runner/run_state.json").write_bytes(killed["state_bytes"])
            if _git(repo, "rev-parse", "--abbrev-ref", "HEAD") != killed["branch"]:
                _git(repo, "checkout", "-q", killed["branch"])
            (repo / "orchestrator/state/runner/runner.lock").write_text(str(dead_pid()))
        clock.advance(DOWNTIME)
        r2 = make()
        r2.git.ensure_branch(BRANCH)
        outcome = r2.run()
        return observe(point, policy, repo, remote, r2, agent, killed.get("where"), outcome_before, outcome)


def observe(point, policy, repo, remote, r: Runner, agent: StandIn, killed_at, before, outcome) -> dict[str, Any]:
    st = r.state
    nums = [s["n"] for s in st["sessions"]]
    legacy = [e.get("invocation_id") for e in r.ledger.entries()]
    usage = r.usage.totals()
    reports = []
    for k in (1, 2):
        p = repo / f"reports/CYCLE_{k:02d}.md"
        reports.append(p.read_text() if p.exists() else "")
    accounting = {}
    for k, c in st["cycles"].items():
        a = r.cycle_accounting(int(k), until=r.clock.now())
        accounting[k] = {"active": a["active_seconds"], "paused": a["paused_seconds"], "wall": a["wall_seconds"]}
    tags = {}
    for k, c in st["cycles"].items():
        tag = f"tbs-cycle-{int(k):02d}"
        try:
            remote_commit = _git(remote, "rev-parse", f"refs/tags/{tag}^{{commit}}")
        except subprocess.CalledProcessError:
            remote_commit = None
        tags[tag] = {"remote_commit": remote_commit, "state_checkpoint": c.get("checkpoint_commit"),
                     "verified": c.get("tag_verified")}
    checkpoint_commits = _git(repo, "log", "--format=%s", BRANCH).splitlines()
    ck = {str(k): sum(1 for m in checkpoint_commits if m == f"Cycle {k} checkpoint: report and state snapshot")
          for k in (1, 2)}
    work = {k: c.get("work_commit") for k, c in st["cycles"].items()}
    work_is_checkpoint = {k: bool(w) and "checkpoint: report and state snapshot" in _git(repo, "log", "-1", "--format=%s", w)
                          for k, w in work.items()}
    cands = [b.strip() for b in _git(remote, "branch", "--list", "candidate/*").replace("*", "").splitlines() if b.strip()]
    committed_in_state = sum(1 for s in st["sessions"] if s.get("integrated") == "committed")
    return {
        "point": point, "policy": policy, "killed_at": killed_at, "outcome_before_kill": before, "outcome": outcome,
        "agent_calls": agent.calls, "state_sessions": len(nums), "session_numbers_unique": len(nums) == len(set(nums)),
        "legacy_rows_unique": len(legacy) == len(set(legacy)), "legacy_rows": len(legacy),
        "usage_complete": usage.complete, "usage_unknown": [x["invocation_id"] for x in usage.unknown],
        "usage_tokens": usage.total_tokens,
        "remote_equals_head": _git(remote, "rev-parse", f"refs/heads/{BRANCH}") == _git(repo, "rev-parse", "HEAD"),
        "branch": _git(repo, "rev-parse", "--abbrev-ref", "HEAD"),
        "tags": tags, "checkpoint_commits": ck, "work_commit_is_a_checkpoint_commit": work_is_checkpoint,
        "candidates_on_remote": cands,
        "candidate_verdicts": {str(s["n"]): s.get("integrated") for s in st["sessions"] if s.get("integrated") == "candidate"},
        "committed_in_state": committed_in_state,
        "reported_committed": [int(m.group(1)) if (m := re.search(r"Sessions: \d+ \((\d+) committed after passing gates", rep))
                               else None for rep in reports],
        "accounting": accounting,
        "active_plus_paused_within_wall": all(v["active"] + v["paused"] <= v["wall"] + 1 for v in accounting.values()),
        "pending": {"push": st.get("pending_push"), "tags": st.get("pending_tags"), "candidates": st.get("pending_candidates")},
        "inflight_left": st.get("inflight"), "restarts": st.get("restarts"),
        "recover_events": [e["detail"] for e in st["events"] if e["kind"] == "recover"],
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("--point", choices=POINTS)
    ap.add_argument("--policy", choices=("stop", "charge"), default="stop")
    ap.add_argument("--json", type=Path)
    a = ap.parse_args(argv)
    out = [drill(p, a.policy) for p in ([a.point] if a.point else POINTS)]
    text = json.dumps(out, indent=2, sort_keys=True, default=str)
    if a.json:
        a.json.write_text(text + "\n")
    for o in out:
        print(o["point"], o["policy"], "->", o["outcome"], "| calls", o["agent_calls"], "sessions", o["state_sessions"],
              "| unique", o["session_numbers_unique"], "| remote==HEAD", o["remote_equals_head"],
              "| usage complete", o["usage_complete"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
