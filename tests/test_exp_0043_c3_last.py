"""Tests for research/experiments/exp_0043_c3_last.py: session 50's C3 pair from the committed
copies of its handoff files (runner session 52)."""

from __future__ import annotations

import contextlib
import copy
import io
import json
import unittest

from research.experiments import exp_0043_c3_last as c3

RESULTS = json.loads((c3.ROOT / c3.RESULTS).read_text(encoding="utf-8"))


class C3LastTest(unittest.TestCase):
    def test_the_pair_from_the_committed_copies(self):
        got = c3.pair()
        self.assertEqual((got["sender"], got["tbs_chars"], got["nl_chars"], got["ratio"]), (50, 13076, 7197, 1.8169))
        self.assertEqual(c3.check(got, RESULTS), [])

    def test_the_rule_is_the_frozen_drivers(self):
        """exp_0022.py (frozen) builds the last sender's pair with these two expressions."""
        src = (c3.ROOT / "research/experiments/exp_0022.py").read_text(encoding="utf-8")
        self.assertIn('pkt = ConceptPacket.from_json(js.read_text(encoding="utf-8")).render_markdown()', src)
        self.assertIn('"ratio": round(len(pkt) / len(note), 4), "rebuild": "not needed",', src)
        self.assertIn('"source": "both files on disk"', src)

    def test_check_finds_each_disagreement(self):
        got = c3.pair()
        for path, value, word in ((("matched_sender", -1, "ratio"), 1.82, "ratio"),
                                  (("matched_sender", -1, "tbs_chars"), 13075, "tbs_chars"),
                                  (("matched_sender", -1, "source"), "receiver prompt + sender transcript", "source"),
                                  (("sources", "session_50_handoffs", "md"), "0" * 64, "sha256")):
            wrong = copy.deepcopy(RESULTS)
            target = wrong
            for key in path[:-1]:
                target = target[key]
            target[path[-1]] = value
            problems = c3.check(got, wrong)
            self.assertEqual(len(problems), 1, problems)
            self.assertTrue(problems[0].startswith(word), problems)
        none = copy.deepcopy(RESULTS)
        none["matched_sender"] = [m for m in none["matched_sender"] if m["sender"] != 50]
        self.assertEqual(c3.check(got, none), ["results.json has 0 pairs for sender 50"])

    def test_main(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = c3.main([])
        self.assertEqual(code, 0)
        lines = out.getvalue().splitlines()
        self.assertEqual(lines[0], "sender 50: packet 13,076 chars, prose 7,197 chars, ratio 1.82 (1.8169)")
        self.assertEqual(lines[-1], "results.json: the same pair and the same two sha256")


if __name__ == "__main__":
    unittest.main()
