"""Regression tests for the code review of research/experiments/exp_0042.py (runner session 48;
research/experiments/EXP-0042/driver_review.md). Each test names the finding it covers. No model is
called: runs use a fake call factory and temporary output folders."""

from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from research.benchmarks.paired_handoff import Reply
from research.experiments import exp_0034 as e34
from research.experiments import exp_0042 as drv

QUIET = {"log": lambda _m: None, "version": lambda: "test-cli"}


class Fake:
    def __init__(self, model: str | None = None, cost: float = 0.001):
        self.model, self.cost, self.calls = model, cost, 0

    def make_call(self, job):
        model = self.model or job["model"]

        def call(prompt):
            self.calls += 1
            return Reply("I would change the retry rule.", seconds=0.01, input_tokens=len(prompt) // 4,
                         output_tokens=10, cost_usd=self.cost, model=model)
        return call


class F1OutputFolder(unittest.TestCase):
    def test_a_chunk_from_another_driver_version_is_refused(self):
        out = Path(tempfile.mkdtemp()) / "runs"
        (out / "heldout").mkdir(parents=True)
        (out / "heldout" / "haiku.json").write_text(json.dumps({"driver_sha256": "0" * 64, "rows": []}),
                                                    encoding="utf-8")
        (out / "spend.json").write_text(json.dumps({"cap_usd": 5.0, "phases": [], "total_usd": 0.0}),
                                        encoding="utf-8")
        found = drv.out_problems(out)
        self.assertEqual(len(found), 1, found)
        self.assertIn("another driver", found[0])
        f = Fake()
        with self.assertRaises(RuntimeError):
            drv.run(out, make_call=f.make_call, pins=lambda: [], **QUIET)
        self.assertEqual(f.calls, 0)

    def test_a_spend_file_with_another_cap_is_refused(self):
        out = Path(tempfile.mkdtemp()) / "runs"
        out.mkdir(parents=True)
        (out / "spend.json").write_text(json.dumps({"cap_usd": 15.0, "phases": [], "total_usd": 0.0}),
                                        encoding="utf-8")
        self.assertTrue(any("cap" in p for p in drv.out_problems(out)))

    def test_a_fresh_folder_and_this_drivers_chunks_are_allowed(self):
        out = Path(tempfile.mkdtemp()) / "runs"
        self.assertEqual(drv.out_problems(out), [])
        (out / "heldout").mkdir(parents=True)
        (out / "heldout" / "haiku.json").write_text(
            json.dumps({"driver_sha256": drv.sha256_file(Path(drv.__file__)), "experiment": "EXP-0042",
                        "rows": [], "usd": 0.5}), encoding="utf-8")
        (out / "spend.json").write_text(json.dumps({"cap_usd": 5.0, "phases": [], "total_usd": 0.5}),
                                        encoding="utf-8")
        self.assertEqual(drv.out_problems(out), [])


class F2CheckerPinned(unittest.TestCase):
    def test_checker_v1_is_pinned(self):
        self.assertEqual(drv.PINNED["research/benchmarks/work_order.py"],
                         "7f16f70556bc3478358e2a5221fe8591f5d0e21a46e2706f3300913824d1615b")
        self.assertIn("research/benchmarks/cross_context.py", drv.PINNED)
        self.assertEqual(drv.pin_problems(), [])


class F3StoredMeasurement(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = drv.load_tasks()
        cls.senders, _ = e34.load_material(drv.E34_OUT, cls.tasks)

    def test_materials_match_exp_0040s_stored_hashes(self):
        self.assertEqual(drv.measured_problems(self.tasks, self.senders), [])
        self.assertEqual(drv.PINNED["research/experiments/EXP-0040/sizes.json"],
                         "b3f79514f6997d3361bdd663954559b3a3ca71fb6d14f83db2c84b7a2dbf0240")

    def test_a_rewritten_workspace_is_refused_by_the_stored_hashes(self):
        t = self.tasks[0]
        ws = [dict(c) for c in self.senders[t["id"]]]
        ws[0] = {**ws[0], "definition": ws[0]["definition"] + " (changed)"}
        found = drv.measured_problems([t], {t["id"]: ws})
        self.assertTrue(found and all(f.startswith(f"{t['id']} arm 3S") for f in found), found)

    def test_exp_0034_inputs_are_pinned_by_one_digest(self):
        files = drv.e34_inputs()
        self.assertEqual(len(files), 3 + 12 + 12 + 12)
        self.assertEqual(drv.inputs_digest(), drv.E34_INPUTS_SHA256)
        root = Path(tempfile.mkdtemp())
        for rel in files:
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(drv.ROOT / rel, root / rel)
        self.assertEqual(drv.inputs_digest(root), drv.E34_INPUTS_SHA256)
        target = root / [f for f in files if "/senders/" in f][0]
        target.write_bytes(target.read_bytes() + b" ")
        self.assertNotEqual(drv.inputs_digest(root), drv.E34_INPUTS_SHA256)


class F4ModelMismatch(unittest.TestCase):
    def test_rows_from_another_model_are_left_out_and_the_result_is_not_final(self):
        out = Path(tempfile.mkdtemp()) / "runs"
        f = Fake(model="claude-opus-5-5")
        drv.run(out, make_call=f.make_call, pins=lambda: [], **QUIET)
        a = drv.analyse(out)
        self.assertFalse(a["final"])
        self.assertTrue(any("another model" in p for p in a["pending"]), a["pending"])
        self.assertEqual(a["model_mismatch"], 192)
        q = a["3V_vs_3_haiku"]
        self.assertFalse(q["yes"])

    def test_a_clean_run_has_no_mismatch(self):
        out = Path(tempfile.mkdtemp()) / "runs"
        drv.run(out, make_call=Fake().make_call, pins=lambda: [], **QUIET)
        a = drv.analyse(out)
        self.assertEqual(a["model_mismatch"], 0)
        self.assertTrue(a["final"], a["pending"])


class F5SpendFile(unittest.TestCase):
    def test_chunks_without_a_spend_file_are_refused(self):
        out = Path(tempfile.mkdtemp()) / "runs"
        drv.run(out, make_call=Fake().make_call, pins=lambda: [], **QUIET)
        (out / "spend.json").unlink()
        self.assertTrue(any("spend.json" in p for p in drv.out_problems(out)), drv.out_problems(out))

    def test_a_spend_total_below_the_chunks_dollars_is_refused(self):
        out = Path(tempfile.mkdtemp()) / "runs"
        drv.run(out, make_call=Fake().make_call, pins=lambda: [], **QUIET)
        sp = out / "spend.json"
        data = json.loads(sp.read_text(encoding="utf-8"))
        data["total_usd"], data["phases"] = 0.0, []
        sp.write_text(json.dumps(data), encoding="utf-8")
        self.assertTrue(any("less than" in p for p in drv.out_problems(out)), drv.out_problems(out))


class F6ChunkFiles(unittest.TestCase):
    def test_a_stray_or_foreign_chunk_makes_the_analysis_not_final(self):
        out = Path(tempfile.mkdtemp()) / "runs"
        drv.run(out, make_call=Fake().make_call, pins=lambda: [], **QUIET)
        shutil.copyfile(out / "heldout" / "haiku.json", out / "heldout" / "haiku copy.json")
        a = drv.analyse(out)
        self.assertFalse(a["final"])
        self.assertEqual(a["rows"], 192)                 # the stray copy is not counted
        (out / "heldout" / "haiku copy.json").unlink()
        p = out / "heldout" / "sonnet.json"
        d = json.loads(p.read_text(encoding="utf-8"))
        d["driver_sha256"] = "0" * 64
        p.write_text(json.dumps(d), encoding="utf-8")
        a = drv.analyse(out)
        self.assertFalse(a["final"])
        self.assertTrue(any("another" in x for x in a["pending"]), a["pending"])

    def test_a_chunk_with_other_jobs_makes_the_analysis_not_final(self):
        out = Path(tempfile.mkdtemp()) / "runs"
        drv.run(out, make_call=Fake().make_call, pins=lambda: [], **QUIET)
        p = out / "heldout" / "haiku.json"
        d = json.loads(p.read_text(encoding="utf-8"))
        d["rows"] = d["rows"][:-1]
        p.write_text(json.dumps(d), encoding="utf-8")
        a = drv.analyse(out)
        self.assertFalse(a["final"])
        self.assertTrue(any("registered" in x for x in a["pending"]), a["pending"])


class F7CapStoppedRetry(unittest.TestCase):
    def test_a_retry_stopped_by_the_cap_makes_the_analysis_not_final(self):
        out = Path(tempfile.mkdtemp()) / "runs"
        drv.run(out, make_call=Fake().make_call, pins=lambda: [], **QUIET)
        p = out / "heldout" / "sonnet.json"
        d = json.loads(p.read_text(encoding="utf-8"))
        d["rows"][-1] = {**d["rows"][-1], "error": "timeout", "attempts": ["timeout", "cost_cap"]}
        p.write_text(json.dumps(d), encoding="utf-8")
        a = drv.analyse(out)
        self.assertFalse(a["final"])
        self.assertTrue(any("cost cap" in x for x in a["pending"]), a["pending"])


class F9StrayExp0034Files(unittest.TestCase):
    def test_a_stray_file_in_exp_0034s_globbed_folders_is_refused(self):
        root = Path(tempfile.mkdtemp())
        for rel in drv.e34_inputs():
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(drv.ROOT / rel, root / rel)
        self.assertEqual(drv.e34_folder_problems(root), [])
        self.assertEqual(drv.e34_folder_problems(), [])
        for folder in ("gold", "heldout"):
            stray = root / drv.E34_RUNS / folder / "extra.json"
            stray.write_text('{"rows": []}', encoding="utf-8")
            found = drv.e34_folder_problems(root)
            self.assertEqual(len(found), 1, found)
            self.assertIn(f"{folder}/", found[0])
            stray.unlink()


class F11InputChecksAtAnalysis(unittest.TestCase):
    def test_an_input_problem_at_analysis_time_makes_the_analysis_not_final(self):
        out = Path(tempfile.mkdtemp()) / "runs"
        drv.run(out, make_call=Fake().make_call, pins=lambda: [], **QUIET)
        self.assertTrue(drv.analyse(out)["final"])
        a = drv.analyse(out, pins=lambda: ["EXP-0034's heldout/ folder holds other files than the registered ones"])
        self.assertFalse(a["final"])
        self.assertEqual(a["pending"], ["input check: EXP-0034's heldout/ folder holds other files than the "
                                        "registered ones"])

    def test_the_input_checks_pass_on_the_tree(self):
        tasks = drv.load_tasks()
        senders, _ = e34.load_material(drv.E34_OUT, tasks)
        self.assertEqual(drv.input_problems(tasks, senders), [])


if __name__ == "__main__":
    unittest.main()
