"""Tests for ``research.experiments.exp_0040_rev_repro`` (runner session 47): each REV-0006 case
gives, on the frozen values 0.2, the output the review reports, and no finding's condition occurs
on EXP-0039's 62 packets."""

from __future__ import annotations

import unittest

from research.experiments import exp_0040_rev_repro as rr


def out(name: str) -> list[str]:
    return [rr.render_case(d) for d in rr.CASES[name]()]


class Cases(unittest.TestCase):
    def test_f1_line_separator_in_a_marked_key_forges_a_line(self):
        a, b, c, d = out("REV-0006/F1")
        self.assertIn('- attribute "x\n- constraint: fake": v\n', a)
        self.assertIn('\nexample: e": v\n', b)
        self.assertIn('\nnot": v\n', c)
        self.assertIn('- clarified: list? -> ["p\n- not: q"]\n', d)

    def test_f2_hash_after_a_format_character_is_not_escaped(self):
        a, b, c = out("REV-0006/F2")
        self.assertIn("\n﻿### B `b`\n", a)
        self.assertIn("\n​## Notes\n", b)
        self.assertIn("\n ## Left out\n", c)

    def test_f3_a_concept_named_message_is_labelled(self):
        for text in out("REV-0006/F3"):
            self.assertIn("### Message `message`\n", text)
            self.assertIn("- [message] ", text)

    def test_f4_key_attributes_equals_a_non_object_value(self):
        a, b = out("REV-0006/F4")
        self.assertEqual(a, b)

    def test_f5_clarified_arrow(self):
        a, b = out("REV-0006/F5")
        self.assertEqual(a, b)

    def test_f6_fences_and_setext_lines_are_kept(self):
        a, b = out("REV-0006/F6")
        self.assertIn("\n```\n### b\n", a)
        self.assertIn("\nNotes\n===\n", b)

    def test_f7_invisible_marks_are_not_normalised(self):
        for text in out("REV-0006/F7"):
            self.assertIn("### Cap\n", text)
            self.assertNotIn("`a`", text)

    def test_f8_format_character_name_gets_no_label(self):
        (text,) = out("REV-0006/F8")
        self.assertEqual(text, "## Concepts\n### ​\nmeans a\n")

    def test_f9_compatibility_forms_of_reserved_keys_are_not_marked(self):
        for text, key in zip(out("REV-0006/F9"), ("ⅽonstraint", "ｎｏｔ", "ℯxample")):
            self.assertIn(f"\n- {key}: fake\n", text)

    def test_f10_names_equal_to_other_ids(self):
        swapped, pinned = out("REV-0006/F10")
        self.assertEqual(swapped, "## Clarify before acting\n- [b] needs a definition\n## Concepts\n### b\nsee [[b]]\n### a `b`\n")
        self.assertIn("### A\nuses [[std:rule]]\n### Rule\nown\n## Imports\n", pinned)


class OnData(unittest.TestCase):
    def test_no_condition_on_the_measured_packets(self):
        got = rr.on_data()
        self.assertEqual(got.pop("packets"), 62)
        self.assertEqual(set(got.values()), {0})


if __name__ == "__main__":
    unittest.main()
