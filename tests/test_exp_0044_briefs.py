"""The cross_context_v3 brief generator (EXP-0044): 8 new domains on EXP-0034's frozen template."""

from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from research.experiments import exp_0034_briefs as v2b
from research.experiments import exp_0044_briefs as eb

ROOT = Path(__file__).resolve().parent.parent
BENCH = ROOT / "research" / "benchmarks"
COMMITTED = ROOT / "research" / "experiments" / "EXP-0044"


def _earlier_tasks() -> tuple[set[str], set[str]]:
    ids, domains = set(), set()
    for folder in ("cross_context_v1", "cross_context_v2"):
        for name in ("dev.json", "heldout.json"):
            for t in json.loads((BENCH / folder / name).read_text(encoding="utf-8"))["tasks"]:
                ids.add(t["id"])
                domains.add(t["domain"].lower())
    for task_id, domain, _ in v2b.PLAN:
        ids.add(task_id)
        domains.add(domain.lower())
    return ids, domains


class PlanTest(unittest.TestCase):
    def test_plan_shape(self):
        ids = [t for t, _, _ in eb.PLAN]
        self.assertEqual(ids, [f"H{n}" for n in range(31, 39)])
        domains = [d for _, d, _ in eb.PLAN]
        self.assertEqual(len(domains), len(set(domains)))

    def test_no_earlier_id_or_domain_is_reused(self):
        ids, domains = _earlier_tasks()
        self.assertEqual(len(ids), 24)  # v1: 2 dev + 8 held-out; v2: 2 dev + 12 held-out
        self.assertFalse(ids & {t for t, _, _ in eb.PLAN})
        self.assertFalse(domains & {d.lower() for _, d, _ in eb.PLAN})

    def test_formats_keep_the_mix(self):
        kinds = [("YAML" if "YAML" in a else "JSON" if "JSON" in a else "markdown") for _, _, a in eb.PLAN]
        self.assertTrue(all(k in a for k, (_, _, a) in zip(kinds, eb.PLAN)))
        self.assertEqual(sorted(kinds.count(k) for k in ("YAML", "JSON", "markdown")), [2, 3, 3])


class TemplateTest(unittest.TestCase):
    def test_the_template_is_exp_0034s_frozen_file(self):
        self.assertEqual(eb.TEMPLATE, v2b.TEMPLATE)
        frozen = json.loads((ROOT / "research" / "frozen.json").read_text(encoding="utf-8"))
        rows = frozen["entries"] if isinstance(frozen, dict) else frozen
        sha = {r["path"]: r["sha256"] for r in rows}
        self.assertEqual(sha["research/experiments/EXP-0034/author_brief_template.md"], eb.TEMPLATE_SHA256)
        self.assertEqual(hashlib.sha256(eb.TEMPLATE.read_bytes()).hexdigest(), eb.TEMPLATE_SHA256)

    def test_a_changed_template_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / "t.md"
            bad.write_bytes(eb.TEMPLATE.read_bytes() + b"\n")
            with self.assertRaises(ValueError):
                eb.write_briefs(Path(d) / "out", bad)
            self.assertFalse((Path(d) / "out").exists())

    def test_unfilled_field_is_an_error(self):
        with self.assertRaises(ValueError):
            eb.fill("{ARTIFACT}", "H31", "d", "{DOMAIN}")
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / "t.md"
            bad.write_text("{TASK_ID} only", encoding="utf-8")
            sha = hashlib.sha256(bad.read_bytes()).hexdigest()
            with self.assertRaises(ValueError):
                eb.write_briefs(Path(d), bad, sha)


class BriefTest(unittest.TestCase):
    def test_writes_filled_briefs(self):
        with tempfile.TemporaryDirectory() as d:
            got = eb.write_briefs(Path(d))
            self.assertEqual([n for n, _ in got], [f"author_brief_H{n}.md" for n in range(31, 39)])
            text = (Path(d) / "author_brief_H34.md").read_text(encoding="utf-8")
            self.assertIn("python3 -m research.benchmarks.cross_context_v2 --tasks "
                          "orchestrator/state/cc_v3/H34.json --check", text)
            self.assertIn("**Domain:** noise and working-hour limits at a housing construction site", text)
            self.assertIn("`id`: `\"H34\"`", text)
            for f in eb.FIELDS:
                self.assertNotIn(f, text)

    def test_committed_briefs_regenerate_byte_for_byte(self):
        committed = sorted(COMMITTED.glob("author_brief_H*.md"))
        self.assertEqual(len(committed), 8)
        with tempfile.TemporaryDirectory() as d:
            eb.write_briefs(Path(d))
            for p in committed:
                self.assertEqual((Path(d) / p.name).read_bytes(), p.read_bytes(), p.name)


if __name__ == "__main__":
    unittest.main()
