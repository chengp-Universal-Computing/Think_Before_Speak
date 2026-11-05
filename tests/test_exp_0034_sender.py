"""EXP-0034 arm 3S: the sender's reply becomes a workspace that linker v1 and the closure compile."""

from __future__ import annotations

import json
import unittest

from research.experiments.exp_0034_sender import parse_sender_reply
from tbs import packet02
from tbs.resolver import Unit

GOOD = [
    {"id": "loan-period", "name": "Loan period", "kind": "decision",
     "definition": "The standard loan period is 21 days (14 days until May).", "aliases": ["standard loan period"],
     "relations": [{"type": "depends_on", "target": "member", "note": "per member"},
                   {"type": "related_to", "target": "nowhere", "note": "dangling"}]},
    {"id": "member", "name": "Member", "kind": "entity", "definition": "A registered library member."},
]


class SenderReplyTest(unittest.TestCase):
    def test_a_fenced_list_parses_and_dangling_relations_are_dropped(self):
        r = parse_sender_reply("```json\n" + json.dumps(GOOD) + "\n```")
        self.assertTrue(r["ok"], r)
        self.assertEqual([c["id"] for c in r["concepts"]], ["loan-period", "member"])
        self.assertEqual(r["dropped_relations"], 1)
        self.assertEqual([x["target"] for x in r["concepts"][0]["relations"]], ["member"])

    def test_bad_objects_and_duplicates_are_dropped_and_counted(self):
        reply = GOOD + [{"id": "Bad Id", "name": "x"}, {"id": "member", "name": "Again"}, "text",
                        {"id": "extra", "name": "E", "colour": "red"}]
        r = parse_sender_reply("Here are my notes:\n" + json.dumps(reply) + "\nDone.")
        self.assertTrue(r["ok"])
        self.assertEqual(r["objects"], 6)
        self.assertEqual(r["dropped_invalid"], 3)     # bad id, a string, an unknown field
        self.assertEqual(r["dropped_duplicate"], 1)
        self.assertEqual(len(r["concepts"]), 2)

    def test_rejected_only_when_nothing_survives(self):
        self.assertFalse(parse_sender_reply("no list here")["ok"])
        self.assertFalse(parse_sender_reply("[not json")["ok"])
        r = parse_sender_reply(json.dumps([{"id": "Bad Id", "name": "x"}]))
        self.assertFalse(r["ok"])
        self.assertEqual(r["error"], "no concept survived")

    def test_the_workspace_compiles_through_linker_v1(self):
        r = parse_sender_reply(json.dumps(GOOD))
        doc = packet02.compile_message("Please use the loan period from the policy.", Unit(r["concepts"]))
        self.assertIn("loan-period", [c["id"] for c in doc["concepts"]])
        self.assertIn("21 days", packet02.render_markdown(doc))


if __name__ == "__main__":
    unittest.main()
