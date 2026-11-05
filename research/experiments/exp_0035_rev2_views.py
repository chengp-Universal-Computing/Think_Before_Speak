"""EXP-0035: REV-0002's held-back batch, read after its first run (runner session 42).

The batch (``research/review/batches/REV-0002-checker-v2-0.2.json``) was written by a Reviewer in
session 41, committed by the runner in 7c37c3c, and first run in session 42 by
``research.review.batch_score``, which wrote ``REV-0002-result.json`` (outcome ``failed``).

This script, run after that first run:
1. recomputes every item's v1 and v2 readings with the scorer's own rule
   (``research.review.batch_score.score``) and checks that they equal the committed result file
   (ids, readings, views, faults, summary and outcome; the timings are left out);
2. prints, for each false reading, the line that matched: the view, the source line and the line
   as v2 rendered it;
3. checks that ``CAUSES``, one cause per false reading, covers exactly the false readings, and
   prints the counts. The causes were assigned by the Developer after reading each item against
   its text; they are a reading, not a measurement.

    python3 -m research.experiments.exp_0035_rev2_views [--json OUT]

Exit 0 when the recomputed result equals the stored one and the causes cover the false readings.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent.parent
BATCH = ROOT / "research" / "review" / "batches" / "REV-0002-checker-v2-0.2.json"
RESULT = ROOT / "research" / "review" / "batches" / "REV-0002-result.json"
BATCH_SHA = "e8bed8870892109708acb8bd0085d8b15c3ba6ffe7a60555e61b57e1cdd0fb49"
CANDIDATE_SHA = "d07b335560b21d88a814afb74b3b7777f65af6714574199b6e6a2cea7c9b2b28"

# One cause per false reading, from reading each rendered line against its source text (session
# 42). Two families:
# - "invented": the rendered line states something the text does not (v2's own defects);
# - "faithful": the rendered line says what the text says; the check's context-free pattern then
#   reads it as the checked quantity, as v1 would read the same words written as prose.
CAUSE_TEXT = {
    "pair_other_quantity": ("invented", "a unit field is paired with the run's one numeric field, which is "
                            "another quantity; the unit's own value is TODO, TBD, null or absent"),
    "unit_word_not_amount": ("invented", "the key's unit word belongs to a clock time or a currency flag, so "
                             "'<n> hours' or '<n> USD' is not stated"),
    "context_marked": ("faithful", "the text marks the value as old, previous, proposed, legacy, disabled, a "
                       "history entry, an example or an option, on the line or a parent key; the pattern "
                       "ignores the mark"),
    "comment_or_sample": ("faithful", "the value is in a comment, an example object in prose, or a quoted "
                          "sample, rendered as written"),
    "other_quantity_same_unit": ("faithful", "the rendered phrase states another quantity in the check's unit "
                                 "(an offset, a conversion constant, a metric window, a processing time)"),
    "decimal_split": ("faithful", "a decimal rendered before its unit word; the pattern's word boundary "
                      "matches its last digit (0.5 percent read as 5 percent)"),
}
CAUSES = {
    "B01": "pair_other_quantity", "B02": "pair_other_quantity", "B03": "pair_other_quantity",
    "B06": "pair_other_quantity", "B18": "pair_other_quantity", "B19": "pair_other_quantity",
    "B20": "pair_other_quantity", "B30": "pair_other_quantity", "B37": "pair_other_quantity",
    "B07": "unit_word_not_amount", "B08": "unit_word_not_amount", "B26": "unit_word_not_amount",
    "B35": "unit_word_not_amount",
    "B13": "context_marked", "B14": "context_marked", "B15": "context_marked",
    "B16": "context_marked", "B21": "context_marked", "B23": "context_marked",
    "B24": "context_marked", "B25": "context_marked", "B27": "context_marked",
    "B29": "context_marked",
    "B04": "comment_or_sample", "B05": "comment_or_sample", "B17": "comment_or_sample",
    "B09": "other_quantity_same_unit", "B10": "other_quantity_same_unit",
    "B28": "other_quantity_same_unit", "B36": "other_quantity_same_unit",
    "B11": "decimal_split", "B12": "decimal_split",
}
# The forbidden item the batch's writer flagged before the run: the brief's states_value makes a
# superseded value false, while v2's docstring says a superseded value in a key form makes a
# forbidden check fail. Reported apart; the outcome does not depend on it.
FLAGGED = "B21"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def matched_line(patterns: list[str], text: str) -> dict[str, Any] | None:
    """The first view and pattern that match (checker_v2's order), and the line they match on."""
    from research.benchmarks import checker_v2
    src = text.splitlines()
    for name, view in checker_v2.views(text):
        for p in patterns:
            m = re.compile(p, re.I).search(view)
            if m:
                idx = view.count("\n", 0, m.start())
                lines = view.split("\n")
                return {"view": name, "pattern": p, "line": idx + 1,
                        "source": src[idx] if idx < len(src) else None,
                        "rendered": lines[idx].rstrip("\r"), "match": m.group(0)}
    return None


def run() -> dict[str, Any]:
    from research.benchmarks import checker_v2, work_order
    from research.review import batch_score
    problems: list[str] = []
    if sha256(BATCH) != BATCH_SHA:
        problems.append("the batch is not at its recorded sha256")
    if sha256(ROOT / "research" / "benchmarks" / "checker_v2.py") != CANDIDATE_SHA:
        problems.append("checker_v2.py is not at the candidate's sha256")
    batch = json.loads(BATCH.read_text(encoding="utf-8"))
    stored = json.loads(RESULT.read_text(encoding="utf-8"))
    again = batch_score.score(batch, checker_v2.check_artifact, work_order.check_artifact)
    keep = ("id", "states_value", "v1_reads", "v2_reads", "view", "fault")
    if [{k: r.get(k) for k in keep} for r in again["items"]] != \
            [{k: r.get(k) for k in keep} for r in stored["items"]]:
        problems.append("recomputed item readings differ from the stored result")
    if again["summary"] != stored["summary"] or again["outcome"] != stored["outcome"]:
        problems.append("recomputed summary or outcome differs from the stored result")
    false_ids = again["summary"]["false_readings"]
    if sorted(CAUSES) != sorted(false_ids):
        problems.append(f"CAUSES covers {sorted(CAUSES)} but the false readings are {sorted(false_ids)}")
    by_id = {it["id"]: it for it in batch["items"]}
    rows = []
    for iid in false_ids:
        it = by_id[iid]
        hit = matched_line(it["check"]["any_of"], it["artifact"])
        if hit is None:
            problems.append(f"{iid}: no view matches, but the scorer recorded a reading")
            continue
        cause = CAUSES.get(iid)
        rows.append({"id": iid, "kind": it["check"]["kind"], "value": it["value"], "cause": cause,
                     "family": CAUSE_TEXT[cause][0] if cause in CAUSE_TEXT else None, **hit})
    unknown = sorted({c for c in CAUSES.values() if c not in CAUSE_TEXT})
    if unknown:
        problems.append(f"causes without a meaning: {unknown}")
    counts: dict[str, int] = {}
    families: dict[str, list[str]] = {"invented": [], "faithful": []}
    for iid in false_ids:
        c = CAUSES.get(iid, "?")
        counts[c] = counts.get(c, 0) + 1
        if c in CAUSE_TEXT:
            families[CAUSE_TEXT[c][0]].append(iid)
    s = again["summary"]
    not_read_false = [r["id"] for r in again["items"] if r["states_value"] is False and not r["v2_reads"]]
    missed_true = [r["id"] for r in again["items"] if r["states_value"] is True and not r["v2_reads"]]
    return {
        "schema": "tbs.exp-0035-views/0.1",
        "batch": {"file": str(BATCH.relative_to(ROOT)), "sha256": BATCH_SHA},
        "result": {"file": str(RESULT.relative_to(ROOT)), "scored_at": stored.get("scored_at"),
                   "outcome": stored.get("outcome")},
        "outcome": again["outcome"],
        "false_readings": len(false_ids),
        "false_readings_without_flagged": len([i for i in false_ids if i != FLAGGED]),
        "outcome_without_flagged": "failed" if [i for i in false_ids if i != FLAGGED]
        or s["contract_violations"] or s["faults"] else "passed",
        "flagged": FLAGGED,
        "states_value_false": s["states_value_false"],
        "false_items_not_read": not_read_false,
        "recovered": s["recovered"],
        "true_items_missed": missed_true,
        "contract_violations": s["contract_violations"],
        "faults": s["faults"],
        "causes": {k: {"family": fam, "count": counts.get(k, 0), "meaning": text}
                   for k, (fam, text) in CAUSE_TEXT.items()},
        "families": {k: {"count": len(v), "ids": v} for k, v in families.items()},
        "rows": rows,
        "problems": problems,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("--json", type=Path, help="also write the full report here")
    a = ap.parse_args(argv)
    rep = run()
    print(f"outcome {rep['outcome']} (stored {rep['result']['outcome']}, scored {rep['result']['scored_at']})")
    print(f"false readings {rep['false_readings']} of {rep['states_value_false']} false items; "
          f"without the flagged item {rep['flagged']}: {rep['false_readings_without_flagged']} "
          f"(outcome {rep['outcome_without_flagged']})")
    print(f"false items not read: {', '.join(rep['false_items_not_read']) or 'none'}")
    print(f"recovered {rep['recovered']['count']} of {rep['recovered']['of']}; "
          f"true items missed: {', '.join(rep['true_items_missed']) or 'none'}")
    print(f"contract violations {len(rep['contract_violations'])}, faults {len(rep['faults'])}")
    for k, v in rep["families"].items():
        print(f"family {k}: {v['count']} ({', '.join(v['ids'])})")
    for k, v in rep["causes"].items():
        print(f"cause {k} ({v['family']}): {v['count']}")
    for r in rep["rows"]:
        print(f"{r['id']} [{r['family']}/{r['cause']}] {r['view']} line {r['line']}: {r['source']!r} -> "
              f"{r['rendered']!r} (matched {r['match']!r})")
    for p in rep["problems"]:
        print(f"PROBLEM: {p}")
    if a.json:
        a.json.write_text(json.dumps(rep, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return 1 if rep["problems"] else 0


if __name__ == "__main__":
    sys.exit(main())
