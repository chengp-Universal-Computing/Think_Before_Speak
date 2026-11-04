import unittest

from research.benchmarks import blind_sender as bs
from research.experiments import exp_0018_explore as x


def packet(extra):
    return {"intent": "do it", "concepts": [
        {"id": "trigger", "name": "Trigger", "kind": "constraint", "definition": "5xx above 1% for 5 minutes",
         **extra},
        {"id": "board", "name": "Board", "kind": "entity", "definition": "the Grafana board"}]}


class RepairTest(unittest.TestCase):
    def test_relation_named_field_moves_into_relations(self):
        p = packet({"measured_by": [["measured_by", "board"]]})
        self.assertIn("unknown fields", bs.packet_issues(p)[0])
        fixed, notes = x.repair_relations(p)
        self.assertEqual(bs.packet_issues(fixed), [])
        self.assertEqual(fixed["concepts"][0]["relations"], [["measured_by", "board"]])
        self.assertEqual(notes, ["trigger: moved measured_by into relations"])
        self.assertIn("measured_by", p["concepts"][0])                 # the input is not modified

    def test_bare_targets_and_refusals(self):
        fixed, _ = x.repair_relations(packet({"depends_on": "board"}))
        self.assertEqual(fixed["concepts"][0]["relations"], [["depends_on", "board"]])
        kept, notes = x.repair_relations(packet({"depends_on": ["nowhere"]}))   # unknown target: left alone
        self.assertEqual(notes, [])
        self.assertTrue(bs.packet_issues(kept))
        kept2, notes2 = x.repair_relations(packet({"owner": "sam"}))             # not a relation type
        self.assertEqual(notes2, [])

    def test_drop_unknown(self):
        fixed, notes = x.drop_unknown(packet({"owner": "sam"}))
        self.assertEqual(bs.packet_issues(fixed), [])
        self.assertEqual(notes, ["trigger: dropped ['owner']"])


if __name__ == "__main__":
    unittest.main()
