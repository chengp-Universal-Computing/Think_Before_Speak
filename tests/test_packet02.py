"""TBS 0.2 packets (``tbs/packet02.py``) against ``docs/protocol/tbs-0.2.md`` sections 4.3, 8 and 9.

The seeded property test builds packets from the resolver's random workspaces (sections,
shadowing, cycles, imports and pins) and checks receiver parity (a receiver that loads the bytes
recomputes the identical report, in any concept order) and agreement with the sender's workspace
(every reference the packet carries resolves as in the workspace, is reported ``left_out``, or
still blocks).
"""

from __future__ import annotations

import json
import random
import re
import unittest
from collections import Counter

from tbs import package
from tbs.closure import BUDGET, DEFAULT_FOLLOW, DEPTH, NOT_FOLLOWED
from tbs.composer import Composer, ConceptPacket
from tbs.concept import RELATION_TYPES, Concept
from tbs.packet02 import (FIELDS, LEFT_OUT, NEEDS_CLARIFICATION, PINNED, READY, SCHEMA,
                          SELF_CONTAINED, PacketError, build, compile_message, load, load_any,
                          packet_resolution, packet_unit, render_markdown, to_json)
from tbs.packet02 import inlining_added as packet02_added
from tbs.package import concept_document
from tbs.resolver import BLOCKING, Unit, qualified, resolve
from tbs.workspace import Workspace
from tests.test_resolver import generate

HEX64 = re.compile(r"sha256:[0-9a-f]{64}")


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

    def test_generated(self):
        rng = random.Random(4302)
        built, seen = 0, Counter()
        for seed in range(300):
            data = generate(seed)
            pkgs = {n: package.build(n, "1.0.0", data["packages"][n]["concepts"], data["packages"][n]["exports"])
                    for n in data["imports"]}
            unit = Unit(data["concepts"], imports={n: package.as_unit(p) for n, p in pkgs.items()})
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
            carried = {qualified((tuple(c["scope"]), c["id"])) for c in doc["concepts"]}
            # Both reports are in canonical order (spec 4.4, item 5), so they pair up in order.
            sender = [e for e in resolve(unit).entries if e.source in carried]
            self.assertEqual([(e["from"], e["field"], e["via"], e["target"]) for e in doc["resolution"]],
                             [(w.source, w.field, w.via, w.target) for w in sender], seed)
            for e, w in zip(doc["resolution"], sender):
                if w.cls == "resolved" and not w.resolution.found[0] and w.resolution.resolved_to not in carried:
                    self.assertEqual(e["class"], LEFT_OUT, (seed, e))
                    seen[f"left_out {e['reason']}"] += 1
                elif w.cls == "resolved":
                    self.assertEqual((e["class"], e["resolved_to"]), ("resolved", w.resolution.resolved_to),
                                     (seed, e))
                    seen["import" if w.resolution.found[0] else "local"] += 1
                else:
                    self.assertIn(e["class"], BLOCKING, (seed, e))
                    seen[f"blocking {w.cls}"] += 1
            seen[mode] += 1
        self.assertEqual(built, 300)
        for kind in ("left_out not_followed", "left_out depth", "import", "local", "blocking unresolved",
                     "blocking ambiguous", "blocking hash_mismatch", SELF_CONTAINED, PINNED):
            self.assertGreater(seen[kind], 0, (kind, seen))


if __name__ == "__main__":
    unittest.main()
