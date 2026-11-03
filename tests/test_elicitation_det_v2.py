"""Tests for the deterministic elicitor candidate det_v2 (tbs/candidates/elicitation_det_v2.py).

The examples are written for these tests; none is taken from a benchmark file.
"""

import unittest

from tbs.candidates import elicitation_det_v2 as d2
from tbs.elicitation import ElicitationResult


def spans(text, kind=None):
    return [a.span for a in d2.elicit(text).ambiguities if kind is None or a.kind == kind]


class TestAcronyms(unittest.TestCase):
    def test_sql_http_and_common_abbreviations_are_known(self):
        text = ("Run SELECT id FROM orders WHERE status IS NOT NULL ORDER BY id DESC, then call "
                "GET /v1/orders with the HMAC header; rotate the RSA key and check the TTL.")
        self.assertEqual(spans(text, "undefined_acronym"), [])

    def test_internal_abbreviation_is_flagged_once(self):
        self.assertEqual(spans("Rerun the PXR job and attach the PXR log.", "undefined_acronym"), ["PXR"])

    def test_inline_definition_and_code_are_skipped(self):
        self.assertEqual(spans("The Weekly Ops Digest (WOD) goes out Monday; send the WOD.", "undefined_acronym"), [])
        self.assertEqual(spans("Set `ZQX_MODE=1` and run `make ZQX`.", "undefined_acronym"), [])

    def test_two_letter_tokens_are_skipped(self):
        self.assertEqual(spans("Ask HR to update the PO.", "undefined_acronym"), [])


class TestVague(unittest.TestCase):
    def test_comparative_without_number_is_flagged(self):
        self.assertIn("faster", spans("Can someone make the import faster before 2.4 ships?", "vague"))

    def test_comparative_with_linked_number_is_not_flagged(self):
        self.assertEqual(spans("Make the import faster than 30 seconds.", "vague"), [])
        self.assertEqual(spans("We need a 3x faster import.", "vague"), [])

    def test_enough_and_degree_adverbs(self):
        self.assertIn("stable enough", spans("Ship it once the build is stable enough for the beta.", "vague"))
        self.assertIn("sharply", spans("Alert me if signups fall sharply over the weekend.", "vague"))
        self.assertEqual(spans("Keep it short enough to read on a phone.", "vague"), [])

    def test_quality_word_needs_a_requirement_frame(self):
        self.assertIn("snappy", spans("The settings page should feel snappy.", "vague"))
        self.assertEqual(spans("Use a simple average of the daily totals.", "vague"), [])

    def test_bare_quantity_and_urgency_words_are_not_flagged(self):
        self.assertEqual(spans("Add a few log lines and quickly check the output asap.", "vague"), [])

    def test_goal_verb_only_when_alone_in_its_sentence(self):
        self.assertEqual(spans("Please polish the onboarding copy.", "vague"), ["polish"])
        self.assertEqual(spans("Speed up the search page so it is fast enough for the demo.", "vague"),
                         ["fast enough"])


class TestPlaceholdersAndReferences(unittest.TestCase):
    def test_template_slots(self):
        got = spans("Hi {{first_name}}, your trial ends on [DATE]; contact <owner> within N days.", "placeholder")
        self.assertEqual(got, ["{{first_name}}", "[DATE]", "<owner>", "N days"])

    def test_code_syntax_is_not_a_placeholder(self):
        text = "Route `GET /items/<id>` to the handler and match `[a-z]+`; return [] when empty."
        self.assertEqual(spans(text, "placeholder"), [])

    def test_references_to_other_peoples_decisions(self):
        self.assertIn("the limit Priya gave us", spans("Keep the export under the limit Priya gave us.", "dangling_reference"))
        self.assertIn("whatever we agreed", spans("Format the dates per whatever we agreed.", "dangling_reference"))
        self.assertIn("per our call", spans("Set the flags per our call.", "dangling_reference"))

    def test_named_content_with_like_we_agreed_is_not_a_reference(self):
        self.assertEqual(spans("Use the main Redis cluster like we agreed.", "dangling_reference"), [])

    def test_bare_the_same_is_not_flagged(self):
        self.assertEqual(spans("Use the same timeout as the payments client.", "dangling_reference"), [])


class TestLimitsAndPronouns(unittest.TestCase):
    def test_unquantified_limit_gets_short_span(self):
        self.assertEqual(spans("Finish the migration before the freeze deadline.", "unquantified"),
                         ["the freeze deadline"])
        self.assertEqual(spans("Finish the migration before the deadline on Friday.", "unquantified"), [])
        self.assertEqual(spans("Respect the rate limit when you page through results.", "unquantified"), [])

    def test_opening_pronoun(self):
        self.assertEqual(spans("Can you fix it?", "dangling_reference"), ["it"])
        self.assertEqual(spans("It would be great to add retries to the uploader.", "dangling_reference"), [])
        self.assertEqual(spans("This endpoint times out.", "dangling_reference"), [])
        self.assertEqual(spans("This is wrong for empty lists:\nreturn xs[0]", "dangling_reference"), [])
        self.assertEqual(spans("Engineers lose drafts when they go offline.", "dangling_reference"), [])


class TestInterface(unittest.TestCase):
    def test_same_result_type_and_ready_text(self):
        res = d2.elicit("Add a NOT NULL constraint to users.email in migration 0042.")
        self.assertIsInstance(res, ElicitationResult)
        self.assertTrue(res.ready, [a.to_dict() for a in res.ambiguities])

    def test_defined_terms_suppress_issues(self):
        self.assertEqual(spans("Rerun the PXR job."), ["PXR"])
        self.assertEqual(d2.elicit("Rerun the PXR job.", defined_terms={"PXR"}).ambiguities, [])

    def test_deterministic(self):
        text = "Make it faster and send it to the vendor by the cutoff."
        self.assertEqual([a.to_dict() for a in d2.elicit(text).ambiguities],
                         [a.to_dict() for a in d2.elicit(text).ambiguities])


if __name__ == "__main__":
    unittest.main()
