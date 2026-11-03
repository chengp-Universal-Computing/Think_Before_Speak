"""Mention linker v1 (spec section 3.4): shared cases, the spec's word lists, and invariants."""

from __future__ import annotations

import json
import random
import re
import time
import unittest
from pathlib import Path

from tbs import linker
from tbs.linker import (AMBIGUOUS, LINKED, UNRESOLVED, is_word_char, link, primaries, questions,
                        tokens_equal, tokenize)

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "docs/protocol/conformance/linker-0.2.json"
SPEC = ROOT / "docs/protocol/tbs-0.2.md"


def _section_34() -> str:
    text = SPEC.read_text(encoding="utf-8")
    start = text.index("### 3.4 Mention linking")
    return text[start:text.index("## 4. Scope and resolution")]


def _listed(section: str, label: str) -> set[str]:
    """The comma-separated words after ``label`` in the spec, up to the next ``.`` or ``;``."""
    body = section[section.index(label) + len(label):]
    body = re.sub(r"\s+", " ", re.split(r"[.;]", body, maxsplit=1)[0])
    return {w.strip() for w in body.split(",") if w.strip()}


def _backticked(section: str, label: str) -> set[str]:
    """The backticked words after ``label`` in the spec, up to the next full stop."""
    body = section[section.index(label) + len(label):]
    return set(re.findall(r"`([^`]+)`", body[:body.index(".")]))


class SharedCases(unittest.TestCase):
    def test_every_case(self):
        data = json.loads(CASES.read_text(encoding="utf-8"))
        self.assertEqual(data["schema"], "tbs.conformance.linker/0.2")
        self.assertGreaterEqual(len(data["cases"]), 25)
        for case in data["cases"]:
            with self.subTest(case["name"]):
                got = [e.to_dict() for e in link(case["text"], case["concepts"])]
                self.assertEqual(got, case["expect"])

    def test_cases_cover_every_kind(self):
        data = json.loads(CASES.read_text(encoding="utf-8"))
        kinds = {e["kind"] for c in data["cases"] for e in c["expect"]}
        self.assertEqual(kinds, {LINKED, AMBIGUOUS, UNRESOLVED})


class SpecStatesTheCodesWords(unittest.TestCase):
    """The spec is the source of truth: its word lists must be exactly the code's."""

    def test_stop_words(self):
        self.assertEqual(_listed(_section_34(), "**Stop words:**"), set(linker.STOP_WORDS))

    def test_anchor_words(self):
        self.assertEqual(_listed(_section_34(), "is an anchor word:"), set(linker.ANCHOR_WORDS))

    def test_determiners(self):
        found = _backticked(_section_34(), "whose lowercase form is a determiner:")
        self.assertEqual(found, set(linker.DETERMINERS))

    def test_version(self):
        self.assertEqual(linker.VERSION, "linker-v1")


class Properties(unittest.TestCase):
    """Seeded random texts and workspaces: invariants of rules 6 to 8."""

    VOCAB = ["the", "our", "Priya's", "retention", "rule", "rules", "from", "March", "review", "we",
             "agreed", "latest", "cap", "caps", "policy", "policies", "-", ",", ".", "that", "you",
             "storage", "tier", "Let's", "`code`", "[[x]]", "new", "budget", "\n"]

    def test_invariants(self):
        rng = random.Random(327)
        words = [w for w in self.VOCAB if w not in ("-", ",", ".", "\n", "`code`", "[[x]]")]
        for _ in range(400):
            text = " ".join(rng.choice(self.VOCAB) for _ in range(rng.randrange(0, 40)))
            concepts = [{"scope": [rng.choice(["", "a"])] if rng.random() < 0.2 else [],
                         "id": f"c{i}", "name": " ".join(rng.sample(words, rng.randrange(1, 3))),
                         "aliases": [rng.choice(words)] if rng.random() < 0.3 else []}
                        for i in range(rng.randrange(0, 6))]
            for c in concepts:
                c["scope"] = [s for s in c["scope"] if s]
            entries = link(text, concepts)
            self.assertEqual([e.to_dict() for e in entries], [e.to_dict() for e in link(text, concepts)])
            spans = [(e.start, e.end) for e in entries]
            self.assertEqual(spans, sorted(spans))
            for (s1, e1), (s2, e2) in zip(spans, spans[1:]):
                self.assertLessEqual(e1, s2, text)              # no two entries overlap
            for e in entries:
                self.assertEqual(text[e.start:e.end], e.text)
                if e.kind == UNRESOLVED:
                    first = tokenize(e.text)[0]
                    self.assertTrue(first.lower in linker.DETERMINERS or first.possessive, e.text)
                    self.assertEqual(e.candidates, ())
                else:
                    self.assertTrue(e.candidates)
                    self.assertEqual(e.kind == LINKED, len(e.candidates) == 1)
                    words_in = [t.text for t in tokenize(e.text)]
                    for key in e.candidates:
                        c = next(c for c in concepts if (tuple(c["scope"]), c["id"]) == key)
                        self.assertIn(len(words_in), [len(l) for l in linker.labels_of(c)])
                        self.assertTrue(any(len(l) == len(words_in) and all(
                            tokens_equal(a, b) for a, b in zip(l, words_in)) for l in linker.labels_of(c)))
            self.assertEqual(link("`" + text.replace("`", "") + "`", concepts) if "\n" not in text else [], [])


class Frozen(unittest.TestCase):
    """EXP-0024 registered linker v1 by hash before any of its tasks existed."""

    V1_SHA256 = "6a908ca13fc337e4448c5e0b51a0739fad0f68fd6038994aef4fd9e66e4e7f2d"

    def test_v1_is_unchanged(self):
        import hashlib
        got = hashlib.sha256((ROOT / "tbs/linker.py").read_bytes()).hexdigest()
        self.assertEqual(got, self.V1_SHA256,
                         "linker v1 is frozen for EXP-0024: put a changed linker in a new module "
                         "and keep v1 as the control (research/experiments/EXP-0024-*.md)")


class Rules(unittest.TestCase):
    def test_word_characters(self):
        word = ["a", "Z", "0", "9", "À", "ÿ", "῿", "Ⰰ", "぀", "\U0001f600"]
        not_word = [" ", "-", "_", "'", " ", "¿", "×", "÷", " ", "–",
                    "’", "⯿", "　", "〿"]
        for ch in word:
            self.assertTrue(is_word_char(ch), hex(ord(ch)))
        for ch in not_word:
            self.assertFalse(is_word_char(ch), hex(ord(ch)))

    def test_token_equality(self):
        # The rule compares forms, not words: "rules" followed by "s" equals "ruless".
        equal = [("rule", "Rules"), ("policy", "policies"), ("cache", "caches"), ("bus", "buses"),
                 ("status", "statuses"), ("SLA", "slas"), ("class", "classes"), ("rules", "ruless")]
        unequal = [("bu", "bus"), ("as", "ases"), ("analysis", "analyses"), ("index", "indices"),
                   ("café", "CAFÉ"), ("rule", "ruler"), ("rule", "ruless")]
        for a, b in equal:
            self.assertTrue(tokens_equal(a, b) and tokens_equal(b, a), (a, b))
        for a, b in unequal:
            self.assertFalse(tokens_equal(a, b) or tokens_equal(b, a), (a, b))

    def test_possessive_ending(self):
        toks = tokenize("Denise's and Ravi’s, but Denise'sx")
        self.assertEqual([(t.text, t.possessive) for t in toks],
                         [("Denise", True), ("and", False), ("Ravi", True), ("but", False),
                          ("Denise", False), ("sx", False)])

    def test_primaries_and_questions(self):
        concepts = [{"id": "retention-rule", "name": "Retention rule"},
                    {"id": "storage-tier", "name": "Storage tier"}]
        entries = link("Apply the storage tier and the retention rule, then the storage tier "
                       "again, per the cap Denise gave us.", concepts)
        self.assertEqual(primaries(entries), [((), "storage-tier"), ((), "retention-rule")])
        self.assertEqual([e.text for e in questions(entries)], ["the cap Denise gave"])

    def test_concept_order_does_not_matter(self):
        concepts = [{"scope": [s], "id": f"c{i}", "name": n, "aliases": [a]}
                    for i, (s, n, a) in enumerate([("a", "grace period", "trial window"),
                                                   ("b", "grace period", "billing hold"),
                                                   ("a", "trial window", "grace"),
                                                   ("c", "rate cap", "request ceiling")])]
        text = "Keep the grace period, the trial window and our request ceilings from the March review."
        want = [e.to_dict() for e in link(text, concepts)]
        rng = random.Random(27)
        for _ in range(20):
            rng.shuffle(concepts)
            self.assertEqual([e.to_dict() for e in link(text, concepts)], want)

    def test_concept_objects_work(self):
        from tbs.concept import Concept
        entries = link("Apply the retention rules.", [Concept(id="retention-rule", name="Retention rule")])
        self.assertEqual([e.to_dict() for e in entries],
                         [{"kind": LINKED, "text": "retention rules", "candidates": [[[], "retention-rule"]]}])

    def test_time_bound(self):
        rng = random.Random(3)
        vocab = ["the", "retention", "rule", "from", "our", "March", "review", "cap", "we", "agreed",
                 "budget", "error", "Denise's", "tier", "storage", "latest", "-", "and", "."]
        text = " ".join(rng.choice(vocab) for _ in range(20000))
        concepts = [{"id": f"c{i}", "name": f"{rng.choice(vocab[1:12])} {rng.choice(vocab[1:12])}",
                     "aliases": [rng.choice(vocab[1:12])]} for i in range(30)]
        t0 = time.monotonic()
        entries = link(text, concepts)
        self.assertLess(time.monotonic() - t0, 20.0)
        self.assertTrue(entries)


if __name__ == "__main__":
    unittest.main()
