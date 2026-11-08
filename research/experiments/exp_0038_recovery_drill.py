"""EXP-0038: the in-process recovery drill (ADR-0005 section 8). No model calls.

    python3 -m research.experiments.exp_0038_recovery_drill [--point P] [--json FILE]

Each drill builds a temporary git repository with a bare remote and runs ``orchestrator.runner.Runner``
with a fake clock, a stand-in agent and stand-in gates, as ``tests/test_runner.py`` does. It stops
the runner abruptly at one point by raising ``Kill``, a ``BaseException`` that no ``except
Exception`` in the runner catches. A real kill (SIGKILL) runs no ``finally`` block and releases no
lock. So after ``Kill`` the drill restores what a kill leaves: the state file as it was on disk when
``Kill`` was raised, the branch git was on at that moment, and a lock file naming a dead process.
After 30 minutes of fake downtime (more than the runner's 600 s heartbeat gap), a new ``Runner``
resumes from the state file and runs the window to its end. The drill reports what it finds and
changes no runner code: runner changes are the owner's (ADR-0005 section 8).

Version 3 (runner session 49, after the second review, ``EXP-0038/review.md``): each run starts as
``python -m orchestrator run`` starts it (``orchestrator/runner.py``, ``main``): ``ensure_branch``
on the run's branch, then ``run()`` (E8; version 2 called ``run()`` alone, so its candidate resume
stayed on the candidate branch, R3, which the real restart does not do). The result also records
the pid the resumed runner's lock found in the lock file (``lock_seen_at_resume``, E2).

Kill points (ADR-0005 section 8, and the review's D1):
- ``session``: the stand-in agent has written its file and used its time, but the runner never gets
  the result (a real agent would have exited; see the record on orphaned agents);
- ``gates``: the session's result is recorded (session file, ledger row), and gating starts;
- ``push``: the session's work is committed, and the push to the dev branch has not started;
- ``checkpoint_tag``: cycle 1's checkpoint is committed and pushed, and its tag exists locally but
  has not been pushed;
- ``candidate``: the session failed its gates, the runner has checked out a candidate branch and is
  about to commit there (``Git.commit_to_candidate``; its ``finally`` would check out the dev branch
  again, which a real kill does not run).

A subprocess kill of ``python3 -m orchestrator run`` is not run here: the runner refuses to start
inside a session (``TBS_RUNNER_CHILD``), so that drill is the owner's (ADR-0005, Review, item 4).

Cycle 05 (2026-11-06): the live runner was repaired (EXP-0051). So that this drill keeps
documenting the runner it was written for, it now imports ``orchestrator.controls.runner_c04``,
a byte-identical copy of the runner package at ``dde1634`` (``orchestrator/controls/README.md``
lists the sha256 of each file). Only the five imports below changed; every observation and pin
is the same as before. The repaired runner has its own drill, ``exp_0051_runner_drill.py``.
"""

from __future__ import annotations

import argparse
import contextlib
import inspect
import json
import os
import signal
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any
from unittest import mock

from gates.gates import GateReport, GateResult
from orchestrator.controls.runner_c04.agent import SessionResult
from orchestrator.controls.runner_c04.clock import FakeClock
from orchestrator.controls.runner_c04.gitops import Git
from orchestrator.controls.runner_c04.runner import Runner
from orchestrator.controls.runner_c04.state import RunLock, _alive

CONFIG = {"cycles": 2, "cycle_hours": 4, "session_timeout_minutes": 60, "poll_seconds": 300}
BRANCH = "dev/tbs-autonomous-research"
POINTS = ("session", "gates", "push", "checkpoint_tag", "candidate")
KILL_AT = 2  # the call at which the session, gates, push and candidate points stop the runner
START = 1_800_000_000
DOWNTIME = 1800  # above the runner's heartbeat_gap_seconds (600), so the outage itself is a pause


class Kill(BaseException):
    """An abrupt stop, not an Exception, so the runner's own handlers do not catch it."""


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def make_repo(root: Path) -> tuple[Path, Path]:
    """A working repository on the dev branch, cloned from a bare remote (as tests/helpers.py)."""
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
    """The pid of a process that has exited."""
    p = subprocess.Popen([sys.executable, "-c", "pass"])
    p.wait()
    return p.pid


class StandIn:
    """Stands in for `claude -p`: uses its time, writes one file, reports usage."""

    def __init__(self, clock: FakeClock, minutes: int = 60):
        self.clock, self.minutes, self.calls = clock, minutes, 0
        self.on_call = None  # called after the work, before returning (the session kill point)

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


def report(passed: bool = True) -> GateReport:
    return GateReport([GateResult("unit_tests", passed, "stand-in"),
                       GateResult("benchmark_non_regression", True, "stand-in", {"f1": 0.5, "benchmark": "stand-in"})])


@contextlib.contextmanager
def _runner_env():
    """As tests/test_runner.py: the in-process runner must not see the session's own markers.
    Runner.run installs SIGINT and SIGTERM handlers in this process; they are restored after."""
    saved = {}
    for s in (signal.SIGINT, signal.SIGTERM):
        saved[s] = signal.getsignal(s)
    try:
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("TBS_RUNNER_CHILD", None)
            os.environ.pop("ANTHROPIC_API_KEY", None)
            yield
    finally:
        for s, handler in saved.items():
            try:
                signal.signal(s, handler)
            except (ValueError, TypeError):  # not the main thread, or a handler set outside Python
                pass


def drill(point: str) -> dict[str, Any]:
    """Run, kill at ``point``, restore what a kill leaves, resume, and report what is found."""
    if point not in POINTS:
        raise ValueError(f"unknown kill point {point!r}")
    with tempfile.TemporaryDirectory(prefix="tbs-drill-") as tmp, _runner_env():
        repo, remote = make_repo(Path(tmp))
        clock = FakeClock(START)
        agent = StandIn(clock)
        state_path = repo / "orchestrator/state/run_state.json"
        lock_path = repo / "orchestrator/state/runner.lock"
        snap: dict[str, Any] = {}
        counts = {"gates": 0, "push": 0}

        def kill(where: str) -> None:
            if snap:
                return  # one kill per drill
            head = _git(repo, "rev-parse", "HEAD")
            sessions_dir = repo / "orchestrator/state/sessions"
            snap.update(state=state_path.read_bytes(), at=clock.now(), where=where, head=head,
                        branch=_git(repo, "rev-parse", "--abbrev-ref", "HEAD"),
                        head_pushed=_remote_ref(repo, f"refs/heads/{BRANCH}") == head,
                        # where the kill is (E10): the calls it interrupts, innermost first, and the
                        # gate verdicts written by then
                        frames=[f.function for f in inspect.stack(0)[1:4]],
                        gate_files=sorted(p.name for p in sessions_dir.glob("session_*_gates.json")))
            raise Kill(where)

        def gates_fn(repo_, changed, manifest, champion):
            counts["gates"] += 1
            if point == "gates" and counts["gates"] == KILL_AT:
                kill("gates")
            return report(passed=not (point == "candidate" and counts["gates"] == KILL_AT))

        if point == "session":
            agent.on_call = lambda n: kill("session") if n == KILL_AT else None
        original_push, original_run, original_commit = Git.push, Git.run, Git.commit_all

        def push(self, branch, retries=4):
            if branch == BRANCH:
                counts["push"] += 1
                if point == "push" and counts["push"] == KILL_AT:
                    kill("push")
            return original_push(self, branch, retries)

        def run(self, *args, **kw):
            if point == "checkpoint_tag" and args[:1] == ("push",) and args[-1] == "refs/tags/tbs-cycle-01":
                kill("checkpoint_tag")
            return original_run(self, *args, **kw)

        def commit_all(self, message, exclude=None):
            if point == "candidate" and self.branch().startswith("candidate/"):
                kill("candidate")
            return original_commit(self, message, exclude)

        def make() -> Runner:
            return Runner(repo, config=dict(CONFIG), clock=clock, session_fn=agent, gates_fn=gates_fn,
                          log=lambda m: None)

        def start(r: Runner) -> str:
            """What ``python -m orchestrator run`` does: git on the run's branch, then run (E8)."""
            r.git.ensure_branch(r.cfg["branch"])
            return r.run()

        first = make()
        first.init()
        with mock.patch.object(Git, "push", push), mock.patch.object(Git, "run", run), \
                mock.patch.object(Git, "commit_all", commit_all):
            try:
                first_outcome = start(first)
            except Kill:
                first_outcome = "killed"
        if first_outcome != "killed":
            return {"point": point, "killed": False, "first_outcome": first_outcome}
        # what a kill leaves: the state file as it was on disk, git on the branch it was on (no
        # `finally` ran), and a lock held by a dead process
        state_path.write_bytes(snap["state"])
        if _git(repo, "rev-parse", "--abbrev-ref", "HEAD") != snap["branch"]:
            _git(repo, "checkout", "-q", snap["branch"])
        pid = dead_pid()
        lock_path.write_text(str(pid))
        clock.advance(DOWNTIME)
        seen: dict[str, Any] = {}
        original_acquire = RunLock.acquire

        def acquire(lock: RunLock) -> None:  # the lock file the resumed runner finds (E2)
            if "pid" not in seen:
                seen["pid"] = int(lock.path.read_text().strip() or 0) if lock.path.exists() else None
            return original_acquire(lock)

        second = make()
        with mock.patch.object(RunLock, "acquire", acquire):
            try:
                outcome = start(second)
            except Exception as ex:  # noqa: BLE001 - the drill reports any failure to resume
                outcome = f"error: {type(ex).__name__}: {ex}"
        return {"point": point, "killed": True, "killed_at_s": snap["at"] - START,
                "branch_at_kill": snap["branch"], "head_pushed_at_kill": snap["head_pushed"],
                "kill_frames": snap["frames"], "gate_files_at_kill": snap["gate_files"],
                "stale_lock_pid": pid, "stale_lock_pid_alive": _alive(pid), "lock_seen_at_resume": seen.get("pid"),
                "agent_calls": agent.calls, "outcome": outcome, **observe(repo, second, snap)}


def _remote_ref(repo: Path, ref: str) -> str | None:
    out = _git(repo, "ls-remote", "origin", ref)
    return out.split("\t", 1)[0] if out else None


def observe(repo: Path, runner: Runner, snap: dict[str, Any]) -> dict[str, Any]:
    st = runner.state
    ledger_path = repo / "orchestrator/token_ledger/ledger.jsonl"
    rows = [json.loads(x) for x in ledger_path.read_text().splitlines() if x.strip()] if ledger_path.exists() else []
    ledger_sessions = [r["session"] for r in rows]
    state_sessions = [s["n"] for s in st.get("sessions", [])]
    subjects = _git(repo, "log", "--format=%s").split("\n")
    remote_dev = _remote_ref(repo, f"refs/heads/{BRANCH}")

    def on_remote_dev_branch(sha: str | None) -> bool:  # E3: is the commit in remote dev's history?
        return bool(sha and remote_dev) and subprocess.run(
            ["git", "merge-base", "--is-ancestor", sha, remote_dev], cwd=repo).returncode == 0

    tags, accounting, checkpoint_commits, work_subjects = {}, {}, {}, {}
    tags_on_remote_dev, work_on_remote_dev = {}, {}
    for k in range(1, CONFIG["cycles"] + 1):
        tag = f"tbs-cycle-{k:02d}"
        target = subprocess.run(["git", "rev-parse", "--verify", "--quiet", f"refs/tags/{tag}^{{commit}}"],
                                cwd=repo, capture_output=True, text=True).stdout.strip()
        cyc = st["cycles"].get(str(k), {})
        tags[tag] = {"local": bool(target), "remote": _remote_ref(repo, f"refs/tags/{tag}") is not None,
                     "state_tag": cyc.get("tag"),
                     "points_at_state_checkpoint": bool(target) and target == cyc.get("checkpoint_commit")}
        tags_on_remote_dev[tag] = on_remote_dev_branch(target)
        cp_path = repo / f"orchestrator/checkpoints/cycle_{k:02d}.json"
        if cp_path.exists():
            cp = json.loads(cp_path.read_text())
            accounting[str(k)] = {x: cp.get(x) for x in ("wall_seconds", "active_seconds", "paused_seconds",
                                                          "idle_seconds")}
            # E6: which commit the checkpoint file and the state call the cycle's work commit
            work_subjects[str(k)] = {
                src: _git(repo, "log", "-1", "--format=%s", sha) if sha else None
                for src, sha in (("checkpoint_file", cp.get("work_commit")), ("state", cyc.get("work_commit")))}
            work_on_remote_dev[str(k)] = {"commit": on_remote_dev_branch(cp.get("work_commit")),
                                          "claimed_pushed": cp.get("work_commit_pushed_verified")}
        checkpoint_commits[str(k)] = subjects.count(f"Cycle {k} checkpoint: report and state snapshot")
    reports, report_sessions = {}, {}
    for k in range(1, CONFIG["cycles"] + 1):
        p = repo / f"reports/CYCLE_{k:02d}.md"
        reports[f"CYCLE_{k:02d}"] = p.read_text().count("runner:begin") if p.exists() else None
        # E7: the runner block's session count, which counts sessions whose integrated is "committed"
        report_sessions[f"CYCLE_{k:02d}"] = ([x for x in p.read_text().splitlines() if x.startswith("- Sessions:")]
                                             if p.exists() else None)
    head = _git(repo, "rev-parse", "HEAD")
    local_dev = _git(repo, "rev-parse", BRANCH)
    tracked = set(_git(repo, "ls-files").split("\n"))
    on_remote_dev = _git(repo, "ls-tree", "-r", "--name-only", remote_dev).split("\n") if remote_dev else []
    return {
        "status": st.get("status"),
        "lock_left": (repo / "orchestrator/state/runner.lock").exists(),
        "session_counter": st.get("session_counter"),
        "state_sessions": state_sessions,
        "ledger_sessions": ledger_sessions,
        "ledger_duplicates": sorted({n for n in ledger_sessions if ledger_sessions.count(n) > 1}),
        "ledger_not_in_state": sorted(set(ledger_sessions) - set(state_sessions)),
        "branch_at_end": _git(repo, "rev-parse", "--abbrev-ref", "HEAD"),
        "local_dev_is_head": local_dev == head,
        "remote_branch_is_head": _remote_ref(repo, f"refs/heads/{BRANCH}") == head,
        "remote_branch_is_local_dev": _remote_ref(repo, f"refs/heads/{BRANCH}") == local_dev,
        "head_after_kill_in_history": subprocess.run(["git", "merge-base", "--is-ancestor", snap["head"], head],
                                                     cwd=repo).returncode == 0,
        "uncommitted": [x for x in _git(repo, "status", "--porcelain").split("\n") if x],
        "work_files_committed": sorted(f for f in tracked if f.startswith("work/")),
        "work_files_on_remote_dev": sorted(f for f in on_remote_dev if f.startswith("work/")),
        "checkpoints": sorted(p.name for p in (repo / "orchestrator/checkpoints").glob("cycle_*.json")),
        "checkpoint_commits": checkpoint_commits,
        "accounting": accounting,
        "tags": tags,
        "report_runner_blocks": reports,
        "report_sessions_lines": report_sessions,
        "work_commit_subjects": work_subjects,
        "tags_on_remote_dev": tags_on_remote_dev,
        "work_commits_on_remote_dev": work_on_remote_dev,
        "state_integrated": {str(s["n"]): s.get("integrated") for s in st.get("sessions", [])},
        "commit_subjects": subjects,
        "pauses": [[p["start"] - START, p["end"] - START, p["reason"]] for p in st.get("pauses", [])],
        "events": sorted({e["kind"] for e in st.get("events", [])}),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--json", type=Path, help="also write the results here")
    ap.add_argument("--point", choices=POINTS, action="append", help="one kill point (default: all)")
    a = ap.parse_args(argv)
    results = [drill(p) for p in (a.point or POINTS)]
    text = json.dumps(results, indent=1, sort_keys=True) + "\n"
    if a.json:
        a.json.write_text(text, encoding="utf-8")
    print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
