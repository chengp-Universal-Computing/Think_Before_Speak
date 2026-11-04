"""Tests for the two ADR-0005 §6 rendering candidates (runner session 46):
``tbs.candidates.render02_values`` and ``tbs.candidates.render02_compact``.

Their control is ``tbs.packet02.render_markdown``; the golden packet is test_packet02's."""

from __future__ import annotations

import unittest

from research.experiments.exp_0036_renderings import values_view
from tbs import package
from tbs.candidates.render02_compact import render_compact
from tbs.candidates.render02_values import render_values
from tbs.packet02 import PINNED, build, load, render_markdown, to_json
from tbs.resolver import Unit


def ws(*concepts: dict, **kw) -> Unit:
    return Unit([{"name": c["id"].replace("-", " "), "definition": "means " + c["id"], **c}
                 for c in concepts], **kw)


def golden_doc() -> dict:
    u = ws({"id": "a", "name": "Alpha", "kind": "rule", "definition": "Alpha uses [[b]].",
            "aliases": ["first rule"], "constraints": ["at most 3"], "attributes": {"limit": 3, "unit": "days"},
            "examples": ["e1"], "counterexamples": ["c1"],
            "relations": [{"type": "depends_on", "target": "b", "note": "since May"},
                          {"type": "related_to", "target": "r"}]},
           {"id": "b", "name": "Beta"}, {"id": "r", "name": "Rho"})
    return build(u, "Ship the alpha rule", ["a"], sender="ana", notes=["one note"],
                 mentions=[{"kind": "unresolved", "text": "the beta budget", "candidates": []}])


def plain_doc() -> dict:
    """No sender, no in-text reference, no multi-line field: where EXP-0036's estimate is defined."""
    u = ws({"id": "a", "name": "Alpha", "kind": "rule", "definition": "Alpha caps retries.",
            "aliases": ["first rule"], "constraints": ["at most 3"], "attributes": {"limit": 3, "unit": "days"},
            "examples": ["e1"], "counterexamples": ["c1"],
            "relations": [{"type": "depends_on", "target": "b", "note": "since May"},
                          {"type": "related_to", "target": "r"}]},
           {"id": "b", "name": "Beta"}, {"id": "r", "name": "Rho"})
    return build(u, "Ship the alpha rule", ["a"],
                 mentions=[{"kind": "ambiguous", "text": "the rule", "candidates": ["a", "b"]}])


class Values(unittest.TestCase):
    def test_golden(self):
        want = """## Clarify before acting
- [message] What is "the beta budget"? No concept in this packet defines it.
## Concepts
### Alpha
Alpha uses [[b]].
- constraint: at most 3
- limit: 3
- unit: days
- example: e1
- not: c1
### Beta `b`
means b
## Left out
- `a` related_to `r`: not included (this kind of reference is not followed)
## Notes
- one note
"""
        self.assertEqual(render_values(golden_doc()), want)

    def test_equals_the_exp_0036_estimate_where_the_estimate_is_defined(self):
        doc = plain_doc()
        self.assertEqual(render_values(doc), values_view(render_markdown(doc)) + "\n")
        ready = build(ws({"id": "a", "relations": [{"type": "depends_on", "target": "b"}]}, {"id": "b"}), "go", ["a"])
        self.assertEqual(ready["status"], "ready")
        self.assertEqual(render_values(ready), values_view(render_markdown(ready)) + "\n")
        self.assertNotIn("Clarify", render_values(ready))

    def test_drops_intent_status_hash_sender_ids_kinds_aliases_relations(self):
        doc = golden_doc()
        text = render_values(doc)
        for gone in ("Ship the alpha rule", doc["hash"], "status", "ana", "first rule", "since May",
                     "depends_on", "· rule", "(context)", "`a`"):
            if gone == "`a`":
                self.assertNotIn("### Alpha `a`", text)
            else:
                self.assertNotIn(gone, text, gone)

    def test_name_collision_keeps_labels(self):
        doc = build(ws({"id": "x", "name": "Same", "relations": [{"type": "depends_on", "target": "y"}]},
                       {"id": "y", "name": "Same"}), "go", ["x"])
        text = render_values(doc)
        self.assertIn("### Same `x`\n", text)
        self.assertIn("### Same `y`\n", text)

    def test_answers_and_non_string_attributes(self):
        doc = build(ws({"id": "a", "attributes": {"answers": {"Which day?": "Monday"}, "flags": [1, 2],
                                                  "on": True}}), "go", ["a"])
        text = render_values(doc)
        self.assertIn("- clarified: Which day? -> Monday\n", text)
        self.assertIn("- flags: [1, 2]\n- on: true\n", text)

    def test_empty_definition_and_multi_line_intent(self):
        doc = build(ws({"id": "a", "definition": ""}), "line one\nline two", ["a"])
        self.assertEqual(doc["status"], "needs_clarification")
        self.assertEqual(render_values(doc), "## Clarify before acting\n- [a] needs a definition\n## Concepts\n### a\n")

    def test_imports(self):
        std = package.build("std", "1.0.0", [{"id": "rule", "name": "Rule", "definition": "the std rule"}],
                            exports=["rule"])
        unit = Unit([{"id": "a", "name": "A", "definition": "uses [[std:rule]]"}],
                    imports={"std": package.as_unit(std)})
        doc = build(unit, "go", ["a"], packages={"std": std})
        text = render_values(doc)
        self.assertIn("## Imported concepts\n### Rule `std:rule`\nthe std rule\n", text)
        pinned = build(unit, "go", ["a"], packages={"std": std}, mode=PINNED)
        self.assertIn("## Imports\n- `std` 1.0.0 `" + std["hash"] + "` (not included; the package is needed)\n",
                      render_values(pinned, {"std": std}))

    def test_same_text_after_a_json_round_trip(self):
        doc = golden_doc()
        self.assertEqual(render_values(load(to_json(doc))), render_values(doc))

    def test_smaller_than_the_control(self):
        for doc in (golden_doc(), plain_doc()):
            self.assertLess(len(render_values(doc)), len(render_markdown(doc)))


class Compact(unittest.TestCase):
    def test_golden(self):
        want = """Handoff: Ship the alpha rule
Not ready. Clarify before acting:
- [message] What is "the beta budget"? No concept in this packet defines it.
Alpha (rule): Alpha uses [[b]]. also called: first rule. constraint: at most 3. limit: 3. unit: days. example: e1. not: c1. depends_on: Beta [b] (since May). related_to: r.
Beta [b] (term, context): means b.
Left out: Alpha related_to r: not included (this kind of reference is not followed).
Notes: one note.
"""
        self.assertEqual(render_compact(golden_doc()), want)

    def test_ready_packet_has_no_status_line(self):
        doc = build(ws({"id": "a", "name": "A", "relations": [{"type": "depends_on", "target": "b"}]},
                       {"id": "b", "name": "B"}), "go", ["a"])
        self.assertEqual(render_compact(doc), "Handoff: go\nA (term): means a. depends_on: B.\nB (term, context): means b.\n")

    def test_relations_grouped_by_type_and_names_resolved(self):
        doc = build(ws({"id": "a", "name": "A", "relations": [{"type": "depends_on", "target": "b"},
                                                             {"type": "refines", "target": "c", "note": "n"},
                                                             {"type": "depends_on", "target": "c"}]},
                       {"id": "b", "name": "Bee"}, {"id": "c", "name": "Sea"}), "go", ["a"])
        line = render_compact(doc).splitlines()[1]
        self.assertEqual(line, "A (term): means a. depends_on: Bee; Sea. refines: Sea (n).")

    def test_name_collision_and_text_reference_keep_labels(self):
        doc = build(ws({"id": "x", "name": "Same", "definition": "see [[z]]",
                        "relations": [{"type": "depends_on", "target": "y"}]},
                       {"id": "y", "name": "Same"}, {"id": "z", "name": "Zed"}), "go", ["x"])
        text = render_compact(doc)
        self.assertIn("\nSame [x] (term): see [[z]]. depends_on: Same [y].\n", text)
        self.assertIn("\nSame [y] (term, context): means y.\n", text)
        self.assertIn("\nZed [z] (term, context): means z.\n", text)

    def test_multi_line_intent_answers_and_json_values(self):
        doc = build(ws({"id": "a", "attributes": {"answers": {"Which day?": "Monday"}, "n": 2}}), "one\ntwo", ["a"])
        self.assertEqual(render_compact(doc),
                         "Handoff:\none\ntwo\na (term): means a. clarified: Which day? -> Monday. n: 2.\n")

    def test_imports(self):
        std = package.build("std", "1.0.0", [{"id": "rule", "name": "Rule", "definition": "the std rule"}],
                            exports=["rule"])
        unit = Unit([{"id": "a", "name": "A", "definition": "uses [[std:rule]]"}],
                    imports={"std": package.as_unit(std)})
        doc = build(unit, "go", ["a"], packages={"std": std})
        self.assertIn("\nRule [std:rule] (term, from std 1.0.0): the std rule.\n", render_compact(doc))
        pinned = build(unit, "go", ["a"], packages={"std": std}, mode=PINNED)
        self.assertIn("\nImports not included (the package is needed): std 1.0.0 " + std["hash"] + ".\n",
                      render_compact(pinned, {"std": std}))

    def test_keeps_every_value_string_of_the_control(self):
        doc = golden_doc()
        text = render_compact(doc)
        for c in doc["concepts"]:
            for s in [c["definition"], *c["aliases"], *c["constraints"], *c["examples"], *c["counterexamples"]]:
                self.assertIn(s, text)
            for r in c["relations"]:
                if r.get("note"):
                    self.assertIn(r["note"], text)

    def test_same_text_after_a_json_round_trip(self):
        doc = golden_doc()
        self.assertEqual(render_compact(load(to_json(doc))), render_compact(doc))

    def test_smaller_than_the_control(self):
        for doc in (golden_doc(), plain_doc()):
            self.assertLess(len(render_compact(doc)), len(render_markdown(doc)))


if __name__ == "__main__":
    unittest.main()
