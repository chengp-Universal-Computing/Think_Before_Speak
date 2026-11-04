"""EXP-0011 pilot analysis: does removing the input cue take haiku off the ceiling?

Implements the rule in EXP-0011-cue-ablation.md:

- the uncued runs (EXP-0011/{haiku,sonnet,opus}.json on the cue-ablated file) are analysed with
  ``exp_0010.analyse``: the same confirmed and suspect rule, the same 10% go threshold on haiku
  over all scored questions, and the same breakdowns;
- the concurrent cued control (EXP-0011/haiku_cued.json, on the unchanged EXP-0010 file) is
  compared per combine question. The comparison counts questions where haiku made more errors
  uncued than cued, and the reverse, with an exact sign test.

    python3 -m research.experiments.exp_0011 [--keep C01:q7 ...]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from research.benchmarks.paired_handoff import load_tasks, sign_test
from research.experiments import exp_0009 as base
from research.experiments import exp_0010 as e10

DIR = Path(__file__).parent / "EXP-0011"
TASKS = Path(__file__).resolve().parents[1] / "benchmarks" / "paired_handoff_v3_cue_ablation" / "tasks.json"


def cue_comparison(uncued: list[dict[str, Any]], cued: list[dict[str, Any]],
                   combine_keys: list[str]) -> dict[str, Any]:
    u, c = base.per_question(uncued), base.per_question(cued)
    per_q = {k: {"uncued_wrong": sum(not f for f in u.get(k, [])), "uncued_answers": len(u.get(k, [])),
                 "cued_wrong": sum(not f for f in c.get(k, [])), "cued_answers": len(c.get(k, []))}
             for k in sorted(combine_keys)}
    more = sum(v["uncued_wrong"] > v["cued_wrong"] for v in per_q.values())
    fewer = sum(v["uncued_wrong"] < v["cued_wrong"] for v in per_q.values())
    tot = lambda f: sum(v[f] for v in per_q.values())
    return {"combine_questions": len(per_q),
            "uncued_wrong": tot("uncued_wrong"), "uncued_answers": tot("uncued_answers"),
            "cued_wrong": tot("cued_wrong"), "cued_answers": tot("cued_answers"),
            "questions_more_errors_uncued": more, "questions_fewer_errors_uncued": fewer,
            "sign_test_p": round(sign_test(more, fewer), 4),
            "per_question": {k: v for k, v in per_q.items() if v["uncued_wrong"] or v["cued_wrong"]}}


def analyse(runs: dict[str, list[dict[str, Any]]], cued: list[dict[str, Any]], tasks: list[dict[str, Any]],
            keep: set[str] = frozenset()) -> dict[str, Any]:
    res = e10.analyse(runs, tasks, keep)
    status = base.classify({m: base.per_question(runs[m]) for m in e10.REFERENCE if m in runs})
    scored = {k for k, s in status.items() if s == "confirmed" or k in keep}
    classes = e10.question_classes(tasks)
    combine = [k for k in scored if "kind:combine" in classes.get(k, [])]
    if cued and e10.TEST in runs:
        res["cue_comparison"] = cue_comparison(runs[e10.TEST], cued, combine)
        c = base.per_question(cued)
        res["cued_control_all_questions"] = {"answers": sum(len(v) for v in c.values()),
                                             "wrong": sum(not f for v in c.values() for f in v)}
    return res


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--keep", nargs="*", default=[], help="suspect questions the review kept (task:qid)")
    a = ap.parse_args(argv)
    runs = {m: json.loads((DIR / f"{m}.json").read_text(encoding="utf-8"))["rows"]
            for m in (e10.TEST, *e10.REFERENCE) if (DIR / f"{m}.json").exists()}
    cued_path = DIR / "haiku_cued.json"
    cued = json.loads(cued_path.read_text(encoding="utf-8"))["rows"] if cued_path.exists() else []
    res = analyse(runs, cued, load_tasks(TASKS), set(a.keep))
    print(json.dumps(res, indent=1))
    (DIR / "analysis.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
