"""EXP-0016 pilot: a budget sweep (75 and 40 words) on the EXP-0015 tasks, reusing exp_0015.

Implements EXP-0016-budget-sweep-pilot.md. Senders and receivers are exactly EXP-0015's; the only
changes are the budgets, no new whole-thread controls, and one pre-declared fidelity normalisation
(a hyphen between a digit and a letter reads as a space, so "12-minute" matches unit patterns).

    python3 -m research.experiments.exp_0016 senders   --tasks F --sha256 H
    python3 -m research.experiments.exp_0016 receivers --tasks F --sha256 H
    python3 -m research.experiments.exp_0016 analyze   --tasks F
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import time
from pathlib import Path
from typing import Any

from research.benchmarks import blind_sender as bs
from research.benchmarks import work_order as wo
from research.experiments import exp_0015 as ex

DIR = Path(__file__).parent / "EXP-0016"
BUDGETS = (75, 40)
OVER_TOLERANCE = 1.10
_UNIT_HYPHEN = re.compile(r"(?<=\d)-(?=[a-z])")


def normalize(text: str) -> str:
    """'12-minute' -> '12 minute' (fidelity only; applied to both forms). A hyphen followed by an
    upper-case letter is kept, so ranges such as 'L1-L3' are unchanged."""
    return _UNIT_HYPHEN.sub(" ", text)


def sender_jobs(tasks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [{**j, "key": f"b{b}.{j['key']}", "budget": b} for b in BUDGETS for j in ex.sender_jobs(tasks, b)]


def handoffs_for(tasks: list[dict[str, Any]], rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_id = {t["id"]: t for t in tasks}
    return [ex.build_handoff(by_id[r["task"]], r, budget=r["budget"], normalize=normalize) for r in rows]


def receiver_jobs(tasks: list[dict[str, Any]], handoffs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [j for j in ex.receiver_jobs(tasks, handoffs) if j["arm"] != "thread"]


def analyze_all(tasks: list[dict[str, Any]], sender_rows: list[dict[str, Any]],
                receiver_rows: list[dict[str, Any]]) -> dict[str, Any]:
    out = {}
    for b in BUDGETS:
        srows = [r for r in sender_rows if r["budget"] == b]
        keys = {r["key"] for r in srows}
        rrows = [r for r in receiver_rows if r["handoff"] in keys]
        out[str(b)] = {
            "main": ex.analyze(tasks, srows, rrows, budget=b, normalize=normalize),
            "without_over_10pct": ex.analyze(tasks, srows, rrows, budget=b, normalize=normalize,
                                             exclude=lambda h, b=b: h.get("budget_words", 0) > b * OVER_TOLERANCE),
            "unnormalized": ex.analyze(tasks, srows, rrows, budget=b),
        }
    return out


SUMMARY_KEYS = ("failed_handoffs", "over_budget", "rule1_sender_ceiling", "rule2_sender_pairs",
                "rule3_receiver_pairs", "lost_by_tag", "forbidden_mentions_in_handoffs")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=("senders", "receivers", "analyze"))
    ap.add_argument("--tasks", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=DIR)
    ap.add_argument("--sha256", default=None, help="refuse to run unless the task file has this sha256")
    a = ap.parse_args(argv)
    if a.sha256 and hashlib.sha256(a.tasks.read_bytes()).hexdigest() != a.sha256:
        raise SystemExit(f"{a.tasks} does not match the frozen sha256 {a.sha256}")
    tasks = wo.load_tasks(a.tasks)
    issues = [i for t in tasks for i in wo.validate_task(t, wo.V2_SPEC)]
    if issues:
        print(json.dumps({"issues": issues}, indent=1))
        return 2
    senders_f, receivers_f = a.out / "senders.json", a.out / "receivers.json"
    if a.cmd == "senders":
        if senders_f.exists():
            raise SystemExit(f"{senders_f} exists; senders run once")
        t0 = time.time()
        rows = ex.run_calls(sender_jobs(tasks),
                            lambda j: ex.claude_call(ex.SENDER_MODELS[j["sender"]], bs.SENDER_SYSTEM))
        ex._dump(senders_f, {"meta": {"started_at": t0, "wall_seconds": round(time.time() - t0, 1),
                                      "budgets": BUDGETS, "system_prompt": bs.SENDER_SYSTEM,
                                      "models": ex.SENDER_MODELS}, "rows": rows})
        print(json.dumps({"rows": len(rows), "errors": sum(bool(r["error"]) for r in rows)}))
        return 0
    if a.cmd == "receivers":
        if receivers_f.exists():
            raise SystemExit(f"{receivers_f} exists; receivers run once")
        handoffs = handoffs_for(tasks, ex._load(senders_f)["rows"])
        t0 = time.time()
        rows = ex.run_calls(receiver_jobs(tasks, handoffs), lambda j: ex.claude_call(j["model"], wo.RECEIVER_SYSTEM))
        ex._dump(receivers_f, {"meta": {"started_at": t0, "wall_seconds": round(time.time() - t0, 1),
                                        "system_prompt": wo.RECEIVER_SYSTEM}, "rows": rows})
        print(json.dumps({"rows": len(rows), "errors": sum(bool(r["error"]) for r in rows)}))
        return 0
    res = analyze_all(tasks, ex._load(senders_f)["rows"], ex._load(receivers_f)["rows"])
    ex._dump(a.out / "analysis.json", res)
    print(json.dumps({b: {k: v["main"][k] for k in SUMMARY_KEYS} for b, v in res.items()}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
