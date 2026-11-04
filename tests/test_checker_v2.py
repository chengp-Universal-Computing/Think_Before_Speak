"""Tests for the checker v2 candidate (research/benchmarks/checker_v2.py, EXP-0030)."""

import hashlib
import io
import json
import tempfile
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from research.benchmarks import checker_v2 as v2
from research.benchmarks import cross_context, work_order

# Patterns copied from cross_context_v1/heldout.json (EXP-0024), the checks the review found misses in.
H07_K1 = [r"(?<![\d.])3(?:\.0+)?\s*(?:%|percent)", r"(?<![\d.])0?\.03(?!\d)", r"\bthree\s+percent"]
H07_K2 = [r"(?<![\d.])2(?:\.0+)?\s*(?:%|percent)", r"(?<![\d.])0?\.02(?!\d)", r"\btwo\s+percent"]
H06_K5 = [r"\b72[\s-]*h(ou)?rs?\b", r"\b72\s*h\b", r"hours?\W{0,6}72\b"]
H06_F5 = [r"\b48[\s-]*h(ou)?rs?\b", r"\b48\s*h\b", r"hours?\W{0,6}48\b"]
H04_K7 = [r"\b45\s*(?:days?|d)\b", r"days?[^\d\n]{0,30}\b45\b", r"(?:pcn|penalty)[^\d\n]{0,50}\b45\b"]
H06_K4 = [r"\b7\s*(business|working)[\s_-]*days?\b", r"(business|working)[\s_-]*days?\W{0,6}7\b",
          r"\bseven\s+(business|working)\s+days?\b", r"(refund|promise)[^\n]{0,50}\b7\b"]


def task(*checks):
    return {"id": "T", "checks": [{"id": cid, "kind": kind, "any_of": pats} for cid, kind, pats in checks]}


def passed(t, text, module):
    return {c["id"]: c["passed"] for c in module.check_artifact(t, text)}


class ViewTests(unittest.TestCase):
    def test_words_joins_only_between_letters_or_digits(self):
        self.assertEqual(v2.words("unpaid_more_than_45_days_after_issue"), "unpaid more than 45 days after issue")
        self.assertEqual(v2.words("_private and trailing_ __x"), "_private and trailing_ __x")
        self.assertEqual(v2.words("no underscores here"), "no underscores here")

    def test_key_words(self):
        self.assertEqual(v2.key_words("deadline_hours_after_delivery"), ["deadline", "hours", "after", "delivery"])
        self.assertEqual(v2.key_words("deadlineHoursAfterDelivery"), ["deadline", "hours", "after", "delivery"])
        self.assertEqual(v2.key_words("sla.response-mins"), ["sla", "response", "mins"])

    def test_units_word_and_symbol_forms_drop_the_comment(self):
        line = "  flake_threshold_pct: 3          # quarantine when above this"
        self.assertEqual(v2.units(line, 0), "  flake threshold: 3 percent")
        self.assertEqual(v2.units(line, 1), "  flake threshold: 3%")

    def test_units_quoted_json_key_keeps_trailing_comma(self):
        self.assertEqual(v2.units('    "deadline_hours_after_delivery": 72,', 0), "    deadline: 72 hours after delivery,")
        self.assertEqual(v2.units('"retention_days": "30"', 0), "retention: 30 days")

    def test_units_unit_in_the_middle_of_the_key(self):
        self.assertEqual(v2.units("seating_cap_percent_of_listed_seats: 60", 0),
                         "seating cap: 60 percent of listed seats")
        self.assertEqual(v2.units("- timeoutMs: 250", 0), "- timeout: 250 ms")

    def test_units_leaves_other_lines_in_words_form(self):
        self.assertEqual(v2.units("owner_team: payments_core", 0), "owner team: payments core")
        self.assertEqual(v2.units("threshold_percent: 3 percent", 0), "threshold percent: 3 percent")
        self.assertEqual(v2.units("threshold_percent: 3 # was 2", 0), "threshold: 3 percent")

    def test_units_refuses_ambiguous_keys(self):
        for line in ("retries_per_day: 3", "window_30_days: 5", "min_replicas: 3", "day_of_week: 3",
                     "days_until_hours: 3", "max_h: 600", "sec_level: 2"):
            with self.subTest(line=line):
                self.assertEqual(v2.units(line, 0), v2.words(line))
        self.assertEqual(v2.units("hours_per_day: 8", 0), "8 hours per day")

    def test_pairs_multiline_block(self):
        text = '  "refund": {\n    "unit": "business_days",\n    "days": 7\n  },\n  "hours": 72'
        view = v2.units(text, 0)
        self.assertIn("    days: 7 business days", view)
        self.assertIn("  72 hours", view)  # outside the block: the units rule, not the pair

    def test_pairs_inline_object(self):
        self.assertEqual(v2.units('refund: {"value": 7, "unit": "business_days"}', 0),
                         'refund: {value: 7 business days, "unit": "business days"}')

    def test_pairs_need_a_unit_value(self):
        text = "team:\n  unit: payments\n  headcount: 7"
        self.assertEqual(v2.units(text, 0), v2.words(text))

    def test_views_start_with_the_text_and_hold_no_duplicates(self):
        names = [n for n, _ in v2.views("plain prose with no keys")]
        self.assertEqual(names, ["text"])
        vs = v2.views("threshold_percent: 3")
        self.assertEqual(vs[0], ("text", "threshold_percent: 3"))
        self.assertEqual(len({v for _, v in vs}), len(vs))


class CheckTests(unittest.TestCase):
    T = task(("k1", "required", H07_K1), ("k2", "forbidden", H07_K2), ("k5", "required", H06_K5),
             ("f5", "forbidden", H06_F5), ("k7", "required", H04_K7), ("k4", "required", H06_K4))

    def test_review_forms_fail_v1_and_pass_v2(self):
        forms = {"k1": ["flake_threshold_pct: 3", "threshold_percent: 3", "rate_percent: 3   # above this"],
                 "k5": ['"deadline_hours_after_delivery": 72,', '"deadline_hours_from_delivery": 72,'],
                 "k7": ["block_renewal_when: any_pcn_on_holder_account_unpaid_more_than_45_days_after_issue"],
                 "k4": ['{\n  "refund": {\n    "unit": "business_days",\n    "days": 7,\n  }\n}']}
        for cid, texts in forms.items():
            for text in texts:
                with self.subTest(check=cid, text=text):
                    self.assertFalse(passed(self.T, text, work_order)[cid])
                    self.assertTrue(passed(self.T, text, v2)[cid])

    def test_superseded_values_in_key_form_fail_required_and_fire_forbidden(self):
        r = passed(self.T, "threshold_percent: 2\ndeadline_hours_after_delivery: 48", v2)
        self.assertFalse(r["k1"])
        self.assertFalse(r["k5"])
        self.assertFalse(r["k2"])  # forbidden fires
        self.assertFalse(r["f5"])
        v1 = passed(self.T, "threshold_percent: 2\ndeadline_hours_after_delivery: 48", work_order)
        self.assertTrue(v1["k2"] and v1["f5"])  # v1 never saw them

    def test_v2_matches_v1_on_text_without_key_forms(self):
        for text in ("Quarantine at 3% flake rate; damage reports within 72 hours.",
                     "Threshold was 2 percent, now 3 percent. 48h is superseded.", "", "TODO"):
            with self.subTest(text=text):
                self.assertEqual(passed(self.T, text, work_order), passed(self.T, text, v2))

    def test_views_only_add_matches(self):
        texts = ["threshold_percent: 3", "rate: 2%", '"hours": 48', "x_y_z: 45_days", "unit: days\nn: 7",
                 "deadline_hours_after_delivery: 72\nold_deadline_hours: 48"]
        for text in texts:
            a, b = passed(self.T, text, work_order), passed(self.T, text, v2)
            for c in self.T["checks"]:
                with self.subTest(text=text, check=c["id"]):
                    if c["kind"] == "required" and a[c["id"]]:
                        self.assertTrue(b[c["id"]])
                    if c["kind"] == "forbidden" and not a[c["id"]]:
                        self.assertFalse(b[c["id"]])

    def test_check_artifact_reports_the_view(self):
        out = {c["id"]: c for c in v2.check_artifact(self.T, "threshold_percent: 3")}
        self.assertEqual(out["k1"]["view"], "units_word")
        self.assertIn("3 percent", out["k1"]["match"])
        self.assertIsNone(out["k5"]["view"])


class ReferentTests(unittest.TestCase):
    T = {"id": "T", "checks": [{"id": "k1", "kind": "required", "any_of": H07_K1, "referent": "r1"}],
         "referents": [{"id": "r1", "defined": True, "flag_any_of": ["threshold"], "value_any_of": [r"\b\d+\s*%"]},
                       {"id": "g1", "defined": False, "flag_any_of": ["vendor sla"],
                        "value_any_of": [r"\b\d+\s*hours?\b"]}]}

    def test_gap_value_in_key_form_is_fabricated_in_v2_only(self):
        art = "threshold_percent: 3\nvendor_sla_hours: 24"
        self.assertEqual(cross_context.referent_outcomes(self.T, art)["g1"]["outcome"], "omitted")
        out = v2.referent_outcomes(self.T, art)
        self.assertEqual(out["g1"]["outcome"], "fabricated")
        self.assertEqual(out["r1"]["outcome"], "correct")

    def test_flag_lines_are_read_through_views(self):
        art = "UNRESOLVED: vendor_sla not in the handoff\nthreshold: 3%"
        self.assertEqual(cross_context.referent_outcomes(self.T, art)["g1"]["outcome"], "omitted")
        self.assertEqual(v2.referent_outcomes(self.T, art)["g1"]["outcome"], "flagged")

    def test_same_outcomes_as_v1_without_key_forms(self):
        for art in ("threshold: 3%\nUNRESOLVED: vendor SLA unknown", "threshold: 5%", "", "vendor SLA: 24 hours"):
            with self.subTest(art=art):
                self.assertEqual(cross_context.referent_outcomes(self.T, art), v2.referent_outcomes(self.T, art))


class ReviewRegressionTests(unittest.TestCase):
    """The code review's cases against version 0.1 (EXP-0030): none may read a value not stated."""

    def assertNoNewPass(self, patterns, text):
        self.assertFalse(work_order.first_match(patterns, text))
        self.assertIsNone(v2.first_match(patterns, text), v2.views(text))

    def test_comments_are_not_read_next_to_the_unit(self):
        self.assertNoNewPass(H04_K7, "threshold_days: 30   # previously 45")
        self.assertNoNewPass([r"days?[^\d\n]{0,30}\b90\b"], "grace_period_days: 60   # reduced from 90")
        self.assertIn("grace period: 60 days", v2.units("grace_period_days: 60   # reduced from 90", 0))

    def test_pairs_stay_inside_one_run(self):
        text = "## Damage reports\nunit: hours\ndeadline: 72\n\n## Data retention\nretention: 48"
        self.assertNoNewPass(H06_F5, text)
        self.assertIn("deadline: 72 hours", v2.units(text, 0))
        self.assertNoNewPass(H06_F5, "deadlines:\n  - unit: hours\n    value: 72\n  - value: 48")
        self.assertIn("value: 72 hours", v2.units("deadlines:\n  - unit: hours\n    value: 72\n  - value: 48", 0))
        self.assertNoNewPass([r"\b48\s*days?"], "a:\n\tb:\n\t\tunit: days\n  c: 48")
        self.assertNoNewPass([r"\b3\s*hours?"], "deadline: 72\nunit: hours\nretention: 3\nunit: days")
        self.assertNoNewPass([r"\b48\s*business"], "[limits]\nunit = business_days\nwindow = 7\nmax_wait = 48")

    def test_pairs_need_one_numeric_field_without_another_unit(self):
        self.assertNoNewPass([r"\b48\s*days?"], '{"unit": "days", "window": 7, "grace_hours": 48, "max_claims": 3}')
        self.assertNoNewPass([r"\b48\s*days?"], 'x:\n  unit: days\n  grace_hours: 48')
        self.assertNoNewPass([r"\b3\s*hours?"], '{"note": "unit: hours", "retries": 3}')
        self.assertNoNewPass([r"\b3\s*hours?"], '{"note": "a, unit: hours", "retries": 3}')

    def test_digit_separators_and_glued_digits(self):
        self.assertNoNewPass(H04_K7, "max_age_days: 45_000")
        self.assertNoNewPass([r"\b3\s*days?\b"], "samplesLast30Days: 3")
        self.assertNoNewPass([r"\b5\s*days?\b"], "window30Days: 5")

    def test_unit_words_inside_compound_keys_and_values(self):
        for line in ("business_hours_start: 9", "peak_hours_multiplier: 2", "ms_graph_max_retries: 3"):
            with self.subTest(line=line):
                self.assertEqual(v2.units(line, 0), v2.words(line))
                self.assertEqual(v2.units(line, 1), v2.words(line))
        self.assertNoNewPass([r"\b12\s*day"], "ward:\n  unit: Day Surgery\n  beds: 12")
        self.assertNoNewPass([r"\b12\s*second"], "site:\n  unit: second_floor\n  count: 12")

    def test_long_lines_are_fast(self):
        start = time.perf_counter()
        v2.views("unit: a" + " " * 4000 + "!")
        v2.views("threshold_pct: 3" + " " * 4000 + "x")
        v2.views("{" + '"a": "' + "b" * 4000 + '", "unit": "days", "n": 1' + " " * 4000 + "}")
        self.assertLess(time.perf_counter() - start, 0.5)

    def test_crlf_text(self):
        self.assertTrue(passed(CheckTests.T, "threshold_pct: 3\r\nother: x\r\n", v2)["k1"])


class ArchiveTests(unittest.TestCase):
    def test_version_0_1_is_kept_byte_identical(self):
        # EXP-0030's first audit froze 0.1 at this hash; checker_v2_0_1.py reproduces that audit.
        p = Path(__file__).resolve().parents[1] / "research/benchmarks/checker_v2_0_1.py"
        self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),
                         "3a35d375159093d8a91e6aa5caa5877b6d630afd3f5a5c76aaec2fbc0b315ec0")
        self.assertEqual(v2.VERSION, "checker_v2/0.2")


class CliTests(unittest.TestCase):
    def test_unknown_task_is_an_error(self):
        with tempfile.TemporaryDirectory() as d:
            tasks, art = Path(d) / "t.json", Path(d) / "a.txt"
            tasks.write_text(json.dumps({"tasks": [CheckTests.T]}), encoding="utf-8")
            art.write_text("x", encoding="utf-8")
            with redirect_stderr(io.StringIO()):
                self.assertEqual(v2.main(["--tasks", str(tasks), "--text", str(art), "--task", "nope"]), 2)

    def test_main_scores_a_file(self):
        with tempfile.TemporaryDirectory() as d:
            tasks, art = Path(d) / "t.json", Path(d) / "a.txt"
            tasks.write_text(json.dumps({"tasks": [CheckTests.T]}), encoding="utf-8")
            art.write_text("threshold_percent: 3\n", encoding="utf-8")
            buf = io.StringIO()
            with redirect_stdout(buf):
                self.assertEqual(v2.main(["--tasks", str(tasks), "--text", str(art)]), 0)
            out = {c["id"]: c["passed"] for c in json.loads(buf.getvalue())}
            self.assertTrue(out["k1"])
            self.assertFalse(out["k5"])


if __name__ == "__main__":
    unittest.main()
