"""EXP-0034's analysis assembly: regression tests for the review's findings R1 to R5
(``research/experiments/EXP-0034/report_review.md``), from the Reviewer's inputs. Each test builds
its own held-out-like directory from the dev run (ids renamed ``H`` + id), as
``tests/test_exp_0034_report.py`` does. No model calls.
"""

from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from research.benchmarks import cross_context as cc
from research.experiments import exp_0024_analysis as an24
from research.experiments import exp_0034 as drv
from research.experiments import exp_0034_analysis as an
from research.experiments import exp_0034_report as rep
from research.experiments.exp_0024_report import gold_status, rescore


def _write(p: Path, obj) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj), encoding="utf-8")


def _read(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def build(out: Path):
    """The dev run as held-out: tasks, rows and gold rows (the dev arm-2 rows, relabelled), with
    every suspect check kept."""
    dev = cc.load_tasks(drv.TASKS["dev"])
    tasks = [{**t, "id": "H" + t["id"]} for t in dev]
    for t in dev:
        for kind in ("senders", "writers"):
            (out / kind).mkdir(exist_ok=True)
            shutil.copy(drv.OUT / kind / f"{t['id']}.json", out / kind / f"H{t['id']}.json")
    rows = [{**r, "task": "H" + r["task"]} for r in drv.load_rows(drv.OUT, "dev")]
    for model in drv.RECEIVERS:
        for arm in drv.ORDER:
            part = [r for r in rows if r["model"] == model and r["arm"] == arm]
            _write(out / f"{drv.chunk_name('heldout', model, arm)}.json",
                   {"rows": [r for r in part if r.get("error") != drv.MISSING],
                    "missing": [r for r in part if r.get("error") == drv.MISSING], "skipped": []})
    gold = []
    for gold_model, source in zip(drv.GOLD_MODELS, (rep.PRIMARY, rep.SECOND)):
        g = [{**r, "model": gold_model, "label": drv.short(gold_model)}
             for r in rows if r["arm"] == "2" and r["model"] == source]
        _write(out / "gold" / f"{drv.short(gold_model)}.json", {"rows": g, "missing": [], "skipped": []})
        gold += g
    suspect = sorted(k for k, s in gold_status(tasks, gold).items() if s == "suspect")
    _write(out / "gold_verdicts.json", {"keep": suspect, "drop": []})
    return tasks, rows, gold


class ReportReview(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name)
        self.tasks, self.rows, self.gold = build(self.out)
        self.assertTrue(rep.report(self.tasks, self.out)["final"])     # the clean directory decides

    def tearDown(self):
        self.tmp.cleanup()

    def test_r1_a_job_the_cap_stopped_keeps_the_result_open(self):
        p = self.out / "heldout" / "haiku_arm3.json"
        data = _read(p)
        job = data["rows"].pop(0)
        job = {k: v for k, v in job.items() if k != "cost_usd"}
        data["skipped"] = [{**job, "error": "cost_cap"}]
        _write(p, data)
        res = rep.report(self.tasks, self.out)
        self.assertFalse(res["final"])        # computed but not decided, as EXP-0024's reading 3
        self.assertEqual(res["skipped_jobs"]["heldout/haiku_arm3"], 1)
        self.assertTrue(res["pending"])

    def test_r2a_a_missing_gold_run_keeps_the_result_open(self):
        (self.out / "gold" / "opus.json").unlink()
        sonnet = _read(self.out / "gold" / "sonnet.json")["rows"]
        suspect = sorted(k for k, s in gold_status(self.tasks, sonnet).items() if s == "suspect")
        _write(self.out / "gold_verdicts.json", {"keep": suspect, "drop": []})
        res = rep.report(self.tasks, self.out)
        self.assertFalse(res["final"])
        self.assertNotIn("q1_haiku", res)

    def test_r2b_a_gold_run_without_every_task_keeps_the_result_open(self):
        for name in ("opus", "sonnet"):
            p = self.out / "gold" / f"{name}.json"
            data = _read(p)
            data["rows"] = [r for r in data["rows"] if r["task"] == self.tasks[0]["id"]]
            _write(p, data)
        gold = drv.load_rows(self.out, "gold")
        suspect = sorted(k for k, s in gold_status(self.tasks, gold).items() if s == "suspect")
        _write(self.out / "gold_verdicts.json", {"keep": suspect, "drop": []})
        res = rep.report(self.tasks, self.out)
        self.assertFalse(res["final"])

    def test_r3_outcome_shares_leave_a_referent_whose_checks_are_all_dropped(self):
        first = next(t for t in self.tasks if t["id"] == "HD11")
        cid = "k1"
        ref = next(c["referent"] for c in first["checks"] if c["id"] == cid)
        self.assertEqual([c["id"] for c in first["checks"] if c.get("referent") == ref and c["kind"] == "required"],
                         [cid])                                     # the referent's only required check
        # make it suspect (both gold runs fail it), then drop it
        for name in ("opus", "sonnet"):
            p = self.out / "gold" / f"{name}.json"
            data = _read(p)
            data["rows"] = [{**r, "checks": [{**c, "passed": False} if (r["task"], c["id"]) == ("HD11", cid) else c
                                             for c in r["checks"]]} for r in data["rows"]]
            _write(p, data)
        gold = drv.load_rows(self.out, "gold")
        suspect = sorted(k for k, s in gold_status(self.tasks, gold).items() if s == "suspect")
        _write(self.out / "gold_verdicts.json", {"keep": [k for k in suspect if k != f"HD11:{cid}"],
                                                  "drop": [f"HD11:{cid}"]})
        res = rep.report(self.tasks, self.out)
        self.assertTrue(res["final"])
        srows = rescore({t["id"]: t for t in self.tasks}, self.rows, {"HD11": {cid}})
        for model in drv.RECEIVERS:
            for arm in drv.ORDER:
                want = an24.outcome_shares(an.called(srows, arm, model), True)
                got = res["by_arm"][f"{drv.short(model)} {arm}"]["defined"]
                with self.subTest(model=model, arm=arm):
                    self.assertEqual(got["n"], want["n"])
                    for k, v in want.items():
                        self.assertAlmostEqual(got[k], v)

    def test_r4_a_stored_row_that_differs_from_its_text_keeps_the_result_open(self):
        p = self.out / "heldout" / "haiku_arm3.json"
        data = _read(p)
        r = data["rows"][0]
        r["checks"] = [{**c, "passed": False} if c["kind"] == "required" else c for c in r["checks"]]
        _write(p, data)
        res = rep.report(self.tasks, self.out)
        self.assertFalse(res["final"])        # computed but not decided, as EXP-0024's reading 3
        self.assertEqual(res["rescore_mismatches"], [r["key"]])
        self.assertTrue(res["pending"])

    def test_r6_by_task_cells_hold_the_by_arm_fields(self):
        res = rep.report(self.tasks, self.out)
        for tid, cells in res["by_task"].items():
            for name, c in cells.items():
                self.assertEqual(set(c), set(res["by_arm"][name]))
        # summed over tasks, the per-task required counts give the by-arm counts
        for name, c in res["by_arm"].items():
            self.assertEqual([sum(res["by_task"][t][name]["required_passed"][i] for t in res["by_task"])
                              for i in (0, 1)], c["required_passed"])

    def test_r5_a_row_of_an_unknown_task_is_refused(self):
        p = self.out / "heldout" / "haiku_arm3.json"
        data = _read(p)
        data["rows"].append({**data["rows"][0], "task": "H99", "key": "H99.3.G0.haiku.r0"})
        _write(p, data)
        with self.assertRaises(ValueError):
            rep.report(self.tasks, self.out)


if __name__ == "__main__":
    unittest.main()
