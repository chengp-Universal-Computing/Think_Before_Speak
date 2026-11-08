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


class LineageReview(unittest.TestCase):
    """Review g02 (Cycle 05.1) N1, N2, N3, N5 and N6, with the reviewer's cases."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.led = ul.UsageLedger(Path(self.tmp.name) / "l.jsonl")

    def tearDown(self):
        self.tmp.cleanup()

    def open_or_conflicted(self):
        t = self.led.totals()
        self.assertFalse(t.complete, t.to_dict())
        self.assertFalse(ul.budget_decision(t, 10**9)["may_dispatch"])
        return t

    def test_a16_a_two_run_cycle_is_not_a_line(self):
        self.led.record("s1", "final", usage=u(100, 10), lineage_id="L", usage_span="lineage", resume_of="s2")
        self.led.record("s2", "started", lineage_id="L", resume_of="s1")
        self.open_or_conflicted()

    def test_a18_a_three_run_cycle_is_not_a_line(self):
        self.led.record("s1", "final", usage=u(100, 10), lineage_id="L", usage_span="lineage", resume_of="s3")
        self.led.record("s2", "started", lineage_id="L", resume_of="s1")
        self.led.record("s3", "partial", usage=u(5000, 0), lineage_id="L", resume_of="s2", reason="killed")
        self.open_or_conflicted()

    def test_a12_a_smaller_cumulative_report_does_not_hide_a_partial(self):
        self.led.record("s1", "partial", usage=u(1000, 0), lineage_id="L", reason="killed")
        self.led.record("s2", "final", usage=u(500, 0), lineage_id="L", resume_of="s1", usage_span="lineage")
        t = self.open_or_conflicted()
        self.assertTrue(any("smaller than the runs before it" in c["reason"] for c in t.conflicts), t.conflicts)

    def test_a11_a_smaller_cumulative_report_does_not_hide_a_final(self):
        self.led.record("s1", "final", usage=u(1000, 0), lineage_id="L")
        self.led.record("s2", "final", usage=u(500, 0), lineage_id="L", resume_of="s1", usage_span="lineage")
        self.open_or_conflicted()

    def test_a10_a_cumulative_report_below_the_sum_it_covers_is_a_conflict(self):
        self.led.record("s1", "final", usage=u(100, 10), lineage_id="L", usage_span="lineage")
        self.led.record("s2", "final", usage=u(40, 5), lineage_id="L", resume_of="s1")
        self.led.record("s3", "final", usage=u(110, 10), lineage_id="L", resume_of="s2", usage_span="lineage")
        self.open_or_conflicted()

    def test_a_consistent_cumulative_report_is_complete(self):
        self.led.record("s1", "final", usage=u(100, 10), lineage_id="L", usage_span="lineage")
        self.led.record("s2", "final", usage=u(40, 5), lineage_id="L", resume_of="s1")
        self.led.record("s3", "final", usage=u(200, 20), lineage_id="L", resume_of="s2", usage_span="lineage")
        t = self.led.totals()
        self.assertTrue(t.complete, t.to_dict())
        self.assertEqual(t.total_tokens, 220)

    def test_a_self_report_covering_runs_counted_with_children_is_a_conflict(self):
        self.led.record("s1", "final", usage=u(100, 0), lineage_id="L", usage_scope="self_and_children")
        self.led.record("s2", "final", usage=u(300, 0), lineage_id="L", resume_of="s1", usage_span="lineage")
        self.open_or_conflicted()

    def test_b11_a_later_per_run_report_keeps_its_own_children(self):
        """N3: the cumulative report's children cover only the runs before it, not a later run's children."""
        self.led.record("s1", "final", usage=u(1000, 0), lineage_id="L", usage_span="lineage",
                        usage_scope="self_and_children")
        self.led.record("s2", "final", usage=u(400, 0), lineage_id="L", resume_of="s1")
        self.led.record("c2", "final", usage=u(100, 0), kind="subagent", parent_id="s2", in_parent_count=True)
        t = self.led.totals()
        self.assertTrue(t.complete, t.to_dict())
        self.assertEqual(t.total_tokens, 1500)

    def test_b12_a_later_run_s_open_child_stays_open(self):
        self.led.record("s1", "final", usage=u(1000, 0), lineage_id="L", usage_span="lineage",
                        usage_scope="self_and_children")
        self.led.record("s2", "final", usage=u(400, 0), lineage_id="L", resume_of="s1")
        self.led.record("c2", "started", kind="subagent", parent_id="s2", in_parent_count=True)
        t = self.open_or_conflicted()
        self.assertEqual([x["invocation_id"] for x in t.unknown], ["c2"])

    def test_p4_the_bound_is_checked_field_by_field(self):
        """g02 round 2 N10: 200 in and 10 out cannot cover a run that used 100 in and 50 out."""
        self.led.record("s1", "final", usage=u(100, 50), lineage_id="L")
        self.led.record("s2", "final", usage=u(200, 10), lineage_id="L", resume_of="s1", usage_span="lineage")
        self.open_or_conflicted()

    def test_p3b_another_invocation_cannot_resolve_an_id_conflict(self):
        """g02 round 2 N11: only the dropped event's own invocation can supersede the shared id."""
        self.led.append(ul.make_event("s1", "final", usage=u(10, 1), event_id="X", source="first"))
        self.led.append(ul.make_event("s2", "final", usage=u(900, 90), event_id="X", source="second"))
        self.led.append(ul.make_event("s1", "final", usage=u(10, 1), event_id="s1/final-2", supersedes="X"))
        self.open_or_conflicted()

    def test_a_bound_conflict_over_counts_rather_than_under_counts(self):
        """g02 round 2 N12: under the charge policy the known figure keeps what the covered runs report."""
        self.led.record("s1", "partial", usage=u(1000, 0), lineage_id="L", reason="killed")
        self.led.record("s2", "final", usage=u(500, 0), lineage_id="L", resume_of="s1", usage_span="lineage")
        d = ul.budget_decision(self.led.totals(), 800, "charge", 10)
        self.assertGreaterEqual(d["used_known"], 1000)
        self.assertFalse(d["may_dispatch"])

    def test_an_id_conflict_is_resolved_by_a_superseding_event(self):
        """N5: the operator's way out of an id conflict (append an event that supersedes the id)."""
        self.led.append(ul.make_event("s1", "final", usage=u(10, 1), event_id="s1/final", source="first"))
        self.led.append(ul.make_event("s1", "final", usage=u(900, 90), event_id="s1/final", source="second"))
        self.assertFalse(self.led.totals().complete)
        self.led.append(ul.make_event("s1", "final", usage=u(900, 90), event_id="s1/final-2", source="operator",
                                      supersedes="s1/final"))
        t = self.led.totals()
        self.assertTrue(t.complete, t.to_dict())
        self.assertEqual(t.total_tokens, 990)

    def test_an_id_first_seen_on_a_content_duplicate_is_still_checked(self):
        """N6: partial A; partial B with A's content; then a different final under B's id."""
        a = ul.make_event("s1", "partial", usage=u(5, 0), event_id="A", reason="r")
        b = dict(a, event_id="B")
        self.led.append(a)
        self.led.append(b)
        self.led.append(ul.make_event("s1", "final", usage=u(900, 90), event_id="B"))
        self.open_or_conflicted()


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


class EmptyModelUsageReview(unittest.TestCase):
    """Review g02 N4 and N8: an empty modelUsage is a zero only when nothing says a call was made."""

    def check(self, results, complete):
        self.assertEqual(usage_from_results(results).complete, complete, results)

    def test_a_missing_duration_is_not_a_zero(self):
        self.check([{"type": "result", "modelUsage": {}, "num_turns": 1}], False)

    def test_an_earlier_non_zero_model_usage_is_not_overruled(self):
        self.check([{"type": "result", "modelUsage": {"m": {"inputTokens": 1000}}, "duration_api_ms": 900},
                    {"type": "result", "modelUsage": {}, "duration_api_ms": 0}], False)

    def test_a_non_zero_legacy_usage_or_cost_is_not_a_zero(self):
        self.check([{"type": "result", "modelUsage": {}, "duration_api_ms": 0, "usage": {"input_tokens": 520}}], False)
        self.check([{"type": "result", "modelUsage": {}, "duration_api_ms": 0, "total_cost_usd": 0.05}], False)

    def test_a_non_numeric_usage_value_is_no_zero_and_does_not_raise(self):
        """g02 round 2 N13a."""
        self.check([{"type": "result", "modelUsage": {}, "duration_api_ms": 0, "usage": {"input_tokens": "x"}}], False)

    def test_earlier_results_usage_and_cost_count_as_signals(self):
        """g02 round 2 N13b."""
        self.check([{"type": "result", "modelUsage": {}, "duration_api_ms": 0, "usage": {"input_tokens": 500},
                     "total_cost_usd": 0.5},
                    {"type": "result", "modelUsage": {}, "duration_api_ms": 0}], False)

    def test_the_cycle_05_authentication_failures_stay_complete_zeros(self):
        """Sessions 1 and 2 of Cycle 05: duration 0, zero usage, cost 0."""
        self.check([{"type": "result", "is_error": True, "modelUsage": {}, "duration_api_ms": 0, "total_cost_usd": 0,
                     "usage": {"input_tokens": 0, "output_tokens": 0, "cache_creation_input_tokens": 0,
                               "cache_read_input_tokens": 0}}], True)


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
