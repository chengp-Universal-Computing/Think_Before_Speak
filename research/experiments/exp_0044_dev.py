"""EXP-0044's dev run, summarised for the record and the pipeline review (plan §7, steps 3 and 5).

Written by runner session 59 on 2026-11-04, after the dev run and before the driver and the
analysis code are registered (step 5a). It reads only what the driver wrote for the dev tasks
(the dev chunks and the dev senders' and writers' records under
``research/experiments/EXP-0044/runs``), the spend file and the frozen dev task file. It opens no
held-out file and makes no model call. It prints:

- per receiver and arm, in EXP-0044's order: rows, errors, missing-material rows, required checks
  passed (micro), mean CLI input and output tokens, dollars and seconds, and the models reported;
- per task, receiver and arm: required checks passed out of required;
- the registered analysis functions of ``exp_0044_analysis`` (Q9, Q9L, Q1, Q5r, Q5v2, Q6r, Q6v2,
  Q9c's carried split and P16's missing jobs) on the dev rows, every required check counted
  (``keep=None``), with the task ids renamed ``H`` + id because the reused EXP-0034 analysis counts
  ``H`` tasks only. This is the plan's test of the analysis code on the dev run. **Dev is never
  pooled, and nothing here decides anything** (2 tasks, fewer than ``MIN_TASKS``);
- the material: the driver's ``material_report`` counts, S, S$ and W$
  (``exp_0034.material_costs``), and the spend file's total against the sum of its entries and
  of the records' rows.

No key is named ``cost_usd`` or ``total_cost_usd`` in the output, so a saved summary is not read
as model calls by ``research.experiments.call_costs``.

    python3 -m research.experiments.exp_0044_dev [--out DIR]
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from research.benchmarks import cross_context as cc
from research.experiments import exp_0034_analysis as an34
from research.experiments import exp_0044 as drv
from research.experiments import exp_0044_analysis as an
from research.experiments.exp_0024_analysis import pass_rate

base = drv.base
COST_KEYS = ("cost_usd", "total_cost_usd")


def _mean(xs: list[float]) -> float | None:
    return round(sum(xs) / len(xs), 4) if xs else None


def by_arm(rows: list[dict[str, Any]], arms: tuple[str, ...] = drv.ORDER) -> dict[str, Any]:
    """Per receiver and arm, in the driver's order (``exp_0034_dev.by_arm`` with EXP-0044's arms)."""
    out: dict[str, Any] = {}
    for model in drv.RECEIVERS:
        for arm in arms:
            rs = [r for r in rows if r["model"] == model and r["arm"] == arm]
            ok = [r for r in rs if not r.get("error")]
            counted = ok + [r for r in rs if r.get("error") == drv.MISSING]
            rate, n = pass_rate(an34._forced(counted, rows, None), None) if counted else (float("nan"), 0)
            out[f"{base.short(model)} {arm}"] = {
                "rows": len(rs), "errors": sum(1 for r in rs if r.get("error") and r.get("error") != drv.MISSING),
                "missing": sum(1 for r in rs if r.get("error") == drv.MISSING),
                "required_passed": None if n == 0 else round(rate, 4), "required_checks": n,
                "input_tokens": _mean([r["input_tokens"] for r in ok]),
                "output_tokens": _mean([r["output_tokens"] for r in ok]),
                "usd": _mean([r["cost_usd"] for r in rs if "cost_usd" in r]),
                "seconds": _mean([r["seconds"] for r in ok if "seconds" in r]),
                "models": sorted({m for r in rs for m in r.get("models_reported", [])})}
    return out


def by_task(rows: list[dict[str, Any]], arms: tuple[str, ...] = drv.ORDER) -> dict[str, Any]:
    out: dict[str, Any] = defaultdict(dict)
    for r in sorted(rows, key=lambda r: (r["task"], drv.RECEIVERS.index(r["model"]), arms.index(r["arm"]))):
        req = [c["passed"] for c in r["checks"] if c["kind"] == "required"]
        cell = "missing" if r.get("error") == drv.MISSING else ("error" if r.get("error") else f"{sum(req)}/{len(req)}")
        out[r["task"]][f"{base.short(r['model'])} {r['arm']}"] = cell
    return dict(out)


def renamed(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Dev rows with ``H`` + id, so the analysis (which counts ``H`` tasks only) runs on them."""
    return [{**r, "task": "H" + r["task"]} for r in rows]


def no_cost_keys(obj: Any) -> Any:
    """The same value with every ``cost_usd`` or ``total_cost_usd`` key renamed ``<key>_value``."""
    if isinstance(obj, dict):
        return {(f"{k}_value" if k in COST_KEYS else k): no_cost_keys(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [no_cost_keys(v) for v in obj]
    return obj


def analysis_check(rows: list[dict[str, Any]], tasks: list[dict[str, Any]], out_dir: Path,
                   v2: bool = True) -> dict[str, Any]:
    """The registered analysis functions on the renamed dev rows, every required check counted."""
    rr = renamed(rows)
    tt = [{**t, "id": "H" + t["id"]} for t in tasks]
    ids = [t["id"] for t in tt]
    mats = {"H" + tid: m for tid, m in an.materials(tasks, out_dir, v2).items()}
    arms_c = an.CARRIED_ARMS if v2 else ("3", "3L", "3S")
    pk = an.packet_table(tt, mats, arms_c)
    s = base.material_costs(out_dir, tasks, "sender")
    w = base.material_costs(out_dir, tasks, "writer")
    apart = ["H" + t for t in base.models_apart(out_dir, tasks)]
    res: dict[str, Any] = {"tasks": ids, "packets": pk}
    for model in drv.RECEIVERS:
        q: dict[str, Any] = {
            "q1": an.q1(rr, model),
            "q5r": an.q5(rr, model, "3S", s["mean_tokens"], s["mean_usd"]),
            "q6r": an.q6(rr, model, "3S", s["mean_usd"], w["mean_usd"], bootstrap=False, apart=apart)}
        if v2:
            q["q9"] = an.q9(rr, model, pk, None, "3S2", "3S", an.identical_tasks(mats, "3S2", "3S"), tt,
                            an.packetless_tasks(mats, "3S2", "3S"))
            q["q9L"] = an.q9(rr, model, pk, None, "3L2", "3L", an.identical_tasks(mats, "3L2", "3L"), tt,
                             an.packetless_tasks(mats, "3L2", "3L"))
            q["q5v2"] = an.q5(rr, model, "3S2", s["mean_tokens"], s["mean_usd"])
            q["q6v2"] = an.q6(rr, model, "3S2", s["mean_usd"], w["mean_usd"], bootstrap=False, apart=apart)
        q["carried"] = an.carried_split(tt, rr, None, mats, model, arms_c)
        qs = {k: arms for k, arms in an.QUESTION_ARMS.items() if v2 or not set(arms) & set(drv.V2_ARMS)}
        q["missing_jobs"] = {k: an.missing_jobs(rr, arms, model, ids, drv.REPEATS["dev"]) for k, arms in qs.items()}
        res[base.short(model)] = q
    return res


def spend_check(out_dir: Path, tasks: list[dict[str, Any]], chunks: tuple[str, ...] = drv.DEV_CHUNKS) -> dict[str, Any]:
    """The spend file's cap, its total against the sum of its entries, and the dev run's entries
    (``sender:<id>``, ``writer:<id>`` and the dev chunks) against the dev records' rows. The
    held-out run adds entries later, so only the dev part is fixed once the dev run is done."""
    sp = json.loads((out_dir / "spend.json").read_text(encoding="utf-8"))
    rows_usd = 0.0
    for t in tasks:
        for kind in ("sender", "writer"):
            rows_usd += sum(r["cost_usd"] for r in base._record(out_dir, kind, t["id"])["rows"])
    for c in chunks:
        rows_usd += sum(r.get("cost_usd") or 0.0 for r in json.loads((out_dir / f"{c}.json").read_text(encoding="utf-8"))["rows"])
    labels = {f"{k}:{t['id']}" for t in tasks for k in ("sender", "writer")} | set(chunks)
    dev = [p for p in sp["phases"] if p.get("phase") in labels]
    return {"cap_usd": sp.get("cap_usd"), "total_usd": sp["total_usd"],
            "entries": len(sp["phases"]), "entries_usd": round(sum(p["usd"] for p in sp["phases"]), 6),
            "dev_entries": sorted(p["phase"] for p in dev), "dev_entries_usd": round(sum(p["usd"] for p in dev), 6),
            "dev_rows_usd": round(rows_usd, 6)}


def summary(out_dir: Path, tasks: list[dict[str, Any]]) -> dict[str, Any]:
    rows = base.load_rows(out_dir, "dev")
    v2 = not drv.no_v2_noted()
    s = base.material_costs(out_dir, tasks, "sender")
    w = base.material_costs(out_dir, tasks, "writer")
    arms = drv.arms_for(v2)
    return no_cost_keys({
        "rows": len(rows), "v2_arms": v2, "arms_recorded": {c: json.loads((out_dir / f"{c}.json").read_text(
            encoding="utf-8")).get("arms") for c in drv.DEV_CHUNKS},
        "by_arm": by_arm(rows, arms), "by_task": by_task(rows, arms),
        "material": drv.material_report(tasks, out_dir, v2, check=an.v2_file_problems),
        "sender_costs": s, "writer_costs": w, "models_apart": base.models_apart(out_dir, tasks),
        "spend": spend_check(out_dir, tasks), "analysis_check": analysis_check(rows, tasks, out_dir, v2)})


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=str(drv.OUT))
    args = ap.parse_args(argv)
    probs = drv.task_problems("dev") + drv.pin_problems()
    if probs:
        print(json.dumps({"problems": probs}, indent=1))
        return 1
    tasks = cc.load_tasks(drv.TASKS["dev"])
    print(json.dumps(summary(Path(args.out), tasks), indent=1, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
