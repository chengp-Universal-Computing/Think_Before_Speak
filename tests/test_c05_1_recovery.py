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
            self.seam2 = mock.patch.object(Runner, "_all_processes", lambda _self: self.fake_ps())
            self.seam2.start()

    def fake_ps(self):
        out = []
        for pid, cmd in self.commands.items():
            try:
                out.append((pid, os.getpgid(pid), cmd))
            except OSError:
                pass
        return out

    def tearDown(self):
        if not PS_WORKS:
            self.seam.stop()
            self.seam2.stop()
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

    def test_a_leaderless_group_without_a_status_gets_the_agent_s_deadline(self):
        """The watchdog died and its status is gone; the group's members are in its session, so it is this
        session's agent: waited for to the saved deadline, then ended (round-1 F1; round 2 N1)."""
        wd, log, deadline = self.spawn("e", 60, deadline_in=4)
        child = json.loads((log / "watchdog.json").read_text())["child_pid"]
        os.kill(wd.pid, signal.SIGKILL)
        for _ in range(50):
            if not Runner._process_alive(wd.pid):
                break
            time.sleep(0.1)
        (log / "watchdog.json").unlink()
        inf = self.inflight(log, pid=wd.pid, pgid=wd.pid, deadline=deadline, grace=1.0)
        self.r._reattach(inf)
        self.assertFalse(group_alive(wd.pid))
        self.assertFalse(Runner._process_alive(child))

    def test_processes_a_finished_session_left_behind_are_ended_without_a_stop(self):
        """Round 2 N1: the watchdog exited normally, the agent too; a background job stays in the group."""
        log = self.r.paths.agent_logs / "s"
        log.mkdir(parents=True)
        (log / "prompt.txt").write_text("p\n")
        pidfile = Path(self.tmp.name) / "straggler.pid"
        code = ("import subprocess, sys; p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)']); "
                f"open({str(pidfile)!r}, 'w').write(str(p.pid))")
        argv = [sys.executable, str(WATCHDOG), "--deadline", str(time.time() + 60), "--grace", "1",
                "--status", str(log / "watchdog.json"), "--", sys.executable, "-c", code]
        with open(log / "stdout.jsonl", "wb") as out, open(log / "stderr.txt", "wb") as err:
            wd = subprocess.Popen(argv, stdout=out, stderr=err, start_new_session=True)
        self.commands[wd.pid] = " ".join(argv)
        self.reap(wd)
        for _ in range(100):
            if pidfile.exists() and json.loads((log / "watchdog.json").read_text()).get("state") == "exited":
                break
            time.sleep(0.1)
        straggler = int(pidfile.read_text())
        self.commands[straggler] = f"{sys.executable} -c import time; time.sleep(60)"
        for _ in range(50):
            if not Runner._process_alive(wd.pid):
                break
            time.sleep(0.1)
        self.assertTrue(group_alive(wd.pid), "the background job keeps the group alive")
        inf = self.inflight(log, pid=wd.pid, pgid=wd.pid, deadline=time.time() + 60, grace=1.0)
        t0 = time.time()
        self.r._reattach(inf)  # no RunnerError
        self.assertLess(time.time() - t0, 20)
        for _ in range(50):
            if not Runner._process_alive(straggler):
                break
            time.sleep(0.1)
        self.assertFalse(Runner._process_alive(straggler), "the leftover was ended, as a finishing session would")
        self.assertTrue(any("left in group" in e["detail"] for e in self.r.state["events"] if e["kind"] == "reattach"))

    def test_a_group_that_cannot_be_tied_to_the_session_stops_the_run(self):
        """A leaderless group whose members are in another session (the saved pid was reused by a group that
        setpgid made) cannot be identified: the run stops rather than start a second agent."""
        log = self.r.paths.agent_logs / "u"
        log.mkdir(parents=True)
        pidfile = Path(self.tmp.name) / "member.pid"
        code = ("import os, subprocess, sys; os.setpgid(0, 0); "
                "p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)']); "
                f"open({str(pidfile)!r}, 'w').write(str(p.pid))")
        leader = subprocess.Popen([sys.executable, "-c", code])
        leader.wait(30)
        member = int(pidfile.read_text())
        self.commands[member] = f"{sys.executable} -c import time; time.sleep(60)"
        try:
            self.assertTrue(group_alive(leader.pid))
            inf = self.inflight(log, pid=leader.pid, pgid=leader.pid, deadline=time.time() + 60, grace=1.0)
            with self.assertRaises(RunnerError):
                self.r._reattach(inf)
            self.assertEqual(self.r.state["status"], "stopped_agent_unidentified")
            self.assertTrue(Runner._process_alive(member), "nothing was killed")
        finally:
            try:
                os.killpg(leader.pid, 9)
            except OSError:
                pass

    def test_an_unreadable_command_line_is_not_taken_for_a_reused_pid(self):
        """Round 2 N7: a live process whose command cannot be read is not ruled out; the run stops."""
        wd, log, deadline = self.spawn("v", 30)
        inf = self.inflight(log, pid=wd.pid, pgid=wd.pid, deadline=deadline, grace=1.0)
        with mock.patch.object(Runner, "_process_command", lambda _self, pid: None):
            with self.assertRaises(RunnerError):
                self.r._reattach(inf)
        self.assertTrue(group_alive(wd.pid))

    def test_a_watchdog_is_found_by_its_status_file_when_nothing_was_saved(self):
        """Round 2 N7: no saved pid and no status file; the process list names this session's watchdog."""
        wd, log, _ = self.spawn("w", 3)
        (log / "watchdog.json").unlink()
        self.r._reattach(self.inflight(log))
        self.assertFalse(group_alive(wd.pid), "the watchdog found in the process list was waited for")

    def test_an_orphan_gets_sigint_at_its_deadline_and_the_grace_before_it_is_ended(self):
        """Round 2 N9 and the M4 mutant: SIGINT at the deadline, the end only after the grace."""
        code = "import signal, time; signal.signal(signal.SIGINT, signal.SIG_IGN); time.sleep(120)"
        log = self.r.paths.agent_logs / "x"
        log.mkdir(parents=True)
        (log / "prompt.txt").write_text("p\n")
        deadline = time.time() + 2
        argv = [sys.executable, str(WATCHDOG), "--deadline", str(time.time() + 600), "--grace", "1",
                "--status", str(log / "watchdog.json"), "--", sys.executable, "-c", code]
        with open(log / "stdout.jsonl", "wb") as out, open(log / "stderr.txt", "wb") as err:
            wd = subprocess.Popen(argv, stdout=out, stderr=err, start_new_session=True)
        self.commands[wd.pid] = " ".join(argv)
        self.reap(wd)
        for _ in range(50):
            try:
                child = json.loads((log / "watchdog.json").read_text()).get("child_pid")
            except (OSError, ValueError):
                child = None
            if child:
                self.commands[child] = f"{sys.executable} -c {code}"
                break
            time.sleep(0.1)
        os.kill(wd.pid, signal.SIGKILL)
        for _ in range(50):
            if not Runner._process_alive(wd.pid):
                break
            time.sleep(0.1)
        sent = []
        real_killpg = os.killpg
        clock = self.r.clock

        def spy(pgid, sig):
            sent.append((sig, clock.now()))
            return real_killpg(pgid, sig)
        inf = self.inflight(log, pid=wd.pid, pgid=wd.pid, deadline=deadline, grace=3.0)
        with mock.patch("orchestrator.runner.os.killpg", spy), mock.patch("orchestrator.agent.os.killpg", spy):
            self.r._reattach(inf)
        sigs = [s for s, _t in sent if s != 0]
        self.assertEqual(sigs[0], signal.SIGINT, sent)
        t_int = next(t for s, t in sent if s == signal.SIGINT)
        t_term = next(t for s, t in sent if s == signal.SIGTERM)
        self.assertGreaterEqual(t_int, deadline - 0.01)
        self.assertGreaterEqual(t_term - t_int, 3.0 - 0.01, "the grace passed before the group was ended")
        self.assertFalse(group_alive(wd.pid))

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


class ReviewG03Round2(Base):
    """Review g03 round 2 (Cycle 05.1): N2, N3, N4, N5 and the missing tests of N8."""

    def test_the_runner_s_own_records_commit_is_not_taken_for_agent_commits(self):
        """N2: a stop while a session is in flight commits the runner's ledger rows; the session's later gates
        failing must not raise a push hold."""
        calls = []

        def gates(root, changed, h, champion):
            calls.append(1)
            if len(calls) <= 3:
                raise ValueError("the gate process could not start")
            return _GateReport([_GateResult("unit_tests", False, "stand-in")])
        r, _ = self.make(gate_fn=gates, cycles=1, cycle_hours=4, max_runner_errors=3, failure_backoff_seconds=1)
        r.init()
        self.assertEqual(r.run(max_iterations=1), "stopped_error")
        self.assertIn("runner records", git(self.repo, "log", "-1", "--format=%s", BRANCH))
        r2, _ = self.make(gate_fn=gates, cycles=1, cycle_hours=4, max_runner_errors=3, failure_backoff_seconds=1)
        r2.run(max_iterations=0)
        self.assertNotEqual(r2.state.get("status"), "stopped_push_hold")
        self.assertFalse(r2.state.get("push_hold"))
        self.assertEqual(r2.state["sessions"][0]["integrated"], "candidate")

    def test_a_released_hold_is_not_raised_again(self):
        """N2: a person resolves the commits and runs release-hold; recovery does not hold again."""
        def commit(c):
            git(c, "add", "-A")
            git(c, "commit", "-q", "-m", "agent commit")
        failing = lambda root, changed, h, champion: _GateReport([_GateResult("unit_tests", False, "stand-in")])
        r, _ = self.make(agent=Stub(self.clock, actions={1: commit}), gate_fn=failing, cycles=1, cycle_hours=4)
        r.init()
        with self.assertRaises(RunnerError):
            r.run(max_iterations=1)
        r2, _ = self.make(gate_fn=failing, cycles=1, cycle_hours=4)
        with self.assertRaises(RunnerError):
            r2.release_hold("")
        out = r2.release_hold("moved the agent commit to a candidate branch by hand")
        self.assertEqual(out["status"], "stopped")
        r3, _ = self.make(gate_fn=failing, cycles=1, cycle_hours=4)
        r3.run(max_iterations=0)
        self.assertFalse(r3.state.get("push_hold"))
        self.assertTrue(any(e["kind"] == "push_hold_released" for e in r3.state["events"]))

    def test_a_path_found_nowhere_is_reported_by_stage(self):
        """N3: a wrongly named path is a problem, not a silent no-op."""
        from orchestrator.gitops import Git
        problems = Git(self.repo).stage(["no/such/file.txt"])
        self.assertEqual(len(problems), 1)
        self.assertIn("not in the working tree or the index", problems[0])

    def test_a_session_never_gets_a_budget_past_the_window_end(self):
        """N4: closing a cycle takes time; the next session's budget is sized from a fresh clock."""
        seen = []

        def slow_gates(root, changed, h, champion):
            self.clock.advance(1500)  # the checkpoint's gating
            return _GateReport([_GateResult("unit_tests", True, "stand-in")])
        agent = Failing(self.clock, fail_calls=set(), ok_minutes=50)
        r, _ = self.make(agent=agent, gate_fn=slow_gates, cycles=2, cycle_hours=1, session_timeout_minutes=60,
                         min_session_minutes=5)
        r.init()
        real = r._one_session

        def capture(k, budget):
            seen.append((self.clock.now(), budget))
            return real(k, budget)
        with mock.patch.object(r, "_one_session", capture):
            r.run()
        for now, budget in seen:
            self.assertLessEqual(now + budget, r.state["ends_at"] + 1e-6)

    def test_a_stale_clock_never_sizes_a_session_past_the_window_end(self):
        """Round 3 L2: the previous cycle's checkpoint gating (25 min) runs in the same loop pass that sizes the
        next session; sized from the clock read at the start of that pass, the session would end 20 min late."""
        n = []

        def gates(root, changed, h, champion):
            n.append(1)
            if len(n) == 2:  # the checkpoint of cycle 1 (session 2 failed with no work, so its ledger rows wait)
                self.clock.advance(1500)
            return _GateReport([_GateResult("unit_tests", True, "stand-in")])
        # session 1 works 50 min; session 2 fails at once inside cycle 1 (its ledger rows wait for the checkpoint);
        # cycle 1's checkpoint gates them (25 min) in the pass that then sizes session 3
        agent = Failing(self.clock, fail_calls={2}, ok_minutes=50)
        r, _ = self.make(agent=agent, gate_fn=gates, cycles=2, cycle_hours=1, session_timeout_minutes=60,
                         failure_backoff_seconds=120)
        r.init()
        seen = []
        real = r._one_session

        def capture(k, budget):
            seen.append((k, self.clock.now(), budget))
            return real(k, budget)
        with mock.patch.object(r, "_one_session", capture):
            r.run(max_iterations=3)
        third = [x for x in seen if x[0] == 2]
        self.assertTrue(third, seen)
        for _k, now, budget in seen:
            self.assertLessEqual(now + budget, r.state["ends_at"] + 1e-6, seen)

    def test_agent_commits_before_a_records_commit_stay_gated_and_unpushed(self):
        """Round 3 L1: an agent commits, then gating fails to start three times (stopped_error and a records
        commit); the agent's commit is neither pushed at the stop nor taken for runner work."""
        calls = []

        def gates(root, changed, h, champion):
            calls.append(1)
            if len(calls) <= 3:
                raise ValueError("the gate process could not start")
            return _GateReport([_GateResult("unit_tests", False, "stand-in")])

        def commit(c):
            git(c, "add", "-A")
            git(c, "commit", "-q", "-m", "agent commit")
        r, _ = self.make(agent=Stub(self.clock, actions={1: commit}), gate_fn=gates, cycles=1, cycle_hours=4,
                         max_runner_errors=3, failure_backoff_seconds=1)
        r.init()
        self.assertEqual(r.run(max_iterations=1), "stopped_error")
        self.assertNotIn("agent commit", git(self.remote, "log", "--all", "--format=%s"), "not pushed at the stop")
        self.assertTrue(any(e["kind"] == "push_deferred" for e in r.state["events"]))
        r2, _ = self.make(agent=Stub(self.clock), gate_fn=gates, cycles=1, cycle_hours=4, max_runner_errors=3,
                          failure_backoff_seconds=1)
        with self.assertRaises(RunnerError):  # gated on resume, failed, so held
            r2.run(max_iterations=0)
        self.assertEqual(r2.state["status"], "stopped_push_hold")
        self.assertNotIn("agent commit", git(self.remote, "log", "--all", "--format=%s"))

    def test_an_error_in_the_first_recovery_is_retried_not_raised(self):
        """N5."""
        r, _ = self.make(cycles=1, cycle_hours=2)
        r.init()
        real = r._recover_inflight
        n = []

        def flaky():
            n.append(1)
            if len(n) == 1:
                raise ValueError("transient")
            return real()
        with mock.patch.object(r, "_recover_inflight", flaky):
            r.run(max_iterations=0)
        self.assertTrue(any(e["kind"] == "runner_error" and "first_recovery" in e["detail"] for e in r.state["events"]))

    def test_a_kill_during_the_gates_does_not_count_a_failure_twice(self):
        """N8 (mutant N7, after_done never set)."""
        snap = {}

        def gates(root, changed, h, champion):
            if not snap:
                snap["bytes"] = r.paths.state.read_bytes()
                raise KeyboardInterrupt("killed during the gates")
            return _GateReport([_GateResult("unit_tests", True, "stand-in")])
        agent = Failing(self.clock, fail_calls={1}, work_on_fail=True)
        r, _ = self.make(agent=agent, gate_fn=gates, cycles=1, cycle_hours=4, failure_backoff_seconds=300)
        r.init()
        with self.assertRaises(KeyboardInterrupt):
            r.run(max_iterations=1)
        r.paths.state.write_bytes(snap["bytes"])
        r2, _ = self.make(agent=agent, gate_fn=gates, cycles=1, cycle_hours=4, failure_backoff_seconds=300)
        r2.run(max_iterations=0)
        self.assertEqual(r2.state["consecutive_failures"], 1)
        self.assertEqual(len([e for e in r2.state["events"] if e["kind"] == "session_failed"]), 1)

    def test_the_restart_limit_still_delivers_the_run_s_records(self):
        """N8 (mutant N15)."""
        r, _ = self.make(cycles=1, cycle_hours=2, max_restarts=0)
        r.init()
        st = json.loads(r.paths.state.read_text())
        st["status"] = "running"
        r.paths.state.write_text(json.dumps(st))
        r2, _ = self.make(cycles=1, cycle_hours=2, max_restarts=0)
        self.assertEqual(r2.run(), "stopped_restart_limit")
        self.assertTrue(any(e["kind"] == "delivery" for e in r2.state["events"]))

    def test_heartbeats_are_saved_around_the_gates_and_pushes(self):
        """N8 (mutants N17, N17b, N17c): time spent gating and pushing is the runner's, not an outage."""
        marks = {}

        def gates(root, changed, h, champion):
            marks["before"] = json.loads(r.paths.state.read_text())["last_heartbeat"]
            marks["gate_start"] = self.clock.now()
            self.clock.advance(300)
            marks["gate_end"] = self.clock.now()
            return _GateReport([_GateResult("unit_tests", True, "stand-in")])
        r, _ = self.make(gate_fn=gates, cycles=1, cycle_hours=4)
        r.init()
        real_push = r.git.push

        def slow_push(branch, retries=4):
            self.clock.advance(120)
            res = real_push(branch, retries=retries)
            marks["push_end"] = self.clock.now()
            return res
        real_start = r._start_backoff

        def at_backoff():
            marks["after"] = json.loads(r.paths.state.read_text())["last_heartbeat"]
            return real_start()
        with mock.patch.object(r.git, "push", slow_push), mock.patch.object(r, "_start_backoff", at_backoff):
            r.run(max_iterations=1)
        self.assertGreaterEqual(marks["before"], marks["gate_start"] - 1e-6, "a beat just before the gates")
        self.assertGreaterEqual(marks["after"], marks["push_end"] - 1e-6, "beats after the gates and the push")

    def test_kill_group_ignores_a_zombie_group(self):
        """N8 (mutant N21): EPERM from killpg (only a zombie leader left) is not an error."""
        with mock.patch("orchestrator.agent.os.killpg", side_effect=PermissionError(1, "Operation not permitted")):
            kill_group(99999, grace=0.1)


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
