"""EXP-0019: under a tight budget, does a packet carry more values than a note, beyond its rendered length? (H-0007)

Implements EXP-0019-tight-budget-length-matched.md. Fresh isolated haiku senders on the frozen
EXP-0018 merged task, in three arms of ``REPEATS``:

- ``nl150``: a note with EXP-0015's 150-word brief;
- ``tbs150``: a packet with the same brief (150 content words);
- ``nl208``: a note with the same brief at 208 words, about the mean rendered length of
  EXP-0018's haiku packets at 150 content words (207.75).

Fidelity is EXP-0018's: 37 scored values, matched on the text as written or its normalised form.
Invalid packets are a separate validity count and leave the content comparison (EXP-0018 lesson).
The rules are unpaired, one-sided, seeded permutation tests on carried values.

    python3 -m research.experiments.exp_0019 senders --sha256 H
    python3 -m research.experiments.exp_0019 analyze
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import statistics
import time
from pathlib import Path
from typing import Any

from research.benchmarks import blind_sender as bs
from research.benchmarks import multi_artifact as ma
from research.benchmarks import work_order as wo
from research.experiments import exp_0015 as ex
from research.experiments import exp_0018 as e18

DIR = Path(__file__).parent / "EXP-0019"
ARMS: dict[str, tuple[str, int]] = {"nl150": ("nl", 150), "tbs150": ("tbs", 150), "nl208": ("nl", 208)}
SENDER = "haiku"
REPEATS = 12
PERMUTATIONS = 20000
SEED = 19
ALPHA = 0.05


def sender_jobs(task: dict[str, Any]) -> list[dict[str, Any]]:
    return [{"key": f"{arm}.r{rep}", "task": task["id"], "arm": arm, "form": form, "budget": b, "sender": SENDER,
             "repeat": rep, "prompt": bs.sender_prompt(task, form, b)}
            for arm, (form, b) in ARMS.items() for rep in range(REPEATS)]


def perm_p(a: list[float], b: list[float], n: int = PERMUTATIONS, seed: int = SEED) -> float:
    """One-sided p for mean(a) > mean(b): seeded Monte Carlo permutation test, (hits + 1) / (n + 1)."""
    if not a or not b:
        return 1.0
    rng = random.Random(seed)
    obs = statistics.fmean(a) - statistics.fmean(b)
    pooled, k, hits = list(a) + list(b), len(a), 0
    for _ in range(n):
        rng.shuffle(pooled)
        if statistics.fmean(pooled[:k]) - statistics.fmean(pooled[k:]) >= obs - 1e-12:
            hits += 1
    return round((hits + 1) / (n + 1), 4)


def _stats(xs: list[float]) -> dict[str, Any]:
    return {"n": len(xs), "mean": round(statistics.fmean(xs), 3) if xs else None,
            "sd": round(statistics.stdev(xs), 3) if len(xs) > 1 else None,
            "min": min(xs) if xs else None, "max": max(xs) if xs else None}


def analyze(task: dict[str, Any], rows: list[dict[str, Any]]) -> dict[str, Any]:
    hs = [e18.build_handoff(task, r) for r in rows]
    out: dict[str, Any] = {"arms": {}}
    carried: dict[str, list[float]] = {}
    for arm, (form, budget) in ARMS.items():
        mine = [h for h in hs if h["arm"] == arm]
        valid = [h for h in mine if h["valid"]]
        carried[arm] = [h["fidelity"]["carried"] for h in valid]
        lost: dict[str, int] = {}
        for h in valid:
            for cid in h["fidelity"]["lost"]:
                lost[cid] = lost.get(cid, 0) + 1
        out["arms"][arm] = {
            "senders": len(mine), "valid": len(valid), "invalid": [h["key"] for h in mine if not h["valid"]],
            "carried": _stats(carried[arm]),
            "carried_share_mean": round(statistics.fmean([h["fidelity"]["carried_share"] for h in valid]), 4)
            if valid else None,
            "rendered_words": _stats([h["words"] for h in valid]),
            "budget_words": _stats([h["budget_words"] for h in valid]),
            "over_budget": sum(h["over_budget"] for h in valid),
            "lost_by_check": dict(sorted(lost.items(), key=lambda kv: (-kv[1], kv[0])))}
    r1 = perm_p(carried["tbs150"], carried["nl150"])
    r2 = perm_p(carried["tbs150"], carried["nl208"])
    out["rule1_replication"] = {"compare": "tbs150 > nl150", "p": r1, "pass": r1 < ALPHA}
    out["rule2_length_matched"] = {"compare": "tbs150 > nl208", "p": r2, "pass": r2 < ALPHA}
    out["reported_nl208_vs_nl150"] = {"compare": "nl208 > nl150", "p": perm_p(carried["nl208"], carried["nl150"])}
    out["decision"] = ("H-0007 supported on this task (fresh tasks next)" if r1 < ALPHA and r2 < ALPHA else
                       "direction replicates but not beyond length: H-0007 not supported" if r1 < ALPHA else
                       "direction does not replicate: H-0007 not supported")
    out["errors"] = sum(bool(r["error"]) for r in rows)
    out["cost_usd"] = round(sum(r["cost_usd"] for r in rows), 4)
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=("senders", "analyze"))
    ap.add_argument("--tasks", type=Path, default=e18.TASKS)
    ap.add_argument("--out", type=Path, default=DIR)
    ap.add_argument("--sha256", default=None, help="refuse to run unless the task file has this sha256")
    a = ap.parse_args(argv)
    if a.sha256 and hashlib.sha256(a.tasks.read_bytes()).hexdigest() != a.sha256:
        raise SystemExit(f"{a.tasks} does not match the frozen sha256 {a.sha256}")
    tasks = wo.load_tasks(a.tasks)
    issues = [i for t in tasks for i in ma.validate_merged(t)]
    if issues or len(tasks) != 1:
        print(json.dumps({"issues": issues, "tasks": len(tasks)}, indent=1))
        return 2
    task = tasks[0]
    senders_f = a.out / "senders.json"
    if a.cmd == "senders":
        if senders_f.exists():
            raise SystemExit(f"{senders_f} exists; senders run once")
        t0 = time.time()
        rows = ex.run_calls(sender_jobs(task), lambda j: ex.claude_call(SENDER, bs.SENDER_SYSTEM))
        ex._dump(senders_f, {"meta": {"started_at": t0, "wall_seconds": round(time.time() - t0, 1),
                                      "arms": ARMS, "system_prompt": bs.SENDER_SYSTEM, "model": SENDER},
                             "rows": rows})
        print(json.dumps({"rows": len(rows), "errors": sum(bool(r["error"]) for r in rows)}))
        return 0
    res = analyze(task, ex._load(senders_f)["rows"])
    ex._dump(a.out / "analysis.json", res)
    print(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
