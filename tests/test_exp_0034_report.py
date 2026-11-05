"""EXP-0034's analysis assembly (``exp_0034_report``), tested on the dev run renamed as held-out.

No model calls: the dev chunks and the dev senders' and writers' records are copied into a temporary
directory with their task ids renamed ``H`` + id, and the gold rows are the dev arm-2 rows relabelled
with the gold models. The registered functions must give the numbers the frozen dev summary holds.
"""

from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from research.benchmarks import cross_context as cc
from research.experiments import exp_0034 as drv
from research.experiments import exp_0034_analysis as an
from research.experiments import exp_0034_report as rep
from research.experiments.exp_0024_report import gold_status

DEV_SUMMARY = drv.ROOT / "research/experiments/EXP-0034/dev_summary.json"


def _write(p: Path, obj) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj), encoding="utf-8")


class AssemblyOnDev(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name)
        dev = cc.load_tasks(drv.TASKS["dev"])
        cls.tasks = [{**t, "id": "H" + t["id"]} for t in dev]
        for t in dev:
            for kind in ("senders", "writers"):
                (cls.out / kind).mkdir(exist_ok=True)
                shutil.copy(drv.OUT / kind / f"{t['id']}.json", cls.out / kind / f"H{t['id']}.json")
        cls.rows = [{**r, "task": "H" + r["task"]} for r in drv.load_rows(drv.OUT, "dev")]
        for model in drv.RECEIVERS:
            for arm in drv.ORDER:
                part = [r for r in cls.rows if r["model"] == model and r["arm"] == arm]
                _write(cls.out / f"{drv.chunk_name('heldout', model, arm)}.json",
                       {"rows": [r for r in part if r.get("error") != drv.MISSING],
                        "missing": [r for r in part if r.get("error") == drv.MISSING]})
        # one check made suspect on purpose: both gold runs fail the first task's first required check
        first = cls.tasks[0]
        cls.forced = f"{first['id']}:{next(c['id'] for c in first['checks'] if c['kind'] == 'required')}"

        def failed(r):
            if r["task"] != first["id"]:
                return r
            return {**r, "checks": [{**c, "passed": False} if f"{r['task']}:{c['id']}" == cls.forced else c
                                    for c in r["checks"]]}

        cls.gold = []
        for gold_model, source in zip(drv.GOLD_MODELS, (rep.PRIMARY, rep.SECOND)):
            g = [failed({**r, "model": gold_model}) for r in cls.rows if r["arm"] == "2" and r["model"] == source]
            _write(cls.out / "gold" / f"{drv.short(gold_model)}.json", {"rows": g, "missing": []})
            cls.gold += g
        cls.suspect = sorted(k for k, s in gold_status(cls.tasks, cls.gold).items() if s == "suspect")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def verdicts(self, keep, drop=()):
        _write(self.out / "gold_verdicts.json", {"keep": list(keep), "drop": list(drop)})

    def test_the_forced_check_is_suspect(self):
        self.assertIn(self.forced, self.suspect)

    def test_waits_for_every_verdict(self):
        self.verdicts(self.suspect[1:])
        res = rep.report(self.tasks, self.out)
        self.assertFalse(res["final"])
        self.assertEqual(res["gold"]["pending"], self.suspect[:1])
        self.assertNotIn("q1_haiku", res)

    def test_waits_for_every_chunk(self):
        self.verdicts(self.suspect)
        p = self.out / f"{drv.HELDOUT_CHUNKS[-1]}.json"
        saved = p.read_bytes()
        p.unlink()
        try:
            res = rep.report(self.tasks, self.out)
        finally:
            p.write_bytes(saved)
        self.assertFalse(res["final"])
        self.assertEqual(res["chunks_missing"], [drv.HELDOUT_CHUNKS[-1]])

    def test_matches_the_frozen_dev_summary(self):
        self.verdicts(self.suspect)             # all kept: every required check counts, as keep=None
        res = rep.report(self.tasks, self.out)
        self.assertTrue(res["final"])
        frozen = json.loads(DEV_SUMMARY.read_text(encoding="utf-8"))["analysis_check"]
        for model in drv.RECEIVERS:
            name = drv.short(model)
            for q, keys in (("q1", ("success_a", "success_b", "pooled_diff", "token_ratio", "yes")),
                            ("q5", ("success_a", "success_b", "cost_tokens", "arm2_tokens", "m_star_tokens", "yes")),
                            ("q6", ("success_a", "success_b", "pooled_diff", "matched"))):
                for k in keys:
                    got, want = res[f"{q}_{name}"][k], frozen[name][q][k]
                    with self.subTest(model=name, q=q, k=k):
                        if isinstance(want, float):
                            self.assertAlmostEqual(got, want, places=9)
                        else:
                            self.assertEqual(got, want)
        s = drv.material_costs(self.out, self.tasks, "sender")
        self.assertEqual(res["S_tokens"], s["mean_tokens"])
        self.assertEqual(res["models_apart"], [])

    def test_output_is_clean_json_without_cost_keys(self):
        self.verdicts(self.suspect)
        text = json.dumps(rep.clean(rep.report(self.tasks, self.out)), allow_nan=False)
        self.assertNotIn('"cost_usd"', text)
        self.assertIn('"usd_per_message"', text)

    def test_reported_parts(self):
        self.verdicts(self.suspect)
        res = rep.report(self.tasks, self.out)
        n = rep.net_ratio(self.rows, rep.PRIMARY)
        self.assertAlmostEqual(n["net_ratio"], (n["arm3_tokens"] - n["arm1_tokens"]) / (n["arm2_tokens"] - n["arm1_tokens"]))
        self.assertEqual(set(res["sizes"]), {t["id"] for t in self.tasks})
        for tid, cell in res["sizes"].items():
            self.assertEqual(cell["B"], drv.budget(next(t for t in self.tasks if t["id"] == tid)))
        # the carried split counts every scored required result once per arm
        for model in drv.RECEIVERS:
            for arm in rep.MAT_ARMS:
                split = res[f"carried_{drv.short(model)}"][arm]["passed"]
                total = res["by_arm"][f"{drv.short(model)} {arm}"]["required_passed"]
                self.assertEqual(split["carried"][0] + split["not_carried"][0], total[0])
                self.assertEqual(split["carried"][1] + split["not_carried"][1], total[1])
        # Q1s on the opus-confirmed checks uses only checks the opus gold run passes
        okeep = rep.opus_keep(self.tasks, self.gold)
        self.assertEqual(res["q1_sonnet_opus_confirmed"]["success_a"],
                         an.q1(self.rows, rep.SECOND, okeep)["success_a"])

    def test_dropping_a_check_changes_keep(self):
        self.verdicts([k for k in self.suspect if k != self.forced], [self.forced])
        keep, info = drv.gold_account(self.tasks, self.out)
        tid, cid = self.forced.split(":", 1)
        self.assertNotIn(cid, keep[tid])
        self.assertEqual(info["dropped"], [self.forced])
        res = rep.report(self.tasks, self.out)
        self.assertTrue(res["final"])
        self.assertEqual(res["q1_haiku"]["success_a"], an.q1(self.rows, rep.PRIMARY, keep)["success_a"])
        n_all = res["by_arm"]["haiku 2"]["required_passed"][1]
        self.verdicts(self.suspect)
        n_kept = rep.report(self.tasks, self.out)["by_arm"]["haiku 2"]["required_passed"][1]
        self.assertEqual(n_kept - n_all, 1)       # one dev repeat per task: one result fewer


class Clean(unittest.TestCase):
    def test_clean(self):
        self.assertEqual(rep.clean({"cost_usd": float("nan"), "a": {1, 0}, "b": (0.1234567,)}),
                         {"usd_per_message": None, "a": [0, 1], "b": [0.123457]})


if __name__ == "__main__":
    unittest.main()
