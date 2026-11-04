"""EXP-0044's dev summary (``research/experiments/exp_0044_dev.py``): a fake dev run, and the
committed dev run's numbers as the EXP-0044 record states them (runner session 59)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from research.benchmarks import cross_context as cc
from research.experiments import call_costs
from research.experiments import exp_0044 as drv
from research.experiments import exp_0044_dev as dev
from tests.test_exp_0034_driver_part2 import Fakes
from tests.test_exp_0044_driver import DEV, QUIET, strings


class FakeDevRun(unittest.TestCase):
    def test_summary_of_a_fake_dev_run(self):
        tasks = cc.load_tasks(DEV)
        f = Fakes(tasks)
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            for phase in ("senders", "writers", "dev"):
                drv.run_phase(phase, tasks, out, make_call=f.make_call, **QUIET)
            s = dev.summary(out, tasks)
        self.assertEqual(s["rows"], 2 * len(tasks) * len(drv.ORDER))
        self.assertEqual(s["arms_recorded"], {c: list(drv.ORDER) for c in drv.DEV_CHUNKS})
        for model in ("haiku", "sonnet"):
            for arm in drv.ORDER:
                cell = s["by_arm"][f"{model} {arm}"]
                self.assertEqual((cell["rows"], cell["errors"], cell["missing"]), (len(tasks), 0, 0))
        self.assertEqual(s["by_arm"]["haiku 2"]["required_passed"], 1.0)     # the reference artifact
        self.assertEqual(s["spend"]["cap_usd"], drv.COST_CAP_USD)
        self.assertAlmostEqual(s["spend"]["dev_entries_usd"], s["spend"]["dev_rows_usd"])
        self.assertAlmostEqual(s["spend"]["dev_rows_usd"], 0.01 * len(f.calls))
        a = s["analysis_check"]
        self.assertEqual(a["tasks"], ["H" + t["id"] for t in tasks])
        for model in ("haiku", "sonnet"):
            self.assertFalse(a[model]["q9"]["decides"])                       # 2 tasks, fewer than 7
            self.assertEqual(set(a[model]["missing_jobs"]), set(dev.an.QUESTION_ARMS))
            self.assertTrue(all(v == [] for v in a[model]["missing_jobs"].values()))
        keys = set(strings(s))
        self.assertFalse(keys & set(dev.COST_KEYS))
        self.assertEqual(call_costs.costed_dicts(json.loads(json.dumps(s, default=str))), [])

    def test_cost_keys_are_renamed_at_any_depth(self):
        got = dev.no_cost_keys({"q5": {"cost_usd": 1.0, "rows": [{"total_cost_usd": 2}]}, "usd": 3})
        self.assertEqual(got, {"q5": {"cost_usd_value": 1.0, "rows": [{"total_cost_usd_value": 2}]}, "usd": 3})


class CommittedDevRun(unittest.TestCase):
    """The numbers the EXP-0044 record gives for the dev run (session 59, 21:39:51Z to 21:41:57Z)."""

    @classmethod
    def setUpClass(cls):
        cls.tasks = cc.load_tasks(drv.TASKS["dev"])
        cls.s = dev.summary(drv.OUT, cls.tasks)

    def test_rows_cells_and_arms(self):
        s = self.s
        self.assertEqual(s["rows"], 28)
        self.assertEqual(s["arms_recorded"], {c: list(drv.ORDER) for c in drv.DEV_CHUNKS})
        self.assertEqual(s["by_task"]["D11"], {
            "haiku 2": "8/8", "haiku 3": "8/8", "haiku 3S2": "8/8", "haiku 3S": "3/8", "haiku 5": "8/8",
            "haiku 3L2": "4/8", "haiku 3L": "2/8", "sonnet 2": "8/8", "sonnet 3": "8/8", "sonnet 3S2": "8/8",
            "sonnet 3S": "3/8", "sonnet 5": "8/8", "sonnet 3L2": "4/8", "sonnet 3L": "2/8"})
        self.assertEqual(s["by_task"]["D12"], {
            "haiku 2": "5/6", "haiku 3": "3/6", "haiku 3S2": "5/6", "haiku 3S": "5/6", "haiku 5": "3/6",
            "haiku 3L2": "5/6", "haiku 3L": "4/6", "sonnet 2": "6/6", "sonnet 3": "6/6", "sonnet 3S2": "4/6",
            "sonnet 3S": "5/6", "sonnet 5": "4/6", "sonnet 3L2": "4/6", "sonnet 3L": "5/6"})
        self.assertTrue(all(c["errors"] == 0 and c["missing"] == 0 for c in s["by_arm"].values()))
        self.assertEqual(s["models_apart"], [])

    def test_spend_and_packets(self):
        sp = self.s["spend"]
        self.assertEqual(sp["cap_usd"], 10.0)
        self.assertEqual(sp["dev_entries"], ["dev/haiku", "dev/sonnet", "sender:D11", "sender:D12",
                                             "writer:D11", "writer:D12"])
        self.assertAlmostEqual(sp["dev_entries_usd"], 0.814559, places=6)
        self.assertAlmostEqual(sp["dev_rows_usd"], 0.814558, places=6)
        q9 = self.s["analysis_check"]["haiku"]["q9"]
        self.assertEqual((q9["size"]["chars_a"], q9["size"]["chars_b"]), (13715, 11329))
        self.assertEqual((q9["forbidden_packets"]["forbidden_a"], q9["forbidden_packets"]["forbidden_b"]), (11, 6))
        self.assertEqual(q9["failing"], ["4_forbidden_in_packets"])
        self.assertFalse(q9["decides"])


if __name__ == "__main__":
    unittest.main()
