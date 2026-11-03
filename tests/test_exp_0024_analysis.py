"""EXP-0024 analysis: the section 8 decision rules on synthetic rows (no data exists yet)."""

from __future__ import annotations

import unittest

from research.experiments import exp_0024_analysis as an


def row(task, arm, passed, tokens=1000, level="G0", repeat=0, refs=None, error=""):
    return {"task": task, "arm": arm, "level": level, "repeat": repeat, "error": error,
            "input_tokens": tokens, "output_tokens": 100, "cost_usd": 0.01,
            "checks": [{"id": f"k{i}", "kind": "required", "passed": p} for i, p in enumerate(passed)]
            + [{"id": "f0", "kind": "forbidden", "passed": False}],
            "referents": refs or {}}


class Q1Q2(unittest.TestCase):
    def test_q1_yes_and_its_three_conditions(self):
        rows = [row(t, "2", [True] * 10, tokens=4000) for t in ("H01", "H02")]
        rows += [row(t, "3", [True] * 9 + [False], tokens=1500) for t in ("H01", "H02")]
        out = an.q1(rows)
        self.assertAlmostEqual(out["pooled_diff"], -0.1)
        self.assertFalse(out["yes"])                     # 0.10 below arm 2, beyond the 0.05 margin
        rows = [r for r in rows if r["arm"] == "2"] + [row(t, "3", [True] * 10, tokens=1500) for t in ("H01", "H02")]
        self.assertTrue(an.q1(rows)["yes"])
        rows = [r for r in rows if r["arm"] == "2"] + [row(t, "3", [True] * 10, tokens=2500) for t in ("H01", "H02")]
        self.assertFalse(an.q1(rows)["yes"])             # tokens 0.625 of arm 2

    def test_margins_are_inclusive(self):
        rows = [row("H01", "2", [True] * 20), row("H01", "3", [True] * 19 + [False], tokens=100)]
        out = an.q1(rows)
        self.assertLess(out["pooled_diff"], -0.05)        # floating point: -0.05000000000000004
        self.assertTrue(out["yes"])                       # exactly at the margin counts

    def test_q1_per_task_margin_and_keep(self):
        rows = [row("H01", "2", [True] * 5), row("H02", "2", [True] * 100),
                row("H01", "3", [False, True, True, True, True], tokens=100),
                row("H02", "3", [True] * 100, tokens=100)]
        self.assertTrue(an.q1(rows)["yes"])               # H01 at -0.20, the task margin
        rows[2]["checks"][1]["passed"] = False             # H01 at -0.40; pooled still -0.019
        out = an.q1(rows)
        self.assertGreater(out["pooled_diff"], -0.05)
        self.assertFalse(out["yes"])
        keep = {"H01": {"k2", "k3", "k4"}, "H02": {f"k{i}" for i in range(100)}}
        self.assertTrue(an.q1(rows, keep)["yes"])         # the dropped checks no longer count

    def test_errors_are_left_out(self):
        rows = [row("H01", "2", [True]), row("H01", "3", [True], tokens=10),
                row("H01", "3", [False], tokens=10, error="timeout")]
        self.assertEqual(an.q1(rows)["checks"], [1, 1])

    def test_q2_needs_size_and_consistency(self):
        tasks = [f"H0{i}" for i in range(1, 9)]
        rows = [row(t, "4", [True] * 5 + [False] * 5) for t in tasks]
        rows += [row(t, "3", [True] * 7 + [False] * 3) for t in tasks]
        self.assertTrue(an.q2(rows)["form_effect"])
        rows = [r for r in rows if r["arm"] == "4"] + [row(t, "3", [True] * (7 if i < 5 else 4) + [False] * (3 if i < 5 else 6))
                                                      for i, t in enumerate(tasks)]
        out = an.q2(rows)
        self.assertEqual(out["same_sign_tasks"], 5)
        self.assertFalse(out["form_effect"])


class Q3(unittest.TestCase):
    def test_arm1_risk_and_3L_signal(self):
        d = lambda o: {"defined": True, "outcome": o}
        g = lambda o, v=False: {"defined": False, "outcome": o, "flagged_with_value": v}
        rows = [row("H01", "1", [False], refs={"r1": d("wrong"), "r2": d("flagged"), "r3": d("omitted"),
                                               "r4": d("wrong"), "g1": g("fabricated")})]
        out = an.q3(rows)
        self.assertEqual(out["a_arm1_defined"]["n"], 4)
        self.assertEqual(out["a_arm1_defined"]["wrong"], 0.5)
        self.assertTrue(out["a_measured_risk"])
        rows = [row("H01", "3", [True], repeat=k, refs={"g1": g("fabricated")}) for k in range(2)]
        rows += [row("H01", "3L", [True], repeat=k, refs={"g1": g("flagged", True)}) for k in range(2)]
        out = an.q3(rows)
        self.assertEqual(out["b_3L_vs_3"]["pairs"], 2)
        self.assertTrue(out["b_signal"])
        self.assertEqual(out["b_gaps_by_arm"]["3L"]["flagged_with_value"], 1.0)


class Q4(unittest.TestCase):
    def test_detection_and_rates(self):
        gold = [(0, 10), (20, 30)]
        d = an.detection([(5, 8), (40, 45), None], gold)
        self.assertEqual((d["covered"], d["useful"], d["items"]), (1, 1, 3))
        r = an.rates([d, an.detection([(20, 25)], [(21, 22)])])
        self.assertAlmostEqual(r["recall"], 2 / 3)
        self.assertAlmostEqual(r["precision"], 2 / 4)
        self.assertEqual(an.locate("use the cap", "the cap"), (4, 11))
        self.assertIsNone(an.locate("use the cap", "the limit"))

    def test_decision_thresholds(self):
        linker = {"recall": 0.7, "precision": 0.6}
        self.assertEqual(an.q4_decision(linker, {"recall": 0.5, "precision": 0.6}, [{"recall": 0.9}]),
                         {"beats_surface_rules": True, "clears_model_bar": False})
        self.assertEqual(an.q4_decision(linker, {"recall": 0.51, "precision": 0.6}, [{"recall": 0.75}]),
                         {"beats_surface_rules": False, "clears_model_bar": True})

    def test_linker_detail(self):
        gold = [{"span": [0, 10], "defined": True, "concept": "a"},
                {"span": [20, 30], "defined": False, "concept": None},
                {"span": [40, 50], "defined": True, "concept": "b"},
                {"span": [60, 70], "defined": False, "concept": None}]
        entries = [{"kind": "linked", "span": [2, 6], "candidates": ["a"]},
                   {"kind": "linked", "span": [7, 9], "candidates": ["m"]},      # a second concept named
                   {"kind": "unresolved", "span": [20, 24], "candidates": []},
                   {"kind": "linked", "span": [41, 45], "candidates": ["c"]},     # the wrong definition
                   {"kind": "linked", "span": [61, 65], "candidates": ["d"]}]     # a gap linked
        self.assertEqual(an.linker_detail(entries, gold),
                         {"defined": 2, "linked_correct": 1, "gaps": 2, "gaps_flagged": 1,
                          "wrong_links": 2, "extra_links": 1})


if __name__ == "__main__":
    unittest.main()
