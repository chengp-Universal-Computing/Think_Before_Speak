"""Regression tests for the session-42 code review of EXP-0034's analysis code (C1 to C12).

Each test is the Reviewer's input (orchestrator/state/s42_coderev.md, committed as
research/experiments/EXP-0034/code_review.md) with the output the registration requires.
"""

from __future__ import annotations

import json
import unittest

from research.experiments import exp_0034_analysis as an
from research.experiments.exp_0034_sender import parse_sender_reply

H = "claude-haiku-5-5"


def row(task, arm, passed, tok=1000.0, usd=0.01, error=None, model=H, ids=None):
    ids = ids or [f"c{i}" for i in range(len(passed))]
    return {"task": task, "arm": arm, "level": "G0", "repeat": 0, "model": model, "error": error,
            "input_tokens": tok, "cost_usd": usd,
            "checks": [{"id": i, "kind": "required", "passed": p} for i, p in zip(ids, passed)]}


class C1NoCheckTaskTest(unittest.TestCase):
    def verdict(self, other):
        rows = [row("H12", "3", [True], 400), row("H12", "2", [True], 1000),
                row(other, "3", [True], 400), row(other, "2", [True], 1000)]
        return an.q1(rows, H, keep={other: set(), "H12": {"c0"}})

    def test_the_verdict_does_not_depend_on_task_order(self):
        a, b = self.verdict("H11"), self.verdict("H13")
        self.assertEqual(a["conditions"], b["conditions"])
        self.assertTrue(a["conditions"]["every_task"])
        self.assertNotIn("H11", a["per_task_diff"])
        self.assertEqual(a["tasks_without_checks"], ["H11"])


class C2TieTest(unittest.TestCase):
    def test_a_difference_of_exactly_0_0001_is_not_a_tie(self):
        rows = [row("H11", "3S", [True], usd=0.0003), row("H11", "5", [True], usd=0.0002)]
        r = an.q6(rows, H, sender_usd=0.0, writer_usd=0.0, bootstrap=False)
        self.assertEqual(r["cost"]["cheaper"], "5")


class C3ParserTest(unittest.TestCase):
    L = '[{"id": "a", "name": "A", "kind": "term", "definition": "x"}]'

    def test_brackets_elsewhere_in_the_reply_do_not_reject_a_valid_list(self):
        for text in ("Here are my notes [draft]:\n" + self.L, self.L + "\nSee the decision log [2].",
                     "```json\n" + self.L + "\n```\nNote [1]", "Notes [1]:\n" + self.L):
            r = parse_sender_reply(text)
            self.assertTrue(r["ok"], (text, r))
            self.assertEqual([c["id"] for c in r["concepts"]], ["a"])

    def test_c12_a_json_object_wrapping_a_list_is_not_a_list(self):
        r = parse_sender_reply('{"concepts": ' + self.L + "}")
        self.assertFalse(r["ok"])


class C4NoCallTest(unittest.TestCase):
    def test_q5_and_q6_report_instead_of_raising(self):
        r = an.q5([row("H11", "3S", [False], error=an.MISSING), row("H11", "2", [True])], H, 100.0, 0.01)
        self.assertFalse(r["yes"])
        self.assertIsNone(r["m_star_tokens"])
        r6 = an.q6([row("H11", "3S", [True]), row("H11", "5", [False], error=an.MISSING)], H, 0.01, 0.01,
                   bootstrap=False)
        self.assertFalse(r6["matched"])
        self.assertEqual(r6["higher_success"], "3S")


class C5BreakEvenTest(unittest.TestCase):
    def test_m_star_is_the_smallest_m_whose_condition_holds(self):
        m = an.break_even(3000.0000003, 1500.0, 500.0)
        self.assertEqual(m, 4)
        self.assertTrue(an.at_least(1500.0, 500.0 + 3000.0000003 / m))
        self.assertFalse(an.at_least(1500.0, 500.0 + 3000.0000003 / (m - 1)))

    def test_none_only_when_the_denominator_is_not_positive(self):
        self.assertIsNotNone(an.break_even(1e-12, 1.0 + 5e-10, 1.0))
        self.assertIsNone(an.break_even(1.0, 1.0, 1.0))
        self.assertIsNone(an.break_even(float("nan"), 1.0, 0.5))


class C6ReceiverDollarsTest(unittest.TestCase):
    def test_errored_calls_dollars_count(self):
        rows = [row("H11", "5", [True], usd=0.01), dict(row("H11", "5", [True], usd=0.05), error="timeout", repeat=1),
                row("H12", "5", [True], usd=0.01), dict(row("H12", "5", [True], usd=0.01), repeat=1)] + \
               [dict(row(t, "3S", [True], usd=0.02), repeat=k) for t in ("H11", "H12") for k in (0, 1)]
        r = an.q6(rows, H, sender_usd=0.0, writer_usd=0.005, bootstrap=False)
        self.assertAlmostEqual(r["receiver_usd"]["5"], 0.02)
        self.assertEqual(r["cost"]["cheaper"], "3S")


class C7MissingForcedTest(unittest.TestCase):
    def test_a_missing_row_fails_every_required_check_whatever_it_holds(self):
        base = [row("H11", "2", [True, True]), row("H12", "3S", [True, True]), row("H12", "2", [True, True])]
        for missing in (row("H11", "3S", [], error=an.MISSING), row("H11", "3S", [True, False], error=an.MISSING)):
            c = an.compare(base + [missing], "3S", "2", H, None)
            self.assertAlmostEqual(c["success_a"], 0.5)
            self.assertAlmostEqual(c["per_task_diff"]["H11"], -1.0)


class C9DevTest(unittest.TestCase):
    def test_dev_rows_are_never_pooled(self):
        rows = [row("D11", "3", [False, False, False], 400), row("D11", "2", [True, True], 1000),
                row("H11", "3", [True, True], 400), row("H11", "2", [True, True], 1000)]
        r = an.q1(rows, H)
        self.assertEqual(r["tasks"], 1)
        self.assertEqual(r["pooled_diff"], 0.0)


class C10NoDataTest(unittest.TestCase):
    def test_no_data_names_no_higher_arm(self):
        r = an.q6([row("H11", "3S", []), row("H11", "5", [])], H, 0.0, 0.0, bootstrap=False)
        self.assertFalse(r["matched"])
        self.assertIsNone(r["higher_success"])


class C11ReportsTest(unittest.TestCase):
    def test_registered_reports_exist(self):
        rows = [row(t, a, [True] * 4) for t in ("H11", "H12") for a in ("3S", "5", "2")]
        rows.append(row("H13", "3S", [False], error=an.MISSING))
        rows += [row("H13", "5", [True]), row("H13", "2", [True])]
        r6 = an.q6(rows, H, 0.01, 0.01, bootstrap=False, apart={"H12"})
        self.assertIn("per_task_beyond_0_20", r6)
        self.assertEqual(r6["apart"], ["H12"])
        self.assertNotIn("H12", r6["per_task_diff"])
        self.assertIn("paired_only", r6)
        r5 = an.q5(rows, H, 100.0, 0.01)
        self.assertIn("usd_ok_m1", r5)
        self.assertIn("paired_only", r5)


if __name__ == "__main__":
    unittest.main()
