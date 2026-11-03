import unittest

from research.benchmarks import work_order as wo
from research.experiments import exp_0017 as x
from research.experiments import exp_0017_explore as e


def row(handoff, arm, out, cost, text="a: 1\n", inp=1000):
    return {"handoff": handoff, "arm": arm, "error": "", "text": text, "output_tokens": out,
            "input_tokens": inp, "cost_usd": cost}


class ExploreTest(unittest.TestCase):
    def test_output_pairs(self):
        rows = [row("h1", "md", 100, 0.001), row("h1", "compact", 120, 0.002, "excluded:\n  - x\n"),
                row("h2", "md", 100, 0.001), row("h2", "compact", 90, 0.001)]
        res = e.output_pairs(rows)
        self.assertEqual(res["handoffs"], 2)
        self.assertEqual(res["output_tokens"]["compact_higher"], 1)
        self.assertEqual(res["output_tokens"]["compact_lower"], 1)
        self.assertEqual(res["cost_usd"]["ties"], 1)
        self.assertEqual(res["set_aside_header_lines"]["compact"], 0.5)
        self.assertEqual(res["total_tokens"]["md"], 1100)

    def test_trap_window_hides_arm_and_key(self):
        item = {"rid": "t007", "task": "W03-x", "check": "k21", "item": "schedule", "match": "- fraud-primary",
                "arm": "compact", "key": "W03.tbs.opus.r0~compact~haiku0"}
        text = "escalation:\n  excluded_teams:\n    - fraud-primary\npages: {}\n"
        out = e.trap_window(item, text)
        self.assertIn("excluded_teams", out)
        self.assertNotIn("compact", out)
        self.assertNotIn("opus", out)
        self.assertIn("(excerpt not found)", e.trap_window({**item, "match": "zzz"}, text))

    def test_required_failures_on_the_saved_run(self):
        if not (x.DIR / "receivers.json").exists():
            self.skipTest("EXP-0017 receivers not present")
        tasks = wo.load_tasks(e.TASKS)
        rows = x.ex._load(x.DIR / "receivers.json")["rows"] + x.saved_control_rows()
        fails = e.required_failures(tasks, rows, x.load_packets())
        by_arm = {arm: sum(f["arm"] == arm for f in fails) for arm in ("compact", "md", "saved")}
        self.assertEqual(by_arm, {"compact": 6, "md": 7, "saved": 3})   # matches the recorded analysis


if __name__ == "__main__":
    unittest.main()
