"""Linker v2 (tbs/candidates/linker_v2.py) and its compile function (EXP-0045)."""

import unittest
from pathlib import Path

from tbs import linker as v1
from tbs import packet02
from tbs.candidates import linker_v2 as v2
from tbs.candidates import packet02_linker_v2
from tbs.resolver import Unit

ROOT = Path(__file__).resolve().parent.parent


def ws(*concepts):
    return [{"id": c[0], "name": c[1], "aliases": list(c[2:]), "definition": "means " + c[0]} for c in concepts]


def kinds(text, concepts):
    return [(e.kind, e.text, [k[1] for k in e.candidates]) for e in v2.link(text, concepts)]


class DescriptionTest(unittest.TestCase):
    def test_a_description_links_a_concept_whose_name_shares_two_words(self):
        c = ws(("full-crf-sdv-sample", "Full-CRF SDV sample"), ("key-data-sdv", "Key data 100% SDV"))
        got = kinds("Build in the SDV sample we settled on after the review.", c)
        self.assertEqual(got[0], ("linked", "the SDV sample", ["full-crf-sdv-sample"]))
        self.assertEqual(v1.primaries(v1.link("Build in the SDV sample we settled on.", c)), [])

    def test_the_source_phrase_of_a_referential_description_is_never_linked(self):
        c = ws(("incident-review", "Incident review"))
        got = kinds("Use the retry limit from the incident review.", c)
        self.assertEqual(got, [("unresolved", "the retry limit", [])])
        self.assertIn("linked", [e.kind for e in v1.link("Use the retry limit from the incident review.", c)])

    def test_a_linked_description_covers_its_tail(self):
        c = ws(("maintenance-window", "Maintenance window"), ("windowplan", "WindowPlan scheduler", "WindowPlan"))
        got = kinds("Draft the maintenance window rules for WindowPlan before Thursday.", c)
        self.assertEqual(got, [("linked", "the maintenance window rules", ["maintenance-window"])])
        self.assertEqual(kinds("Load it into WindowPlan.", c), [("linked", "WindowPlan", ["windowplan"])])

    def test_a_name_before_a_past_verb_ends_the_head(self):
        c = ws(("hotel-cap", "Hotel cap limit"), ("marta", "Marta"))
        got = kinds("Use the hotel limit Marta updated.", c)
        self.assertEqual(got, [("linked", "the hotel limit", ["hotel-cap"])])

    def test_a_one_word_head_links_only_in_a_referential_description(self):
        c = ws(("visit-dates", "Visit dates"))
        self.assertEqual(kinds("Use the dates Luis moved us to.", c)[0], ("linked", "the dates", ["visit-dates"]))
        self.assertEqual(kinds("Check the dates.", c), [])

    def test_a_tie_is_ambiguous(self):
        c = ws(("farm-outage-cap", "Farm outage cap"), ("string-outage-cap", "String outage cap"))
        got = kinds("Keep the outage cap from the review.", c)
        self.assertEqual(got, [("ambiguous", "the outage cap", ["farm-outage-cap", "string-outage-cap"])])

    def test_one_shared_word_is_not_enough(self):
        c = ws(("window-length-rule", "Minimum window length rule"), ("open-points", "Open points: visibility"))
        self.assertEqual(kinds("Add the visibility minimum Tom agreed with the vendor.", c),
                         [("unresolved", "the visibility minimum", [])])

    def test_references_are_masked_as_in_v1(self):
        c = ws(("sdv-sample", "SDV sample"))
        self.assertEqual(kinds("Use [[sdv-sample]] as agreed.", c), [])

    def test_entries_are_v1_entries(self):
        c = ws(("sdv-sample", "Full-CRF SDV sample"))
        entries = v2.link("Use the SDV sample from the review.", c)
        self.assertTrue(all(isinstance(e, v1.Entry) for e in entries))
        self.assertEqual(v2.primaries(entries), [((), "sdv-sample")])
        self.assertEqual(v2.questions(entries), [])
        self.assertEqual(v2.VERSION, "linker-v2")

    def test_deterministic(self):
        c = ws(("a-b", "Alpha beta"), ("c-d", "Gamma delta"))
        text = "Use the alpha beta from the gamma delta review, and the gamma delta."
        self.assertEqual(v2.link(text, c), v2.link(text, list(reversed(c))))


class CompileTest(unittest.TestCase):
    def test_the_packet_loads_and_uses_v2s_primaries(self):
        unit = Unit(ws(("full-crf-sdv-sample", "Full-CRF SDV sample"), ("other", "Other thing")))
        msg = "Build in the SDV sample we settled on, and the pharmacy time Meera confirmed."
        doc = packet02_linker_v2.compile_message(msg, unit)
        self.assertEqual(doc["primary"], ["full-crf-sdv-sample"])
        self.assertEqual([m["kind"] for m in doc["mentions"]], ["unresolved"])
        self.assertEqual(packet02.load(packet02.to_json(doc))["hash"], doc["hash"])
        self.assertEqual(packet02.compile_message(msg, unit)["primary"], [])

    def test_the_module_reads_no_file_and_no_research_code(self):
        for rel in ("tbs/candidates/linker_v2.py", "tbs/candidates/packet02_linker_v2.py"):
            src = (ROOT / rel).read_text(encoding="utf-8")
            self.assertNotIn("import research", src)
            self.assertNotIn("from research", src)
            self.assertNotIn("open(", src)


if __name__ == "__main__":
    unittest.main()
