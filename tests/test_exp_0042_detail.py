"""EXP-0042's detail script agrees with the frozen driver's analysis file (no model call)."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from research.experiments import exp_0042 as x
from research.experiments import exp_0042_detail as d

ANALYSIS = Path(x.ROOT) / "research/experiments/EXP-0042/analysis.json"


@unittest.skipUnless(all((x.OUT / f"{x.chunk_name(m)}.json").is_file() for m in x.RECEIVERS) and ANALYSIS.is_file(),
                     "EXP-0042's chunks or analysis file are not present")
class DetailTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = d.detail()
        cls.analysis = json.loads(ANALYSIS.read_text(encoding="utf-8"))

    def test_success_equals_the_analysis(self):
        for name in ("haiku", "sonnet"):
            arms = self.res[name]["arms"]
            for v, c in x.CONTROL.items():
                q = self.analysis[f"{v}_vs_{c}_{name}"]
                self.assertAlmostEqual(arms[v]["success"], q["success_a"], places=12)
                self.assertAlmostEqual(arms[c]["success"], q["success_b"], places=12)
                self.assertAlmostEqual(arms[v]["input_tokens_mean"], q["input_tokens_mean"][v], places=1)
                self.assertAlmostEqual(arms[c]["input_tokens_mean"], q["input_tokens_mean"][c], places=1)

    def test_per_task_counts_give_the_analysis_differences(self):
        for name in ("haiku", "sonnet"):
            tasks = self.res[name]["tasks"]
            for v, c in x.CONTROL.items():
                q = self.analysis[f"{v}_vs_{c}_{name}"]
                for t, diff in q["per_task_diff"].items():
                    a, b = tasks[t][v], tasks[t][c]
                    self.assertAlmostEqual(a["passed"] / a["counted"] - b["passed"] / b["counted"], diff, places=12)
                    self.assertEqual(sum(a["failed"].values()), a["counted"] - a["passed"])

    def test_every_job_is_counted_once(self):
        for name in ("haiku", "sonnet"):
            arms = self.res[name]["arms"]
            self.assertEqual(sum(a["rows"] for a in arms.values()), 96)
            self.assertEqual(sum(a["errors"] for a in arms.values()), 0)


if __name__ == "__main__":
    unittest.main()
