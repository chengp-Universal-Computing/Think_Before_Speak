"""Regression tests for the code review of EXP-0034's driver part 2 (session 43; findings in
``research/experiments/EXP-0034/driver_review.md``). Each test reproduces a finding with the
Reviewer's input. Fake calls only; no ``cross_context_v2`` held-out task is read."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from research.benchmarks import cross_context as cc
from research.benchmarks.paired_handoff import Reply
from research.experiments import exp_0024_runs as runs
from research.experiments import exp_0034 as drv
from tests.test_exp_0034_driver_part2 import DEV, QUIET, Fakes, audit_form, held


class Kill(BaseException):
    """Stands in for a kill or Ctrl-C: not an ``Exception``, so nothing in the driver catches it."""


def raising(f: Fakes, key: str, exc: BaseException, after: int = 0):
    """``f.make_call``, except that calls of job ``key`` raise ``exc`` once ``after`` of them ran."""
    seen = {"n": 0}

    def make_call(job):
        inner = f.make_call(job)

        def call(prompt):
            if job["key"] == key:
                seen["n"] += 1
                if seen["n"] > after:
                    raise exc
            return inner(prompt)
        return call
    return make_call


def spent(out: Path) -> float:
    return json.loads((out / "spend.json").read_text())["total_usd"]


class Base(unittest.TestCase):
    def setUp(self):
        self.tasks = cc.load_tasks(DEV)
        self.dir = tempfile.TemporaryDirectory()
        self.out = Path(self.dir.name)

    def tearDown(self):
        self.dir.cleanup()

    def material(self, f: Fakes, tasks=None):
        for phase in ("senders", "writers"):
            drv.run_phase(phase, tasks or self.tasks, self.out, make_call=f.make_call, **QUIET)


class D1ModelRerunAndTheCap(Base):
    def test_the_rerun_does_not_start_once_the_first_call_reaches_the_cap(self):
        job = drv.receiver_jobs(self.tasks[:1], ("claude-haiku-5-5",), ("2",), 1)[0]
        f = Fakes(self.tasks, models={job["key"]: ["claude-sonnet-5-5"]}, cost=0.05)
        spend = runs.Spend(15.0, 14.99)
        rows = drv.ModelCheck(f.make_call, spend).run([job], log=lambda s: None)
        self.assertEqual(len(f.calls), 1)
        self.assertAlmostEqual(spend.total, 15.04)
        self.assertEqual(rows[0]["model_reported"], "claude-sonnet-5-5")

    def test_the_rerun_still_happens_below_the_cap(self):
        job = drv.receiver_jobs(self.tasks[:1], ("claude-haiku-5-5",), ("2",), 1)[0]
        f = Fakes(self.tasks, models={job["key"]: ["claude-sonnet-5-5", "claude-haiku-5-5"]}, cost=0.05)
        spend = runs.Spend(15.0, 14.80)
        rows = drv.ModelCheck(f.make_call, spend).run([job], log=lambda s: None)
        self.assertEqual(len(f.calls), 2)
        self.assertEqual(rows[0]["model_reported"], "claude-haiku-5-5")


class D2LostCalls(Base):
    def test_an_exception_in_a_call_becomes_an_error_row(self):
        f = Fakes(self.tasks)
        self.material(f)
        bad = "D02.1.G0.haiku.r0"
        drv.run_phase("dev", self.tasks, self.out, make_call=raising(f, bad, OSError(24, "Too many open files")),
                      **QUIET)
        data = json.loads((self.out / "dev" / "haiku.json").read_text())
        row = next(r for r in data["rows"] if r["key"] == bad)
        self.assertTrue(row["error"].startswith("exception: OSError"), row["error"])
        self.assertEqual(len(row["attempts"]), 2)                         # retried once
        self.assertEqual(len(data["rows"]), 12)
        self.assertAlmostEqual(spent(self.out), 0.01 * len(f.calls))
        audit_form(self, self.out / "dev" / "haiku.json")

    def test_a_killed_chunk_keeps_its_calls_and_dollars(self):
        f = Fakes(self.tasks)
        self.material(f)
        with self.assertRaises(Kill):
            drv.run_phase("dev", self.tasks, self.out, make_call=raising(f, "D02.1.G0.haiku.r0", Kill()), **QUIET)
        self.assertFalse((self.out / "dev" / "haiku.json").exists())
        killed_calls = len(f.calls)                                      # 4 material + 11 receivers
        self.assertEqual(killed_calls, 15)
        drv.run_phase("dev", self.tasks, self.out, make_call=f.make_call, **QUIET)
        filed = list((self.out / "dev" / "interrupted").glob("haiku-*.json"))
        self.assertEqual(len(filed), 1)
        lost = json.loads(filed[0].read_text())
        self.assertEqual(len(lost["rows"]), 11)
        audit_form(self, filed[0])
        self.assertEqual(len(f.calls), killed_calls + 24)                 # the chunk ran again, then sonnet's
        self.assertAlmostEqual(spent(self.out), 0.01 * len(f.calls))     # every call's dollars, once
        self.assertEqual(drv.load_rows(self.out, "dev", with_missing=False).__len__(), 24)
        self.assertFalse(list((self.out / "dev").glob("*.calls.jsonl")))

    def test_a_killed_material_task_is_replayed_not_repeated(self):
        t1 = self.tasks[1]
        f = Fakes(self.tasks, sender={t1["id"]: ["no list here", json.dumps(t1["workspace"])]})
        with self.assertRaises(Kill):
            drv.run_phase("senders", self.tasks, self.out,
                          make_call=raising(f, f"{t1['id']}.sender", Kill(), after=1), **QUIET)
        self.assertEqual(len(f.calls), 2)                                # t0's sender and t1's first attempt
        self.assertFalse((self.out / "senders" / f"{t1['id']}.json").exists())
        self.assertAlmostEqual(spent(self.out), 0.01)                    # t1's call was never saved
        f2 = Fakes(self.tasks)
        drv.run_phase("senders", self.tasks, self.out, make_call=f2.make_call, **QUIET)
        self.assertEqual(len(f2.calls), 1)                               # t1's retry only: one retry in all
        rec = json.loads((self.out / "senders" / f"{t1['id']}.json").read_text())
        self.assertEqual([(r["attempt"], bool(r.get("replayed"))) for r in rec["rows"]], [(0, True), (1, False)])
        self.assertEqual((rec["accepted"], rec["accepted_call"], rec["replayed_calls"]), (True, 1, 1))
        self.assertEqual(rec["rows"][0]["parse"]["error"], "no JSON list in the reply")
        audit_form(self, self.out / "senders" / f"{t1['id']}.json")
        spend = json.loads((self.out / "spend.json").read_text())
        self.assertAlmostEqual(spend["total_usd"], 0.01 * 3)            # every call once
        self.assertAlmostEqual(sum(p["usd"] for p in spend["phases"]), spend["total_usd"])
        self.assertFalse(list((self.out / "senders").glob("*.calls.jsonl")))

    def test_a_task_killed_twice_counts_each_call_once(self):
        t1 = self.tasks[1]
        f = Fakes(self.tasks, sender={t1["id"]: ["no list here", "[]", json.dumps(t1["workspace"])]})
        key = f"{t1['id']}.sender"
        with self.assertRaises(Kill):                                    # killed after attempt 0
            drv.run_phase("senders", self.tasks, self.out, make_call=raising(f, key, Kill(), after=1), **QUIET)
        with self.assertRaises(Kill):                                    # resumed, killed before attempt 1
            drv.run_phase("senders", self.tasks, self.out, make_call=raising(f, key, Kill(), after=0), **QUIET)
        drv.run_phase("senders", self.tasks, self.out, make_call=f.make_call, **QUIET)
        rec = json.loads((self.out / "senders" / f"{t1['id']}.json").read_text())
        self.assertEqual(len(rec["rows"]), 2)                            # two attempts in all
        self.assertFalse(rec["accepted"])                                # "[]" fails: no retry is added
        spend = json.loads((self.out / "spend.json").read_text())
        self.assertAlmostEqual(spend["total_usd"], 0.01 * len(f.calls))
        self.assertAlmostEqual(sum(p["usd"] for p in spend["phases"]), spend["total_usd"])

    def test_a_killed_chunk_adds_up(self):
        f = Fakes(self.tasks)
        self.material(f)
        with self.assertRaises(Kill):
            drv.run_phase("dev", self.tasks, self.out, make_call=raising(f, "D02.1.G0.haiku.r0", Kill()), **QUIET)
        drv.run_phase("dev", self.tasks, self.out, make_call=f.make_call, **QUIET)
        spend = json.loads((self.out / "spend.json").read_text())
        self.assertAlmostEqual(sum(p["usd"] for p in spend["phases"]), spend["total_usd"])
        self.assertEqual(sum(1 for p in spend["phases"] if p["phase"].startswith("dev/haiku:interrupted-")), 1)
        filed = json.loads((self.out / "dev" / "haiku.json").read_text())["interrupted"]
        self.assertEqual(len(filed), 1)
        self.assertTrue(filed[0].startswith("dev/interrupted/haiku-"))


class D4CallsInRows(Base):
    def test_a_rerun_job_lists_both_calls(self):
        f = Fakes(self.tasks)
        self.material(f)
        key = "D01.2.G0.haiku.r0"
        f.models = {key: ["claude-sonnet-5-5", "claude-haiku-5-5"]}
        drv.run_phase("dev", self.tasks, self.out, make_call=f.make_call, **QUIET)
        data = json.loads((self.out / "dev" / "haiku.json").read_text())
        row = next(r for r in data["rows"] if r["key"] == key)
        self.assertEqual([c["model_reported"] for c in row["calls"]], ["claude-sonnet-5-5", "claude-haiku-5-5"])
        self.assertEqual((row["input_tokens"], sum(c["input_tokens"] for c in row["calls"])), (100, 200))
        self.assertAlmostEqual(row["cost_usd"], 0.02)                   # the job's dollars (Amendment 4)
        self.assertEqual((data["calls_made"], data["input_tokens_all"]), (13, 1300))
        audit_form(self, self.out / "dev" / "haiku.json")


class D3Order(Base):
    def test_heldout_material_waits_for_the_dev_run(self):
        h = held(self.tasks)
        f = Fakes(h)
        for phase in ("senders", "writers"):
            with self.assertRaises(RuntimeError):
                drv.run_phase(phase, h, self.out, make_call=f.make_call, **QUIET)
        self.assertEqual(f.calls, [])

    def test_elicitors_wait_for_the_heldout_receivers(self):
        class Elicitor:
            asked = 0

            def __init__(self, model):
                self.model = model

            def ask(self, text):
                Elicitor.asked += 1
                reply = SimpleNamespace(cost_usd=0.02, input_tokens=5, output_tokens=5, model=self.model)
                return SimpleNamespace(issues=[], replies=[reply], error="")

        for tasks in (self.tasks, held(self.tasks)):
            with self.assertRaises(RuntimeError):
                drv.run_phase("elicit", tasks, self.out, make_elicitor=Elicitor, **QUIET)
        self.assertEqual(Elicitor.asked, 0)


class D5FrozenTasks(Base):
    def test_changed_tasks_are_refused_before_any_call(self):
        tasks = cc.load_tasks(drv.TASKS["dev"])
        changed = [{**tasks[0], "message": tasks[0]["message"] + " "}] + tasks[1:]
        f = Fakes(changed)
        with self.assertRaises(RuntimeError):
            drv.run_phase("senders", changed, self.out, set_name="dev", make_call=f.make_call, **QUIET)
        self.assertEqual(f.calls, [])
        drv.run_phase("senders", tasks, self.out, set_name="dev", make_call=Fakes(tasks).make_call, **QUIET)


class D6AcceptableReplyAtTheCap(unittest.TestCase):
    def test_a_reply_kept_when_the_cap_stops_its_rerun_is_still_judged(self):
        t = cc.load_tasks(DEV)[0]
        f = Fakes([t], models={f"{t['id']}.sender": ["claude-sonnet-5-5"]}, cost=0.05)
        job = drv.material_job(t, "sender")[0]
        spend = runs.Spend(15.0, 14.99)
        rows, chosen, stopped = drv.attempts(f.make_call(job), "p", "claude-opus-5-5", spend,
                                             drv.sender_accept, t["id"])
        self.assertEqual((len(rows), chosen, stopped), (1, 0, "cost_cap"))
        self.assertEqual(rows[0]["parse"]["concepts"], len(t["workspace"]))


def elicitor_class(reply_model, error, cost=0.01):
    """A fake elicitor class; ``reply_model(own_model, n)`` and ``error(n)`` set the n-th ask."""
    class Elicitor:
        asks: list[str] = []

        def __init__(self, model):
            self.model, self.n = model, 0

        def ask(self, text):
            self.n += 1
            Elicitor.asks.append(self.model)
            reply = SimpleNamespace(cost_usd=cost, input_tokens=5, output_tokens=5, model=reply_model(self.model, self.n))
            err = error(self.n)
            return SimpleNamespace(issues=None if err else [], replies=[reply], error=err)
    return Elicitor


class D7ElicitorRerun(unittest.TestCase):
    def test_a_failed_ask_from_another_model_is_rerun(self):
        t = cc.load_tasks(DEV)[:1]
        E = elicitor_class(lambda own, n: "claude-sonnet-5-5", lambda n: "no issues list")
        rows, _ = drv.run_elicitors(t, runs.Spend(15.0, 0.0), E)
        haiku = rows[0]
        self.assertEqual(len(haiku["asks"]), 3)           # the retry, then item 10's rerun
        self.assertEqual(haiku["models_reported"], ["claude-sonnet-5-5"] * 3)
        self.assertAlmostEqual(haiku["cost_usd"], 0.03)
        E = elicitor_class(lambda own, n: own, lambda n: "no issues list")
        rows, _ = drv.run_elicitors(t, runs.Spend(15.0, 0.0), E)
        self.assertEqual(len(rows[0]["asks"]), 2)         # the right model: the retry only


class D8ElicitorRetryBehindTheCap(unittest.TestCase):
    def test_one_call_per_ask_and_no_ask_past_the_cap(self):
        self.assertEqual(drv.make_model_elicitor("claude-haiku-5-5").attempts, 1)
        t = cc.load_tasks(DEV)[:1]
        E = elicitor_class(lambda own, n: own, lambda n: "no issues list", cost=0.05)
        spend = runs.Spend(15.0, 14.99)
        rows, skipped = drv.run_elicitors(t, spend, E)
        self.assertEqual(E.asks, ["claude-haiku-5-5"])    # no retry and no opus ask past the cap
        self.assertEqual(len(rows[0]["asks"]), 1)
        self.assertEqual(skipped, [{"task": t[0]["id"], "label": "opus", "model": "claude-opus-5-5",
                                    "error": "cost_cap"}])


# ---- the second pass on version 2 (E1 to E7; research/experiments/EXP-0034/driver_review2.md) ----

class E1RerunsSeeEveryReturnedCall(Base):
    def test_no_rerun_starts_once_the_returned_calls_reach_the_cap(self):
        import threading
        jobs = drv.receiver_jobs(self.tasks, ("claude-haiku-5-5",), drv.ORDER, 2)[:8]
        barrier, lock, seen = threading.Barrier(8), threading.Lock(), {}
        spend = runs.Spend(15.0, 14.80)
        starts = []

        def make_call(job):
            def call(prompt):
                with lock:
                    n = seen.get(job["key"], 0)
                    seen[job["key"]] = n + 1
                    starts.append((n, round(spend.total, 6)))
                if n == 0:
                    barrier.wait(timeout=10)
                    return Reply("x", seconds=0.1, input_tokens=1, output_tokens=1, cost_usd=0.05,
                                 model="claude-sonnet-5-5")
                return Reply("x", seconds=0.1, input_tokens=1, output_tokens=1, cost_usd=0.05,
                             model="claude-haiku-5-5")
            return call
        drv.ModelCheck(make_call, spend).run(jobs, log=lambda s: None)
        reruns = [total for n, total in starts if n > 0]
        self.assertLessEqual(len(reruns), 3)                      # 14.85, 14.90 and 14.95 at most
        self.assertTrue(all(total < 15.0 for total in reruns), reruns)
        self.assertTrue(all(total >= 14.85 - 1e-9 for total in reruns), reruns)   # saw its own first call


class E2E3RecoverIsIdempotent(Base):
    def run_with(self, f, patched):
        from unittest import mock
        with mock.patch.object(drv, "save_spend", patched):
            with self.assertRaises(Kill):
                drv.run_phase("dev", self.tasks, self.out, make_call=f.make_call, **QUIET)

    def check(self, f):
        drv.run_phase("dev", self.tasks, self.out, make_call=f.make_call, **QUIET)
        filed = list((self.out / "dev" / "interrupted").glob("haiku-*.json"))
        self.assertEqual(len(filed), 1)
        self.assertAlmostEqual(spent(self.out), 0.01 * len(f.calls))
        spend = json.loads((self.out / "spend.json").read_text())
        self.assertAlmostEqual(sum(p["usd"] for p in spend["phases"]), spend["total_usd"])

    def killed_once(self):
        f = Fakes(self.tasks)
        self.material(f)
        with self.assertRaises(Kill):
            drv.run_phase("dev", self.tasks, self.out, make_call=raising(f, "D02.1.G0.haiku.r0", Kill()), **QUIET)
        return f

    def test_e2_a_kill_after_the_spend_entry(self):
        f, real = self.killed_once(), drv.save_spend

        def save_then_kill(out, spend, label, usd):
            real(out, spend, label, usd)
            if ":interrupted-" in label:
                raise Kill()
        self.run_with(f, save_then_kill)
        self.check(f)

    def test_e3_a_kill_before_the_spend_entry(self):
        f, real = self.killed_once(), drv.save_spend

        def kill_first(out, spend, label, usd):
            if ":interrupted-" in label:
                raise Kill()
            real(out, spend, label, usd)
        self.run_with(f, kill_first)
        self.check(f)


class E4ReplayIsIdempotent(Base):
    def test_a_kill_after_the_replay_entry_counts_once(self):
        from unittest import mock
        t1 = self.tasks[1]
        f = Fakes(self.tasks, sender={t1["id"]: ["no list here", json.dumps(t1["workspace"])]})
        key = f"{t1['id']}.sender"
        with self.assertRaises(Kill):
            drv.run_phase("senders", self.tasks, self.out, make_call=raising(f, key, Kill(), after=1), **QUIET)
        real = drv.save_spend

        def save_then_kill(out, spend, label, usd):
            real(out, spend, label, usd)
            if ":interrupted-" in label:
                raise Kill()
        with mock.patch.object(drv, "save_spend", save_then_kill):
            with self.assertRaises(Kill):
                drv.run_phase("senders", self.tasks, self.out, make_call=f.make_call, **QUIET)
        drv.run_phase("senders", self.tasks, self.out, make_call=f.make_call, **QUIET)
        self.assertEqual(len(f.calls), 3)
        self.assertAlmostEqual(spent(self.out), 0.03)
        self.assertTrue(json.loads((self.out / "senders" / f"{t1['id']}.json").read_text())["accepted"])


class E5ElicitTotals(Base):
    def test_the_elicit_file_states_every_ask(self):
        from tests.test_exp_0034_driver_part2 import placeholders
        placeholders(self.out, drv.HELDOUT_CHUNKS)
        E = elicitor_class(lambda own, n: "claude-sonnet-5-5", lambda n: "no issues list")
        drv.run_phase("elicit", self.tasks, self.out, make_elicitor=E, **QUIET)
        data = json.loads((self.out / "elicit_tasks.json").read_text())
        self.assertEqual(data["asks_made"], 12)                   # 3 asks per message and model
        self.assertEqual(data["input_tokens_all"], 60)
        audit_form(self, self.out / "elicit_tasks.json")


class E6CutJournalLine(Base):
    def test_a_cut_line_uses_up_its_attempt(self):
        t1 = self.tasks[1]
        f = Fakes(self.tasks, sender={t1["id"]: ["no list here", "[]", json.dumps(t1["workspace"])]})
        with self.assertRaises(Kill):
            drv.run_phase("senders", self.tasks, self.out,
                          make_call=raising(f, f"{t1['id']}.sender", Kill(), after=1), **QUIET)
        jpath = self.out / "senders" / f"{t1['id']}.calls.jsonl"
        with jpath.open("a", encoding="utf-8") as fh:
            fh.write('{"task": "' + t1["id"] + '", "attempt": 1, "model": "claude-op')   # cut by a kill
        f2 = Fakes(self.tasks)
        drv.run_phase("senders", self.tasks, self.out, make_call=f2.make_call, **QUIET)
        self.assertEqual(f2.calls, [])                            # both attempts were used
        rec = json.loads((self.out / "senders" / f"{t1['id']}.json").read_text())
        self.assertFalse(rec["accepted"])
        self.assertEqual([r["attempt"] for r in rec["rows"]], [0, 1])
        self.assertTrue(rec["rows"][1]["error"].startswith("journal line cut by a kill"))
        self.assertEqual(rec["unreadable_journal_lines"], 1)


# ---- the third pass on version 3 (F1 to F3; research/experiments/EXP-0034/driver_review3.md) ----

class F1InterruptedDollarsFirst(Base):
    def test_no_task_starts_before_every_interrupted_run_is_counted(self):
        tasks = [{**self.tasks[i % 2], "id": f"X0{i}"} for i in range(9)]
        d = self.out / "senders"
        d.mkdir(parents=True)
        row = {"task": "X08", "attempt": 0, "model": drv.SENDER_MODEL, "model_reported": drv.SENDER_MODEL,
               "error": "", "text": "no list here", "seconds": 1.0, "input_tokens": 1, "output_tokens": 1,
               "cost_usd": 0.20, "run": "earlier"}
        (d / "X08.calls.jsonl").write_text(json.dumps(row) + "\n")
        f = Fakes(tasks)
        spend = runs.Spend(15.0, 14.85)
        recs = drv.run_material("sender", tasks, self.out, f.make_call, spend, {}, log=lambda s: None)
        self.assertEqual(f.calls, [])                             # 14.85 + 0.20 reaches the cap first
        self.assertEqual({r["stopped"] for r in recs}, {"cost_cap"})
        self.assertAlmostEqual(spend.total, 15.05)


class F2RecoverByRun(Base):
    def test_an_earlier_runs_entry_does_not_cover_a_later_journal(self):
        from unittest import mock
        f = Fakes(self.tasks)
        self.material(f)
        real = drv.save_spend
        state = {"killed": False}

        def save_then_kill(out, spend, label, usd, run=None):
            real(out, spend, label, usd, run=run)
            if label == "dev/haiku" and not state["killed"]:
                state["killed"] = True
                raise Kill()
        with mock.patch.object(drv, "save_spend", save_then_kill):              # run A
            with self.assertRaises(Kill):
                drv.run_phase("dev", self.tasks, self.out, make_call=f.make_call, **QUIET)
        with self.assertRaises(Kill):                                           # run B
            drv.run_phase("dev", self.tasks, self.out, make_call=raising(f, "D02.1.G0.haiku.r0", Kill()), **QUIET)
        drv.run_phase("dev", self.tasks, self.out, make_call=f.make_call, **QUIET)   # run C
        self.assertEqual(len(f.calls), 4 + 12 + 11 + 24)
        self.assertAlmostEqual(spent(self.out), 0.01 * len(f.calls))


class F3AtomicRewrite(Base):
    def test_a_kill_inside_the_rewrite_keeps_the_journal(self):
        from unittest import mock
        t1 = self.tasks[1]
        f = Fakes(self.tasks, sender={t1["id"]: ["no list here", "[]", json.dumps(t1["workspace"])]})
        key = f"{t1['id']}.sender"
        with self.assertRaises(Kill):
            drv.run_phase("senders", self.tasks, self.out, make_call=raising(f, key, Kill(), after=1), **QUIET)
        real_write = Path.write_text

        def cut_write(self_, data, *a, **k):
            if self_.name.endswith(".calls.jsonl.tmp"):
                real_write(self_, data[: len(data) // 2], *a, **k)
                raise Kill()
            return real_write(self_, data, *a, **k)
        with mock.patch.object(Path, "write_text", cut_write):
            with self.assertRaises(Kill):
                drv.run_phase("senders", self.tasks, self.out, make_call=f.make_call, **QUIET)
        drv.run_phase("senders", self.tasks, self.out, make_call=f.make_call, **QUIET)
        rec = json.loads((self.out / "senders" / f"{t1['id']}.json").read_text())
        self.assertEqual([(r["attempt"], r["text"]) for r in rec["rows"]], [(0, "no list here"), (1, "[]")])
        self.assertFalse(rec["accepted"])                         # as an uninterrupted run
        self.assertEqual(len(f.calls), 3)
        self.assertAlmostEqual(spent(self.out), 0.03)


if __name__ == "__main__":
    unittest.main()
