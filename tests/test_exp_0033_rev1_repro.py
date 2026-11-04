"""EXP-0033: REV-0001's findings on the frozen checker v2 0.2 stay reproduced (and the review record agrees)."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from research.experiments import exp_0033_rev1_repro as rp

ROOT = Path(__file__).resolve().parent.parent


class ReproTest(unittest.TestCase):
    def setUp(self):
        self.lines = rp.lines()

    def test_candidate_is_the_frozen_one(self):
        self.assertTrue(self.lines[0].endswith("frozen yes"), self.lines[0])

    def test_false_readings_are_v2_only(self):
        for line in self.lines[1:]:
            fid = line.split()[0]
            if fid in ("F12", "F13", "F14") or fid == "F2" or "defined referent" in line:
                continue
            with self.subTest(line):
                self.assertIn("v1 no    v2 reads", line)

    def test_robustness_and_miss_cases_against_their_controls(self):
        rows = [l for l in self.lines if l.split()[0] in ("F12", "F13", "F14")]
        for line in rows:
            with self.subTest(line):
                if "control" in line:
                    self.assertIn("v2 reads", line)
                else:
                    self.assertIn("v2 no ", line)

    def test_referent_cases(self):
        f2 = [l for l in self.lines if l.startswith("F2 ")]
        self.assertEqual(len(f2), 2)
        for line in f2:
            self.assertIn("v1 g1 flagged with value False, g2 omitted; v2 g1 flagged with value True, g2 fabricated", line)
        self.assertTrue(any("v1 r1 flagged (k1 False); v2 r1 correct (k1 True)" in l for l in self.lines))

    def test_saved_output_matches(self):
        saved = (ROOT / "research" / "experiments" / "EXP-0033" / "rev1_repro.txt").read_text(encoding="utf-8")
        self.assertEqual(saved.rstrip("\n").splitlines(), self.lines)

    def test_every_recorded_finding_is_covered_and_reproduced(self):
        rec = json.loads((ROOT / "research" / "review" / "records" / "REV-0001.json").read_text(encoding="utf-8"))
        covered = {l.split()[0] for l in self.lines[1:]}
        ids = {f["id"] for f in rec["findings"]}
        self.assertEqual(ids, covered)
        self.assertTrue(all(f["reproduced"] and not f["fixed"] for f in rec["findings"]))


if __name__ == "__main__":
    unittest.main()
