import json
import os
import unittest
from pathlib import Path
from unittest import mock

from gates.gates import GateReport, GateResult
from orchestrator.agent import SessionResult
from orchestrator.clock import FakeClock
from orchestrator.runner import Runner, RunnerError
from tbs import Composer, Concept, Workspace
from tests.helpers import git, make_repo_with_remote

H = 3600


class FakeAgent:
    """Stands in for `claude -p`: advances the fake clock, edits files, reports usage."""

    def __init__(self, clock, minutes=60, tokens=1000, script=None):
        self.clock, self.minutes, self.tokens = clock, minutes, tokens
        self.calls, self.prompts = 0, []
        self.script = script or {}

    def __call__(self, command, prompt, cwd, timeout_s, env):
        self.calls += 1
        self.prompts.append(prompt)
        start = self.clock.now()
        action = self.script.get(self.calls, "work")
        if action == "limit":
            self.clock.advance(30)
            return SessionResult(1, start, self.clock.now(), usage_limited=True,
                                 reset_at=start + 2 * H, is_error=True)
        if action == "crash":
            self.clock.advance(60)
            return SessionResult(1, start, self.clock.now(), is_error=True)
        self.clock.advance(min(self.minutes * 60, timeout_s))
        work = Path(cwd) / "work"
        work.mkdir(exist_ok=True)
        (work / f"s{self.calls:03d}.txt").write_text(f"session {self.calls} mode {env['TBS_HANDOFF_MODE']}\n")
        if action == "tbs_handoff":
            ws = Workspace()
            ws.add(Concept.new("Next task", kind="goal", definition="Implement lexical scope."))
            (Path(cwd) / "orchestrator/state/handoff.json").write_text(
                Composer(ws).compose("Continue", ["next-task"]).to_json())
        if action == "bad_handoff":
            (Path(cwd) / "orchestrator/state/handoff.json").write_text('{"schema": "nope"}')
        return SessionResult(0, start, self.clock.now(),
                             usage={"input_tokens": self.tokens, "output_tokens": self.tokens // 10})


def gates(fail_when=lambda changed: False):
    def fn(repo, changed, manifest, champion):
        failed = fail_when(changed)
        return GateReport([GateResult("unit_tests", not failed, "fake"),
                           GateResult("benchmark_non_regression", True, "fake", {"f1": 0.5, "benchmark": "fake"})])
    return fn


class RunnerTests(unittest.TestCase):
    def setUp(self):
        self.tmp, self.repo, self.remote = make_repo_with_remote()
        (self.repo / ".gitignore").write_text("orchestrator/state/\n")
        git(self.repo, "add", "-A"); git(self.repo, "commit", "-m", "ignore")
        git(self.repo, "checkout", "-b", "dev/tbs-autonomous-research")
        self.clock = FakeClock(1_800_000_000)
        self.env = mock.patch.dict(os.environ, {}, clear=False)
        self.env.start()
        os.environ.pop("TBS_RUNNER_CHILD", None)
        os.environ.pop("ANTHROPIC_API_KEY", None)

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def make(self, agent=None, gate_fn=None, **cfg):
        agent = agent or FakeAgent(self.clock)
        r = Runner(self.repo, config={"poll_seconds": 300, **cfg}, clock=self.clock,
                   session_fn=agent, gates_fn=gate_fn or gates(), log=lambda m: None)
        return r, agent

    def test_full_48h_run_completes_four_cycles(self):
        r, agent = self.make()
        r.init()
        self.assertEqual(r.run(), "completed")
        st = r.state
        self.assertGreaterEqual(self.clock.now(), st["ends_at"])
        self.assertTrue(all(s["ended_at"] <= st["ends_at"] for s in st["sessions"]))
        for k in range(1, 5):
            cp = json.loads((self.repo / f"orchestrator/checkpoints/cycle_{k:02d}.json").read_text())
            self.assertTrue(cp["work_commit_pushed_verified"])
            self.assertGreater(cp["active_seconds"], 10 * H)
            self.assertLessEqual(cp["active_seconds"], 12 * H)
            report = (self.repo / f"reports/CYCLE_{k:02d}.md").read_text()
            self.assertIn("runner:begin", report)
            self.assertIn(git(self.remote, "rev-parse", f"tbs-cycle-{k:02d}^{{commit}}"),
                          git(self.repo, "rev-list", "HEAD"))
        self.assertEqual(git(self.remote, "rev-parse", "refs/heads/dev/tbs-autonomous-research"),
                         git(self.repo, "rev-parse", "HEAD"))
        self.assertEqual(r.ledger.totals()["sessions"], agent.calls)
        # nothing runs after completion
        self.assertEqual(r.run(), "completed")
        self.assertEqual(r.ledger.totals()["sessions"], agent.calls)

    def test_resume_after_interruption_records_paused_time(self):
        r, agent = self.make()
        r.init()
        self.assertEqual(r.run(max_iterations=3), "paused")
        self.clock.advance(3 * H)  # machine off for 3 hours
        r2, _ = self.make(agent=agent)
        self.assertEqual(r2.run(max_iterations=2), "paused")
        gaps = [p for p in r2.state["pauses"] if p["reason"] == "runner_not_running"]
        self.assertEqual(len(gaps), 1)
        self.assertAlmostEqual(gaps[0]["end"] - gaps[0]["start"], 3 * H, delta=1)
        self.assertEqual([s["n"] for s in r2.state["sessions"]], [1, 2, 3, 4, 5])
        acct = r2.cycle_accounting(1, until=self.clock.now())
        self.assertAlmostEqual(acct["paused_seconds"], 3 * H, delta=1)

    def test_long_downtime_closes_missed_cycles(self):
        r, agent = self.make()
        r.init()
        r.run(max_iterations=2)
        self.clock.advance(30 * H)
        r2, _ = self.make(agent=agent)
        r2.run(max_iterations=1)
        self.assertTrue(r2.state["cycles"]["1"]["checkpointed"])
        self.assertTrue(r2.state["cycles"]["2"]["checkpointed"])
        self.assertEqual(r2.state["current_cycle"], 3)
        self.assertEqual(r2.state["sessions"][-1]["cycle"], 3)

    def test_usage_limit_pauses_until_reset(self):
        agent = FakeAgent(self.clock, script={1: "limit"})
        r, _ = self.make(agent=agent)
        r.init()
        t0 = self.clock.now()
        r.run(max_iterations=2)
        limits = [p for p in r.state["pauses"] if p["reason"] == "usage_limit"]
        self.assertEqual(len(limits), 1)
        second = r.state["sessions"][1]
        self.assertGreaterEqual(second["started_at"], t0 + 2 * H)

    def test_failed_session_backs_off(self):
        agent = FakeAgent(self.clock, script={1: "crash", 2: "crash"})
        r, _ = self.make(agent=agent, failure_backoff_seconds=100)
        r.init()
        r.run(max_iterations=3)
        fails = [p for p in r.state["pauses"] if p["reason"].startswith("session_failure")]
        self.assertEqual([round(p["end"] - p["start"]) for p in fails], [100, 200])
        self.assertEqual(r.state["consecutive_failures"], 0)

    def test_failing_gates_preserve_work_on_candidate_branch(self):
        r, _ = self.make(gate_fn=gates(fail_when=lambda changed: True))
        r.init()
        r.run(max_iterations=1)
        branches = git(self.remote, "branch", "--list", "candidate/*")
        self.assertIn("candidate/c01-s0001", branches)
        self.assertIn("work/s001.txt", git(self.repo, "show", "--name-only", "candidate/c01-s0001"))
        self.assertFalse((self.repo / "work/s001.txt").exists())
        self.assertEqual(git(self.repo, "rev-parse", "--abbrev-ref", "HEAD"), "dev/tbs-autonomous-research")
        self.assertNotIn("ledger.jsonl", git(self.repo, "show", "--name-only", "candidate/c01-s0001"))
        self.assertEqual(len(r.ledger.entries()), 1, "ledger entry must stay on the dev branch")

    def test_token_budget_stops_run(self):
        r, _ = self.make(agent=FakeAgent(self.clock, tokens=1000), token_budget=2500)
        r.init()
        self.assertEqual(r.run(), "budget_exhausted")
        self.assertEqual(len(r.state["sessions"]), 3)
        self.assertTrue((self.repo / "orchestrator/checkpoints/cycle_01.json").exists())

    def test_stop_flag(self):
        r, agent = self.make()
        r.init()
        r.paths.stop_flag.write_text("stop")
        self.assertEqual(r.run(), "stopped")
        self.assertEqual(agent.calls, 0)
        self.assertFalse(r.paths.stop_flag.exists())

    def test_safety_refusals(self):
        r, _ = self.make()
        r.init()
        with self.assertRaises(RunnerError):
            r.init()
        os.environ["TBS_RUNNER_CHILD"] = "1"
        with self.assertRaises(RunnerError):
            r.run()
        del os.environ["TBS_RUNNER_CHILD"]
        os.environ["ANTHROPIC_API_KEY"] = "x"
        with self.assertRaises(RunnerError):
            r.run()

    def test_tbs_handoff_is_validated_and_delivered(self):
        agent = FakeAgent(self.clock, script={1: "tbs_handoff", 3: "bad_handoff"})
        r, _ = self.make(agent=agent)
        r.init()
        r.run(max_iterations=5)
        modes = [s["mode"] for s in r.state["sessions"]]
        self.assertEqual(modes, ["tbs", "nl", "tbs", "nl", "tbs"])
        self.assertIn("# TBS Packet: Continue", agent.prompts[2])
        self.assertIn("Implement lexical scope.", agent.prompts[2])
        self.assertNotIn("TBS Packet", agent.prompts[1])
        self.assertIn("previous TBS handoff was invalid", agent.prompts[4])
        self.assertTrue(any(e["kind"] == "handoff_invalid" for e in r.state["events"]))

    def test_future_start_waits(self):
        r, agent = self.make()
        r.init(start_at=self.clock.now() + 2 * H)
        r.run(max_iterations=1)
        self.assertGreaterEqual(r.state["sessions"][0]["started_at"], r.state["started_at"])

    def test_phase_progression(self):
        r, _ = self.make()
        r.init()
        s = r.state["started_at"]
        self.assertEqual(r.phase(s + 60), "research_planning")
        self.assertEqual(r.phase(s + 3 * H), "implementation")
        self.assertEqual(r.phase(s + 11.5 * H), "report_next_cycle")
        self.assertEqual(r.cycle_index(s + 12 * H), 2)
        self.assertEqual(r.cycle_index(s + 48 * H), 5)


if __name__ == "__main__":
    unittest.main()
