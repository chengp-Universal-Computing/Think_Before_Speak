"""The cross_context_v2 brief generator (draft plan; nothing is frozen until EXP-0034 registers it)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from research.experiments import exp_0034_briefs as eb

V1 = Path(__file__).resolve().parent.parent / "research" / "benchmarks" / "cross_context_v1"


class BriefTest(unittest.TestCase):
    def test_plan_shape(self):
        ids = [t for t, _, _ in eb.PLAN]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(sum(t.startswith("D") for t in ids), 2)
        self.assertEqual(sum(t.startswith("H") for t in ids), 12)
        domains = [d for _, d, _ in eb.PLAN]
        self.assertEqual(len(domains), len(set(domains)))

    def test_no_v1_id_or_domain_is_reused(self):
        v1_ids, v1_domains = set(), set()
        for name in ("dev.json", "heldout.json"):
            for t in json.loads((V1 / name).read_text(encoding="utf-8"))["tasks"]:
                v1_ids.add(t["id"])
                v1_domains.add(t["domain"].lower())
        self.assertFalse(v1_ids & {t for t, _, _ in eb.PLAN})
        self.assertFalse(v1_domains & {d.lower() for _, d, _ in eb.PLAN})

    def test_formats_follow_v1s_mix(self):
        kinds = [("YAML" if "YAML" in a else "JSON" if "JSON" in a else "markdown") for _, _, a in eb.PLAN]
        self.assertTrue(all("markdown" in a or "YAML" in a or "JSON" in a for _, _, a in eb.PLAN))
        self.assertGreaterEqual(min(kinds.count(k) for k in ("YAML", "JSON", "markdown")), 4)

    def test_writes_filled_briefs(self):
        with tempfile.TemporaryDirectory() as d:
            got = eb.write_briefs(Path(d))
            self.assertEqual(len(got), 14)
            text = (Path(d) / "author_brief_H11.md").read_text(encoding="utf-8")
            self.assertIn("python3 -m research.benchmarks.cross_context_v2 --tasks "
                          "orchestrator/state/cc_v2/H11.json --check", text)
            self.assertIn("**Domain:** wind-farm turbine maintenance scheduling", text)
            for f in eb.FIELDS:
                self.assertNotIn(f, text)

    def test_unfilled_field_is_an_error(self):
        with self.assertRaises(ValueError):  # a field left in the text after filling
            eb.fill("{ARTIFACT}", "H11", "d", "{DOMAIN}")
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / "t.md"
            bad.write_text("{TASK_ID} only", encoding="utf-8")
            with self.assertRaises(ValueError):
                eb.write_briefs(Path(d), bad)

    def test_the_draft_template_differs_from_v1s_only_in_the_size_rules_and_command(self):
        old = (Path(__file__).resolve().parent.parent / "research" / "experiments" / "EXP-0024"
               / "author_brief_template.md").read_text(encoding="utf-8").splitlines()
        new = eb.TEMPLATE.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(old), len(new))
        changed = [(a, b) for a, b in zip(old, new) if a != b]
        self.assertEqual(len(changed), 4)
        self.assertIn("cross_context_v2", changed[0][1])
        self.assertIn("1,800 to 2,100 words", changed[1][1])
        self.assertIn("exactly 5 items", changed[2][1])
        self.assertIn("exactly 5 defined", changed[3][1])


if __name__ == "__main__":
    unittest.main()
