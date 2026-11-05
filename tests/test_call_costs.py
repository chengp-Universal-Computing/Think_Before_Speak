import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from research.experiments import call_costs as cc

# Cycle 1 experiment calls: (calls, dollars to the cent), from the committed per-call rows.
# Every count matches reports/CYCLE_01.md's session sections, and so does every cost stated
# there (EXP-0003, 0004 and 0005 state no total).
CYCLE1 = {
    "EXP-0003": (108, 1.20), "EXP-0004": (120, 1.07), "EXP-0005": (216, 2.39),
    "EXP-0007": (120, 1.33), "EXP-0008": (200, 1.36), "EXP-0009": (14, 0.29),
    "EXP-0010": (14, 0.30), "EXP-0011": (20, 0.31), "EXP-0013": (14, 0.41),
    "EXP-0015": (74, 0.80), "EXP-0016": (128, 1.11), "EXP-0017": (144, 0.15),
    "EXP-0018": (130, 4.41), "EXP-0019": (36, 0.26), "EXP-0020": (84, 0.65),
    "EXP-0021": (84, 0.48),
}


def write(root: Path, rel: str, data) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


def row(cost, error=None, inp=100, out=10):
    return {"cost_usd": cost, "error": error, "input_tokens": inp, "output_tokens": out}


class CommittedRecordsTest(unittest.TestCase):
    def test_every_costed_record_is_classified_and_consistent(self):
        self.assertEqual(cc.audit(), [])

    def test_cycle1_totals_are_pinned(self):
        result = cc.tally()
        got = {k: (v["calls"], round(v["cost_usd"], 2)) for k, v in result["experiments"].items()
               if k <= "EXP-0022"}
        self.assertEqual(got, CYCLE1)
        cycle1 = [result["experiments"][k] for k in CYCLE1]
        self.assertEqual(sum(v["calls"] for v in cycle1), 1506)
        self.assertEqual(round(sum(v["cost_usd"] for v in cycle1), 2), 16.55)
        self.assertEqual(sum(v["errors"] + v["rows_without_tokens"] for v in cycle1), 0)
        self.assertEqual((result["smoke"]["calls"], round(result["smoke"]["cost_usd"], 2)), (7, 0.09))

    def test_cli_json_reports_a_clean_audit(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cc.main(["--json"])
        self.assertEqual(code, 0)
        data = json.loads(out.getvalue())
        self.assertEqual(data["audit"], [])
        self.assertGreaterEqual(data["total"]["calls"], 1506)


class RulesTest(unittest.TestCase):
    def test_select_follows_keys_lists_and_wildcards(self):
        data = {"predictions": {"a": {"replies": [1, 2]}, "b": {"replies": [3]}, "c": {}}}
        self.assertEqual(sorted(cc.select(data, "predictions.*.replies[]")), [1, 2, 3])
        self.assertEqual(cc.select({"rows": "not a list"}, "rows[]"), [])

    def test_rows_errors_and_tokens_are_summed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "EXP-9001/haiku.json", {"rows": [row(0.5), row(0.25, error="timeout", inp=7, out=3)]})
            self.assertEqual(cc.audit(root), [])
            acc = cc.tally(root)["experiments"]["EXP-9001"]
            self.assertEqual((acc["calls"], acc["errors"], acc["cost_usd"]), (2, 1, 0.75))
            self.assertEqual((acc["input_tokens"], acc["output_tokens"]), (107, 13))

    def test_a_costed_dict_outside_the_rule_paths_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "EXP-9002/analysis.json", {"rows": [row(0.1)], "summary": {"cost_usd": 0.1}})
            write(root, "EXP-9003/new_format.json", {"calls": [row(0.2)]})
            problems = cc.audit(root)
            self.assertEqual(len(problems), 2)
            self.assertIn("EXP-9002/analysis.json: 1 costed dicts outside 'rows[]'", problems)
            self.assertTrue(problems[1].startswith("EXP-9003/new_format.json: 1 costed dicts"))

    def test_files_without_costs_and_excluded_files_are_not_counted(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "EXP-9004/analysis.json", {"rows": [{"arm": "prose", "input_tokens": 5}]})
            write(root, "EXP-0019/analysis.json", {"cost_usd": 9.0})
            self.assertEqual(cc.audit(root), [])
            self.assertEqual(cc.tally(root)["total"]["calls"], 0)

    def test_output_tokens_fall_back_to_raw_usage(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cal = {"cost_usd": 0.01, "error": None, "input_tokens": 40, "raw_usage": {"output_tokens": 6}}
            write(root, "EXP-0008/calibration.json", {"opus": [cal], "haiku": [dict(cal)]})
            self.assertEqual(cc.audit(root), [])
            acc = cc.tally(root)["experiments"]["EXP-0008"]
            self.assertEqual((acc["calls"], acc["output_tokens"], acc["rows_without_tokens"]), (2, 12, 0))

    def test_meta_must_agree_with_its_rows_up_to_4_decimal_rounding(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            replies = {"q1": {"replies": [row(0.00864)]}, "q2": {"replies": [row(0.0010)]}}
            write(root, "EXP-0005/v2/model_haiku.json",
                  {"meta": {"calls": 2, "cost_usd": 0.0096}, "predictions": replies})
            self.assertEqual(cc.audit(root), [])
            write(root, "EXP-0005/v2/model_opus.json",
                  {"meta": {"calls": 3, "cost_usd": 0.0096}, "predictions": replies})
            problems = cc.audit(root)
            self.assertEqual(len(problems), 1)
            self.assertTrue(problems[0].startswith("EXP-0005/v2/model_opus.json: meta says 3 calls"))

    def test_through_reads_only_the_folders_up_to_the_named_one(self):  # EXP-0037 W1
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "EXP-9001/haiku.json", {"rows": [row(0.5)]})
            write(root, "EXP-9005/haiku.json", {"rows": [row(0.25)]})
            write(root, "EXP-9010/haiku.json", {"rows": [row(0.2)]})
            write(root, "EXP-9010/new_format.json", {"calls": [row(0.2)]})  # outside its rule: an audit problem
            self.assertEqual(sorted(cc.tally(root)["experiments"]), ["EXP-9001", "EXP-9005", "EXP-9010"])
            self.assertEqual(len(cc.audit(root)), 1)
            self.assertEqual(sorted(cc.tally(root, through="EXP-9005")["experiments"]), ["EXP-9001", "EXP-9005"])
            self.assertEqual(cc.audit(root, through="EXP-9005"), [])
            self.assertEqual(cc.tally(root, through="EXP-9004")["total"]["calls"], 1)
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            cc.main(["--through", "34"])

    def test_smoke_runs_are_totalled_apart(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "EXP-0003/smoke.json", {"rows": [row(0.02)]})
            write(root, "EXP-0003/run1.json", {"rows": [row(0.01)]})
            result = cc.tally(root)
            self.assertEqual((result["smoke"]["calls"], result["total"]["calls"]), (1, 1))


if __name__ == "__main__":
    unittest.main()
