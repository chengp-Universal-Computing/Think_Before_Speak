"""EXP-0034's analysis assembly: the registered questions on the held-out rows.

Written by runner session 44 before the first held-out reading: before the gold worksheet was
read and before any held-out receiver call. It wires the registered functions
(``exp_0034_analysis``, version 2) to the registered inputs and adds nothing that decides
(Amendment 2, items 2 to 11, 18, 20 and 23; the handoff of session 43, "Next", step 7):

- **keep** is the confirmed and kept required checks (``exp_0034.gold_account``). While a suspect
  check has no verdict, a gold run is missing or lacks a task, or a held-out chunk is missing, only
  the account is printed and nothing about the receivers (EXP-0024's rule, section 7).
- **rows** are ``exp_0034.load_rows(out, "heldout")``, missing-material rows included. A row of a
  task not in the task file is refused. The rows are rescored on each task without its dropped
  checks (``exp_0024_report.rescore``; EXP-0024's reading 2), so a defined referent whose every
  required check is dropped leaves the referent outcomes too.
- **Not final** (computed, but nothing decided; EXP-0024's reading 3) while a job the cost cap
  stopped exists in any held-out or gold chunk, or a stored row differs from a fresh scoring of
  its text (``rescore_mismatches``). ``pending`` says why.
- **S and S$** are ``material_costs(out, tasks, "sender")``'s means; **W$** is the writers' mean.
  **apart** is ``models_apart`` (item 10).
- **Q1** (haiku) and **Q1s** (sonnet) are ``q1`` with ``keep``. Q1s is also reported on every
  required check and on the opus-confirmed checks only (item 11); neither decides.
- **Q5** and **Q6** are ``q5`` and ``q6``. Haiku decides both (plan §7). Sonnet's are reported as
  the second receiver.
- **Reported, not deciding:** arm 3's token ratio to arm 2 net of arm 1's mean input tokens
  (item 18); per task, arm 3S's and arm 5's words and receiver tokens beside B (item 9); every
  rate by receiver, arm and task with the defined and gap outcome shares, tokens, dollars and
  seconds (plan §7); each arm's carried share, and its pass rates on carried and not-carried
  values (item 20).

In ``exp_0034_report_extra`` instead: Q4, item 16's flip list, Amendment 3's lenient flag reading
and the pass rates by artifact format.

Version 2 (session 44, after the gold run and before the gold worksheet was read) fixes the
review's findings R1 to R6 (``research/experiments/EXP-0034/report_review.md``).

No model calls happen here. Output keys never include ``cost_usd`` (the call-cost audit reads that
key as a model call): ``q5``'s is renamed ``usd_per_message``.

    python3 -m research.experiments.exp_0034_report [--out DIR] > research/experiments/EXP-0034/analysis_heldout.json
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

from research.benchmarks import cross_context as cc
from research.experiments import exp_0024_analysis as an24
from research.experiments import exp_0024_runs as runs
from research.experiments import exp_0034 as drv
from research.experiments import exp_0034_analysis as an
from research.experiments.exp_0024_report import gold_status, rescore, rescore_mismatches

PRIMARY, SECOND = drv.RECEIVERS
OPUS = "claude-opus-5-5"
MAT_ARMS = ("2", "3", "3L", "3S", "5")


def clean(x: Any) -> Any:
    """JSON-safe: NaN is None, sets are sorted lists, floats have 6 decimals, ``cost_usd`` is renamed."""
    if isinstance(x, float):
        return None if math.isnan(x) else round(x, 6)
    if isinstance(x, dict):
        return {("usd_per_message" if k == "cost_usd" else str(k)): clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [clean(v) for v in x]
    if isinstance(x, set):
        return sorted(clean(v) for v in x)
    return x


def opus_keep(tasks: list[dict[str, Any]], gold_rows: list[dict[str, Any]]) -> dict[str, set[str]]:
    """The required checks the opus gold run passes (item 11's reading of Q1s; not deciding)."""
    status = gold_status(tasks, [r for r in gold_rows if r.get("model") == OPUS])
    keep: dict[str, set[str]] = {t["id"]: set() for t in tasks}
    for k, s in status.items():
        if s == "confirmed":
            tid, cid = k.split(":", 1)
            keep[tid].add(cid)
    return keep


def net_ratio(rows: list[dict[str, Any]], receiver: str) -> dict[str, Any]:
    """Item 18: (arm 3 - arm 1) / (arm 2 - arm 1) over mean input tokens; reported, not deciding."""
    t = {a: an._mean([r["input_tokens"] for r in an.called(rows, a, receiver)]) for a in ("1", "2", "3")}
    den = t["2"] - t["1"]
    ratio = (t["3"] - t["1"]) / den if not an._nan(den, t["3"]) and den > 0 else float("nan")
    return {"arm1_tokens": t["1"], "arm2_tokens": t["2"], "arm3_tokens": t["3"], "net_ratio": ratio}


def _required(rows: list[dict[str, Any]], keep: dict[str, set[str]] | None) -> list[int]:
    res = [p for r in rows for p in an24.required_results(r, keep)]
    return [sum(res), len(res)]


def cell(rows: list[dict[str, Any]], arm: str, model: str, keep: dict[str, set[str]] | None,
         all_rows: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """One receiver and arm over ``rows``: missing material counted as failed (item 4); outcome
    shares, tokens and seconds over called rows; dollars over every row that made a call."""
    all_rows = rows if all_rows is None else all_rows
    rs = an.rows_for(rows, arm, model)
    ok = an.called(rows, arm, model)
    spent = an.spent(rows, arm, model)
    return {"rows": len(rs), "errors": an.errors(rows, arm, model),
            "missing": sum(1 for r in rs if r.get("error") == an.MISSING),
            "required_passed": _required(an._forced(an.scored(rows, arm, model), all_rows, keep), keep),
            "defined": an24.outcome_shares(ok, True), "gaps": an24.outcome_shares(ok, False),
            "input_tokens_mean": an._mean([r["input_tokens"] for r in ok]),
            "output_tokens_mean": an._mean([r["output_tokens"] for r in ok]),
            "usd_sum": sum(float(r.get("cost_usd") or 0.0) for r in spent),
            "usd_mean": an._mean([float(r.get("cost_usd") or 0.0) for r in spent]),
            "seconds_mean": an._mean([r["seconds"] for r in ok if "seconds" in r]),
            "models_reported": sorted({m for r in rs for m in r.get("models_reported", [])})}


def by_arm(rows: list[dict[str, Any]], keep: dict[str, set[str]] | None) -> dict[str, Any]:
    """Per receiver and arm, held-out G0 rows."""
    return {f"{drv.short(m)} {a}": cell(rows, a, m, keep) for m in drv.RECEIVERS for a in drv.ORDER}


def by_task(rows: list[dict[str, Any]], keep: dict[str, set[str]] | None) -> dict[str, Any]:
    """Per task, receiver and arm: the same cells as ``by_arm`` (review R6)."""
    tasks = sorted({r["task"] for r in rows if str(r["task"]).startswith(an.HELDOUT_PREFIX)})
    return {t: {f"{drv.short(m)} {a}": cell([r for r in rows if r["task"] == t], a, m, keep, rows)
                for m in drv.RECEIVERS for a in drv.ORDER} for t in tasks}


def materials(tasks: list[dict[str, Any]], out: Path) -> dict[str, dict[str, str | None]]:
    """Each arm's receiver material per task (None when arm 3S's or arm 5's was not accepted)."""
    senders, writers = drv.load_material(out, tasks)
    mats: dict[str, dict[str, str | None]] = {}
    for t in tasks:
        m: dict[str, str | None] = {}
        for arm in MAT_ARMS:
            try:
                m[arm] = drv.material(t, arm, workspace=senders.get(t["id"]), digest=writers.get(t["id"]))
            except LookupError:
                m[arm] = None
        mats[t["id"]] = m
    return mats


def carried_split(tasks: list[dict[str, Any]], rows: list[dict[str, Any]], keep: dict[str, set[str]] | None,
                  mats: dict[str, dict[str, str | None]], receiver: str) -> dict[str, Any]:
    """Item 20: per arm, the counted required values its own material carries, and its passes on
    carried and not-carried values (scored rows only; missing material carries nothing)."""
    out: dict[str, Any] = {}
    for arm in MAT_ARMS:
        counted = {t["id"]: {c["id"] for c in t["checks"] if c["kind"] == "required"
                             and (keep is None or c["id"] in keep.get(t["id"], set()))} for t in tasks}
        carried = {t["id"]: (set(runs.carried(t, mats[t["id"]][arm])) if mats[t["id"]][arm] else set()) & counted[t["id"]]
                   for t in tasks}
        acc = {"carried": [0, 0], "not_carried": [0, 0]}
        for r in an._forced(an.scored(rows, arm, receiver), rows, keep):
            for c in r["checks"]:
                if c["kind"] != "required" or c["id"] not in counted.get(r["task"], set()):
                    continue
                side = acc["carried" if c["id"] in carried[r["task"]] else "not_carried"]
                side[0] += bool(c["passed"])
                side[1] += 1
        out[arm] = {"carried": [sum(len(v) for v in carried.values()), sum(len(v) for v in counted.values())],
                    "passed": acc}
    return out


def per_task_sizes(tasks: list[dict[str, Any]], rows: list[dict[str, Any]],
                   mats: dict[str, dict[str, str | None]]) -> dict[str, Any]:
    """Item 9: per task, B, arm 3S's and arm 5's words, and their mean receiver input tokens."""
    out = {}
    for t in tasks:
        tid = t["id"]
        cell: dict[str, Any] = {"B": drv.budget(t)}
        for arm in ("3S", "5"):
            text = mats[tid][arm]
            cell[f"words_{arm}"] = len(text.split()) if text else None
            for model in drv.RECEIVERS:
                toks = [r["input_tokens"] for r in an.called(rows, arm, model) if r["task"] == tid]
                cell[f"tokens_{arm}_{drv.short(model)}"] = an._mean(toks)
        out[tid] = cell
    return out


def chunks_missing(out: Path) -> list[str]:
    return [c for c in drv.HELDOUT_CHUNKS if not (out / f"{c}.json").is_file()]


def _chunk(out: Path, name: str) -> dict[str, Any]:
    return json.loads((out / f"{name}.json").read_text(encoding="utf-8"))


def gold_problems(tasks: list[dict[str, Any]], out: Path) -> list[str]:
    """Review R2: both gold runs exist, each with one row per task (errored rows included, as
    EXP-0024's gold check reads them)."""
    ids = sorted(t["id"] for t in tasks)
    probs = []
    for m in drv.GOLD_MODELS:
        name = f"gold/{drv.short(m)}"
        if not (out / f"{name}.json").is_file():
            probs.append(f"no gold run with {m}")
            continue
        got = sorted(r["task"] for r in _chunk(out, name)["rows"])
        if got != ids:
            probs.append(f"{name} has rows for {got}, not one per task")
    return probs


def skipped_jobs(out: Path) -> dict[str, int]:
    """Review R1: per held-out and gold chunk, the jobs that did not run (the cost cap)."""
    names = list(drv.HELDOUT_CHUNKS) + [f"gold/{drv.short(m)}" for m in drv.GOLD_MODELS]
    return {n: len(_chunk(out, n).get("skipped") or []) for n in names if (out / f"{n}.json").is_file()}


def report(tasks: list[dict[str, Any]], out: Path) -> dict[str, Any]:
    by_id = {t["id"]: t for t in tasks}
    keep, info = drv.gold_account(tasks, out)
    account = {k: info[k] for k in ("required", "confirmed", "suspect", "kept", "dropped", "pending",
                                    "gold_rows", "gold_errors", "gold_rows_by_label")}
    missing = chunks_missing(out)
    gprobs = gold_problems(tasks, out)
    if info["pending"] or missing or gprobs:
        return {"final": False, "gold": account, "gold_problems": gprobs, "chunks_missing": missing}
    rows = drv.load_rows(out, "heldout")
    unknown = sorted({r["task"] for r in rows} - set(by_id))
    if unknown:                                       # review R5, as EXP-0024's assembly
        raise ValueError(f"rows for tasks not in the task file: {unknown}")
    pending = []
    stopped = skipped_jobs(out)
    if any(stopped.values()):                          # review R1
        pending.append(f"{sum(stopped.values())} jobs did not run (cost cap), so no question is decided")
    mismatches = rescore_mismatches(by_id, rows)        # review R4
    if mismatches:
        pending.append(f"{len(mismatches)} stored rows differ from a fresh scoring of their text")
    dropped: dict[str, set[str]] = {}
    for key in info["dropped"]:
        tid, cid = key.split(":", 1)
        dropped.setdefault(tid, set()).add(cid)
    rows = rescore(by_id, rows, dropped)                # review R3: dropped checks leave every score
    s = drv.material_costs(out, tasks, "sender")
    w = drv.material_costs(out, tasks, "writer")
    apart = drv.models_apart(out, tasks)
    okeep = opus_keep(tasks, drv.load_rows(out, "gold"))
    mats = materials(tasks, out)
    res: dict[str, Any] = {"final": not pending, "pending": pending, "gold": account,
                           "skipped_jobs": stopped, "rescore_mismatches": mismatches,
                           "tasks": [t["id"] for t in tasks],
                           "S_tokens": s["mean_tokens"], "S_usd": s["mean_usd"], "W_usd": w["mean_usd"],
                           "sender_costs": s, "writer_costs": w, "models_apart": apart}
    for model in drv.RECEIVERS:
        name = drv.short(model)
        res[f"q1_{name}"] = an.q1(rows, model, keep)
        res[f"q5_{name}"] = an.q5(rows, model, s["mean_tokens"], s["mean_usd"], keep)
        res[f"q6_{name}"] = an.q6(rows, model, s["mean_usd"], w["mean_usd"], keep, apart=apart)
        res[f"net_ratio_{name}"] = net_ratio(rows, model)
        res[f"carried_{name}"] = carried_split(tasks, rows, keep, mats, model)
    res["q1_sonnet_all_required"] = an.q1(rows, SECOND, None)
    res["q1_sonnet_opus_confirmed"] = an.q1(rows, SECOND, okeep)
    res["verdicts"] = {"Q1 (haiku, decides)": res["q1_haiku"]["yes"], "Q1s (sonnet)": res["q1_sonnet"]["yes"],
                       "Q5 (haiku, decides)": res["q5_haiku"]["yes"],
                       "Q6 matched (haiku, decides)": res["q6_haiku"]["matched"],
                       "Q6 cheaper at M = 10 (haiku)": (res["q6_haiku"].get("cost") or {}).get("cheaper"),
                       "Q6 higher success if not matched (haiku)": res["q6_haiku"].get("higher_success"),
                       "decides (10 or more tasks)": {k: res[k]["decides"] for k in ("q1_haiku", "q5_haiku", "q6_haiku")}}
    res["by_arm"] = by_arm(rows, keep)
    res["by_task"] = by_task(rows, keep)
    res["sizes"] = per_task_sizes(tasks, rows, mats)
    return res


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=str(drv.OUT))
    args = ap.parse_args(argv)
    probs = drv.task_problems("heldout")
    if probs:
        print(json.dumps({"problems": probs}, indent=1))
        return 1
    tasks = cc.load_tasks(drv.TASKS["heldout"])
    print(json.dumps(clean(report(tasks, Path(args.out))), indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
