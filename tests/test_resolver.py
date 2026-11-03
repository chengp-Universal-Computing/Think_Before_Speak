"""TBS 0.2 digests (``tbs/canonical.py``) and the resolver (``tbs/resolver.py``), against
``docs/protocol/tbs-0.2.md`` sections 4 and 7.2.

The seeded generator checks the resolver against an independent brute-force reading of §4.2
(``oracle`` below), and checks that a receiver that rebuilds the same unit from JSON bytes, in any
concept order, gets the identical report.
"""

from __future__ import annotations

import hashlib
import json
import random
import re
import unittest
from collections import Counter
from pathlib import Path
from typing import Any

from tbs.canonical import (canonical_json, concept_digest, concept_hash_fields, digest,
                           normalize_concept)
from tbs.concept import Concept, Relation
from tbs.references import parse_target
from tbs.resolver import (BLOCKING, CLASSES, FLAGS, REASONS, Unit, qualified, resolve,
                          resolve_target, strongly_connected)

HEX64 = re.compile(r"sha256:[0-9a-f]{64}")
WRONG = "sha256:" + "0" * 64
CONFORMANCE = Path(__file__).resolve().parent.parent / "docs" / "protocol" / "conformance"


def near_miss(digest_: str) -> str:
    """The same digest with its last hex digit changed: it catches a 16-digit (0.1-style) compare."""
    return digest_[:-1] + ("1" if digest_[-1] == "0" else "0")


def c(ident: str, scope: tuple[str, ...] | list[str] = (), definition: str = "",
      rels: list[tuple[str, str]] = (), **kw: Any) -> dict[str, Any]:
    return {"schema": "tbs.concept/0.2", "id": ident, "name": ident.upper(), "definition": definition,
            "relations": [{"type": t, "target": x} for t, x in rels], "scope": list(scope), **kw}


def entry(report, source: str, target: str) -> dict[str, Any]:
    hits = [e.to_dict() for e in report.entries if e.source == source and e.target == target]
    assert len(hits) == 1, (source, target, hits)
    return hits[0]


# ============================================================================ digests (§7.2)
class CanonicalTests(unittest.TestCase):
    def test_canonical_bytes_follow_the_spec_formula(self):
        x = {"b": [1, "é"], "a": {"z": True, "y": None}}
        self.assertEqual(canonical_json(x), '{"a":{"y":null,"z":true},"b":[1,"é"]}'.encode("utf-8"))
        self.assertEqual(digest(x), "sha256:" + hashlib.sha256(canonical_json(x)).hexdigest())
        self.assertRegex(digest(x), HEX64)

    def test_keys_sort_by_code_point(self):
        # U+FFFF sorts before U+1F600 by code point; a UTF-16 sort would put the emoji first.
        self.assertEqual(canonical_json({"\U0001F600": 1, "￿": 2}).decode("utf-8"),
                         '{"￿":2,"\U0001F600":1}')

    def test_values_without_a_portable_form_are_rejected(self):
        for bad in (float("nan"), float("inf"), "\ud800"):
            with self.subTest(repr(bad)):
                with self.assertRaises(ValueError):
                    canonical_json({"v": bad})

    def test_concept_digest_is_the_0_1_rule_plus_scope_and_aliases(self):
        con = Concept.new("Retention rule", definition="Keep logs 30 days — “strict”.",
                          attributes={"Which page?": "ünïcode"}, constraints=["b", "a"],
                          relations=[Relation("refines", "z"), Relation("depends_on", "a", "n")])
        fields = concept_hash_fields(con)
        self.assertEqual((fields["scope"], fields["aliases"]), ([], []))
        del fields["scope"], fields["aliases"]
        self.assertEqual("sha256:" + hashlib.sha256(canonical_json(fields)).hexdigest()[:16],
                         con.content_hash())
        self.assertRegex(concept_digest(con), HEX64)

    def test_upgrade_and_defaults_do_not_change_the_digest(self):
        sparse = {"id": "x", "name": "X"}
        full = normalize_concept(sparse)
        self.assertEqual(list(full), ["id", "name", "kind", "definition", "attributes",
                                      "constraints", "examples", "counterexamples", "relations",
                                      "open_questions", "confidence", "source", "version", "scope",
                                      "aliases"])
        old = {"schema": "tbs.concept/0.1", "id": "x", "name": "X", "hash": "sha256:ffff"}
        self.assertEqual(concept_digest(sparse), concept_digest(full))
        self.assertEqual(concept_digest(old), concept_digest({**full, "schema": "tbs.concept/0.2"}))

    def test_what_the_digest_covers(self):
        base = c("x", ["a"], "def", [("depends_on", "y"), ("refines", "z")], aliases=["ex"])
        h = concept_digest(base)
        same = [{**base, "version": 7}, {**base, "source": "s"}, {**base, "confidence": 0.9},
                {**base, "relations": list(reversed(base["relations"]))}]
        for d in same:
            self.assertEqual(concept_digest(d), h)
        changed = [{**base, "scope": ["b"]}, {**base, "scope": []}, {**base, "aliases": []},
                   {**base, "aliases": ["ex", "x2"]}, {**base, "definition": "def."},
                   {**base, "relations": base["relations"][:1]}, {**base, "name": "Y"}]
        for d in changed:
            self.assertNotEqual(concept_digest(d), h, d)

    def test_malformed_concepts_are_rejected(self):
        bad = [{"id": "x", "name": "X", "colour": "red"},
               {"schema": "tbs.concept/0.1", "id": "x", "name": "X", "scope": []},
               {"schema": "tbs.concept/9", "id": "x", "name": "X"},
               {"id": "Bad Id", "name": "X"}, {"id": "x"},
               {"id": "x", "name": "X", "scope": ["A b"]}, {"id": "x", "name": "X", "scope": "a"},
               {"id": "x", "name": "X", "aliases": [3]},
               {"id": "x", "name": "X", "relations": [{"type": "refines", "target": "y", "w": 1}]}]
        for d in bad:
            with self.subTest(d):
                with self.assertRaises(ValueError):
                    normalize_concept(d)


# ============================================================================ shared cases
class ConformanceCorpusTests(unittest.TestCase):
    """The hand-written cases a JavaScript port must also pass (``docs/protocol/conformance``)."""

    def load(self, name: str) -> dict[str, Any]:
        data = json.loads((CONFORMANCE / name).read_text(encoding="utf-8"))
        names = [c["name"] for c in data["cases"] + data.get("rejects", [])]
        self.assertEqual(len(names), len(set(names)), name)
        return data

    def test_digest_cases(self):
        data = self.load("digests-0.2.json")
        self.assertEqual((len(data["cases"]), len(data["rejects"])), (10, 6))
        for case in data["cases"]:
            with self.subTest(case["name"]):
                self.assertEqual(canonical_json(concept_hash_fields(case["concept"])).decode("utf-8"),
                                 case["canonical"])
                self.assertEqual(case["digest"], "sha256:" + hashlib.sha256(
                    case["canonical"].encode("utf-8")).hexdigest())
                self.assertEqual(concept_digest(case["concept"]), case["digest"])
        for case in data["rejects"]:
            with self.subTest(case["name"]):
                with self.assertRaises(ValueError):
                    concept_digest(case["concept"])

    def test_resolver_cases(self):
        data = self.load("resolver-0.2.json")
        self.assertEqual(len(data["cases"]), 10)
        for case in data["cases"]:
            imports = {n: Unit(p["concepts"], exports=p["exports"], name=n)
                       for n, p in case.get("packages", {}).items()}
            with self.subTest(case["name"]):
                self.assertEqual(resolve(Unit(case["concepts"], imports=imports)).to_dict(),
                                 {k: case[k] for k in ("entries", "lints", "cycles")})


# ============================================================================ classes (§4.2)
class ResolutionClassTests(unittest.TestCase):
    """One test per class, reason and flag."""

    def setUp(self):
        self.pkg = Unit([c("rule", (), "pkg rule"), c("hidden"), c("deep", ["s"])],
                        exports=["rule", "s/deep"], name="policy")
        self.ws = Unit([
            c("x", (), "root x"), c("x", ["a"], "a x"), c("y", ["a", "b"]), c("solo", ["w03"]),
            c("dup", ["p"]), c("dup", ["q"]), c("only-root"),
            c("user", ["a", "b"], "[[x]] [[only-root]] [[y]] [[solo]] [[dup]] [[nothing]]"),
        ], imports={"policy": self.pkg})

    def res(self, target: str, scope: tuple[str, ...] = ("a", "b")):
        return resolve_target(self.ws, parse_target(target), scope)

    def test_unqualified_walks_outward_and_flags_shadowing(self):
        r = self.res("x")
        self.assertEqual((r.cls, r.resolved_to, r.shadowed), ("resolved", "a/x", True))
        r = self.res("x", ())
        self.assertEqual((r.cls, r.resolved_to, r.shadowed), ("resolved", "x", False))
        r = self.res("only-root")
        self.assertEqual((r.cls, r.resolved_to, r.shadowed), ("resolved", "only-root", False))
        r = self.res("y")
        self.assertEqual((r.cls, r.resolved_to, r.shadowed), ("resolved", "a/b/y", False))

    def test_a_sibling_definition_does_not_shadow(self):
        ws = Unit([c("x", ["a"]), c("x", ["b"])])
        r = resolve_target(ws, parse_target("x"), ("a",))
        self.assertEqual((r.cls, r.resolved_to, r.shadowed), ("resolved", "a/x", False))

    def test_not_visible_names_the_one_definition(self):
        r = self.res("solo")
        self.assertEqual((r.cls, r.reason, r.candidates), ("unresolved", "not_visible", ("w03/solo",)))
        e = entry(resolve(self.ws), "a/b/user", "solo")
        self.assertEqual(Unit_hint(self.ws, "a/b/user", "solo"), "defined at `w03`; write `[[w03/solo]]`")
        self.assertEqual(e["candidates"], ["w03/solo"])

    def test_ambiguous_lists_every_candidate(self):
        r = self.res("dup")
        self.assertEqual((r.cls, r.reason, r.candidates), ("ambiguous", "", ("p/dup", "q/dup")))

    def test_not_defined(self):
        self.assertEqual((self.res("nothing").cls, self.res("nothing").reason),
                         ("unresolved", "not_defined"))

    def test_section_qualified_is_absolute_and_exact(self):
        self.assertEqual(self.res("a/b/y").resolved_to, "a/b/y")
        self.assertEqual(self.res("a/x", ()).resolved_to, "a/x")
        for t in ("b/y", "a/y", "a/b/x", "w03/x"):      # relative or inexact paths do not resolve
            with self.subTest(t):
                r = self.res(t)
                self.assertEqual((r.cls, r.reason), ("unresolved", "not_defined"))

    def test_package_qualified(self):
        r = self.res("policy:rule")
        self.assertEqual((r.cls, r.resolved_to), ("resolved", "policy:rule"))
        self.assertEqual(self.res("policy:s/deep").resolved_to, "policy:s/deep")
        self.assertEqual((self.res("other:rule").cls, self.res("other:rule").reason),
                         ("unresolved", "not_imported"))
        # Defined but not exported, and not defined at all, read the same (receiver parity).
        for t in ("policy:hidden", "policy:missing", "policy:deep", "policy:s/rule"):
            with self.subTest(t):
                self.assertEqual((self.res(t).cls, self.res(t).reason), ("unresolved", "not_exported"))

    def test_unqualified_names_never_fall_back_to_imports(self):        # D1, draft default
        r = self.res("rule")
        self.assertEqual((r.cls, r.reason), ("unresolved", "not_defined"))

    def test_pins(self):
        good = self.ws.digest_of((("a",), "x"))
        self.assertEqual(good, concept_digest(c("x", ["a"], "a x")))
        r = self.res("x@" + good)
        self.assertEqual((r.cls, r.resolved_to, r.shadowed), ("resolved", "a/x", True))
        r = self.res("x@" + self.ws.digest_of(((), "x")))   # pinned to the shadowed definition
        self.assertEqual((r.cls, r.resolved_to, r.shadowed, r.digest),
                         ("hash_mismatch", "a/x", True, good))
        pkg_good = self.pkg.digest_of(((), "rule"))
        self.assertEqual(self.res("policy:rule@" + pkg_good).cls, "resolved")
        self.assertEqual(self.res("policy:rule@" + WRONG).cls, "hash_mismatch")
        self.assertEqual(self.res("a/b/y@" + WRONG).cls, "hash_mismatch")
        self.assertEqual(self.res("nothing@" + WRONG).cls, "unresolved")   # nothing to compare
        # All 64 digits count: a pin that differs only in the last digit is a mismatch.
        self.assertEqual(self.res("x@" + near_miss(good)).cls, "hash_mismatch")
        self.assertEqual(self.res("policy:rule@" + near_miss(pkg_good)).cls, "hash_mismatch")

    def test_a_bad_relation_target_is_unresolved_and_bad_text_is_a_lint(self):
        ws = Unit([c("x", (), "see [[Retention Rule]] and [[y]]", [("refines", "Bad Id")]), c("y")])
        rep = resolve(ws)
        self.assertEqual([e.to_dict() for e in rep.entries][0],
                         {"from": "x", "field": "/relations/0/target", "via": "refines",
                          "target": "Bad Id", "class": "unresolved", "flags": [],
                          "reason": "malformed"})
        self.assertEqual(rep.lints, [{"from": "x", "field": "/definition",
                                      "raw": "[[Retention Rule]]"}])
        self.assertEqual([e.cls for e in rep.blocking()], ["unresolved"])

    def test_cycles_and_the_cycle_flag(self):
        ws = Unit([c("a", (), "[[b]] [[d]]", [("depends_on", "b")]), c("b", (), "", [("depends_on", "c")]),
                   c("c", (), "", [("depends_on", "a"), ("related_to", "d")]),
                   c("d", (), "", [("depends_on", "a"), ("depends_on", "d")]),
                   c("e", (), "", [("related_to", "f")]), c("f", (), "", [("related_to", "e")]),
                   c("g", ["s"], "", [("depends_on", "h")]), c("h", (), "", [("depends_on", "s/g")])])
        rep = resolve(ws)
        self.assertEqual(rep.cycles, [["a", "b", "c"], ["h", "s/g"]])
        flagged = {(e.source, e.field) for e in rep.entries if "cycle" in e.flags}
        self.assertEqual(flagged, {("a", "/relations/0/target"), ("b", "/relations/0/target"),
                                   ("c", "/relations/0/target"), ("a", "/definition"),
                                   ("s/g", "/relations/0/target"), ("h", "/relations/0/target")})
        # d -> a is a dependency on the cycle, not in it; d -> d is a self-loop, not a cycle;
        # e <-> f is related_to only.
        self.assertNotIn("cycle", entry(rep, "d", "a")["flags"])

    def test_a_hash_mismatch_edge_still_closes_a_cycle(self):
        ws = Unit([c("a", (), "", [("depends_on", "b@" + WRONG)]), c("b", (), "", [("depends_on", "a")])])
        rep = resolve(ws)
        self.assertEqual(rep.cycles, [["a", "b"]])
        self.assertEqual(entry(rep, "a", "b@" + WRONG)["class"], "hash_mismatch")
        self.assertEqual(entry(rep, "a", "b@" + WRONG)["flags"], ["cycle"])

    def test_report_order_is_canonical(self):
        cons = [c("z", (), "[[a]]", [("refines", "a")]), c("a", ["m"], "[[z]] [[q]]"), c("a")]
        one = resolve(Unit(cons)).to_dict()
        two = resolve(Unit(list(reversed(cons)))).to_dict()
        self.assertEqual(one, two)
        self.assertEqual([(e["from"], e["field"]) for e in one["entries"]],
                         [("m/a", "/definition"), ("m/a", "/definition"),
                          ("z", "/relations/0/target"), ("z", "/definition")])

    def test_every_class_reason_and_flag_is_named(self):
        self.assertEqual(set(BLOCKING), set(CLASSES) - {"resolved"})
        self.assertEqual(FLAGS, ("shadowed", "cycle"))
        self.assertIn("malformed", REASONS)

    def test_unit_errors(self):
        with self.assertRaises(ValueError):
            Unit([c("x", ["a"]), c("x", ["a"])])
        for exports in (["nope"], ["pkg:x"], ["x@" + WRONG], ["Bad Id"]):
            with self.subTest(exports):
                with self.assertRaises(ValueError):
                    Unit([c("x")], exports=exports)

    def test_hints(self):
        rep = resolve(Unit([c("x", (), "[[p:y]] [[a/q]] [[dup]]"), c("dup", ["a"]), c("dup", ["b"])],
                           imports={"p": Unit([c("y")], exports=[])}))
        self.assertEqual([e.hint() for e in rep.entries],
                         ["package `p` does not export `y`", "`a/q` is not defined",
                          "defined at `a`, `b`; write one of `[[a/dup]]`, `[[b/dup]]`"])


def Unit_hint(unit: Unit, source: str, target: str) -> str:
    return next(e.hint() for e in resolve(unit).entries if e.source == source and e.target == target)


# ============================================================================ Tarjan
def brute_scc(nodes: list[str], edges: dict[str, list[str]]) -> list[list[str]]:
    reach = {}
    for v in nodes:
        seen, todo = {v}, [v]
        while todo:
            for w in edges.get(todo.pop(), []):
                if w not in seen:
                    seen.add(w)
                    todo.append(w)
        reach[v] = seen
    comps = {frozenset(w for w in nodes if w in reach[v] and v in reach[w]) for v in nodes}
    return sorted(sorted(x) for x in comps)


class TarjanTests(unittest.TestCase):
    def test_matches_brute_force_on_random_graphs(self):
        rng = random.Random(26)
        for trial in range(400):
            n = rng.randint(1, 12)
            nodes = [f"n{i}" for i in range(n)]
            edges: dict[str, list[str]] = {}
            for _ in range(rng.randint(0, 3 * n)):
                edges.setdefault(rng.choice(nodes), []).append(rng.choice(nodes))
            with self.subTest(trial):
                self.assertEqual(sorted(strongly_connected(nodes, edges)), brute_scc(nodes, edges))

    def test_no_recursion_limit(self):
        nodes = [f"n{i:05d}" for i in range(20000)]
        edges = {nodes[i]: [nodes[(i + 1) % len(nodes)]] for i in range(len(nodes))}
        self.assertEqual(strongly_connected(nodes, edges), [nodes])


# ============================================================================ generator
SECTIONS = ("s0", "s1", "s2")
IDS = ("c0", "c1", "c2", "c3", "c4")
OTHER_TYPES = ("part_of", "refines", "related_to", "example_of")


def generate(seed: int) -> dict[str, Any]:
    """A random workspace with sections, shadowing, ``depends_on`` cycles, imports and pins.

    A concept only pins concepts built before it, so every correct pin is well defined. Cycles
    still form through unpinned references to later concepts."""
    rng = random.Random(seed)

    def path(lo: int = 0, hi: int = 2) -> list[str]:
        return [rng.choice(SECTIONS) for _ in range(rng.randint(lo, hi))]

    packages: dict[str, dict[str, Any]] = {}
    for name in ("p0", "p1")[:rng.randint(0, 2)]:
        cons, keys = [], set()
        for _ in range(rng.randint(1, 4)):
            key = (tuple(path(0, 1)), rng.choice(IDS))
            if key not in keys:
                keys.add(key)
                cons.append(c(key[1], key[0], f"{name} {rng.random():.3f}"))
        quals = sorted(qualified((tuple(x["scope"]), x["id"])) for x in cons)
        packages[name] = {"concepts": cons, "exports": [q for q in quals if rng.random() < 0.6]}
    imported = [n for n in packages if rng.random() < 0.8]
    finals: list[tuple[str, dict[str, Any]]] = []   # (package or "", concept) usable for pins
    for name in imported:
        finals += [(name, x) for x in packages[name]["concepts"]]

    def target() -> str:
        roll = rng.random()
        if finals and roll < 0.3:                    # aimed at a finished concept, often pinned
            pkg, f = rng.choice(finals)
            form = rng.random()
            body = (f"{pkg}:" if pkg else "") + "".join(s + "/" for s in f["scope"]) + f["id"] \
                if pkg or form < 0.4 else f["id"]
            if rng.random() < 0.7:
                good, roll = concept_digest(f), rng.random()
                return body + "@" + (good if roll < 0.6 else near_miss(good) if roll < 0.8 else WRONG)
            return body
        if roll < 0.6:
            return rng.choice(IDS + ("zz",))
        if roll < 0.75:
            return "/".join(path(1, 2)) + "/" + rng.choice(IDS)
        if roll < 0.92:
            pkg = rng.choice(("p0", "p1", "p9"))
            return pkg + ":" + "".join(s + "/" for s in path(0, 1)) + rng.choice(IDS)
        return rng.choice(("Bad Id", "UPPER", "a//b", "x@sha256:abc"))

    cons, keys = [], set()
    for _ in range(rng.randint(3, 10)):
        key = (tuple(path()), rng.choice(IDS))
        if key in keys:
            continue
        keys.add(key)
        rels = [(("depends_on" if rng.random() < 0.55 else rng.choice(OTHER_TYPES)), target())
                for _ in range(rng.randint(0, 4))]
        words = []
        for _ in range(rng.randint(0, 3)):
            t, roll = target(), rng.random()
            words.append(f"`[[{t}]]`" if roll < 0.15 else "[[Not A Ref]]" if roll < 0.25 else f"[[{t}]]")
        con = c(key[1], key[0], " and ".join(words) or "plain", rels,
                aliases=[f"alias {rng.randint(0, 9)}"] if rng.random() < 0.3 else [])
        cons.append(con)
        finals.append(("", con))
    rng.shuffle(cons)
    return {"concepts": cons, "packages": packages, "imports": imported}


def build(data: dict[str, Any]) -> Unit:
    imports = {n: Unit(data["packages"][n]["concepts"], exports=data["packages"][n]["exports"], name=n)
               for n in data["imports"]}
    return Unit(data["concepts"], imports=imports)


def oracle(data: dict[str, Any]) -> dict[str, Any]:
    """§4.2 read independently: brute force over every definition, SCCs by reachability."""
    defs = [(tuple(x["scope"]), x["id"], x) for x in data["concepts"]]
    pkgs = {n: data["packages"][n] for n in data["imports"]}

    def q(scope: tuple[str, ...], ident: str) -> str:
        return "/".join(scope + (ident,))

    def classify(raw: str, here: tuple[str, ...]) -> dict[str, Any]:
        t = parse_target(raw)
        if t is None:
            return {"class": "unresolved", "reason": "malformed"}
        found = None
        out: dict[str, Any] = {}
        if t.package:
            if t.package not in pkgs:
                return {"class": "unresolved", "reason": "not_imported"}
            if q(t.section, t.id) not in pkgs[t.package]["exports"]:
                return {"class": "unresolved", "reason": "not_exported"}
            found = next(x for x in pkgs[t.package]["concepts"]
                         if tuple(x["scope"]) == t.section and x["id"] == t.id)
            out["resolved_to"] = t.package + ":" + q(t.section, t.id)
        elif t.section:
            hits = [x for s, i, x in defs if s == t.section and i == t.id]
            if not hits:
                return {"class": "unresolved", "reason": "not_defined"}
            found, out["resolved_to"] = hits[0], q(t.section, t.id)
        else:
            same = [(s, x) for s, i, x in defs if i == t.id]
            visible = [(s, x) for s, x in same if here[:len(s)] == s]
            if not visible:
                cands = sorted(q(s, t.id) for s, _ in same)
                if len(cands) >= 2:
                    return {"class": "ambiguous", "candidates": cands}
                if cands:
                    return {"class": "unresolved", "reason": "not_visible", "candidates": cands}
                return {"class": "unresolved", "reason": "not_defined"}
            s, found = max(visible, key=lambda sx: len(sx[0]))
            out["resolved_to"] = q(s, t.id)
            out["shadowed"] = len(visible) > 1
        out["class"] = "resolved"
        if t.digest and concept_digest(found) != t.digest:
            out["class"], out["digest"] = "hash_mismatch", concept_digest(found)
        return out

    # The generator writes masked references only as `[[...]]` code spans, and joins words with
    # " and ", so a bracket pair not touching a backtick is exactly the unmasked text.
    rows, lints = [], []
    for s, i, x in sorted(defs, key=lambda d: q(d[0], d[1])):
        src = q(s, i)
        for k, rel in enumerate(x["relations"]):
            rows.append((src, f"/relations/{k}/target", rel["type"], rel["target"]))
        for m in re.finditer(r"(?<!`)\[\[([^\[\]`\n]{1,200})\]\](?!`)", x["definition"]):
            if parse_target(m.group(1)) is not None:
                rows.append((src, "/definition", "text", m.group(1)))
            else:
                lints.append({"from": src, "field": "/definition", "raw": m.group(0)})
    results = [(r, classify(r[3], tuple(r[0].split("/")[:-1]))) for r in rows]
    nodes = sorted(q(s, i) for s, i, _ in defs)
    edges: dict[str, list[str]] = {}
    for (src, _f, via, _t), res in results:
        if via == "depends_on" and "resolved_to" in res and ":" not in res["resolved_to"]:
            edges.setdefault(src, []).append(res["resolved_to"])
    cycles = [comp for comp in brute_scc(nodes, edges) if len(comp) > 1]
    member = {m: k for k, comp in enumerate(cycles) for m in comp}
    entries = []
    for (src, f, via, tgt), res in results:
        flags = (["shadowed"] if res.pop("shadowed", False) else [])
        if src in member and member.get(res.get("resolved_to")) == member[src]:
            flags.append("cycle")
        e = {"from": src, "field": f, "via": via, "target": tgt, "class": res["class"], "flags": flags}
        for key in ("reason", "resolved_to", "digest", "candidates"):
            if key in res:
                e[key] = res[key]
        entries.append(e)
    return {"entries": entries, "lints": lints, "cycles": cycles}


class GeneratorTests(unittest.TestCase):
    SEEDS = range(400)

    def test_resolver_matches_the_oracle(self):
        for seed in self.SEEDS:
            data = generate(seed)
            with self.subTest(seed=seed):
                self.assertEqual(resolve(build(data)).to_dict(), oracle(data))

    def test_receiver_gets_the_identical_report(self):
        """Sender resolves its objects; a receiver rebuilds the unit from JSON bytes, with the
        concepts in another order, and resolves again."""
        for seed in self.SEEDS:
            data = generate(seed)
            sender = resolve(build(data)).to_dict()
            wire = json.loads(json.dumps(data, indent=2, ensure_ascii=False))
            random.Random(seed).shuffle(wire["concepts"])
            with self.subTest(seed=seed):
                self.assertEqual(resolve(build(wire)).to_dict(), sender)

    def test_generator_reaches_every_class_reason_and_flag(self):
        seen: Counter = Counter()
        for seed in self.SEEDS:
            rep = resolve(build(generate(seed)))
            for e in rep.entries:
                seen[e.cls] += 1
                seen[e.resolution.reason] += 1
                seen.update(e.flags)
            seen["lints"] += len(rep.lints)
            seen["cycles"] += len(rep.cycles)
        for name in CLASSES + FLAGS + REASONS + ("lints", "cycles"):
            self.assertGreater(seen[name], 0, name)


# ============================================================================ Cycle 1 corpus
_NOTE = re.compile(r"(?:context )?`([^`]+)` (\S+) `([^`]+)`, "
                   r"(?:which is not defined in the workspace|not included \(closure depth 1\))")


def cycle1_packets() -> list[dict[str, Any]]:
    from research.benchmarks.paired_handoff import build_packet
    from tbs.composer import ConceptPacket
    from tests.test_cycle1_packets import BOOTSTRAP, saved_packets

    packets = [ConceptPacket.from_json(BOOTSTRAP.read_text(encoding="utf-8"))]
    packets += [build_packet({"id": p["task"], "intent": p["packet"]["intent"],
                              "concepts": p["packet"]["concepts"]})
                for p in saved_packets() if not p["issues"]]
    return [p.to_dict() for p in packets]


class CycleOneCompatibilityTests(unittest.TestCase):
    """Resolving a Cycle 1 packet's own concepts must find exactly what its 0.1 notes report."""

    @classmethod
    def setUpClass(cls):
        cls.packets = cycle1_packets()

    def test_0_2_digest_reduces_to_the_0_1_hash_on_every_committed_concept(self):
        n = 0
        for p in self.packets:
            for cd in p["concepts"]:
                fields = concept_hash_fields(cd)
                del fields["scope"], fields["aliases"]
                self.assertEqual("sha256:" + hashlib.sha256(canonical_json(fields)).hexdigest()[:16],
                                 cd["hash"], cd["id"])
                n += 1
        self.assertEqual(n, 596)

    def test_unresolved_references_are_exactly_the_0_1_notes(self):
        totals: Counter = Counter()
        for p in self.packets:
            rep = resolve(Unit(p["concepts"]))
            missing = Counter((e.source, e.via, e.target) for e in rep.entries if e.cls != "resolved")
            noted = Counter(m.groups() for m in map(_NOTE.fullmatch, p["notes"]) if m)
            with self.subTest(p["intent"][:60]):
                self.assertEqual(missing, noted)
                self.assertEqual({e.cls for e in rep.entries} - {"resolved", "unresolved"}, set())
                self.assertTrue(all(e.resolution.reason == "not_defined" for e in rep.blocking()))
                self.assertEqual(rep.lints, [])
            totals.update(rep.counts())
            totals["packets"] += 1
            totals["notes"] += len(p["notes"])
            totals["notes_matched"] += sum(noted.values())
        self.assertEqual((totals["packets"], totals["resolved"] + totals["unresolved"]), (56, 288))
        self.assertEqual(totals["notes"], totals["notes_matched"])
        self.assertEqual((totals["ambiguous"], totals["hash_mismatch"], totals["shadowed"]), (0, 0, 0))
        # Measured in session 26 (EXP-0023). 0.1 never reported cycles. Two blind-sender packets
        # hold a two-way depends_on pair each: go-no-go <-> rollback-triggers and
        # paging-ack-timeout <-> paging-routing.
        self.assertEqual((totals["resolved"], totals["unresolved"], totals["cycles"], totals["cycle"]),
                         (287, 1, 2, 4))


if __name__ == "__main__":
    unittest.main()
