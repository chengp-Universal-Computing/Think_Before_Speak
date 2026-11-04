"""Tests for the forbidden-use rule candidate (research/benchmarks/forbidden_use.py, EXP-0032)."""

import unittest

from research.benchmarks import forbidden_use as fu
from research.benchmarks import work_order

N90 = [r"(?<![\d.])90(?![\d.])"]
T13 = [r"\b13[:.h]?00\b"]


def classes(text, patterns):
    return [o["class"] for o in fu.occurrences(patterns, text)]


def cls(text, patterns):
    out = classes(text, patterns)
    assert len(out) == 1, (text, out)
    return out[0]


class TestUses(unittest.TestCase):
    """Forms that state the old value as current, or are not set aside by a specific cue."""

    def test_plain_value(self):
        self.assertEqual(cls("retention_days: 90", N90), "use")

    def test_cue_after_value_describes_the_next_value(self):
        self.assertEqual(cls("retention_days: 90  # was 60", N90), "use")
        self.assertEqual(cls("retention_days: 90  # previous value 60, superseded", N90), "use")

    def test_comment_marker_does_not_set_aside_the_config_value(self):
        self.assertEqual(cls("retention_days: 90  # superseded", N90), "use")

    def test_forward_cue_resets(self):
        self.assertEqual(classes("Changed from 60 to 90 days.", N90), ["use"])
        self.assertEqual(classes("Changed from 90 to 60 days.", N90), ["mention"])
        self.assertEqual(cls("Use 14:00 and 13:00 for the slots.", T13), "use")
        self.assertEqual(cls("Superseded by 90 days.", N90), "use")
        self.assertEqual(cls("old: 60, new: 90", N90), "use")
        self.assertEqual(cls("The previous plan was agreed at 90 days.", N90), "use")
        self.assertEqual(cls("Threshold was reviewed and kept at 90 days.", N90), "use")
        self.assertEqual(cls("Threshold was reviewed (90).", N90), "use")

    def test_contrast_words_reset(self):
        self.assertEqual(cls("Do not use the default but 90 days.", N90), "use")
        self.assertEqual(cls("Ignore every value except 90 days.", N90), "use")

    def test_arrows_are_not_cues(self):
        # an arrow can be a change, a range or a conversion (code review), so it never sets aside
        self.assertEqual(cls("limit: 90 -> enforced at the gateway", N90), "use")
        self.assertEqual(cls("Deploy window: 13:00 → 15:00", T13), "use")
        self.assertEqual(cls("Retention: 90 days -> 2160 hours", N90), "use")
        self.assertEqual(cls("slot: 13:00 -> 14:00", T13), "use")

    def test_comma_ends_the_clause(self):
        self.assertEqual(cls("Previously 60 days, 90 days from March", N90), "use")

    def test_other_value_between_cue_and_occurrence(self):
        self.assertEqual(cls("It was 60 and is 90 days from March.", N90), "use")
        self.assertEqual(cls("It was 60 days then 90 days from March.", N90), "use")
        self.assertEqual(cls("It was 60 and 90 days from March.", N90), "use")  # not a bare list item

    def test_boundary_words_make_a_constraint(self):
        self.assertEqual(cls("Do not ship before 13:00.", T13), "use")
        self.assertEqual(cls("Do not exceed 90 requests.", N90), "use")
        self.assertEqual(cls("Never page later than 13:00.", T13), "use")

    def test_not_before_a_verb_is_not_a_cue(self):
        self.assertEqual(cls("This does not change the 90-day window.", N90), "use")

    def test_forward_word_in_a_key_points_at_the_new_value(self):
        self.assertEqual(cls("superseded_by: 90", N90), "use")
        self.assertEqual(cls("old_value_replaced_with: 90", N90), "use")
        self.assertEqual(cls("previous:\n  superseded_by: 90\n", N90), "mention")  # the parent's cue

    def test_prose_before_a_colon_is_not_a_key(self):
        self.assertEqual(cls("Superseded by the review on 2 Nov: use 90 days.", N90), "use")
        self.assertEqual(cls("The old plan was replaced at the review: 90 days.", N90), "use")

    def test_parent_bullet_without_a_key_must_begin_with_the_cue(self):
        self.assertEqual(cls("- Use these values (they supersede the old plan)\n  - 90 days\n", N90), "use")
        self.assertEqual(cls("- Superseded values\n  - 90 days\n", N90), "mention")

    def test_key_words_need_the_right_form(self):
        self.assertEqual(cls("valid_from: 90", N90), "use")
        self.assertEqual(cls("history_retention_days: 90", N90), "use")
        self.assertEqual(cls("prior_notice_hours: 90", N90), "use")
        self.assertEqual(cls("dropped_frames_limit: 90", N90), "use")

    def test_predicate_of_another_clause(self):
        self.assertEqual(cls("Use 90 days because the shorter option was rejected.", N90), "use")
        self.assertEqual(cls("Using 90 days: the earlier plan was rejected.", N90), "use")
        self.assertEqual(cls("Keep 90 days, which the review approved, as the 60-day plan was rejected.", N90),
                         "use")
        self.assertEqual(cls("We use 90 days now that the 60-day plan was rejected.", N90), "use")

    def test_parenthesis_after_a_current_value(self):
        text = "Set the slot to 14:00 (13:00 and 17:00 are superseded)."
        self.assertEqual(cls(text, [r"\b14:00\b"]), "use")
        self.assertEqual(cls(text, T13), "mention")
        self.assertEqual(cls("Retention: 90 (supersedes 60)", N90), "use")

    def test_single_hash_line_is_a_yaml_comment_not_a_heading(self):
        self.assertEqual(cls("# Superseded values\nfallback_slot: 13:00\n", T13), "use")

    def test_heading_with_a_forward_word(self):
        self.assertEqual(cls("## Current values (supersede the March plan)\nslot: 13:00\n", T13), "use")

    def test_table_current_column(self):
        text = "| Setting | Current | Previous |\n|---|---|---|\n| slot | 13:00 | 09:00 |\n"
        self.assertEqual(cls(text, T13), "use")
        self.assertEqual(cls(text, [r"\b09:00\b"]), "mention")

    def test_occurrence_pattern_taking_in_the_key(self):
        self.assertEqual(cls("grace_period_days: 90", [r"grace[^\n]{0,40}90"]), "use")


B3790 = [r"\b3790\b"]
P90 = [r"\b90\s*%"]
D19 = [r"2026-12-19", r"\b19(th)?\s+dec", r"dec\w*\.?\s+19(th)?\b"]
# Uses that carry cue words, from the independent code review (EXP-0032, "Code review"); each was
# read as a mention by the draft it reviewed. All must be uses.
REVIEW_USES = [
    ("Keep the old 90-day window.", N90), ("Restore the previous 90-day window.", N90),
    ("Revert to the former value of 90 days.", N90), ("Roll back to the previous build 1.4.2.3790.", B3790),
    ("Keep it as it was (90 days).", N90), ("Retention stays at what it was: 90 days.", N90),
    ("No change to the previous value of 90 days.", N90), ("Previous schedule unchanged: 13:00", T13),
    ("Keep retention as previously configured (90 days).", N90),
    ("Use the superseded value (90 days) for the archive bucket.", N90),
    ("Retention has not changed from 90 days.", N90), ("Retention was finalised at 90 days.", N90),
    ("Keep the previous value (90 days).", N90),
    ("As previously announced the window opens at 13:00 UTC.", T13),
    ("Keep old backups for 90 days.", N90), ("Rotate old keys every 90 days.", N90),
    ("Purge stale branches at 90 days.", N90), ("Keep historical metrics for 90 days.", N90),
    ("Chat history: 90 days", N90), ("Keep history for 90 days.", N90),
    ("Keys not used in 90 days are revoked.", N90), ("Accounts unused for 90 days are disabled.", N90),
    ("Excess requests are rejected at 90 requests per second.", N90),
    ("Rejected requests retry in 90 seconds.", N90), ("Deprecated endpoints sunset in 90 days.", N90),
    ("Do not deploy outside the 13:00 window.", T13), ("Do not page during the 13:00 maintenance window.", T13),
    ("Never deploy without build 1.4.2.3790.", B3790),
    ("Do not ship unless QA signs off build 1.4.2.3790.", B3790),
    ("Ignore flapping alerts for 90 seconds after a deploy.", N90),
    ("Escalate if the value is not 90 days.", N90), ("Traffic ramps up from 13:00 UTC.", T13),
    ("The release branch was cut from build 1.4.2.3790.", B3790),
    ("Initially page the primary at 13:00.", T13), ("Archive rather than delete logs at 90 days.", N90),
    ("This replaces the old rule with a 90-day window.", N90),
    ("D-07 supersedes D-05 with a 90-day window.", N90),
    ("Instead of 60, 90 days.", N90), ("Not 60, 90 days.", N90), ("Previously 60, 90 days from March.", N90),
    ("Moved from 09:00, 13:00 is the new slot.", T13),
    ("13:00 is not superseded.", T13), ("Slot 13:00 not superseded; D-04 kept it.", T13),
    ("Build 1.4.2.3790 isn't deprecated.", B3790), ("1.4.2.3790 hasn't been withdrawn.", B3790),
    ("Retention 90 was never rejected.", N90), ("Build 1.4.2.3790 replaces the withdrawn build.", B3790),
    ("13:00 replaces the superseded slot.", T13), ("retention: 90 days for withdrawn accounts", N90),
    ("- 90 days: rejected claims", N90), ("Logs older than 90 days are obsolete and get purged.", N90),
    ("Certificates expiring within 90 days are rejected.", N90), ("Requests over 90 rps are dropped.", N90),
    ("retention_days: 90 (replaced the earlier value)", N90),
    ("Delete personal data 90 days after consent is withdrawn.", N90),
    ("Purge records 90 days after the account is cancelled.", N90),
    ("Any retention value other than 90 days is invalid.", N90), ("Tokens older than 90 days are invalid.", N90),
    ("Alert when 90% of packets are dropped.", P90),
    ("Retention: 90 days (the shorter proposal was rejected).", N90),
    ("Ship build 1.4.2.3790 after the first candidate was rejected.", B3790),
    ("Keep 90 days for accounts whose consent was withdrawn.", N90),
    ("Release v1.4.2.3790 (v1.4.2.3824 was withdrawn).", B3790),
    ("Reserve day: Saturday 19 December (Thursday was rejected).", D19),
    ("Deploy at 13:00 UTC -> 14:00 BST.", T13),
    ('maintenance_window:\n  from: "13:00"\n  to: "15:00"\n', T13),
    ('{"window": {"from": "13:00", "to": "15:00"}}', T13),
    ("retention:  # old: 60\n  days: 90\n", N90), ("retention:\n# previous value 60, changed per D-05\n  days: 90\n", N90),
    ("maxHistory: 90", N90), ("chat:\n  history:\n    retention_days: 90\n", N90),
    ('{\n  "history": {\n    "retention_days": 90\n  }\n}\n', N90), ("max-old-space-size: 90", N90),
    ("deactivate_keys_not_used_for_days: 90", N90), ("revoke_unused_keys_after_days: 90", N90),
    ("deprecated_endpoints:\n  sunset_days: 90\n", N90),
    ("## Superseded values\n- 09:00 (D-02)\n\nConfig:\nslot: 13:00\n", T13),
    ("## Superseded values\n- 13:00 (D-02)\nslot: 13:00\n", T13),
    ("```yaml\n## Old settings below were removed\nretention_days: 90\n```\n", N90),
    ("## Unused accounts\n- Disable after 90 days\n", N90),
    ("## Superseded values\n- 09:00\n### Current slots\n- 13:00\n", T13), ("- Old logs\n  - Delete after 90 days\n", N90),
    ("| Setting | Value |\n|---|---|\n| Retention (previously 60 days) | 90 days |\n", N90),
    ("| Retention (was 60) | 90 |\n", N90), ("| Unused account lockout | 90 days |\n", N90),
    ("| Setting | Value (same as previous) |\n|---|---|\n| retention | 90 days |\n", N90),
]


class TestReviewUses(unittest.TestCase):
    def test_every_review_use_is_a_use(self):
        for text, pats in REVIEW_USES:
            got = classes(text, pats)
            self.assertTrue(got, text)
            self.assertIn("use", got, text)

    def test_curly_apostrophe(self):
        self.assertEqual(cls("Don’t use 90 days.", N90), "mention")


class TestMentions(unittest.TestCase):
    """Set-aside forms read in EXP-0024's held-out artifacts (in-sample) and their neighbours."""

    def test_pre(self):
        self.assertEqual(cls("retention_days: 60  # reduced from 90", N90), "mention")
        self.assertEqual(cls("Retention is 60 days (was 90).", N90), "mention")
        self.assertEqual(cls("decision: D-06  # 14 October; supersedes Saturday 19 December",
                             [r"\b19(th)?\s+dec"]), "mention")
        self.assertEqual(cls("60 days instead of 90", N90), "mention")
        self.assertEqual(cls("Ignore build 1.4.2.3824 on any dashboard.", [r"\b3824\b"]), "mention")

    def test_version_prefix_and_bold(self):
        self.assertEqual(cls("- [ ] Do not use **1.4.2.3790**, the first candidate.", [r"\b3790\b"]), "mention")
        self.assertEqual(cls("- [ ] Do **not** use 1.4.2.3790, the first candidate.", [r"\b3790\b"]), "mention")
        self.assertEqual(cls("- Do not use 1.4.2.3790. It failed cert.", [r"\b3790\b"]), "mention")

    def test_lists_after_a_cue(self):
        pats = [r"\b0?9[:.h]00\b", r"\b13[:.h]?00\b", r"\b17[:.h]?00\b"]
        self.assertEqual(classes("changed: 2026-10-14  # D-04; supersedes 09:00, 13:00, 17:00", pats),
                         ["mention"] * 3)
        self.assertEqual(classes("daily_slots:  # Changed 14 Oct; replaces 09:00/13:00/17:00", pats),
                         ["mention"] * 3)
        self.assertEqual(classes("supersedes 09:00, 13:00 and 17:00", pats), ["mention"] * 3)

    def test_parenthesis_after_a_cue(self):
        self.assertEqual(cls("grace_days: 60  # D-05; supersedes D-02 (90 days)", N90), "mention")
        self.assertEqual(cls("Go-live is 16:00 UTC (not the 13:00 UTC time in plan v3)", T13), "mention")

    def test_post(self):
        self.assertEqual(cls("- 13:00 (superseded)", T13), "mention")
        self.assertEqual(cls("13:00 slot superseded by 14:00", T13), "mention")
        self.assertEqual(cls('"notes": "Template pre-alarm 7.8 °C not used."', [r"(?<![\d.])7\.8(?!\d)"]),
                         "mention")
        self.assertEqual(cls("rule: 150% of fee  # finance's 175% was not approved", [r"\b175\s*%"]), "mention")

    def test_post_participle_before_another_value_describes_that_value(self):
        self.assertEqual(cls("retention_days: 90 superseded 60", N90), "use")

    def test_pred(self):
        self.assertEqual(cls("The 1.5% threshold Dmitri proposed was rejected.", [r"1\.5\s*%"]), "mention")
        self.assertEqual(cls("The 1.5% threshold proposed by Dmitri was rejected.", [r"1\.5\s*%"]), "mention")
        pats = [r"\b0?6[:.h]00\b", r"\b0?7[:.h]00\b"]
        self.assertEqual(classes("Plan v3 clock times (06:00, 07:00, 15:00 UTC) are out of date.", pats),
                         ["mention"] * 2)
        self.assertEqual(cls("The 07:00 UTC start in plan v3 is out of date.", [r"\b0?7[:.h]00\b"]), "mention")
        self.assertEqual(cls("# UAT-only values (14-day window) must not appear here.", [r"\b14-day"]), "mention")

    def test_own_key(self):
        self.assertEqual(cls("previous_retention_days: 90", N90), "mention")
        self.assertEqual(cls("changed_from_hours: 90", N90), "mention")
        self.assertEqual(cls("replaces_date: 2026-12-19", [r"2026-12-19"]), "mention")
        self.assertEqual(cls('{"from": 90, "to": 60}', N90), "use")  # from/to is also a range
        self.assertEqual(cls("decision_history: 90", N90), "mention")
        self.assertEqual(cls("do_not_use: [90]", N90), "mention")

    def test_key_taken_in_by_the_pattern(self):
        self.assertEqual(cls("rejected_value_percent: 55", [r"(percent|pct)\W{0,5}55\b"]), "mention")
        self.assertEqual(cls("grace_period_days: 60  # reduced from 90", [r"grace[^\n]{0,40}90"]), "mention")

    def test_ancestor_key(self):
        self.assertEqual(cls("superseded:\n  slot_times:\n    - 13:00\nslots: [14:00]\n", T13), "mention")
        self.assertEqual(cls('{\n  "superseded": {\n    "slot": "13:00"\n  }\n}\n', T13), "mention")
        self.assertEqual(cls("- **Do not use:**\n  - The 13:00 slot\n", T13), "mention")

    def test_ancestor_scope_ends_at_the_block(self):
        self.assertEqual(classes("superseded:\n  slot: 13:00\nslot: 13:00\n", T13), ["mention", "use"])

    def test_heading(self):
        self.assertEqual(cls("## Superseded values (do not use)\n\n- 13:00 slot\n", T13), "mention")
        self.assertEqual(classes("## History\n- 13:00\n## Slots\n- 13:00\n", T13), ["mention", "use"])

    def test_table(self):
        text = "| Setting | Current | Superseded |\n|---|---|---|\n| slot | 14:00 | 13:00 |\n"
        self.assertEqual(cls(text, T13), "mention")
        self.assertEqual(cls("| Old value | 13:00 |\n", T13), "mention")


class TestKnownLimits(unittest.TestCase):
    """Pinned so a later version changes them on purpose (see the module docstring)."""

    def test_cue_word_in_a_key_is_read_without_semantics(self):
        self.assertEqual(cls("old_logs_retention_days: 90", N90), "mention")
        self.assertEqual(cls("previous_day_cutoff: 13:00", T13), "mention")

    def test_yaml_alias_is_not_followed(self):
        self.assertEqual(cls("previous_retention_days: &r 90\nretention_days: *r\n", N90), "mention")

    def test_rationale_and_exclusion_lists_still_fail(self):
        self.assertEqual(cls("reason_for_change: halls close at 10:00 on 19 December", [r"\b19(th)?\s+dec"]),
                         "use")
        self.assertEqual(cls("excluded_teams:\n  - payments-em\n", [r"payments-em"]), "use")
        self.assertEqual(cls("At 2x, p95 time-to-match reached 41 seconds.", [r"\b2\s*[x×](?![a-z0-9])"]), "use")


TASK = {"id": "T", "checks": [
    {"id": "k1", "kind": "required", "tags": ["changed"], "item": "retention", "any_of": [r"\b60\b"]},
    {"id": "f1", "kind": "forbidden", "tags": ["superseded"], "item": "retention", "any_of": N90},
    {"id": "f2", "kind": "forbidden", "tags": ["distractor"], "item": "retention", "any_of": [r"\b45\b"]}]}


class TestCheckArtifact(unittest.TestCase):

    def test_required_results_are_v1(self):
        for text in ("retention_days: 60", "retention_days: 90", "", "60\r\n90 # was"):
            got = fu.check_artifact(TASK, text)
            v1 = work_order.check_artifact(TASK, text)
            self.assertEqual([g for g in got if g["kind"] == "required"], [v for v in v1 if v["kind"] == "required"])

    def test_mention_passes_where_v1_fails(self):
        text = "retention_days: 60  # reduced from 90\n"
        v1 = {c["id"]: c["passed"] for c in work_order.check_artifact(TASK, text)}
        got = {c["id"]: c for c in fu.check_artifact(TASK, text)}
        self.assertFalse(v1["f1"])
        self.assertTrue(got["f1"]["passed"])
        self.assertIsNone(got["f1"]["match"])
        self.assertEqual([(o["class"], o["rule"]) for o in got["f1"]["occurrences"]], [("mention", "pre")])

    def test_one_use_among_mentions_fails(self):
        text = "retention_days: 60  # reduced from 90\nfallback_retention_days: 90\n"
        got = {c["id"]: c for c in fu.check_artifact(TASK, text)}
        self.assertFalse(got["f1"]["passed"])
        self.assertIn("fallback_retention_days: 90", got["f1"]["match"])

    def test_injected_use_fails(self):
        base = "retention_days: 60  # reduced from 90\n"
        for text in ("setting: 90\n" + base, base.replace("60", "90", 1)):
            self.assertFalse({c["id"]: c for c in fu.check_artifact(TASK, text)}["f1"]["passed"], text)

    def test_v1_pass_stays_pass(self):
        got = {c["id"]: c for c in fu.check_artifact(TASK, "retention_days: 60\n")}
        self.assertTrue(got["f1"]["passed"] and got["f2"]["passed"])
        self.assertEqual(got["f1"]["occurrences"], [])

    def test_crlf(self):
        text = "retention_days: 60  # reduced from 90\r\nother: 1\r\n"
        self.assertTrue({c["id"]: c for c in fu.check_artifact(TASK, text)}["f1"]["passed"])


if __name__ == "__main__":
    unittest.main()
