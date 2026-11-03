"""EXP-0010 pilot analysis: are combine-heavy long threads off the ceiling for haiku?

Implements the rule in EXP-0010-combine-heavy-pilot.md. Confirmed and suspect questions and the
error rate are defined exactly as in EXP-0009 (``exp_0009.per_question`` and ``exp_0009.classify``
are reused). Only the threshold (10%) and the breakdowns are new:

- error rate by question class: kind, deep (4+ evidence strings) versus 3-fact combine,
  trap-carrying combine, and combine by answer type;
- false UNKNOWNs (a known answer given as UNKNOWN) and fabrications (a guess where gold is
  UNKNOWN) among the errors.

    python3 -m research.experiments.exp_0010 [--keep C01:q7 ...]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from research.benchmarks.paired_handoff import _is_unknown, load_tasks
from research.experiments import exp_0009 as base

DIR = Path(__file__).parent / "EXP-0010"
TASKS = Path(__file__).resolve().parents[1] / "benchmarks" / "paired_handoff_v3_combine_pilot" / "tasks.json"
REFERENCE = base.REFERENCE
TEST = base.TEST
GO_ERROR_RATE = 0.10
DEEP_EVIDENCE = 4


def key(task_id: str, qid: str) -> str:
    return f"{task_id.split('-')[0]}:{qid}"   # same key as exp_0009.per_question


def question_classes(tasks: list[dict[str, Any]]) -> dict[str, list[str]]:
    """task:qid -> the class labels it is counted under."""
    out: dict[str, list[str]] = {}
    for t in tasks:
        for q in t["questions"]:
            labels = [f"kind:{q['kind']}"]
            if q["kind"] == "combine":
                labels.append("combine:deep" if len(q.get("evidence", [])) >= DEEP_EVIDENCE
                              else "combine:3fact")
                if q.get("trap_evidence"):
                    labels.append("combine:trap")
                labels.append(f"combine:{q['type']}")
            out[key(t["id"], q["id"])] = labels
    return out


def analyse(runs: dict[str, list[dict[str, Any]]], tasks: list[dict[str, Any]],
            keep: set[str] = frozenset()) -> dict[str, Any]:
    ref = {m: base.per_question(runs[m]) for m in REFERENCE if m in runs}
    status = base.classify(ref)
    scored = {k for k, s in status.items() if s == "confirmed" or k in keep}
    classes = question_classes(tasks)
    out: dict[str, Any] = {"questions": len(status),
                           "confirmed": sum(s == "confirmed" for s in status.values()),
                           "suspect": sorted(k for k, s in status.items() if s == "suspect"),
                           "suspect_kept": sorted(keep & set(status)),
                           "scored": len(scored), "go_error_rate": GO_ERROR_RATE, "models": {}}
    for m, rows in runs.items():
        answers = []   # (key, correct, false_unknown, fabrication) for scored questions
        for r in rows:
            for q in r["per_question"]:
                k = key(r["task"], q["id"])
                if k not in scored:
                    continue
                ok = bool(q["correct"])
                fu = not ok and not q["unknown_gold"] and _is_unknown(q["answer"])
                answers.append((k, ok, fu, not ok and q["unknown_gold"]))
        wrong = [a for a in answers if not a[1]]
        by_class: dict[str, dict[str, Any]] = {}
        for k, ok, _, _ in answers:
            for label in classes.get(k, []):
                c = by_class.setdefault(label, {"answers": 0, "wrong": 0})
                c["answers"] += 1
                c["wrong"] += not ok
        for c in by_class.values():
            c["error_rate"] = round(c["wrong"] / c["answers"], 4)
        per_q: dict[str, int] = {}
        for k, *_ in wrong:
            per_q[k] = per_q.get(k, 0) + 1
        out["models"][m] = {
            "runs": len(rows), "errors": sum(bool(r["error"]) for r in rows),
            "parse_failures": sum(not r["parsed"] for r in rows),
            "answers": len(answers), "wrong": len(wrong),
            "error_rate": round(len(wrong) / max(1, len(answers)), 4),
            "false_unknowns": sum(a[2] for a in wrong), "fabrications": sum(a[3] for a in wrong),
            "by_class": dict(sorted(by_class.items())),
            "wrong_by_question": dict(sorted(per_q.items())),
        }
    if TEST in out["models"]:
        rate = out["models"][TEST]["error_rate"]
        out["decision"] = "go" if rate >= GO_ERROR_RATE else "no-go"
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--keep", nargs="*", default=[], help="suspect questions the review kept (task:qid)")
    a = ap.parse_args(argv)
    runs = {m: json.loads((DIR / f"{m}.json").read_text(encoding="utf-8"))["rows"]
            for m in (TEST, *REFERENCE) if (DIR / f"{m}.json").exists()}
    res = analyse(runs, load_tasks(TASKS), set(a.keep))
    print(json.dumps(res, indent=1))
    (DIR / "analysis.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
