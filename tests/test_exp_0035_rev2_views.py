"""EXP-0035: REV-0002's batch result reproduces, and every false reading has one cause."""

from __future__ import annotations

import contextlib
import io
import unittest
from unittest import mock

from research.experiments import exp_0035_rev2_views as exp


class Rev2ViewsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rep = exp.run()

    def test_reproduces_the_stored_result(self):
        self.assertEqual(self.rep["problems"], [])
        self.assertEqual(self.rep["outcome"], "failed")
        self.assertEqual(self.rep["result"]["outcome"], "failed")
        self.assertEqual(self.rep["false_readings"], 32)
        self.assertEqual(self.rep["states_value_false"], 36)
        self.assertEqual(self.rep["contract_violations"], [])
        self.assertEqual(self.rep["faults"], [])
        self.assertEqual(self.rep["recovered"]["count"], 22)
        self.assertEqual(self.rep["recovered"]["of"], 24)

    def test_outcome_does_not_rest_on_the_flagged_item(self):
        self.assertEqual(self.rep["flagged"], "B21")
        self.assertEqual(self.rep["false_readings_without_flagged"], 31)
        self.assertEqual(self.rep["outcome_without_flagged"], "failed")

    def test_families_partition_the_false_readings(self):
        fam = self.rep["families"]
        self.assertEqual(fam["invented"]["count"], 13)
        self.assertEqual(fam["faithful"]["count"], 19)
        ids = fam["invented"]["ids"] + fam["faithful"]["ids"]
        self.assertEqual(sorted(ids), sorted(exp.CAUSES))
        self.assertEqual(len(ids), len(set(ids)))

    def test_each_row_shows_the_rendered_match(self):
        self.assertEqual(len(self.rep["rows"]), 32)
        for r in self.rep["rows"]:
            self.assertIn(r["match"].lower(), r["rendered"].lower(), r["id"])
            self.assertNotEqual(r["view"], "text", r["id"])  # v1 does not read these items

    def test_a_missing_cause_is_a_problem(self):
        planted = dict(exp.CAUSES)
        del planted["B01"]
        with mock.patch.object(exp, "CAUSES", planted):
            rep = exp.run()
        self.assertTrue(any("CAUSES covers" in p for p in rep["problems"]))
        with mock.patch.object(exp, "CAUSES", planted), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(exp.main([]), 1)

    def test_main_exits_zero(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(exp.main([]), 0)


if __name__ == "__main__":
    unittest.main()
