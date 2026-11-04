"""EXP-0034's analysis functions on synthetic rows (Amendment 2: P2, P3, P4, P5, P7, P8, P9, P25)."""

from __future__ import annotations

import unittest

from research.experiments import exp_0034_analysis as an

H = "claude-haiku-5-5"


def row(task, arm, passed, tokens=100.0, usd=0.001, model=H, error=None, repeat=0):
    return {"task": task, "arm": arm, "level": "G0", "repeat": repeat, "model": model, "error": error,
            "input_tokens": tokens, "cost_usd": usd,
            "checks": [{"id": f"k{i}", "kind": "required", "passed": p} for i, p in enumerate(passed)]}


def tasks(n=10):
    return [f"H{11 + i}" for i in range(n)]


class Q1Test(unittest.TestCase):
    def test_replicated_at_half_the_tokens(self):
        rows = [row(t, "2", [True] * 4, 100) for t in tasks()] + [row(t, "3", [True] * 4, 40) for t in tasks()]
        r = an.q1(rows, H)
        self.assertTrue(r["yes"], r["conditions"])
        self.assertTrue(r["decides"])
        self.assertAlmostEqual(r["token_ratio"], 0.4)

    def test_a_difference_exactly_at_the_margin_passes(self):
        # 20 checks per arm: 19/20 - 20/20 = -0.05 (EPS makes the float difference count as at the margin)
        rows = [row("H11", "2", [True] * 20, 100), row("H11", "3", [True] * 19 + [False], 50)]
        r = an.q1(rows, H)
        self.assertTrue(r["conditions"]["pooled"])
        self.assertTrue(r["conditions"]["every_task"])
        self.assertTrue(r["conditions"]["tokens"])
        self.assertFalse(r["decides"])  # 1 task < MIN_TASKS

    def test_tokens_or_one_bad_task_fail(self):
        base = [row(t, "2", [True] * 4, 100) for t in tasks()]
        r = an.q1(base + [row(t, "3", [True] * 4, 60) for t in tasks()], H)
        self.assertFalse(r["conditions"]["tokens"])
        bad = [row(t, "3", [True] * 4 if t != "H11" else [False, True, True, True], 40) for t in tasks()]
        bad[0]["checks"][1]["passed"] = False  # H11: 2 of 4 -> -0.5 on that task
        r = an.q1(base + bad, H)
        self.assertFalse(r["conditions"]["every_task"])
        self.assertFalse(r["yes"])

    def test_other_receivers_and_error_rows_are_left_out_and_counted(self):
        rows = [row("H11", "2", [True], 100), row("H11", "3", [True], 40),
                row("H11", "3", [False], 40, model="claude-sonnet-5-5"),
                row("H11", "3", [False], 40, error="cli_error")]
        r = an.q1(rows, H)
        self.assertEqual(r["pooled_diff"], 0.0)
        self.assertEqual(r["errors"]["3"], 1)


class MissingTest(unittest.TestCase):
    def test_missing_material_counts_as_failed_but_has_no_tokens(self):
        rows = [row("H11", "2", [True, True], 100), row("H11", "3S", [False, False], 0, usd=0.0, error=an.MISSING),
                row("H12", "2", [True, True], 100), row("H12", "3S", [True, True], 30)]
        c = an.compare(rows, "3S", "2", H, None)
        self.assertAlmostEqual(c["success_a"], 0.5)
        self.assertEqual(c["missing"]["3S"], 1)
        self.assertEqual([r["task"] for r in an.called(rows, "3S", H)], ["H12"])


class Q5Test(unittest.TestCase):
    def test_amortised_cost_and_break_even(self):
        rows = [row(t, "2", [True] * 4, 100, usd=0.003) for t in tasks()] + \
               [row(t, "3S", [True] * 4, 40, usd=0.0012) for t in tasks()]
        r = an.q5(rows, H, sender_tokens=600.0, sender_usd=0.09)
        self.assertAlmostEqual(r["cost_tokens"], 40 + 600 / 10)
        self.assertFalse(r["conditions"]["tokens"])        # 100 > 0.5 * 100
        self.assertEqual(r["m_star_tokens"], 60)           # ceil(600 / (50 - 40))
        self.assertFalse(r["yes"])
        self.assertEqual(r["m_star_usd"], 300)             # ceil(0.09 / (0.5 * 0.003 - 0.0012))
        r2 = an.q5(rows, H, sender_tokens=50.0, sender_usd=0.0)
        self.assertTrue(r2["conditions"]["tokens"])        # 40 + 5 <= 50
        self.assertTrue(r2["yes"])

    def test_break_even_none_when_the_receiver_alone_is_too_dear(self):
        self.assertIsNone(an.break_even(100.0, 50.0, 50.0))
        self.assertIsNone(an.break_even(100.0, 50.0, 60.0))
        self.assertEqual(an.break_even(0.0, 50.0, 40.0), 1)


class Q6Test(unittest.TestCase):
    def rows(self, s3, s5):
        return [row(t, "3S", s3, 40, usd=0.002) for t in tasks()] + [row(t, "5", s5, 45, usd=0.002) for t in tasks()]

    def test_matched_then_cost_decides_at_m10_and_m1(self):
        r = an.q6(self.rows([True] * 4, [True] * 4), H, sender_usd=0.09, writer_usd=0.08, bootstrap=False)
        self.assertTrue(r["matched"])
        self.assertEqual(r["cost"]["cheaper"], "3S")       # 0.009 + 0.002 < 0.08 + 0.002
        self.assertEqual(r["cost_m1"]["cheaper"], "5")     # 0.09 + 0.002 > 0.082
        self.assertEqual(r["m_star_usd"], 2)               # ceil(0.09 / (0.082 - 0.002))

    def test_not_matched_names_the_higher_arm(self):
        r = an.q6(self.rows([True] * 4, [True, False, False, False]), H, 0.09, 0.08, bootstrap=False)
        self.assertFalse(r["matched"])
        self.assertEqual(r["higher_success"], "3S")
        self.assertNotIn("cost", r)

    def test_a_tiny_cost_difference_is_no_difference(self):
        r = an.q6(self.rows([True] * 4, [True] * 4), H, sender_usd=0.80, writer_usd=0.08, bootstrap=False)
        self.assertEqual(r["cost"]["cheaper"], "no cost difference")  # 0.08 + 0.002 vs 0.08 + 0.002

    def test_bootstrap_interval_brackets_a_constant_difference(self):
        lo, hi = an.bootstrap_diff(self.rows([True] * 4, [True, True, True, False]), "3S", "5", H, None, n=200)
        self.assertAlmostEqual(lo, 0.25)
        self.assertAlmostEqual(hi, 0.25)


if __name__ == "__main__":
    unittest.main()
