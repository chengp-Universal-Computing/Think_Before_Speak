import unittest

from research.benchmarks.paired_handoff import TASKS_V2, build_packet, load_tasks, render_arm
from tbs.candidates.compact_render import render_compact
from tbs.composer import Composer
from tbs.concept import Concept, Relation
from tbs.workspace import Workspace


def _evidence(task):
    items = [ev for q in task["questions"] for ev in q.get("evidence", []) + q.get("trap_evidence", [])]
    return items + [ev for c in task.get("clarifications", []) for ev in c.get("evidence", [])]


class CompactRenderTests(unittest.TestCase):
    def setUp(self):
        self.tasks = load_tasks(TASKS_V2)

    def test_parity_holds_on_every_v2_task(self):
        for t in self.tasks:
            text = render_compact(build_packet(t)).lower()
            missing = [ev for ev in _evidence(t) if ev.lower() not in text]
            self.assertEqual(missing, [], t["id"])

    def test_every_field_of_every_concept_is_kept(self):
        for t in self.tasks:
            pkt = build_packet(t)
            text = render_compact(pkt)
            for c in pkt.concepts:
                for piece in [c.name, c.definition, *c.constraints, *c.examples, *c.counterexamples,
                              *[str(v) for k, v in c.attributes.items() if k != "answers"]]:
                    self.assertIn(piece.rstrip("."), text, (t["id"], c.id))

    def test_structure_is_dropped_and_text_is_shorter_than_markdown(self):
        for t in self.tasks:
            pkt = build_packet(t)
            compact, md = render_compact(pkt), render_arm(t, "tbs_md")
            self.assertNotIn("sha256:", compact)
            self.assertFalse(any(line.startswith("#") for line in compact.splitlines()))
            self.assertNotIn("`", compact)
            self.assertLess(len(compact), len(md), t["id"])
            self.assertLess(len(compact.split()), len(md.split()), t["id"])

    def test_deterministic_and_markdown_unchanged(self):
        t = self.tasks[0]
        md_before = render_arm(t, "tbs_md")
        self.assertEqual(render_compact(build_packet(t)), render_compact(build_packet(t)))
        self.assertEqual(render_arm(t, "tbs_md"), md_before)

    def test_relations_use_names_and_open_questions_show_when_not_ready(self):
        ws = Workspace(name="t")
        ws.add(Concept.new("Rate limit", kind="constraint", definition="60 rps per merchant"))
        ws.add(Concept.new("Rollout", kind="goal", definition="Ship v2 to 2% first",
                           relations=[Relation("depends_on", "rate-limit"),
                                      Relation("depends_on", "missing-id", note="owner unknown")],
                           open_questions=["Who approves stage 2?"],
                           attributes={"answers": {"Which flag?": "payouts_v2_enabled"},
                                       "acceptance_case": "BILL-1"}))
        pkt = Composer(ws).compose("Hand off the rollout", ["rollout"])
        text = render_compact(pkt)
        self.assertIn("Not ready. Clarify before acting:\n- Rollout: Who approves stage 2?", text)
        self.assertIn("Depends on: Rate limit; missing-id (owner unknown).", text)
        self.assertIn("Clarified: Which flag? -> payouts_v2_enabled.", text)
        self.assertIn("Acceptance case: BILL-1.", text)
        self.assertIn("Rate limit (constraint, context): 60 rps per merchant.", text)   # one-hop context
        self.assertIn("Notes: `rollout` depends_on `missing-id`", text)   # composer notes kept verbatim

    def test_product_method_reproduces_the_evaluated_renderings(self):
        """The adopted ConceptPacket.render_compact gives byte-identical text on the 24 EXP-0017
        packets to the candidate that was evaluated (digest recorded before the move)."""
        import hashlib
        from research.experiments import exp_0017 as x
        h = hashlib.sha256()
        for p in x.load_packets():
            pkt = build_packet({"id": p["task"], "intent": p["packet"]["intent"], "concepts": p["packet"]["concepts"]})
            self.assertEqual(render_compact(pkt), pkt.render_compact())
            h.update(p["key"].encode() + b"\0" + pkt.render_compact().encode() + b"\0")
        self.assertEqual(h.hexdigest(), "9438d93758a47be6f552b07b58b7c4f76b3d1dd710bcb06047f119d90547f328")

    def test_context_concepts_are_tagged(self):
        ws = Workspace(name="t")
        ws.add(Concept.new("Rate limit", kind="constraint", definition="60 rps per merchant"))
        ws.add(Concept.new("Rollout", kind="goal", definition="Ship v2",
                           relations=[Relation("depends_on", "rate-limit")]))
        text = Composer(ws).compose("Hand off the rollout", ["rollout"]).render_compact()
        self.assertIn("Rollout (goal): Ship v2.", text)
        self.assertIn("Rate limit (constraint, context): 60 rps per merchant.", text)

    def test_each_counterexample_and_example_carries_its_own_label(self):
        ws = Workspace(name="t")
        ws.add(Concept.new("Escalation", kind="decision", definition="primary, secondary, ic",
                           counterexamples=["payments-secondary", "payments-em", "fraud-primary: remove"],
                           examples=["page primary first", "then secondary"]))
        text = render_compact(Composer(ws).compose("Write the policy", ["escalation"]))
        self.assertIn("Not: payments-secondary. Not: payments-em. Not: fraud-primary: remove.", text)
        self.assertIn("Example: page primary first. Example: then secondary.", text)


if __name__ == "__main__":
    unittest.main()
