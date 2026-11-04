"""Tests for research.experiments.exp_0041_rev7 (runner session 48): REV-0007's committed batch
on values 0.2, scored by version 3 of the batch scorer and cross-checked with version 2."""

from __future__ import annotations

import contextlib
import io
import json
import unittest
from pathlib import Path

from research.experiments import exp_0041_rev7 as exp

ROOT = Path(__file__).resolve().parent.parent
COMMITTED = ROOT / "research" / "experiments" / "EXP-0041" / "rev7.json"


class Rev7(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = exp.run()

    def test_the_batch_passes_with_two_control_errors(self):
        s = self.out["summary"]
        self.assertEqual(self.out["outcome"], "passed")
        self.assertEqual((s["items"], s["valid"], s["keep"], s["drop"]), (46, 46, 149, 141))
        self.assertEqual((s["misses"], s["leaks"], s["faults"], s["invalid"]), (0, 0, [], []))
        self.assertEqual(s["control_errors"], ["B44", "B45"])

    def test_version_2_agrees_where_it_runs(self):
        x = self.out["v2_crosscheck"]
        self.assertEqual((x["ran"], x["equal_rows"], x["unequal"]), (44, 44, []))
        self.assertEqual([r["id"] for r in x["raised"]], ["B44", "B45"])
        self.assertEqual(x["rescored_with_v2_kept"], {"misses": 0, "leaks": 0})

    def test_hashes_are_the_frozen_ones(self):
        self.assertEqual(self.out["batch"]["sha256"], "d1f9edb96570b5ec689c0cae8f03c12d3939cfbe8f344787a8e2e8f90abeb515")
        self.assertEqual(self.out["candidate"]["sha256"],
                         "03492bb4d79f38ac3abb11dee69e6e8099e77bb4d24e11dde3a90b94654d71a6")
        self.assertEqual(self.out["scorer"]["sha256"], "7177a25de004b901ced665b4c9a2f7293235f541c6274d4ba478c52056831dea")
        self.assertEqual(self.out["scorer_v2"]["sha256"],
                         "80eee7f27ac41e3fe214eb1b92de286f6f4540a330ff57c353f8357b0bf4e2d2")

    def test_the_committed_file_is_what_the_driver_writes(self):
        written = json.dumps(self.out, indent=1, ensure_ascii=False) + "\n"
        self.assertEqual(written, COMMITTED.read_text(encoding="utf-8"))

    def test_printed_lines(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            exp.main([])
        lines = buf.getvalue().splitlines()
        self.assertEqual(lines[0], "v3: passed; 46 of 46 items valid; keep 149, drop 141; misses 0, leaks 0, "
                                   "faults 0; control errors B44, B45")
        self.assertEqual(lines[1], "v2 score_item ran on 44 items, rows equal to v3's on 44; raised on "
                                   "B44 (AttributeError), B45 (AttributeError); on those, misses 0 and leaks 0 "
                                   "by v2's kept")


if __name__ == "__main__":
    unittest.main()
