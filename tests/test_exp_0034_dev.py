"""EXP-0034's dev summary (``research/experiments/exp_0034_dev.py``) over a fake dev run."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from research.benchmarks import cross_context as cc
from research.experiments import exp_0034 as drv
from research.experiments import exp_0034_dev as dev
from tests.test_exp_0034_driver_part2 import DEV, QUIET, Fakes


class DevSummary(unittest.TestCase):
    def test_summary_of_a_fake_dev_run(self):
        tasks = cc.load_tasks(DEV)
        t0 = tasks[0]
        f = Fakes(tasks, writer={t0["id"]: "word " * (2 * drv.budget(t0))})   # arm 5 missing for t0
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            for phase in ("senders", "writers", "dev"):
                drv.run_phase(phase, tasks, out, make_call=f.make_call, **QUIET)
            s = dev.summary(out, tasks)
        self.assertEqual(s["rows"], 2 * len(tasks) * 6)
        cell = s["by_arm"]["haiku 5"]
        self.assertEqual((cell["rows"], cell["missing"], cell["errors"]), (len(tasks), 1, 0))
        self.assertEqual(s["by_arm"]["haiku 2"]["required_passed"], 1.0)
        self.assertEqual(s["by_arm"]["sonnet 2"]["models"], ["claude-sonnet-5-5"])
        self.assertEqual(s["by_task"][t0["id"]]["haiku 5"], "missing")
        self.assertTrue(s["by_task"][t0["id"]]["haiku 3"].endswith(f"/{sum(1 for c in t0['checks'] if c['kind'] == 'required')}"))
        q = s["analysis_check"]["haiku"]
        self.assertTrue(q["q1"]["yes"] is False and q["q1"]["decides"] is False)   # equal tokens: ratio 1
        self.assertLess(q["q6"]["success_b"], q["q6"]["success_a"])                # arm 5 missing on t0
        self.assertEqual(s["models_apart"], [])


if __name__ == "__main__":
    unittest.main()
