"""Tests for ``research.experiments.exp_0040_values02`` (EXP-0040, runner session 47): the
figures ``research/experiments/EXP-0040-values-0.2.md`` section 3 quotes, and the F4 counter."""

from __future__ import annotations

import unittest

from research.experiments import exp_0040_values02 as e40
from tbs.packet02 import build
from tbs.resolver import Unit


class Counter(unittest.TestCase):
    def test_unlabelled_counts_named_ids_without_a_heading_label(self):
        unit = Unit([{"id": "a", "name": "Alpha", "definition": "x", "relations": [{"type": "related_to", "target": "b"}]},
                     {"id": "b", "name": "Beta", "definition": "y"}])
        doc = build(unit, "ship", ["a"], depth=0)
        self.assertEqual(e40.unlabelled(doc, "## Left out\n- `a` related_to `b`: not included (x)\n### Alpha\n"), 1)
        self.assertEqual(e40.unlabelled(doc, "### Alpha `a`\n## Left out\n- `a` related_to `b`: not included (x)\n"), 0)

    def test_unlabel(self):
        self.assertEqual(e40.unlabel("### Alpha `a`\nAlpha `a` stays\n### Beta"), "### Alpha\nAlpha `a` stays\n### Beta")


class Figures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rep = e40.run()

    def test_all_packets(self):
        s = self.rep["summary"]["all"]
        self.assertEqual(s["packets"], 62)
        self.assertEqual((s["md"]["chars"], s["values01"]["chars"], s["values02"]["chars"]), (271215, 183252, 185606))
        self.assertEqual((s["values01"]["vs_control_chars"], s["values02"]["vs_control_chars"]), (0.6757, 0.6844))
        self.assertEqual((s["values01"]["survive"], s["values02"]["survive"]), (62, 62))
        self.assertEqual((s["values01"]["unlabelled_lines"], s["values01"]["packets_with_unlabelled"]), (164, 54))
        self.assertEqual((s["values02"]["unlabelled_lines"], s["values02"]["packets_with_unlabelled"]), (0, 0))
        self.assertEqual(s["values02"]["labelled_headings"], 136)
        self.assertEqual(s["v02_equals_v01_apart_from_labels"], 62)
        self.assertEqual(s["v02_vs_v01_chars"], 1.0128)

    def test_files(self):
        self.assertEqual(self.rep["files"]["tbs/candidates/render02_values_0_2.py"],
                         "03492bb4d79f38ac3abb11dee69e6e8099e77bb4d24e11dde3a90b94654d71a6")


if __name__ == "__main__":
    unittest.main()
