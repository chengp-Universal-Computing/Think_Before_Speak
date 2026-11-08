"""Tests for research/benchmarks/selected_fact_set.py (vNext benchmark infrastructure, PROPOSED).

Deterministic, no model calls, no files outside temporary directories, no network or git."""

import copy
import json
import unittest
from unittest import mock

from research.benchmarks import selected_fact_set as S
from tbs import packet02
from tbs.canonical import concept_digest

CONTEXT = {
    "thread.md": ("We said the release date was 2026-11-03. Update: the release date is now "
                  "2026-11-10.\nDo not change the public API.\nThe team moved to weekly releases "
                  "in October."),
    "answers.md": "Q: Who reviews? A: Dana reviews the fix.",
}


def fact(i, statement, key="", value="", status="current", role="essential", source=None,
         derived_from=None, uncertain=False, question=""):
    return {"id": i, "statement": statement, "key": key, "value": value, "status": status,
            "role": role, "source": [] if source is None else source,
            "derived_from": derived_from or [], "uncertain": uncertain, "question": question}


def example():
    """Every role, three statuses, a derived uncertain inference and a missing fact."""
    return {"schema": "tbs.sfs/0.1", "task_id": "t01", "intent": "Ship the fix.", "facts": [
        fact("release-now", "The release date is 2026-11-10.", "release date", "2026-11-10",
             source=[{"document": "thread.md", "span": "the release date is now 2026-11-10"}]),
        fact("release-old", "The release date was 2026-11-03.", "release date", "2026-11-03",
             status="superseded",
             source=[{"document": "thread.md", "span": "the release date was 2026-11-03"}]),
        fact("api", "Do not change the public API.", role="constraint",
             source=[{"document": "thread.md", "span": "Do not change the public API."}]),
        fact("reviewer", "Dana reviews the fix.", "reviewer", "Dana", role="dependency",
             source=[{"document": "answers.md", "span": "Dana reviews the fix."}]),
        fact("days", "The fix needs about two days.", role="inference", uncertain=True,
             derived_from=["release-now"]),
        fact("approver", "Who signs off the release is not known.", "approver", status="unknown",
             role="missing", question="Who signs off the release?"),
        fact("weekly", "The team moved to weekly releases in October.", role="background",
             status="historical",
             source=[{"document": "thread.md", "span": "moved to weekly releases in October"}]),
    ]}


def arms(sfs):
    prose = S.render_prose(sfs)
    doc, md = S.render_packet(sfs)
    return prose, packet02.to_json(doc), md


def with_fact(sfs, i, **changes):
    out = copy.deepcopy(sfs)
    for f in out["facts"]:
        if f["id"] == i:
            f.update(changes)
    return out


class SchemaTests(unittest.TestCase):
    def test_example_is_valid_and_its_spans_hold(self):
        self.assertEqual(S.problems(example()), [])
        self.assertEqual(S.verify(example(), CONTEXT), [])

    def test_each_rule_is_enforced(self):
        cases = [
            ("api", {"status": "draft"}, "status must be one of"),
            ("api", {"role": "core"}, "role must be one of"),
            ("api", {"uncertain": "no"}, "uncertain must be true or false"),
            ("api", {"id": "API Rule"}, "id must be a slug"),
            ("api", {"statement": ""}, "statement is empty"),
            ("api", {"statement": " Do not change the public API."}, "leading or trailing"),
            ("api", {"value": "API"}, "a value needs the key"),
            ("reviewer", {"value": "Kim"}, "value must occur verbatim in statement"),
            ("reviewer", {"key": "reviewer, main"}, "key must not contain"),
            ("reviewer", {"key": "reviewer: main"}, "key must not contain"),
            ("reviewer", {"key": "fact 3"}, "fact N"),
            ("approver", {"question": ""}, "a missing fact needs a question"),
            ("approver", {"status": "current"}, "role 'missing' goes with status 'unknown'"),
            ("api", {"status": "unknown"}, "role 'missing' goes with status 'unknown'"),
            ("approver", {"value": "Lee", "statement": "Lee may sign off."}, "a missing fact has no value"),
            ("api", {"question": "Which API?"}, "only a missing fact carries a question"),
            ("api", {"uncertain": True}, "uncertain: true is only for role 'inference'"),
            ("api", {"source": []}, "source may be empty only"),
            ("api", {"source": {"document": "thread.md"}}, "source must be a list"),
            ("api", {"source": [{"document": "thread.md"}]}, "must be {document, span}"),
            ("api", {"source": [{"document": "thread.md", "span": ""}]}, "span is empty"),
            ("days", {"derived_from": ["release-now", "release-now"]}, "lists an id twice"),
            ("days", {"derived_from": "release-now"}, "derived_from must be a list"),
            ("days", {"derived_from": ["ghost"]}, "derived from unknown fact 'ghost'"),
            ("days", {"derived_from": ["days"]}, "derived from itself"),
        ]
        for i, changes, words in cases:
            with self.subTest(fact=i, changes=changes):
                probs = S.problems(with_fact(example(), i, **changes))
                self.assertTrue(any(words in p for p in probs), probs)

    def test_a_derivation_cycle_is_refused(self):
        sfs = with_fact(example(), "release-now", derived_from=["days"])
        probs = S.problems(sfs)
        self.assertTrue(any("cycle" in p for p in probs), probs)

    def test_two_current_values_for_one_key_are_refused(self):
        sfs = with_fact(example(), "release-old", status="current")
        probs = S.problems(sfs)
        self.assertTrue(any("2 current facts" in p for p in probs), probs)
        self.assertEqual(S.problems(with_fact(example(), "release-old", status="rejected")), [])

    def test_fields_and_top_level(self):
        sfs = example()
        sfs["facts"][0]["note"] = "x"
        self.assertTrue(any("fields must be" in p for p in S.problems(sfs)))
        sfs = example()
        sfs["extra"] = 1
        self.assertTrue(any("SFS fields must be" in p for p in S.problems(sfs)))
        sfs = example()
        sfs["schema"] = "tbs.sfs/9"
        self.assertTrue(any("schema must be" in p for p in S.problems(sfs)))
        sfs = example()
        sfs["facts"] = []
        self.assertTrue(any("non-empty list" in p for p in S.problems(sfs)))
        sfs = example()
        sfs["facts"].append(copy.deepcopy(sfs["facts"][0]))
        self.assertTrue(any("duplicate fact ids" in p for p in S.problems(sfs)))
        self.assertEqual(S.problems([1, 2]), ["an SFS is a JSON object"])
        sfs = example()
        sfs["task_id"] = "Task 1"
        self.assertTrue(any("task_id must be a slug" in p for p in S.problems(sfs)))

    def test_line_breaks_are_exactly_what_splitlines_breaks_on(self):
        breaks = {chr(c) for c in range(0x10000) if not 0xD800 <= c <= 0xDFFF
                  and len(("a" + chr(c) + "b").splitlines()) > 1}
        self.assertEqual(breaks, set(S.LINE_BREAKS))
        self.assertIn(chr(0x2028), S.LINE_BREAKS)
        self.assertIn(chr(0x85), S.LINE_BREAKS)

    def test_line_breaks_and_control_characters_are_refused_in_every_text_field(self):
        bad = sorted(S.LINE_BREAKS) + [chr(0), chr(9), chr(0x1B), chr(0x7F), chr(0x9F), chr(0xD800)]
        for ch in bad:
            for field in ("statement", "key", "question"):
                i = "approver"
                with self.subTest(char=hex(ord(ch)), field=field):
                    sfs = with_fact(example(), i, **{field: "x" + ch + "y"})
                    self.assertNotEqual(S.problems(sfs), [])
            with self.subTest(char=hex(ord(ch)), field="intent"):
                sfs = example()
                sfs["intent"] = "Ship" + ch + "now"
                self.assertTrue(any(p.startswith("intent") for p in S.problems(sfs)))
            with self.subTest(char=hex(ord(ch)), field="span"):
                # Spans are never rendered: only a lone surrogate (no UTF-8 form) is refused.
                sfs = with_fact(example(), "api", source=[{"document": "thread.md",
                                                           "span": "Do not" + ch + "change"}])
                if 0xD800 <= ord(ch) <= 0xDFFF:
                    self.assertTrue(any("lone surrogate" in p for p in S.problems(sfs)))
                else:
                    self.assertEqual(S.problems(sfs), [])
            with self.subTest(char=hex(ord(ch)), field="document"):
                sfs = with_fact(example(), "api", source=[{"document": "thread" + ch + ".md",
                                                           "span": "Do not change"}])
                self.assertNotEqual(S.problems(sfs), [])

    def test_the_domain_keeps_legal_unicode(self):
        text = "Le d" + chr(0xE9) + "lai est de 3 jours " + chr(0x2014) + " " + chr(0x5148) + chr(0x60F3) + "."
        self.assertEqual(S.text_problem(text), "")
        sfs = with_fact(example(), "weekly", statement=text, source=[{"document": "thread.md",
                                                                      "span": "We said"}])
        self.assertEqual(S.problems(sfs), [])

    def test_spans_may_hold_line_breaks_tabs_and_brackets(self):
        context = {**CONTEXT, "notes.md": "Ship on\n2026-11-10, see [[plan]].\tDone."}
        sfs = with_fact(example(), "api", source=[
            {"document": "notes.md", "span": "Ship on\n2026-11-10, see [[plan]].\tDone."}])
        self.assertEqual(S.verify(sfs, context), [])

    def test_invisible_format_characters_are_refused_in_rendered_text(self):
        for c in (0x200B, 0x200D, 0x202E, 0x2066, 0xFEFF, 0x00AD, 0xE0041):
            with self.subTest(char=hex(c)):
                text = "Do not" + chr(c) + " change the public API."
                self.assertIn("invisible format character", S.text_problem(text))
                sfs = with_fact(example(), "api", statement=text)
                self.assertNotEqual(S.problems(sfs), [])
                sfs = with_fact(example(), "api", source=[{"document": "thread.md", "span": text}])
                self.assertEqual(S.problems(sfs), [])

    def test_duplicate_sources_are_refused(self):
        span = {"document": "thread.md", "span": "Do not change the public API."}
        sfs = with_fact(example(), "api", source=[span, dict(span)])
        self.assertTrue(any("repeats an earlier source" in p for p in S.problems(sfs)))

    def test_a_value_must_occur_in_a_cited_span(self):
        sfs = with_fact(example(), "reviewer", statement="Kim reviews the fix.", value="Kim")
        self.assertTrue(any("in at least one cited span" in p for p in S.problems(sfs)))
        sfs = with_fact(sfs, "reviewer", source=[{"document": "answers.md", "span": "Dana reviews"},
                                                 {"document": "answers.md", "span": "Kim"}])
        self.assertEqual(S.problems(sfs), [])
        derived = fact("total", "The fix and the review take 3 days.", "duration", "3 days",
                       role="inference", derived_from=["days"])
        sfs = example()
        sfs["facts"].append(derived)
        self.assertEqual(S.problems(sfs), [])

    def test_a_fact_without_a_source_must_rest_on_sourced_facts(self):
        sfs = example()
        sfs["facts"].append(fact("made-up", "The release date is 2026-12-01.", "deadline",
                                 "2026-12-01", role="inference", derived_from=["approver"]))
        self.assertTrue(any("not derived only from facts" in p for p in S.problems(sfs)))
        sfs["facts"][-1]["derived_from"] = ["approver", "api"]
        self.assertTrue(any("not derived only from facts" in p for p in S.problems(sfs)))
        sfs["facts"][-1]["derived_from"] = ["api", "days"]
        self.assertEqual(S.problems(sfs), [])

    def test_only_an_inference_may_go_without_a_source(self):
        # Second check G1 (first check F7): a derived fact that is not labelled as an inference
        # would reach the receiver as a stated fact with nothing to cite.
        for role in ("essential", "background", "dependency", "constraint"):
            with self.subTest(role=role):
                sfs = example()
                sfs["facts"].append(fact("made-up", "The release date is 2026-12-01.", "deadline",
                                         "2026-12-01", role=role, derived_from=["api"]))
                self.assertTrue(any("derived inference" in p for p in S.problems(sfs)))

    def test_a_derived_from_does_not_excuse_a_value_its_spans_lack(self):
        # Second check G2: the value rule applied only without derived_from.
        sfs = with_fact(example(), "reviewer", statement="Kim reviews the fix.", value="Kim",
                        derived_from=["api"])
        self.assertTrue(any("in at least one cited span" in p for p in S.problems(sfs)))

    def test_a_value_occurs_only_as_a_whole_token(self):
        self.assertTrue(S.occurs("2026-11-10", "the release date is now 2026-11-10"))
        self.assertTrue(S.occurs("USD 15", "costs USD 15."))
        self.assertFalse(S.occurs("2", "The release date is 2026-11-10."))
        self.assertFalse(S.occurs("Dan", "Dana reviews the fix."))
        self.assertTrue(S.occurs("Dan", "Dana and Dan review it."))
        sfs = with_fact(example(), "release-now", statement="The release is 2 days after 2026-11-10.",
                        value="2")
        self.assertTrue(any("in at least one cited span" in p for p in S.problems(sfs)))
        sfs = with_fact(example(), "reviewer", value="Dan", statement="Dana reviews the fix.")
        self.assertTrue(any("verbatim in statement" in p for p in S.problems(sfs)))

    def test_keys_are_compared_with_case_and_spaces_folded(self):
        for key in ("Release date", "release  date", "RELEASE DATE", "release" + chr(0xA0) + "date"):
            with self.subTest(key=key):
                sfs = with_fact(example(), "release-old", status="current", key=key)
                self.assertTrue(any("2 current facts" in p for p in S.problems(sfs)))

    def test_keys_are_compared_after_unicode_normalisation(self):
        # Second check G3: the same key written precomposed (NFC) and decomposed (NFD).
        nfc = "caf" + chr(0xE9) + " owner"
        nfd = "cafe" + chr(0x301) + " owner"
        sfs = with_fact(example(), "release-now", key=nfc)
        sfs = with_fact(sfs, "release-old", key=nfd, status="current")
        self.assertTrue(any("2 current facts" in p for p in S.problems(sfs)))

    def test_grounding_is_linear_in_reversed_order(self):
        # Second check G7: facts listed against derivation order took quadratic time.
        import time
        sfs = example()
        chain = [fact("c0", "Step 0 holds.", source=[{"document": "thread.md", "span": "Do not"}])]
        chain += [fact(f"c{n}", f"Step {n} holds.", role="inference", derived_from=[f"c{n - 1}"])
                  for n in range(1, 4000)]
        sfs["facts"] += list(reversed(chain))
        began = time.perf_counter()
        self.assertEqual(S.problems(sfs), [])
        # A bound only against a pathological blow-up, so that a slow machine cannot fail it; the
        # measured times are in research/experiments/C05/session05/README.md section 11.
        self.assertLess(time.perf_counter() - began, 60.0)

    def test_a_long_derivation_chain_is_checked_without_recursion(self):
        sfs = example()
        sfs["facts"].append(fact("c0", "Step 0 holds.", source=[{"document": "thread.md",
                                                                  "span": "Do not change"}]))
        for n in range(1, 3000):
            sfs["facts"].append(fact(f"c{n}", f"Step {n} holds.", role="inference",
                                     derived_from=[f"c{n - 1}"]))
        self.assertEqual(S.problems(sfs), [])
        sfs["facts"][-3000]["derived_from"] = ["c2999"]
        sfs["facts"][-3000]["source"] = []
        sfs["facts"][-3000]["role"] = "inference"
        self.assertTrue(any("cycle" in p for p in S.problems(sfs)))

    def test_reference_brackets_are_reserved(self):
        for text in ("See [[api]].", "x ]] y"):
            self.assertIn("reserves", S.text_problem(text))

    def test_spans_match_exactly(self):
        for span, words in (("the Release date is now 2026-11-10", "not found verbatim"),
                            ("the release date is now  2026-11-10", "not found verbatim"),
                            ("the release date will be 2026-11-10", "not found verbatim")):
            sfs = with_fact(example(), "release-now", source=[{"document": "thread.md", "span": span}])
            self.assertEqual(S.problems(sfs), [])
            self.assertTrue(any(words in p for p in S.span_problems(sfs, CONTEXT)))
        sfs = with_fact(example(), "api", source=[{"document": "ghost.md", "span": "Do not"}])
        self.assertTrue(any("not in the context" in p for p in S.verify(sfs, CONTEXT)))


class DigestTests(unittest.TestCase):
    def test_digest_form_and_pinned_value(self):
        d = S.sfs_digest(example())
        self.assertRegex(d, r"^sha256:[0-9a-f]{64}$")
        # Pinned when written (session 5): a change to the canonical form must be deliberate.
        self.assertEqual(d, PINNED_EXAMPLE_DIGEST)

    def test_digest_ignores_the_order_the_sender_wrote(self):
        a = example()
        b = example()
        b["facts"].reverse()
        b["facts"][0] = dict(reversed(list(b["facts"][0].items())))
        c = with_fact(example(), "release-now", source=[
            {"span": "the release date is now 2026-11-10", "document": "thread.md"},
            {"document": "thread.md", "span": "Update"}])
        c2 = with_fact(example(), "release-now", source=[
            {"document": "thread.md", "span": "Update"},
            {"document": "thread.md", "span": "the release date is now 2026-11-10"}])
        self.assertEqual(S.sfs_digest(a), S.sfs_digest(b))
        self.assertEqual(S.sfs_digest(c), S.sfs_digest(c2))
        self.assertEqual(arms(a), arms(b))

    def test_every_field_changes_the_digest(self):
        base = S.sfs_digest(example())
        changes = {"statement": "Dana reviews the fix today.", "key": "checker", "value": "the fix",
                   "status": "historical", "role": "background",
                   "source": [{"document": "answers.md", "span": "Dana reviews"}],
                   "derived_from": ["api"]}
        for field, value in changes.items():
            with self.subTest(field=field):
                sfs = with_fact(example(), "reviewer", **{field: value})
                self.assertEqual(S.problems(sfs), [])
                self.assertNotEqual(S.sfs_digest(sfs), base)
        sfs = with_fact(example(), "days", uncertain=False)
        self.assertNotEqual(S.sfs_digest(sfs), base)
        sfs = with_fact(example(), "approver", question="Who approves the release?")
        self.assertNotEqual(S.sfs_digest(sfs), base)
        sfs = example()
        sfs["intent"] = "Ship the fix today."
        self.assertNotEqual(S.sfs_digest(sfs), base)

    def test_an_invalid_set_has_no_canonical_form(self):
        with self.assertRaises(ValueError):
            S.normalized(with_fact(example(), "api", status="draft"))
        with self.assertRaises(ValueError):
            S.load_sfs(json.dumps(with_fact(example(), "api", status="draft")))
        self.assertEqual(S.load_sfs(json.dumps(example())), example())


class RenderTests(unittest.TestCase):
    def test_identity_passes_for_the_two_arms_of_one_set(self):
        out = S.identity(example(), *arms(example()))
        self.assertEqual(out["outcome"], "PASS", out["problems"])
        self.assertEqual(out["facts"], 7)

    def test_both_arms_carry_every_rendered_field(self):
        prose, packet_json, md = arms(example())
        for f in example()["facts"]:
            for text in (prose, md):
                self.assertIn(f["statement"], text)
                if f["key"]:
                    self.assertIn(f["key"], text)
                if f["question"]:
                    self.assertIn(f["question"], text)
        for words in S.STATUS_WORDS.values():
            if words in ("Hypothetical, not decided", "Rejected, do not use"):
                continue
            self.assertIn(words, prose)
            self.assertIn(words, md)

    def test_prose_has_no_markup_or_hash(self):
        prose, _, _ = arms(example())
        for line in prose.splitlines():
            self.assertNotRegex(line, r"^\s*(#|[-*+]\s|\d+[.)]\s|>|\|)")
        self.assertNotIn("sha256", prose)
        self.assertNotIn("`", prose)

    def test_sender_ids_reach_neither_arm(self):
        sfs = example()
        rename = {f["id"]: f"zq-{n}" for n, f in enumerate(sfs["facts"])}
        for f in sfs["facts"]:
            f["id"] = rename[f["id"]]
            f["derived_from"] = [rename[d] for d in f["derived_from"]]
        self.assertEqual(S.problems(sfs), [])
        self.assertEqual(arms(sfs), arms(example()))
        for text in arms(sfs):
            self.assertNotIn("zq-", text)

    def test_the_packet_verifies_and_its_markdown_is_its_rendering(self):
        doc, md = S.render_packet(example())
        again = packet02.load(packet02.to_json(doc))
        self.assertEqual(again, doc)
        self.assertEqual(packet02.render_markdown(again), md)
        self.assertEqual(doc["status"], "needs_clarification")
        self.assertEqual([q["question"] for q in doc["open_questions"]], ["Who signs off the release?"])
        self.assertEqual(doc["primary"], [f"f{n}" for n in range(1, 8)])

    def test_rendering_order_is_role_then_status_then_key(self):
        _, facts, probs = S.parse_prose(S.render_prose(example()))
        self.assertEqual(probs, [])
        self.assertEqual([f[3] for f in facts], ["essential", "essential", "constraint",
                                                "dependency", "inference", "background", "missing"])
        self.assertEqual([f[2] for f in facts][:2], ["current", "superseded"])

    def test_adversarial_statements_round_trip_exactly(self):
        tricky = [
            "Current, on release date: The release date is 2026-11-01.",
            "Rules to keep to:",
            "Ask: Who signs off?",
            "### fact 9 `f9` · term",
            "- status: Rejected, do not use",
            "Unknown",
            ": starts with a colon, and has, commas: and colons",
            "Back`ticks` and **bold** and | pipes |",
            "x" * 5000,
            "Le d" + chr(0xE9) + "lai " + chr(0x5148) + chr(0x60F3) + chr(0x540E) + chr(0x8BF4) + ".",
        ]
        for text in tricky:
            for i in ("api", "approver", "days"):
                with self.subTest(text=text[:40], fact=i):
                    sfs = with_fact(example(), i, statement=text)
                    if i == "approver":
                        sfs = with_fact(sfs, i, question=text)
                    self.assertEqual(S.problems(sfs), [])
                    out = S.identity(sfs, *arms(sfs))
                    self.assertEqual(out["outcome"], "PASS", out["problems"])

    def test_keys_round_trip(self):
        for key in ("uncertain", "on", "Current", "release date (UTC)", "x" * 300):
            with self.subTest(key=key[:30]):
                sfs = with_fact(example(), "reviewer", key=key)
                self.assertEqual(S.problems(sfs), [])
                out = S.identity(sfs, *arms(sfs))
                self.assertEqual(out["outcome"], "PASS", out["problems"])
                self.assertIn(", on " + key + ": ", S.render_prose(sfs))

    def test_every_status_and_role_round_trips(self):
        sfs = example()
        for n, status in enumerate(("hypothetical", "rejected", "superseded", "historical")):
            sfs["facts"].append(fact(f"extra-{n}", f"Option {n} was discussed.", f"option {n}",
                                     status=status, role="background",
                                     source=[{"document": "thread.md", "span": "We said"}]))
        sfs["facts"].append(fact("certain-inference", "Two days is the usual review time.",
                                 role="inference", derived_from=["days"]))
        self.assertEqual(S.problems(sfs), [])
        out = S.identity(sfs, *arms(sfs))
        self.assertEqual(out["outcome"], "PASS", out["problems"])
        self.assertEqual(out["facts"], 12)


class IdentityNegativeControls(unittest.TestCase):
    """Each control changes what one arm carries; the check must fail every time."""

    def setUp(self):
        self.sfs = example()
        self.prose, self.packet_json, self.md = arms(self.sfs)

    def check(self, prose=None, packet_json=None, md=None, sfs=None):
        return S.identity(sfs or self.sfs, self.prose if prose is None else prose,
                          self.packet_json if packet_json is None else packet_json,
                          self.md if md is None else md)

    def assertFails(self, out, arm):
        self.assertEqual(out["outcome"], "FAIL")
        self.assertTrue(any(p.startswith(f"arm {arm}") for p in out["problems"]), out["problems"])

    def test_a_dropped_prose_line_fails(self):
        lines = self.prose.split("\n")
        lines.remove("Current: Do not change the public API.")
        self.assertFails(self.check(prose="\n".join(lines)), "C")

    def test_a_dropped_role_paragraph_fails(self):
        prose = self.prose.replace("Rules to keep to:\nCurrent: Do not change the public API.\n\n", "")
        self.assertNotEqual(prose, self.prose)
        self.assertFails(self.check(prose=prose), "C")

    def test_an_added_prose_line_fails(self):
        prose = self.prose.replace("Current: Do not change the public API.",
                                   "Current: Do not change the public API.\nCurrent: Keep the CLI too.")
        self.assertFails(self.check(prose=prose), "C")

    def test_an_added_free_sentence_fails(self):
        self.assertFails(self.check(prose=self.prose + "\nRemember to be careful.\n"), "C")
        self.assertFails(self.check(prose=self.prose.replace("Ship the fix.", "Ship the fix.\nQuickly.")), "C")

    def test_a_changed_status_fails(self):
        prose = self.prose.replace("Superseded, do not use, on release date",
                                   "Current, on release date")
        self.assertFails(self.check(prose=prose), "C")
        prose = self.prose.replace("Current, uncertain:", "Current:")
        self.assertFails(self.check(prose=prose), "C")

    def test_a_changed_question_or_role_fails(self):
        self.assertFails(self.check(prose=self.prose.replace("Ask: Who signs off the release?",
                                                             "Ask: Who signs off?")), "C")
        self.assertFails(self.check(prose=self.prose.replace("What this depends on:",
                                                             "Background, for context only:")), "C")

    def test_reordered_prose_fails(self):
        a = "Current, on release date: The release date is 2026-11-10."
        b = "Superseded, do not use, on release date: The release date was 2026-11-03."
        prose = self.prose.replace(a + "\n" + b, b + "\n" + a)
        self.assertNotEqual(prose, self.prose)
        self.assertFails(self.check(prose=prose), "C")

    def test_a_packet_without_one_fact_fails(self):
        smaller = copy.deepcopy(self.sfs)
        smaller["facts"] = [f for f in smaller["facts"] if f["id"] != "api"]
        _, packet_json, md = arms(smaller)
        self.assertFails(self.check(packet_json=packet_json, md=md), "D")

    def test_a_packet_with_one_changed_fact_fails(self):
        for changes in ({"statement": "Dana reviews the fix tomorrow."}, {"key": "checker"},
                        {"status": "historical"}, {"role": "background"}):
            with self.subTest(changes=changes):
                other = with_fact(self.sfs, "reviewer", **changes)
                _, packet_json, md = arms(other)
                self.assertFails(self.check(packet_json=packet_json, md=md), "D")
        other = with_fact(self.sfs, "days", uncertain=False)
        _, packet_json, md = arms(other)
        self.assertFails(self.check(packet_json=packet_json, md=md), "D")

    def test_edited_markdown_fails(self):
        md = self.md.replace("- status: Superseded, do not use", "- status: Current")
        self.assertNotEqual(md, self.md)
        self.assertFails(self.check(md=md), "D")
        self.assertFails(self.check(md=self.md + "\nAlso: keep the CLI.\n"), "D")

    def test_a_tampered_packet_does_not_load(self):
        doc = json.loads(self.packet_json)
        doc["concepts"][0]["definition"] = "The release date is 2026-12-01."
        out = self.check(packet_json=json.dumps(doc))
        self.assertFails(out, "D")
        self.assertTrue(any("does not load" in p for p in out["problems"]))

    def test_a_rehashed_packet_with_an_extra_attribute_fails(self):
        concepts = S._concepts(self.sfs)
        concepts[0]["attributes"]["deadline"] = "Friday"
        from tbs.resolver import Unit
        doc = packet02.build(Unit(concepts), self.sfs["intent"], [c["id"] for c in concepts])
        out = self.check(packet_json=packet02.to_json(doc), md=packet02.render_markdown(doc))
        self.assertFails(out, "D")

    def test_a_packet_with_a_note_fails(self):
        concepts = S._concepts(self.sfs)
        from tbs.resolver import Unit
        doc = packet02.build(Unit(concepts), self.sfs["intent"], [c["id"] for c in concepts],
                             notes=["The release may slip."])
        self.assertFails(self.check(packet_json=packet02.to_json(doc),
                                    md=packet02.render_markdown(doc)), "D")

    def test_a_packet_naming_a_sender_or_receiver_fails(self):
        concepts = S._concepts(self.sfs)
        from tbs.resolver import Unit
        for who in ({"sender": "the CFO"}, {"receiver": "release team"}):
            with self.subTest(who=who):
                doc = packet02.build(Unit(concepts), self.sfs["intent"], [c["id"] for c in concepts],
                                     **who)
                md = packet02.render_markdown(doc)
                self.assertIn(list(who.values())[0], md)
                self.assertFails(self.check(packet_json=packet02.to_json(doc), md=md), "D")

    def test_json_only_changes_to_the_packet_fail(self):
        # Review F2: concept source, confidence and version are outside every digest.
        for field, value in (("source", "SECRET: the real release date is 2026-12-01"),
                             ("confidence", 0.123), ("version", 99)):
            with self.subTest(field=field):
                doc = json.loads(self.packet_json)
                doc["concepts"][0][field] = value
                text = packet02.to_json(doc)
                self.assertEqual(packet02.load(text)["hash"], doc["hash"])
                self.assertEqual(packet02.render_markdown(packet02.load(text)), self.md)
                self.assertFails(self.check(packet_json=text), "D")

    def test_reordered_attributes_fail(self):
        # Review F3: same packet hash, different markdown.
        doc = json.loads(self.packet_json)
        doc["concepts"][0]["attributes"] = dict(reversed(list(doc["concepts"][0]["attributes"].items())))
        text = packet02.to_json(doc)
        md = packet02.render_markdown(packet02.load(text))
        self.assertNotEqual(md, self.md)
        self.assertFails(self.check(packet_json=text, md=md), "D")

    def test_other_closure_settings_fail(self):
        # Review F4: settings that only the JSON shows.
        concepts = S._concepts(self.sfs)
        from tbs.resolver import Unit
        for settings in ({"max_concepts": 1234}, {"depth": 777}, {"text_refs": False},
                         {"max_chars": 987654}):
            with self.subTest(settings=settings):
                doc = packet02.build(Unit(concepts), self.sfs["intent"],
                                     [c["id"] for c in concepts], **settings)
                md = packet02.render_markdown(doc)
                self.assertEqual(md.split("\n")[4:], self.md.split("\n")[4:])
                self.assertFails(self.check(packet_json=packet02.to_json(doc), md=md), "D")

    def test_a_malformed_attribute_fails_without_raising(self):
        # Review F5: a list where a string belongs used to raise TypeError.
        concepts = S._concepts(self.sfs)
        concepts[0]["attributes"]["status"] = ["Current"]
        from tbs.resolver import Unit
        doc = packet02.build(Unit(concepts), self.sfs["intent"], [c["id"] for c in concepts])
        out = self.check(packet_json=packet02.to_json(doc), md=packet02.render_markdown(doc))
        self.assertFails(out, "D")

    def test_the_read_back_catches_a_faulty_renderer(self):
        # The byte-equality compares an arm with the renderer's own output, so it would pass a
        # faulty renderer; the read-back is what checks the renderers.
        original_prose, original_packet = S.render_prose, S.render_packet
        a = "Current, on release date: The release date is 2026-11-10."
        b = "Superseded, do not use, on release date: The release date was 2026-11-03."

        def swapped(sfs):
            return original_prose(sfs).replace(a + "\n" + b, b + "\n" + a)

        def retitled(sfs):
            return original_prose(sfs).replace("Ship the fix.", "Ship the fix today.", 1)

        def with_sender(sfs):
            from tbs.resolver import Unit
            cs = S._concepts(sfs)
            doc = packet02.build(Unit(cs), sfs["intent"], [c["id"] for c in cs], sender="the CFO")
            return doc, packet02.render_markdown(doc)

        try:
            for fake in (swapped, retitled):
                with self.subTest(fake=fake.__name__):
                    S.render_prose = fake
                    self.assertNotEqual(fake(self.sfs), self.prose)
                    self.assertFails(S.identity(self.sfs, fake(self.sfs), self.packet_json, self.md), "C")
            S.render_prose = original_prose
            S.render_packet = with_sender
            doc, md = with_sender(self.sfs)
            self.assertFails(S.identity(self.sfs, self.prose, packet02.to_json(doc), md), "D")
        finally:
            S.render_prose, S.render_packet = original_prose, original_packet

    def test_arms_of_another_set_fail(self):
        other = with_fact(self.sfs, "api", statement="Do not change the public CLI.",
                          source=[{"document": "thread.md", "span": "Do not change"}])
        prose, packet_json, md = arms(other)
        self.assertFails(self.check(prose=prose), "C")
        self.assertFails(self.check(packet_json=packet_json, md=md), "D")
        self.assertEqual(S.identity(other, prose, packet_json, md)["outcome"], "PASS")

    def test_a_changed_intent_fails(self):
        self.assertFails(self.check(prose=self.prose.replace("Ship the fix.", "Ship the fix now.", 1)), "C")

    def test_an_arm_that_is_not_text_fails_without_raising(self):
        # Second check G5.
        for args in ((None, self.packet_json, self.md), (self.prose, None, self.md),
                     (self.prose, self.packet_json, 7)):
            out = S.identity(self.sfs, *args)
            self.assertEqual(out["outcome"], "FAIL")

    def test_an_invalid_set_fails_before_any_reading(self):
        out = S.identity(with_fact(self.sfs, "api", status="draft"), self.prose, self.packet_json, self.md)
        self.assertEqual(out["outcome"], "FAIL")
        self.assertTrue(all(p.startswith("SFS: ") for p in out["problems"]))

    def test_trailing_newlines_are_checked(self):
        self.assertFails(self.check(prose=self.prose + "\n"), "C")
        self.assertFails(self.check(prose=self.prose.rstrip("\n")), "C")


class ReaderTests(unittest.TestCase):
    """The two readers on their own. ``identity`` also compares each arm with its canonical
    rendering, which would hide a broken reader; these controls keep each reader check visible
    (review F18: mutants M1, M2, M3, M5, M8, M10, M11, M16 and M18 survived the first tests)."""

    def setUp(self):
        self.sfs = example()
        self.prose = S.render_prose(self.sfs)
        self.concepts = S._concepts(self.sfs)

    def packet(self, concepts=None, **settings):
        from tbs.resolver import Unit
        cs = self.concepts if concepts is None else concepts
        doc = packet02.build(Unit(cs), self.sfs["intent"], [c["id"] for c in cs], **settings)
        return packet02.to_json(doc), packet02.render_markdown(doc)

    def assertPacketRefused(self, concepts=None, words="", **settings):
        intent, facts, probs = S.parse_packet(*self.packet(concepts, **settings))
        self.assertNotEqual(probs, [])
        if words:
            self.assertTrue(any(words in p for p in probs), probs)

    def test_the_canonical_packet_reads_back(self):
        intent, facts, probs = S.parse_packet(*self.packet())
        self.assertEqual((intent, facts, probs), (self.sfs["intent"], S.rendered_facts(self.sfs), []))

    def test_concept_fields_render_packet_never_writes(self):
        for field, value in (("aliases", ["release day"]), ("constraints", ["Keep it."]),
                             ("examples", ["2026-11-10"]), ("counterexamples", ["2026-11-03"]),
                             ("relations", [{"type": "related_to", "target": "f2"}])):
            with self.subTest(field=field):
                cs = copy.deepcopy(self.concepts)
                cs[0][field] = value
                self.assertPacketRefused(cs, "not in the form")

    def test_imports_mentions_or_left_out_entries(self):
        self.assertPacketRefused(words="imports, mentions", max_concepts=2)
        from tbs.resolver import Unit
        doc = packet02.build(Unit(self.concepts), self.sfs["intent"], [c["id"] for c in self.concepts],
                             mentions=[{"kind": "unresolved", "text": "the board"}])
        probs = S.parse_packet(packet02.to_json(doc), packet02.render_markdown(doc))[2]
        self.assertTrue(any("imports, mentions" in p for p in probs), probs)

    def test_a_sender_or_receiver(self):
        # Session 9: identity now also reads the markdown back, which shows a sender line, so
        # session 5's mutant M19 (this check off) needs a control of the packet reader alone.
        for settings in ({"sender": "the CFO"}, {"receiver": "the board"}):
            with self.subTest(**settings):
                self.assertPacketRefused(words="names a sender or receiver", **settings)

    def test_ids_other_than_f1_to_fn(self):
        cs = copy.deepcopy(self.concepts)
        for n, c in enumerate(cs, 1):
            c["id"] = f"g{n}"
        self.assertPacketRefused(cs, "f1..fN")

    def test_a_kind_render_packet_never_writes(self):
        cs = copy.deepcopy(self.concepts)
        cs[0]["kind"] = "goal"
        self.assertPacketRefused(cs, "not in the form")
        cs[0]["kind"] = "constraint"
        self.assertPacketRefused(cs, "not in the form")

    def test_a_certainty_render_packet_never_writes(self):
        cs = copy.deepcopy(self.concepts)
        cs[0]["attributes"] = {"certainty": "certain", **cs[0]["attributes"]}
        self.assertPacketRefused(cs, "not in the form")

    def test_an_extra_attribute(self):
        cs = copy.deepcopy(self.concepts)
        cs[0]["attributes"]["deadline"] = "Friday"
        self.assertPacketRefused(cs, "not in the form")

    def test_markdown_that_is_not_the_packets_rendering(self):
        text, md = self.packet()
        probs = S.parse_packet(text, md.replace("- role: essential", "- role: background", 1))[2]
        self.assertIn("the markdown is not the rendering of the packet", probs)

    def test_a_packet_that_does_not_verify(self):
        doc = json.loads(self.packet()[0])
        doc["concepts"][0]["definition"] = "The release date is 2026-12-01."
        probs = S.parse_packet(json.dumps(doc), "")[2]
        self.assertTrue(probs and probs[0].startswith("the packet does not load"), probs)

    def test_prose_roles_out_of_order_or_repeated(self):
        paras = self.prose.rstrip("\n").split("\n\n")
        swapped = "\n\n".join([paras[0], paras[2], paras[1]] + paras[3:]) + "\n"
        probs = S.parse_prose(swapped)[2]
        self.assertTrue(any("out of order" in p for p in probs), probs)
        repeated = "\n\n".join(paras + [paras[2]]) + "\n"
        probs = S.parse_prose(repeated)[2]
        self.assertTrue(any("repeated or out of order" in p for p in probs), probs)

    def test_a_missing_fact_without_its_ask_line(self):
        for line in ("Query: Who signs off the release?", "Ask: "):
            with self.subTest(line=line):
                text = self.prose.replace("Ask: Who signs off the release?", line)
                probs = S.parse_prose(text)[2]
                self.assertTrue(any("expected an Ask line" in p for p in probs), probs)

    def test_the_text_must_end_with_exactly_one_newline(self):
        for text in (self.prose + "\n", self.prose.rstrip("\n")):
            with self.subTest(end=repr(text[-2:])):
                probs = S.parse_prose(text)[2]
                self.assertIn("the text must end with exactly one newline", probs)

    def test_the_canonical_prose_reads_back(self):
        self.assertEqual(S.parse_prose(self.prose),
                         (self.sfs["intent"], S.rendered_facts(self.sfs), []))


class MarkdownReadBackTests(unittest.TestCase):
    """Runner session 9: arm D's markdown, the text its receiver reads, is read back by
    ``parse_markdown`` (review F1 of research/review/c05/vnext-infra/REVIEW.md), and the review's
    F5 and F8 gaps (mutants M8 and R2, combining marks)."""

    def setUp(self):
        self.sfs = example()
        self.prose, self.packet_json, self.md = arms(self.sfs)
        self.hash = json.loads(self.packet_json)["hash"]

    def assertMarkdownRefused(self, md, words=""):
        intent, facts, probs = S.parse_markdown(md, self.hash)
        self.assertTrue(probs or facts != S.rendered_facts(self.sfs) or intent != self.sfs["intent"],
                        "the reader accepted a markdown that is not the canonical one")
        if words:
            self.assertTrue(any(words in p for p in probs), probs)
        out = S.identity(self.sfs, self.prose, self.packet_json, md)
        self.assertEqual(out["outcome"], "FAIL")

    def test_the_canonical_markdown_reads_back(self):
        self.assertEqual(S.parse_markdown(self.md, self.hash),
                         (self.sfs["intent"], S.rendered_facts(self.sfs), []))
        self.assertEqual(S.parse_markdown(self.md), (self.sfs["intent"], S.rendered_facts(self.sfs), []))

    def test_every_status_role_and_key_form_reads_back(self):
        sfs = example()
        for n, status in enumerate(("hypothetical", "rejected", "superseded", "historical")):
            sfs["facts"].append(fact(f"extra-{n}", f"Option {n} was discussed.", f"option {n}",
                                     status=status, role="background",
                                     source=[{"document": "thread.md", "span": "We said"}]))
        sfs["facts"].append(fact("second-missing", "Who pays is not known.", "payer", status="unknown",
                                 role="missing", question="Who pays?"))
        sfs = with_fact(sfs, "reviewer", key="a `f1` · term")
        sfs = with_fact(sfs, "api", key="fact sheet")        # fix check: a key starting "fact "
        doc, md = S.render_packet(sfs)
        self.assertEqual(S.parse_markdown(md, doc["hash"]), (sfs["intent"], S.rendered_facts(sfs), []))
        no_missing = copy.deepcopy(example())
        no_missing["facts"] = [f for f in no_missing["facts"] if f["role"] != "missing"]
        doc, md = S.render_packet(no_missing)
        self.assertIn("- status: **ready**", md)
        self.assertEqual(S.parse_markdown(md, doc["hash"]),
                         (no_missing["intent"], S.rendered_facts(no_missing), []))
        # Fix check (its mutant O2): an empty Clarify section under a needs_clarification status.
        empty = md.replace("- status: **ready**", "- status: **needs_clarification**").replace(
            "## Concepts", "## Clarify before acting\n\n## Concepts")
        self.assertIn("the Clarify section lists no question", S.parse_markdown(empty, doc["hash"])[2])

    def test_a_faulty_markdown_renderer_is_caught(self):
        # Review F1 and mutant R2: the byte checks compare the markdown with render_markdown's own
        # output, so only the read-back can find a fault in render_markdown itself.
        original = packet02.render_markdown
        faults = {
            "R2 certainty dropped": lambda md: md.replace("- certainty: uncertain\n", ""),
            "role lines dropped": lambda md: "".join(x for x in md.splitlines(True)
                                                     if not x.startswith("- role: ")),
            "status words dropped": lambda md: md.replace("- status: Current\n", ""),
            "Clarify section dropped": lambda md: md.replace(
                "## Clarify before acting\n- [f7] Who signs off the release?\n\n", ""),
            "a date changed": lambda md: md.replace("2026-11-10", "2026-11-17", 1),
            "a question changed": lambda md: md.replace("Who signs off the release?", "Who signs?"),
            "another hash shown": lambda md: md.replace(self.hash, "sha256:" + "0" * 64),
            "a free sentence added": lambda md: md.replace("## Concepts\n",
                                                           "## Concepts\nThe CFO approved it.\n"),
            "a key dropped": lambda md: md.replace("### reviewer `f4`", "### fact 4 `f4`"),
            "the intent changed": lambda md: md.replace("Ship the fix.", "Ship the fix today.", 1),
        }
        try:
            for name, fault in faults.items():
                with self.subTest(fault=name):
                    packet02.render_markdown = (lambda f: lambda *a, **k: f(original(*a, **k)))(fault)
                    prose, packet_json, md = arms(self.sfs)
                    self.assertNotEqual(md, self.md)
                    out = S.identity(self.sfs, prose, packet_json, md)
                    self.assertEqual(out["outcome"], "FAIL", name)
                    self.assertTrue(any(p.startswith("arm D markdown: ") for p in out["problems"]),
                                    out["problems"])
                    packet02.render_markdown = original
        finally:
            packet02.render_markdown = original

    def test_markdown_that_is_not_in_the_layout_is_refused(self):
        md = self.md
        cases = {
            "no final newline": (md[:-1], "exactly one newline"),
            "two final newlines": (md + "\n", "exactly one newline"),
            "no title": (md.replace("# TBS Packet: ", "# Packet: ", 1), "title"),
            "status line changed": (md.replace("**needs_clarification**", "**ready**"), "status line"),
            "a blank line dropped": (md.replace("\n\n## Concepts", "\n## Concepts"), ""),
            "a block renumbered": (md.replace("`f2` · term", "`f9` · term"), "heading of concept f2"),
            "a constraint shown as a term": (md.replace("`f3` · constraint", "`f3` · term"), "kind"),
            "an unknown role": (md.replace("- role: background", "- role: context"), "attribute"),
            "unknown status words": (md.replace("- status: Unknown", "- status: Not known"), "attribute"),
            "an extra attribute line": (md.replace("- role: essential\n", "- role: essential\n- note: x\n", 1),
                                        "attribute"),
            "a question for another concept": (md.replace("- [f7]", "- [f6]"), ""),
            "a question for no concept": (md.replace("- [f7]", "- [f8]"), "not a concept"),
            "a question repeated": (md.replace("- [f7] Who signs off the release?\n",
                                               "- [f7] Who signs off the release?\n" * 2), "repeated"),
            "a malformed question line": (md.replace("- [f7] ", "- f7: "), "question"),
            "an empty name": (md.replace("### reviewer `f4`", "###  `f4`"), "heading"),
            "a block split": (md.replace("Dana reviews the fix.\n", "Dana reviews the fix.\n\n"), ""),
            "a section added": (md + "\n## Notes\n- x\n", ""),
            "another hash": (md.replace(self.hash, "sha256:" + "0" * 64), "hash"),
            # added after this session's mutation check (survivors P9, P11, P13, P15, P16)
            "a heading without ###": (md.replace("### reviewer `f4`", "Re: reviewer `f4`"), "heading"),
            "a free line instead of the blank after the hash": (
                md.replace("`\n\n## Clarify", "`\nThe CFO approved it.\n## Clarify"), "lines 2 to 5"),
            "another certainty word": (md.replace("- certainty: uncertain", "- certainty: certain"),
                                       "attribute"),
            "an extra line in the Clarify section": (
                md.replace("release?\n\n## Concepts", "release?\n- note: x\n\n## Concepts"), "question"),
            "an extra line after the status line": (
                md.replace("- status: Current\n\n### release date `f2`",
                           "- status: Current\n- note: x\n\n### release date `f2`"),
                "attribute"),
            # added after the fix check (its mutants O1, O9 and O10, and its 4,301-digit label)
            "a free line instead of the blank after the title": (
                md.replace("Ship the fix.\n\n- status:", "Ship the fix.\nThe CFO approved it.\n- status:"),
                "lines 2 to 5"),
            "another status line prefix": (
                md.replace("- status: **needs_clarification**", "- state: **needs_clarification**"),
                "lines 2 to 5"),
            "another role line prefix": (md.replace("- role: essential", "- rule: essential", 1), "attribute"),
            "an upper-case role line prefix": (md.replace("- role: essential", "- ROLE: essential", 1),
                                               "attribute"),
            "an upper-case status attribute prefix": (md.replace("- status: Current", "- STATUS: Current", 1),
                                                      "attribute"),
            "a heading named fact 99 for f3": (md.replace("### fact 3 `f3`", "### fact 99 `f3`"), ""),
            "a Clarify label of 5000 digits": (md.replace("- [f7]", "- [f" + "1" * 5000 + "]"),
                                               "not a concept read here"),
        }
        for name, (text, words) in cases.items():
            with self.subTest(case=name):
                self.assertNotEqual(text, md)
                self.assertMarkdownRefused(text, words)
        self.assertEqual(S.parse_markdown(None)[2], ["the markdown is not text"])
        for text in ("", "\n", "# TBS Packet: \n", "# TBS Packet: x\n"):
            with self.subTest(text=text):
                self.assertNotEqual(S.parse_markdown(text)[2], [])

    def test_a_packet_json_with_a_huge_integer_fails_without_raising(self):
        # Narrow check FY1: json.loads raises a plain ValueError for an integer of more than
        # sys.get_int_max_str_digits() digits, which parse_packet did not catch.
        huge = self.packet_json.replace('"schema"', '"x": 1' + "0" * 5000 + ', "schema"', 1)
        self.assertNotEqual(huge, self.packet_json)
        intent, facts, probs = S.parse_packet(huge, self.md)
        self.assertTrue(probs and probs[0].startswith("the packet does not load"), probs)
        out = S.identity(self.sfs, self.prose, huge, self.md)
        self.assertEqual(out["outcome"], "FAIL")
        self.assertTrue(any(p.startswith("arm D: the packet does not load") for p in out["problems"]),
                        out["problems"])

    def repacked(self, edit):
        """The canonical packet with ``edit`` applied to its first concept and both digests recomputed,
        so ``packet02.load`` checks it as a sound packet."""
        doc = copy.deepcopy(json.loads(self.packet_json))
        edit(doc["concepts"][0])
        doc["concepts"][0]["hash"] = concept_digest(doc["concepts"][0])
        doc["hash"] = packet02.packet_digest(doc)
        return packet02.to_json(doc)

    def test_a_digest_valid_packet_with_wrong_field_types_fails_without_raising(self):
        # Fix check vnext-infra-fixes3 F1: packet02.load checks digests, not field types, so
        # render_markdown, outside the try, raised AttributeError for a list of attributes.
        bad = self.repacked(lambda c: c.__setitem__("attributes", []))
        packet02.load(bad)  # the premise: load accepts it
        self.assertEqual(S.parse_packet(bad, self.md)[2],
                         ["concept 'f1': attributes must be an object with text keys"])
        for field, value in (("attributes", "x"), ("attributes", 1), ("attributes", None),
                             ("definition", 1), ("definition", []), ("definition", None)):
            with self.subTest(field=field, value=value):
                text = self.repacked(lambda c: c.__setitem__(field, value))
                self.assertNotEqual(S.parse_packet(text, self.md)[2], [])
                self.assertEqual(S.identity(self.sfs, self.prose, text, self.md)["outcome"], "FAIL")

    def test_the_concept_type_check(self):
        # Fix check vnext-infra-fixes3 F1: each field type parse_packet and render_markdown rely on.
        doc = json.loads(self.packet_json)
        self.assertEqual(S._concept_type_problems(doc), [])
        for field, value in (("kind", None), ("name", 7), ("id", 3), ("definition", 2),
                             ("open_questions", "q"), ("open_questions", [1]), ("attributes", {1: "a"})):
            with self.subTest(field=field, value=value):
                d = copy.deepcopy(doc)
                d["concepts"][0][field] = value
                self.assertEqual(len(S._concept_type_problems(d)), 1, S._concept_type_problems(d))
        self.assertEqual(S._concept_type_problems({"concepts": {}}), ["the packet's concepts are not a list"])
        self.assertEqual(S._concept_type_problems([]), ["the packet's concepts are not a list"])
        self.assertEqual(S._concept_type_problems({"concepts": [3]}), ["concept 0 is not an object"])

    def test_a_reader_fault_is_a_problem_not_an_exception(self):
        # Fix check vnext-infra-fixes3 F1: the last guard around the read-back.
        with mock.patch.object(packet02, "render_markdown", side_effect=AttributeError("x")):
            probs = S.parse_packet(self.packet_json, self.md)[2]
        self.assertEqual(probs, ["the packet is not in the form render_packet writes (AttributeError)"])

    def test_a_deeply_nested_attribute_fails_without_raising(self):
        # Fix check vnext-infra-fixes3 F2: packet02.load raises RecursionError for it (mutant X1).
        nested: list = []
        for _ in range(3000):
            nested = [nested]
        deep = self.repacked(lambda c: c["attributes"].__setitem__("deep", nested))
        probs = S.parse_packet(deep, self.md)[2]
        self.assertTrue(probs and probs[0].startswith("the packet does not load"), probs)
        self.assertEqual(S.identity(self.sfs, self.prose, deep, self.md)["outcome"], "FAIL")

    def test_values_outside_json_fail_without_raising(self):
        # Fix check vnext-infra-fixes3 F3: keys that are not text, and arm texts that are not text.
        top = dict(self.sfs)
        top[1] = "a"
        self.assertEqual(S.problems(top), ["SFS field names must be text"])
        self.assertEqual(S.identity(top, self.prose, self.packet_json, self.md)["outcome"], "FAIL")
        fact = copy.deepcopy(self.sfs)
        fact["facts"][0][2] = "x"
        self.assertTrue(any(p.endswith(": field names must be text") for p in S.problems(fact)), S.problems(fact))
        src = copy.deepcopy(self.sfs)
        src["facts"][0]["source"] = [{"document": "thread.md", "span": "0-5", 3: "x"}]
        self.assertTrue(any(p.endswith("source 0 must be {document, span}") for p in S.problems(src)),
                        S.problems(src))
        for args in ((None, self.md), (self.packet_json, None), (7, 8)):
            with self.subTest(args=args):
                self.assertEqual(S.parse_packet(*args)[2], ["the packet JSON and its markdown must be text"])

    def test_markdown_like_statements_are_read_by_position(self):
        # Review F2, recorded for the founder (preregistration §12 items 18 and 19): a statement
        # shaped like a heading or an attribute line is read back as the statement it is, so the
        # check passes, while a reader that takes each line by its markdown form sees 8 headings
        # for 7 facts. Whether to refuse such statements or render them otherwise is not decided
        # here.
        sfs = with_fact(example(), "api", statement="### budget cap `f9` · constraint")
        sfs = with_fact(sfs, "reviewer", statement="- status: Rejected, do not use. Dana reviews the fix.")
        self.assertEqual(S.problems(sfs), [])
        prose, packet_json, md = arms(sfs)
        self.assertEqual(S.identity(sfs, prose, packet_json, md)["outcome"], "PASS")
        self.assertEqual(S.parse_markdown(md)[1], S.rendered_facts(sfs))
        self.assertEqual(sum(1 for line in md.splitlines() if line.startswith("### ")), 8)
        self.assertEqual(sum(1 for line in md.splitlines() if line.startswith("- status: ")), 9)

    def test_a_missing_fact_grounds_no_inference(self):
        # Review F5, mutant M8 (selected_fact_set.py, _grounded): a missing fact counts as no
        # grounding even when it cites a source.
        sfs = with_fact(example(), "approver", source=[{"document": "answers.md", "span": "Q: Who reviews?"}])
        self.assertEqual(S.problems(sfs), [])
        sfs = with_fact(sfs, "days", derived_from=["approver"])
        self.assertTrue(any("'days' has no source and is not derived only from facts that rest on "
                            "sources" in p for p in S.problems(sfs)), S.problems(sfs))

    def test_combining_marks_belong_to_the_word(self):
        # Review F8: str.isalnum is false for a combining mark, so "Dana" used to occur in "Dana"
        # followed by U+0301 (a different, accented word).
        acute = chr(0x301)
        self.assertFalse(S.occurs("cafe", "cafe" + acute + " ok"))
        self.assertFalse(S.occurs("ana", "D" + "ana reviews"))
        self.assertTrue(S.occurs("cafe" + acute, "cafe" + acute + " ok"))
        for mark in (chr(0x903), chr(0x488)):      # fix check O13: spacing (Mc) and enclosing (Me)
            self.assertFalse(S.occurs("Dana", "Dana" + mark + " reviews"))
        self.assertTrue(S.occurs("-5", "a-5"))     # fix check O5: a value that opens with a
        self.assertTrue(S.occurs("5-", "5-a"))     # non-word character needs no boundary there
        self.assertTrue(S.occurs("Dana", "Ask Dana, then ship."))
        self.assertTrue(S.occurs("2026-11-10", "is now 2026-11-10."))
        sfs = with_fact(example(), "reviewer", statement="Dana" + acute + " reviews the fix.")
        self.assertIn("fact 'reviewer': value must occur verbatim in statement", S.problems(sfs))
        sfs = with_fact(example(), "reviewer", value="Dan")
        self.assertIn("fact 'reviewer': value must occur verbatim in statement", S.problems(sfs))


# The digest of example() when this file was written (runner session 5, Cycle 05).
PINNED_EXAMPLE_DIGEST = "sha256:0b62a46d2282a6eb5e641e530183af1e2db1229afccf86032ff82e3af081c2c0"


if __name__ == "__main__":
    unittest.main()
