"""Context closure (spec section 5): 0.1 mode against the Cycle 1 composer, reasons, minimality."""

from __future__ import annotations

import random
import unittest

from research.benchmarks.paired_handoff import build_packet
from tbs.closure import (BUDGET, DEPTH, MODE_01, NOT_FOLLOWED, close, compose_01)
from tbs.composer import Composer
from tbs.concept import RELATION_TYPES, Concept, Relation
from tbs.resolver import Unit
from tbs.workspace import Workspace
from tests.test_cycle1_packets import saved_packets


def random_workspace(rng: random.Random, n: int) -> Workspace:
    ids = [f"c{i}" for i in range(n)]
    ws = Workspace(name="gen")
    for cid in ids:
        rels = []
        for _ in range(rng.randrange(0, 4)):
            target = rng.choice(ids + ["missing-a", "missing-b", "Bad Target"])
            if target != cid:
                rels.append(Relation(rng.choice(RELATION_TYPES), target))
        ws.add(Concept.new(cid.upper(), id=cid, definition=f"def {cid}", relations=rels))
    return ws


class ZeroOneMode(unittest.TestCase):
    def test_matches_the_cycle1_composer_on_generated_workspaces(self):
        rng = random.Random(2027)
        compared = notes = 0
        kinds = {"undefined": 0, "depth": 0}
        for _ in range(300):
            ws = random_workspace(rng, rng.randrange(1, 9))
            ids = list(ws.concepts)
            primary = rng.sample(ids, rng.randrange(1, len(ids) + 1))
            if rng.random() < 0.2:
                primary.append(primary[0])        # duplicates are dropped by both
            want = Composer(ws).compose("intent", primary, sender="s", receiver="r", notes=["n0"])
            got = compose_01(ws, "intent", primary, sender="s", receiver="r", notes=["n0"])
            self.assertEqual(got.to_json(), want.to_json())
            self.assertEqual(got.render_markdown(), want.render_markdown())
            compared += 1
            notes += len(want.notes) - 1
            kinds["undefined"] += sum("not defined in the workspace" in n for n in want.notes)
            kinds["depth"] += sum("(closure depth 1)" in n for n in want.notes)
        self.assertEqual(compared, 300)
        self.assertGreater(notes, 100)
        self.assertGreater(min(kinds.values()), 30, kinds)   # both 0.1 note kinds occur

    def test_rebuilds_every_saved_cycle1_sender_packet(self):
        rebuilt = 0
        for p in saved_packets():
            if p["issues"]:
                continue
            task = {"id": p["task"], "intent": p["packet"]["intent"], "concepts": p["packet"]["concepts"]}
            want = build_packet(task)
            ws = Workspace(name=task["id"])
            for c in want.concepts:
                ws.add(c)
            got = compose_01(ws, task["intent"], [c["id"] for c in task["concepts"]],
                             sender="previous session", receiver="next session")
            self.assertEqual(got.to_json(), want.to_json(), p["key"])
            self.assertEqual(got.render_compact(), want.render_compact(), p["key"])
            rebuilt += 1
        self.assertEqual(rebuilt, 55)

    def test_mode_settings(self):
        self.assertEqual(MODE_01["depth"], 1)
        self.assertFalse(MODE_01["text_refs"])
        self.assertEqual(tuple(MODE_01["follow"]), RELATION_TYPES)


def unit(*concepts: dict) -> Unit:
    return Unit([{"name": c["id"], **c} for c in concepts])


class Reasons(unittest.TestCase):
    def test_default_follow_text_refs_and_reasons(self):
        u = unit({"id": "a", "definition": "uses [[t]]", "relations": [
                     {"type": "depends_on", "target": "b"}, {"type": "related_to", "target": "r"},
                     {"type": "depends_on", "target": "ghost"}]},
                 {"id": "b", "relations": [{"type": "part_of", "target": "c"}]},
                 {"id": "c", "relations": [{"type": "refines", "target": "d"}]},
                 {"id": "d"}, {"id": "r"}, {"id": "t"})
        cl = close(u, ["a"])
        self.assertEqual([k[1] for k in cl.concepts], ["a", "b", "t", "c", "d"])
        self.assertEqual([(x.source, x.target, x.reason) for x in cl.left_out], [("a", "r", NOT_FOLLOWED)])
        self.assertEqual([(x.source, x.target, x.resolution.reason) for x in cl.unresolved],
                         [("a", "ghost", "not_defined")])
        self.assertEqual(cl.report()["left_out"], [{"from": "a", "via": "related_to", "target": "r",
                                                    "reason": NOT_FOLLOWED}])

    def test_depth_limit(self):
        u = unit({"id": "a", "relations": [{"type": "depends_on", "target": "b"}]},
                 {"id": "b", "relations": [{"type": "depends_on", "target": "c"},
                                           {"type": "depends_on", "target": "a"}]},
                 {"id": "c"})
        cl = close(u, ["a"], depth=1)
        self.assertEqual([k[1] for k in cl.concepts], ["a", "b"])
        self.assertEqual([(x.source, x.target, x.reason) for x in cl.left_out], [("b", "c", DEPTH)])

    def test_unfollowed_reference_at_the_depth_limit_is_listed(self):
        """Choice 7 (draft 4): a concept at the depth limit lists its resolved references that are
        not followed, so a packet can report every target it does not carry (spec 4.3)."""
        u = unit({"id": "a", "relations": [{"type": "depends_on", "target": "b"}]},
                 {"id": "b", "definition": "see [[t]]", "relations": [
                     {"type": "related_to", "target": "r"}, {"type": "depends_on", "target": "c"},
                     {"type": "related_to", "target": "ghost"}, {"type": "related_to", "target": "a"}]},
                 {"id": "c"}, {"id": "r"}, {"id": "t"})
        cl = close(u, ["a"], depth=1, text_refs=False)
        self.assertEqual([k[1] for k in cl.concepts], ["a", "b"])
        self.assertEqual([(x.source, x.via, x.target, x.reason) for x in cl.left_out],
                         [("b", "related_to", "r", NOT_FOLLOWED), ("b", "depends_on", "c", DEPTH),
                          ("b", "text", "t", NOT_FOLLOWED)])
        self.assertEqual([(x.source, x.target) for x in cl.unresolved], [("b", "ghost")])

    def test_concept_budget_cuts_in_breadth_first_order(self):
        u = unit({"id": "a", "relations": [{"type": "depends_on", "target": "b"},
                                           {"type": "depends_on", "target": "c"}]},
                 {"id": "b", "relations": [{"type": "depends_on", "target": "d"}]},
                 {"id": "c"}, {"id": "d"})
        cl = close(u, ["a"], max_concepts=2)
        self.assertEqual([k[1] for k in cl.concepts], ["a", "b"])
        self.assertEqual([(x.source, x.target, x.reason) for x in cl.left_out],
                         [("a", "c", BUDGET), ("b", "d", BUDGET)])

    def test_every_reference_to_a_cut_concept_is_listed(self):
        """Choice 8 (draft 6): not only the reference that discovered a cut concept. One found
        before the cut is listed at the cut, after the discoverer; one found after it, when found."""
        u = unit({"id": "a", "relations": [{"type": "depends_on", "target": "c"}]},
                 {"id": "b", "relations": [{"type": "depends_on", "target": "c"}]}, {"id": "c"})
        cl = close(u, ["a", "b"], max_concepts=2)
        self.assertEqual([(x.source, x.via, x.target, x.reason) for x in cl.left_out],
                         [("a", "depends_on", "c", BUDGET), ("b", "depends_on", "c", BUDGET)])
        size = {"a": 1, "big": 10, "d": 1}
        u = unit({"id": "a", "relations": [{"type": "depends_on", "target": "big"}]}, {"id": "big"},
                 {"id": "d", "relations": [{"type": "depends_on", "target": "big"}]})
        cl = close(u, ["a", "big", "d"], max_chars=3, measure=lambda keys: sum(size[k[1]] for k in keys))
        self.assertEqual([k[1] for k in cl.concepts], ["a", "d"])
        self.assertEqual([(x.source, x.via, x.target, x.reason) for x in cl.left_out],
                         [("", "primary", "big", BUDGET), ("a", "depends_on", "big", BUDGET),
                          ("d", "depends_on", "big", BUDGET)])
        cl = close(u, ["a", "big", "d"])                     # no budget: nothing is listed
        self.assertEqual(cl.left_out, [])

    def test_char_budget_needs_a_measure(self):
        u = unit({"id": "a", "relations": [{"type": "depends_on", "target": "b"}]}, {"id": "b"})
        with self.assertRaises(ValueError):
            close(u, ["a"], max_chars=10)
        cl = close(u, ["a"], max_chars=1, measure=lambda keys: len(keys))
        self.assertEqual([k[1] for k in cl.concepts], ["a"])
        self.assertEqual([x.reason for x in cl.left_out], [BUDGET])

    def test_imports_are_recorded_followed_or_not(self):
        pkg = Unit([{"id": "rule", "name": "rule"}], exports=["rule"], name="std")
        u = Unit([{"id": "a", "name": "a", "definition": "see [[std:rule]]",
                   "relations": [{"type": "related_to", "target": "std:rule"}]}], imports={"std": pkg})
        cl = close(u, ["a"])
        self.assertEqual(cl.imports, [("std", ((), "rule"))])
        self.assertEqual(cl.left_out, [])

    def test_primary_errors(self):
        u = unit({"id": "a"})
        with self.assertRaises(KeyError):
            close(u, ["nope"])
        with self.assertRaises(ValueError):
            close(u, [])


class Minimality(unittest.TestCase):
    """Without budgets, the closure is the least set containing the primaries and closed under
    followed references within ``depth`` (spec section 5), checked against brute force."""

    def test_against_brute_force(self):
        rng = random.Random(55)
        for _ in range(300):
            n = rng.randrange(1, 9)
            ids = [f"k{i}" for i in range(n)]
            concepts = []
            for cid in ids:
                rels = [{"type": rng.choice(RELATION_TYPES), "target": rng.choice(ids + ["gone"])}
                        for _ in range(rng.randrange(0, 4))]
                text = " ".join(f"[[{rng.choice(ids)}]]" for _ in range(rng.randrange(0, 2)))
                concepts.append({"id": cid, "name": cid, "definition": text, "relations": rels})
            u = Unit(concepts)
            follow = tuple(rng.sample(RELATION_TYPES, rng.randrange(0, 4)))
            text_refs = rng.random() < 0.5
            depth = rng.choice([None, 0, 1, 2])
            primary = rng.sample(ids, rng.randrange(1, n + 1))
            cl = close(u, primary, follow=follow, text_refs=text_refs, depth=depth)
            # brute force: levels of a breadth-first reachability over followed local edges
            edges = {cid: [] for cid in ids}
            for c in concepts:
                for r in c["relations"]:
                    if r["type"] in follow and r["target"] in edges:
                        edges[c["id"]].append(r["target"])
                if text_refs:
                    edges[c["id"]] += [t[2:-2] for t in c["definition"].split()]
            level = {p: 0 for p in primary}
            frontier = list(dict.fromkeys(primary))
            while frontier:
                nxt = []
                for cid in frontier:
                    if depth is not None and level[cid] >= depth:
                        continue
                    for t in edges[cid]:
                        if t not in level:
                            level[t] = level[cid] + 1
                            nxt.append(t)
                frontier = nxt
            self.assertEqual({k[1] for k in cl.concepts}, set(level))
            self.assertEqual({k[1]: d for k, d in cl.depth_of.items()}, level)
            inside = {k[1] for k in cl.concepts}
            for x in cl.left_out:
                self.assertNotIn(x.target, inside)


if __name__ == "__main__":
    unittest.main()
