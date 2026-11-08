"""Tests for research/experiments/exp_0048_c4_last.py: the last sender's C3 pair, and sender 63's,
from the committed copies of their handoff files.

Drafted by runner session 64; placed by runner session 65 after EXP-0048's registered run
(03:49:16Z to 03:49:38Z on 2026-11-05), with the two pairs as that run and the driver's first
run after it (03:50:54Z) printed them.
"""

from __future__ import annotations

import contextlib
import copy
import io
import json
import unittest

from research.experiments import exp_0048_c4_last as c4

RESULTS = json.loads((c4.ROOT / c4.RESULTS).read_text(encoding="utf-8"))
LAST = (64, 17546, 8460, 2.074)     # results.json's matched_sender row for sender 64
EXTRA = (63, 20969, 10782, 1.9448)  # the driver's first run after the registered run (03:50:54Z)


class C4LastTest(unittest.TestCase):
    def test_the_pair_from_the_committed_copies(self):
        got = c4.pair()
        self.assertEqual((got["sender"], got["tbs_chars"], got["nl_chars"], got["ratio"]), LAST)
        self.assertEqual(c4.check(got, RESULTS), [])

    def test_sender_63s_pair_from_the_copies_made_before_session_64_wrote(self):
        got = c4.pair(c4.EXTRA)
        self.assertEqual((got["sender"], got["tbs_chars"], got["nl_chars"], got["ratio"]), EXTRA)
        self.assertEqual(got["sha256"], c4.EXTRA_SHA256)
        self.assertEqual([m for m in RESULTS["matched_sender"] if m["sender"] == c4.EXTRA], [])

    def test_the_rule_is_the_frozen_drivers(self):
        """exp_0022.py (frozen) builds the last sender's pair with these two expressions."""
        src = (c4.ROOT / "research/experiments/exp_0022.py").read_text(encoding="utf-8")
        self.assertIn('pkt = ConceptPacket.from_json(js.read_text(encoding="utf-8")).render_markdown()', src)
        self.assertIn('"ratio": round(len(pkt) / len(note), 4), "rebuild": "not needed",', src)
        self.assertIn('"source": "both files on disk"', src)

    def test_check_finds_each_disagreement(self):
        got = c4.pair()
        for path, value, word in ((("matched_sender", -1, "ratio"), -1.0, "ratio"),
                                  (("matched_sender", -1, "tbs_chars"), -1, "tbs_chars"),
                                  (("matched_sender", -1, "source"), "receiver prompt + sender transcript", "source"),
                                  (("sources", f"session_{c4.SENDER}_handoffs", "md"), "0" * 64, "sha256")):
            wrong = copy.deepcopy(RESULTS)
            target = wrong
            for key in path[:-1]:
                target = target[key]
            target[path[-1]] = value
            problems = c4.check(got, wrong)
            self.assertEqual(len(problems), 1, problems)
            self.assertTrue(problems[0].startswith(word), problems)
        none = copy.deepcopy(RESULTS)
        none["matched_sender"] = [m for m in none["matched_sender"] if m["sender"] != c4.SENDER]
        self.assertEqual(c4.check(got, none), [f"results.json has 0 pairs for sender {c4.SENDER}"])

    def test_main(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = c4.main([])
        self.assertEqual(code, 0)
        lines = out.getvalue().splitlines()
        self.assertEqual(lines[3], "results.json: the same pair and the same two sha256")
        self.assertEqual(lines[-1], "step 0 (a): the same two sha256")


if __name__ == "__main__":
    unittest.main()
