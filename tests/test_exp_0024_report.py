"""EXP-0024 analysis assembly (exp_0024_report), written before any held-out receiver call: the gold
check and its verdicts, when results are withheld or not final, rescoring without dropped checks,
Q2's pairing, Q4's items and decision inputs, and the dev run."""

from __future__ import annotations

import copy
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

from research.benchmarks import cross_context as cc
from research.experiments import exp_0024_report as rep
from research.experiments import exp_0024_runs as runs
from tbs.linker import link
from tests.test_cross_context import fixture

GOOD = fixture()["reference_artifact"]                    # k1 and k2 pass, the gap is flagged
PARTIAL = "loan_period_days: 21\nreserve_limit: 4\n"      # k1 passes, k2 fails, r2 states a value
FLAGS = "UNRESOLVED: loan period\nUNRESOLVED: reserve limit\nUNRESOLVED: grace window"
EVIDENCE = {"r1": "The standard loan period is 21 days", "r2": "the reserve shelf limit is 5 items per member"}
MENTIONS = ["the loan period the board agreed", "the reserve shelf limit Ana confirmed",
            "the grace window from the vendor contract"]
BOTH_K2 = ["T00:k2", "T01:k2"]


def two_tasks() -> list[dict]:
    a = fixture()
    b = copy.deepcopy(a)
    b["id"] = "T01"
    return [a, b]


def row(task, arm, text, level="G0", repeat=0, label="haiku", error="", tokens=1000):
    r = {"key": f"{task['id']}.{arm}.{level}.{label}.r{repeat}", "task": task["id"], "arm": arm,
         "level": level, "repeat": repeat, "label": label, "text": text, "error": error,
         "input_tokens": tokens, "output_tokens": 50, "cost_usd": 0.001, "seconds": 1.0, "prompt_chars": 400}
    return runs.score(task, r)


def receiver_rows(tasks) -> list[dict]:
    out = []
    for t in tasks:
        for level in ("G0", "G1"):
            for k in (0, 1):
                arm3 = PARTIAL if t["id"] == "T00" else GOOD     # so Q2's pairing changes arm 3's rate
                out += [row(t, "1", FLAGS, level, k, tokens=500), row(t, "2", GOOD, level, k, tokens=4000),
                        row(t, "3", arm3, level, k, tokens=1500), row(t, "3L", GOOD, level, k, tokens=1600)]
                if t["id"] == "T00":                      # T01's arm-4 digest "was rejected twice"
                    out.append(row(t, "4", GOOD, level, k, tokens=1400))
    return out


def labels(tasks, gap_label_defined=False) -> dict:
    return {t["id"]: [{"mention": r["mention"], "evidence": EVIDENCE.get(r["id"]),
                       "defined": r["defined"] or (gap_label_defined and r["id"] == "g1")}
                      for r in t["referents"]] for t in tasks}


def elicitor_rows(tasks, spans=None, error_for=()) -> list[dict]:
    """Model rows; by default each model reports the gap, a vague phrase and an unplaceable span."""
    spans = spans or {}
    default = [{"kind": "dangling_reference", "span": MENTIONS[2]}, {"kind": "vague", "span": "lending rules"},
               {"kind": "dangling_reference", "span": "THE LOAN PERIOD"}]
    out = []
    for t in tasks:
        for m in ("haiku", "opus"):
            bad = (t["id"], m) in error_for
            issues = [] if bad else [{"kind": "dangling_reference", "span": s} for s in spans[m]] if m in spans \
                else default
            out.append({"task": t["id"], "label": m, "error": "timeout" if bad else "", "issues": issues})
    return out


class GoldCheck(unittest.TestCase):
    def test_confirmed_suspect_and_verdicts(self):
        a, b = two_tasks()
        gold = [row(a, "2", GOOD, label="opus"), row(a, "2", PARTIAL, label="sonnet"),
                row(b, "2", PARTIAL, label="opus"), row(b, "2", GOOD, label="sonnet", error="timeout")]
        self.assertEqual(rep.gold_status([a, b], gold), {"T00:k1": "confirmed", "T00:k2": "confirmed",
                                                         "T01:k1": "confirmed", "T01:k2": "suspect"})
        scored, info = rep.gold_check([a, b], gold)
        self.assertEqual((info["pending"], scored), (["T01:k2"], {"T00": {"k1", "k2"}, "T01": {"k1"}}))
        self.assertEqual((info["gold_errors"], info["gold_rows_by_label"]), (1, {"opus": 2, "sonnet": 2}))
        scored, info = rep.gold_check([a, b], gold, keep=["T01:k2"])
        self.assertEqual((info["pending"], scored["T01"]), ([], {"k1", "k2"}))
        scored, info = rep.gold_check([a, b], gold, drop=["T01:k2"])
        self.assertEqual((info["pending"], info["dropped"], scored["T01"]), ([], ["T01:k2"], {"k1"}))

    def test_a_verdict_must_name_a_suspect_once(self):
        a, b = two_tasks()
        gold = [row(a, "2", GOOD, label="opus"), row(b, "2", PARTIAL, label="opus")]
        with self.assertRaises(ValueError):
            rep.gold_check([a, b], gold, keep=["T00:k1"])                   # confirmed, not suspect
        with self.assertRaises(ValueError):
            rep.gold_check([a, b], gold, keep=["T01:k2"], drop=["T01:k2"])
        with self.assertRaises(ValueError):
            rep.gold_check([a, b], gold, drop=["T01:k9"])                   # no such check

    def test_a_task_without_a_clean_gold_run_is_all_suspect(self):
        a, b = two_tasks()
        gold = [row(a, "2", GOOD, label="opus"), row(b, "2", GOOD, label="opus", error="timeout")]
        self.assertEqual(rep.gold_check([a, b], gold)[1]["pending"], ["T01:k1", "T01:k2"])

    def test_worksheet_lists_each_suspect_with_every_gold_run_of_its_task(self):
        a, b = two_tasks()
        gold = [row(b, "2", PARTIAL, label="opus"), row(b, "2", PARTIAL, label="sonnet"),
                row(a, "2", GOOD, label="opus")]
        ws = rep.worksheet([a, b], gold)
        self.assertEqual([w["check"] for w in ws], ["T01:k2"])
        self.assertEqual([(r["label"], r["passed"]) for r in ws[0]["runs"]], [("opus", False), ("sonnet", False)])
        self.assertEqual((ws[0]["referent"], ws[0]["item"]), ("r2", "reserve_limit"))


class Analyse(unittest.TestCase):
    def setUp(self):
        self.tasks = two_tasks()
        self.rows = receiver_rows(self.tasks)
        # Both gold runs fail k2 in both tasks, so k2 is suspect twice.
        self.gold = [row(t, "2", PARTIAL, label=m) for t in self.tasks for m in ("opus", "sonnet")]

    def run_(self, rows=None, **kw):
        args = {"gold_rows": self.gold, "labels": labels(self.tasks), "elicit_rows": elicitor_rows(self.tasks)}
        args.update(kw)
        return rep.analyse("heldout", self.tasks, self.rows if rows is None else rows, **args)

    def test_nothing_about_receivers_before_every_verdict(self):
        res = self.run_()
        self.assertFalse(res["final"])
        self.assertEqual(res["gold_check"]["pending"], BOTH_K2)
        self.assertIn("suspect checks need a verdict", res["pending"][-1])
        for key in ("q1", "q2", "q3", "q4", "reported", "rescore_mismatches"):
            self.assertNotIn(key, res)
        self.assertNotIn("q1", self.run_(keep=["T00:k2"]))                 # one verdict is not enough
        res = self.run_(gold_rows=None)
        self.assertEqual((res["final"], res["gold_check"]), (False, {"run": False}))
        self.assertNotIn("q1", res)

    def test_kept_checks_count(self):
        res = self.run_(keep=BOTH_K2)
        self.assertTrue(res["final"], res["pending"])
        self.assertEqual(res["rescore_mismatches"], [])
        self.assertEqual(res["q1"]["checks"], [8, 8])
        self.assertAlmostEqual(res["q1"]["pooled_diff"], -0.25)           # T00's arm 3 fails k2
        self.assertFalse(res["q1"]["yes"])
        self.assertEqual(res["q3"]["a_arm1_defined"]["n"], 8)              # nothing dropped: r1 and r2

    def test_dropped_checks_leave_every_score(self):
        res = self.run_(drop=BOTH_K2)
        self.assertTrue(res["final"], res["pending"])
        self.assertEqual(res["referents_left_out"], ["T00:r2", "T01:r2"])
        self.assertEqual(res["q3"]["a_arm1_defined"]["n"], 4)              # r2 has no required check left
        self.assertEqual(res["q1"]["checks"], [4, 4])
        self.assertTrue(res["q1"]["yes"])                                  # 1.0 each; tokens 0.375 of arm 2
        reported = res["reported"]["by_arm_level"]["3 G0"]
        self.assertEqual(reported["defined"], {"n": 4, "correct": 1.0})    # the rescored rows, as Q3
        self.assertEqual(reported["required_passed"], [4, 4])
        rescored = rep.rescore({t["id"]: t for t in self.tasks}, self.rows, {"T00": {"k2"}, "T01": {"k2"}})
        self.assertTrue(all(set(r["referents"]) == {"r1", "g1"} for r in rescored))

    def test_a_drop_that_leaves_a_required_check_keeps_the_referent(self):
        task = fixture()
        self.assertIs(rep.without(task, set()), task)
        task["checks"].append({"id": "k5", "kind": "required", "tags": ["direct"], "item": "reserve_limit",
                               "referent": "r2", "any_of": ["members?"], "evidence": ["5 items per member"]})
        reduced = rep.without(task, {"k2"})
        self.assertEqual([r["id"] for r in reduced["referents"]], ["r1", "r2", "g1"])
        self.assertEqual([c["id"] for c in reduced["checks"]], ["k1", "k3", "k4", "k5"])

    def test_a_task_with_every_check_dropped_leaves_q1_and_q2(self):
        gold = [row(t, "2", "", label=m) for t in self.tasks for m in ("opus", "sonnet")]   # all suspect
        for drop, keep, gone in ((["T00:k1", "T00:k2"], ["T01:k1", "T01:k2"], "T00"),
                                 (["T01:k1", "T01:k2"], ["T00:k1", "T00:k2"], "T01")):
            res = self.run_(gold_rows=gold, drop=drop, keep=keep)
            self.assertEqual(res["tasks_without_scored_checks"], [gone])
            self.assertNotIn(gone, res["q1"]["per_task_diff"])
            self.assertEqual(res["q1"]["nan_tasks"], [])
            self.assertEqual(res["referents_left_out"], [f"{gone}:r1", f"{gone}:r2"])
        # T01 has no arm 4, so with T00 gone Q2 has no pair and the result stays open.
        self.assertTrue(res["final"], res["pending"])
        res = self.run_(gold_rows=gold, drop=["T00:k1", "T00:k2"], keep=["T01:k1", "T01:k2"])
        self.assertFalse(res["final"])
        self.assertIn("Q2 has no task with both arm 3 and arm 4", res["pending"])

    def test_q2_pairs_arms_3_and_4_both_ways(self):
        rows = copy.deepcopy(self.rows)
        for r in rows:                                     # T01: arm 3 failed at G0, but arm 4 exists
            if r["task"] == "T01" and r["arm"] == "3" and r["level"] == "G0":
                r["error"] = "timeout"
        b = self.tasks[1]
        rows += [row(b, "4", PARTIAL, level, k) for level in ("G0", "G1") for k in (0, 1)]
        res = self.run_(rows, keep=BOTH_K2)
        self.assertEqual((res["q2"]["tasks"], res["q2"]["paired_tasks"]), (1, ["T00"]))
        self.assertAlmostEqual(res["q2"]["arm3"], 0.5)                     # T00's arm 3
        self.assertAlmostEqual(res["q2"]["arm4"], 1.0)                     # T00's arm 4 only (both: 0.75)
        self.assertFalse(res["final"])                                     # Q1 cannot be applied to T01
        self.assertTrue(any("['T01']" in p for p in res["pending"]))

    def test_an_unfinished_phase_is_not_final(self):
        missing = [{"key": "T01.4.G0.haiku.r0", "error": "missing_material"}]
        self.assertTrue(self.run_(keep=BOTH_K2, skipped=missing)["final"])
        capped = [{"key": "T01.2.G1.haiku.r1", "error": "cost_cap"}]
        for kw in ({"skipped": capped}, {"gold_skipped": capped},
                   {"elicit_rows": elicitor_rows(self.tasks) + [{"task": "T01", "label": "opus",
                                                                 "error": "cost_cap", "issues": []}]}):
            res = self.run_(keep=BOTH_K2, **kw)
            self.assertFalse(res["final"], kw)
            self.assertIn("cost cap", res["pending"][0])

    def test_stored_scores_that_differ_keep_the_result_open(self):
        rows = copy.deepcopy(self.rows)
        rows[1]["checks"][0]["passed"] = not rows[1]["checks"][0]["passed"]
        res = self.run_(rows, keep=BOTH_K2)
        self.assertEqual(res["rescore_mismatches"], [rows[1]["key"]])
        self.assertFalse(res["final"])

    def test_changed_q4_method_code_keeps_the_result_open(self):
        with mock.patch.dict(rep.CODE, {"tbs/elicitation.py": "0" * 64}):
            res = self.run_(keep=BOTH_K2)
        self.assertEqual(res["code_changed"], ["tbs/elicitation.py"])
        self.assertFalse(res["final"])
        self.assertEqual(rep.code_changes(), [])

    def test_q4_items_placement_and_gold(self):
        res = self.run_(keep=BOTH_K2)
        q4 = res["q4"]
        self.assertEqual([g["matched"] for g in res["q4_gold"]], [3, 3])
        model = q4["rates"]["haiku"]
        # Per task: 2 dangling_reference items; "THE LOAN PERIOD" is not placed, so it is a false
        # positive; the vendor-contract item covers the gap.
        self.assertEqual((model["gold"], model["items"]), (6, 4))
        self.assertAlmostEqual(model["recall"], 2 / 6)
        self.assertAlmostEqual(model["precision"], 2 / 4)
        self.assertEqual((q4["unplaced_items"]["opus"], q4["unplaced_but_found_loosely"]["opus"]), (2, 2))
        # The linker sees the workspace: it links both defined mentions and reports the gap.
        self.assertEqual(q4["linker_detail"]["linked_correct"], 2 * 2)
        self.assertEqual(q4["linker_detail"]["gaps_flagged"], 2)
        self.assertEqual(q4["linker_detail"]["wrong_links"], 0)
        self.assertAlmostEqual(q4["rates"]["linker"]["recall"], 1.0)
        entries = rep.linker_entries(self.tasks[0])
        self.assertEqual([e["text"] for e in entries], [e.text for e in link(
            self.tasks[0]["message"], self.tasks[0]["workspace"])])           # the workspace list, as in session 27
        self.assertEqual(q4["model_rows_left_out"], {"haiku": [], "opus": []})

    def test_q4_gold_comes_from_the_labels(self):
        res = self.run_(keep=BOTH_K2, labels=labels(self.tasks, gap_label_defined=True))
        self.assertEqual([g["matched"] for g in res["q4_gold"]], [2, 2])   # the gap's label disagrees
        self.assertEqual(res["q4"]["rates"]["linker"]["gold"], 4)
        res = self.run_(keep=BOTH_K2, labels=None)
        self.assertEqual((res["final"], res["q4"]["rates"]["linker"]["gold"]), (False, 0))
        self.assertIn("no labels, so Q4 has no gold", res["pending"])

    def test_q4_decision_uses_det_v2_and_the_better_model(self):
        surface = {"det_v1": lambda t: list(MENTIONS), "det_v2": lambda t: [MENTIONS[2]]}
        res = self.run_(keep=BOTH_K2, surface=surface)
        rates = res["q4"]["rates"]
        self.assertEqual((rates["det_v1"]["recall"], rates["det_v2"]["items"]), (1.0, 2))
        # linker 1.0 >= det_v2's 1/3 + 0.20, precision 1.0 >= 1.0 - 0.05; det_v1 (1.0) would fail it
        self.assertTrue(res["q4"]["decision"]["beats_surface_rules"])
        surface = {"det_v1": lambda t: [MENTIONS[2]], "det_v2": lambda t: list(MENTIONS)}
        self.assertFalse(self.run_(keep=BOTH_K2, surface=surface)["q4"]["decision"]["beats_surface_rules"])
        # The model bar is the better model's recall; with haiku failing everywhere it is opus's.
        fail_haiku = elicitor_rows(self.tasks, spans={"opus": [MENTIONS[2]]},
                                   error_for={(t["id"], "haiku") for t in self.tasks})
        res = self.run_(keep=BOTH_K2, elicit_rows=fail_haiku)
        self.assertEqual(res["q4"]["model_rows_left_out"]["haiku"], ["T00", "T01"])
        self.assertTrue(res["q4"]["decision"]["clears_model_bar"])         # linker 1.0 >= 1/3 - 0.05
        self.assertIn("the model elicitor haiku has no row without an error", res["pending"])
        best_opus = elicitor_rows(self.tasks, spans={"haiku": [MENTIONS[2]], "opus": list(MENTIONS) + ["it"]})
        res = self.run_(keep=BOTH_K2, elicit_rows=best_opus)
        self.assertAlmostEqual(res["q4"]["rates"]["opus"]["recall"], 1.0)
        self.assertTrue(res["q4"]["decision"]["clears_model_bar"])         # 1.0 >= 1.0 - 0.05

    def test_surface_items_keep_dangling_references_only(self):
        task = {"message": "Make it fast and use the numbers from the March review, as discussed."}
        self.assertEqual(rep.surface_items(task, "det_v2"), ["as discussed", "it"])   # not "fast" (vague)
        task = {"message": "Ship it soon using the cap we agreed last week."}
        self.assertEqual((rep.surface_items(task, "det_v1"), rep.surface_items(task, "det_v2")),
                         (["it"], ["the cap we agreed", "it"]))

    def test_a_failed_elicitor_row_is_left_out_and_counted(self):
        res = self.run_(keep=BOTH_K2, elicit_rows=elicitor_rows(self.tasks, error_for={("T01", "opus")}))
        self.assertTrue(res["final"], res["pending"])
        self.assertEqual(res["q4"]["model_rows_left_out"], {"haiku": [], "opus": ["T01"]})
        self.assertEqual(res["q4"]["rates"]["opus"]["gold"], 3)

    def test_rows_for_an_unknown_task_are_refused(self):
        with self.assertRaises(ValueError):
            rep.analyse("heldout", self.tasks[:1], self.rows)


class DevRun(unittest.TestCase):
    """The committed dev run (dev data, never pooled): the assembly reads the rows as session 28's
    summary did (EXP-0024, "Dev pipeline run")."""

    def test_the_dev_files_give_the_recorded_numbers(self):
        tasks = cc.load_tasks(rep.TASKS["dev"])
        data = json.loads((rep.RUNS / "dev.json").read_text(encoding="utf-8"))
        digests = json.loads((rep.RUNS / "digests_dev.json").read_text(encoding="utf-8"))
        res = rep.analyse("dev", tasks, data["rows"], skipped=data["skipped"], digests=digests)
        table = res["reported"]["by_arm_level"]
        self.assertEqual({k: v["required_passed"] for k, v in table.items()},
                         {"1 G0": [0, 16], "1 G1": [0, 16], "2 G0": [16, 16], "2 G1": [16, 16],
                          "3 G0": [16, 16], "3 G1": [15, 16], "3L G0": [14, 16], "3L G1": [14, 16],
                          "4 G0": [9, 9], "4 G1": [9, 9]})
        self.assertEqual([table[k]["input_tokens_mean"] for k in ("2 G0", "3 G0", "3L G0", "1 G0")],
                         [4833.0, 2480.0, 2608.0, 927.0])
        self.assertEqual(res["rescore_mismatches"], [])
        self.assertEqual((res["final"], res["rows"], len(res["skipped"])), (False, 18, 2))
        self.assertEqual((res["q2"]["paired_tasks"], res["q2"]["tasks_not_paired"]), (["D01"], ["D02"]))
        self.assertEqual(res["reported"]["digests"]["D02"]["accepted"], False)
        self.assertEqual(res["reported"]["carried"]["arm3_carries"], [14, 16])
        by_task = res["reported"]["by_task"]
        self.assertEqual((by_task["D01"]["3 G0"]["required_passed"], by_task["D02"]["3L G0"]["required_passed"]),
                         ([9, 9], [5, 7]))
        self.assertNotIn("4 G0", by_task["D02"])                           # D02's arm 4 never ran
        for key, cell in table.items():                                     # the tasks add up to the table
            parts = [t[key]["required_passed"] for t in by_task.values() if key in t]
            self.assertEqual([sum(p[0] for p in parts), sum(p[1] for p in parts)], cell["required_passed"])
        rates = res["q4"]["rates"]
        self.assertEqual([(rates[m]["gold"], rates[m]["items"]) for m in ("linker", "det_v1", "det_v2")],
                         [(14, 17), (14, 0), (14, 4)])
        self.assertAlmostEqual(rates["linker"]["recall"], 12 / 14)
        self.assertAlmostEqual(rates["linker"]["precision"], 16 / 17)
        self.assertAlmostEqual(rates["det_v2"]["recall"], 4 / 14)
        self.assertEqual(res["q4"]["linker_detail"], {"defined": 10, "linked_correct": 9, "gaps": 4,
                                                      "gaps_flagged": 2, "wrong_links": 0, "extra_links": 4})
        with self.assertRaises(ValueError):
            rep.analyse("dev", tasks, data["rows"], keep=["D01:k1"])

    def test_main_reports_a_phase_that_has_not_run(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()) as out:
            self.assertEqual(rep.main(["dev", "--runs", tmp]), 1)
        self.assertIn("has not run", out.getvalue())


class PlantedFaults(unittest.TestCase):
    def test_every_planted_fault_still_applies_once(self):
        """The mutants (research/experiments/exp_0024_report_mutations.py) edit the current source;
        running them all is the script's job, so this checks only that none has gone stale."""
        from research.experiments import exp_0024_report_mutations as mut
        src = mut.source()
        self.assertEqual([name for name, old, _new in mut.MUTATIONS if src.count(old) != 1], [])
        self.assertEqual(len(mut.MUTATIONS), 28)


if __name__ == "__main__":
    unittest.main()
