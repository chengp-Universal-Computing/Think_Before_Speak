"""TBS 0.2 reference parser (``tbs/references.py``) and the regex portability check
(``tbs/portable_regex.py``), against ``docs/protocol/tbs-0.2.md`` section 3."""

from __future__ import annotations

import json
import random
import re
import time
import unittest
from pathlib import Path

from tbs.concept import Concept, Relation
from tbs.portable_regex import portability_issues
from tbs.references import (MALFORMED_PATTERN, REF_PATTERN, TARGET_PATTERN, URL_PATTERN, Target,
                            concept_references, masked_spans, parse_target, scan_text, text_fields)

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / "docs" / "protocol" / "tbs-0.2.md"
CORPUS = ROOT / "docs" / "protocol" / "conformance" / "references-0.2.json"
DIGEST = "sha256:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"


def found(text: str) -> tuple[list[str], list[str]]:
    s = scan_text(text)
    return [str(r.target) for r in s.references], [x.raw for x in s.lints]


class ConformanceCorpusTests(unittest.TestCase):
    """The shared cases a JavaScript port must also pass."""

    def test_every_case(self):
        cases = json.loads(CORPUS.read_text(encoding="utf-8"))["cases"]
        self.assertGreaterEqual(len(cases), 40)
        for case in cases:
            with self.subTest(case["name"]):
                self.assertEqual(found(case["text"]), (case["refs"], case["lints"]))

    def test_names_are_unique(self):
        names = [c["name"] for c in json.loads(CORPUS.read_text(encoding="utf-8"))["cases"]]
        self.assertEqual(len(names), len(set(names)))

    def test_raw_text_is_the_canonical_form(self):
        for case in json.loads(CORPUS.read_text(encoding="utf-8"))["cases"]:
            for r in scan_text(case["text"]).references:
                self.assertEqual(r.raw, r.target.reference())
                self.assertEqual(case["text"][r.start:r.end], r.raw)


class TargetTests(unittest.TestCase):
    def test_groups(self):
        t = parse_target(f"policy:eu/data.v2/retention-rule@{DIGEST}")
        self.assertEqual(t, Target(id="retention-rule", section=("eu", "data.v2"), package="policy",
                                   digest=DIGEST))
        self.assertEqual(t.form, "package")
        self.assertEqual(t.qualified, "policy:eu/data.v2/retention-rule")
        self.assertEqual(parse_target("w03/rollback").form, "section")
        self.assertEqual(parse_target("rollback").form, "unqualified")
        self.assertEqual(parse_target("rollback").to_dict(),
                         {"package": "", "section": [], "id": "rollback", "digest": ""})

    def test_rejects_text_outside_the_grammar(self):
        for bad in ("", "Bad Id", "a/", "/a", "pkg:", ":a", "a:b:c", "a@sha256:0123456789abcdef",
                    "a@" + DIGEST.upper(), "[[a]]", "a b", "a--b", "-a", "a.", "régle", "a\n"):
            with self.subTest(bad=bad):
                self.assertIsNone(parse_target(bad))

    def test_seeded_round_trip(self):
        rng = random.Random(25)
        alnum = "abcdefghijklmnopqrstuvwxyz0123456789"

        def slug() -> str:
            parts = ["".join(rng.choice(alnum) for _ in range(rng.randint(1, 6)))
                     for _ in range(rng.randint(1, 3))]
            out = parts[0]
            for p in parts[1:]:
                out += rng.choice("-_.") + p
            return out

        targets = []
        for _ in range(300):
            t = Target(id=slug(), section=tuple(slug() for _ in range(rng.randint(0, 3))),
                       package=slug() if rng.random() < 0.4 else "",
                       digest="sha256:" + "".join(rng.choice("0123456789abcdef") for _ in range(64))
                       if rng.random() < 0.3 else "")
            self.assertEqual(parse_target(str(t)), t)
            targets.append(t)
        # Embedded in filler that holds no brackets, backticks or "://", they come back in order.
        filler = ["and", "the", "Rule:", "x/y", "a@b", "(see", "note)", "\n", "-", "über"]
        text = " ".join(f"{rng.choice(filler)} {t.reference()}" for t in targets)
        self.assertEqual([r.target for r in scan_text(text).references], targets)


class SpecConsistencyTests(unittest.TestCase):
    """The spec states the shared patterns; the code must use exactly those."""

    def test_spec_states_the_patterns_in_use(self):
        spec = SPEC.read_text(encoding="utf-8")
        block = re.search(r"The same grammar as one regular expression:\n\n```\n(.+?)\n```", spec, re.S)
        self.assertIsNotNone(block)
        self.assertEqual(block.group(1), REF_PATTERN)
        for pattern in (URL_PATTERN, MALFORMED_PATTERN):
            self.assertIn(f"`{pattern}`", spec)

    def test_shared_patterns_are_portable(self):
        for pattern in (REF_PATTERN, TARGET_PATTERN, URL_PATTERN, MALFORMED_PATTERN):
            with self.subTest(pattern=pattern):
                self.assertEqual(portability_issues(pattern), [])


class PortableRegexTests(unittest.TestCase):
    def test_flags_constructs_outside_the_common_subset(self):
        cases = {
            r"(?P<x>a)": "(?P", r"(?<x>a)": "not a valid Python pattern",  # JavaScript's spelling
            r"(?<=a)b": "(?<", r"(?!a)": "(?!",
            r"(?i)a": "(?i", r"(?#c)a": "(?#", r"(?>a)": "(?>", r"\bword": "\\b", r"\d+": "\\d",
            r"\s": "\\s", r"\w": "\\w", r"\Aa": "\\A", r"a\Z": "\\Z", r"a.b": ". at", r"a$": "$ at",
            r"a*+": "possessive", r"a{2}+": "possessive", r"a{,3}": "{,", r"[]a]": "] at",
            r"[^]a]": "] at", r"(a)\1": "\\1", r"\x4": "\\x", r"\u12": "\\u", "\\a": "\\a",
            "[\U0001F642]": "U+1F642", r"[a-z--x]": "Python warns",
        }
        for pattern, needle in cases.items():
            with self.subTest(pattern=pattern):
                issues = portability_issues(pattern)
                self.assertTrue(any(needle in i for i in issues), issues)

    def test_accepts_the_common_subset(self):
        for pattern in (r"(?:a|b)+?c{2,5}[^\[\]\n]", r"^[A-Za-z0-9_-]{1,}\.json", r"\x41é\t\-",
                        r"(ab)*?x??y{3}", r"[.$*+?(){}|^]", r"a\(\?P"):
            with self.subTest(pattern=pattern):
                self.assertEqual(portability_issues(pattern), [])

    def test_invalid_python_pattern(self):
        self.assertTrue(portability_issues("(a")[0].startswith("not a valid Python pattern"))


class MaskingTests(unittest.TestCase):
    def test_span_kinds(self):
        self.assertEqual(masked_spans("```\nx\n```\n`y` https://z.org"),
                         [(0, 9, "fence"), (10, 13, "code"), (14, 27, "url")])
        self.assertEqual(masked_spans("plain [[a]] text"), [])

    def test_linear_time_on_adversarial_input(self):
        texts = [
            "a" * 200_000,                                   # scheme-like run with no "://"
            "[[" + "a." * 100_000,                           # unclosed reference over a long slug
            "[[a" * 50_000,                                  # many openers
            " ".join("`" * k for k in range(1, 600)),        # 599 unmatched runs of distinct lengths
            "x\n```\n" * 20_000,                             # many fence lines
        ]
        start = time.perf_counter()
        for text in texts:
            scan_text(text)
        self.assertLess(time.perf_counter() - start, 10.0)


class ConceptWalkTests(unittest.TestCase):
    CONCEPT = {
        "id": "c", "name": "[[not-a-field]]", "kind": "term", "source": "[[nor-this]]",
        "definition": "Uses [[d1]] and [[d2]].",
        "constraints": ["[[c0]]", "none", "[[c2]]"],
        "examples": ["[[e0]]"], "counterexamples": ["[[n0]]"], "open_questions": ["Is [[q0]] current?"],
        "attributes": {"zeta": "[[az]]", "alpha": {"b": ["[[ab0]]", 3, "[[ab2]]"], "a/b~c": "[[as]]"},
                       "count": 2},
        "relations": [{"type": "depends_on", "target": "x"},
                      {"type": "part_of", "target": "w03/y", "note": "see [[z]] and [[Bad]]"},
                      {"type": "related_to", "target": "Bad Id"}],
    }

    def test_reference_order(self):
        s = concept_references(self.CONCEPT)
        self.assertEqual([(r.field, r.via, str(r.target)) for r in s.references], [
            ("/relations/0/target", "depends_on", "x"),
            ("/relations/1/target", "part_of", "w03/y"),
            ("/definition", "text", "d1"), ("/definition", "text", "d2"),
            ("/constraints/0", "text", "c0"), ("/constraints/2", "text", "c2"),
            ("/examples/0", "text", "e0"), ("/counterexamples/0", "text", "n0"),
            ("/open_questions/0", "text", "q0"),
            ("/attributes/alpha/a~1b~0c", "text", "as"),
            ("/attributes/alpha/b/0", "text", "ab0"), ("/attributes/alpha/b/2", "text", "ab2"),
            ("/attributes/zeta", "text", "az"),
            ("/relations/1/note", "text", "z"),
        ])
        self.assertEqual([x.to_dict() for x in s.lints], [
            {"kind": "malformed", "field": "/relations/2/target", "via": "related_to", "raw": "Bad Id"},
            {"kind": "malformed", "field": "/relations/1/note", "via": "text", "raw": "[[Bad]]"},
        ])

    def test_portable_dict_has_no_offsets(self):
        d = concept_references(self.CONCEPT).to_dict()
        self.assertEqual(d["references"][2], {"field": "/definition", "via": "text", "target": "d1"})
        self.assertEqual(concept_references(self.CONCEPT).to_dict(), d)

    def test_concept_objects_and_relation_objects(self):
        c = Concept.new("Login page", definition="Meets [[latency-budget]].",
                        attributes={"answers": {"Which page?": "the [[w03/login]] route"}})
        c.relate("depends_on", "latency-budget", "p95 per [[policy:perf]]")
        s = concept_references(c)
        self.assertEqual([(r.field, r.via, str(r.target)) for r in s.references], [
            ("/relations/0/target", "depends_on", "latency-budget"),
            ("/definition", "text", "latency-budget"),
            ("/attributes/answers/Which page?", "text", "w03/login"),
            ("/relations/0/note", "text", "policy:perf"),
        ])
        as_dict = dict(c.to_dict(include_hash=False))
        as_dict["relations"] = [Relation("depends_on", "latency-budget", "p95 per [[policy:perf]]")]
        self.assertEqual(concept_references(as_dict).to_dict(), s.to_dict())
        self.assertEqual([p for p, _ in text_fields(c)],
                         ["/definition", "/attributes/answers/Which page?", "/relations/0/note"])


class CycleOneCompatibilityTests(unittest.TestCase):
    """Upgrading a Cycle 1 packet to 0.2 must not give its text a meaning it did not have."""

    def test_committed_packets_hold_no_accidental_references(self):
        from research.benchmarks.paired_handoff import build_packet
        from tbs.composer import ConceptPacket
        from tests.test_cycle1_packets import BOOTSTRAP, saved_packets

        packets = [ConceptPacket.from_json(BOOTSTRAP.read_text(encoding="utf-8"))]
        packets += [build_packet({"id": p["task"], "intent": p["packet"]["intent"],
                                  "concepts": p["packet"]["concepts"]})
                    for p in saved_packets() if not p["issues"]]
        concepts = relation_refs = 0
        for pkt in packets:
            d = pkt.to_dict()
            intent = scan_text(d["intent"], "/intent")
            self.assertEqual((intent.references, intent.lints), ([], []))
            for cd in d["concepts"]:
                concepts += 1
                s = concept_references(cd)
                self.assertEqual(s.lints, [], cd["id"])
                self.assertTrue(all(r.via != "text" and r.target.form == "unqualified"
                                    for r in s.references), cd["id"])
                relation_refs += len(s.references)
        self.assertEqual((len(packets), concepts, relation_refs), (56, 596, 288))


if __name__ == "__main__":
    unittest.main()
