"""Tests for EXP-0032's audit helpers (research/experiments/exp_0032_forbidden_use.py)."""

import unittest

from research.benchmarks import forbidden_use
from research.experiments import exp_0032_forbidden_use as audit

N90 = [r"(?<![\d.])90(?![\d.])"]
TASK = {"id": "T", "checks": [
    {"id": "k1", "kind": "required", "tags": ["changed"], "item": "retention", "any_of": [r"(?<![\d.])60(?![\d.])"]},
    {"id": "f1", "kind": "forbidden", "tags": ["superseded"], "item": "retention", "any_of": N90}]}


def setUpModule():
    audit.fu = forbidden_use


class ScoreRowsTests(unittest.TestCase):
    def test_flips_residuals_and_invariants(self):
        rows = [{"key": "a", "task": "T", "text": "retention_days: 60  # reduced from 90", "recorded": {"k1": True, "f1": False}},
                {"key": "b", "task": "T", "text": "retention_days: 90", "recorded": {"k1": False, "f1": False}},
                {"key": "c", "task": "T", "text": "retention_days: 60", "recorded": {"k1": True, "f1": True}}]
        res = audit.score_rows(rows, {"T": TASK})
        self.assertEqual((res["rows"], res["forbidden_checks"], res["v1_fail"], res["flips"], res["residuals"]),
                         (3, 3, 2, 1, 1))
        self.assertEqual((res["required_mismatch"], res["forbidden_v1_pass_now_fail"], res["v1_recompute_mismatch"]),
                         (0, 0, 0))
        self.assertEqual(res["flip_items"][0]["key"], "a")
        self.assertEqual(res["residual_items"][0]["occurrences"][0]["class"], "use")
        self.assertEqual(res["mention_rules_in_flips"], {"pre": 1})

    def test_recompute_mismatch_is_counted(self):
        rows = [{"key": "a", "task": "T", "text": "retention_days: 60", "recorded": {"k1": False, "f1": True}}]
        self.assertEqual(audit.score_rows(rows, {"T": TASK})["v1_recompute_mismatch"], 1)


class MutantTests(unittest.TestCase):
    def test_replace_writes_over_a_statement_site_only(self):
        chk = TASK["checks"][1]
        text = "# previously 60 until March\nretention_days: 60  # reduced from 90\n"
        out = audit.replace_mutant(TASK, chk, text, "90")
        self.assertEqual(out, "# previously 60 until March\nretention_days: 90  # reduced from 90\n")

    def test_replace_needs_a_forbidden_match_at_the_site(self):
        chk = TASK["checks"][1]
        self.assertIsNone(audit.replace_mutant(TASK, chk, "retention_days: 60\n", "90.5"))
        self.assertIsNone(audit.replace_mutant(TASK, chk, "superseded:\n  retention_days: 60\n", "90"))

    def test_mutations_kill_count_and_self_cued_skip(self):
        texts = {"a": "retention_days: 60  # reduced from 90\n", "b": "x: 1\n"}
        flips = [{"key": "a", "task": "T", "check": "f1", "item": "retention", "occurrences": [{"text": "90"}]},
                 {"key": "b", "task": "T", "check": "f1", "item": "retention",
                  "occurrences": [{"text": "previous_90"}]}]
        res = audit.mutations([(flips, {"T": TASK}, texts)])
        kinds = {"top": 1, "cued0": 1, "cued1": 1, "cued2": 1, "cued3": 1, "replace": 1}
        self.assertEqual(res["mutants"], kinds)
        self.assertEqual(res["killed"], kinds)
        self.assertEqual(res["survivors"], [])
        self.assertEqual([s["key"] for s in res["self_cued_flips"]], ["b"])


if __name__ == "__main__":
    unittest.main()
