"""TBS 0.2 packets (``tbs/packet02.py``) against ``docs/protocol/tbs-0.2.md`` sections 4.3, 8 and 9.

The seeded property tests build packets from the resolver's random workspaces (sections,
shadowing, cycles, imports and pins) and check receiver parity (a receiver that loads the bytes
recomputes the identical report, in any concept order) and agreement with the sender's workspace
(every reference the packet carries resolves as in the workspace, is reported ``left_out``, or
still blocks). Session 31 added variants with budgets and with references in the intent, and
found one known gap (EXP-0028), which ``build`` refused. Session 32 closed it with a draft default
(``PinMismatch``, EXP-0029): the property tests now count packets ``build`` refuses, and expect none.
"""

from __future__ import annotations

import dataclasses
import json
import random
import re
import unittest
from collections import Counter

from tbs import package
from unittest import mock

from tbs import closure as closure_module
from tbs.closure import BUDGET, DEFAULT_FOLLOW, DEPTH, HASH_MISMATCH, NOT_FOLLOWED
from tbs.composer import Composer, ConceptPacket
from tbs.concept import RELATION_TYPES, Concept
from tbs.packet02 import (FIELDS, LEFT_OUT, NEEDS_CLARIFICATION, PINNED, READY, SCHEMA,
                          SELF_CONTAINED, PacketError, blocks, build, compile_message, intent_references,
                          load, load_any, packet_digest, packet_resolution, packet_unit, render_markdown,
                          status, to_json)
from tbs.packet02 import inlining_added as packet02_added
from tbs.package import concept_document
from tbs.resolver import BLOCKING, Unit, qualified, resolve
from tbs.workspace import Workspace
from tests.test_resolver import generate

HEX64 = re.compile(r"sha256:[0-9a-f]{64}")
REFUSED = "refused by build"


def ws(*concepts: dict, **kw) -> Unit:
    return Unit([{"name": c["id"].replace("-", " "), "definition": "means " + c["id"], **c}
                 for c in concepts], **kw)


def entries(doc: dict, source: str) -> list[tuple[str, str, str]]:
    return [(e["target"], e["class"], e.get("reason", e.get("resolved_to", "")))
            for e in doc["resolution"] if e["from"] == source]


class Basics(unittest.TestCase):
    def setUp(self):
        self.unit = ws({"id": "a", "relations": [{"type": "depends_on", "target": "b"},
                                                 {"type": "related_to", "target": "r"}]},
                       {"id": "b"}, {"id": "r"})
        self.doc = build(self.unit, "ship it", ["a"])

    def test_fields_closure_and_resolution(self):
        d = self.doc
        self.assertEqual(list(d), list(FIELDS))
        self.assertEqual(d["schema"], SCHEMA)
        self.assertEqual(d["primary"], ["a"])
        self.assertEqual([c["id"] for c in d["concepts"]], ["a", "b"])
        self.assertTrue(all(c["schema"] == "tbs.concept/0.2" and HEX64.fullmatch(c["hash"])
                            for c in d["concepts"]))
        self.assertEqual(d["closure"], {"follow": list(DEFAULT_FOLLOW), "text_refs": True, "depth": None,
                                        "max_concepts": None, "max_chars": None,
                                        "left_out": [{"from": "a", "via": "related_to", "target": "r",
                                                      "reason": NOT_FOLLOWED}]})
        self.assertEqual(entries(d, "a"), [("b", "resolved", "b"), ("r", LEFT_OUT, NOT_FOLLOWED)])
        self.assertEqual(d["status"], READY)
        self.assertEqual(d["imports"], [])
        self.assertEqual(d["mentions"], [])
        self.assertTrue(HEX64.fullmatch(d["hash"]))

    def test_bytes_round_trip_and_determinism(self):
        text = to_json(self.doc)
        self.assertTrue(text.endswith("}\n"))
        self.assertEqual(load(text), self.doc)
        self.assertEqual(to_json(load(text)), text)
        self.assertEqual(to_json(build(self.unit, "ship it", ["a"])), text)

    def test_tampering_is_detected(self):
        text = to_json(self.doc)

        def changed(edit) -> str:
            d = json.loads(text)
            edit(d)
            return json.dumps(d, indent=2, ensure_ascii=False) + "\n"

        edits = {
            "intent": lambda d: d.update(intent="ship it now"),
            "notes": lambda d: d.update(notes=["added"]),
            "primary": lambda d: d.update(primary=["a", "b"]),
            "left_out": lambda d: d["closure"].update(left_out=[]),
            "depth": lambda d: d["closure"].update(depth=3),
            "mention": lambda d: d.update(mentions=[{"kind": "unresolved", "text": "the cap", "candidates": []}],
                                          status=NEEDS_CLARIFICATION),
            "status": lambda d: d.update(status=NEEDS_CLARIFICATION),
            "definition": lambda d: d["concepts"][1].update(definition="changed"),
            "rehashed concept": lambda d: d["concepts"].__setitem__(
                1, concept_document({**{k: v for k, v in d["concepts"][1].items() if k not in ("schema", "hash")},
                                     "definition": "changed"})),
            "resolution": lambda d: d["resolution"][0].update({"class": "unresolved"}),
            "order": lambda d: d["concepts"].reverse(),
            "unknown field": lambda d: d.update(extra=1),
            "missing field": lambda d: d.pop("mentions"),
            "sender": lambda d: d.update(sender="mallory"),
            "primary not a string": lambda d: d.update(primary=[{"id": "a"}]),
            "mention candidates": lambda d: d.update(mentions=[{"kind": "ambiguous", "text": "x",
                                                                "candidates": [None]}]),
            "concept not an object": lambda d: d["concepts"].append(7),
            "left_out entry": lambda d: d["closure"].update(left_out=[["a", "related_to"]]),
        }
        for name, edit in edits.items():
            with self.subTest(name), self.assertRaises(PacketError):
                load(changed(edit))

    def test_outside_the_digest_and_optional_resolution(self):
        text = to_json(self.doc)
        d = json.loads(text)
        d["concepts"][0]["confidence"] = 0.9      # outside the concept digest, as in packages
        self.assertEqual(load(json.dumps(d))["concepts"][0]["confidence"], 0.9)
        no_report = build(self.unit, "ship it", ["a"], with_resolution=False)
        self.assertNotIn("resolution", no_report)
        self.assertEqual(load(to_json(no_report))["status"], READY)
        self.assertEqual(render_markdown(no_report).replace(no_report["hash"], "H"),
                         render_markdown(self.doc).replace(self.doc["hash"], "H"))


class Reporting(unittest.TestCase):
    def test_undefined_target_blocks_and_is_rendered(self):
        doc = build(ws({"id": "a", "relations": [{"type": "depends_on", "target": "ghost"}]}), "go", ["a"])
        self.assertEqual(entries(doc, "a"), [("ghost", "unresolved", "not_defined")])
        self.assertEqual(doc["status"], NEEDS_CLARIFICATION)
        md = render_markdown(doc)
        self.assertIn("## Clarify before acting\n- [a] `ghost` (depends_on) is not defined in this packet\n", md)

    def test_depth_limit(self):
        """Choice 2: an undefined target at the depth limit is reported, not listed as left out."""
        u = ws({"id": "a", "relations": [{"type": "depends_on", "target": "b"}]},
               {"id": "b", "relations": [{"type": "depends_on", "target": "c"},
                                         {"type": "depends_on", "target": "ghost"},
                                         {"type": "related_to", "target": "r"}]},
               {"id": "c"}, {"id": "r"})
        doc = build(u, "go", ["a"], depth=1)
        self.assertEqual(doc["closure"]["left_out"],
                         [{"from": "b", "via": "depends_on", "target": "c", "reason": DEPTH},
                          {"from": "b", "via": "related_to", "target": "r", "reason": NOT_FOLLOWED}])
        self.assertEqual(entries(doc, "b"), [("c", LEFT_OUT, DEPTH), ("ghost", "unresolved", "not_defined"),
                                             ("r", LEFT_OUT, NOT_FOLLOWED)])
        self.assertEqual(doc["status"], NEEDS_CLARIFICATION)
        md = render_markdown(doc)
        self.assertIn("## Left out\n- `b` depends_on `c`: not included (beyond the depth limit)\n"
                      "- `b` related_to `r`: not included (this kind of reference is not followed)\n", md)

    def test_left_out_overrides_a_shadowing_concept(self):
        """Choice 1: the workspace reads `t` from `x/s` as `x/t`, which is left out. The packet carries
        the root `t`, which its own concepts would wrongly find; the report says left_out."""
        u = ws({"id": "s", "scope": ["x"], "relations": [{"type": "related_to", "target": "t"}]},
               {"id": "t", "scope": ["x"]}, {"id": "t"})
        doc = build(u, "go", ["x/s", "t"])
        self.assertEqual([qualified((tuple(c["scope"]), c["id"])) for c in doc["concepts"]], ["x/s", "t"])
        self.assertEqual(entries(doc, "x/s"), [("t", LEFT_OUT, NOT_FOLLOWED)])
        self.assertEqual(load(to_json(doc)), doc)

    def test_budget(self):
        u = ws({"id": "a", "relations": [{"type": "depends_on", "target": "b"},
                                         {"type": "depends_on", "target": "c"}]},
               {"id": "b"}, {"id": "c"})
        doc = build(u, "go", ["a"], max_concepts=2)
        self.assertEqual(entries(doc, "a"), [("b", "resolved", "b"), ("c", LEFT_OUT, BUDGET)])
        one = build(u, "go", ["a"], max_chars=1)
        self.assertEqual(one["concepts"], [])
        self.assertEqual(one["closure"]["left_out"], [{"from": "", "via": "primary", "target": "a",
                                                       "reason": BUDGET}])
        self.assertEqual(one["primary"], ["a"])    # the sender's choice, explained by left_out
        self.assertEqual(load(to_json(one)), one)
        self.assertIn("- primary `a`: not included (over the size budget)\n", render_markdown(one))
        bad = json.loads(to_json(one))
        bad["closure"]["left_out"] = []
        with self.assertRaises(PacketError):      # a primary neither carried nor left out
            load(json.dumps(bad))

    def test_open_questions_and_missing_definitions(self):
        doc = build(ws({"id": "a", "definition": "", "open_questions": ["Which region?"]}), "go", ["a"])
        self.assertEqual(doc["open_questions"], [{"concept": "a", "question": "Which region?"}])
        self.assertEqual(doc["status"], NEEDS_CLARIFICATION)
        self.assertIn("- [a] Which region?\n- [a] needs a definition\n", render_markdown(doc))


class Mentions(unittest.TestCase):
    """Decision D8 (draft default): the linker's open mentions of the message."""

    def setUp(self):
        self.unit = ws({"id": "retention-rule", "name": "Retention rule", "aliases": ["deletion window"],
                        "relations": [{"type": "depends_on", "target": "legal-hold"}]},
                       {"id": "legal-hold", "name": "Legal hold"},
                       {"id": "cap", "scope": ["eu"], "name": "Cap"}, {"id": "cap", "scope": ["us"], "name": "Cap"})

    def test_compile_message(self):
        doc = compile_message("Keep the deletion window, use the Cap, and apply the burst allowance "
                              "from the vendor contract.", self.unit)
        self.assertEqual(doc["primary"], ["retention-rule"])
        self.assertEqual([c["id"] for c in doc["concepts"]], ["retention-rule", "legal-hold"])
        self.assertEqual(doc["mentions"], [
            {"kind": "ambiguous", "text": "Cap", "candidates": ["eu/cap", "us/cap"]},
            {"kind": "unresolved", "text": "the burst allowance", "candidates": []}])
        self.assertEqual(doc["status"], NEEDS_CLARIFICATION)
        md = render_markdown(doc)
        self.assertIn("## Clarify before acting\n"
                      "- [message] Which is meant by \"Cap\": `eu/cap` or `us/cap`?\n"
                      "- [message] What is \"the burst allowance\"? No concept in this packet defines it.\n", md)
        self.assertIn("- also called: deletion window\n", md)
        self.assertEqual(load(to_json(doc)), doc)

    def test_no_primaries(self):
        doc = build(self.unit, "hello", [], mentions=[{"kind": "unresolved", "text": "the cap", "candidates": []},
                                                      {"kind": "unresolved", "text": "the cap", "candidates": []}])
        self.assertEqual(doc["concepts"], [])
        self.assertEqual(len(doc["mentions"]), 1)
        self.assertEqual(doc["status"], NEEDS_CLARIFICATION)
        self.assertNotIn("## Concepts", render_markdown(doc))
        self.assertEqual(load(to_json(doc)), doc)
        self.assertEqual(build(self.unit, "hello", [])["status"], READY)
        with self.assertRaises(PacketError):
            build(self.unit, "  ", [])
        with self.assertRaises(PacketError):
            build(self.unit, "hello", [], mentions=[{"kind": "linked", "text": "x", "candidates": []}])


class Imports(unittest.TestCase):
    def setUp(self):
        self.std = package.build("std", "1.0.0", [{"id": "rule", "name": "Rule", "definition": "the std rule"},
                                                  {"id": "other", "name": "Other", "definition": "x"}],
                                 exports=["rule", "other"])
        self.unit = Unit([{"id": "a", "name": "A", "definition": "uses [[std:rule]]"}],
                         imports={"std": package.as_unit(self.std)})

    def test_self_contained(self):
        doc = build(self.unit, "go", ["a"], packages={"std": self.std})
        self.assertEqual(doc["imports"], [{"name": "std", "version": "1.0.0", "hash": self.std["hash"],
                                           "concepts": [self.std["concepts"][1]]}])
        self.assertEqual(entries(doc, "a"), [("std:rule", "resolved", "std:rule")])
        self.assertEqual(load(to_json(doc)), doc)                       # needs nothing else
        self.assertEqual(load(to_json(doc), {"std": self.std}), doc)
        self.assertIn("## Imported concepts\n### Rule `std:rule` · term (from std 1.0.0)\n", render_markdown(doc))
        bad = json.loads(to_json(doc))
        bad["imports"][0]["concepts"][0] = concept_document({"id": "rule", "name": "Rule", "definition": "forged"})
        with self.assertRaises(PacketError):
            load(json.dumps(bad), {"std": self.std})

    def test_pinned(self):
        doc = build(self.unit, "go", ["a"], packages={"std": self.std}, mode=PINNED)
        self.assertEqual(doc["imports"], [{"name": "std", "version": "1.0.0", "hash": self.std["hash"]}])
        text = to_json(doc)
        with self.assertRaises(PacketError):
            load(text)                                                   # needs the package
        self.assertEqual(load(text, {"std": self.std}), doc)
        stale = package.build("std", "1.0.0", [{"id": "rule", "name": "Rule", "definition": "changed"}],
                              exports=["rule"])
        with self.assertRaises(PacketError):
            load(text, {"std": stale})
        self.assertIn("## Imports\n- `std` 1.0.0 `" + self.std["hash"], render_markdown(doc, {"std": self.std}))

    def test_package_documents_are_required(self):
        with self.assertRaises(PacketError):
            build(self.unit, "go", ["a"])


class IntentReferences(unittest.TestCase):
    """Choice 9 (spec 9, packet choice 8, draft 5): the intent's own references."""

    def setUp(self):
        self.std = package.build("std", "1.0.0", [{"id": "rule", "name": "Rule", "definition": "the std rule"}],
                                 exports=["rule"])
        self.unit = ws({"id": "y", "definition": "needs [[x]]"}, {"id": "x"}, {"id": "z", "scope": ["s"]},
                       imports={"std": package.as_unit(self.std)})

    def test_an_undefined_reference_in_the_intent_blocks(self):
        """Before draft 5 this packet was `ready`: the intent's references were not read."""
        doc = build(self.unit, "Apply [[ghost]].", ["x"])
        self.assertEqual(doc["resolution"][0], {"from": "", "field": "/intent", "via": "text", "target": "ghost",
                                                "class": "unresolved", "flags": [], "reason": "not_defined"})
        self.assertEqual(doc["status"], NEEDS_CLARIFICATION)
        self.assertIn("## Clarify before acting\n- [message] `ghost` is not defined in this packet\n",
                      render_markdown(doc))
        self.assertEqual(load(to_json(doc)), doc)

    def test_resolved_references_are_primaries_and_imports_are_carried(self):
        doc = build(self.unit, "Use [[y]], [[std:rule]] and [[y]] again.", ["x"], packages={"std": self.std})
        self.assertEqual(doc["primary"], ["x", "y"])                 # given first, then by position
        self.assertEqual([c["id"] for c in doc["concepts"]], ["x", "y"])
        self.assertEqual([(i["name"], [c["id"] for c in i["concepts"]]) for i in doc["imports"]],
                         [("std", ["rule"])])
        self.assertEqual(entries(doc, ""), [("y", "resolved", "y"), ("std:rule", "resolved", "std:rule"),
                                            ("y", "resolved", "y")])
        self.assertEqual(doc["status"], READY)
        self.assertEqual(load(to_json(doc)), doc)
        pinned = build(self.unit, "Use [[std:rule]].", [], packages={"std": self.std}, mode=PINNED)
        self.assertEqual(pinned["imports"], [{"name": "std", "version": "1.0.0", "hash": self.std["hash"]}])
        self.assertEqual(load(to_json(pinned), {"std": self.std}), pinned)

    def test_compile_message_keeps_an_accepted_link(self):
        """The linker reads nothing inside a reference; the accepted `[[y]]` is still carried."""
        doc = compile_message("Apply [[y]] now.", self.unit)
        self.assertEqual(doc["primary"], ["y"])
        self.assertEqual([c["id"] for c in doc["concepts"]], ["y", "x"])
        self.assertEqual(doc["status"], READY)

    def test_not_visible_from_the_root_and_a_wrong_pin(self):
        doc = build(self.unit, "See [[z]] and [[x@sha256:" + "0" * 64 + "]].", [])
        self.assertEqual(doc["primary"], [])                           # neither resolves from the root
        self.assertEqual([(e["target"], e["class"], e.get("reason", "")) for e in doc["resolution"]],
                         [("z", "unresolved", "not_defined"), ("x@sha256:" + "0" * 64, "unresolved", "not_defined")])
        self.assertEqual(doc["status"], NEEDS_CLARIFICATION)
        section = build(self.unit, "See [[s/z]].", [])
        self.assertEqual((section["primary"], entries(section, "")), (["s/z"], [("s/z", "resolved", "s/z")]))

    def test_a_budget_cut_intent_primary_is_left_out(self):
        doc = build(self.unit, "Use [[y]].", [], max_concepts=0)
        self.assertEqual(doc["closure"]["left_out"], [{"from": "", "via": "primary", "target": "y", "reason": BUDGET}])
        self.assertEqual(entries(doc, ""), [("y", LEFT_OUT, BUDGET)])
        self.assertEqual(doc["status"], READY)
        self.assertEqual(load(to_json(doc)), doc)

    def test_masked_and_malformed_text_in_the_intent(self):
        doc = build(self.unit, "Keep `[[ghost]]` and [[Ghost Rule]] as text.", [])
        self.assertEqual((doc["resolution"], doc["status"]), ([], READY))

    def test_a_receiver_recomputes_the_intent_entries(self):
        doc = build(self.unit, "Apply [[ghost]].", ["x"])
        bad = json.loads(to_json(doc))
        bad["resolution"] = bad["resolution"][1:]
        with self.assertRaises(PacketError):
            load(json.dumps(bad))
        bad = json.loads(to_json(doc))
        bad["intent"] = "Apply [[x]]."                                 # now resolves: the status is stale
        with self.assertRaises(PacketError):
            load(json.dumps(bad))


class Compatibility(unittest.TestCase):
    def test_load_any_reads_both_schemas(self):
        w = Workspace(name="t")
        w.upsert(Concept.new("Alpha", definition="first"))
        old = Composer(w).compose("go", ["alpha"])
        got = load_any(old.to_json())
        self.assertIsInstance(got, ConceptPacket)
        self.assertEqual(got.to_json(), old.to_json())
        new = build(ws({"id": "a"}), "go", ["a"])
        self.assertEqual(load_any(to_json(new)), new)


class Rendering(unittest.TestCase):
    def test_golden(self):
        """Pins the default rendering (EXP-0024 arms 3 and 3L use it as of the freeze commit)."""
        u = ws({"id": "a", "name": "Alpha", "kind": "rule", "definition": "Alpha uses [[b]].",
                "aliases": ["first rule"], "constraints": ["at most 3"], "attributes": {"limit": 3, "unit": "days"},
                "examples": ["e1"], "counterexamples": ["c1"],
                "relations": [{"type": "depends_on", "target": "b", "note": "since May"},
                              {"type": "related_to", "target": "r"}]},
               {"id": "b", "name": "Beta"}, {"id": "r", "name": "Rho"})
        doc = build(u, "Ship the alpha rule", ["a"], sender="ana", notes=["one note"],
                    mentions=[{"kind": "unresolved", "text": "the beta budget", "candidates": []}])
        want = f"""# TBS Packet: Ship the alpha rule

- status: **needs_clarification**
- hash: `{doc['hash']}`
- from: ana to: ?

## Clarify before acting
- [message] What is "the beta budget"? No concept in this packet defines it.

## Concepts
### Alpha `a` · rule
Alpha uses [[b]].
- also called: first rule
- constraint: at most 3
- limit: 3
- unit: days
- example: e1
- not: c1
- depends_on -> `b` (since May)
- related_to -> `r`

### Beta `b` · term (context)
means b

## Left out
- `a` related_to `r`: not included (this kind of reference is not followed)

## Notes
- one note
"""
        self.assertEqual(render_markdown(doc), want)

    def test_inlining_is_opt_in_and_skips_left_out_references(self):
        u = ws({"id": "a", "definition": "uses [[b]] and [[c]]"}, {"id": "b", "definition": "b needs [[c]]"},
               {"id": "c"})
        doc = build(u, "go", ["a"])
        plain = render_markdown(doc)
        self.assertIn("\nuses [[b]] and [[c]]\n", plain)
        one = render_markdown(doc, inline_depth=1)
        self.assertIn("\nuses b [= b needs [[c]]] and c [= means c]\n", one)
        two = render_markdown(doc, inline_depth=2)
        self.assertIn("\nuses b [= b needs c [= means c]] and c [= means c]\n", two)
        self.assertEqual(packet02_added(doc, 1), len(one) - len(plain))
        self.assertGreater(packet02_added(doc, 1), 0)
        # `t` from `x/s` means `x/t`, which is left out (text references not followed). The packet
        # carries the root `t`; inlining must not put the root `t`'s definition in its place.
        u = ws({"id": "s", "scope": ["x"], "definition": "see [[t]]"}, {"id": "t", "scope": ["x"]}, {"id": "t"})
        doc = build(u, "go", ["x/s", "t"], text_refs=False)
        self.assertEqual(doc["closure"]["left_out"], [{"from": "x/s", "via": "text", "target": "t",
                                                       "reason": NOT_FOLLOWED}])
        self.assertIn("\nsee [[t]]\n", render_markdown(doc, inline_depth=2))

    def test_multi_line_intent(self):
        md = render_markdown(build(ws({"id": "a"}), "line one\nline two", ["a"]))
        self.assertTrue(md.startswith("# TBS Packet\n\nline one\nline two\n\n- status: **ready**\n"))


class GeneratedParity(unittest.TestCase):
    """Receiver parity (spec 4.3) and agreement with the workspace, on 300 seeded workspaces."""

    @staticmethod
    def workspace(seed: int):
        data = generate(seed)
        pkgs = {n: package.build(n, "1.0.0", data["packages"][n]["concepts"], data["packages"][n]["exports"])
                for n in data["imports"]}
        return Unit(data["concepts"], imports={n: package.as_unit(p) for n, p in pkgs.items()}), pkgs

    def agrees(self, unit: Unit, doc: dict, seed: int, seen: Counter) -> None:
        """Every reference the packet carries resolves as in the workspace, is ``left_out`` (when
        its workspace target is not carried), or still blocks."""
        carried = {qualified((tuple(c["scope"]), c["id"])) for c in doc["concepts"]}
        # Both reports are in canonical order (spec 4.4, item 5), so they pair up in order. The
        # intent's entries (from "") come first and have no workspace counterpart.
        report = [e for e in doc["resolution"] if e["from"]]
        sender = [e for e in resolve(unit).entries if e.source in carried]
        self.assertEqual([(e["from"], e["field"], e["via"], e["target"]) for e in report],
                         [(w.source, w.field, w.via, w.target) for w in sender], seed)
        cut_refs = Counter()
        for e, w in zip(report, sender):
            if w.cls == "resolved" and not w.resolution.found[0] and w.resolution.resolved_to not in carried:
                self.assertEqual(e["class"], LEFT_OUT, (seed, e))
                self.assertNotEqual(e["reason"], HASH_MISMATCH, (seed, e))
                seen[f"left_out {e['reason']}"] += 1
                if e["reason"] == BUDGET:
                    cut_refs[w.resolution.resolved_to] += 1
            elif w.cls == "resolved":
                self.assertEqual((e["class"], e["resolved_to"]), ("resolved", w.resolution.resolved_to),
                                 (seed, e))
                seen["import" if w.resolution.found[0] else "local"] += 1
            else:
                self.assertTrue(blocks(e), (seed, e))
                seen[f"blocking {w.cls}"] += 1
                if e["class"] == LEFT_OUT:          # closure choice 9, packet choice 11 (draft 7)
                    self.assertEqual((w.cls, e["reason"]), ("hash_mismatch", HASH_MISMATCH), (seed, e))
                    self.assertNotIn(w.resolution.resolved_to, carried, (seed, e))
                    seen["left_out hash_mismatch"] += 1
                elif w.cls == "hash_mismatch" and not w.resolution.found[0]:
                    self.assertIn(w.resolution.resolved_to, carried, (seed, e))
                    self.assertEqual((e["class"], e["resolved_to"]), ("hash_mismatch", w.resolution.resolved_to),
                                     (seed, e))
                    seen["hash_mismatch recomputed"] += 1
        seen["a cut concept referred to twice"] += sum(1 for n in cut_refs.values() if n > 1)

    def test_generated(self):
        rng = random.Random(4302)
        built, seen = 0, Counter()
        for seed in range(300):
            unit, pkgs = self.workspace(seed)
            keys = unit.keys()
            prim = rng.sample(keys, rng.randint(0, min(3, len(keys))))
            mode = rng.choice((SELF_CONTAINED, PINNED))
            opts = {"follow": tuple(rng.sample(RELATION_TYPES, rng.randint(0, 4))),
                    "text_refs": rng.random() < 0.5, "depth": rng.choice((None, 0, 1, 2))}
            doc = build(unit, f"intent {seed}", prim, packages=pkgs, mode=mode, **opts)
            built += 1
            given = pkgs if mode == PINNED else None
            text = to_json(doc)
            self.assertEqual(load(text, given), doc, seed)
            self.assertEqual(to_json(load(text, given)), text, seed)
            shuffled = dict(doc, concepts=rng.sample(doc["concepts"], len(doc["concepts"])))
            self.assertEqual(packet_resolution(packet_unit(shuffled, given), doc["closure"]["left_out"],
                                               doc["intent"]), doc["resolution"], seed)
            self.agrees(unit, doc, seed, seen)
            seen[mode] += 1
        self.assertEqual(built, 300)
        for kind in ("left_out not_followed", "left_out depth", "import", "local", "blocking unresolved",
                     "blocking ambiguous", "blocking hash_mismatch", "left_out hash_mismatch",
                     "hash_mismatch recomputed", SELF_CONTAINED, PINNED):
            self.assertGreater(seen[kind], 0, (kind, seen))

    def test_generated_with_budgets(self):
        """The same with concept and character budgets (spec 5, closure choice 8; spec 9, packet
        choice 9, both draft 6). Without choice 8, a second reference to a concept the budget cut
        was read against the packet: as undefined, or as a shadowing concept the packet carried."""
        rng = random.Random(4310)
        seen = Counter()
        for seed in range(300):
            unit, pkgs = self.workspace(seed)
            keys = unit.keys()
            prim = rng.sample(keys, rng.randint(1, min(3, len(keys))))
            mode = rng.choice((SELF_CONTAINED, PINNED))
            budget = rng.choice(("concepts", "chars", "both"))
            opts = {"follow": tuple(rng.sample(RELATION_TYPES, rng.randint(1, 4))),
                    "text_refs": rng.random() < 0.7, "depth": rng.choice((None, None, 1, 2)),
                    "max_concepts": rng.randint(0, 5) if budget != "chars" else None,
                    "max_chars": rng.randint(0, 600) if budget != "concepts" else None}
            doc = build(unit, f"intent {seed}", prim, packages=pkgs, mode=mode, **opts)
            given = pkgs if mode == PINNED else None
            text = to_json(doc)
            self.assertEqual(load(text, given), doc, seed)
            self.agrees(unit, doc, seed, seen)
            seen[budget] += 1
        for kind in ("left_out budget", "a cut concept referred to twice", "concepts", "chars", "both"):
            self.assertGreater(seen[kind], 0, (kind, seen))

    def test_generated_with_intent_references(self):
        """Intents that refer to workspace concepts (by section path or bare id), package exports
        and undefined targets (spec 9, packet choice 8), sometimes under budgets: every packet
        loads, each intent reference that resolves from the root to a workspace concept is a
        primary, and the concepts' references agree with the workspace."""
        rng = random.Random(4318)
        seen = Counter()
        for seed in range(300):
            unit, pkgs = self.workspace(seed)
            keys = unit.keys()
            pool = [qualified(k) for k in keys] + [k[1] for k in keys] + ["ghost"]
            pool += [f"{n}:{qualified(k)}" for n, p in unit.imports.items() for k in p.keys()]
            named = rng.sample(pool, rng.randint(1, min(4, len(pool))))
            prim = rng.sample(keys, rng.randint(0, min(2, len(keys))))
            mode = rng.choice((SELF_CONTAINED, PINNED))
            opts = {"follow": tuple(rng.sample(RELATION_TYPES, rng.randint(1, 4))),
                    "text_refs": rng.random() < 0.7, "depth": rng.choice((None, 1, 2)),
                    "max_concepts": rng.choice((None, None, rng.randint(0, 4))),
                    "max_chars": rng.choice((None, None, rng.randint(0, 500)))}
            intent = f"intent {seed}: " + ", ".join(f"[[{t}]]" for t in named)
            try:
                doc = build(unit, intent, prim, packages=pkgs, mode=mode, **opts)
            except PacketError as e:            # the parity guard (module choice 11): counted, expected 0
                self.assertIn("is not built", str(e), seed)
                seen[REFUSED] += 1
                continue
            given = pkgs if mode == PINNED else None
            self.assertEqual(load(to_json(doc), given), doc, seed)
            for target, res in intent_references(unit, intent):
                if res.cls == "resolved" and not res.found[0]:
                    self.assertIn(qualified(res.found[1]), doc["primary"], (seed, target))
                    seen["intent primary"] += 1
                elif res.cls == "resolved":
                    self.assertIn(res.found[0], [i["name"] for i in doc["imports"]], (seed, target))
                    seen["intent import"] += 1
                else:
                    seen[f"intent {res.cls}"] += 1
            self.agrees(unit, doc, seed, seen)
        for kind in ("intent primary", "intent import", "intent unresolved", "left_out budget",
                     "left_out hash_mismatch"):
            self.assertGreater(seen[kind], 0, (kind, seen))
        self.assertEqual(seen[REFUSED], 0)            # draft 6 refused 1 (seed 98, the known gap)


class PinMismatch(unittest.TestCase):
    """Spec 4.3's known gap of draft 6 (EXP-0028), closed by a draft default in draft 7 (EXP-0029):
    spec 5, closure choice 9, and spec 9, packet choice 11. A pinned reference whose nearest
    target's digest is not the pin is ``hash_mismatch`` in the workspace. When the packet does not
    carry that target, the closure lists the reference as ``left_out`` with reason
    ``hash_mismatch``, and the packet reads the entry as blocking. In drafts 4 and 5 the receiver's
    search went on outward, found a carried concept with the same id whose digest is the pin, and
    read ``resolved`` in a ``ready`` packet; draft 6 refused to build such a packet."""

    def unit(self, *extra: dict) -> Unit:
        base = ({"id": "c3", "definition": "The root c3."}, {"id": "c3", "scope": ["s"], "definition": "s's c3."})
        self.pin = ws(*base).digest_of(((), "c3"))
        return ws(*base, {"id": "a", "scope": ["s"],
                          "relations": [{"type": "depends_on", "target": f"c3@{self.pin}"}]}, *extra)

    def entry(self) -> dict:
        return {"from": "s/a", "via": "depends_on", "target": f"c3@{self.pin}", "reason": HASH_MISMATCH}

    def test_a_mismatched_pin_blocks_when_its_target_is_not_carried(self):
        u = self.unit()
        self.assertEqual([e.cls for e in resolve(u).entries if e.source == "s/a"], ["hash_mismatch"])
        doc = build(u, "go", ["s/a", "c3"])                # draft 6 refused it; drafts 4 and 5: ready
        self.assertEqual(doc["closure"]["left_out"], [self.entry()])
        self.assertEqual(entries(doc, "s/a"), [(f"c3@{self.pin}", LEFT_OUT, HASH_MISMATCH)])
        self.assertEqual(doc["status"], NEEDS_CLARIFICATION)
        self.assertEqual(load(to_json(doc)), doc)
        md = render_markdown(doc)
        self.assertIn(f"- [s/a] `c3@{self.pin}` (depends_on) is pinned to a digest that the concept it names "
                      "does not have; this packet does not carry that concept\n", md)
        self.assertIn(f"- `s/a` depends_on `c3@{self.pin}`: not included (its pin is not the digest of the "
                      "concept it names)\n", md)

    def test_without_the_root_concept_the_class_is_the_mismatch(self):
        doc = build(self.unit(), "go", ["s/a"])            # draft 6: unresolved, not_defined
        self.assertEqual(entries(doc, "s/a"), [(f"c3@{self.pin}", LEFT_OUT, HASH_MISMATCH)])
        self.assertEqual(doc["status"], NEEDS_CLARIFICATION)

    def test_the_reviewers_case_builds_and_loads(self):
        """Before draft 6's guard, ``load`` rejected this honest packet: its replay followed the pin
        to the root c3 and queued it early. Draft 6 refused to build it."""
        doc = build(self.unit({"id": "x", "relations": [{"type": "depends_on", "target": "c3"}]}), "go",
                    ["s/a", "x"])
        self.assertEqual([c["id"] for c in doc["concepts"]], ["a", "x", "c3"])
        self.assertEqual(doc["closure"]["left_out"], [self.entry()])
        self.assertEqual(load(to_json(doc)), doc)

    def test_a_carried_mismatched_concept_needs_no_entry(self):
        """The receiver finds it and recomputes the mismatch itself."""
        doc = build(self.unit(), "go", ["s/a", "s/c3", "c3"])
        self.assertEqual(doc["closure"]["left_out"], [])
        self.assertEqual(entries(doc, "s/a"), [(f"c3@{self.pin}", "hash_mismatch", "s/c3")])
        self.assertEqual(load(to_json(doc)), doc)

    def test_listed_whatever_the_settings_say(self):
        for opts in ({"follow": ()}, {"follow": ("related_to",), "text_refs": False}, {"depth": 0},
                     {"max_concepts": 1}):
            with self.subTest(**opts):
                doc = build(self.unit(), "go", ["s/a", "c3"], **opts)
                self.assertIn(self.entry(), doc["closure"]["left_out"])
                self.assertEqual(doc["status"], NEEDS_CLARIFICATION)
                self.assertEqual(load(to_json(doc)), doc)

    def test_the_guard_still_refuses_what_a_receiver_would_misread(self):
        """Packet choice 10 stays: with closure choice 9 undone, ``build`` refuses again."""
        def without_choice_9(*args, **kw):
            cl = closure_module.close(*args, **kw)
            cl.left_out = [x for x in cl.left_out if x.reason != HASH_MISMATCH]
            return cl

        with mock.patch("tbs.packet02.close", without_choice_9):
            with self.assertRaises(PacketError) as e:
                build(self.unit(), "go", ["s/a", "c3"])
        self.assertIn("as resolved `c3`, where the workspace reads hash_mismatch `s/c3`, so the packet is not "
                      "built", str(e.exception))

    def test_load_rejects_an_entry_on_a_package_reference(self):
        """A package-qualified reference never searches outward, so it gets no entry; a forged one
        is rejected by the pinned-reference condition alone (session 32's review found it untested)."""
        std = package.build("std", "1.0.0", [{"id": "rule", "name": "Rule", "definition": "the std rule"}],
                            exports=["rule"])
        zero = "sha256:" + "0" * 64
        u = Unit([{"id": "a", "name": "A", "definition": f"uses [[std:rule@{zero}]]"}],
                 imports={"std": package.as_unit(std)})
        doc = build(u, "go", ["a"], packages={"std": std})
        self.assertEqual(doc["closure"]["left_out"], [])
        self.assertEqual(doc["status"], NEEDS_CLARIFICATION)
        forged = json.loads(json.dumps(doc))
        forged["closure"]["left_out"].append({"from": "a", "via": "text", "target": f"std:rule@{zero}",
                                              "reason": HASH_MISMATCH})
        forged["resolution"][0] = {"from": "a", "field": "/definition", "via": "text", "target": f"std:rule@{zero}",
                                   "class": LEFT_OUT, "flags": [], "reason": HASH_MISMATCH}
        with self.assertRaisesRegex(PacketError, "needs a pinned reference without a package"):
            load(rehashed(forged))

    def test_the_guard_refuses_a_blocking_entry_on_a_resolved_reference(self):
        """A closure defect that gave a resolved reference a ``hash_mismatch`` entry would make the
        packet block falsely; the guard refuses it (session 32's review found it untested)."""
        def relabelled(*args, **kw):
            cl = closure_module.close(*args, **kw)
            cl.left_out = [dataclasses.replace(x, reason=HASH_MISMATCH) if x.reason == NOT_FOLLOWED else x
                           for x in cl.left_out]
            return cl

        u = ws({"id": "a", "relations": [{"type": "related_to", "target": "r"}]}, {"id": "r"})
        with mock.patch("tbs.packet02.close", relabelled):
            with self.assertRaisesRegex(PacketError, "as left_out, where the workspace reads resolved `r`"):
                build(u, "go", ["a"])

    def test_a_wrong_pin_in_the_intent_to_a_cut_primary_is_refused(self):
        """Session 32's review: packet choice 8 reads an intent reference whose target, without its
        pin, names a primary the budget cut as ``left_out``, so a wrong pin there gave a ``ready``
        packet. The parity guard now compares the intent's rows too, and refuses it."""
        u = ws({"id": "c"})
        zero = "sha256:" + "0" * 64
        good = u.digest_of(((), "c"))
        with self.assertRaisesRegex(PacketError, "read \\[message\\] `c@sha256:0+` as left_out, where the "
                                                 "workspace reads hash_mismatch `c`"):
            build(u, f"see [[c@{zero}]]", ["c"], max_concepts=0)
        with self.assertRaises(PacketError):
            build(u, f"Ship [[c]] as pinned [[c@{zero}]].", [], max_concepts=0)
        with self.assertRaises(PacketError):
            compile_message(f"Ship [[c]] as pinned [[c@{zero}]].", u, max_chars=0)
        doc = build(u, f"see [[c@{good}]]", ["c"], max_concepts=0)       # a pin that matches: left out
        self.assertEqual(entries(doc, ""), [(f"c@{good}", LEFT_OUT, BUDGET)])
        self.assertEqual(load(to_json(doc)), doc)
        doc = build(u, f"see [[c@{zero}]]", ["c"])                       # no budget: it blocks
        self.assertEqual([(e["class"], e.get("resolved_to")) for e in doc["resolution"] if not e["from"]],
                         [("hash_mismatch", "c")])
        self.assertEqual(doc["status"], NEEDS_CLARIFICATION)

    def test_load_checks_the_entry(self):
        """Rehashed edits: only what the receiver recomputes can catch them. Dropping the entry and
        also rewriting the report and the status would load: the mismatch is a sender claim, which
        a receiver without the mismatched concept cannot recompute (packet choice 11)."""
        doc = build(self.unit(), "go", ["s/a", "c3"])
        forged = json.loads(json.dumps(doc))
        forged["closure"]["left_out"][0]["reason"] = NOT_FOLLOWED       # depends_on is followed
        with self.assertRaisesRegex(PacketError, "the closure settings give 'budget'"):
            load(rehashed(forged))
        forged = json.loads(json.dumps(doc))
        del forged["closure"]["left_out"][0]
        with self.assertRaisesRegex(PacketError, "resolution report differs"):
            load(rehashed(forged))
        plain = build(ws({"id": "a", "relations": [{"type": "related_to", "target": "r"}]}, {"id": "r"}),
                      "go", ["a"])
        forged = json.loads(json.dumps(plain))
        forged["closure"]["left_out"][0]["reason"] = HASH_MISMATCH       # r carries no pin
        with self.assertRaisesRegex(PacketError, "needs a pinned reference without a package"):
            load(rehashed(forged))


def rehashed(doc: dict) -> str:
    """The bytes of an edited packet with its digest recomputed (packet choice 3), so that only
    the fields a receiver recomputes can catch the edit."""
    d = json.loads(json.dumps(doc))
    d["hash"] = packet_digest(d)
    return to_json(d)


class BudgetCuts(unittest.TestCase):
    """Spec 5, closure choice 8 (draft 6): every followed reference to a cut concept is listed."""

    def test_a_second_reference_to_a_cut_concept_is_not_misread(self):
        """`c` from `s/a` and `s/b` is `s/c`, which the budget cuts; the packet carries the root `c`."""
        u = ws({"id": "x", "relations": [{"type": "depends_on", "target": "c"}]},
               {"id": "a", "scope": ["s"], "relations": [{"type": "depends_on", "target": "c"}]},
               {"id": "b", "scope": ["s"], "relations": [{"type": "depends_on", "target": "c"}]},
               {"id": "c"}, {"id": "c", "scope": ["s"]})
        doc = build(u, "go", ["x", "s/a", "s/b"], max_concepts=4)
        self.assertEqual([qualified((tuple(c["scope"]), c["id"])) for c in doc["concepts"]],
                         ["x", "s/a", "s/b", "c"])
        self.assertEqual(entries(doc, "s/a"), [("c", LEFT_OUT, BUDGET)])
        self.assertEqual(entries(doc, "s/b"), [("c", LEFT_OUT, BUDGET)])   # draft 5: resolved to the root c
        self.assertEqual(entries(doc, "x"), [("c", "resolved", "c")])
        self.assertEqual(load(to_json(doc)), doc)

    def test_a_second_reference_to_a_cut_concept_is_not_undefined(self):
        u = ws({"id": "a", "relations": [{"type": "depends_on", "target": "c"}]},
               {"id": "b", "relations": [{"type": "depends_on", "target": "c"}]}, {"id": "c"})
        doc = build(u, "go", ["a", "b"], max_concepts=2)
        self.assertEqual(entries(doc, "b"), [("c", LEFT_OUT, BUDGET)])     # draft 5: not_defined
        self.assertEqual(doc["status"], READY)


class ClosureVerification(unittest.TestCase):
    """Spec 9, packet choice 9 (draft 6): ``load`` replays the closure (spec 5) from the packet
    alone. Each edit below is rehashed, so the packet digest cannot be what rejects it."""

    def setUp(self):
        self.unit = ws({"id": "a", "definition": "uses [[c]]",
                        "relations": [{"type": "depends_on", "target": "b"},
                                      {"type": "related_to", "target": "r"}]},
                       {"id": "b", "relations": [{"type": "depends_on", "target": "d"}]},
                       {"id": "c"}, {"id": "d"}, {"id": "r"}, {"id": "spare"})
        self.doc = build(self.unit, "go", ["a"], depth=1)

    def rejected(self, doc: dict, given=None) -> str:
        with self.assertRaises(PacketError) as e:
            load(rehashed(doc), given)
        self.assertNotIn("is not its digest", str(e.exception))
        return str(e.exception)

    def test_honest_packets_load(self):
        self.assertEqual([c["id"] for c in self.doc["concepts"]], ["a", "b", "c"])
        self.assertEqual(load(rehashed(self.doc)), self.doc)

    def test_edits_that_only_the_replay_catches(self):
        spare = concept_document(self.unit.concepts[((), "spare")])
        d_doc = concept_document(self.unit.concepts[((), "d")])
        edits = {
            "an unreachable concept": lambda d: d["concepts"].append(spare),
            "a concept beyond the depth limit": lambda d: d["concepts"].append(d_doc),
            "breadth-first order": lambda d: d["concepts"].insert(0, d["concepts"].pop()),
            "depth changed": lambda d: d["closure"].update(depth=2),
            "a left_out entry no reference makes": lambda d: d["closure"]["left_out"].append(
                {"from": "c", "via": "depends_on", "target": "zz", "reason": NOT_FOLLOWED}),
            "follow names an unknown type": lambda d: d["closure"].update(follow=["depends_on", "uses"]),
            "text_refs is not a boolean": lambda d: d["closure"].update(text_refs=1),
            "a negative depth": lambda d: d["closure"].update(depth=-1),
            "an import no reference uses": lambda d: d["imports"].append(
                {"name": "zz", "version": "1", "hash": "sha256:" + "0" * 64, "concepts": []}),
        }
        for name, edit in edits.items():
            d = json.loads(to_json(self.doc))
            edit(d)
            with self.subTest(name):
                self.rejected(d)

    def test_a_left_out_reason_is_the_one_the_settings_give(self):
        doc = build(self.unit, "go", ["a"], depth=1, with_resolution=False)
        self.assertEqual(load(rehashed(doc)), doc)
        d = json.loads(to_json(doc))
        d["closure"]["left_out"][0]["reason"] = DEPTH          # a related_to r: not followed, at depth 0
        self.assertIn("the closure settings give 'not_followed'", self.rejected(d))

    def test_budgets(self):
        u = ws({"id": "a", "relations": [{"type": "depends_on", "target": "b"},
                                         {"type": "depends_on", "target": "c"}]}, {"id": "b"}, {"id": "c"})
        doc = build(u, "go", ["a"], max_concepts=2)
        self.assertEqual(load(rehashed(doc)), doc)
        for name, change in {"over max_concepts": {"max_concepts": 1},
                             "a cut with no budget": {"max_concepts": None},
                             "a count cut that leaves room": {"max_concepts": 3},
                             "over max_chars": {"max_chars": 10}}.items():
            d = json.loads(to_json(doc))
            d["closure"].update(change)
            with self.subTest(name):
                self.rejected(d)
        for n in range(0, 200, 7):                              # honest character budgets load
            doc = build(u, "go", ["a"], max_chars=n)
            self.assertEqual(load(to_json(doc)), doc, n)

    def test_an_intent_reference_to_a_carried_concept_is_a_primary(self):
        u = ws({"id": "a", "relations": [{"type": "depends_on", "target": "b"}]}, {"id": "b"})
        doc = build(u, "see [[b]]", ["a"])
        self.assertEqual(doc["primary"], ["a", "b"])
        d = json.loads(to_json(doc))
        d["primary"] = ["a"]
        self.assertIn("not a primary", self.rejected(d))

    def forged(self, doc: dict, edit) -> str:
        """A consistent forgery: the edit, then the report, the status and the digest recomputed."""
        d = json.loads(to_json(doc))
        edit(d)
        d["resolution"] = packet_resolution(packet_unit(d), d["closure"]["left_out"], d["intent"])
        d["status"] = status(d, d["resolution"])
        return rehashed(d)

    def test_a_relation_type_named_primary_is_not_a_cut_primary(self):
        """Reviewer's case 2: cut primaries are told apart by their empty ``from``."""
        doc = build(ws({"id": "a", "relations": [{"type": "primary", "target": "b"}]}, {"id": "b"}), "go", ["a"])
        self.assertEqual(doc["closure"]["left_out"],
                         [{"from": "a", "via": "primary", "target": "b", "reason": NOT_FOLLOWED}])
        self.assertEqual(load(to_json(doc)), doc)

    def test_a_count_budget_cuts_the_last_concepts_queued(self):
        """Reviewer's case 3: with only max_concepts, the first concepts queued are admitted."""
        u = ws({"id": "a", "relations": [{"type": "depends_on", "target": "b"},
                                         {"type": "depends_on", "target": "c"}]}, {"id": "b"}, {"id": "c"})
        doc = build(u, "go", ["a"], max_concepts=2)
        c = concept_document(u.concepts[((), "c")])
        swap = self.forged(doc, lambda d: (d["concepts"].__setitem__(1, c), d["closure"].update(
            left_out=[{"from": "a", "via": "depends_on", "target": "b", "reason": BUDGET}])))
        with self.assertRaises(PacketError):
            load(swap)
        two = build(u, "go", ["a", "b"], max_concepts=1)            # carries a, cuts b
        b = concept_document(u.concepts[((), "b")])
        with self.assertRaises(PacketError):                          # carries b, says a was cut
            load(self.forged(two, lambda d: (d["concepts"].__setitem__(0, b), d["closure"].update(
                left_out=[{"from": "", "via": "primary", "target": "a", "reason": BUDGET}]))))

    def test_a_left_out_entry_on_a_carried_concept_at_its_own_scope(self):
        """Reviewer's case 4: the entry would hide a wrong pin; the packet carries what it names at
        the nearest scope, so the sender found it there and left nothing out."""
        bad = "b@sha256:" + "0" * 64
        u = ws({"id": "a", "relations": [{"type": "depends_on", "target": bad}]}, {"id": "b"})
        doc = build(u, "go", ["a", "b"], max_concepts=2)
        self.assertEqual(doc["status"], NEEDS_CLARIFICATION)
        with self.assertRaises(PacketError) as e:
            load(self.forged(doc, lambda d: d["closure"]["left_out"].append(
                {"from": "a", "via": "depends_on", "target": bad, "reason": BUDGET})))
        self.assertIn("nearest scope", str(e.exception))

    def test_left_out_entries_once_each_and_in_discovery_order(self):
        """Reviewer's case 5."""
        u = ws({"id": "a", "relations": [{"type": "depends_on", "target": "b"}, {"type": "related_to", "target": "r"}]},
               {"id": "b", "relations": [{"type": "depends_on", "target": "d"}]}, {"id": "d"}, {"id": "r"})
        doc = build(u, "go", ["a"], depth=1)
        self.assertEqual(len(doc["closure"]["left_out"]), 2)
        for name, edit in {"reversed": lambda d: d["closure"]["left_out"].reverse(),
                           "repeated": lambda d: d["closure"]["left_out"].append(dict(d["closure"]["left_out"][0]))
                           }.items():
            with self.subTest(name), self.assertRaises(PacketError):
                load(self.forged(doc, edit))

    def test_build_refuses_settings_that_load_rejects(self):
        for bad in ({"follow": ["uses"]}, {"depth": -1}, {"max_concepts": True}, {"text_refs": "yes"}):
            with self.subTest(bad), self.assertRaises(PacketError):
                build(self.unit, "go", ["a"], **bad)


if __name__ == "__main__":
    unittest.main()
