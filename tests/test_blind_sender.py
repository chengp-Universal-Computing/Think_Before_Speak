import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from research.benchmarks import blind_sender as bs
from research.benchmarks import work_order as wo
from tests.test_work_order import task

CONCEPTS = [
    {"id": "worker-count", "name": "Worker count", "kind": "decision",
     "definition": "Run 14 workers at launch.", "counterexamples": ["11 workers (superseded)"],
     "relations": [["depends_on", "instance-type"]]},
    {"id": "instance-type", "name": "Instance type", "kind": "entity", "definition": "c7g.2xlarge."},
]
NOTE = ("Hi! Launch config notes: we settled on 14 workers (not 11, that was the first plan). "
        "Each worker handles 40 rps against a 560 rps peak. " + "Padding words here. " * 30)


class TestBlindSender(unittest.TestCase):
    def test_materials_hide_checks_and_reference(self):
        m = bs.materials(task())
        self.assertEqual(sorted(m), ["task", "thread", "work_order"])
        blob = json.dumps(m)
        for leak in ("any_of", "reference", "workers: 14", "trap"):
            self.assertNotIn(leak, blob)

    def test_briefs_name_kinds_and_never_mention_checks(self):
        self.assertIn("decision", bs.BRIEF_TBS)
        self.assertIn("depends_on", bs.BRIEF_TBS)
        for brief in (bs.BRIEF_TBS, bs.BRIEF_NL):
            self.assertNotIn("check", brief.lower())
            self.assertIn("will NOT see the chat thread", brief)

    def test_validate_concepts(self):
        self.assertEqual(bs.validate_concepts(CONCEPTS), [])
        cases = {
            "relates to unknown": lambda s: s[0].update(relations=[["depends_on", "nope"]]),
            "kind": lambda s: s[1].update(kind="widget"),
            "duplicate concept id": lambda s: s[1].update(id="worker-count"),
            "unknown fields": lambda s: s[1].update(colour="red"),
            "[type, target] pairs": lambda s: s[0].update(relations=["depends_on"]),
            "definition is empty": lambda s: s[1].update(definition=" "),
        }
        for want, fn in cases.items():
            specs = json.loads(json.dumps(CONCEPTS))
            fn(specs)
            with self.subTest(want):
                self.assertTrue(any(want in i for i in bs.validate_concepts(specs)), bs.validate_concepts(specs))
        self.assertEqual(bs.validate_concepts([]), ["concepts must be a non-empty list"])

    def test_scrub_hashes(self):
        self.assertEqual(bs.scrub_hashes("- hash: `sha256:d35a6b01` and 14 workers"), "- hash: `[hash]` and 14 workers")
        # an unscrubbed hash can fake a stated value: '...a6b...' holds a standalone 6
        t = task()
        self.assertEqual(bs.fidelity(t, "sha256:a6b")["forbidden_mentioned"], ["k3"])
        self.assertEqual(bs.fidelity(t, bs.scrub_hashes("sha256:a6b"))["forbidden_mentioned"], [])
        for intent in ("x", "y", "Write the launch config", "zz top"):   # different packet hashes
            res = bs.check_handoffs([t], {"W1": {"nl": NOTE, "tbs": {"intent": intent, "concepts": CONCEPTS}}})
            self.assertEqual(res["tasks"]["W1"]["tbs_md"]["forbidden_mentioned"], ["k2"], intent)

    def test_render_and_fidelity(self):
        md = bs.render_tbs_md("W1", {"intent": "Write the launch config", "concepts": CONCEPTS})
        self.assertIn("c7g.2xlarge", md)
        f = bs.fidelity(task(), bs.scrub_hashes(md))
        self.assertEqual((f["required"], f["required_stated"], f["missing"]), (3, 2, ["k5"]))
        self.assertEqual(f["forbidden_mentioned"], ["k2"])      # named as a counterexample: reported only
        self.assertEqual(bs.fidelity(task(), NOTE)["missing"], ["k4"])

    def test_budget_is_in_both_briefs_and_counted_on_content(self):
        for brief in (bs.brief_tbs(250), bs.brief_nl(250)):
            self.assertIn("at most 250 words", brief)
        self.assertIn(f"at most {bs.BUDGET_WORDS} words", bs.BRIEF_TBS)
        h = {"intent": "Write the launch config", "concepts": CONCEPTS}
        # intent 4 + "Worker count" 2 + definition 5 + counterexample 3 + "Instance type" 2 + definition 1
        self.assertEqual(bs.content_words(h), 17)
        h2 = {"intent": "x", "concepts": [{"id": "a", "name": "A", "kind": "term", "definition": "d",
                                           "attributes": {"k": "two words"}, "examples": ["e f", "g"]}]}
        self.assertEqual(bs.content_words(h2), 1 + 1 + 1 + 2 + 3)
        res = bs.check_handoffs([task()], {"W1": {"nl": NOTE, "tbs": h}}, budget=16)
        self.assertEqual(res["over_budget"], [f"W1: nl {len(NOTE.split())} words > 16", "W1: tbs 17 content words > 16"])
        self.assertTrue(res["ok"])                      # over budget is reported, not an issue
        self.assertEqual(bs.check_handoffs([task()], {"W1": {"nl": NOTE, "tbs": h}})["over_budget"], [])

    def test_merge_reads_sender_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d / "W1.nl.md").write_text(NOTE)
            handoffs, problems = bs.merge([task()], d)
            self.assertEqual(problems, ["missing W1.tbs.json"])
            (d / "W1.tbs.json").write_text("{not json")
            self.assertTrue(bs.merge([task()], d)[1][0].startswith("W1.tbs.json: not JSON"))
            (d / "W1.tbs.json").write_text(json.dumps({"intent": "x", "concepts": CONCEPTS}))
            handoffs, problems = bs.merge([task()], d)
            self.assertEqual((problems, handoffs["W1"]["nl"], len(handoffs["W1"]["tbs"]["concepts"])), ([], NOTE, 2))

    def test_check_handoffs_cli(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            tasks = Path(tmp) / "tasks.json"
            tasks.write_text(json.dumps({"schema": wo.SCHEMA, "tasks": [task()]}))
            h = Path(tmp) / "handoffs.json"
            h.write_text(json.dumps({"W1": {"nl": NOTE, "tbs": {"intent": "x", "concepts": CONCEPTS}}}))
            self.assertEqual(bs.main(["check", "--tasks", str(tasks), "--handoffs", str(h)]), 0)
            res = bs.check_handoffs(wo.load_tasks(tasks), json.loads(h.read_text()))
            self.assertEqual(res["tasks"]["W1"]["tbs_md"]["concepts"], 2)
            self.assertEqual(res["tasks"]["W1"]["nl"]["required_stated"], 2)
            h.write_text(json.dumps({"W1": {"nl": "too short", "tbs": {"intent": "x", "concepts": []}}}))
            self.assertEqual(bs.main(["check", "--tasks", str(tasks), "--handoffs", str(h)]), 2)
            out = Path(tmp) / "materials"
            self.assertEqual(bs.main(["prepare", "--tasks", str(tasks), "--out", str(out)]), 0)
            self.assertEqual(sorted(p.name for p in out.iterdir()), ["BRIEF_NL.md", "BRIEF_TBS.md", "W1.json"])


if __name__ == "__main__":
    unittest.main()
