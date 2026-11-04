"""Tests for EXP-0030's audit helpers and the committed EXP-0024 forbidden-cue review."""

import unittest

from research.experiments import exp_0024_forbidden_cues as cues
from research.experiments import exp_0030_checker_v2 as audit

K1 = [r"(?<![\d.])3(?:\.0+)?\s*(?:%|percent)"]
K2 = [r"(?<![\d.])2(?:\.0+)?\s*(?:%|percent)"]
TASK = {"id": "T", "checks": [{"id": "k1", "kind": "required", "any_of": K1},
                              {"id": "k2", "kind": "forbidden", "any_of": K2}]}


class FlipTests(unittest.TestCase):
    def test_flips_lists_only_differences(self):
        self.assertEqual(audit.flips(TASK, "threshold: 3%"), [])
        f = audit.flips(TASK, "threshold_percent: 3\nold_threshold_percent: 2")
        self.assertEqual([(x["check"], x["v1"], x["v2"]) for x in f], [("k1", False, True), ("k2", True, False)])
        self.assertEqual(f[0]["view"], "units_word")

    def test_mutate_replaces_the_value_on_the_recorded_line_only(self):
        text = "a: 3\nthreshold_percent: 3\nnote: 3 is current"
        self.assertEqual(audit._mutate(text, 2, "3", "2"), "a: 3\nthreshold_percent: 2\nnote: 3 is current")
        self.assertEqual(audit._mutate("x: 13\ny: 3.5", 1, "3", "2"), None)  # never inside another number

    def test_foreign_counts_passes_on_other_tasks_only(self):
        other = {"id": "U", "checks": [{"id": "u1", "kind": "required", "any_of": K1}]}
        res = audit.foreign([("r1", "T", "rate_percent: 3")], {"T": TASK, "U": other})
        self.assertEqual((res["artifact_check_pairs"], res["v1_pass"], res["v2_pass"]), (1, 0, 1))
        self.assertEqual(res["v2_only"][0]["foreign_task"], "U")


class ForbiddenCueTests(unittest.TestCase):
    def test_parent_is_the_nearest_shallower_line(self):
        lines = ["do_not_use:", "  - 28 days", "", "  - 14 days"]
        self.assertEqual(cues.parent(lines, 3), "do_not_use:")
        self.assertEqual(cues.parent(lines, 0), "")

    def test_recorded_totals(self):
        # Pins the numbers recorded in EXP-0024 (sessions 34 and 35) on the committed rows.
        g1 = cues.review(["2", "3", "3L", "4"], "G1")
        self.assertEqual((g1["total"], g1["total_cued"], len(g1["uncued"])), (97, 73, 24))
        self.assertEqual(g1["failures"], {"2": 25, "3": 27, "3L": 24, "4": 21})
        g0 = cues.review(["2", "3", "3L", "4"], "G0")
        self.assertEqual((g0["total"], g0["total_cued"]), (90, 79))


if __name__ == "__main__":
    unittest.main()
