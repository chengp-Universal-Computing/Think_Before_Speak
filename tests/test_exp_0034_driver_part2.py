"""EXP-0034 driver part 2 (``research/experiments/exp_0034.py``), with fake model calls only.

The tasks are EXP-0024's frozen dev tasks (``cross_context_v1/dev.json``); copies renamed ``H8x``
stand in for held-out tasks where the analysis needs ``H`` ids. No ``cross_context_v2`` held-out
task is read.
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace

from research.benchmarks import cross_context as cc
from research.benchmarks.paired_handoff import Reply
from research.experiments import call_costs
from research.experiments import exp_0024 as part1
from research.experiments import exp_0024_runs as runs
from research.experiments import exp_0034 as drv
from research.experiments import exp_0034_analysis as an
from research.experiments import exp_0034_prompts as prompts
from research.experiments.exp_0034_sender import parse_sender_reply

DEV = drv.ROOT / "research/benchmarks/cross_context_v1/dev.json"
QUIET = {"log": lambda s: None, "version": lambda: "fake-cli 0", "pins": lambda: []}


class Fakes:
    """A call factory: the sender replies with the author's workspace, the writer with B words,
    receivers with the reference artifact. ``sender``/``writer``/``receiver`` override replies
    by task id (a list is used call by call); ``models`` overrides the reported model likewise."""

    def __init__(self, tasks, sender=None, writer=None, receiver=None, models=None, cost=0.01):
        self.by_id = {t["id"]: t for t in tasks}
        self.over = {"sender": sender or {}, "writer": writer or {}, "receiver": receiver or {}}
        self.models, self.cost = models or {}, cost
        self.calls: list[tuple[str, str, str]] = []
        self.lock = threading.Lock()

    def make_call(self, job):
        tid = job["key"].split(".")[0]
        t = self.by_id[tid]
        role = {prompts.SENDER_SYSTEM: "sender", prompts.WRITER_SYSTEM: "writer"}.get(job["system"], "receiver")
        default = {"sender": json.dumps(t["workspace"]), "writer": " ".join(["word"] * drv.budget(t)),
                   "receiver": t["reference_artifact"]}[role]

        def call(prompt: str) -> Reply:
            with self.lock:
                n = sum(1 for k, _m, _p in self.calls if k == job["key"])
                self.calls.append((job["key"], job["model"], prompt))
            text = self.over[role].get(tid, default)
            if isinstance(text, list):
                text = text[min(n, len(text) - 1)]
            model = self.models.get(job["key"], job["model"])
            if isinstance(model, list):
                model = model[min(n, len(model) - 1)]
            return Reply(text, seconds=0.1, input_tokens=100, output_tokens=10, cost_usd=self.cost, model=model)
        return call


def held(tasks):
    """Copies of the dev tasks with held-out-style ids (the analysis counts ``H`` tasks only)."""
    return [{**t, "id": f"H8{i}"} for i, t in enumerate(tasks)]


def placeholders(out: Path, names) -> None:
    """Empty chunk files, standing in for phases the registered order needs done first."""
    for name in names:
        (out / f"{name}.json").parent.mkdir(parents=True, exist_ok=True)
        (out / f"{name}.json").write_text(json.dumps({"rows": [], "missing": []}))


def audit_form(test, path: Path):
    """The call-cost audit's form: every selected row has a cost, and no costed dict is elsewhere."""
    data = json.loads(path.read_text())
    rows = call_costs.rows_of(data, "rows[]")
    test.assertTrue(all(call_costs.cost_of(r) is not None for r in rows), path)
    test.assertEqual({id(d) for d in call_costs.costed_dicts(data)}, {id(r) for r in rows}, path)


class Part1Prefix(unittest.TestCase):
    def test_part1_is_byte_identical(self):
        data = Path(drv.__file__).read_bytes()
        self.assertEqual(hashlib.sha256(data[:drv.PART1_BYTES]).hexdigest(), drv.PART1_SHA256)
        self.assertTrue(data[drv.PART1_BYTES:].startswith(b"\n\n# ==== part 2"))
        self.assertEqual(runs.COST_CAP_USD, drv.COST_CAP_USD)


class Jobs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = cc.load_tasks(DEV)

    def test_order_counts_and_missing_material(self):
        jobs = drv.receiver_jobs(self.tasks, repeats=2)
        self.assertEqual(len(jobs), len(self.tasks) * 6 * 2 * 2)
        self.assertEqual(len({j["key"] for j in jobs}), len(jobs))
        half = len(jobs) // 2
        self.assertTrue(all(j["model"] == "claude-haiku-5-5" for j in jobs[:half]))
        self.assertTrue(all(j["model"] == "claude-sonnet-5-5" for j in jobs[half:]))
        arms = [j["arm"] for j in jobs[:half]]
        self.assertEqual(list(dict.fromkeys(arms)), list(drv.ORDER))
        for j in jobs:
            t = next(x for x in self.tasks if x["id"] == j["task"])
            self.assertEqual(j["system"], part1.SYSTEM["G0"])
            if j["arm"] in ("3S", "5"):
                self.assertIn("missing", j)
                self.assertNotIn("prompt", j)
            else:
                self.assertEqual(j["prompt"], drv.build_prompt(t, j["arm"], drv.material(t, j["arm"])))
        ws = {t["id"]: t["workspace"] for t in self.tasks}
        dg = {t["id"]: "a digest" for t in self.tasks}
        full = drv.receiver_jobs(self.tasks, ("claude-haiku-5-5",), ("3S", "5"), 1, ws, dg)
        self.assertTrue(all("prompt" in j for j in full))

    def test_gold_jobs(self):
        jobs = drv.gold_jobs(self.tasks, "claude-opus-5-5")
        self.assertEqual([(j["arm"], j["label"], j["role"]) for j in jobs], [("2", "opus", "gold")] * len(self.tasks))
        t = self.tasks[0]
        self.assertEqual(jobs[0]["prompt"], part1.build_prompt(t, "2", "G0"))


class ModelRerun(unittest.TestCase):
    def test_another_model_is_rerun_once(self):
        t = cc.load_tasks(DEV)[0]
        job = {"key": f"{t['id']}.2.G0.haiku.r0", "model": "claude-haiku-5-5", "system": part1.SYSTEM["G0"]}
        f = Fakes([t], models={job["key"]: ["claude-sonnet-5-5", "claude-haiku-5-5"]})
        check = drv.ModelCheck(f.make_call)
        r = check(job)("p")
        self.assertEqual(r.model, "claude-haiku-5-5")
        self.assertAlmostEqual(r.cost_usd, 0.02)
        self.assertEqual(check.reported[job["key"]], ["claude-sonnet-5-5", "claude-haiku-5-5"])
        f = Fakes([t], models={job["key"]: ["claude-sonnet-5-5"]})          # still wrong: kept, once
        check = drv.ModelCheck(f.make_call)
        self.assertEqual(check(job)("p").model, "claude-sonnet-5-5")
        self.assertEqual(len(f.calls), 2)
        f = Fakes([t])
        check = drv.ModelCheck(f.make_call)
        check(job)("p")
        self.assertEqual(len(f.calls), 1)


class Material(unittest.TestCase):
    def setUp(self):
        self.tasks = cc.load_tasks(DEV)
        self.dir = tempfile.TemporaryDirectory()
        self.out = Path(self.dir.name)

    def tearDown(self):
        self.dir.cleanup()

    def test_senders_and_writers_built_once(self):
        f = Fakes(self.tasks)
        s = drv.run_phase("senders", self.tasks, self.out, make_call=f.make_call, **QUIET)
        w = drv.run_phase("writers", self.tasks, self.out, make_call=f.make_call, **QUIET)
        self.assertEqual(s["accepted"], {t["id"]: True for t in self.tasks})
        self.assertEqual(w["accepted"], {t["id"]: True for t in self.tasks})
        self.assertEqual(len(f.calls), 2 * len(self.tasks))
        by_key = {k: (m, p) for k, m, p in f.calls}
        for t in self.tasks:
            self.assertEqual(by_key[f"{t['id']}.sender"], ("claude-opus-5-5", prompts.sender_prompt(t)))
            self.assertEqual(by_key[f"{t['id']}.writer"],
                             ("claude-opus-5-5", prompts.writer_prompt(t, drv.budget(t))))
            rec = json.loads((self.out / "senders" / f"{t['id']}.json").read_text())
            self.assertEqual((rec["driver_sha256"], rec["cli_version"]), (drv.driver_sha256(), "fake-cli 0"))
            self.assertEqual(rec["prompt_sha256"], drv.sha256_text(prompts.sender_prompt(t)))
            audit_form(self, self.out / "senders" / f"{t['id']}.json")
            audit_form(self, self.out / "writers" / f"{t['id']}.json")
        again = drv.run_phase("senders", self.tasks, self.out, make_call=f.make_call, **QUIET)
        self.assertEqual(len(f.calls), 2 * len(self.tasks))                  # built once, reused
        self.assertEqual(again["usd"], 0)
        senders, writers = drv.load_material(self.out, self.tasks)
        for t in self.tasks:
            self.assertEqual(drv.material(t, "3S", workspace=senders[t["id"]]), runs.material(t, "3L"))
            self.assertEqual(writers[t["id"]], " ".join(["word"] * drv.budget(t)))
        spend = json.loads((self.out / "spend.json").read_text())
        self.assertAlmostEqual(spend["total_usd"], 0.01 * 2 * len(self.tasks))
        rep = drv.material_report(self.tasks, self.out)
        self.assertEqual([r["3S"]["concepts"] for r in rep], [len(t["workspace"]) for t in self.tasks])
        self.assertTrue(all(r["5"]["words"] == r["B"] and r["carried_3L"] == r["3S"]["carried"] for r in rep))
        costs = drv.material_costs(self.out, self.tasks, "sender")
        self.assertEqual(costs["mean_tokens"], 110)
        self.assertEqual(drv.models_apart(self.out, self.tasks), [])

    def test_a_changed_record_is_refused(self):
        f = Fakes(self.tasks)
        for phase in ("senders", "writers"):
            drv.run_phase(phase, self.tasks, self.out, make_call=f.make_call, **QUIET)
        p = self.out / "senders" / f"{self.tasks[0]['id']}.json"
        rec = json.loads(p.read_text())
        rec["rows"][0]["text"] = json.dumps(self.tasks[0]["workspace"][:-1])
        p.write_text(json.dumps(rec))
        with self.assertRaises(ValueError):
            drv.load_material(self.out, self.tasks)

    def test_retry_rerun_and_missing(self):
        t0, t1 = self.tasks[0], self.tasks[1]
        f = Fakes(self.tasks, sender={t0["id"]: ["no list here", "[]"]},
                  writer={t1["id"]: ["", " ".join(["word"] * drv.budget(t1))]},
                  models={f"{t1['id']}.sender": ["claude-sonnet-5-5", "claude-opus-5-5"]})
        drv.run_phase("senders", self.tasks, self.out, make_call=f.make_call, **QUIET)
        drv.run_phase("writers", self.tasks, self.out, make_call=f.make_call, **QUIET)
        s0 = json.loads((self.out / "senders" / f"{t0['id']}.json").read_text())
        self.assertFalse(s0["accepted"])
        self.assertEqual([r["parse"]["error"] for r in s0["rows"]],
                         ["no JSON list in the reply", "no concept survived"])
        s1 = json.loads((self.out / "senders" / f"{t1['id']}.json").read_text())
        self.assertEqual([(r["attempt"], r["model_reported"]) for r in s1["rows"]],
                         [(0, "claude-sonnet-5-5"), (0, "claude-opus-5-5")])
        self.assertEqual(s1["accepted_call"], 1)
        w1 = json.loads((self.out / "writers" / f"{t1['id']}.json").read_text())
        self.assertEqual([r["issues"] for r in w1["rows"]], [["empty"], []])
        self.assertEqual(w1["accepted_call"], 1)
        self.assertEqual(drv.models_apart(self.out, self.tasks), [])
        self.assertEqual(drv.material_costs(self.out, self.tasks, "sender")["per_task"][t0["id"]]["calls"], 2)
        dev = drv.run_phase("dev", self.tasks, self.out, make_call=f.make_call, **QUIET)
        self.assertEqual([c["chunk"] for c in dev["chunks"]], ["dev/haiku", "dev/sonnet"])
        for name in ("haiku", "sonnet"):
            data = json.loads((self.out / "dev" / f"{name}.json").read_text())
            self.assertEqual(len(data["rows"]), len(self.tasks) * 6 - 1)
            self.assertEqual([(r["task"], r["arm"], r["error"]) for r in data["missing"]], [(t0["id"], "3S", drv.MISSING)])
            m = data["missing"][0]
            self.assertNotIn("cost_usd", m)
            self.assertTrue(all(not c["passed"] for c in m["checks"] if c["kind"] == "required"))
            self.assertEqual({o["outcome"] for o in m["referents"].values()}, {"omitted"})
            audit_form(self, self.out / "dev" / f"{name}.json")


class Phases(unittest.TestCase):
    def setUp(self):
        self.tasks = held(cc.load_tasks(DEV))
        self.dir = tempfile.TemporaryDirectory()
        self.out = Path(self.dir.name)

    def tearDown(self):
        self.dir.cleanup()

    def test_pins_refuse_before_any_call(self):
        f = Fakes(self.tasks)
        with self.assertRaises(RuntimeError):
            drv.run_phase("senders", self.tasks, self.out, make_call=f.make_call,
                          **{**QUIET, "pins": lambda: ["tbs/linker.py: sha256 differs"]})
        self.assertEqual(f.calls, [])
        self.assertFalse((self.out / "spend.json").exists())

    def test_registered_order_and_the_analysis(self):
        t0 = self.tasks[0]
        f = Fakes(self.tasks, receiver={t0["id"]: ""})      # gold and receivers on H80 write nothing
        for phase in ("gold", "dev", "senders"):
            with self.assertRaises(RuntimeError):         # material first; held-out material after dev
                drv.run_phase(phase, self.tasks, self.out, make_call=f.make_call, **QUIET)
        placeholders(self.out, drv.DEV_CHUNKS)
        for phase in ("senders", "writers"):
            drv.run_phase(phase, self.tasks, self.out, make_call=f.make_call, **QUIET)
        with self.assertRaises(RuntimeError):             # gold before the held-out receivers
            drv.run_phase("heldout", self.tasks, self.out, make_call=f.make_call, **QUIET)
        gold = drv.run_phase("gold", self.tasks, self.out, make_call=f.make_call, **QUIET)
        self.assertEqual([c["chunk"] for c in gold["chunks"]], ["gold/opus", "gold/sonnet"])
        rows = drv.load_rows(self.out, "gold")
        self.assertEqual({(r["model"], r["label"], r["arm"]) for r in rows},
                         {("claude-opus-5-5", "opus", "2"), ("claude-sonnet-5-5", "sonnet", "2")})
        _keep, info = drv.gold_account(self.tasks, self.out)
        suspect = info["suspect"]
        n_req = sum(1 for c in t0["checks"] if c["kind"] == "required")
        self.assertEqual(len(suspect), n_req)                 # every H80 required check
        with self.assertRaises(RuntimeError):             # verdicts first
            drv.run_phase("heldout", self.tasks, self.out, make_call=f.make_call, **QUIET)
        (self.out / "gold_verdicts.json").write_text(json.dumps({"keep": suspect[:-1], "drop": suspect[-1:]}))
        n_before = len(f.calls)
        res = drv.run_phase("heldout", self.tasks, self.out, make_call=f.make_call, **QUIET)
        names = [c["chunk"] for c in res["chunks"]]
        self.assertEqual(names, [f"heldout/{m}_arm{a}" for m in ("haiku", "sonnet") for a in drv.ORDER])
        recv = f.calls[n_before:]
        self.assertEqual(len(recv), len(self.tasks) * 6 * 2 * 2)
        models = [m for _k, m, _p in recv]
        self.assertEqual(models, sorted(models, key=lambda m: m != "claude-haiku-5-5"))   # haiku first
        sonnet_arms = [k.split(".")[1] for k, m, _p in recv if m == "claude-sonnet-5-5"]
        self.assertEqual(list(dict.fromkeys(sonnet_arms)), list(drv.ORDER))
        again = drv.run_phase("heldout", self.tasks, self.out, make_call=f.make_call, **QUIET)
        self.assertEqual(len(f.calls), n_before + len(recv))  # written chunks never run again
        self.assertEqual(again["usd"], 0)
        for p in sorted((self.out / "heldout").glob("*.json")) + sorted((self.out / "gold").glob("*.json")):
            audit_form(self, p)
        keep, info = drv.gold_account(self.tasks, self.out)
        self.assertEqual(info["pending"], [])
        rows = drv.load_rows(self.out, "heldout")
        q1 = an.q1(rows, "claude-haiku-5-5", keep)
        self.assertEqual(q1["success_a"], q1["success_b"])        # same artifacts on every arm
        self.assertAlmostEqual(q1["token_ratio"], 1.0)
        s = drv.material_costs(self.out, self.tasks, "sender")
        w = drv.material_costs(self.out, self.tasks, "writer")
        q5 = an.q5(rows, "claude-haiku-5-5", s["mean_tokens"], s["mean_usd"], keep)
        self.assertEqual(q5["tasks"], len(self.tasks))        # H80 keeps all but one check
        self.assertEqual(keep[t0["id"]], set(k.split(":", 1)[1] for k in suspect[:-1]))
        q6 = an.q6(rows, "claude-haiku-5-5", s["mean_usd"], w["mean_usd"], keep, bootstrap=False,
                   apart=drv.models_apart(self.out, self.tasks))
        self.assertTrue(q6["matched"])
        spend = json.loads((self.out / "spend.json").read_text())
        n_calls = len(f.calls)
        self.assertAlmostEqual(spend["total_usd"], 0.01 * n_calls)
        self.assertAlmostEqual(sum(p["usd"] for p in spend["phases"]), spend["total_usd"])

    def test_cost_cap_stops_material(self):
        self.out.mkdir(exist_ok=True)
        (self.out / "spend.json").write_text(json.dumps({"cap_usd": 15.0, "phases": [], "total_usd": 15.0}))
        placeholders(self.out, drv.DEV_CHUNKS)
        f = Fakes(self.tasks)
        drv.run_phase("senders", self.tasks, self.out, make_call=f.make_call, **QUIET)
        self.assertEqual(f.calls, [])
        rec = json.loads((self.out / "senders" / f"{self.tasks[0]['id']}.json").read_text())
        self.assertEqual((rec["accepted"], rec["stopped"], rec["rows"]), (False, "cost_cap", []))

    def test_elicitors(self):
        class Elicitor:
            made: list[str] = []

            def __init__(self, model):
                self.model, self.n = model, 0
                Elicitor.made.append(model)

            def ask(self, text):
                self.n += 1
                reported = "claude-sonnet-5-5" if (self.model == "claude-opus-5-5" and self.n == 1) else self.model
                reply = SimpleNamespace(cost_usd=0.02, input_tokens=5, output_tokens=5, model=reported)
                return SimpleNamespace(issues=[{"kind": "dangling_reference", "span": "x"}], replies=[reply], error="")

        placeholders(self.out, drv.HELDOUT_CHUNKS)
        res = drv.run_phase("elicit", self.tasks, self.out, make_elicitor=Elicitor, **QUIET)
        self.assertEqual(Elicitor.made, ["claude-haiku-5-5", "claude-opus-5-5"])
        data = json.loads((self.out / "elicit_tasks.json").read_text())
        self.assertEqual([(r["label"], r["model"]) for r in data["rows"]],
                         [("haiku", "claude-haiku-5-5")] * 2 + [("opus", "claude-opus-5-5")] * 2)
        first_opus = data["rows"][2]
        self.assertEqual(first_opus["models_reported"], ["claude-sonnet-5-5", "claude-opus-5-5"])
        self.assertAlmostEqual(first_opus["cost_usd"], 0.04)
        self.assertAlmostEqual(res["usd"], 0.02 * 5)
        audit_form(self, self.out / "elicit_tasks.json")
        with self.assertRaises(FileExistsError):
            drv.run_phase("elicit", self.tasks, self.out, make_elicitor=Elicitor, **QUIET)


class Cli(unittest.TestCase):
    def test_pins_command(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(drv.main(["pins"]), 0)
        self.assertEqual(json.loads(out.getvalue())["problems"], [])

    def test_a_phase_runs_on_its_own_set(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            drv.main(["run", "--phase", "gold", "--set", "dev"])
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            drv.main(["run", "--phase", "senders"])

    def test_make_cli_call_needs_a_model(self):
        with self.assertRaises(ValueError):
            drv.make_cli_call({"key": "k", "model": None, "system": "s"})

    def test_cli_version_reads_the_runner(self):
        ran = []

        def runner(cmd, **kw):
            ran.append(cmd)
            return SimpleNamespace(stdout="9.9.9 (Claude Code)\n", stderr="")
        self.assertEqual(drv.cli_version(runner), "9.9.9 (Claude Code)")
        self.assertEqual(ran, [["claude", "--version"]])

        def broken(cmd, **kw):
            raise FileNotFoundError("claude")
        self.assertEqual(drv.cli_version(broken), "unknown (FileNotFoundError)")


if __name__ == "__main__":
    unittest.main()
