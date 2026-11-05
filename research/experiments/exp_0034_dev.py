"""EXP-0034's dev run, summarised for the pipeline review (plan §6 order step 3; Amendment 2, items 3 and 13).

Written by runner session 43. It reads only what the driver wrote for the dev tasks (the dev
chunks and the dev senders' and writers' records under ``research/experiments/EXP-0034/runs``)
and the frozen dev task file, and prints:

- per receiver and arm: rows, errors, missing-material rows, required checks passed (micro),
  mean CLI input and output tokens, dollars and seconds, and the models reported;
- per task, receiver and arm: required checks passed out of required;
- the registered analysis functions (``exp_0034_analysis.q1``, ``q5`` and ``q6``) on the dev rows
  with their task ids renamed ``H`` + id, as the pipeline check Amendment 2 item 3 asks for. Dev is
  never pooled, and nothing here decides anything;
- the material: plan §9's counts (``exp_0034.material_report``) and S, S$ and W$
  (``exp_0034.material_costs``).

No model calls happen in this module.

    python3 -m research.experiments.exp_0034_dev [--out DIR]
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from research.benchmarks import cross_context as cc
from research.experiments import exp_0034 as drv
from research.experiments import exp_0034_analysis as an
from research.experiments.exp_0024_analysis import pass_rate


def _mean(xs: list[float]) -> float | None:
    return round(sum(xs) / len(xs), 4) if xs else None


def by_arm(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Per receiver and arm, in the driver's order."""
    out: dict[str, Any] = {}
    for model in drv.RECEIVERS:
        for arm in drv.ORDER:
            rs = [r for r in rows if r["model"] == model and r["arm"] == arm]
            ok = [r for r in rs if not r.get("error")]
            counted = ok + [r for r in rs if r.get("error") == drv.MISSING]
            rate, n = pass_rate(an._forced(counted, rows, None), None) if counted else (float("nan"), 0)
            out[f"{drv.short(model)} {arm}"] = {
                "rows": len(rs), "errors": sum(1 for r in rs if r.get("error") and r.get("error") != drv.MISSING),
                "missing": sum(1 for r in rs if r.get("error") == drv.MISSING),
                "required_passed": None if n == 0 else round(rate, 4), "required_checks": n,
                "input_tokens": _mean([r["input_tokens"] for r in ok]),
                "output_tokens": _mean([r["output_tokens"] for r in ok]),
                "usd": _mean([r["cost_usd"] for r in rs if "cost_usd" in r]),
                "seconds": _mean([r["seconds"] for r in ok if "seconds" in r]),
                "models": sorted({m for r in rs for m in r.get("models_reported", [])})}
    return out


def by_task(rows: list[dict[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = defaultdict(dict)
    for r in sorted(rows, key=lambda r: (r["task"], drv.RECEIVERS.index(r["model"]), drv.ORDER.index(r["arm"]))):
        req = [c["passed"] for c in r["checks"] if c["kind"] == "required"]
        cell = "missing" if r.get("error") == drv.MISSING else ("error" if r.get("error") else f"{sum(req)}/{len(req)}")
        out[r["task"]][f"{drv.short(r['model'])} {r['arm']}"] = cell
    return dict(out)


def renamed(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Dev rows with ``H`` + id, so the analysis (which counts ``H`` tasks only) runs on them."""
    return [{**r, "task": "H" + r["task"]} for r in rows]


def analysis_check(rows: list[dict[str, Any]], s: dict[str, Any], w: dict[str, Any]) -> dict[str, Any]:
    rr = renamed(rows)
    out = {}
    for model in drv.RECEIVERS:
        q1 = an.q1(rr, model)
        q5 = an.q5(rr, model, s["mean_tokens"], s["mean_usd"])
        q6 = an.q6(rr, model, s["mean_usd"], w["mean_usd"], bootstrap=False)
        out[drv.short(model)] = {
            "q1": {k: q1[k] for k in ("success_a", "success_b", "pooled_diff", "per_task_diff", "token_ratio",
                                       "conditions", "yes", "decides")},
            # "cost_usd" is renamed: the call-cost audit reads that key as a model call
            "q5": {**{k: q5[k] for k in ("success_a", "success_b", "conditions", "yes", "cost_tokens", "arm2_tokens",
                                         "m_star_tokens", "arm2_usd", "m_star_usd")},
                   "usd_per_message": q5["cost_usd"]},
            "q6": {k: q6.get(k) for k in ("success_a", "success_b", "pooled_diff", "matched", "cost", "cost_m1",
                                           "higher_success", "m_star_usd")}}
    return out


def summary(out_dir: Path, tasks: list[dict[str, Any]]) -> dict[str, Any]:
    rows = drv.load_rows(out_dir, "dev")
    s = drv.material_costs(out_dir, tasks, "sender")
    w = drv.material_costs(out_dir, tasks, "writer")
    return {"rows": len(rows), "by_arm": by_arm(rows), "by_task": by_task(rows),
            "material": drv.material_report(tasks, out_dir),
            "sender_costs": s, "writer_costs": w, "models_apart": drv.models_apart(out_dir, tasks),
            "analysis_check": analysis_check(rows, s, w)}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=str(drv.OUT))
    args = ap.parse_args(argv)
    probs = drv.task_problems("dev")
    if probs:
        print(json.dumps({"problems": probs}, indent=1))
        return 1
    tasks = cc.load_tasks(drv.TASKS["dev"])
    print(json.dumps(summary(Path(args.out), tasks), indent=1, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
