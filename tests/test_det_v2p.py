"""det_v2p, the portable port of det_v2 that the extension's offline checker runs (EXP-0026)."""

from __future__ import annotations

import ast
import os
import random
import re
import subprocess
import unicodedata
import unittest
from pathlib import Path

from research.experiments import exp_0026_det_v2p_parity as exp
from tbs.candidates import elicitation_det_v2 as v2
from tbs.candidates import elicitation_det_v2p as v2p
from tbs.elicitation import split_sentences

ROOT = Path(__file__).resolve().parent.parent
PORT = ROOT / "tbs" / "candidates" / "elicitation_det_v2p.py"
JS = ROOT / "extension" / "det_v2p.js"


def _strings(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for k, v in x.items():
            yield k
            yield from _strings(v)
    elif isinstance(x, (list, tuple)):
        for v in x:
            yield from _strings(v)


class ParityWithControl(unittest.TestCase):
    def assert_equal_on(self, texts):
        for name, text in texts:
            with self.subTest(case=name):
                self.assertEqual(exp.result(v2p, text), exp.result(v2, text))

    def test_benchmark_texts_and_shared_cases(self):
        self.assert_equal_on(exp.load_texts() + [(f"case:{i}", t) for i, t in enumerate(exp.CASES)])

    def test_random_and_structured_texts(self):
        rng = random.Random(7)
        self.assert_equal_on([(f"r{i}", exp.random_text(rng)) for i in range(300)]
                             + [(f"s{i}", exp.structured_text(rng)) for i in range(300)])

    def test_non_ascii_ambiguities_match(self):
        for text in exp.NON_ASCII:
            with self.subTest(text=text):
                self.assertEqual(exp.result(v2p, text)["ambiguities"], exp.result(v2, text)["ambiguities"])

    def test_split_sentences_matches(self):
        for _, text in exp.load_texts():
            self.assertEqual(v2p.split_sentences(text), split_sentences(text))

    def test_defined_terms_are_skipped(self):
        text = "Ask the QBR team."
        self.assertEqual([a.span for a in v2p.elicit(text).ambiguities], ["QBR"])
        self.assertEqual(v2p.elicit(text, {"qbr"}).ambiguities, [])
        self.assertEqual(exp.result(v2p, text), exp.result(v2, text))


class Portability(unittest.TestCase):
    def test_port_uses_no_regular_expressions(self):
        tree = ast.parse(PORT.read_text(encoding="utf-8"))
        imported = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
        imported |= {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module}
        self.assertNotIn("re", imported)
        self.assertNotIn("regex", imported)

    def test_rule_literals_are_ascii(self):
        rules = dict(v2p.RULES)
        rules.pop("other_space")
        for s in _strings(rules):
            self.assertTrue(s.isascii(), s)

    def test_other_space_is_every_other_python_space(self):
        expected = "".join(chr(c) for c in range(0x80, 0x110000) if chr(c).isspace())
        self.assertEqual(v2p.OTHER_SPACE, "\x1c\x1d\x1e\x1f" + expected)
        self.assertEqual(set(v2p.WS + "\x1c\x1d\x1e\x1f"),
                         {chr(c) for c in range(0x80) if chr(c).isspace()})

    @unittest.skipUnless(unicodedata.unidata_version == v2p.UNICODE["unicode_version"],
                         "this Python's Unicode version differs from the frozen tables")
    def test_unicode_tables_equal_this_pythons_tests(self):
        self.assertEqual(v2p.unicode_tables(), v2p.UNICODE)

    def test_unicode_ranges_decode_to_the_tests(self):
        tests = {"alnum": str.isalnum, "alpha": str.isalpha, "upper": str.isupper, "decimal": str.isdecimal}
        same_version = unicodedata.unidata_version == v2p.UNICODE["unicode_version"]
        for name, test in tests.items():
            ranges = v2p._RANGES[name]
            self.assertEqual(ranges, sorted(ranges))
            self.assertTrue(all(a <= b < c for (a, b), (c, _) in zip(ranges, ranges[1:])), name)
            if same_version:
                for cp in list(range(0x80, 0x3000)) + list(range(0x3000, 0x110000, 97)):
                    self.assertEqual(v2p._in_ranges(ranges, cp), test(chr(cp)), f"{name} U+{cp:04X}")

    def test_ordered_alternatives_cover_det_v2s_regexes(self):
        # Every expanded alternative is matched by the regex it comes from, whole.
        checks = [(v2._ACTOR, v2p.DECISION_ACTORS, 0), (v2._VERB, v2p.DECISION_VERBS, 0),
                  (v2._LIMIT, v2p.LIMIT_NOUNS, re.I)]
        for pattern, alts, flags in checks:
            for a in alts:
                self.assertTrue(re.fullmatch(pattern, a, flags), a)
        for a in v2p.CONTEXT_PHRASES:
            self.assertTrue(v2.CONTEXT_RE.fullmatch(a), a)
        for a in v2p.LIMIT_BUDGET:
            self.assertTrue(v2.LIMIT_RE.fullmatch(a), a)
        self.assertEqual(len(v2p.CONTEXT_PHRASES), 16 + 3 + 36 + 12)


class JavaScriptMirror(unittest.TestCase):
    def test_every_python_step_has_a_javascript_function(self):
        tree = ast.parse(PORT.read_text(encoding="utf-8"))
        js = JS.read_text(encoding="utf-8")
        skip = {"elicit", "detect_ambiguities", "split_sentences", "normalize", "_question",
                "unicode_tables"}                     # unicode_tables only writes the data file
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and node.name not in skip:
                camel = re.sub(r"_([a-z])", lambda m: m.group(1).upper(), node.name.lstrip("_"))
                camel = {"in": "isIn"}.get(camel, camel)          # "in" is reserved in JavaScript
                with self.subTest(function=node.name):
                    self.assertRegex(js, rf"(?:function {camel}\(|const {camel} = )")
        for name in ("elicit", "detectAmbiguities", "splitSentences", "normalize", "question"):
            self.assertRegex(js, rf"(?:function {name}\(|const {name} = )")

    def test_javascript_reads_every_rule_group(self):
        js = JS.read_text(encoding="utf-8")
        self.assertNotRegex(js, r"/[^/\n]*/[gimsuyd]*\.test\(|new RegExp|\.match\(|\.replace\(")
        for k in ("alnum", "alpha", "upper", "decimal"):
            self.assertIn(f"decode(R.unicode.{k})", js)
        for ref in ("R.ws", "R.other_space", "R.sets", "R.lists.VAGUE_PHRASES", "R.lists.GOAL_VERBS",
                    "R.decision", "R.context", "R.limit", "R.placeholder", "R.questions",
                    "D.determiners", "D.stop", "D.actors", "D.adverbs", "D.verbs", "D.max_fillers",
                    "L.determiners", "L.nouns", "L.budget", "L.max_fillers", "P.markers", "P.units"):
            self.assertIn(ref, js)
        for name in v2p.RULES["sets"]:
            self.assertIn(f"S.{name}", js, name)
        for rule in v2p.QUESTIONS:
            self.assertIn(f'"{rule}"', js, rule)

    def test_js_cases_fixture_is_current(self):
        self.assertEqual(exp.JS_CASES.read_text(encoding="utf-8"), exp.render_js_cases())

    @unittest.skipUnless(os.environ.get("TBS_JS_ENGINE"),
                         "set TBS_JS_ENGINE to a node or jsc binary to run the JavaScript")
    def test_javascript_gives_the_python_output(self):
        engine = os.environ["TBS_JS_ENGINE"]
        args = [engine] + (["-m"] if Path(engine).name == "jsc" else []) + ["tests/js/det_v2p_parity.js"]
        out = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, timeout=300)
        last = (out.stdout.strip().splitlines() or [""])[-1]
        m = re.fullmatch(r"det_v2p parity: (\d+)/(\d+) equal", last)
        self.assertIsNotNone(m, out.stdout[-2000:] + out.stderr[-2000:])
        self.assertEqual(m.group(1), m.group(2), out.stdout[-4000:])


if __name__ == "__main__":
    unittest.main()
