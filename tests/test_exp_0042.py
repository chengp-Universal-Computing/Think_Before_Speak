"""Tests for research.experiments.exp_0042, the values-0.2 receiver add-on (runner session 48).
No model is called: the runs use a fake call factory and temporary output folders."""

from __future__ import annotations

import json
import math
import tempfile
import unittest
from pathlib import Path

from research.benchmarks.paired_handoff import Reply
from research.experiments import exp_0024_runs as runs
from research.experiments import exp_0034 as e34
from research.experiments import exp_0042 as drv
from tbs import packet02
from tbs.candidates.render02_values_0_2 import render_values

QUIET = {"log": lambda _m: None, "version": lambda: "test-cli"}


class Fake:
    def __init__(self, cost: float = 0.001):
        self.cost, self.calls = cost, 0

    def make_call(self, job):
        model = job["model"]

        def call(prompt):
            self.calls += 1
            return Reply("I would change the retry rule.", seconds=0.01, input_tokens=len(prompt) // 4,
                         output_tokens=10, cost_usd=self.cost, model=model)
        return call


class Setup(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = drv.load_tasks()
        cls.senders, cls.writers = e34.load_material(drv.E34_OUT, cls.tasks)

    def test_the_refusal_check_passes_on_the_tree(self):
        self.assertEqual(drv.problems(), [])

    def test_materials_are_exp_0034s_for_the_controls_and_values_for_the_others(self):
        for t in self.tasks:
            ws = self.senders.get(t["id"])
            m = drv.materials(t, ws)
            self.assertEqual(sorted(m), ["3", "3S", "3SV", "3V"])
            self.assertEqual(m["3"], runs.material(t, "3"))
            self.assertEqual(m["3S"], e34.material(t, "3S", workspace=ws))
            self.assertEqual(m["3V"], render_values(runs.packet_for(t, "3")))
            self.assertEqual(m["3SV"], render_values(e34.packet_3s(t, ws)))
            self.assertLess(len(m["3V"]), len(m["3"]))

    def test_control_prompts_equal_exp_0034s(self):
        model = drv.RECEIVERS[0]
        ours = {j["key"]: j for j in drv.receiver_jobs(self.tasks, model, self.senders)}
        theirs = {j["key"]: j for j in e34.receiver_jobs(self.tasks, (model,), ("3", "3S"), 2, self.senders,
                                                          self.writers)}
        self.assertEqual(len(theirs), 48)
        for k, j in theirs.items():
            self.assertEqual(ours[k]["prompt"], j["prompt"], k)
            self.assertEqual(ours[k]["system"], j["system"])

    def test_job_order_and_count(self):
        jobs = drv.receiver_jobs(self.tasks, drv.RECEIVERS[1], self.senders)
        self.assertEqual(len(jobs), 12 * 2 * 4)
        self.assertEqual(len({j["key"] for j in jobs}), len(jobs))
        first = self.tasks[0]["id"]
        self.assertEqual([j["key"] for j in jobs[:4]],
                         [f"{first}.{a}.G0.sonnet.r0" for a in ("3", "3V", "3S", "3SV")])
        self.assertTrue(all(j["model"] == "claude-sonnet-5-5" for j in jobs))
        self.assertTrue(all("prompt" in j and "missing" not in j for j in jobs))

    def test_missing_workspace_gives_missing_jobs(self):
        t = self.tasks[0]
        jobs = drv.receiver_jobs([t], drv.RECEIVERS[0], {t["id"]: None})
        self.assertEqual([j["arm"] for j in jobs if "missing" in j], ["3S", "3SV", "3S", "3SV"])
        self.assertTrue(all("prompt" in j for j in jobs if j["arm"] in ("3", "3V")))

    def test_a_changed_packet_is_refused(self):
        t = self.tasks[0]
        ws = [dict(c) for c in self.senders[t["id"]]]
        ws[0] = {**ws[0], "definition": ws[0]["definition"] + " (changed)"}
        found = drv.measured_problems([t], {t["id"]: ws})
        self.assertEqual(found, [f"{t['id']} arm 3S: the md material differs from EXP-0040's stored sha256",
                                 f"{t['id']} arm 3S: the values02 material differs from EXP-0040's stored sha256"])

    def test_pins_include_the_candidate_and_exp_0034s(self):
        self.assertEqual(drv.PINNED[drv.CANDIDATE], "03492bb4d79f38ac3abb11dee69e6e8099e77bb4d24e11dde3a90b94654d71a6")
        for k, v in e34.PINNED.items():
            self.assertEqual(drv.PINNED[k], v)
        self.assertEqual(drv.pin_problems(), [])
        bad = dict(drv.PINNED, **{drv.CANDIDATE: "0" * 64})
        self.assertEqual(drv.pin_problems(pinned=bad), [f"{drv.CANDIDATE}: sha256 differs from the registered pin"])

    def test_sizes(self):
        s = drv.sizes()
        self.assertEqual(s["tasks"], 12)
        self.assertEqual(s["3V_over_3"]["prompt_total"], 0.7181)
        self.assertEqual(s["3SV_over_3S"]["prompt_total"], 0.8029)


class Runs(unittest.TestCase):
    def test_run_writes_both_chunks_under_its_own_cap_then_analyses(self):
        out = Path(tempfile.mkdtemp()) / "runs"
        f = Fake()
        res = drv.run(out, make_call=f.make_call, pins=lambda: [], **QUIET)
        self.assertEqual([c["chunk"] for c in res["chunks"]], ["heldout/haiku", "heldout/sonnet"])
        self.assertEqual([c["rows"] for c in res["chunks"]], [96, 96])
        self.assertEqual(f.calls, 192)
        spend = json.loads((out / "spend.json").read_text(encoding="utf-8"))
        self.assertEqual(spend["cap_usd"], 5.0)
        self.assertAlmostEqual(spend["total_usd"], 0.192, places=6)
        chunk = json.loads((out / "heldout" / "haiku.json").read_text(encoding="utf-8"))
        self.assertEqual(chunk["experiment"], "EXP-0042")
        self.assertEqual(chunk["driver_sha256"], drv.sha256_file(Path(drv.__file__)))
        # a written chunk is never run again
        again = drv.run(out, make_call=f.make_call, pins=lambda: [], **QUIET)
        self.assertEqual(f.calls, 192)
        self.assertEqual(again["usd"], 0.0)
        a = drv.analyse(out)
        self.assertTrue(a["final"], a["pending"])
        self.assertEqual(a["rows"], 192)
        q = a["3V_vs_3_haiku"]
        self.assertEqual(q["tasks"], 12)
        self.assertTrue(q["decides"])
        self.assertTrue(q["conditions"]["tokens"])           # the fake's tokens follow the prompt length
        self.assertLess(q["token_ratio"], 0.75)
        self.assertIn("drift_3_sonnet", a)
        self.assertEqual(a["usd"], 0.192)

    def test_the_cap_stops_calls_and_the_analysis_is_not_final(self):
        out = Path(tempfile.mkdtemp()) / "runs"
        f = Fake(cost=0.5)
        res = drv.run(out, make_call=f.make_call, pins=lambda: [], **QUIET)
        self.assertLess(f.calls, 30)
        self.assertGreater(sum(c["skipped"] for c in res["chunks"]), 150)
        a = drv.analyse(out)
        self.assertFalse(a["final"])
        self.assertTrue(any("cost cap" in p for p in a["pending"]))

    def test_refuses_before_any_call(self):
        out = Path(tempfile.mkdtemp()) / "runs"
        f = Fake()
        with self.assertRaises(RuntimeError):
            drv.run(out, make_call=f.make_call, pins=lambda: ["x: sha256 differs"], **QUIET)
        self.assertEqual(f.calls, 0)
        self.assertFalse(out.exists())


class Question(unittest.TestCase):
    @staticmethod
    def rows(arm, passed, tokens, tasks=12):
        return [{"task": f"H{11 + i}", "arm": arm, "level": "G0", "repeat": 0, "model": "m",
                 "input_tokens": tokens, "checks": [{"id": "k1", "kind": "required", "passed": passed}]}
                for i in range(tasks)]

    def test_values_equal_and_smaller_is_yes(self):
        rows = self.rows("3V", True, 700) + self.rows("3", True, 1000)
        q = drv.question(rows, "3V", "3", "m", None)
        self.assertEqual(q["conditions"], {"pooled": True, "every_task": True, "tokens": True})
        self.assertTrue(q["yes"] and q["decides"])
        self.assertAlmostEqual(q["token_ratio"], 0.7)

    def test_worse_success_or_too_many_tokens_is_no(self):
        rows = self.rows("3V", False, 700) + self.rows("3", True, 1000)
        self.assertFalse(drv.question(rows, "3V", "3", "m", None)["yes"])
        rows = self.rows("3V", True, 950) + self.rows("3", True, 1000)
        q = drv.question(rows, "3V", "3", "m", None)
        self.assertEqual((q["conditions"]["tokens"], q["yes"]), (False, False))
        rows = self.rows("3V", True, 900) + self.rows("3", True, 1000)
        self.assertTrue(drv.question(rows, "3V", "3", "m", None)["conditions"]["tokens"])   # 0.90 is allowed

    def test_too_few_tasks_does_not_decide(self):
        rows = self.rows("3V", True, 700, tasks=9) + self.rows("3", True, 1000, tasks=9)
        self.assertFalse(drv.question(rows, "3V", "3", "m", None)["decides"])

    def test_no_control_tokens_is_not_yes(self):
        rows = self.rows("3V", True, 700)
        q = drv.question(rows, "3V", "3", "m", None)
        self.assertTrue(math.isnan(q["token_ratio"]))
        self.assertFalse(q["yes"])


if __name__ == "__main__":
    unittest.main()
