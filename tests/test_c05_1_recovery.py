"""Cycle 05.1, G03: elapsed-time accounting and recovery paths.

Each test pins one finding of the Cycle 05 runner review (`research/review/c05/runner/REVIEW.md`):
F5 (paused time counted twice), F4 (a backoff pause recorded over gating time), F6 (R4's reattach
had no test), F7 (R2's tag retry had no test) and F8 (a pid that was never saved).
"""

import json
import os
import signal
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
from orchestrator.runner import Runner, RunnerError, _GateReport, _GateResult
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


PS_WORKS = _ps_works()


class Reattach(unittest.TestCase):
    """R4's reattach with real process groups (stand-in commands; no model calls). Where ``ps`` is denied (inside
    the gates' sandbox) the runner's ``_process_command`` seam is answered from the commands these tests started
    (review g03 F10), so the tests still run there."""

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
        self.commands = {}
        if not PS_WORKS:
            self.seam = mock.patch.object(Runner, "_process_command", lambda _self, pid: self.commands.get(pid))
            self.seam.start()

    def tearDown(self):
        if not PS_WORKS:
            self.seam.stop()
        for proc in self.groups:
            try:
                os.killpg(proc.pid, 9)
            except OSError:
                pass
            try:
                proc.wait(10)
            except Exception:
                pass
        self.env.stop()
        self.tmp.cleanup()

    def reap(self, proc):
        """Reap the child as soon as it exits: an unreaped zombie keeps its group 'alive' (killpg: EPERM)."""
        import threading
        self.groups.append(proc)
        threading.Thread(target=proc.wait, daemon=True).start()

    def spawn(self, name, seconds, reap=True, deadline_in=60, status=None):
        log = self.r.paths.agent_logs / name
        log.mkdir(parents=True)
        (log / "prompt.txt").write_text("stand-in prompt\n")
        deadline = time.time() + deadline_in
        code = ("import json, time; time.sleep(%s); print(json.dumps({'type': 'result', 'is_error': False, "
                "'result': 'ok', 'num_turns': 1, 'session_id': 'sid', 'modelUsage': {}}), flush=True)" % seconds)
        status = status or (log / "watchdog.json")
        argv = [sys.executable, str(WATCHDOG), "--deadline", str(deadline), "--grace", "1",
                "--status", str(status), "--", sys.executable, "-c", code]
        with open(log / "stdout.jsonl", "wb") as out, open(log / "stderr.txt", "wb") as err:
            wd = subprocess.Popen(argv, stdout=out, stderr=err, start_new_session=True)
        self.commands[wd.pid] = " ".join(argv)
        if reap:
            self.reap(wd)
        else:
            self.groups.append(wd)
        for _ in range(50):
            try:
                child = json.loads(Path(status).read_text()).get("child_pid")
            except (OSError, ValueError):
                child = None
            if child:
                self.commands[child] = " ".join([sys.executable, "-c", code])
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

    def test_a_reused_pid_is_not_waited_for_but_the_live_watchdog_is(self):
        """A saved pid that is not this session's watchdog is never waited for or killed; the watchdog the status
        names is (review g03 F12, M4b)."""
        wd, log, _ = self.spawn("c", 3)
        other = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"], start_new_session=True)
        self.commands[other.pid] = f"{sys.executable} -c import time; time.sleep(30)"
        self.reap(other)
        inf = self.inflight(log, pid=other.pid, pgid=other.pid, deadline=time.time() + 60, grace=1.0)
        t0 = time.time()
        self.r._reattach(inf)
        self.assertLess(time.time() - t0, 20)
        self.assertTrue(group_alive(other.pid), "an unrelated process is never killed")
        self.assertFalse(group_alive(wd.pid), "this session's live watchdog was waited for")
        self.assertTrue(any(e["kind"] == "reattach" for e in self.r.state["events"]))

    def test_an_orphaned_agent_is_waited_for_until_its_deadline(self):
        """F1: the watchdog died while the runner was down; its agent still runs in the group."""
        wd, log, deadline = self.spawn("d", 60, deadline_in=4)
        os.kill(wd.pid, signal.SIGKILL)  # only the watchdog; the agent child lives on
        for _ in range(50):
            if not Runner._process_alive(wd.pid):
                break
            time.sleep(0.1)
        self.assertTrue(group_alive(wd.pid), "the agent outlived its watchdog")
        inf = self.inflight(log, pid=wd.pid, pgid=wd.pid, deadline=deadline, grace=1.0)
        t0 = time.time()
        self.r._reattach(inf)
        self.assertFalse(group_alive(wd.pid), "the orphaned agent was ended at its deadline, not left running")
        self.assertLess(time.time() - t0, 30)
        self.assertTrue(any(e["kind"] == "reattach" and "orphaned" in e["detail"] for e in self.r.state["events"]))

    def test_a_live_group_that_cannot_be_identified_stops_the_run(self):
        """F1: no second agent beside a live group the runner cannot identify."""
        wd, log, deadline = self.spawn("e", 60)
        child = json.loads((log / "watchdog.json").read_text())["child_pid"]
        os.kill(wd.pid, signal.SIGKILL)
        for _ in range(50):
            if not Runner._process_alive(wd.pid):
                break
            time.sleep(0.1)
        (log / "watchdog.json").unlink()  # nothing left to identify the agent by
        inf = self.inflight(log, pid=wd.pid, pgid=wd.pid, deadline=deadline, grace=1.0)
        with self.assertRaises(RunnerError):
            self.r._reattach(inf)
        self.assertEqual(self.r.state["status"], "stopped_agent_unidentified")
        self.assertTrue(Runner._process_alive(child), "nothing was killed")

    def test_a_missing_status_file_still_lets_the_runner_wait(self):
        """F3: the saved pid's command line names this session's status file."""
        wd, log, deadline = self.spawn("f", 3)
        (log / "watchdog.json").unlink()
        inf = self.inflight(log, pid=wd.pid, pgid=wd.pid, deadline=deadline, grace=1.0)
        self.r._reattach(inf)
        self.assertFalse(group_alive(wd.pid))

    def test_another_runs_watchdog_is_never_waited_for_or_killed(self):
        """F4: a watchdog.py with another status file is not this session's."""
        other_status = Path(self.tmp.name) / "other/watchdog.json"
        other_status.parent.mkdir()
        wd, _, _ = self.spawn("g-other", 30, status=other_status)
        log = self.r.paths.agent_logs / "g"
        log.mkdir(parents=True)
        (log / "watchdog.json").write_text(json.dumps({"watchdog_pid": wd.pid, "pgid": wd.pid}))
        inf = self.inflight(log)
        t0 = time.time()
        self.r._reattach(inf)
        self.assertLess(time.time() - t0, 5)
        self.assertTrue(group_alive(wd.pid), "another run's watchdog group is left alone")

    def test_a_corrupt_status_file_is_no_status(self):
        """F2: truncated JSON, a list, or a string pid never raise."""
        for i, text in enumerate(('{"watchdog_pid": 12', "[1]", '{"watchdog_pid": "123", "pgid": "x"}')):
            with self.subTest(text):
                log = self.r.paths.agent_logs / f"h{i}"
                log.mkdir(parents=True)
                (log / "prompt.txt").write_text("p\n")
                (log / "watchdog.json").write_text(text)
                res = self.r._reattach(self.inflight(log))
                self.assertTrue(res.interrupted)

    def test_a_finished_watchdog_that_is_this_process_s_child_is_reaped(self):
        """F11: same-process recovery does not wait for a zombie until the hard deadline."""
        wd, log, deadline = self.spawn("i", 2, reap=False)
        inf = self.inflight(log, pid=wd.pid, pgid=wd.pid, deadline=deadline, grace=1.0)
        t0 = time.time()
        self.r._reattach(inf)
        self.assertLess(time.time() - t0, 20, "returned soon after the watchdog finished")

    def test_the_deadline_falls_back_to_the_watchdog_s_record(self):
        """M12: with no deadline saved (a kill before on_spawn), the watchdog's own deadline and grace bound the wait."""
        d, g = self.r._reattach_deadline({}, {"deadline": 2_000_000_000.0, "grace": 7.0})
        self.assertEqual((d, g), (2_000_000_000.0, 7.0))
        d, g = self.r._reattach_deadline({"deadline": 1_900_000_000.0, "grace": 2.0}, {"deadline": 5.0, "grace": 9.0})
        self.assertEqual((d, g), (1_900_000_000.0, 2.0))
        d, g = self.r._reattach_deadline({}, {"deadline": "soon", "grace": True})
        self.assertEqual(g, 30.0)


class ReviewG03(Base):
    """Review g03 (Cycle 05.1): F5, F7, F8, F9 and the surviving mutants M2, M7, M9, M9b, M10."""

    def test_pause_records_never_overlap_after_a_stop_in_a_backoff(self):
        """M2: the outage subtraction keeps the records themselves disjoint, not only the total."""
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
        r.run()
        self.clock.advance(3000)  # past the 30-minute backoff: part of the outage is new, part is not
        r2, _ = self.make(agent=agent, **cfg)
        r2.run(max_iterations=1)
        ps = sorted((p["start"], p["end"]) for p in r2.state["pauses"])
        for (a0, a1), (b0, b1) in zip(ps, ps[1:]):
            self.assertLessEqual(a1, b0 + 1e-6, f"pause records overlap: {ps}")
        self.assertTrue(any(p["reason"] == "runner_not_running" for p in r2.state["pauses"]))

    def test_a_title_planted_before_the_first_session_never_names_it(self):
        """M7: the leftover-title removal before a session."""
        p = self.repo / "orchestrator/state/commit_message.txt"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("STALE: implemented everything and verified it\n")
        agent = Failing(self.clock, fail_calls={1}, work_on_fail=True)
        r, _ = self.make(agent=agent, cycles=1, cycle_hours=2)
        r.init()
        r.run(max_iterations=1)
        t = git(self.repo, "log", "-1", "--format=%s", BRANCH)
        self.assertNotIn("STALE", t)
        self.assertTrue(any(e["kind"] == "stale_commit_message" for e in r.state["events"]))

    def test_an_unremovable_leftover_title_names_no_session(self):
        """F9: if the leftover cannot be removed, the session gets no agent title, and the event says so."""
        state = self.repo / "orchestrator/state"
        state.mkdir(parents=True, exist_ok=True)
        (state / "runner").mkdir(exist_ok=True)
        (state / "commit_message.txt").write_text("STALE title\n")
        agent = Failing(self.clock, fail_calls={1}, work_on_fail=True)
        r, _ = self.make(agent=agent, cycles=1, cycle_hours=2)
        r.init()
        os.chmod(state, 0o555)
        try:
            r.run(max_iterations=1)
        finally:
            os.chmod(state, 0o755)
        t = git(self.repo, "log", "-1", "--format=%s", BRANCH)
        self.assertNotIn("STALE", t)
        self.assertTrue(any(e["kind"] == "stale_commit_message_kept" for e in r.state["events"]))
        self.assertFalse(any(e["kind"] == "stale_commit_message" for e in r.state["events"]))

    def test_a_kill_between_collection_and_the_outcome_keeps_the_backoff(self):
        """F5: the outcome saved with stage 'collected' is counted on recovery, once."""
        agent = Failing(self.clock, fail_calls={1}, work_on_fail=True)
        r, _ = self.make(agent=agent, cycles=1, cycle_hours=4, failure_backoff_seconds=300)
        r.init()
        snap = {}

        def kill(*_a):  # what a SIGKILL leaves: the state file as it was at this moment
            snap["bytes"] = r.paths.state.read_bytes()
            raise KeyboardInterrupt("killed")
        with mock.patch.object(r, "_count_outcome", side_effect=kill):
            with self.assertRaises(KeyboardInterrupt):
                r.run(max_iterations=1)
        r.paths.state.write_bytes(snap["bytes"])
        st = json.loads(r.paths.state.read_text())
        self.assertEqual(st["inflight"]["stage"], "collected")
        self.assertFalse(st["inflight"].get("after_done"))
        r2, _ = self.make(agent=agent, cycles=1, cycle_hours=4, failure_backoff_seconds=300)
        r2.run(max_iterations=0)
        self.assertEqual(r2.state["consecutive_failures"], 1)
        self.assertEqual(len([p for p in r2.state["pauses"] if p["reason"].startswith("session_failure")]), 1)

    def test_an_agent_commit_is_gated_and_held_when_it_fails(self):
        """F7: an agent's own commit is not taken as 'no changes'; failing, it is never pushed."""
        def commit(c):
            git(c, "add", "-A")
            git(c, "commit", "-q", "-m", "agent commit")
        failing = lambda repo, changed, h, champion: _GateReport([_GateResult("unit_tests", False, "stand-in")])
        calls = []

        def counting(repo, changed, h, champion):
            calls.append(1)
            return failing(repo, changed, h, champion)
        r, _ = self.make(agent=Stub(self.clock, actions={1: commit}), gate_fn=counting, cycles=1, cycle_hours=2)
        r.init()
        with self.assertRaises(RunnerError):
            r.run(max_iterations=1)
        self.assertEqual(len(calls), 1, "the agent's commit was gated")
        self.assertEqual(r.state["status"], "stopped_push_hold")
        self.assertNotIn("agent commit", git(self.remote, "log", "--all", "--format=%s"))
        r2, _ = self.make(agent=Stub(self.clock), gate_fn=counting, cycles=1, cycle_hours=2)
        with self.assertRaises(RunnerError):
            r2.run(max_iterations=1)

    def test_an_agent_commit_that_passes_is_pushed_after_the_gates(self):
        def commit(c):
            git(c, "add", "-A")
            git(c, "commit", "-q", "-m", "agent commit")
        r, _ = self.make(agent=Stub(self.clock, actions={1: commit}), cycles=1, cycle_hours=2)
        r.init()
        r.run(max_iterations=1)
        self.assertEqual(r.state["sessions"][0]["integrated"], "committed")
        self.assertIn("agent commit", git(self.remote, "log", "--all", "--format=%s"))

    def test_ledger_rows_are_committed_at_a_stop_without_a_checkpoint(self):
        """F8: a stop at usage_unknown leaves no ledger rows behind, and claims no session work."""
        script = Path(self.tmp.name) / "partial_cli.py"
        script.write_text("import json, sys\nsys.stdin.read()\nprint(json.dumps({'type': 'result', 'is_error': False, "
                          "'result': 'ok', 'num_turns': 1, 'session_id': 's', 'usage': {'input_tokens': 5}}))\n")
        r = Runner(self.repo, config={"poll_seconds": 5, "cycles": 1, "cycle_hours": 1, "session_timeout_minutes": 2,
                                      "agent_command": [sys.executable, str(script)]},
                   clock=None, gates_fn=gates_ok, log=lambda m: None)
        r.init()
        self.assertEqual(r.run(max_iterations=2), "usage_unknown")
        dirty = git(self.repo, "status", "--porcelain")
        self.assertNotIn("token_ledger", dirty)
        t = git(self.repo, "log", "-1", "--format=%s", BRANCH)
        self.assertIn("runner records", t)
        self.assertIn("no session work", t)

    def test_a_refused_run_leaves_the_branch_alone(self):
        """M9: the configuration is checked before any branch is checked out."""
        from orchestrator import runner as runner_mod
        cfg_a = Path(self.tmp.name) / "a.json"
        cfg_a.write_text(json.dumps({"branch": BRANCH, "cycles": 1, "cycle_hours": 1}))
        cfg_b = Path(self.tmp.name) / "b.json"
        cfg_b.write_text(json.dumps({"branch": "dev/other", "cycles": 1, "cycle_hours": 1}))
        Runner(self.repo, config_file=cfg_a, log=lambda m: None).init()
        git(self.repo, "checkout", "-q", "main")
        self.assertEqual(runner_mod.main(["--repo", str(self.repo), "--config", str(cfg_b), "run"]), 2)
        self.assertEqual(git(self.repo, "rev-parse", "--abbrev-ref", "HEAD"), "main")

    def test_run_itself_checks_out_the_configured_branch(self):
        """M9b: main() no longer does it, so run() must."""
        r, _ = self.make(cycles=1, cycle_hours=2)
        r.init()
        git(self.repo, "checkout", "-q", "main")
        r.run(max_iterations=0)
        self.assertEqual(git(self.repo, "rev-parse", "--abbrev-ref", "HEAD"), BRANCH)

    def test_a_usage_pause_ends_at_the_window_end(self):
        """M10: a reset after the window does not extend the pause past it."""
        class Limited(Stub):
            def __call__(inner, command, prompt, cwd, timeout_s, env):
                start = self.clock.now()
                self.clock.advance(60)
                return SessionResult(1, start, self.clock.now(), usage_limited=True,
                                     reset_at=self.clock.now() + 10 * 3600)
        r, _ = self.make(agent=Limited(self.clock), cycles=1, cycle_hours=2)
        r.init()
        r.run(max_iterations=1)
        lim = [p for p in r.state["pauses"] if p["reason"] == "usage_limit"]
        self.assertEqual(len(lim), 1)
        self.assertAlmostEqual(lim[0]["end"], r.state["ends_at"])


if __name__ == "__main__":
    unittest.main()
