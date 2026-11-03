import contextlib
import copy
import io
import json
import tempfile
import unittest
from pathlib import Path

from research.benchmarks import paired_handoff as ph
from research.benchmarks import work_order as wo

N = r"(?<![\d.]){}(?![\d.])"
PROSE = ("Ana: we will run 11 workers at launch. Ben: correction, make it 14 workers. "
         "Cy: staging uses 6 workers, unrelated. Ana: the instance type is c7g.2xlarge. "
         "Ben: each worker handles 40 rps and the peak is 560 rps, so plan for that.")


def task():
    return {"id": "W1", "prose": PROSE, "work_order": "Write the launch config as one YAML document.",
            "reference_artifact": "workers: 14\ninstance_type: c7g.2xlarge\npeak_rps: 560\n",
            "checks": [
                {"id": "k1", "kind": "required", "tags": ["changed"], "item": "worker count",
                 "any_of": [N.format(14)], "evidence": ["make it 14 workers"]},
                {"id": "k2", "kind": "forbidden", "tags": ["superseded"], "item": "worker count",
                 "any_of": [N.format(11)], "evidence": ["make it 14 workers"],
                 "trap_evidence": ["we will run 11 workers"]},
                {"id": "k3", "kind": "forbidden", "tags": ["distractor"], "item": "worker count",
                 "any_of": [N.format(6)], "evidence": ["make it 14 workers"],
                 "trap_evidence": ["staging uses 6 workers"]},
                {"id": "k4", "kind": "required", "tags": ["direct"], "item": "instance type",
                 "any_of": [r"c7g\.2xlarge"], "evidence": ["the instance type is c7g.2xlarge"]},
                {"id": "k5", "kind": "required", "tags": ["derived"], "item": "peak rate",
                 "any_of": [N.format(560)], "evidence": ["each worker handles 40 rps", "the peak is 560 rps"]},
            ]}


def broken(fn):
    t = task()
    fn(t)
    return wo.validate_task(t)


class TestValidate(unittest.TestCase):
    def test_well_formed_task_passes(self):
        self.assertEqual(wo.validate_task(task()), [])

    def test_each_rule(self):
        cases = {
            "evidence not in thread": lambda t: t["checks"][0]["evidence"].append("not there"),
            "trap_evidence not in thread": lambda t: t["checks"][1]["trap_evidence"].append("nope"),
            "reference artifact does not match": lambda t: t.update(reference_artifact="workers: 15\nc7g.2xlarge 560"),
            "reference artifact matches this forbidden": lambda t: t.update(
                reference_artifact=t["reference_artifact"] + "staging: 6\n"),
            "no pattern matches its own trap_evidence": lambda t: t["checks"][1].update(any_of=[N.format(12)]),
            "work order gives this value away": lambda t: t.update(work_order="Write the config for 14 workers."),
            "changed check has no superseded": lambda t: t["checks"][1].update(tags=["distractor"]),
            "bad pattern": lambda t: t["checks"][3].update(any_of=["c7g(.2xlarge"]),
            "tags": lambda t: t["checks"][3].update(tags=["superseded"]),
            "derived check needs two": lambda t: t["checks"][4].update(evidence=["the peak is 560 rps"]),
            "missing item": lambda t: t["checks"][3].pop("item"),
            "duplicate check id": lambda t: t["checks"][4].update(id="k1"),
            "forbidden check needs trap_evidence": lambda t: t["checks"][2].update(trap_evidence=[]),
            "missing reference_artifact": lambda t: t.pop("reference_artifact"),
        }
        for want, fn in cases.items():
            with self.subTest(want):
                self.assertTrue(any(want in i for i in broken(fn)), broken(fn))

    def test_pilot_spec(self):
        issues = wo.validate_task(task(), wo.PILOT_SPEC)
        for want in ("words, want 2000 to 2600", "5 checks, want 16 to 24", "3 required checks",
                     "2 forbidden checks", "1 changed checks", "1 derived checks", "1 distractor checks"):
            self.assertTrue(any(want in i for i in issues), (want, issues))
        t = task()
        t["work_order"] = " ".join(["word"] * 61)
        self.assertTrue(any("work order has 61 words" in i for i in wo.validate_task(t, wo.PILOT_SPEC)))

    def test_stats(self):
        s = wo.task_stats(task())
        self.assertEqual((s["checks"], s["required"], s["forbidden"], s["changed"], s["derived"],
                          s["distractor"], s["superseded"], s["direct"]), (5, 3, 2, 1, 1, 1, 1, 1))


class TestScoring(unittest.TestCase):
    def test_reference_passes_and_traps_fail(self):
        t = task()
        self.assertTrue(all(c["passed"] for c in wo.check_artifact(t, t["reference_artifact"])))
        res = {c["id"]: c for c in wo.check_artifact(t, "workers: 11\ninstance_type: c7g.2xlarge\npeak: 560")}
        self.assertEqual([k for k, c in res.items() if not c["passed"]], ["k1", "k2"])
        self.assertIn("workers: 11", res["k2"]["match"])
        self.assertIsNone(res["k1"]["match"])

    def test_number_boundaries(self):
        t = task()
        res = {c["id"]: c["passed"] for c in wo.check_artifact(t, "workers: 14.5\nports: 1160 and 6.0")}
        self.assertFalse(res["k1"])      # 14.5 is not 14
        self.assertTrue(res["k2"])       # 1160 does not contain a standalone 11
        self.assertTrue(res["k3"])       # 6.0 is not a standalone 6

    def test_run_oracle_null_and_summary(self):
        tasks = [task()]
        rows = wo.run(tasks, wo.oracle_receiver, repeats=2)
        self.assertEqual([(r["repeat"], r["failed"], r["total"]) for r in rows], [(0, 0, 5), (1, 0, 5)])
        null = wo.run(tasks, wo.null_receiver)
        self.assertEqual(null[0]["failed"], 3)  # every required check fails, no forbidden one
        s = wo.summarize(rows + null)
        self.assertEqual((s["runs"], s["checks"], s["failed"]), (3, 15, 3))
        self.assertEqual(s["by_class"]["required"], {"failed": 3, "total": 9, "rate": 0.3333})
        self.assertEqual(s["by_class"]["forbidden:superseded"]["failed"], 0)

    def test_error_reply_scores_no_checks(self):
        rows = wo.run([task()], lambda p, t: ph.Reply("", error="timeout"))
        self.assertEqual((rows[0]["total"], rows[0]["failed"]), (0, 0))
        self.assertEqual(wo.summarize(rows)["errors"], 1)

    def test_prompt_shows_thread_and_order_but_no_checks(self):
        t = task()
        p = wo.build_prompt(t)
        self.assertIn(PROSE, p)
        self.assertIn(t["work_order"], p)
        for leak in ("(?<!", "c7g\\.", "worker count", "trap", "forbidden", "reference"):
            self.assertNotIn(leak, p)

    def test_pilot_prompts_are_pinned(self):
        """EXP-0013's receivers saw exactly these prompts; later arms must not change them."""
        import hashlib
        h = hashlib.sha256((wo.RECEIVER_SYSTEM + "\x00" + wo.WORK_PROMPT).encode()).hexdigest()
        self.assertEqual(h, "bbaed260b841806ae989796c215c71cba28bad48e90e605ab61a7b4bf6bce150")

    def test_receiver_command_uses_own_system_prompt(self):
        cmd = ph.claude_command("haiku", wo.RECEIVER_SYSTEM)
        self.assertEqual(cmd[cmd.index("--system-prompt") + 1], wo.RECEIVER_SYSTEM)
        self.assertEqual(cmd[-2:], ["--model", "haiku"])
        default = ph.claude_command()
        self.assertEqual(default[default.index("--system-prompt") + 1], ph.RECEIVER_SYSTEM)

    def test_cli_check_and_oracle_run(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()) as buf:
            f = Path(tmp) / "tasks.json"
            f.write_text(json.dumps({"schema": wo.SCHEMA, "tasks": [task()]}))
            self.assertEqual(wo.main(["--tasks", str(f), "--check"]), 2)          # pilot spec fails
            self.assertIn('"ok": false', buf.getvalue())
            self.assertEqual(wo.main(["--tasks", str(f), "--check", "--no-spec"]), 0)
            out = Path(tmp) / "out.json"
            self.assertEqual(wo.main(["--tasks", str(f), "--no-spec", "--out", str(out)]), 0)
            data = json.loads(out.read_text())
            self.assertEqual(data["summary"]["failure_rate"], 0.0)
            self.assertEqual(data["rows"][0]["artifact"], task()["reference_artifact"])
            bad = copy.deepcopy(task())
            bad["schema_note"] = "x"
            f.write_text(json.dumps({"schema": "other", "tasks": [bad]}))
            with self.assertRaises(ValueError):
                wo.load_tasks(f)


if __name__ == "__main__":
    unittest.main()
