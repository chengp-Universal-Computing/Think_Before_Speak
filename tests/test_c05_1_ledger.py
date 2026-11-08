"""Cycle 05.1, G02: lineage-span accounting and missing-event handling, fail-closed.

Pins the Cycle 05 ledger review's findings (`research/review/c05/ledger/REVIEW.md`): F4 (a
lineage-span report hid later and open resumes), F3 (one event id with two contents), F1 (an
empty ``modelUsage`` after real API time), F5 (the runner's ``started`` event and its no-result
path had no test) and F2 (a session's prompt counted the session itself as open).
"""

import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

from orchestrator import usage_ledger as ul
from orchestrator.runner import Runner
from orchestrator.usage_sources import usage_from_results
from tests.test_runner_v2 import Base, Stub, gates_ok


def u(i=0, o=0):
    return {"input_tokens": i, "output_tokens": o}


class Lineage(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.led = ul.UsageLedger(Path(self.tmp.name) / "l.jsonl")

    def tearDown(self):
        self.tmp.cleanup()

    def test_an_open_resume_after_a_lineage_report_stays_open(self):
        """R1: the resume is still running (started only); the totals must not say complete."""
        self.led.record("r/s0001", "final", usage=u(100, 10), lineage_id="L", usage_span="lineage")
        self.led.record("r/s0002", "started", lineage_id="L", resume_of="r/s0001")
        t = self.led.totals()
        self.assertFalse(t.complete)
        self.assertEqual([x["invocation_id"] for x in t.unknown], ["r/s0002"])
        self.assertFalse(ul.budget_decision(t, 10**9)["may_dispatch"])

    def test_a_partial_resume_after_a_lineage_report_is_kept(self):
        """R1b: the resume's lower bound is counted and stays open."""
        self.led.record("r/s0001", "final", usage=u(100, 10), lineage_id="L", usage_span="lineage")
        self.led.record("r/s0002", "partial", usage=u(500, 50), lineage_id="L", resume_of="r/s0001", reason="killed")
        t = self.led.totals()
        self.assertFalse(t.complete)
        self.assertEqual(t.total_tokens, 660)
        self.assertEqual([x["invocation_id"] for x in t.partial], ["r/s0002"])

    def test_a_later_per_run_report_is_added(self):
        """R2: 110 (lineage, s0001) plus the resume's own 45 is 155."""
        self.led.record("r/s0001", "final", usage=u(100, 10), lineage_id="L", usage_span="lineage")
        self.led.record("r/s0002", "final", usage=u(40, 5), lineage_id="L", resume_of="r/s0001")
        t = self.led.totals()
        self.assertTrue(t.complete, t.to_dict())
        self.assertEqual(t.total_tokens, 155)

    def test_a_lineage_report_still_covers_the_runs_before_it(self):
        """The intended case keeps working: the resume's cumulative report covers the first run."""
        self.led.record("r/s0001", "final", usage=u(100, 10), lineage_id="L")
        self.led.record("r/s0002", "final", usage=u(300, 30), lineage_id="L", resume_of="r/s0001", usage_span="lineage")
        t = self.led.totals()
        self.assertTrue(t.complete, t.to_dict())
        self.assertEqual(t.total_tokens, 330)

    def test_an_unordered_lineage_with_a_lineage_report_is_a_conflict(self):
        """Without resume_of links the order of the runs is unknown, so nothing is assumed covered."""
        self.led.record("r/s0001", "final", usage=u(100, 10), lineage_id="L", usage_span="lineage")
        self.led.record("r/s0002", "final", usage=u(40, 5), lineage_id="L")
        t = self.led.totals()
        self.assertFalse(t.complete)
        self.assertTrue(any("order" in c["reason"] for c in t.conflicts), t.conflicts)

    def test_one_event_id_with_two_contents_is_a_conflict(self):
        """F3: the second final under the same id is not silently dropped."""
        self.led.append(ul.make_event("r/s0001", "final", usage=u(10, 1), event_id="r/s0001/final", source="first"))
        self.led.append(ul.make_event("r/s0001", "final", usage=u(900, 90), event_id="r/s0001/final", source="second"))
        t = self.led.totals()
        self.assertFalse(t.complete)
        self.assertEqual(len(t.conflicts), 1)
        self.assertIn("event id", t.conflicts[0]["reason"])

    def test_an_exact_duplicate_is_still_only_a_duplicate(self):
        ev = ul.make_event("r/s0001", "final", usage=u(10, 1), event_id="r/s0001/final", source="first")
        self.led.append(ev)
        self.led.append(ev)
        t = self.led.totals()
        self.assertTrue(t.complete)
        self.assertEqual(t.duplicates, 1)
        self.assertEqual(t.total_tokens, 11)


class EmptyModelUsage(unittest.TestCase):
    def test_empty_model_usage_after_api_time_is_not_complete(self):
        """F1: ``modelUsage: {}`` with 41 s of API time is not a complete zero."""
        res = usage_from_results([{"type": "result", "modelUsage": {}, "duration_api_ms": 41000, "num_turns": 6}])
        self.assertFalse(res.complete)

    def test_empty_model_usage_without_api_time_is_a_complete_zero(self):
        """Sessions 1 and 2 of Cycle 05 (authentication failures): no call was made."""
        res = usage_from_results([{"type": "result", "modelUsage": {}, "duration_api_ms": 0, "num_turns": 1}])
        self.assertTrue(res.complete)
        self.assertEqual(sum(res.usage.values()), 0)


SILENT_CLI = "import sys\nsys.stdin.read()\n"  # prints nothing at all and exits 0


class RunnerOpenItems(Base):
    def test_the_started_event_is_on_disk_while_the_agent_runs(self):
        """F5: while a session runs, its usage is an open item (fail-closed)."""
        seen = []
        clock = self.clock

        class Peek(Stub):
            def __call__(inner, command, prompt, cwd, timeout_s, env):
                seen.append([x["invocation_id"] for x in r.usage.totals().unknown])
                return Stub.__call__(inner, command, prompt, cwd, timeout_s, env)

        r, _ = self.make(agent=Peek(clock), cycles=1, cycle_hours=2)
        r.init()
        r.run(max_iterations=1)
        inv = r.state["sessions"][0]["invocation_id"]
        self.assertEqual(seen, [[inv]])

    def test_a_session_with_no_result_is_unknown_and_stops_dispatch(self):
        """F5: the no-result path records ``unknown`` and the runner stops dispatching."""
        script = Path(self.tmp.name) / "silent_cli.py"
        script.write_text(SILENT_CLI)
        r = Runner(self.repo, config={"poll_seconds": 5, "cycles": 1, "cycle_hours": 1, "session_timeout_minutes": 2,
                                      "agent_command": [sys.executable, str(script)]},
                   clock=None, gates_fn=gates_ok, log=lambda m: None)
        r.init()
        out = r.run(max_iterations=2)
        self.assertEqual(out, "usage_unknown")
        self.assertEqual(len(r.state["sessions"]), 1)
        t = r.usage.totals()
        self.assertEqual([x["invocation_id"] for x in t.unknown], [r.state["sessions"][0]["invocation_id"]])

    def test_the_prompt_does_not_count_its_own_session_as_open(self):
        """F2: the figure in a prompt covers the sessions before it."""
        (self.repo / "prompt.md").write_text("{tokens_used}")
        prompts = []

        class Capture(Stub):
            def __call__(inner, command, prompt, cwd, timeout_s, env):
                prompts.append(prompt)
                return Stub.__call__(inner, command, prompt, cwd, timeout_s, env)

        r, _ = self.make(agent=Capture(self.clock), cycles=1, cycle_hours=3, prompt_file="prompt.md")
        r.init()
        r.run(max_iterations=2)
        self.assertEqual(prompts, ["0", "1,100"])


if __name__ == "__main__":
    unittest.main()
