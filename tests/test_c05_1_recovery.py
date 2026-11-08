"""Cycle 05.1, G03: elapsed-time accounting and recovery paths.

Each test pins one finding of the Cycle 05 runner review (`research/review/c05/runner/REVIEW.md`):
F5 (paused time counted twice), F4 (a backoff pause recorded over gating time), F6 (R4's reattach
had no test), F7 (R2's tag retry had no test) and F8 (a pid that was never saved).
"""

import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from orchestrator.agent import SessionResult, group_alive, kill_group
from orchestrator.clock import FakeClock
from orchestrator.gitops import GitError
from orchestrator.runner import Runner, _GateReport, _GateResult
from tests.helpers import git
from tests.test_runner_v2 import BRANCH, Base, Stub, gates_ok

WATCHDOG = Path(__file__).resolve().parents[1] / "orchestrator/watchdog.py"


class Failing:
    """Fails (exit 1) on the calls in ``fail_calls``; otherwise works for ``ok_minutes``."""

    def __init__(self, clock, fail_calls=None, seconds=2, ok_minutes=60, on_call=None, work_on_fail=False):
        self.clock, self.calls, self.fail_calls, self.seconds, self.ok_minutes = clock, 0, fail_calls, seconds, ok_minutes
        self.on_call, self.work_on_fail = on_call, work_on_fail

    def __call__(self, command, prompt, cwd, timeout_s, env):
        self.calls += 1
        start = self.clock.now()
        fail = self.fail_calls is None or self.calls in self.fail_calls
        self.clock.advance(self.seconds if fail else min(self.ok_minutes * 60, timeout_s))
        if not fail or self.work_on_fail:
            (Path(cwd) / "work").mkdir(exist_ok=True)
            (Path(cwd) / f"work/s{self.calls:03d}.txt").write_text("work\n")
        if self.on_call:
            self.on_call(self.calls, Path(cwd))
        return SessionResult(1 if fail else 0, start, self.clock.now(),
                             usage={"input_tokens": 0 if fail else 10, "output_tokens": 0 if fail else 1})


def union_seconds(intervals):
    total, cur = 0.0, None
    for a, b in sorted(intervals):
        if cur is None or a > cur[1]:
            if cur:
                total += cur[1] - cur[0]
            cur = [a, b]
        else:
            cur[1] = max(cur[1], b)
    return total + (cur[1] - cur[0] if cur else 0.0)


class PausedTime(Base):
    def test_an_outage_during_a_backoff_is_not_counted_twice(self):
        """F5: a stop during a failure backoff, then a relaunch after more than the heartbeat gap."""
        stop_flag = self.repo / "orchestrator/state/runner/STOP"

        def on_call(n, cwd):
            if n == 1:
                stop_flag.parent.mkdir(parents=True, exist_ok=True)
                stop_flag.write_text("stop\n")

        agent = Failing(self.clock, fail_calls={1}, on_call=on_call, work_on_fail=True)
        cfg = {"cycles": 1, "cycle_hours": 4, "poll_seconds": 300, "failure_backoff_seconds": 1800,
               "heartbeat_gap_seconds": 600, "final_push_backoff_seconds": 5}
        r, _ = self.make(agent=agent, **cfg)
        r.init()
        self.assertEqual(r.run(), "stopped")
        self.clock.advance(1500)  # relaunched 25 min later, inside the 30-min backoff
        r2, _ = self.make(agent=agent, **cfg)
        r2.run(max_iterations=1)
        now = self.clock.now()
        acct = r2.cycle_accounting(1, until=now)
        pauses = [(p["start"], min(p["end"], now)) for p in r2.state["pauses"]]
        self.assertLessEqual(acct["active_seconds"] + acct["paused_seconds"], acct["wall_seconds"] + 1e-6)
        self.assertAlmostEqual(acct["paused_seconds"], union_seconds(pauses), delta=1e-6)
        self.assertGreaterEqual(acct["idle_seconds"], 0.0)

    def test_overlapping_pause_records_are_counted_once(self):
        """F5, accounting side: cycle_accounting sums the union of pause intervals."""
        r, _ = self.make(cycles=1, cycle_hours=4)
        r.init()
        s = r.state["started_at"]
        r.state["pauses"] = [{"start": s + 100, "end": s + 1000, "reason": "a"},
                             {"start": s + 500, "end": s + 2000, "reason": "b"},
                             {"start": s + 1500, "end": s + 1800, "reason": "c"}]
        acct = r.cycle_accounting(1, until=s + 4 * 3600)
        self.assertAlmostEqual(acct["paused_seconds"], 1900.0)

    def test_paused_time_never_overlaps_active_time(self):
        """Active and paused time are disjoint, so their sum stays within the wall."""
        r, _ = self.make(cycles=1, cycle_hours=4)
        r.init()
        s = r.state["started_at"]
        r.state["sessions"] = [{"n": 1, "cycle": 1, "started_at": s, "ended_at": s + 1000}]
        r.state["pauses"] = [{"start": s + 500, "end": s + 1500, "reason": "overlaps the session"}]
        acct = r.cycle_accounting(1, until=s + 2000)
        self.assertAlmostEqual(acct["active_seconds"], 1000.0)
        self.assertAlmostEqual(acct["paused_seconds"], 500.0)
        self.assertAlmostEqual(acct["idle_seconds"], 500.0)

    def test_a_failure_backoff_pause_starts_after_the_gates(self):
        """F4: the backoff is not recorded over the time the runner spends gating."""
        ends = []

        def slow_gates(repo, changed, h, champion):
            self.clock.advance(330)  # gating takes 5.5 minutes, as it did live
            ends.append(self.clock.now())
            return _GateReport([_GateResult("unit_tests", True, "stand-in")])

        agent = Failing(self.clock, fail_calls={1}, work_on_fail=True)
        r, _ = self.make(agent=agent, gate_fn=slow_gates, cycles=1, cycle_hours=4, failure_backoff_seconds=300)
        r.init()
        r.run(max_iterations=1)
        fails = [p for p in r.state["pauses"] if p["reason"].startswith("session_failure")]
        self.assertEqual(len(fails), 1)
        self.assertGreaterEqual(fails[0]["start"], ends[0])
        self.assertAlmostEqual(fails[0]["end"] - fails[0]["start"], 300.0)
        self.assertAlmostEqual(r.state["paused_until"], fails[0]["end"])

    def test_a_backoff_noted_before_a_crash_still_starts_after_recovery(self):
        """A runner killed between the gates and the backoff starts the backoff when it resumes."""
        agent = Failing(self.clock, fail_calls={1}, work_on_fail=True)
        r, _ = self.make(agent=agent, cycles=1, cycle_hours=4, failure_backoff_seconds=300)
        r.init()
        real = r._start_backoff

        def crash():
            raise KeyboardInterrupt("killed")

        with mock.patch.object(r, "_start_backoff", crash):
            with self.assertRaises(KeyboardInterrupt):
                r.run(max_iterations=1)
        st = json.loads(r.paths.state.read_text())
        self.assertTrue(st.get("pending_backoff"), "the backoff is on disk before it starts")
        self.assertIsNotNone(real)
        self.clock.advance(60)
        r2, _ = self.make(agent=agent, cycles=1, cycle_hours=4, failure_backoff_seconds=300)
        r2.run(max_iterations=0)
        fails = [p for p in r2.state["pauses"] if p["reason"].startswith("session_failure")]
        self.assertEqual(len(fails), 1)
        self.assertFalse(r2.state.get("pending_backoff"))


class TagRetry(Base):
    def test_a_failed_tag_push_is_queued_and_delivered_later(self):
        """F7: R2's tag retry is checked on the remote, not only in the state."""
        r, agent = self.make(cycles=1, cycle_hours=1, final_push_attempts=2)
        r.init()
        with mock.patch.object(r.git, "ensure_tag", side_effect=GitError("tag tbs-cycle-01 push failed: network")):
            self.assertEqual(r.run(), "completed")
        self.assertEqual([t["tag"] for t in r.state["pending_tags"]], ["tbs-cycle-01"])
        self.assertEqual(r.state["delivery"], "pending")
        cp = r.state["cycles"]["1"]["checkpoint_commit"]
        r2, _ = self.make(agent=agent, cycles=1, cycle_hours=1, final_push_attempts=2)
        self.assertEqual(r2.run(), "completed")
        self.assertEqual(r2.state["pending_tags"], [])
        self.assertEqual(git(self.remote, "rev-parse", "refs/tags/tbs-cycle-01^{commit}"), cp)
        self.assertEqual(r2.state["delivery"], "verified")


def _ps_works() -> bool:
    try:
        return subprocess.run(["ps", "-o", "pid=", "-p", str(os.getpid())], capture_output=True).returncode == 0
    except OSError:
        return False


@unittest.skipUnless(_ps_works(), "ps cannot run here (inside the gates' sandbox); the runner itself runs unsandboxed")
class Reattach(unittest.TestCase):
    """F6 and F8 with a real watchdog process group (no model calls; a stand-in command)."""

    def setUp(self):
        self.env = mock.patch.dict(os.environ, {}, clear=False)
        self.env.start()
        os.environ.pop("TBS_RUNNER_CHILD", None)
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name) / "work"
        self.repo.mkdir()
        git(self.repo, "init", "-q", "-b", "main")
        for k, v in (("user.email", "t@example.com"), ("user.name", "T"), ("commit.gpgsign", "false")):
            git(self.repo, "config", k, v)
        (self.repo / ".gitignore").write_text("orchestrator/state/\n")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "seed")
        self.r = Runner(self.repo, config={"cycles": 1, "cycle_hours": 1}, log=lambda m: None)
        self.r.init()
        self.groups = []

    def tearDown(self):
        for proc in self.groups:
            try:
                os.killpg(proc.pid, 9)
            except OSError:
                pass
            proc.wait(10)
        self.env.stop()
        self.tmp.cleanup()

    def reap(self, proc):
        """Reap the child as soon as it exits: an unreaped zombie keeps its group 'alive' (killpg: EPERM)."""
        import threading
        self.groups.append(proc)
        threading.Thread(target=proc.wait, daemon=True).start()

    def spawn(self, name, seconds):
        log = self.r.paths.agent_logs / name
        log.mkdir(parents=True)
        (log / "prompt.txt").write_text("stand-in prompt\n")
        deadline = time.time() + 60
        code = ("import json, time; time.sleep(%s); print(json.dumps({'type': 'result', 'is_error': False, "
                "'result': 'ok', 'num_turns': 1, 'session_id': 'sid', 'modelUsage': {}}), flush=True)" % seconds)
        wd = subprocess.Popen([sys.executable, str(WATCHDOG), "--deadline", str(deadline), "--grace", "1",
                               "--status", str(log / "watchdog.json"), "--", sys.executable, "-c", code],
                              stdout=open(log / "stdout.jsonl", "wb"), stderr=open(log / "stderr.txt", "wb"),
                              start_new_session=True)
        self.reap(wd)
        for _ in range(50):
            if (log / "watchdog.json").exists() and json.loads((log / "watchdog.json").read_text()).get("child_pid"):
                break
            time.sleep(0.1)
        return wd, log, deadline

    def inflight(self, log, **extra):
        inf = {"n": 1, "cycle": 1, "mode": "tbs", "invocation_id": "x/s0001", "session_id": "sid", "stage": "agent",
               "started_at": time.time() - 1, "budget_s": 60, "log_dir": str(log), **extra}
        self.r.state["inflight"] = inf
        return inf

    def test_a_resumed_runner_waits_for_its_live_agent_group(self):
        wd, log, deadline = self.spawn("a", 3)
        inf = self.inflight(log, pid=wd.pid, pgid=wd.pid, deadline=deadline, grace=1.0)
        res = self.r._reattach(inf)
        self.assertFalse(group_alive(wd.pid), "the reattach returned only after the group ended")
        self.assertEqual(res.exit_code, 0)
        self.assertTrue(any(e["kind"] == "reattach" for e in self.r.state["events"]))

    def test_an_unsaved_pid_is_found_in_the_watchdog_status(self):
        """F8: a kill between the spawn and on_spawn's save leaves no pid in the state."""
        wd, log, _ = self.spawn("b", 3)
        inf = self.inflight(log)  # stage agent, no pid
        self.r._reattach(inf)
        self.assertFalse(group_alive(wd.pid), "the agent group was waited for, not left running")

    def test_a_reused_pid_is_not_waited_for(self):
        """A pid in the state that is not this session's watchdog is never waited for."""
        _wd, log, _ = self.spawn("c", 1)
        other = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"], start_new_session=True)
        self.reap(other)
        inf = self.inflight(log, pid=other.pid, pgid=other.pid, deadline=time.time() + 60, grace=1.0)
        t0 = time.time()
        self.r._reattach(inf)
        self.assertLess(time.time() - t0, 10, "did not wait for an unrelated process")
        self.assertTrue(group_alive(other.pid), "an unrelated process is never killed")


if __name__ == "__main__":
    unittest.main()
