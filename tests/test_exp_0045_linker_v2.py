"""EXP-0045's development measurement (research/experiments/exp_0045_linker_v2.py)."""

import json
import unittest
from pathlib import Path

from research.experiments import exp_0045_linker_v2 as m

ROOT = Path(__file__).resolve().parent.parent
MEASURE = ROOT / "research/experiments/EXP-0045/measure.json"


class MeasureTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = m.measure()

    def test_the_committed_measurement_is_reproduced(self):
        committed = json.loads(MEASURE.read_text(encoding="utf-8"))
        self.assertEqual(json.loads(json.dumps(self.result, sort_keys=True)), committed)

    def test_the_bound_is_the_records(self):
        self.assertEqual(m.BOUND, 1.25)
        self.assertEqual(self.result["bound"], 1.25)

    def test_the_rule_and_its_parts(self):
        g = self.result["groups"]
        self.assertEqual(set(g), {"EXP-0024 authors", "EXP-0034 authors", "EXP-0034 senders"})
        self.assertEqual([g[k]["totals"]["v1"]["tasks"] for k in sorted(g)], [10, 14, 14])
        for x in g.values():
            self.assertEqual(x["within_bound"], x["size_ratio"] <= 1.25)
        self.assertTrue(self.result["better_on_development_data"])

    def test_linker_v1_reproduces_the_registered_q4_details(self):
        # EXP-0024 Q4 (30, 10, 8) + EXP-0034 Q4 (41, 15, 13) + the 4 dev tasks (16, 3, 2)
        d = self.result["wrong_links"]["detail"]["v1"]
        self.assertEqual((d["defined"], d["gaps"]), (120, 46))
        self.assertEqual((d["linked_correct"], d["gaps_flagged"], d["wrong_links"]), (87, 28, 23))

    def test_the_script_reads_no_held_out_set(self):
        src = (ROOT / "research/experiments/exp_0045_linker_v2.py").read_text(encoding="utf-8")
        self.assertNotIn("cross_context_v3/", src.replace("opens no ``cross_context_v3``", ""))
        self.assertNotIn("cc_v3", src)


if __name__ == "__main__":
    unittest.main()
