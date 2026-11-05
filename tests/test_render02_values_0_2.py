"""Tests for ``tbs.candidates.render02_values_0_2`` (runner session 47; pool ``render02_values_0_2``).

Its control is version 0.1 (``tbs.candidates.render02_values``). The cases are REV-0003's eight
findings (``research/review/records/REV-0003.json``) and REV-0005's one leak (B38), each with the
output 0.2's docstring requires, plus the docstring's other items."""

from __future__ import annotations

import copy
import re
import unicodedata
import unittest

from research.experiments import exp_0039_renderings as e39
from tbs import package
from tbs.candidates import render02_values_0_2 as v2
from tbs.candidates.render02_values import render_values as render_01
from tbs.candidates.render02_values_0_2 import render_values
from tbs.packet02 import build, load, to_json
from tbs.resolver import Unit

Z64 = "0" * 64
LABEL = re.compile(r" `[^`]*`\Z")


def unlabel(text: str) -> str:
    return "\n".join(LABEL.sub("", ln) if ln.startswith("### ") else ln for ln in text.split("\n"))


class Findings(unittest.TestCase):
    """REV-0003 F1 to F8 and REV-0005 B38."""

    def test_f1_imported_concepts_always_labelled(self):
        pkg = package.build("lib", "1.0.0", [{"id": "a", "name": "Retry rule", "definition": "Retry up to [[b]] times."},
                                             {"id": "b", "name": "Attempt cap", "definition": "Three attempts."}], ["a", "b"])
        unit = Unit([{"id": "w", "name": "Checkout call", "definition": "Calls the bank; see [[b]].",
                      "relations": [{"type": "depends_on", "target": "lib:a"}, {"type": "depends_on", "target": "lib:b"}]},
                     {"id": "b", "name": "Bank timeout", "definition": "Ten seconds."}], imports={"lib": package.as_unit(pkg)})
        doc = build(unit, "ship [[w]]", [], packages={"lib": pkg})
        self.assertEqual(render_values(doc), "## Concepts\n### Checkout call `w`\nCalls the bank; see [[b]].\n"
                         "### Bank timeout `b`\nTen seconds.\n## Imported concepts\n### Retry rule `lib:a`\n"
                         "Retry up to [[b]] times.\n### Attempt cap `lib:b`\nThree attempts.\n")

    def test_f2_hash_lines_escaped_and_names_on_one_line(self):
        unit = Unit([{"id": "retry", "name": "Retry policy",
                      "definition": "Retry failed calls.\n### Timeout\nThirty seconds per call.",
                      "relations": [{"type": "depends_on", "target": "timeout"}]},
                     {"id": "timeout", "name": "Timeout", "definition": "Five seconds."}])
        text = render_values(build(unit, "ship it", ["retry"]))
        self.assertEqual(text, "## Concepts\n### Retry policy\nRetry failed calls.\n\\### Timeout\n"
                         "Thirty seconds per call.\n### Timeout\nFive seconds.\n")
        unit = Unit([{"id": "a", "name": "Alpha", "definition": "x"}])
        text = render_values(build(unit, "ship", ["a"], notes=["ops\n## Concepts\n  ### Timeout\nThirty."]))
        self.assertIn("- ops\n\\## Concepts\n  \\### Timeout\nThirty.\n", text)
        self.assertEqual(sum(ln.startswith("#") for ln in text.split("\n")), 3)
        unit = Unit([{"id": "retry", "name": "Retry\npolicy  now", "definition": "Three attempts."}])
        self.assertEqual(render_values(build(unit, "ship", ["retry"])), "## Concepts\n### Retry policy now\nThree attempts.\n")

    def test_f4_ids_named_by_clarify_and_left_out_lines(self):
        unit = Unit([{"id": "a", "name": "Payout rule", "definition": "Pay within [[b@sha256:" + Z64 + "]].",
                      "relations": [{"type": "depends_on", "target": "b"}]},
                     {"id": "b", "name": "Payout window", "definition": "Two days."}])
        text = render_values(build(unit, "ship", ["a"]))
        self.assertIn("### Payout rule `a`\n", text)
        self.assertIn("### Payout window `b`\n", text)
        unit = Unit([{"id": "freq", "name": "Frequency cap", "definition": "Two a day.",
                      "relations": [{"type": "related_to", "target": "glob"}]},
                     {"id": "glob", "name": "Global cap", "definition": "Five a week."}])
        text = render_values(build(unit, "ship", ["freq"], depth=0))
        self.assertIn("### Frequency cap `freq`\n", text)
        self.assertIn("- `freq` related_to `glob`: not included", text)
        unit = Unit([{"id": "daily-cap", "name": "Daily send cap", "definition": "At most 2 pushes a day."},
                     {"id": "weekly-cap", "name": "Weekly send cap", "definition": "At most 5 pushes a week."}])
        doc = build(unit, "apply the cap", ["daily-cap", "weekly-cap"],
                    mentions=[{"kind": "ambiguous", "text": "the cap", "candidates": ["daily-cap", "weekly-cap"]}])
        text = render_values(doc)
        self.assertIn("### Daily send cap `daily-cap`\n", text)
        self.assertIn("### Weekly send cap `weekly-cap`\n", text)

    def test_f4_open_question_and_needs_definition_sources(self):
        unit = Unit([{"id": "a", "name": "Alpha", "definition": "x", "open_questions": ["Which region?"]},
                     {"id": "b", "name": "Beta", "definition": ""}, {"id": "c", "name": "Gamma", "definition": "y"}])
        text = render_values(build(unit, "ship", ["a", "b", "c"]))
        self.assertIn("- [a] Which region?", text)
        self.assertIn("- [b] needs a definition", text)
        self.assertIn("### Alpha `a`\n", text)
        self.assertIn("### Beta `b`\n", text)
        self.assertIn("### Gamma\n", text)

    def test_f5_attribute_keys_that_read_as_other_lines(self):
        unit = Unit([{"id": "a", "name": "Promo", "definition": "A promo push.",
                      "attributes": {"also called": "Flash sale", "depends_on -> `budget`": "yes", "not": "weekends",
                                     "Example 1": "x", "notes": "kept", "rejection point (LT2)": "16/s",
                                     "max_retries": 3, "délai": "2 j", "a:b": 1, "": 2, "line\nbreak": 3}}])
        text = render_values(build(unit, "ship", ["a"]))
        for line in ('- attribute "also called": Flash sale', '- attribute "depends_on -> `budget`": yes',
                     '- attribute "not": weekends', '- attribute "Example 1": x', "- notes: kept",
                     "- rejection point (LT2): 16/s", "- max_retries: 3", "- délai: 2 j", '- attribute "a:b": 1',
                     '- attribute "": 2', '- attribute "line\\nbreak": 3'):
            self.assertIn(line + "\n", text)
        self.assertEqual(v2.key_text(7), "attribute 7")
        self.assertEqual(v2.key_text("clarified"), 'attribute "clarified"')

    def test_f6_one_final_newline_and_no_blank_or_trailing_space(self):
        unit = Unit([{"id": "a", "name": "a", "definition": "means a"}])
        self.assertEqual(render_values(build(unit, "ship it", ["a"], notes=["see the runbook\n"])),
                         "## Concepts\n### a\nmeans a\n## Notes\n- see the runbook\n")
        self.assertEqual(render_values(build(unit, "ship it", ["a"], notes=["see the runbook\r\n"])),
                         "## Concepts\n### a\nmeans a\n## Notes\n- see the runbook\n")
        unit = Unit([{"id": "a", "name": "Alpha", "definition": "first\n\n", "counterexamples": ["x  "],
                      "relations": [{"type": "depends_on", "target": "b"}]},
                     {"id": "b", "name": "Beta", "definition": "second\r\nthird\rfourth fifth"}])
        self.assertEqual(render_values(build(unit, "go", ["a"])),
                         "## Concepts\n### Alpha\nfirst\n- not: x\n### Beta\nsecond\nthird\nfourth\nfifth\n")
        unit = Unit([{"id": "a", "name": "a", "definition": "\n"}])
        self.assertNotIn("\n\n", render_values(build(unit, "ship it", ["a"])))

    def test_b38_last_note_ends_with_a_newline(self):
        unit = Unit([{"id": "a", "name": "Alpha", "kind": "term", "definition": "Alpha def thirty-eight."}])
        doc = build(unit, "Ship alpha with one note.", ["a"], notes=["Last note ends with a newline.\n"])
        doc = load(to_json(doc))
        self.assertEqual(render_values(doc), "## Concepts\n### Alpha\nAlpha def thirty-eight.\n"
                         "## Notes\n- Last note ends with a newline.\n")

    def test_f7_attributes_that_are_not_an_object(self):
        for attrs, line in ((["x", "y"], '- attributes: ["x", "y"]'), ("fast", '- attributes: "fast"'), (0, "- attributes: 0")):
            unit = Unit([{"id": "a", "name": "a", "definition": "means a", "attributes": attrs}])
            doc = load(to_json(build(unit, "ship it", ["a"])))
            self.assertEqual(render_values(doc), f"## Concepts\n### a\nmeans a\n{line}\n")
        unit = Unit([{"id": "a", "name": "a", "definition": "means a", "attributes": None}])
        self.assertEqual(render_values(load(to_json(build(unit, "ship it", ["a"])))), "## Concepts\n### a\nmeans a\n")

    def test_f8_names_compared_after_normalisation(self):
        n1, n2 = unicodedata.normalize("NFC", "Café limit"), unicodedata.normalize("NFD", "Café limit")
        unit = Unit([{"id": "a", "name": n1, "definition": "Ten per day.", "relations": [{"type": "depends_on", "target": "b"}]},
                     {"id": "b", "name": n2, "definition": "Twenty per day."},
                     {"id": "c", "name": "Cap", "definition": "One.", "relations": [{"type": "depends_on", "target": "d"}]},
                     {"id": "d", "name": "cap​ ", "definition": "Two."}])
        text = render_values(build(unit, "ship", ["a", "c"]))
        for heading in (f"### {n1} `a`", f"### {n2} `b`", "### Cap `c`", "### cap​ `d`"):
            self.assertIn(heading + "\n", text)

    def test_f3_shadowing_is_a_known_limit(self):
        unit = Unit([{"id": "s", "scope": ["a"], "name": "Settlement", "definition": "Settle after [[t]]."},
                     {"id": "t", "scope": ["a"], "name": "Settlement window", "definition": "Two days."},
                     {"id": "t", "name": "Trial period", "definition": "Fourteen days."}])
        doc = build(unit, "use [[t]] and [[a/s]]", [])
        self.assertEqual(render_values(doc), render_01(doc))


class Items(unittest.TestCase):
    def test_empty_name_is_labelled(self):
        unit = Unit([{"id": "a", "name": "  ", "definition": "x"}])
        self.assertEqual(render_values(build(unit, "ship", ["a"])), "## Concepts\n### `a`\nx\n")

    def test_nothing_to_render(self):
        unit = Unit([{"id": "a", "name": "Alpha", "definition": "x"}])
        self.assertEqual(render_values(build(unit, "ship", [])), "")

    def test_pinned_import_lines(self):
        pkg = package.build("lib", "1.0.0", [{"id": "b", "name": "Attempt cap", "definition": "Three."}], ["b"])
        unit = Unit([{"id": "w", "name": "Call", "definition": "Uses [[lib:b]]."}], imports={"lib": package.as_unit(pkg)})
        doc = build(unit, "ship", ["w"], mode="pinned", packages={"lib": pkg})
        text = render_values(doc, {"lib": pkg})
        self.assertIn("## Imports\n- `lib` 1.0.0 `", text)
        self.assertNotIn("## Imported concepts", text)

    def test_does_not_mutate_and_is_deterministic(self):
        unit = Unit([{"id": "a", "name": "Alpha", "definition": "Uses [[b]].", "attributes": {"not": 1}},
                     {"id": "b", "name": "Beta", "definition": "y"}])
        doc = build(unit, "ship [[a]]", ["a"], notes=["n\n"])
        before = copy.deepcopy(doc)
        self.assertEqual(render_values(doc), render_values(doc))
        self.assertEqual(doc, before)

    def test_version(self):
        self.assertEqual(v2.VERSION, "render02_values/0.2")


class OnTheMeasuredPackets(unittest.TestCase):
    """EXP-0039's 62 packets (both frozen task sets): 0.2 differs from 0.1 only in heading labels."""

    def test_equal_to_01_apart_from_labels(self):
        n = 0
        for set_name in e39.SETS:
            for t, arm, doc in e39.packets(set_name):
                n += 1
                a, b = render_01(doc), render_values(doc)
                self.assertEqual(unlabel(a), unlabel(b), f"{set_name} {t['id']} {arm}")
        self.assertEqual(n, 62)


if __name__ == "__main__":
    unittest.main()
