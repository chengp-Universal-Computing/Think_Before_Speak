"""EXP-0034's gold view, on the dev tasks with one check made suspect (no model calls)."""

from __future__ import annotations

import unittest

from research.benchmarks import cross_context as cc
from research.experiments import exp_0034 as drv
from research.experiments.exp_0034_gold_view import view, words


class GoldView(unittest.TestCase):
    def test_lists_the_suspect_with_its_artifacts(self):
        tasks = cc.load_tasks(drv.TASKS["dev"])
        rows = [r for r in drv.load_rows(drv.OUT, "dev") if r["arm"] == "2"]
        first = tasks[0]
        cid = next(c["id"] for c in first["checks"] if c["kind"] == "required")
        rows = [{**r, "checks": [{**c, "passed": False} if (r["task"], c["id"]) == (first["id"], cid) else c
                                 for c in r["checks"]]} for r in rows]
        lines = view(tasks, rows)
        self.assertEqual(lines[0], f"suspect checks: 1 on 1 tasks")
        text = "\n".join(lines)
        self.assertIn(f"SUSPECT {first['id']}:{cid}", text)
        self.assertEqual(text.count("---- ARTIFACT"), 1 + sum(1 for r in rows if r["task"] == first["id"]))
        self.assertNotIn(f"TASK {tasks[1]['id']}", text)

    def test_no_suspect(self):
        tasks = cc.load_tasks(drv.TASKS["dev"])
        rows = [r for r in drv.load_rows(drv.OUT, "dev") if r["arm"] == "2"]
        self.assertEqual(view(tasks, rows), ["suspect checks: 0 on 0 tasks"])

    def test_words(self):
        self.assertEqual(words("sev1_ack_window", "The ack goes to 5"), {"sev1", "ack", "window"})


if __name__ == "__main__":
    unittest.main()
