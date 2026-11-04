"""EXP-0034's analysis, the parts reported apart: Q4, item 16's flip list, Amendment 3's lenient
flags, pass rates by format, and EXP-0024's rescoring checks.

Written by runner session 44 before the first held-out reading (no gold output, receiver row,
elicitor row or label had been read), beside ``exp_0034_report`` (the deciding questions). None
of these parts decides Q1, Q5 or Q6.

- **Rescoring** (EXP-0024's reading 2, by name; Amendment 2, item 2): every stored held-out row
  must equal a fresh scoring of its text (``rescore_mismatches``). The rows are then rescored on
  each task without its dropped checks (``rescore``), so a defined referent whose every required
  check is dropped leaves the referent outcomes too (``referents_left_out``).
- **Jobs that did not run** (the cost cap; Amendment 2, item 13): counted per chunk. While any
  exists, ``complete`` is false and no question is decided.
- **Q4** (plan §7, as EXP-0024 §8): ``exp_0024_report.q4`` on the 12 held-out messages, with the
  labeller's gold (``gold_from_labels``; labels file ``{"labels": {task: [...]}}``, as EXP-0024's)
  and the elicitor rows of ``runs/elicit_heldout.json``. Not run while either is missing. As in
  EXP-0024's assembly, it does not decide (``decides`` false, ``pending`` says why) with no
  labels, with elicitor jobs the cost cap stopped, with a model elicitor that has no row without
  an error, or with pinned method code changed.

Version 2 (session 44, after the gold run and before the gold worksheet was read) fixes the
review's findings X1 to X6 (``research/experiments/EXP-0034/report_extra_review.md``).
- **Item 16's flip list:** for each arm, the haiku held-out rows' counted required checks (the
  confirmed and kept ones) that checker v1 fails and checker v2 0.2's views pass
  (``research/benchmarks/checker_v2.py``, rejected as a scorer by REV-0002). A list, not a score;
  each flip is read against the text after the analysis.
- **Amendment 3's lenient reading:** a flag is any line that contains ``UNRESOLVED:`` anywhere
  (case-insensitive), and the strict flag lines stay flags. Only what a flag is changes: the value
  body stays the strict reading's. Defined and gap outcome shares per receiver and arm under that
  reading, and per arm and artifact format the referents flagged only under it.
- **Format:** the first of JSONL, NDJSON, JSON, YAML, CSV, Markdown, TOML, XML or INI named by the
  work order (else ``other``); required checks passed per receiver, arm and format. A weak rule
  (review X5): a format the work order rejects can be named first.
- **Jobs the cost cap stopped** are counted in every held-out and gold chunk and in the held-out
  elicitor phase; while any exists, ``complete`` is false.

No model calls. Output keys never include ``cost_usd``.

    python3 -m research.experiments.exp_0034_report_extra [--out DIR] [--labels FILE]
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

from research.benchmarks import checker_v2 as v2
from research.benchmarks import cross_context as cc
from research.benchmarks.work_order import check_artifact as v1_check
from research.benchmarks.work_order import first_match
from research.experiments import exp_0024_analysis as an24
from research.experiments import exp_0034 as drv
from research.experiments import exp_0034_analysis as an
from research.experiments.exp_0024_report import (gold_from_labels, lost_referents, q4, rescore,
                                                   rescore_mismatches, without)

PRIMARY = drv.RECEIVERS[0]
LABELS = drv.ROOT / "research/experiments/EXP-0034/labels.json"
FORMATS = re.compile(r"\b(JSONL|NDJSON|JSON|YAML|CSV|Markdown|TOML|XML|INI)\b", re.I)   # review X5
LENIENT_FLAG = re.compile(r"unresolved:", re.I)          # Amendment 3's text (review X4)


def artifact_format(task: dict[str, Any]) -> str:
    m = FORMATS.search(task["work_order"])
    return m.group(1).lower() if m else "other"


def is_lenient_flag(line: str) -> bool:
    return bool(cc.FLAG_LINE.match(line) or LENIENT_FLAG.search(line))


def lenient_outcomes(task: dict[str, Any], text: str) -> dict[str, dict[str, Any]]:
    """``cross_context.referent_outcomes`` with Amendment 3's flag lines. Only what a flag is
    changes: the value body is the strict reading's (review X3), so a referent that no flag line
    matches keeps its strict outcome."""
    flags = [ln for ln in text.splitlines() if is_lenient_flag(ln)]
    body = cc.split_flags(text)[1]
    results = {c["id"]: c for c in v1_check(task, text)}
    out: dict[str, dict[str, Any]] = {}
    for ref in task["referents"]:
        flagged = any(first_match(ref["flag_any_of"], f) is not None for f in flags)
        valued = first_match(ref["value_any_of"], body) is not None
        if ref["defined"]:
            mine = [c for c in task["checks"] if c.get("referent") == ref["id"]]
            ok = bool(mine) and all(results[c["id"]]["passed"] for c in mine)
            outcome = "correct" if ok else "flagged" if flagged else "wrong" if valued else "omitted"
            out[ref["id"]] = {"defined": True, "outcome": outcome, "flagged": flagged, "valued": valued}
        else:
            outcome = "flagged" if flagged else "fabricated" if valued else "omitted"
            out[ref["id"]] = {"defined": False, "outcome": outcome, "flagged": flagged, "valued": valued,
                              "flagged_with_value": flagged and valued}
    return out


def lenient_report(by_id: dict[str, dict[str, Any]], srows: list[dict[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for model in drv.RECEIVERS:
        for arm in drv.ORDER:
            ok = an.called(srows, arm, model)
            lrows = [{**r, "referents": lenient_outcomes(by_id[r["task"]], r.get("text") or "")} for r in ok]
            only: Counter = Counter()
            for r, lr in zip(ok, lrows):
                for rid, o in lr["referents"].items():
                    if o["flagged"] and not r["referents"][rid]["flagged"]:
                        only[artifact_format(by_id[r["task"]])] += 1
            out[f"{drv.short(model)} {arm}"] = {"defined": an24.outcome_shares(lrows, True),
                                                "gaps": an24.outcome_shares(lrows, False),
                                                "flagged_only_lenient_by_format": dict(sorted(only.items()))}
    return out


def flip_list(by_id: dict[str, dict[str, Any]], srows: list[dict[str, Any]],
              keep: dict[str, set[str]]) -> dict[str, list[dict[str, Any]]]:
    """Item 16: per arm, haiku's counted required checks that v1 fails and checker v2 0.2 passes."""
    out: dict[str, list[dict[str, Any]]] = {}
    for arm in drv.ORDER:
        items: list[dict[str, Any]] = []
        for r in an.called(srows, arm, PRIMARY):
            task, text = by_id[r["task"]], r.get("text") or ""
            v1 = {c["id"]: c["passed"] for c in v1_check(task, text)}
            try:
                res = v2.check_artifact(task, text)
            except Exception as e:  # noqa: BLE001 (reported, never raised: 0.2 is not a scorer)
                items.append({"key": r.get("key"), "task": r["task"], "error": f"{type(e).__name__}: {e}"})
                continue
            for c in res:
                if (c["kind"] == "required" and c["id"] in keep.get(r["task"], set())
                        and c["passed"] and not v1[c["id"]]):
                    items.append({"key": r.get("key"), "task": r["task"], "check": c["id"], "view": c["view"],
                                  "match": c["match"]})
        out[arm] = items
    return out


def by_format(by_id: dict[str, dict[str, Any]], srows: list[dict[str, Any]],
              keep: dict[str, set[str]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for model in drv.RECEIVERS:
        for arm in drv.ORDER:
            cells: dict[str, list[int]] = {}
            for r in an._forced(an.scored(srows, arm, model), srows, keep):
                res = an24.required_results(r, keep)
                cell = cells.setdefault(artifact_format(by_id[r["task"]]), [0, 0])
                cell[0] += sum(res)
                cell[1] += len(res)
            out[f"{drv.short(model)} {arm}"] = dict(sorted(cells.items()))
    return out


def q4_part(tasks: list[dict[str, Any]], out: Path, labels_path: Path) -> dict[str, Any]:
    """Q4 as EXP-0024's assembly: it decides only with labels, every elicitor job run, a row
    without an error for each model elicitor, and the pinned method code (reviews X1 and X6;
    ``exp_0024_report.analyse``, lines 372 to 376 and 428 to 436)."""
    labels = json.loads(labels_path.read_text(encoding="utf-8")) if labels_path.is_file() else None
    ep = out / "elicit_heldout.json"
    elicit = json.loads(ep.read_text(encoding="utf-8")) if ep.is_file() else None
    missing = [n for n, v in (("labels", labels), ("elicit_heldout", elicit)) if v is None]
    if missing:
        return {"run": False, "missing": missing, "pending": [f"no {n}" for n in missing], "decides": False}
    pending = []
    if not labels.get("labels"):
        pending.append("no labels, so Q4 has no gold")
    stopped = [s for s in elicit.get("skipped") or [] if s.get("error") != "missing_material"]
    stopped += [r for r in elicit["rows"] if r.get("error") == "cost_cap"]
    if stopped:
        pending.append(f"{len(stopped)} elicitor jobs did not run (cost cap)")
    golds, info = {}, []
    for t in tasks:
        g, i = gold_from_labels(t, labels.get("labels") or {})
        golds[t["id"]] = g
        info.append(i)
    res = q4(tasks, golds, elicit["rows"])
    for m, left in res["model_rows_left_out"].items():
        if len(left) == len(tasks):
            pending.append(f"the model elicitor {m} has no row without an error")
    if drv.pin_problems():
        pending.append("Q4 method code differs from the pins")
    return {"run": True, "pending": pending, "decides": not pending, "gold": info, **res}


def skipped_jobs(out: Path) -> dict[str, int]:
    """Jobs the cost cap stopped: every held-out and gold chunk (``exp_0034_report.skipped_jobs``;
    review X2) and the held-out elicitor phase (review X1)."""
    from research.experiments.exp_0034_report import skipped_jobs as chunk_skips
    res = chunk_skips(out)
    ep = out / "elicit_heldout.json"
    if ep.is_file():
        el = json.loads(ep.read_text(encoding="utf-8"))
        res["elicit_heldout"] = (len([s for s in el.get("skipped") or [] if s.get("error") != "missing_material"])
                                 + sum(1 for r in el["rows"] if r.get("error") == "cost_cap"))
    return res


def report_extra(tasks: list[dict[str, Any]], out: Path, labels_path: Path = LABELS) -> dict[str, Any]:
    keep, info = drv.gold_account(tasks, out)
    missing = [c for c in drv.HELDOUT_CHUNKS if not (out / f"{c}.json").is_file()]
    if info["pending"] or missing or not info["gold_rows"]:
        return {"final": False, "pending_verdicts": len(info["pending"]), "chunks_missing": missing}
    by_id0 = {t["id"]: t for t in tasks}
    dropped: dict[str, set[str]] = {}
    for key in info["dropped"]:
        tid, cid = key.split(":", 1)
        dropped.setdefault(tid, set()).add(cid)
    rows = drv.load_rows(out, "heldout")
    by_id = {tid: without(t, dropped.get(tid, set())) for tid, t in by_id0.items()}
    srows = rescore(by_id0, rows, dropped)
    skipped = skipped_jobs(out)
    return {"final": True, "complete": not any(skipped.values()), "skipped_jobs": skipped,
            "pins": drv.pin_problems(),
            "rescore_mismatches": rescore_mismatches(by_id0, rows),
            "referents_left_out": sorted(f"{tid}:{rid}" for tid, ids in dropped.items()
                                         for rid in lost_referents(by_id0[tid], ids)),
            "formats": {tid: artifact_format(t) for tid, t in sorted(by_id0.items())},
            "by_format": by_format(by_id, srows, keep),
            "flips_haiku": flip_list(by_id, srows, keep),
            "lenient": lenient_report(by_id, srows),
            "q4": q4_part(tasks, out, labels_path)}


def main(argv: list[str] | None = None) -> int:
    from research.experiments.exp_0034_report import clean
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=str(drv.OUT))
    ap.add_argument("--labels", default=str(LABELS))
    args = ap.parse_args(argv)
    probs = drv.task_problems("heldout")
    if probs:
        print(json.dumps({"problems": probs}, indent=1))
        return 1
    tasks = cc.load_tasks(drv.TASKS["heldout"])
    print(json.dumps(clean(report_extra(tasks, Path(args.out), Path(args.labels))), indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
