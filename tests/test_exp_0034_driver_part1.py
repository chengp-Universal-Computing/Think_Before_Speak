"""EXP-0034 driver part 1, on EXP-0024's frozen dev tasks: arms 1 to 3L are EXP-0024's, arm 3S over
the author's own workspace is exactly arm 3L, the prompt slots, and the pin check."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from research.benchmarks import cross_context as cc
from research.experiments import exp_0024 as part1
from research.experiments import exp_0024_runs as runs
from research.experiments import exp_0034 as drv

DEV = Path(__file__).resolve().parent.parent / "research/benchmarks/cross_context_v1/dev.json"


class DriverPart1Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = cc.load_tasks(DEV)

    def test_arms_1_to_3L_are_exp_0024s(self):
        for t in self.tasks:
            for arm in ("1", "2", "3", "3L"):
                self.assertEqual(drv.material(t, arm), runs.material(t, arm), (t["id"], arm))

    def test_arm_3S_over_the_authors_workspace_is_arm_3L(self):
        for t in self.tasks:
            text = drv.material(t, "3S", workspace=t["workspace"])
            self.assertEqual(text, runs.material(t, "3L"), t["id"])
            self.assertEqual(drv.build_prompt(t, "3S", text), part1.build_prompt(t, "3L", "G0", text))

    def test_arm_5_uses_arm_4s_slot_and_needs_a_digest(self):
        t = self.tasks[0]
        p = drv.build_prompt(t, "5", "DIGEST-MARKER text")
        self.assertEqual(p, part1.build_prompt(t, "4", "G0", "DIGEST-MARKER text"))
        self.assertIn("DIGEST-MARKER", p)
        with self.assertRaises(LookupError):
            drv.material(t, "5")
        with self.assertRaises(LookupError):
            drv.material(t, "3S", workspace=[])

    def test_budget_is_arm_3s_rendered_words(self):
        t = next(x for x in self.tasks if x["id"] == "D01")
        self.assertEqual(drv.budget(t), 594)  # EXP-0036's arm-3 word count for D01

    def test_pins_hold_on_the_tree_and_catch_a_change(self):
        self.assertEqual(drv.pin_problems(), [])
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for rel in drv.PINNED:
                (root / rel).parent.mkdir(parents=True, exist_ok=True)
                (root / rel).write_bytes((drv.ROOT / rel).read_bytes())
            self.assertEqual(drv.pin_problems(root), [])
            (root / "tbs/packet02.py").write_bytes(b"# changed\n")
            self.assertEqual(drv.pin_problems(root), ["tbs/packet02.py: sha256 differs from the registered pin"])

    def test_models_are_full_ids(self):
        self.assertEqual(drv.RECEIVERS[0], "claude-haiku-5-5")
        for m in drv.RECEIVERS + drv.GOLD_MODELS + (drv.SENDER_MODEL, drv.WRITER_MODEL):
            self.assertTrue(m.startswith("claude-") and m.count("-") >= 3, m)


if __name__ == "__main__":
    unittest.main()
