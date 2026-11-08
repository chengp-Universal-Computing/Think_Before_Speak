"""Cycle 05.1, P01 and runner F3: failed sessions are reported as failed.

In Cycle 05, sessions 1 and 2 failed authentication and wrote nothing, yet each was gated for about
5.5 minutes and pushed as "Cycle 5 session N: verified progress" (``da8aa56``, ``bf3ad7f``). Those
commits stay as they are (history is immutable); these tests pin the corrected behaviour, together
with the P01 review's F1 to F4 (``research/review/c05/p01/REVIEW.md``).
"""

import re
import unittest
from pathlib import Path

from orchestrator.agent import SessionResult
from orchestrator.runner import _GateReport, _GateResult
from tests.helpers import git
from tests.test_runner_v2 import BRANCH, Base, Stub


class Agent:
    """A stand-in agent whose n-th call returns ``results[n]`` (a dict of SessionResult fields)."""

    def __init__(self, clock, results, work=True, titles=None, seconds=120):
        self.clock, self.results, self.work, self.titles, self.seconds = clock, results, work, titles or {}, seconds
        self.calls = 0

    def __call__(self, command, prompt, cwd, timeout_s, env):
        self.calls += 1
        start = self.clock.now()
        self.clock.advance(self.seconds)
        spec = dict(self.results.get(self.calls, {"exit_code": 0}))
        if self.work is True or (isinstance(self.work, set) and self.calls in self.work):
            (Path(cwd) / "work").mkdir(exist_ok=True)
            (Path(cwd) / f"work/s{self.calls:03d}.txt").write_text("work\n")
        title = self.titles.get(self.calls)
        if title:
            p = Path(cwd) / "orchestrator/state/commit_message.txt"
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(title + "\n")
        code = spec.pop("exit_code")
        return SessionResult(code, start, self.clock.now(), usage={"input_tokens": 1, "output_tokens": 1}, **spec)


def titles(repo):
    return git(repo, "log", "--format=%s", BRANCH).splitlines()


class FailedSessions(Base):
    def counting_gates(self):
        calls = []

        def gates(repo, changed, h, champion):
            calls.append(list(changed))
            return _GateReport([_GateResult("unit_tests", True, "stand-in")])
        return gates, calls

    def test_a_failed_session_with_no_work_is_not_gated_or_committed(self):
        gates, calls = self.counting_gates()
        agent = Agent(self.clock, {1: {"exit_code": 1}}, work=False)
        r, _ = self.make(agent=agent, gate_fn=gates, cycles=1, cycle_hours=2)
        r.init()
        before = git(self.repo, "rev-parse", "HEAD")
        r.run(max_iterations=1)
        self.assertEqual(calls, [], "no gates for a session that only produced the runner's ledger rows")
        self.assertEqual(r.state["sessions"][0]["integrated"], "failed_no_work")
        self.assertEqual(git(self.repo, "rev-parse", "HEAD"), before, "nothing committed")
        self.assertTrue(any(e["kind"] == "failed_no_work" for e in r.state["events"]))

    def test_its_ledger_rows_are_committed_with_the_next_commit(self):
        agent = Agent(self.clock, {1: {"exit_code": 1}}, work={2})
        r, _ = self.make(agent=agent, cycles=1, cycle_hours=4, failure_backoff_seconds=60)
        r.init()
        r.run(max_iterations=2)
        files = git(self.repo, "show", "--name-only", "--format=", BRANCH).splitlines()
        self.assertIn(f"orchestrator/token_ledger/usage-{r.state['run_id']}.jsonl", files)
        self.assertIn("Cycle 1 session 2: verified progress", titles(self.repo))

    def test_a_failed_session_with_work_is_titled_as_failed(self):
        agent = Agent(self.clock, {1: {"exit_code": 1}})
        r, _ = self.make(agent=agent, cycles=1, cycle_hours=2)
        r.init()
        r.run(max_iterations=1)
        t = titles(self.repo)[0]
        self.assertNotIn("verified progress", t)
        self.assertEqual(t, "Cycle 1 session 1 failed (exit 1): its changes passed the gates")
        self.assertEqual(r.state["sessions"][0]["integrated"], "committed")

    def test_an_agent_title_on_a_failed_session_shows_the_failure(self):
        """P01 F2: the agent's own title is kept, with the outcome."""
        agent = Agent(self.clock, {1: {"exit_code": 1}}, titles={1: "Implemented the feature and verified it"})
        r, _ = self.make(agent=agent, cycles=1, cycle_hours=2)
        r.init()
        r.run(max_iterations=1)
        self.assertEqual(titles(self.repo)[0], "Implemented the feature and verified it [session failed (exit 1)]")

    def test_a_title_with_control_characters_does_not_stop_the_run(self):
        """Review p02 round 4, N2: a NUL byte (or any control character) in commit_message.txt."""
        agent = Agent(self.clock, {1: {"exit_code": 0}}, titles={1: "fix the parser \x00 now\x07 \x1b[31mred"})
        r, _ = self.make(agent=agent, cycles=1, cycle_hours=2)
        r.init()
        self.assertEqual(r.run(max_iterations=1), "paused")
        self.assertFalse([e for e in r.state["events"] if e["kind"] == "runner_error"])
        t = titles(self.repo)[0]
        self.assertEqual(t, "fix the parser now [31mred")
        self.assertEqual(r.state["sessions"][0]["integrated"], "committed")

    def test_a_long_agent_title_keeps_the_outcome_within_100_characters(self):
        agent = Agent(self.clock, {1: {"exit_code": 1}}, titles={1: "x" * 150})
        r, _ = self.make(agent=agent, cycles=1, cycle_hours=2)
        r.init()
        r.run(max_iterations=1)
        t = titles(self.repo)[0]
        self.assertLessEqual(len(t), 100)
        self.assertTrue(t.endswith("[session failed (exit 1)]"))

    def test_a_leftover_title_from_a_gate_failed_session_is_not_reused(self):
        """P01 F1: session 1 wrote a title and failed its gates; session 2 failed without one."""
        n = []

        def gates(repo, changed, h, champion):
            n.append(1)
            ok = len(n) != 1
            return _GateReport([_GateResult("unit_tests", ok, "stand-in")])

        agent = Agent(self.clock, {2: {"exit_code": 1}}, titles={1: "Session 1: added the GATEFAIL work"})
        r, _ = self.make(agent=agent, gate_fn=gates, cycles=1, cycle_hours=4, failure_backoff_seconds=60)
        r.init()
        r.run(max_iterations=2)
        t = titles(self.repo)[0]
        self.assertNotIn("GATEFAIL", t)
        self.assertEqual(t, "Cycle 1 session 2 failed (exit 1): its changes passed the gates")
        self.assertIn("GATEFAIL", git(self.repo, "log", "-1", "--format=%B", "candidate/c01-s0001"))

    def test_outcomes_are_named(self):
        """P01 F3 and F4: usage limit, timeout, interruption, no result and an error result."""
        cases = {
            "usage limit": ({"exit_code": 1, "usage_limited": True}, "Cycle 1 session 1 stopped at a usage limit"),
            "timeout": ({"exit_code": 124, "timed_out": True}, "Cycle 1 session 1 timed out"),
            "interrupted": ({"exit_code": None, "interrupted": True}, "Cycle 1 session 1 interrupted by a runner restart"),
            "no result": ({"exit_code": 0, "no_result": True}, "Cycle 1 session 1 ended without a result"),
            "error": ({"exit_code": 0, "is_error": True}, "Cycle 1 session 1 ended with an error result"),
        }
        for name, (spec, want) in cases.items():
            with self.subTest(name):
                self.tearDown()
                self.setUp()
                agent = Agent(self.clock, {1: spec})
                r, _ = self.make(agent=agent, cycles=1, cycle_hours=2)
                r.init()
                r.run(max_iterations=1)
                self.assertEqual(titles(self.repo)[0], want + ": its changes passed the gates")
                rec = r.state["sessions"][0]
                self.assertEqual(rec.get("no_result"), bool(spec.get("no_result")))
                self.assertEqual(rec.get("is_error"), bool(spec.get("is_error")))

    def test_the_report_counts_only_working_sessions(self):
        agent = Agent(self.clock, {1: {"exit_code": 1}, 2: {"exit_code": 1}}, work={2, 3}, seconds=600)
        r, _ = self.make(agent=agent, cycles=1, cycle_hours=1, failure_backoff_seconds=60)
        r.init()
        self.assertEqual(r.run(), "completed")
        rep = (self.repo / "reports/CYCLE_01.md").read_text()
        m = re.search(r"- Sessions: (\d+) \((\d+) committed after passing gates, (\d+) of them by working sessions; "
                      r"(\d+) failed or interrupted\)", rep)
        self.assertIsNotNone(m, rep)
        total, committed, working, failed = map(int, m.groups())
        self.assertEqual(committed, 2, "session 2 (failed, with work) and session 3")
        self.assertEqual(failed, 2)
        self.assertEqual(working, 1, "only session 3 did work and passed; later sessions changed nothing")
        self.assertGreaterEqual(total, 3)
        later = [s["integrated"] for s in r.state["sessions"][3:]]
        self.assertTrue(all(x == "no_changes" for x in later), later)

    def test_a_checkpoint_commit_does_not_claim_a_session_s_progress(self):
        agent = Agent(self.clock, {1: {"exit_code": 1}}, work=False, seconds=600)
        r, _ = self.make(agent=agent, cycles=1, cycle_hours=1, failure_backoff_seconds=60, max_consecutive_failures=99)
        r.init()
        r.run()
        for t in titles(self.repo):
            self.assertNotIn("verified progress", t)


if __name__ == "__main__":
    unittest.main()
