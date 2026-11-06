"""EXP-0044 driver (``research/experiments/exp_0044.py``), with fake model calls only.

The tasks are EXP-0024's frozen dev tasks (``cross_context_v1/dev.json``); copies renamed ``H8x``
stand in for held-out tasks. No ``cross_context_v3`` task is loaded: the only v3 file these tests
touch is the merged file, which ``task_problems`` hashes (as ``research.frozen check`` does).
"""

from __future__ import annotations

import contextlib
import io
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from research.benchmarks import cross_context as cc
from research.experiments import exp_0024 as part1
from research.experiments import exp_0034 as base
from research.experiments import exp_0044 as drv
from tbs import packet02
from tbs.candidates import packet02_linker_v2
from tbs.resolver import Unit
from tests.test_exp_0034_driver_part2 import Fakes, audit_form, held, placeholders

DEV = drv.ROOT / "research/benchmarks/cross_context_v1/dev.json"


def ok() -> list[str]:
    return []


QUIET = {"log": lambda s: None, "version": lambda: "fake-cli 0", "pins": ok, "v2_check": ok, "registered": ok,
         "no_v2": lambda: False}
GOOD_VALIDITY = {"task_check_issues": 0, "oracle_ok": True, "oracle_checks_ok": True, "null_ok": True,
                 "required_in_message_or_order": 0, "arm2_missing": 0, "arm2_inputs_missing": 0}


def dev_chunks(out: Path, arms=drv.ORDER) -> None:
    """Dev chunk placeholders that record the arms they ran (the held-out receivers check them)."""
    placeholders(out, drv.DEV_CHUNKS)
    for name in drv.DEV_CHUNKS:
        (out / f"{name}.json").write_text(json.dumps({"rows": [], "missing": [], "arms": list(arms)}))


def strings(obj):
    """Every string inside a JSON-like value, keys included."""
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from strings(v)


class Constants(unittest.TestCase):
    def test_arms_order_slots_and_cap(self):
        self.assertEqual(drv.ORDER, ("2", "3", "3S2", "3S", "5", "3L2", "3L"))      # plan §7, step 9
        self.assertEqual(drv.arms_for(False), ("2", "3", "3S", "5", "3L"))
        self.assertNotIn("1", drv.SLOT)
        self.assertEqual({drv.SLOT[a] for a in ("3L", "3S", "3L2", "3S2")}, {"3L"})
        self.assertEqual(drv.SLOT["5"], "4")
        self.assertEqual(drv.COST_CAP_USD, 10.0)
        self.assertEqual(drv.REPEATS, {"dev": 1, "heldout": 2})
        self.assertEqual(drv.RECEIVERS, ("claude-haiku-5-5", "claude-sonnet-5-5"))
        self.assertEqual(len(drv.heldout_chunks()), 14)
        self.assertEqual(len(drv.heldout_chunks(False)), 10)
        self.assertNotIn("elicit", drv.PHASES)

    def test_pins_are_p11_and_the_reused_modules_at_their_frozen_hashes(self):
        for rel in drv.Q4_ONLY:
            self.assertNotIn(rel, drv.PINNED)
        for rel, digest in base.PINNED.items():
            if rel not in drv.Q4_ONLY:
                self.assertEqual(drv.PINNED[rel], digest)
        reg = json.loads((drv.ROOT / "research/frozen.json").read_text(encoding="utf-8"))
        entries = reg["entries"] if isinstance(reg, dict) else reg
        frozen = {e["path"]: e.get("sha256") for e in entries}
        for rel, digest in drv.PINNED.items():
            if rel not in drv.MATERIAL_DEPS:          # pinned here only (review D5)
                self.assertEqual(frozen.get(rel), digest, rel)
        self.assertEqual(drv.pin_problems(), [])

    def test_every_tbs_module_the_material_imports_is_pinned(self):   # review D5
        import re
        seen, todo = set(), ["tbs/packet02.py", "tbs/candidates/packet02_linker_v2.py"]
        while todo:
            rel = todo.pop()
            if rel in seen:
                continue
            seen.add(rel)
            text = (drv.ROOT / rel).read_text(encoding="utf-8")
            for mod in re.findall(r"^from (tbs(?:\.\w+)+|\.\w+) import", text, re.M):
                path = ("tbs/" + mod[1:] if mod.startswith(".") else mod.replace(".", "/")) + ".py"
                if (drv.ROOT / path).is_file():
                    todo.append(path)
            for mod in re.findall(r"^from tbs import (\w+)", text, re.M):
                todo.append(f"tbs/{mod}.py")
            for mod in re.findall(r"^from tbs\.candidates import (\w+)", text, re.M):
                todo.append(f"tbs/candidates/{mod}.py")
        covered = set(drv.PINNED) | {drv.V2_FILE, drv.V2_COMPILE}
        self.assertEqual(sorted(seen - covered), [])
        self.assertIn("tbs/closure.py", seen)

    def test_task_files_by_hash(self):
        self.assertEqual(drv.task_problems("dev"), [])
        self.assertEqual(drv.task_problems("heldout"), [])
        self.assertEqual(drv.TASKS_SHA256["dev"], base.TASKS_SHA256["dev"])
        reg = json.loads((drv.ROOT / "research/frozen.json").read_text(encoding="utf-8"))
        entries = reg["entries"] if isinstance(reg, dict) else reg
        frozen = {e["path"]: e.get("sha256") for e in entries}
        self.assertEqual(frozen["research/benchmarks/cross_context_v3/merged/heldout.json"],
                         drv.TASKS_SHA256["heldout"])

    def test_linker_v2_is_refused_on_this_tree_since_its_rejection(self):
        # Until Cycle 05 this asserted [] (the addendum, Amendment 4, was recorded). Linker v2 is now
        # rejected for promotion (D-03; research/candidates/AUDIT-0001-linker-v2.md), and the frozen
        # driver refuses a rejected linker, which is safe: EXP-0044 is never to be rerun.
        self.assertEqual(drv.v2_problems(), ["linker_v2: status rejected"])


class V2Gate(unittest.TestCase):
    """P12 and P22 on copies of the pool, the record and linker v2's files."""

    # The pool as registered for EXP-0044 (session 58's commit d8d98a7), before Cycle 05 appended the
    # scored and rejected steps (research/candidates/AUDIT-0001-linker-v2.md): these tests check the
    # gate's logic on the registered state, which the live pool no longer is.
    REGISTERED_POOL = "d8d98a7"

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.root = Path(self.dir.name)
        for rel in (drv.POOL, drv.RECORD, drv.V2_FILE, drv.V2_COMPILE, "research/review/records/REV-0009.json"):
            (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(drv.ROOT / rel, self.root / rel)
        registered = subprocess.run(["git", "show", f"{self.REGISTERED_POOL}:{drv.POOL}"], cwd=drv.ROOT,
                                    capture_output=True, check=True).stdout
        (self.root / drv.POOL).write_bytes(registered)

    def tearDown(self):
        self.dir.cleanup()

    def edit_entry(self, fn):
        p = self.root / drv.POOL
        pool = json.loads(p.read_text(encoding="utf-8"))
        entry = next(e for e in pool["candidates"] if e["id"] == drv.POOL_ID)
        fn(entry)
        p.write_text(json.dumps(pool), encoding="utf-8")

    def test_the_copies_pass(self):
        self.assertEqual(drv.v2_problems(self.root), [])

    def test_no_addendum_step(self):
        self.edit_entry(lambda e: e.update(history=[s for s in e["history"] if s["status"] != "preregistered"]))
        self.assertTrue(any("no preregistered step" in p for p in drv.v2_problems(self.root)))

    def test_a_preregistered_step_citing_another_record(self):
        def other(e):
            for s in e["history"]:
                if s["status"] == "preregistered":
                    s["evidence"] = ["research/experiments/EXP-0045-linker-v2.md"]
        self.edit_entry(other)
        self.assertTrue(any("no preregistered step" in p for p in drv.v2_problems(self.root)))

    def test_no_batch_passed(self):
        self.edit_entry(lambda e: e.update(history=[s for s in e["history"] if s["status"] != "batch_passed"]))
        self.assertTrue(any("batch_passed" in p for p in drv.v2_problems(self.root)))

    def test_rejected(self):
        self.edit_entry(lambda e: e.update(status="rejected"))
        self.assertTrue(any("status rejected" in p for p in drv.v2_problems(self.root)))

    def test_the_record_must_state_both_hashes(self):
        p = self.root / drv.RECORD
        text = p.read_text(encoding="utf-8")
        p.write_text(text.replace(drv.V2_COMPILE_SHA256, "x"), encoding="utf-8")
        self.assertTrue(any("compile function" in q for q in drv.v2_problems(self.root)))
        sha = json.loads((self.root / drv.POOL).read_text(encoding="utf-8"))
        entry = next(e for e in sha["candidates"] if e["id"] == drv.POOL_ID)
        p.write_text(text.replace(entry["sha256"], "y"), encoding="utf-8")
        self.assertTrue(any("linker v2's sha256" in q for q in drv.v2_problems(self.root)))

    def test_a_changed_linker_file(self):
        with (self.root / drv.V2_FILE).open("a", encoding="utf-8") as fh:
            fh.write("\n# changed\n")
        self.assertTrue(any("differs from the addendum" in p for p in drv.v2_problems(self.root)))

    def test_a_changed_compile_function(self):
        with (self.root / drv.V2_COMPILE).open("a", encoding="utf-8") as fh:
            fh.write("\n# changed\n")
        self.assertTrue(any(drv.V2_COMPILE in p for p in drv.v2_problems(self.root)))

    def test_another_linker_under_a_new_pool_hash(self):     # review D4 (R5)
        v1 = (drv.ROOT / "tbs/linker.py").read_bytes()
        (self.root / drv.V2_FILE).write_bytes(v1)            # linker v1's bytes, whose hash Amendment 4 states
        v1_sha = drv.sha256_file(drv.ROOT / "tbs/linker.py")
        self.edit_entry(lambda e: e.update(sha256=v1_sha))
        probs = drv.v2_problems(self.root)
        self.assertTrue(any("not the addendum's" in p for p in probs), probs)
        self.assertTrue(any("no passed batch record" in p for p in probs), probs)

    def test_batch_passed_must_cite_a_passed_batch_of_this_hash(self):
        p = self.root / "research/review/records/REV-0009.json"
        rec = json.loads(p.read_text(encoding="utf-8"))
        rec["candidate"]["sha256"] = "0" * 64
        p.write_text(json.dumps(rec), encoding="utf-8")
        self.assertTrue(any("no passed batch record" in q for q in drv.v2_problems(self.root)))

    def test_a_second_addendum_and_the_order(self):           # P23; preregistered after batch_passed
        def twice(e):
            pre = next(s for s in e["history"] if s["status"] == "preregistered")
            e["history"].append(dict(pre))
        self.edit_entry(twice)
        self.assertTrue(any("more than one" in p for p in drv.v2_problems(self.root)))
        self.tearDown()
        self.setUp()

        def swap(e):
            h = e["history"]
            i, j = [k for k, s in enumerate(h) if s["status"] in ("batch_passed", "preregistered")]
            h[i], h[j] = h[j], h[i]
        self.edit_entry(swap)
        self.assertTrue(any("before batch_passed" in p for p in drv.v2_problems(self.root)))

    def test_retired_and_another_file(self):
        self.edit_entry(lambda e: e.update(status="retired"))
        self.assertTrue(any("status retired" in p for p in drv.v2_problems(self.root)))
        self.edit_entry(lambda e: e.update(status="preregistered", file="tbs/linker.py"))
        self.assertTrue(any("the pool names" in p for p in drv.v2_problems(self.root)))

    def test_v2_material_is_not_built_while_refused(self):
        t = cc.load_tasks(DEV)[0]
        with self.assertRaises(RuntimeError):
            drv.material(t, "3L2", check=lambda: ["refused"])
        with self.assertRaises(RuntimeError):
            drv.material(t, "3S2", workspace=t["workspace"], check=lambda: ["refused"])


class Jobs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = cc.load_tasks(DEV)

    def test_order_counts_missing_and_v2_material(self):
        jobs = drv.receiver_jobs(self.tasks, repeats=2, check=ok)
        self.assertEqual(len(jobs), len(self.tasks) * 7 * 2 * 2)
        self.assertEqual(len({j["key"] for j in jobs}), len(jobs))
        half = len(jobs) // 2
        self.assertTrue(all(j["model"] == "claude-haiku-5-5" for j in jobs[:half]))
        self.assertEqual(list(dict.fromkeys(j["arm"] for j in jobs[:half])), list(drv.ORDER))
        for j in jobs:
            t = next(x for x in self.tasks if x["id"] == j["task"])
            self.assertEqual(j["system"], part1.SYSTEM["G0"])
            if j["arm"] in ("3S", "3S2", "5"):
                self.assertIn("missing", j)
                self.assertNotIn("prompt", j)
            else:
                self.assertEqual(j["prompt"], drv.build_prompt(t, j["arm"], drv.material(t, j["arm"], check=ok)))
        for t in self.tasks:
            v2 = packet02.render_markdown(packet02_linker_v2.compile_message(t["message"], Unit(t["workspace"])))
            self.assertEqual(drv.material(t, "3L2", check=ok), v2)
            self.assertEqual(drv.material(t, "3S2", workspace=t["workspace"], check=ok), v2)
            self.assertEqual(drv.material(t, "3S", workspace=t["workspace"]), drv.material(t, "3L"))
            self.assertEqual(drv.build_prompt(t, "3S2", "M"), part1.build_prompt(t, "3L", "G0", "M"))
            self.assertEqual(drv.build_prompt(t, "5", "M"), part1.build_prompt(t, "4", "G0", "M"))
        ws = {t["id"]: t["workspace"] for t in self.tasks}
        dg = {t["id"]: "a digest" for t in self.tasks}
        full = drv.receiver_jobs(self.tasks, ("claude-haiku-5-5",), ("3S", "3S2", "5"), 1, ws, dg, check=ok)
        self.assertTrue(all("prompt" in j for j in full))
        no_v2 = drv.receiver_jobs(self.tasks, arms=drv.arms_for(False), check=lambda: ["never asked"])
        self.assertFalse({j["arm"] for j in no_v2} & set(drv.V2_ARMS))

    def test_some_dev_task_differs_between_the_linkers(self):
        self.assertTrue(any(drv.material(t, "3L2", check=ok) != drv.material(t, "3L") for t in self.tasks))

    def test_gold_jobs_are_exp_0034s(self):
        jobs = drv.gold_jobs(self.tasks, "claude-opus-5-5")
        self.assertEqual(jobs[0]["prompt"], part1.build_prompt(self.tasks[0], "2", "G0"))


class Phases(unittest.TestCase):
    def setUp(self):
        self.dev = cc.load_tasks(DEV)
        self.tasks = held(self.dev)
        self.dir = tempfile.TemporaryDirectory()
        self.out = Path(self.dir.name)

    def tearDown(self):
        self.dir.cleanup()

    def write_validity(self, rows):
        (self.out / "validity_heldout.json").write_text(json.dumps(rows))

    def test_refusals_come_before_any_call(self):
        f = Fakes(self.tasks)
        dev_chunks(self.out)
        self.write_validity([{"task": t["id"], **GOOD_VALIDITY} for t in self.tasks])
        for phase in ("senders", "writers", "gold", "heldout"):
            with self.assertRaises(RuntimeError) as cm:
                drv.run_phase(phase, self.tasks, self.out, make_call=f.make_call,
                              **{**QUIET, "registered": lambda: ["not registered"]})
            self.assertIn("step 5a", str(cm.exception))
        with self.assertRaises(RuntimeError):
            drv.run_phase("senders", self.tasks, self.out, make_call=f.make_call,
                          **{**QUIET, "pins": lambda: ["tbs/linker.py: sha256 differs"]})
        g = Fakes(self.dev)
        for phase in ("senders", "writers"):
            drv.run_phase(phase, self.dev, self.out, make_call=g.make_call, **QUIET)
        n = len(g.calls)
        with self.assertRaises(RuntimeError) as cm:
            drv.run_phase("dev", self.dev, self.out, make_call=g.make_call, **{**QUIET, "v2_check": lambda: ["no"]})
        self.assertIn("P12", str(cm.exception))
        self.assertEqual(f.calls, [])
        self.assertEqual(len(g.calls), n)

    def test_a_mixed_task_list_is_held_out(self):            # review D2 (R1)
        f = Fakes(self.dev + self.tasks)
        asked = []

        def refuse():
            asked.append(1)
            return ["not registered"]
        for phase in ("senders", "writers"):
            with self.assertRaises(RuntimeError):
                drv.run_phase(phase, self.dev + self.tasks, self.out, make_call=f.make_call,
                              **{**QUIET, "registered": refuse})
        with self.assertRaises(ValueError):
            drv.run_phase("dev", self.dev + self.tasks, self.out, make_call=f.make_call, **QUIET)
        for phase in ("gold", "heldout"):
            with self.assertRaises(ValueError):
                drv.run_phase(phase, self.dev + self.tasks, self.out, make_call=f.make_call, **QUIET)
        self.assertEqual(len(asked), 2)
        self.assertEqual(f.calls, [])

    def test_the_no_v2_note_decides_the_arms(self):          # review D3 (R4)
        f = Fakes(self.dev)
        for phase in ("senders", "writers"):
            drv.run_phase(phase, self.dev, self.out, make_call=f.make_call, **QUIET)
        n = len(f.calls)
        with self.assertRaises(RuntimeError) as cm:          # v2=False without the note
            drv.run_phase("dev", self.dev, self.out, make_call=f.make_call, v2=False, **QUIET)
        self.assertIn("no-v2 note", str(cm.exception))
        with self.assertRaises(RuntimeError):                # v2=True with the note
            drv.run_phase("dev", self.dev, self.out, make_call=f.make_call, **{**QUIET, "no_v2": lambda: True})
        self.assertEqual(len(f.calls), n)
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / drv.RECORD).parent.mkdir(parents=True)
            (root / drv.RECORD).write_text("# x\n\nthe no-v2 note is mentioned, not written\n", encoding="utf-8")
            self.assertFalse(drv.no_v2_noted(root))
            (root / drv.RECORD).write_text("# x\n\n## The no-v2 note (2026-11-05)\n", encoding="utf-8")
            self.assertTrue(drv.no_v2_noted(root))
        self.assertFalse(drv.no_v2_noted())                  # this tree: the addendum, no note

    def test_held_out_receivers_need_the_dev_run_with_the_same_arms(self):   # review D3
        h = held(self.dev)
        f = Fakes(h)
        dev_chunks(self.out, drv.arms_for(False))
        self.write_validity([{"task": t["id"], **GOOD_VALIDITY} for t in h])
        for phase in ("senders", "writers"):
            drv.run_phase(phase, h, self.out, make_call=f.make_call, **QUIET)
        drv._save_once(self.out / "material_heldout.json", drv.material_report(h, self.out, check=ok))
        drv.run_phase("gold", h, self.out, make_call=f.make_call, **QUIET)
        (self.out / "gold_verdicts.json").write_text(json.dumps({"keep": [], "drop": []}))
        n = len(f.calls)
        with self.assertRaises(RuntimeError) as cm:
            drv.run_phase("heldout", h, self.out, make_call=f.make_call, **QUIET)
        self.assertIn("dev chunk", str(cm.exception))
        with self.assertRaises(RuntimeError) as cm:          # a failing v2 check stops the held-out run too
            dev_chunks(self.out)
            drv.run_phase("heldout", h, self.out, make_call=f.make_call, **{**QUIET, "v2_check": lambda: ["no"]})
        self.assertIn("P12", str(cm.exception))
        self.assertEqual(len(f.calls), n)

    def test_gold_needs_the_material_counts_of_these_tasks_and_arms(self):   # review D3
        f = Fakes(self.tasks)
        dev_chunks(self.out)
        self.write_validity([{"task": t["id"], **GOOD_VALIDITY} for t in self.tasks])
        for phase in ("senders", "writers"):
            drv.run_phase(phase, self.tasks, self.out, make_call=f.make_call, **QUIET)
        n = len(f.calls)
        without_v2 = drv.material_report(self.tasks, self.out, v2=False)
        (self.out / "material_heldout.json").write_text(json.dumps(without_v2))
        with self.assertRaises(RuntimeError) as cm:
            drv.run_phase("gold", self.tasks, self.out, make_call=f.make_call, **QUIET)
        self.assertIn("other arms", str(cm.exception))
        (self.out / "material_heldout.json").write_text(json.dumps(drv.material_report(self.tasks[:1], self.out, check=ok)))
        with self.assertRaises(RuntimeError) as cm:
            drv.run_phase("gold", self.tasks, self.out, make_call=f.make_call, **QUIET)
        self.assertIn("not those of these tasks", str(cm.exception))
        self.assertEqual(len(f.calls), n)
        with self.assertRaises(RuntimeError):                # v2 material is not built while refused
            drv.material_report(self.tasks, self.out, check=lambda: ["refused"])

    def test_held_out_logs_show_no_error_text(self):         # pipeline review V2 (session 59)
        f = Fakes(self.tasks)
        dev_chunks(self.out)
        self.write_validity([{"task": t["id"], **GOOD_VALIDITY} for t in self.tasks])
        for phase in ("senders", "writers"):
            drv.run_phase(phase, self.tasks, self.out, make_call=f.make_call, **QUIET)
        (self.out / "material_heldout.json").write_text(json.dumps(drv.material_report(self.tasks, self.out, check=ok)))
        secret = "PART OF A REPLY 0123456789"

        def failing(job):
            inner = f.make_call(job)

            def call(prompt):
                inner(prompt)
                raise RuntimeError(secret)
            return call
        lines: list[str] = []
        drv.run_phase("gold", self.tasks, self.out, make_call=failing, **{**QUIET, "log": lines.append})
        calls = [ln for ln in lines if " err=" in ln]
        self.assertEqual(len(calls), 2 * len(self.tasks))
        self.assertTrue(all(" err=<" in ln for ln in calls), calls)
        self.assertFalse(any(secret in ln for ln in lines), lines)
        rows = json.loads((self.out / "gold" / "opus.json").read_text())["rows"]
        self.assertTrue(rows and all(secret in r["error"] for r in rows))      # the record keeps it

    def test_quiet_errors_keeps_lines_without_an_error(self):   # pipeline review V2
        got: list[str] = []
        q = drv.quiet_errors(got.append)
        err = "exit 1: some reply text"
        for line in ("H80.2.G0.opus.r0     1.0s out=10     err=- total=$0.01",
                     f"H80.2.G0.opus.r0     1.0s out=10     err={err} total=$0.01",
                     "sender H80: calls=1 accepted=True stopped=None usd=0.0100 total=$0.01"):
            q(line)
        self.assertEqual(got[0], "H80.2.G0.opus.r0     1.0s out=10     err=- total=$0.01")
        self.assertEqual(got[1], f"H80.2.G0.opus.r0     1.0s out=10     err=<{len(err)} characters, in the chunk record> total=$0.01")
        self.assertEqual(got[2], "sender H80: calls=1 accepted=True stopped=None usd=0.0100 total=$0.01")

    def test_the_validity_counts_must_be_these_tasks(self):  # review D6 (R3)
        f = Fakes(self.tasks)
        dev_chunks(self.out)
        for rows in ([], [{"task": "D99", **GOOD_VALIDITY}], [{"task": t["id"], **GOOD_VALIDITY} for t in self.tasks[1:]]):
            self.write_validity(rows)
            for phase in ("senders", "writers"):
                with self.assertRaises(RuntimeError) as cm:
                    drv.run_phase(phase, self.tasks, self.out, make_call=f.make_call, **QUIET)
                self.assertIn("validity", str(cm.exception))
        self.assertEqual(f.calls, [])

    def test_each_receiver_phase_runs_on_its_own_tasks(self):
        f = Fakes(self.tasks + self.dev)
        with self.assertRaises(ValueError):
            drv.run_phase("dev", self.tasks, self.out, make_call=f.make_call, **QUIET)
        for phase in ("gold", "heldout"):
            with self.assertRaises(ValueError):
                drv.run_phase(phase, self.dev, self.out, make_call=f.make_call, **QUIET)
        self.assertEqual(f.calls, [])

    def test_the_dev_run_needs_no_registration_and_records_its_arms(self):
        f = Fakes(self.dev)
        late = {**QUIET, "registered": lambda: ["not registered"]}
        for phase in ("senders", "writers"):
            drv.run_phase(phase, self.dev, self.out, make_call=f.make_call, **late)
        res = drv.run_phase("dev", self.dev, self.out, make_call=f.make_call, **late)
        self.assertEqual([c["chunk"] for c in res["chunks"]], ["dev/haiku", "dev/sonnet"])
        for name in ("haiku", "sonnet"):
            data = json.loads((self.out / "dev" / f"{name}.json").read_text())
            self.assertEqual(data["arms"], list(drv.ORDER))
            self.assertEqual(len(data["rows"]), len(self.dev) * 7)
            audit_form(self, self.out / "dev" / f"{name}.json")
        self.assertEqual(len(f.calls), 2 * len(self.dev) + 2 * 7 * len(self.dev))
        spend = json.loads((self.out / "spend.json").read_text())
        self.assertEqual(spend["cap_usd"], 10.0)
        self.assertAlmostEqual(spend["total_usd"], 0.01 * len(f.calls))
        other = Path(self.dir.name) / "no_v2"
        g = Fakes(self.dev)
        for phase in ("senders", "writers", "dev"):
            drv.run_phase(phase, self.dev, other, make_call=g.make_call, v2=False,
                          **{**QUIET, "v2_check": lambda: ["never asked"], "no_v2": lambda: True})
        data = json.loads((other / "dev" / "haiku.json").read_text())
        self.assertEqual(data["arms"], ["2", "3", "3S", "5", "3L"])

    def test_registered_order_counts_and_the_held_out_run(self):
        t0 = self.tasks[0]
        f = Fakes(self.tasks, receiver={t0["id"]: ""})        # gold and receivers on H80 write nothing
        for phase in ("gold", "senders"):
            with self.assertRaises(RuntimeError):            # material first; held-out material after dev
                drv.run_phase(phase, self.tasks, self.out, make_call=f.make_call, **QUIET)
        dev_chunks(self.out)
        with self.assertRaises(RuntimeError) as cm:          # step 6 before step 7
            drv.run_phase("senders", self.tasks, self.out, make_call=f.make_call, **QUIET)
        self.assertIn("validity", str(cm.exception))
        self.write_validity([{"task": t["id"], **GOOD_VALIDITY, "null_ok": t is not t0} for t in self.tasks])
        with self.assertRaises(RuntimeError):                # a failing task stops step 7
            drv.run_phase("senders", self.tasks, self.out, make_call=f.make_call, **QUIET)
        self.write_validity([{"task": t["id"], **GOOD_VALIDITY} for t in self.tasks])
        for phase in ("senders", "writers"):
            drv.run_phase(phase, self.tasks, self.out, make_call=f.make_call, **QUIET)
        self.assertEqual(len(f.calls), 2 * len(self.tasks))
        with self.assertRaises(RuntimeError) as cm:          # the material counts before gold (P5)
            drv.run_phase("gold", self.tasks, self.out, make_call=f.make_call, **QUIET)
        self.assertIn("material", str(cm.exception))
        rows = drv.material_report(self.tasks, self.out, check=ok)
        ids = ({c["id"] for t in self.tasks for c in t["checks"]} | {r["id"] for t in self.tasks for r in t["referents"]}
               | {c.get("item") for t in self.tasks for c in t["checks"] if c.get("item")}
               | {c["id"] for t in self.tasks for c in t["workspace"]})
        self.assertFalse(set(strings(rows)) & ids)            # counts only (P17)
        self.assertFalse(any(t["message"] in s for t in self.tasks for s in strings(rows)))
        for r, t in zip(rows, self.tasks):
            self.assertEqual(r["3S"]["concepts"], len(t["workspace"]))
            self.assertEqual(r["3S"]["carried"], r["carried_3L"])         # the sender returned the author's workspace
            self.assertEqual((r["3S2"]["carried"], r["3S2"]["chars"]), (r["carried_3L2"], r["chars_3L2"]))
            self.assertEqual(r["3S"]["chars"], r["chars_3L"])
            self.assertEqual(r["3S2"]["same_as_3S"], r["3L2_same_as_3L"])
        self.assertEqual(drv._save_once(self.out / "material_heldout.json", rows), "written")
        self.assertEqual(drv._save_once(self.out / "material_heldout.json", rows), "unchanged")
        with self.assertRaises(RuntimeError):
            drv._save_once(self.out / "material_heldout.json", rows[:-1])
        gold = drv.run_phase("gold", self.tasks, self.out, make_call=f.make_call, **QUIET)
        self.assertEqual([c["chunk"] for c in gold["chunks"]], ["gold/opus", "gold/sonnet"])
        _keep, info = base.gold_account(self.tasks, self.out)
        suspect = info["suspect"]
        with self.assertRaises(RuntimeError):                # verdicts first
            drv.run_phase("heldout", self.tasks, self.out, make_call=f.make_call, **QUIET)
        (self.out / "gold_verdicts.json").write_text(json.dumps({"keep": suspect[:-1], "drop": suspect[-1:]}))
        n_before = len(f.calls)
        res = drv.run_phase("heldout", self.tasks, self.out, make_call=f.make_call, **QUIET)
        names = [c["chunk"] for c in res["chunks"]]
        self.assertEqual(names, [f"heldout/{m}_arm{a}" for m in ("haiku", "sonnet") for a in drv.ORDER])
        self.assertEqual(tuple(names), drv.heldout_chunks())
        recv = f.calls[n_before:]
        self.assertEqual(len(recv), len(self.tasks) * 7 * 2 * 2)
        models = [m for _k, m, _p in recv]
        self.assertEqual(models, sorted(models, key=lambda m: m != "claude-haiku-5-5"))   # haiku first
        haiku_arms = [k.split(".")[1] for k, m, _p in recv if m == "claude-haiku-5-5"]
        self.assertEqual(list(dict.fromkeys(haiku_arms)), list(drv.ORDER))
        again = drv.run_phase("heldout", self.tasks, self.out, make_call=f.make_call, **QUIET)
        self.assertEqual(len(f.calls), n_before + len(recv))  # written chunks never run again
        self.assertEqual(again["usd"], 0)
        for p in sorted((self.out / "heldout").glob("*.json")) + sorted((self.out / "gold").glob("*.json")):
            audit_form(self, p)
        prompts_3s2 = {k: p for k, _m, p in recv if k.split(".")[1] == "3S2"}
        senders, _w = base.load_material(self.out, self.tasks)
        for t in self.tasks:
            want = drv.build_prompt(t, "3S2", drv.material(t, "3S2", workspace=senders[t["id"]], check=ok))
            self.assertEqual(prompts_3s2[f"{t['id']}.3S2.G0.haiku.r0"], want)
        spend = json.loads((self.out / "spend.json").read_text())
        self.assertAlmostEqual(spend["total_usd"], 0.01 * len(f.calls))
        self.assertAlmostEqual(sum(p["usd"] for p in spend["phases"]), spend["total_usd"])

    def test_the_cap_is_usd_10(self):
        self.out.mkdir(exist_ok=True)
        (self.out / "spend.json").write_text(json.dumps({"cap_usd": 10.0, "phases": [], "total_usd": 10.0}))
        f = Fakes(self.dev)
        drv.run_phase("senders", self.dev, self.out, make_call=f.make_call, **QUIET)
        self.assertEqual(f.calls, [])
        rec = json.loads((self.out / "senders" / f"{self.dev[0]['id']}.json").read_text())
        self.assertEqual((rec["accepted"], rec["stopped"], rec["rows"]), (False, "cost_cap", []))
        (self.out / "spend.json").write_text(json.dumps({"cap_usd": 15.0, "phases": [], "total_usd": 0.0}))
        with self.assertRaises(RuntimeError):
            drv.run_phase("writers", self.dev, self.out, make_call=f.make_call, **QUIET)
        self.assertEqual(f.calls, [])

    def test_validity_counts_name_no_check(self):
        rows = [drv.validity_counts(t) for t in self.dev]
        ids = ({c["id"] for t in self.dev for c in t["checks"]} | {c.get("item") for t in self.dev for c in t["checks"]}
               | {c["id"] for t in self.dev for c in t["workspace"]})
        self.assertFalse(set(strings(rows)) & ids)
        for r in rows:
            self.assertTrue(all(isinstance(v, (int, bool)) for k, v in r.items() if k != "task"))
            self.assertEqual(r["required"], sum(1 for c in next(t for t in self.dev if t["id"] == r["task"])["checks"]
                                                if c["kind"] == "required"))

    def test_the_message_and_work_order_rule_reads_only_those(self):   # review D8
        t = json.loads(json.dumps(self.dev[0]))
        req = next(c for c in t["checks"] if c["kind"] == "required")
        req["any_of"] = [r"\bsentinel-in-the-template\b"]
        self.assertEqual(drv.validity_counts(t)["required_in_message_or_order"], 0)
        t["work_order"] = t["work_order"] + " sentinel-in-the-template"
        self.assertEqual(drv.validity_counts(t)["required_in_message_or_order"], 1)
        t2 = json.loads(json.dumps(self.dev[0]))
        next(c for c in t2["checks"] if c["kind"] == "required")["any_of"] = [r"\bsentinel-two\b"]
        t2["message"] = t2["message"] + " sentinel-two"
        self.assertEqual(drv.validity_counts(t2)["required_in_message_or_order"], 1)


class Cli(unittest.TestCase):
    def test_pins_command(self):
        # Until Cycle 05 this exited 0 with no problems. Linker v2 is now rejected for promotion
        # (D-03; AUDIT-0001), so the frozen driver's pins report exactly that and exit 1.
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(drv.main(["pins"]), 1)
        data = json.loads(out.getvalue())
        self.assertEqual(data["problems"], ["linker_v2: status rejected"])
        self.assertEqual(data["driver_sha256"], drv.driver_sha256())
        self.assertIsInstance(data["registration"], list)

    def test_the_worksheet_waits_for_both_gold_runs(self):    # review D1 (R2)
        stand_ins = held(cc.load_tasks(DEV))
        with tempfile.TemporaryDirectory() as d, \
                mock.patch.object(drv, "registration_problems", return_value=[]), \
                mock.patch.object(drv, "task_problems", return_value=[]), \
                mock.patch.object(drv.cc, "load_tasks", return_value=stand_ins), \
                contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(drv.main(["worksheet", "--out", d]), 1)
        data = json.loads(out.getvalue())
        self.assertEqual(set(data), {"problems"})
        self.assertTrue(any("no gold run" in p for p in data["problems"]))

    def test_commands_check_the_pins(self):                  # review D7
        with tempfile.TemporaryDirectory() as d:
            for argv in (["validity", "--set", "dev"], ["material", "--set", "dev"]):
                with mock.patch.object(drv, "pin_problems", return_value=["tbs/closure.py: sha256 differs"]), \
                        mock.patch.object(drv.cc, "load_tasks", side_effect=AssertionError("loaded")), \
                        contextlib.redirect_stdout(io.StringIO()) as out:
                    self.assertEqual(drv.main(argv + ["--out", d]), 1, argv)
                self.assertIn("tbs/closure.py: sha256 differs", json.loads(out.getvalue())["problems"])
            self.assertEqual(list(Path(d).iterdir()), [])

    def test_registration_reads_the_record(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / drv.RECORD).parent.mkdir(parents=True)
            (root / drv.RECORD).write_text("# EXP-0044\n", encoding="utf-8")
            probs = drv.registration_problems(root)
            self.assertTrue(any("this driver's sha256" in p for p in probs))
            self.assertTrue(any("missing" in p for p in probs))
            shutil.copyfile(drv.ROOT / drv.ANALYSIS, root / drv.ANALYSIS)
            probs = drv.registration_problems(root)
            self.assertTrue(any("analysis code's sha256" in p for p in probs))
            (root / drv.RECORD).write_text(f"# EXP-0044\n\n{drv.driver_sha256()}\n{drv.sha256_file(root / drv.ANALYSIS)}\n",
                                           encoding="utf-8")
            self.assertEqual(drv.registration_problems(root), [])

    def test_held_out_commands_wait_for_registration_before_loading_a_task(self):
        with tempfile.TemporaryDirectory() as d:
            for argv in (["validity", "--set", "heldout"], ["material", "--set", "heldout"],
                         ["run", "--phase", "gold"], ["run", "--phase", "senders", "--set", "heldout"],
                         ["run", "--phase", "writers", "--set", "heldout"], ["run", "--phase", "heldout"],
                         ["worksheet"]):
                with mock.patch.object(drv, "registration_problems", return_value=["not registered"]), \
                        mock.patch.object(drv.cc, "load_tasks", side_effect=AssertionError("loaded")), \
                        contextlib.redirect_stdout(io.StringIO()) as out:
                    self.assertEqual(drv.main(argv + ["--out", d]), 1, argv)
                self.assertIn("not registered", json.loads(out.getvalue())["problems"])
            self.assertEqual(list(Path(d).iterdir()), [])

    def test_a_phase_runs_on_its_own_set(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            drv.main(["run", "--phase", "gold", "--set", "dev"])
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            drv.main(["run", "--phase", "senders"])


if __name__ == "__main__":
    unittest.main()
