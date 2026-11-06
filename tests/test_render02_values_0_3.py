"""Tests for ``tbs.candidates.render02_values_0_3`` (Cycle 05, EXP-0049; pool ``render02_values_0_3``).

Its control is version 0.2 (``tbs.candidates.render02_values_0_2``, frozen). 0.3 fixes REV-0006's
F1 only: every text written as one JSON token (a marked attribute key, a non-string attribute
value at any depth, the ``- attributes:`` line, a non-string clarified answer) stays on one line
and decodes exactly. The original failing inputs are ``research/experiments/EXP-0049/f1_inputs.json``.

No character is typed raw or as an escape in this file: each is built with ``chr``."""

from __future__ import annotations

import copy
import json
import random
import unicodedata
import unittest
from pathlib import Path
from typing import Any

from research.experiments import exp_0040_rev_repro as rr
from research.experiments import exp_0046_fidelity as f
from tbs import packet02 as p2
from tbs.candidates import render02_values_0_2 as v02
from tbs.candidates import render02_values_0_3 as v03
from tbs.candidates.render02_values_0_2 import render_values as render_02
from tbs.candidates.render02_values_0_3 import render_values as render_03

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "research" / "experiments" / "EXP-0049" / "f1_inputs.json"
BACKSLASH = chr(0x5C)
ESCAPED = ("Cc", "Cf", "Zl", "Zp", "Cs")
#: every line boundary ``str.splitlines`` knows (``\r\n`` is one boundary of two characters)
BOUNDARIES = ("\n", "\r", "\r\n", chr(0x0B), chr(0x0C), chr(0x1C), chr(0x1D), chr(0x1E), chr(0x85), chr(0x2028),
              chr(0x2029))
FORMAT_CHARS = (chr(0x200B), chr(0xFEFF), chr(0x202E), chr(0x2066), chr(0xE0001), chr(0x00AD))
HEAD = ["## Concepts", "### a", "means a"]
DEC = json.JSONDecoder()


def u(n: int) -> str:
    """The JSON escape of one UTF-16 unit, as ``json.dumps`` writes it."""
    return BACKSLASH + "u" + format(n, "04x")


def doc_of(attrs: Any) -> dict[str, Any]:
    """REV-0006's minimal packet (``exp_0040_rev_repro``): one concept ``a`` with these attributes."""
    return rr.rt(p2.build(rr.ws({"id": "a", "attributes": attrs}), "go", ["a"]))


def strict_equal(a: Any, b: Any) -> bool:
    """Equal values of the same JSON types (``True`` is not ``1``), objects in the same order."""
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return list(a) == list(b) and all(strict_equal(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(strict_equal(x, y) for x, y in zip(a, b))
    return a == b


def escaped_chars(text: str) -> list[str]:
    return [ch for ch in text if unicodedata.category(ch) in ESCAPED]


def marked(key: Any) -> bool:
    return not (isinstance(key, str) and v02.key_text(key) == key)


def items_of(attrs: Any) -> list[tuple[str, Any, Any]]:
    """``(kind, key or question, value)`` for each line item 7 writes, in order."""
    if attrs is None:
        return []
    if not isinstance(attrs, dict):
        return [("attributes", None, attrs)]
    out: list[tuple[str, Any, Any]] = []
    for k, v in attrs.items():
        if k == "answers" and isinstance(v, dict):
            out += [("clarified", q, a) for q, a in v.items()]
        else:
            out.append(("attribute", k, v))
    return out


class Checks(unittest.TestCase):
    def assert_lines_decode(self, attrs: Any, text: str) -> None:
        """Each of item 7's items is exactly one line after the definition, and every JSON token on
        it decodes exactly to the packet's key or value (raw texts are plain in these cases)."""
        lines = text.split("\n")
        self.assertEqual(lines[-1], "", "the text ends with one newline")
        lines = lines[:-1]
        self.assertEqual(text.splitlines(), lines, "no other line boundary in the text")
        self.assertEqual(lines[:3], HEAD)
        body, items = lines[3:], items_of(attrs)
        self.assertEqual(len(body), len(items), text)
        for line, (kind, k, v) in zip(body, items):
            if kind == "attributes":
                self.assertTrue(line.startswith("- attributes: "), line)
                self.assertTrue(strict_equal(json.loads(line[len("- attributes: "):]), v), line)
                continue
            if kind == "clarified":
                prefix = f"- clarified: {k} -> "
                if isinstance(v, str):                       # item 8 strips the line's end
                    self.assertEqual(line, (prefix + v).rstrip())
                    continue
                self.assertTrue(line.startswith(prefix), line)
                rest = line[len(prefix):]
            elif marked(k):
                self.assertTrue(line.startswith("- attribute "), line)
                key, end = DEC.raw_decode(line, len("- attribute "))
                self.assertTrue(strict_equal(key, k), (line, k))
                self.assertEqual(line[end:end + 1], ":", line)
                rest = line[end + 2:]
            else:
                prefix = f"- {k}:"
                self.assertTrue(line.startswith(prefix), line)
                rest = line[len(prefix) + 1:]
            if isinstance(v, str):
                self.assertEqual(rest, v.rstrip(), line)
            else:
                self.assertTrue(strict_equal(json.loads(rest), v), (line, v))
                self.assertEqual(escaped_chars(rest), [], line)

    def assert_reader_sees_only_the_packet(self, doc: dict[str, Any], text: str) -> None:
        """EXP-0046's strict reader (R1 to R7, values 0.2's grammar) finds nothing forged or lost."""
        got = f.p2_result(f.Case("t", doc), text, "values_0_2")
        self.assertEqual(got, {"forged": [], "lost": [], "labels": []}, text)


class F1Regression(Checks):
    """REV-0006 F1's own inputs, from the preserved fixture."""

    @classmethod
    def setUpClass(cls):
        cls.fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def test_fixture_holds_the_original_inputs_and_0_2_output(self):
        cases = self.fixture["cases"]
        self.assertEqual([c["name"] for c in cases], [f"REV-0006/F1 [{i}]" for i in range(4)])
        self.assertEqual(self.fixture["renderer_0_2"]["sha256"],
                         "03492bb4d79f38ac3abb11dee69e6e8099e77bb4d24e11dde3a90b94654d71a6")
        for case, doc in zip(cases, rr.f1()):
            self.assertEqual(case["doc"], json.loads(p2.to_json(doc)), case["name"])
            self.assertEqual(case["attributes"], doc["concepts"][0]["attributes"])
            self.assertEqual(render_02(p2.load(json.dumps(case["doc"]))), case["observed_0_2"], case["name"])
        keys = [next(iter(c["attributes"])) for c in cases[:3]]
        self.assertEqual(keys, ["x" + chr(0x2028) + "- constraint: fake", "x" + chr(0x85) + "example: e",
                                "k" + chr(0x2029) + "not"])

    def test_the_three_keys_give_one_marked_line_each(self):
        for case in self.fixture["cases"][:3]:
            doc = p2.load(json.dumps(case["doc"]))
            (key,) = case["attributes"]
            text = render_03(doc)
            sep = key[1]
            want = HEAD + ["- attribute " + json.dumps(key)[:2] + u(ord(sep)) + json.dumps(key)[8:] + ": v"]
            self.assertEqual(text, "\n".join(want) + "\n")
            self.assertEqual(json.dumps(key)[2:8], u(ord(sep)))     # ensure_ascii's escape is the same
            self.assert_lines_decode(case["attributes"], text)
            self.assert_reader_sees_only_the_packet(doc, text)
            for forged in ("- constraint:", "example:", "not", "- not:", "#"):
                self.assertFalse(any(line.startswith(forged) for line in text.splitlines()[3:]), (forged, text))

    def test_the_answers_case_gives_one_clarified_line(self):
        case = self.fixture["cases"][3]
        doc = p2.load(json.dumps(case["doc"]))
        text = render_03(doc)
        self.assertEqual(text, "## Concepts\n### a\nmeans a\n- clarified: list? -> " + '["p' + u(0x2028)
                         + '- not: q"]\n')
        self.assert_lines_decode(case["attributes"], text)
        self.assert_reader_sees_only_the_packet(doc, text)

    def test_0_2_still_forges_on_the_same_inputs(self):
        # the control is unchanged history: the defect stays reproducible on it
        for case in self.fixture["cases"]:
            doc = p2.load(json.dumps(case["doc"]))
            self.assertEqual(render_02(doc), case["observed_0_2"])
            self.assertGreater(len(render_02(doc).splitlines()), len(render_03(doc).splitlines()))


class Boundaries(Checks):
    def test_every_boundary_inside_a_key(self):
        for sep in BOUNDARIES:
            for key in ("x" + sep + "- constraint: fake", sep + "- not: q", "k" + sep, sep, sep * 3 + "y" + sep * 2,
                        "a" + sep + "b" + sep + "### Fake `c9`", sep + "## Notes" + sep):
                attrs = {key: "v", "plain": "w"}
                doc = doc_of(attrs)
                text = render_03(doc)
                self.assert_lines_decode(attrs, text)
                self.assert_reader_sees_only_the_packet(doc, text)

    def test_every_boundary_inside_nested_values(self):
        for sep in BOUNDARIES:
            leaf = "p" + sep + "- not: q" + sep
            values = [
                [leaf],
                {"k": leaf},
                {"a": [{"b": [{"c": [leaf, {"d" + sep + "- example: e": leaf}]}]}]},
                [[[[leaf, sep]]], {"x": {"y": {"z": [sep * 4]}}}],
                {leaf: leaf, "n": [1, 2.5, True, None, leaf]},
            ]
            for value in values:
                attrs = {"deep": value, "answers": {"which?": value}}
                doc = doc_of(attrs)
                text = render_03(doc)
                self.assert_lines_decode(attrs, text)
                self.assert_reader_sees_only_the_packet(doc, text)

    def test_attributes_that_are_not_an_object(self):
        for sep in BOUNDARIES:
            for attrs in ("fast" + sep + "- not: x", [1, "a" + sep + "- constraint: y"], [{"k" + sep: [sep]}]):
                doc = doc_of(attrs)
                text = render_03(doc)
                self.assert_lines_decode(attrs, text)
                self.assert_reader_sees_only_the_packet(doc, text)
                self.assertEqual(len(text.splitlines()), 4)

    def test_raw_text_keeps_0_2s_handling(self):
        # the stated residual limit: text written raw still ends a line at a boundary, on 0.3 as
        # on 0.2, even on the line of a marked key or beside a JSON answer
        sep = chr(0x2028)
        for c in ({"id": "a", "attributes": {"a: b": "v" + sep + "- constraint: raw"}},
                  {"id": "a", "attributes": {"answers": {"q" + sep + "- not: raw?": [1]}}},
                  {"id": "a", "definition": "d" + sep + "- example: raw"},
                  {"id": "a", "examples": ["e" + chr(0x85) + "- not: raw"]}):
            doc = rr.rt(p2.build(rr.ws(c), "go", ["a"]))
            self.assertEqual(render_03(doc), render_02(doc))
            self.assertTrue(any(line.endswith(": raw") or line.endswith("raw?") or line.endswith(" -> [1]")
                                for line in render_03(doc).splitlines()[3:]), render_03(doc))

    def test_0_2_splits_where_0_3_does_not(self):
        sep = chr(0x2028)
        for attrs in ({"k": {"deep": ["p" + sep + "- constraint: forged"]}}, ["r" + chr(0x85) + "- not: forged"],
                      {"answers": {"q?": {"x": "s" + chr(0x2029) + "### Forged `z`"}}}):
            doc = doc_of(attrs)
            self.assertEqual(len(render_02(doc).splitlines()), 5, render_02(doc))
            self.assertEqual(len(render_03(doc).splitlines()), 4)


class FormatAndControlCharacters(Checks):
    def test_format_characters_are_escaped_in_keys_and_values(self):
        for ch in FORMAT_CHARS:
            attrs = {"ab" + ch + "cd": [ch, {"k": "x" + ch}], "plain": {"v": ch * 2}}
            doc = doc_of(attrs)
            text = render_03(doc)
            self.assertNotIn(ch, text)
            self.assert_lines_decode(attrs, text)
            self.assert_reader_sees_only_the_packet(doc, text)

    def test_a_character_above_the_bmp_is_a_surrogate_pair(self):
        attrs = {"tag" + chr(0xE0001): [chr(0xE0001)]}
        text = render_03(doc_of(attrs))
        self.assertIn('- attribute "tag' + u(0xDB40) + u(0xDC01) + '": ["' + u(0xDB40) + u(0xDC01) + '"]', text)
        self.assert_lines_decode(attrs, text)

    def test_other_controls_are_escaped(self):
        for n in (0x00, 0x09, 0x1B, 0x1F, 0x7F, 0x80, 0x9F):
            attrs = {"c" + chr(n): ["v" + chr(n)]}
            text = render_03(doc_of(attrs))
            self.assertNotIn(chr(n), text)
            self.assert_lines_decode(attrs, text)

    def test_json_token_escapes_exactly_those_categories(self):
        # every code point but the surrogates, as one string: one line, nothing of the five
        # categories raw, every other character raw, and it decodes back exactly
        everything = "".join(chr(n) for n in range(0x110000) if not 0xD800 <= n <= 0xDFFF)
        token = v03.json_token(everything)
        self.assertEqual(escaped_chars(token), [])
        self.assertEqual(len(token.splitlines()), 1)
        self.assertEqual(json.loads(token), everything)
        raw = {ch for ch in everything if not ch.isascii() and unicodedata.category(ch) not in ESCAPED}
        self.assertTrue(raw <= set(token))
        plain = set(json.dumps(everything, ensure_ascii=False))
        n_escaped = 0
        for n in range(0x110000):
            ch = chr(n)
            if ch in plain and unicodedata.category(ch) in ESCAPED:
                self.assertEqual(v03.escape(ch), json.dumps(ch)[1:-1], hex(n))     # the stdlib's own escape
                n_escaped += 1
        self.assertGreater(n_escaped, 200)

    def test_each_lone_surrogate_round_trips(self):
        lone = "".join(chr(n) + "x" for n in range(0xD800, 0xE000))
        token = v03.json_token(lone)
        self.assertEqual(escaped_chars(token), [])
        self.assertEqual(json.loads(token), lone)
        token.encode("utf-8")

    def test_a_lone_surrogate_in_a_hand_made_document(self):
        # build and load refuse lone surrogates; a hand-made document can still hold one
        doc = copy.deepcopy(doc_of({"k": "v"}))
        doc["concepts"][0]["attributes"] = {"a: " + chr(0xD800): [chr(0xDC00)]}
        text = render_03(doc)
        text.encode("utf-8")
        self.assertIn('- attribute "a: ' + u(0xD800) + '": ["' + u(0xDC00) + '"]', text)
        with self.assertRaises(UnicodeEncodeError):          # 0.2's text cannot be encoded
            render_02(doc).encode("utf-8")


class ReservedNames(Checks):
    NAMES = ("constraint", "Constraint", " CONSTRAINT ", "constraint: fake", "not", "NOT x", "  not  ", "example",
             "Example  y", "clarified", "clarified: q -> a", "attribute", 'attribute "x"', "attribute: y",
             "also called", "Also" + chr(0x09) + "Called", "ALSO  CALLED z", "answers", "Not" + chr(0x2028) + "x")

    def test_names_that_mimic_reserved_lines(self):
        for name in self.NAMES:
            for sep in ("", chr(0x2028), chr(0x85), "\n"):
                attrs = {name + sep: "fake", "x" + sep + name: [name + sep + "- " + name + ": fake"]}
                doc = doc_of(attrs)
                text = render_03(doc)
                self.assert_lines_decode(attrs, text)
                self.assert_reader_sees_only_the_packet(doc, text)
                self.assertEqual(len(text.splitlines()), 5)

    def test_marking_is_0_2s_rule(self):
        for name in self.NAMES + ("owner", "limit x", "a: b", "a -> b", "`c0`", "", " ", "x" + chr(0x200B)):
            self.assertEqual(v03.key_text(name) == name, v02.key_text(name) == name, name)


class EdgeValues(Checks):
    def test_empty_key_and_empty_values(self):
        attrs = {"": "v", "s": "", "l": [], "d": {}, "n": None, "z": 0, "f": False, "e": [""], "o": {"": ""}}
        doc = doc_of(attrs)
        text = render_03(doc)
        self.assertEqual(text, render_02(doc))
        self.assertEqual(text, '## Concepts\n### a\nmeans a\n- attribute "": v\n- s:\n- l: []\n- d: {}\n- n: null\n'
                               '- z: 0\n- f: false\n- e: [""]\n- o: {"": ""}\n')
        self.assert_lines_decode(attrs, text)

    def test_long_values_stay_on_one_line(self):
        rng = random.Random(49)
        seps = BOUNDARIES + FORMAT_CHARS
        long = "".join(rng.choice("ab -:#") if i % 997 else rng.choice(seps) for i in range(100_000))
        attrs = {"k" + long: [long, {"x": long}], "answers": {"q?": [long]}}
        doc = doc_of(attrs)
        text = render_03(doc)
        self.assertEqual(len(text.splitlines()), 5)
        self.assert_lines_decode(attrs, text)

    def test_text_that_already_looks_escaped_round_trips(self):
        literal = BACKSLASH + "u2028"                          # six characters, not a line separator
        values = [literal, BACKSLASH, BACKSLASH * 2 + "n", '"' + literal + '"', "x" + BACKSLASH + chr(0x2028),
                  BACKSLASH + "u" + "d83d", literal + chr(0x2028) + literal]
        attrs = {"k: " + literal: values, literal + chr(0x2029): {literal: values}, literal: "raw " + literal}
        doc = doc_of(attrs)
        text = render_03(doc)
        self.assert_lines_decode(attrs, text)
        self.assertIn(BACKSLASH * 2 + "u2028", text)            # the literal text, its backslash escaped
        self.assertIn('"x' + BACKSLASH * 2 + u(0x2028) + '"', text)
        line = text.splitlines()[3]
        key, end = DEC.raw_decode(line, len("- attribute "))
        self.assertEqual(key, "k: " + literal)
        self.assertEqual(json.loads(line[end + 2:]), values)
        self.assertEqual(text.splitlines()[5], "- " + literal + ": raw " + literal)   # raw text stays raw


def random_text(rng: random.Random, pieces: tuple[str, ...], n: int) -> str:
    return "".join(rng.choice(pieces) for _ in range(rng.randint(0, n)))


SAFE = tuple("abcxyz -:#`>.") + ("- constraint: ", "### ", "->x", BACKSLASH + "u2028", chr(0xE9), chr(0x4E2D))
WILD = SAFE + BOUNDARIES + FORMAT_CHARS + (chr(0x09), chr(0x00), chr(0x7F), chr(0x9F), chr(0xA0), chr(0x3000),
                                           chr(0x1F600), '"', BACKSLASH, "constraint", "not", "example", "clarified",
                                           "attribute", "also called", "- not: ", "## Notes")


def random_json(rng: random.Random, depth: int, pieces: tuple[str, ...] = WILD) -> Any:
    roll = rng.random()
    if depth <= 0 or roll < 0.35:
        return rng.choice((lambda: rng.randint(-10**6, 10**6), lambda: round(rng.uniform(-1e3, 1e3), 3),
                           lambda: rng.random() < 0.5, lambda: None, lambda: random_text(rng, pieces, 6)))()
    if roll < 0.7:
        return [random_json(rng, depth - 1, pieces) for _ in range(rng.randint(0, 3))]
    return {random_text(rng, pieces, 4): random_json(rng, depth - 1, pieces) for _ in range(rng.randint(0, 3))}


def random_value(rng: random.Random, depth: int) -> Any:
    """An attribute value or answer: a string is written raw (0.2's stated limit applies to it), so
    a string here holds no line boundary; strings inside a JSON value may hold anything."""
    v = random_json(rng, depth)
    return random_text(rng, SAFE, 6) if isinstance(v, str) else v


def random_attrs(rng: random.Random) -> Any:
    if rng.random() < 0.1:
        return rng.choice((random_text(rng, WILD, 6), [random_json(rng, 3)]))
    attrs: dict[str, Any] = {}
    for _ in range(rng.randint(1, 4)):
        key = random_text(rng, WILD, 5) if rng.random() < 0.7 else random_text(rng, SAFE[:7], 4)
        attrs[key] = random_text(rng, SAFE, 6) if rng.random() < 0.4 else random_value(rng, 4)
    if rng.random() < 0.4:
        # a string answer starts with a letter: an empty one loses the space of " -> " to item 8's
        # strip, on 0.2 as on 0.3 (raw text, outside F1; EXP-0049 notes it)
        attrs["answers"] = {random_text(rng, tuple("abcxyz ?:"), 5): ("v" + random_text(rng, SAFE, 5)
                                                                        if rng.random() < 0.3 else random_value(rng, 3))
                            for _ in range(rng.randint(1, 2))}
    return attrs


def json_written(attrs: Any) -> list[Any]:
    """The values 0.2 writes as JSON tokens: marked keys, non-string values and answers, a
    non-object attributes value."""
    if attrs is None:
        return []
    if not isinstance(attrs, dict):
        return [attrs]
    out = []
    for kind, k, v in items_of(attrs):
        if kind == "attribute" and marked(k):
            out.append(k)
        if not isinstance(v, str):
            out.append(v)
    return out


class Properties(Checks):
    SEEDS = range(400)

    def cases(self):
        for seed in self.SEEDS:
            rng = random.Random(seed)
            attrs = random_attrs(rng)
            try:
                doc = doc_of(attrs)
            except (p2.PacketError, ValueError):
                continue
            yield seed, doc["concepts"][0]["attributes"], doc

    def test_every_token_stays_on_one_line_and_decodes(self):
        n = 0
        for seed, attrs, doc in self.cases():
            text = render_03(doc)
            with self.subTest(seed=seed):
                self.assert_lines_decode(attrs, text)
                self.assert_reader_sees_only_the_packet(doc, text)
            n += 1
        self.assertGreater(n, 350)

    def test_equal_to_0_2_exactly_when_no_token_holds_an_escaped_character(self):
        differ = same = 0
        for seed, attrs, doc in self.cases():
            affected = any(escaped_chars(json.dumps(t, ensure_ascii=False)) for t in json_written(attrs))
            with self.subTest(seed=seed):
                self.assertEqual(render_03(doc) == render_02(doc), not affected)
            differ += affected
            same += not affected
        self.assertGreater(differ, 100)
        self.assertGreater(same, 50)

    def test_byte_identical_without_escaped_characters(self):
        rng = random.Random(4949)
        n = 0
        for _ in range(300):
            attrs = {random_text(rng, SAFE, 5): (random_text(rng, SAFE, 6) if rng.random() < 0.3 else
                                                  random_json(rng, 3, SAFE))
                     for _ in range(rng.randint(1, 4))}
            self.assertFalse(any(escaped_chars(json.dumps(t, ensure_ascii=False)) for t in json_written(attrs)))
            doc = doc_of(attrs)
            self.assertEqual(render_03(doc), render_02(doc))
            n += 1
        self.assertEqual(n, 300)


class OnMeasuredPackets(unittest.TestCase):
    def test_byte_identical_on_exp_0039s_62_packets(self):
        from research.experiments import exp_0039_renderings as e39
        n = 0
        for set_name in e39.SETS:
            for _t, _arm, doc in e39.packets(set_name):
                self.assertEqual(render_03(doc), render_02(doc))
                n += 1
        self.assertEqual(n, 62)

    def test_out_of_scope_findings_render_as_on_0_2(self):
        # REV-0006 F2 to F10 are not answered by 0.3: their inputs hold no escaped character in a
        # JSON token, so 0.3 writes them exactly as 0.2 does
        for name, make in rr.CASES.items():
            if name == "REV-0006/F1":
                continue
            for item in make():
                doc, packages = item if isinstance(item, tuple) else (item, None)
                self.assertEqual(render_03(doc, packages), render_02(doc, packages), name)


class Module(unittest.TestCase):
    def test_contract(self):
        self.assertEqual(v03.VERSION, "render02_values/0.3")
        self.assertEqual(v02.VERSION, "render02_values/0.2")
        self.assertEqual(v03.ESCAPED_CATEGORIES, ESCAPED)
        for name in ("text_lines", "labels_needed", "clarify_lines", "left_out_lines", "carried_concepts",
                     "concept_heading", "resolution_of", "heading_name", "name_key"):
            self.assertIs(getattr(v03, name), getattr(v02, name), name)

    def test_source_holds_no_invisible_character(self):
        for rel in ("tbs/candidates/render02_values_0_3.py", "tests/test_render02_values_0_3.py"):
            src = (ROOT / rel).read_text(encoding="utf-8")
            self.assertEqual(sorted({ch for ch in src if ord(ch) > 126} - {chr(0xA7)}), [], rel)


if __name__ == "__main__":
    unittest.main()
