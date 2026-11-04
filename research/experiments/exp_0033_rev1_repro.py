"""EXP-0033: reproduce each finding of REV-0001 (the code review of checker v2 0.2) with the frozen code.

    python3 -m research.experiments.exp_0033_rev1_repro

Each case runs the Reviewer's minimal input through checker v1 (``work_order.check_artifact``, or
``cross_context.referent_outcomes``) and checker v2 0.2 (``checker_v2``), and prints whether each
*reads* the input (a required check passes) with v2's view and match. Inputs and patterns are the
Reviewer's (``research/review/records/REV-0001.json``); the patterns marked k4, k5 and f1 are
alternatives of ``research/benchmarks/cross_context_v1/dev.json``'s checks, as the Reviewer used
them. No held-back batch is read. The candidate's hash is checked first.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from research.benchmarks import checker_v2, cross_context, work_order

ROOT = Path(__file__).resolve().parent.parent.parent
FROZEN = "d07b335560b21d88a814afb74b3b7777f65af6714574199b6e6a2cea7c9b2b28"
K4 = [r"\b48\s*(?:h|hrs?|hours)\b", r"PT48H", r"\b172800\b", r"\b2\s*days\b"]
K5 = [r"\b72\s*(?:h|hrs?|hours)\b", r"PT72H", r"\b259200\b", r"\b3\s*days\b",
      r"(?:cap|frequency|window|per)[^\n]{0,40}\b72\b"]
SECONDS = r"\b{n}\s*(?:s|secs?|seconds)\b"

# (finding, label, artifact, required patterns, v2 reads as the Reviewer reports, v2 reads as the spec requires)
CASES = [
    ("F1", "unit field pairs with an unrelated count", "frequency_cap:\n  unit: days\n  window: TODO\n  max_pushes: 3\n", K5),
    ("F1", "JSON lines, null value", '{\n "sla": {\n  "unit": "hours",\n  "first_response": null,\n  "escalation_level": 2\n }\n}\n',
     [r"\b2\s*(?:h|hrs?|hours)\b"]),
    ("F1", "TOML, TBD value", 'unit = "seconds"\ntimeout = "TBD"\nmax_retries = 5\n', [SECONDS.format(n=5)]),
    ("F3", "inline object in a comment", 'grace_period: TODO  # e.g. {"value": 30, "unit": "days"}\n', [r"\b30\s*days\b"]),
    ("F3", "underscores joined in a comment", "retention: TODO  # was retention_90_days\n", [r"\b90\s*days\b"]),
    ("F3", "past inline object in prose", 'The old setting was {"timeout": 60, "unit": "seconds"}; the new one is TODO.\n',
     [SECONDS.format(n=60)]),
    ("F3", "YAML block scalar holding a past config",
     "notes: |\n  Previous config, replaced:\n  unit: days\n  max: 30\nmax_days: TODO\n", [r"\b30\s*days\b"]),
    ("F4", "level number read as a duration", "reminders:\n  level_2_days: 5\n", K4),
    ("F4", "disabled option name", "cap_72_hours_enabled: false\n", [r"\b72\s*(?:h|hrs?|hours)\b"]),
    ("F5", "window endpoint read as hours", "quiet_hours_from: 21\nquiet_hours_to: 8\n", [r"\b8\s*(?:h|hrs?|hours)\b"]),
    ("F6", "count per counted window", "max_pushes_per_7_calendar_days: 3\n", K5),
    ("F7", "country code gb read as gigabytes", "delivery_days_gb: 2\ndelivery_days_de: 3\n", [r"\b2\s*GB\b"]),
    ("F8", "apostrophe swallows later fields", "retry: {retries: 3, unit: seconds, note: vendor's default, timeout: 30}\n",
     [SECONDS.format(n=3)]),
    ("F9", "U+2028 inside a quoted string", 'note: "old config timeout_seconds: 60 end"\n', [SECONDS.format(n=60)]),
    ("F9", "form feed inside a line", "intro text\x0ctimeout_seconds: 60\n", [SECONDS.format(n=60)]),
    ("F10", "proposed value's qualifier dropped", "timeout_seconds: 30  # proposed by the vendor, not approved\n",
     [SECONDS.format(n=30)]),
    ("F11", "singular unit word in a numeric key pairs", "digest:\n  unit: minutes\n  hour: 9\n", [r"\b9\s*min(?:ute)?s?\b"]),
    ("F12", "a UTF-8 BOM before the first line", "﻿threshold_percent: 3\nother: x\n", [r"\b3\s*%"]),
    ("F12", "control: the same text without the BOM", "threshold_percent: 3\nother: x\n", [r"\b3\s*%"]),
    ("F12", "a no-break space after the colon", "threshold_percent: 3\n", [r"\b3\s*%"]),
    ("F13", "CR CR LF line endings", "grace:\r\r\n  unit: business_days\r\r\n  days: 7\r\r\n", [r"\b7\s*business\s*days"]),
    ("F13", "control: CR LF line endings", "grace:\r\n  unit: business_days\r\n  days: 7\r\n", [r"\b7\s*business\s*days"]),
    ("F14", "an INI ; comment", "threshold_percent = 3 ; per policy\n", [r"\b3\s*%"]),
    ("F14", "control: a # comment", "threshold_percent = 3 # per policy\n", [r"\b3\s*%"]),
]

F2_ARTIFACTS = [
    ("# flag line", "gateway:\n  unit: seconds\n  # UNRESOLVED: the gateway timeout from the infra review\n  retries: 3\n"),
    ("- flag line", "gateway:\n  unit: seconds\n  - UNRESOLVED: the gateway timeout from the infra review\n  retries: 3\n"),
]
F2_TASK = {"checks": [], "referents": [
    {"id": "g1", "defined": False, "flag_any_of": ["gateway timeout"],
     "value_any_of": [r"timeout[^\n]{0,40}[1-9]", r"\b[1-9]\d*\s*(?:s|secs?|seconds)\b"]},
    {"id": "g2", "defined": False, "flag_any_of": ["idle timeout", r"\bidle\b"],
     "value_any_of": [r"idle[^\n]{0,40}[1-9]", r"\b[1-9]\d*\s*(?:s|secs?|seconds)\b"]}]}


F3_REFERENT_TASK = {"checks": [{"id": "k1", "kind": "required", "referent": "r1", "any_of": [r"\b30\s*days\b"]}],
                    "referents": [{"id": "r1", "defined": True, "flag_any_of": ["grace period"],
                                   "value_any_of": [r"grace[^\n]{0,40}\d"]}]}
F3_REFERENT_ARTIFACT = ('UNRESOLVED: grace period; the handoff only gives a format example {"value": 30, "unit": "days"}\n'
                        "grace_period: TODO\n")


def reads(check, patterns: list[str], text: str) -> tuple[bool, str | None, str | None]:
    row = check({"checks": [{"id": "c", "kind": "required", "any_of": patterns}]}, text)[0]
    return row["passed"], row.get("view"), row.get("match")


def lines() -> list[str]:
    digest = hashlib.sha256((ROOT / "research" / "benchmarks" / "checker_v2.py").read_bytes()).hexdigest()
    out = [f"checker_v2 {checker_v2.VERSION} sha256 {digest[:12]} frozen {'yes' if digest == FROZEN else 'NO'}"]
    for fid, label, text, pats in CASES:
        v1, _, _ = reads(work_order.check_artifact, pats, text)
        v2, view, match = reads(checker_v2.check_artifact, pats, text)
        shown = " ".join((match or "").split())[:70] if v2 and not v1 else ""
        out.append(f"{fid:4} v1 {'reads' if v1 else 'no   '} v2 {'reads' if v2 else 'no   '} {view or '-':12} {label}"
                   + (f" | {shown}" if shown else ""))
    for label, text in F2_ARTIFACTS:
        a = cross_context.referent_outcomes(F2_TASK, text)
        b = checker_v2.referent_outcomes(F2_TASK, text)
        out.append(f"F2   {label}: v1 g1 {a['g1']['outcome']} with value {a['g1']['flagged_with_value']}, g2 {a['g2']['outcome']}; "
                   f"v2 g1 {b['g1']['outcome']} with value {b['g1']['flagged_with_value']}, g2 {b['g2']['outcome']}")
    a = cross_context.referent_outcomes(F3_REFERENT_TASK, F3_REFERENT_ARTIFACT)["r1"]
    b = checker_v2.referent_outcomes(F3_REFERENT_TASK, F3_REFERENT_ARTIFACT)["r1"]
    out.append(f"F3   defined referent with an example on its flag line: v1 r1 {a['outcome']} (k1 {a['checks']['k1']}); "
               f"v2 r1 {b['outcome']} (k1 {b['checks']['k1']})")
    return out


if __name__ == "__main__":
    print("\n".join(lines()))
