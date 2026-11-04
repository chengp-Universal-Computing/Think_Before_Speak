import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from research.experiments import adr_0005_cost_projection as cp


def write_runs(d: Path) -> None:
    held = [{"arm": arm, "level": level, "model_reported": "claude-haiku-5-5", "task": t, "cost_usd": cost}
            for arm, cost in (("1", 1.0), ("2", 2.0), ("3", 3.0), ("3L", 4.0), ("4", 5.0))
            for level in ("G0", "G1") for t in ("H01", "H02")]
    held.append({"arm": "2", "level": "G0", "model_reported": "claude-opus-5-5", "task": "H01", "cost_usd": 99.0})
    gold = [{"arm": "2", "model_reported": "claude-sonnet-5-5", "cost_usd": 4.0},
            {"arm": "2", "model_reported": "claude-opus-5-5", "cost_usd": 10.0}]
    (d / "heldout.json").write_text(json.dumps({"rows": held}))
    (d / "gold.json").write_text(json.dumps({"rows": gold}))
    (d / "digests_heldout.json").write_text(json.dumps({"rows": [{"cost_usd": 0.5}, {"cost_usd": 1.5}]}))
    (d / "elicit_heldout.json").write_text(json.dumps({"rows": [{"cost_usd": 3.0}, {"cost_usd": 1.0}]}))


class FixtureTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.runs = Path(self.tmp.name)
        write_runs(self.runs)

    def tearDown(self):
        self.tmp.cleanup()

    def test_per_call_uses_haiku_g0_rows_only(self):
        pc = cp.per_call(self.runs)
        self.assertEqual(pc["haiku_g0_by_arm"], {"1": 1.0, "2": 2.0, "3": 3.0, "3L": 4.0, "4": 5.0})
        self.assertEqual(pc["arm2_g0"], {"sonnet": 4.0, "opus": 10.0})
        self.assertEqual(pc["writer"], 1.0)
        self.assertEqual(pc["exp_0024_heldout_tasks"], 2)
        self.assertEqual(pc["elicitors_per_task"], 2.0)

    def test_projection_arithmetic(self):
        pc = cp.per_call(self.runs)
        # v2 arms 1, 2, 3, 3L, 3S (priced as 3), 5 (priced as 4): 1 + 2 + 3 + 4 + 3 + 5 = 18 per task and repeat
        p = cp.project(pc, "sonnet", tasks=3, dev_tasks=1, repeats=2)
        self.assertEqual(p["receivers_haiku"], 3 * 2 * 18)
        self.assertEqual(p["receivers_sonnet"], 3 * 2 * 18 * 2.0)  # sonnet arm 2 is 4.0, haiku's 2.0
        self.assertEqual(p["writers_arm5_and_senders_arm3S"], 3 * 1.0 * (1 + cp.SENDER_FACTOR))
        self.assertEqual(p["gold"], 3 * 14.0)
        self.assertEqual(p["elicitors"], 3 * 2.0)
        self.assertEqual(p["dev"], 18 * 3.0 + 3.0 + 2.0)
        parts = [v for k, v in p.items() if k != "total"]
        self.assertAlmostEqual(p["total"], sum(parts), places=3)

    def test_held_out_parts_scale_with_tasks(self):
        pc = cp.per_call(self.runs)
        a = cp.project(pc, "opus", tasks=4, dev_tasks=2, repeats=2)
        b = cp.project(pc, "opus", tasks=8, dev_tasks=2, repeats=2)
        for k in ("receivers_haiku", "receivers_opus", "writers_arm5_and_senders_arm3S", "gold", "elicitors"):
            self.assertAlmostEqual(b[k], 2 * a[k], places=3)
        self.assertEqual(a["dev"], b["dev"])


class RecordedDataTests(unittest.TestCase):
    def test_recorded_means_and_totals(self):
        pc = cp.per_call()
        self.assertEqual(pc["exp_0024_heldout_tasks"], 8)
        held = [r for r in cp.rows("heldout") if r["arm"] == "2" and r["level"] == "G0"]
        self.assertEqual(len(held), 16)
        self.assertAlmostEqual(pc["haiku_g0_by_arm"]["2"], sum(r["cost_usd"] for r in held) / 16)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            cp.main([])
        result = json.loads(out.getvalue())
        totals = {m: p["total"] for m, p in result["projection"].items()}
        self.assertEqual(sorted(totals), ["opus", "sonnet"])
        self.assertTrue(all(t < result["cap_usd"] for t in totals.values()), totals)
        self.assertTrue(result["assumptions"])


if __name__ == "__main__":
    unittest.main()
