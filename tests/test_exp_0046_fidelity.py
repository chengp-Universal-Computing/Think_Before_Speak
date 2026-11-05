"""Tests for EXP-0046's fidelity properties (research/experiments/exp_0046_fidelity.py)."""

from __future__ import annotations

import hashlib
import json
import unittest
from collections import Counter

from research.experiments import exp_0046_fidelity as f
from tbs import packet02 as p2
from tbs.candidates.render02_values_0_2 import render_values
from tbs.resolver import Unit

LS = chr(0x2028)


def ws(*concepts):
    return Unit([{"name": c["id"], "definition": "means " + c["id"], **c} for c in concepts])


def case(*concepts, intent="go", primaries=None, **options):
    doc = p2.load(p2.to_json(p2.build(ws(*concepts), intent, primaries or [c["id"] for c in concepts], **options)))
    return f.Case("test", doc, None, {"test"})


def values_row(c):
    keeps = f.kept_fields()["renderings"]["values_0_2"]["keeps"]
    return f.check_case(c, "values_0_2", render_values, keeps)


class KeptFieldsTest(unittest.TestCase):
    def test_the_listing_is_the_file_hashed_before_the_first_run(self):
        data = f.KEPT_FILE.read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(), f.KEPT_SHA256)
        kept = f.kept_fields()
        self.assertEqual(set(kept["renderings"]), set(f.renderers()))
        for name, entry in kept["renderings"].items():
            self.assertLessEqual(set(entry["keeps"]) | set(entry["drops"]), set(kept["fields"]), name)
            self.assertFalse(set(entry["keeps"]) & set(entry["drops"]), name)

    def test_the_values_renderings_drop_the_packet_metadata(self):
        kept = f.kept_fields()["renderings"]
        for name in ("values_0_1", "values_0_2"):
            for fld in ("packet.intent", "packet.status", "packet.hash", "concept.kind", "concept.relation_types"):
                self.assertIn(fld, kept[name]["drops"])
        self.assertEqual(kept["markdown"]["drops"], {})


class ReaderTest(unittest.TestCase):
    def test_reads_the_values_grammar(self):
        r = f.read("## Concepts\n### Alpha `a`\ndef\n- constraint: x\n- owner: y\n- example: z\n"
                   "- attribute \"k: 1\": v\n- clarified: which? -> yes\n## Notes\n- n\n")
        self.assertEqual(r.items, Counter({("section", "Concepts"): 1, ("concept", 0): 1,
                                           ("field", 0, "constraint", None): 1, ("field", 0, "attribute", "owner"): 1,
                                           ("field", 0, "example", None): 1, ("field", 0, "attribute", "k: 1"): 1,
                                           ("field", 0, "clarified", "which?"): 1, ("section", "Notes"): 1,
                                           ("entry", "Notes"): 1}))
        self.assertEqual(r.headings, [("Alpha", "a")])

    def test_reads_the_control_heading_tail(self):
        r = f.read("# TBS Packet: go\n\n- status: **ready**\n## Concepts\n### Alpha `a`" + f.MIDDLE_DOT + "term (context)\n")
        self.assertEqual(r.headings, [("Alpha", "a")])
        self.assertEqual(r.items[("meta", "status")], 1)
        self.assertEqual(r.items[("heading", 1)], 1)

    def test_is_strict(self):
        r = f.read("## Concepts\n### A\nd\n" + chr(0xFEFF) + "## Notes\n\\## Left out\n- " + chr(0xFF4E) + chr(0xFF4F) + chr(0xFF54) + ": x\n"
                   "e" + LS + "- example: y\nNotes\n===\n```\n### B\n```\n")
        self.assertEqual(r.items[("section", "Notes")], 1)          # a format character before '#'
        self.assertEqual(r.items[("section", "Left out")], 0)       # an escaped '#'
        self.assertEqual(r.items[("heading", 1)], 1)                # setext
        self.assertEqual(r.items[("fence",)], 1)
        self.assertEqual(r.items[("concept", 1)], 0)                # inside the fence

    def test_nfkc_prefixes_and_line_separators(self):
        r = f.read("## Concepts\n### A\n- " + chr(0xFF4E) + chr(0xFF4F) + chr(0xFF54) + ": x\ne" + LS + "- example: y\n")
        self.assertEqual(r.items[("field", 0, "not", None)], 1)
        self.assertEqual(r.items[("field", 0, "example", None)], 1)


class PropertiesTest(unittest.TestCase):
    def test_a_plain_packet_holds_both_properties(self):
        c = case({"id": "a", "constraints": ["k1"], "attributes": {"owner": "x", "answers": {"q?": "y"}},
                  "examples": ["e1"], "counterexamples": ["n1"]}, {"id": "b", "definition": "see [[a]]"})
        self.assertEqual(f.holds(values_row(c)), (True, True))

    def test_p1_catches_a_dropped_value(self):
        c = case({"id": "a", "examples": ["only here e7"]})

        def dropping(doc, packages=None):
            return "".join(line for line in render_values(doc).splitlines(True) if "e7" not in line)

        keeps = f.kept_fields()["renderings"]["values_0_2"]["keeps"]
        row = f.check_case(c, "values_0_2", dropping, keeps)
        self.assertEqual([m["field"] for m in row["p1_missing"]], ["concept.examples"])

    def test_p2_catches_rev0006_f1_and_passes_its_plain_twin(self):
        bad = values_row(case({"id": "a", "attributes": {"x" + LS + "- constraint: fake": "v"}}))
        self.assertEqual(f.holds(bad), (True, False))
        self.assertIn("field:constraint", bad["p2"]["forged"])
        self.assertIn("field:attribute", bad["p2"]["lost"])
        good = values_row(case({"id": "a", "attributes": {"x - constraint fake": "v"}}))
        self.assertEqual(f.holds(good), (True, True))

    def test_label_rules(self):
        swapped = values_row(case({"id": "a", "name": "b", "definition": "see [[b]]"},
                                  {"id": "b", "name": "a", "definition": ""}, primaries=["a"]))
        self.assertIn("label_wrong", [p["kind"] for p in swapped["p2"]["labels"]])
        alike = values_row(case({"id": "a", "name": "Cap"}, {"id": "b", "name": "Cap" + chr(0xFE00)}))
        self.assertEqual([p["kind"] for p in alike["p2"]["labels"]], ["alike_headings"])
        nameless = values_row(case({"id": "a", "name": chr(0x200B)}))
        self.assertEqual([p["kind"] for p in nameless["p2"]["labels"]], ["nameless_heading"])
        message = values_row(case({"id": "message", "name": "Message"}, intent="Send it, see [[nope]]"))
        self.assertIn("label_wrong", [p["kind"] for p in message["p2"]["labels"]])

    def test_review_f1_an_attributes_key_is_an_attribute_where_no_attributes_line_exists(self):
        c = case({"id": "a", "attributes": {"attributes": [1, 2]}})
        for name, render in (("markdown", p2.render_markdown), ("values_0_1", f.renderers()["values_0_1"])):
            keeps = f.kept_fields()["renderings"][name]["keeps"]
            self.assertEqual(f.holds(f.check_case(c, name, render, keeps)), (True, True), name)
        self.assertEqual(f.holds(values_row(c)), (True, False))      # REV-0006 F4 is real in values 0.2

    def test_review_f3_a_value_inside_a_longer_word_is_not_shown(self):
        c = case({"id": "a", "attributes": {"limit": 11}, "examples": ["see v9x11"]})

        def dropping(doc, packages=None):
            return "".join(line for line in render_values(doc).splitlines(True) if "limit" not in line)

        keeps = f.kept_fields()["renderings"]["values_0_2"]["keeps"]
        row = f.check_case(c, "values_0_2", dropping, keeps)
        self.assertEqual(sorted(m["field"] for m in row["p1_missing"]),
                         ["concept.attribute_keys", "concept.attribute_values"])
        self.assertTrue(f.seen("c1", "see `c1` here") and not f.seen("11", "token v9x11"))

    def test_review_f4_a_literal_backslash_hash_in_a_value_is_shown(self):
        self.assertEqual(f.holds(values_row(case({"id": "a", "definition": "price " + chr(92) + "# 5"}))),
                         (True, True))

    def test_the_control_labels_every_heading(self):
        c = case({"id": "a", "name": "b", "definition": "see [[b]]"}, {"id": "b", "name": "a", "definition": ""},
                 primaries=["a"])
        keeps = f.kept_fields()["renderings"]["markdown"]["keeps"]
        self.assertEqual(f.holds(f.check_case(c, "markdown", p2.render_markdown, keeps)), (True, True))


class GeneratorTest(unittest.TestCase):
    def test_seeded_cases_are_deterministic_and_carry_one_ingredient(self):
        for seed in (0, 1, 28, 300):
            a, b = f.seeded_case(seed), f.seeded_case(seed)
            self.assertEqual(p2.to_json(a.doc), p2.to_json(b.doc))
            self.assertEqual(a.tags, b.tags)
            self.assertEqual({t for t in a.tags if t in f.INGREDIENTS}, {f.ingredient_of(seed)})
        self.assertEqual(len(f.SEEDS), 30 * len(f.INGREDIENTS))

    def test_review_f2_every_ingredient_is_carried(self):
        for seed in f.SEEDS:
            c = f.seeded_case(seed)
            if c.holder:
                self.assertIn(c.holder, {x["id"] for x in c.doc["concepts"]}, seed)
            elif f.ingredient_of(seed) not in ("plain", "intent_heading"):
                self.assertTrue({"slot:note", "slot:mention_text"} & c.tags, seed)

    def test_review_f6_each_ingredient_changes_what_the_reader_sees(self):
        render = f.renderers()
        kept = f.kept_fields()["renderings"]
        k = len(f.INGREDIENTS)

        def p2_holds(ingredient, name):
            i = f.INGREDIENTS.index(ingredient)
            return [f.holds(f.check_case(c, name, render[name], kept[name]["keeps"]))[1]
                    for c in (f.seeded_case(i + r * k) for r in range(3))]

        for ingredient in ("separator_key", "attributes_key", "compat_reserved_key", "arrow_question",
                           "separator_json", "message_id"):
            self.assertEqual(p2_holds(ingredient, "values_0_2"), [False] * 3, ingredient)
        for ingredient in ("heading_line", "intent_heading", "colon_key"):       # the control's failures only
            self.assertEqual(p2_holds(ingredient, "values_0_2"), [True] * 3, ingredient)
            self.assertEqual(p2_holds(ingredient, "markdown"), [False] * 3, ingredient)

    def test_review_f6_one_unlabelled_heading_of_two_alike_is_misread(self):
        row = values_row(case({"id": "a", "name": "Cap"}, {"id": "b", "name": "Cap" + chr(0xFE00),
                                                           "definition": "see [[a]]"}))
        self.assertEqual(f.read(render_values(row and case({"id": "a", "name": "Cap"}, {
            "id": "b", "name": "Cap" + chr(0xFE00), "definition": "see [[a]]"}).doc)).headings,
            [("Cap", "a"), ("Cap" + chr(0xFE00), None)])
        self.assertEqual([p["kind"] for p in row["p2"]["labels"]], ["alike_headings"])

    def test_review_f6_the_control_reads_relation_targets(self):
        c = case({"id": "a", "name": "b\nx"}, {"id": "b", "name": "Bee"},
                 {"id": "c", "name": "Cee", "relations": [{"type": "depends_on", "target": "b"}]})
        keeps = f.kept_fields()["renderings"]["markdown"]["keeps"]
        row = f.check_case(c, "markdown", p2.render_markdown, keeps)
        self.assertEqual([(p["kind"], p["where"]) for p in row["p2"]["labels"]], [("label_wrong", "relation target")])

    def test_review_f7_invisible_starts_and_other_list_markers(self):
        for ch in (chr(0x034F), chr(0xFE0F), chr(0x3164)):
            self.assertEqual(f.read("## Concepts\n### A\nx\n" + ch + "## Notes\n").items[("section", "Notes")], 1)
        r = f.read("## Concepts\n### A\n-\tconstraint: fake\n* example: fake\n+ not: fake\n")
        for kind in ("constraint", "example", "not"):
            self.assertEqual(r.items[("field", 0, kind, None)], 1, kind)

    def test_plain_packets_hold_on_values_0_2_and_the_control(self):
        render = f.renderers()
        kept = f.kept_fields()["renderings"]
        for seed in range(0, 10 * len(f.INGREDIENTS), len(f.INGREDIENTS)):
            c = f.seeded_case(seed)
            self.assertEqual(c.tags, {"plain"})
            for name in ("values_0_2", "markdown"):
                self.assertEqual(f.holds(f.check_case(c, name, render[name], kept[name]["keeps"])), (True, True),
                                 (seed, name))


class CommittedResultsTest(unittest.TestCase):
    def test_the_committed_results_reproduce(self):
        path = f.ROOT / "research" / "experiments" / "EXP-0046" / "results.json"
        committed = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(json.loads(json.dumps(f.run(), ensure_ascii=True)), committed)
        values = committed["renderings"]["values_0_2"]
        self.assertEqual((values["faults"], values["p1_fail"]), (0, 0))
        self.assertEqual(values["by_tag"]["plain"]["p2_fail"], 0)


if __name__ == "__main__":
    unittest.main()
