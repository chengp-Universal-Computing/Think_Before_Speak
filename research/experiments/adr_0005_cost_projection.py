"""ADR-0005 section 5: what cross_context_v2's calls would cost at EXP-0024's recorded per-call costs.

Written for runner session 39's review of the Cycle 3 plan. Deterministic and offline: it reads
EXP-0024's committed run files and makes no model call.

    python3 -m research.experiments.adr_0005_cost_projection [--tasks 12] [--dev-tasks 2] [--repeats 2]

Per-call means come from each recorded row's `cost_usd` (a retried job's cost includes its retry):
- receivers: runs/heldout.json, haiku at G0, by arm;
- a second receiver: runs/gold.json, arm 2 at G0, for sonnet and for opus (the CLI default);
- writers: runs/digests_heldout.json, arm 4's digest writer (opus);
- elicitors: runs/elicit_heldout.json, haiku and opus, per task.

The projection rests on the ASSUMPTIONS below, which it prints with the result. It is a planning
figure for the pre-registration, not a measurement.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from statistics import mean
from typing import Any

RUNS = Path(__file__).resolve().parent / "EXP-0024" / "runs"
CAP_USD = 15.0
SENDER_FACTOR = 2.0
V2_ARMS = {"1": "1", "2": "2", "3": "3", "3L": "3L", "3S": "3", "5": "4"}  # v2 arm -> EXP-0024 arm it is priced as
MODELS = {"sonnet": "claude-sonnet-5-5", "opus": "claude-opus-5-5"}
ASSUMPTIONS = [
    "v2 tasks are the size of EXP-0024's (about 2,000 context words each)",
    "arm 3S's receiver costs what arm 3's did, and arm 5's what arm 4's did (a capped digest)",
    "a second receiver costs, on every arm, haiku's cost times the ratio of its arm-2 cost to haiku's",
    "arm 5's writer costs what arm 4's digest writer did (opus); arm 3S's sender costs SENDER_FACTOR times that",
    "gold: arm 2 once per held-out task with opus and with sonnet, as in EXP-0024",
    "dev: one repeat, no gold, as in EXP-0024",
]


def rows(name: str, runs: Path = RUNS) -> list[dict[str, Any]]:
    data = json.loads((runs / f"{name}.json").read_text(encoding="utf-8"))
    return data["rows"] if isinstance(data, dict) else data


def per_call(runs: Path = RUNS) -> dict[str, Any]:
    held = [r for r in rows("heldout", runs) if r["level"] == "G0" and r["model_reported"] == "claude-haiku-5-5"]
    haiku = {arm: mean(float(r["cost_usd"]) for r in held if r["arm"] == arm) for arm in sorted({r["arm"] for r in held})}
    gold = rows("gold", runs)
    arm2 = {m: mean(float(r["cost_usd"]) for r in gold if r["arm"] == "2" and r["model_reported"] == rep)
            for m, rep in MODELS.items()}
    elicit = rows("elicit_heldout", runs)
    tasks = len({r["task"] for r in held})
    return {"haiku_g0_by_arm": haiku, "arm2_g0": arm2,
            "writer": mean(float(r["cost_usd"]) for r in rows("digests_heldout", runs)),
            "elicitors_per_task": sum(float(r["cost_usd"]) for r in elicit) / tasks,
            "exp_0024_heldout_tasks": tasks}


def project(pc: dict[str, Any], second: str, tasks: int, dev_tasks: int, repeats: int) -> dict[str, float]:
    haiku_task = sum(pc["haiku_g0_by_arm"][old] for old in V2_ARMS.values())
    ratio = pc["arm2_g0"][second] / pc["haiku_g0_by_arm"]["2"]
    writers_task = pc["writer"] * (1 + SENDER_FACTOR)
    out = {
        "receivers_haiku": tasks * repeats * haiku_task,
        f"receivers_{second}": tasks * repeats * haiku_task * ratio,
        "writers_arm5_and_senders_arm3S": tasks * writers_task,
        "gold": tasks * sum(pc["arm2_g0"].values()),
        "elicitors": tasks * pc["elicitors_per_task"],
        "dev": dev_tasks * (haiku_task * (1 + ratio) + writers_task + pc["elicitors_per_task"]),
    }
    out["total"] = sum(out.values())
    return {k: round(v, 4) for k, v in out.items()}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m research.experiments.adr_0005_cost_projection")
    ap.add_argument("--tasks", type=int, default=12)
    ap.add_argument("--dev-tasks", type=int, default=2)
    ap.add_argument("--repeats", type=int, default=2)
    a = ap.parse_args(argv)
    pc = per_call()
    result = {"source": "EXP-0024 runs (cost_usd per row)", "cap_usd": CAP_USD, "sender_factor": SENDER_FACTOR,
              "tasks": a.tasks, "dev_tasks": a.dev_tasks, "repeats": a.repeats, "assumptions": ASSUMPTIONS,
              "per_call": {"haiku_g0_by_arm": {k: round(v, 6) for k, v in pc["haiku_g0_by_arm"].items()},
                           "arm2_g0": {k: round(v, 6) for k, v in pc["arm2_g0"].items()},
                           "writer": round(pc["writer"], 6), "elicitors_per_task": round(pc["elicitors_per_task"], 6)},
              "projection": {m: project(pc, m, a.tasks, a.dev_tasks, a.repeats) for m in MODELS}}
    print(json.dumps(result, indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
