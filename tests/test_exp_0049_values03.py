"""Tests for ``research.experiments.exp_0049_values03`` (Cycle 05): the driver's own helpers, and
its committed results recomputed (byte identity, compression, EXP-0046's P1 and P2 on 0.3)."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from research.experiments import exp_0049_values03 as d

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "research" / "experiments" / "EXP-0049" / "results.json"


class Helpers(unittest.TestCase):
    def test_json_written(self):
        self.assertEqual(d.json_written(None), [])
        self.assertEqual(d.json_written([1, 2]), [[1, 2]])
        self.assertEqual(d.json_written("fast"), ["fast"])
        attrs = {"owner": "ann", "limit": 3, "a: b": "c", "answers": {"q?": ["x"], "r?": "s"}}
        self.assertEqual(d.json_written(attrs), [3, "a: b", ["x"]])

    def test_affected(self):
        from research.experiments import exp_0040_rev_repro as rr
        from tbs import packet02 as p2

        def doc(attrs):
            return rr.rt(p2.build(rr.ws({"id": "a", "attributes": attrs}), "go", ["a"]))

        self.assertTrue(all(d.affected(x) for x in rr.f1()))
        self.assertFalse(d.affected(doc({"owner": "x" + chr(0x2028) + "y"})))     # a raw string value
        self.assertTrue(d.affected(doc({"owner": ["x" + chr(0x200B)]})))
        self.assertFalse(d.affected(doc({"owner": ["x" + chr(0x0A)]})))           # json.dumps escapes it


class CommittedResults(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.committed = json.loads(RESULTS.read_text(encoding="utf-8"))
        cls.fresh = d.run()

    def test_recomputed_results_equal_the_committed_file(self):
        self.assertEqual(json.dumps(self.fresh, indent=1, ensure_ascii=True) + "\n", RESULTS.read_text(encoding="utf-8"))

    def test_the_findings(self):
        bi = self.committed["byte_identity"]
        self.assertEqual((bi["exp_0039_62"]["packets"], bi["exp_0039_62"]["differ"]), (62, 0))
        self.assertEqual(bi["exp_0042"]["differ"], 0)
        self.assertEqual(bi["exp_0046_seeded"]["differ_by_tag"], {"separator_json": 30, "separator_key": 30})
        for r in bi.values():
            self.assertEqual((r["differ_not_affected"], r["affected_not_differ"]), ([], []))
        c = self.committed["compression"]["all"]
        self.assertEqual(c["values03"], c["values02"])
        self.assertEqual(c["values02"]["vs_control_chars"], 0.6844)
        fid = self.committed["fidelity"]
        self.assertTrue(fid["values_0_2_equals_exp_0046_committed"])
        for ingredient in ("separator_key", "separator_json"):
            self.assertEqual(fid["values_0_2"]["by_tag"][ingredient]["p2_fail"], 30)
            self.assertEqual(fid["values_0_3"]["by_tag"][ingredient]["p2_fail"], 0)
        self.assertEqual(fid["values_0_3_p1_misses_in_its_json_form"], {"missed": 60, "in_0_3_json_form": 60})


if __name__ == "__main__":
    unittest.main()
