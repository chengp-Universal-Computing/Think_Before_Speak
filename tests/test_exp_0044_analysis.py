"""EXP-0044 analysis (``research/experiments/exp_0044_analysis.py``) on synthetic rows only."""

from __future__ import annotations

import unittest

from research.experiments import exp_0034_analysis as an34
from research.experiments import exp_0044_analysis as an

HAIKU = "claude-haiku-5-5"


def ok() -> list[str]:
    return []


def row(task, arm, passes, rep=0, forb=(), error=None, tokens=100, usd=0.01, model=HAIKU):
    checks = [{"id": f"k{i}", "kind": "required", "passed": p} for i, p in enumerate(passes)]
    checks += [{"id": f"f{i}", "kind": "forbidden", "passed": p} for i, p in enumerate(forb)]
    r = {"task": task, "arm": arm, "level": "G0", "repeat": rep, "model": model, "error": error,
         "input_tokens": tokens, "output_tokens": 10, "cost_usd": usd, "checks": checks}
    if error == an.MISSING:
        r.pop("cost_usd")
    return r


def arms_rows(n_tasks, per_arm, reps=2):
    """``per_arm[arm]`` is a function (task index) -> passes list; one row per task and repeat."""
    return [row(f"H{i}", arm, fn(i), rep=k) for arm, fn in per_arm.items() for i in range(n_tasks)
            for k in range(reps)]


def packets(n, a, b, chars_a=100, chars_b=100, forb_a=0, forb_b=0):
    return {f"H{i}": {a: {"chars": chars_a, "forbidden": forb_a, "carried": 1},
                      b: {"chars": chars_b, "forbidden": forb_b, "carried": 1}} for i in range(n)}


class Constants(unittest.TestCase):
    def test_constants(self):
        self.assertEqual(an.MIN_TASKS, 7)
        self.assertEqual(an.BOOTSTRAP, (10_000, 44))
        self.assertEqual(an.SIZE_BOUND, 1.25)
        self.assertEqual(an.TASK_MARGIN, -0.20)
        self.assertEqual(an.QUESTION_ARMS["Q9"], ("3S2", "3S"))
        self.assertEqual(an.QUESTION_ARMS["Q9L"], ("3L2", "3L"))


class Q9(unittest.TestCase):
    def q9(self, n=8, a_pass=None, b_pass=None, **pk):
        a_pass = a_pass or (lambda i: [True, True, True, False])
        b_pass = b_pass or (lambda i: [True, True, False, False])
        rows = arms_rows(n, {"3S2": a_pass, "3S": b_pass})
        return an.q9(rows, HAIKU, packets(n, "3S2", "3S", **pk), None)

    def test_better_when_all_four_hold(self):
        res = self.q9()
        self.assertTrue(res["better"], res["failing"])
        self.assertTrue(res["decides"])
        self.assertAlmostEqual(res["pooled_diff"], 0.25)

    def test_a_tie_is_not_better(self):                      # P13
        same = lambda i: [True, False]                       # noqa: E731
        res = self.q9(a_pass=same, b_pass=same)
        self.assertFalse(res["conditions"]["1_pooled_greater"])
        self.assertFalse(res["better"])
        self.assertIn("1_pooled_greater", res["failing"])

    def test_one_task_more_than_0_20_below(self):
        a = lambda i: [False, False, False, False] if i == 0 else [True, True, True, True]   # noqa: E731
        b = lambda i: [True, False, False, False] if i == 0 else [True, True, True, False]   # noqa: E731
        res = self.q9(a_pass=a, b_pass=b)                    # task H0: 0.0 - 0.25 = -0.25
        self.assertTrue(res["conditions"]["1_pooled_greater"])
        self.assertFalse(res["conditions"]["2_no_task_below_0_20"])
        a2 = lambda i: [True, False, False, False, False] if i == 0 else [True] * 5         # noqa: E731
        b2 = lambda i: [True, True, False, False, False] if i == 0 else [True] * 4 + [False]  # noqa: E731
        res2 = self.q9(a_pass=a2, b_pass=b2)                 # exactly -0.20 holds (at_least)
        self.assertTrue(res2["conditions"]["2_no_task_below_0_20"])

    def test_the_size_bound_is_pooled_at_1_25(self):
        self.assertTrue(self.q9(chars_a=125, chars_b=100)["conditions"]["3_size_bound"])
        res = self.q9(chars_a=126, chars_b=100)
        self.assertFalse(res["conditions"]["3_size_bound"])
        self.assertEqual(res["failing"], ["3_size_bound"])
        pk = packets(8, "3S2", "3S", chars_a=100, chars_b=100)
        pk["H0"] = {"3S2": None, "3S": None}                 # no sender workspace: neither packet
        pk["H1"]["3S2"]["chars"] = 400                       # one large packet, pooled
        size = an.size_condition(pk, "3S2", "3S")
        self.assertEqual(len(size["tasks"]), 7)
        self.assertEqual((size["chars_a"], size["chars_b"]), (1000, 700))
        self.assertFalse(size["holds"])                      # 1000 > 875
        self.assertFalse(an.size_condition({}, "3S2", "3S")["holds"])

    def test_forbidden_values_in_the_packets(self):          # P1
        self.assertTrue(self.q9(forb_a=1, forb_b=1)["conditions"]["4_forbidden_in_packets"])
        res = self.q9(forb_a=2, forb_b=1)
        self.assertFalse(res["conditions"]["4_forbidden_in_packets"])
        self.assertEqual((res["forbidden_packets"]["forbidden_a"], res["forbidden_packets"]["forbidden_b"]), (16, 8))

    def test_decides_at_7_tasks_not_6(self):                 # P19
        self.assertTrue(self.q9(n=7)["decides"])
        self.assertFalse(self.q9(n=6)["decides"])
        rows7 = arms_rows(7, {"3": lambda i: [True], "2": lambda i: [True]})
        rows6 = arms_rows(6, {"3": lambda i: [True], "2": lambda i: [True]})
        self.assertTrue(an.q1(rows7, HAIKU)["decides"])
        self.assertFalse(an.q1(rows6, HAIKU)["decides"])
        self.assertFalse(an34.q1(rows7, HAIKU)["decides"])  # EXP-0034's bar was 10

    def test_identical_packets_and_the_differing_tasks(self):  # P13
        texts = {f"H{i}": {"3S2": "same" if i < 3 else f"v2 {i}", "3S": "same" if i < 3 else f"v1 {i}"} for i in range(8)}
        texts["H7"] = {"3S2": None, "3S": None}
        ident = an.identical_tasks(texts, "3S2", "3S")
        self.assertEqual(ident, ["H0", "H1", "H2"])
        rows = arms_rows(8, {"3S2": lambda i: [True, True], "3S": lambda i: [True, i < 3]})
        res = an.q9(rows, HAIKU, packets(8, "3S2", "3S"), None, identical=ident)
        self.assertEqual(res["identical_tasks"], ident)
        self.assertEqual(res["on_differing_tasks"]["tasks"], 5)
        self.assertAlmostEqual(res["on_differing_tasks"]["pooled_diff"], 0.5)

    def test_tasks_without_both_packets_are_not_differing(self):   # review A4
        texts = {f"H{i}": {"3S2": f"v2 {i}", "3S": f"v1 {i}"} for i in range(8)}
        texts["H7"] = {"3S2": None, "3S": None}
        nopk = an.packetless_tasks(texts, "3S2", "3S")
        self.assertEqual(nopk, ["H7"])
        rows = arms_rows(8, {"3S2": lambda i: [True, True], "3S": lambda i: [True, False]})
        res = an.q9(rows, HAIKU, packets(8, "3S2", "3S"), None, identical=[], packetless=nopk)
        self.assertEqual(res["on_differing_tasks"]["tasks"], 7)
        self.assertEqual(res["packetless_tasks"], ["H7"])

    def test_missing_material_counts_as_failed(self):
        rows = arms_rows(8, {"3S2": lambda i: [True, True], "3S": lambda i: [True, True]})
        rows = [r for r in rows if not (r["arm"] == "3S2" and r["task"] == "H0")]
        rows += [row("H0", "3S2", [True, True], rep=k, error=an.MISSING) for k in range(2)]
        res = an.q9(rows, HAIKU, packets(8, "3S2", "3S"), None)
        self.assertEqual(res["per_task_diff"]["H0"], -1.0)
        self.assertEqual(res["missing"]["3S2"], 2)


class Artifacts(unittest.TestCase):
    def test_kept_out_over_pairs_both_called(self):          # P2
        rows = [row("H0", "3S2", [True], forb=[True, False]), row("H0", "3S", [True], forb=[True, True]),
                row("H1", "3S2", [True], forb=[True, True]), row("H1", "3S", [True], forb=[False], error="timeout"),
                row("H2", "3S2", [True], forb=[True], error=an.MISSING), row("H2", "3S", [True], forb=[True])]
        res = an.artifact_forbidden(rows, "3S2", "3S", HAIKU)
        self.assertEqual(res["pairs"], 1)
        self.assertEqual((res["kept_a"], res["kept_b"]), ([1, 2], [2, 2]))

    def test_forbidden_failed_where_the_item_passed(self):   # P18
        tasks = [{"id": "H0", "checks": [{"id": "k0", "kind": "required", "item": "a"},
                                          {"id": "k1", "kind": "required", "item": "b"},
                                          {"id": "f0", "kind": "forbidden", "item": "a"},
                                          {"id": "f1", "kind": "forbidden", "item": "b"}]}]
        rows = [row("H0", "3S2", [True, False], forb=[False, False])]
        self.assertEqual(an.forbidden_failed_with_item_passed(rows, "3S2", HAIKU, tasks),
                         {"forbidden_failed": 2, "with_required_of_item_passed": 1})


class Q5Q6(unittest.TestCase):
    """With arm 3S, the parameterised Q5 and Q6 give EXP-0034's values (P15)."""

    @classmethod
    def setUpClass(cls):
        cls.rows = (arms_rows(12, {"2": lambda i: [True, True, i % 2 == 0], "3S": lambda i: [True, i % 3 == 0, False],
                                   "5": lambda i: [True, i % 4 != 0, i % 2 == 1]})
                    + [row("H0", "3S", [True], rep=2, error="timeout", usd=0.02)])
        for r in cls.rows:
            if r["arm"] == "2":
                r["input_tokens"], r["cost_usd"] = 1000, 0.05

    def test_q5_matches_exp_0034(self):
        mine = an.q5(self.rows, HAIKU, "3S", 5000.0, 0.2)
        theirs = an34.q5(self.rows, HAIKU, 5000.0, 0.2)
        self.assertEqual({k: v for k, v in mine.items() if k != "decides"},
                         {k: v for k, v in theirs.items() if k != "decides"})
        self.assertTrue(mine["decides"])

    def test_q6_matches_exp_0034(self):
        mine = an.q6(self.rows, HAIKU, "3S", 0.2, 0.1, bootstrap=False, apart=["H5"])
        theirs = an34.q6(self.rows, HAIKU, 0.2, 0.1, bootstrap=False, apart=["H5"])
        self.assertEqual({k: v for k, v in mine.items() if k != "decides"},
                         {k: v for k, v in theirs.items() if k != "decides"})

    def test_q5v2_and_q6v2_use_arm_3s2(self):
        rows = [dict(r, arm="3S2") if r["arm"] == "3S" else r for r in self.rows]
        self.assertEqual(an.q5(rows, HAIKU, "3S2", 5000.0, 0.2)["pooled_diff"],
                         an.q5(self.rows, HAIKU, "3S", 5000.0, 0.2)["pooled_diff"])
        q6 = an.q6(rows, HAIKU, "3S2", 0.2, 0.1, bootstrap=False)
        self.assertIn("3S2", q6["receiver_usd"])
        self.assertEqual(an.q6(rows, HAIKU, "3S", 0.2, 0.1, bootstrap=False)["tasks"], 0)

    def test_q6_matched_branch(self):
        rows = arms_rows(8, {"3S2": lambda i: [True, False], "5": lambda i: [True, False]})
        res = an.q6(rows, HAIKU, "3S2", 0.2, 0.1, bootstrap=False)
        self.assertTrue(res["matched"])
        self.assertEqual(res["cost"]["m"], 10)
        self.assertIn(res["cost"]["cheaper"], ("3S2", "5", "no cost difference"))
        self.assertIn("usd_3S2", res["cost"])
        self.assertNotIn("higher_success", res)

    def test_bootstrap_seed_44(self):
        a = an.bootstrap_diff(self.rows, "3S", "5", HAIKU, None)
        b = an34.bootstrap_diff(self.rows, "3S", "5", HAIKU, None, n=10_000, seed=44)
        self.assertEqual(a, b)


class Completeness(unittest.TestCase):
    def test_missing_jobs(self):                             # P16
        tasks = [f"H{i}" for i in range(8)]
        rows = arms_rows(8, {"3S2": lambda i: [True], "3S": lambda i: [True]})
        self.assertEqual(an.missing_jobs(rows, ("3S2", "3S"), HAIKU, tasks), [])
        cut = [r for r in rows if not (r["arm"] == "3S" and r["task"] == "H3" and r["repeat"] == 1)]
        self.assertEqual(an.missing_jobs(cut, ("3S2", "3S"), HAIKU, tasks), ["3S H3 r1"])
        cut.append(row("H3", "3S", [True], rep=1, error=an.MISSING))
        self.assertEqual(an.missing_jobs(cut, ("3S2", "3S"), HAIKU, tasks), [])
        cut[-1] = row("H3", "3S", [True], rep=1, error="timeout")     # an error row is present too
        self.assertEqual(an.missing_jobs(cut, ("3S2", "3S"), HAIKU, tasks), [])
        self.assertEqual(len(an.missing_jobs(rows, ("3S2",), "claude-sonnet-5-5", tasks)), 16)


class Packets(unittest.TestCase):
    TASK = {"id": "H0", "checks": [{"id": "k0", "kind": "required", "any_of": [r"\b30 days\b"]},
                                   {"id": "k1", "kind": "required", "any_of": ["net 45"]},
                                   {"id": "f0", "kind": "forbidden", "any_of": [r"\b14 days\b"]}]}

    def test_packet_counts(self):
        self.assertEqual(an.packet_counts(self.TASK, "pay in 30 days, not 14 days"),
                         {"chars": 27, "forbidden": 1, "carried_all_required": 1})
        self.assertEqual(an.packet_counts(self.TASK, ""), {"chars": 0, "forbidden": 0, "carried_all_required": 0})

    def test_carried_split(self):
        texts = {"H0": {"3S2": "30 days", "3S": None}}
        rows = [row("H0", "3S2", [True, False]), row("H0", "3S", [True, True], error=an.MISSING)]
        res = an.carried_split([self.TASK], rows, None, texts, HAIKU, arms=("3S2", "3S"))
        self.assertEqual(res["3S2"], {"carried": [1, 2], "passed": {"carried": [1, 1], "not_carried": [0, 1]}})
        self.assertEqual(res["3S"], {"carried": [0, 2], "passed": {"carried": [0, 0], "not_carried": [0, 2]}})


class Report(unittest.TestCase):
    """The assembly over a whole fake run of the driver (EXP-0024's dev tasks as H8x)."""

    def setUp(self):
        import json
        import tempfile
        from pathlib import Path

        from research.benchmarks import cross_context as cc
        from research.experiments import exp_0044 as drv
        from tests.test_exp_0034_driver_part2 import Fakes, held
        from tests.test_exp_0044_driver import DEV, GOOD_VALIDITY, QUIET, dev_chunks, ok
        self.drv, self.json, self.cc, self.DEV = drv, json, cc, DEV
        self.tasks = getattr(self, "TASKS", None) or held(cc.load_tasks(DEV))
        self.dir = tempfile.TemporaryDirectory()
        self.out = Path(self.dir.name)
        f = Fakes(self.tasks, receiver={self.tasks[0]["id"]: ""})    # the first task's gold and receivers write nothing
        dev_chunks(self.out)
        (self.out / "validity_heldout.json").write_text(json.dumps([{"task": t["id"], **GOOD_VALIDITY} for t in self.tasks]))
        for phase in ("senders", "writers"):
            drv.run_phase(phase, self.tasks, self.out, make_call=f.make_call, **QUIET)
        drv._save_once(self.out / "material_heldout.json", drv.material_report(self.tasks, self.out, check=ok))
        self.f, self.quiet = f, QUIET

    def gold(self):
        self.drv.run_phase("gold", self.tasks, self.out, make_call=self.f.make_call, **self.quiet)

    def tearDown(self):
        self.dir.cleanup()

    def test_no_check_id_before_both_gold_runs(self):        # review A8, A3
        from tests.test_exp_0044_driver import strings
        ids = {c["id"] for t in self.tasks for c in t["checks"]}
        before = an.report(self.tasks, self.out)
        self.assertEqual(set(before), {"final", "gold_problems", "chunks_missing"})
        self.assertFalse(set(strings(before)) & ids)
        self.assertFalse(any(":" in s and s.split(":", 1)[1] in ids for s in strings(before)))
        (self.out / "senders" / f"{self.tasks[0]['id']}.json").unlink()
        gone = an.report(self.tasks, self.out)
        self.assertEqual(set(gone), {"final", "material_problems", "chunks_missing"})

    def test_materials_read_the_files_not_the_pool(self):     # review A2
        from unittest import mock
        with mock.patch.object(self.drv, "v2_problems", return_value=["linker_v2: status retired"]):
            mats = an.materials(self.tasks, self.out)
        self.assertTrue(all(m["3S2"] is not None for m in mats.values()))

    def test_main_takes_the_arms_from_the_record(self):       # review A1
        import contextlib
        import io
        from unittest import mock
        seen = []
        with mock.patch.object(self.drv, "registration_problems", return_value=[]), \
                mock.patch.object(self.drv, "task_problems", return_value=[]), \
                mock.patch.object(self.drv, "pin_problems", return_value=[]), \
                mock.patch.object(self.drv, "no_v2_noted", return_value=True), \
                mock.patch.object(self.drv.cc, "load_tasks", return_value=self.tasks), \
                mock.patch.object(an, "report", side_effect=lambda t, o, v2: seen.append(v2) or {"final": False}), \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(an.main(["--out", str(self.out)]), 0)
        self.assertEqual(seen, [False])
        with mock.patch.object(self.drv, "registration_problems", return_value=["not registered"]), \
                mock.patch.object(self.drv.cc, "load_tasks", side_effect=AssertionError("loaded")), \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(an.main(["--out", str(self.out)]), 1)

    def test_gold_first_then_every_question(self):
        self.gold()
        early = an.report(self.tasks, self.out)
        self.assertEqual(early["final"], False)
        self.assertNotIn("q9_haiku", early)
        suspect = early["gold"]["suspect"]
        (self.out / "gold_verdicts.json").write_text(self.json.dumps({"keep": suspect, "drop": []}))
        partial = an.report(self.tasks, self.out)           # no receiver chunk yet: nothing decided
        self.assertTrue(partial["final"])
        self.assertEqual(len(partial["chunks_missing"]), 14)
        self.assertTrue(all(not v["decided"] for v in partial["verdicts"].values()))
        self.assertTrue(all(any("no row" in w for w in v["why_not"]) for v in partial["verdicts"].values()))
        self.drv.run_phase("heldout", self.tasks, self.out, make_call=self.f.make_call, **self.quiet)
        res = an.report(self.tasks, self.out)
        self.assertTrue(res["final"])
        self.assertEqual(res["chunks_missing"], [])
        for key in ("q1_haiku", "q5r_haiku", "q6r_haiku", "q9_haiku", "q9L_haiku", "q5v2_haiku", "q6v2_haiku"):
            self.assertEqual(res[key]["missing_jobs"], [], key)
        q9 = res["q9_haiku"]
        self.assertEqual(q9["identical_tasks"], [t["id"] for t in self.tasks if
                                                 self.drv.material(t, "3L2", check=ok) == self.drv.material(t, "3L")])
        self.assertFalse(q9["conditions"]["1_pooled_greater"])  # the fake receivers return the same artifact
        self.assertFalse(q9["better"])
        self.assertEqual(q9["size"]["chars_a"], sum(len(self.drv.material(t, "3L2", check=ok)) for t in self.tasks))
        v = res["verdicts"]["Q9 better (haiku, decides)"]
        self.assertFalse(v["decided"])                          # fewer than 7 tasks: indicative
        self.assertTrue(any("indicative" in w for w in v["why_not"]))
        self.assertEqual(set(res["carried_haiku"]), set(an.CARRIED_ARMS))
        self.assertEqual(len(res["by_arm"]), 14)

    def test_the_report_without_the_v2_arms(self):
        self.gold()
        early = an.report(self.tasks, self.out)
        (self.out / "gold_verdicts.json").write_text(self.json.dumps({"keep": early["gold"]["suspect"], "drop": []}))
        res = an.report(self.tasks, self.out, v2=False)
        self.assertEqual(len(res["chunks_missing"]), 10)
        self.assertNotIn("q9_haiku", res)
        self.assertEqual(res["verdicts"]["Q9"]["why_not"], ["not run (the dated no-v2 note)"])
        self.assertNotIn("3S2", res["carried_haiku"])

    def test_a_missing_chunk_leaves_only_its_questions_undecided(self):
        self.gold()
        early = an.report(self.tasks, self.out)
        (self.out / "gold_verdicts.json").write_text(self.json.dumps({"keep": early["gold"]["suspect"], "drop": []}))
        self.drv.run_phase("heldout", self.tasks, self.out, make_call=self.f.make_call, **self.quiet)
        (self.out / "heldout" / "haiku_arm3L2.json").unlink()
        res = an.report(self.tasks, self.out)
        self.assertEqual(res["chunks_missing"], ["heldout/haiku_arm3L2"])
        self.assertTrue(res["q9L_haiku"]["missing_jobs"])
        self.assertEqual(res["q9_haiku"]["missing_jobs"], [])
        self.assertEqual(res["q1_haiku"]["missing_jobs"], [])


def _seven():
    from research.benchmarks import cross_context as cc
    from tests.test_exp_0044_driver import DEV
    base = cc.load_tasks(DEV)
    return [{**base[i % len(base)], "id": f"H9{i}"} for i in range(7)]


class SevenTasks(Report):
    """Seven stand-in tasks: complete rows decide (P19), and a dropped check leaves every score."""

    TASKS = _seven()

    def test_gold_first_then_every_question(self):           # replaced: the 2-task numbers do not apply
        pass

    def test_complete_rows_decide_and_a_dropped_check_counts_nowhere(self):
        self.gold()
        early = an.report(self.tasks, self.out)
        suspect = early["gold"]["suspect"]
        self.assertTrue(suspect)
        (self.out / "gold_verdicts.json").write_text(self.json.dumps({"keep": suspect[1:], "drop": suspect[:1]}))
        self.drv.run_phase("heldout", self.tasks, self.out, make_call=self.f.make_call, **self.quiet)
        res = an.report(self.tasks, self.out)
        self.assertTrue(res["final"], res.get("pending"))
        for label in ("Q1r (haiku, decides)", "Q9 better (haiku, decides)", "Q5v2 (haiku, decides)"):
            self.assertTrue(res["verdicts"][label]["decided"], (label, res["verdicts"][label]))
        self.assertFalse(res["verdicts"]["Q9 better (haiku, decides)"]["value"])   # same artifacts on every arm
        tid, cid = suspect[0].split(":", 1)
        self.assertEqual(res["gold"]["dropped"], suspect[:1])
        counted = sum(n for n in [res["by_arm"]["haiku 2"]["required_passed"][1]])
        self.assertEqual(counted, sum(sum(1 for c in t["checks"] if c["kind"] == "required") for t in self.tasks) * 2 - 2)
        self.assertIn("q1_sonnet_opus_confirmed", res)       # review A6
        self.assertIn("sizes", res)
        self.assertIn("Q6r cheaper at M = 10 (haiku)", res["verdicts"])   # review A7


if __name__ == "__main__":
    unittest.main()
