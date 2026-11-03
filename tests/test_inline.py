"""Recursive inlining (spec section 6): depth, cycles, unresolved and masked references, cost."""

from __future__ import annotations

import random
import unittest

from tbs.inline import inline_concept_field, inline_text
from tbs.resolver import Unit


def unit(*concepts: dict, **kw) -> Unit:
    return Unit([{"name": c["id"].upper(), **c} for c in concepts], **kw)


class Inline(unittest.TestCase):
    def setUp(self):
        self.u = unit({"id": "a", "definition": "A uses [[b]]."},
                      {"id": "b", "definition": "B uses [[c]] and [[a]]."},
                      {"id": "c", "definition": "C is plain."})

    def test_depth(self):
        text = "See [[a]]."
        self.assertEqual(inline_text(self.u, text, depth=0), text)
        self.assertEqual(inline_text(self.u, text, depth=1), "See A [= A uses [[b]].].")
        self.assertEqual(inline_text(self.u, text, depth=2), "See A [= A uses B [= B uses [[c]] and [[a]].].].")
        self.assertEqual(inline_text(self.u, text, depth=3),
                         "See A [= A uses B [= B uses C [= C is plain.] and [[a]].].].")

    def test_cycles_terminate(self):
        for k in range(0, 12):
            out = inline_text(self.u, "[[a]]", depth=k)
            self.assertLessEqual(out.count("A [="), 1)          # a is never inlined inside itself
        out, added = inline_concept_field(self.u, ((), "a"), "Self: [[a]], other: [[b]].", depth=5)
        self.assertTrue(out.startswith("Self: [[a]], other: B [= "))
        self.assertEqual(added, len(out) - len("Self: [[a]], other: [[b]]."))

    def test_unresolved_and_masked_references_stay(self):
        text = "[[ghost]] and `[[a]]` and https://x.example/[[a]] and [[a]]"
        out = inline_text(self.u, text, depth=1)
        self.assertTrue(out.startswith("[[ghost]] and `[[a]]` and https://x.example/[[a]] and A [= "))

    def test_scope_and_packages(self):
        pkg = Unit([{"id": "rule", "name": "Rule", "definition": "Keep 90 days."}], exports=["rule"], name="std")
        u = Unit([{"id": "x", "name": "X", "scope": ["s"], "definition": "Scoped."},
                  {"id": "y", "name": "Y", "scope": ["s"], "definition": "Uses [[x]] and [[std:rule]]."}],
                 imports={"std": pkg})
        out, _ = inline_concept_field(u, (("s",), "y"), u.concepts[(("s",), "y")]["definition"], depth=1)
        self.assertEqual(out, "Uses X [= Scoped.] and Rule [= Keep 90 days.].")
        self.assertEqual(inline_text(u, "[[x]]", scope=(), depth=1), "[[x]]")   # not visible from the root

    def test_random_graphs_terminate_within_bounds(self):
        rng = random.Random(6)
        for _ in range(200):
            n = rng.randrange(1, 6)
            ids = [f"k{i}" for i in range(n)]
            u = unit(*[{"id": i, "definition": " ".join(f"[[{rng.choice(ids)}]]"
                                                         for _ in range(rng.randrange(0, 3)))} for i in ids])
            k = rng.randrange(0, 5)
            out = inline_text(u, "[[k0]]", depth=k)
            self.assertLessEqual(out.count("[="), sum(2 ** d for d in range(k + 1)) ** 2)


if __name__ == "__main__":
    unittest.main()
