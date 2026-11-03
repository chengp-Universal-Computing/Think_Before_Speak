"""EXP-0008 exploratory calibration (not pre-registered): tokens of the handoff alone.

The receiver's input tokens include an arm-independent part: the CLI and receiver
system prompts, the template, the questions and the clarification menu. That part
dilutes per-call percentages. This sends each task's prompt once per model with an
*empty* handoff, built by the same ``build_prompt`` path, and estimates each arm's
handoff tokens as ``mean input_tokens(arm) - input_tokens(empty)`` per task.

    python3 -m research.experiments.exp_0008_calibrate run        # 10 calls per model
    python3 -m research.experiments.exp_0008_calibrate report
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Callable

from research.benchmarks.paired_handoff import TASKS_V2, build_prompt, load_tasks, make_claude_receiver

DIR = Path(__file__).parent / "EXP-0008"
MODELS = {"opus": None, "haiku": "haiku"}


def empty_prompt(task: dict[str, Any]) -> str:
    return build_prompt({**task, "prose_digest": ""}, "prose_digest")


def calibrate(tasks: list[dict[str, Any]], receiver: Callable) -> list[dict[str, Any]]:
    rows = []
    for t in tasks:
        r = receiver(empty_prompt(t), t)
        rows.append({"task": t["id"], "input_tokens": r.input_tokens, "error": r.error,
                     "model": r.model, "cost_usd": r.cost_usd, "raw_usage": r.raw_usage})
    return rows


def handoff_tokens(run_rows: list[dict[str, Any]], calib_rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Per arm: mean over tasks of (mean input tokens of the arm) - (empty-handoff tokens)."""
    base = {r["task"]: r["input_tokens"] for r in calib_rows if not r["error"]}
    per: dict[str, dict[str, list[int]]] = {}
    for r in run_rows:
        if not r["error"] and r["task"] in base:
            per.setdefault(r["arm"], {}).setdefault(r["task"], []).append(r["input_tokens"])
    out: dict[str, Any] = {"tasks": len(base), "empty_handoff_tokens_mean": round(sum(base.values()) / max(1, len(base)), 1),
                           "arms": {}}
    for arm, by_task in per.items():
        h = {t: sum(v) / len(v) - base[t] for t, v in by_task.items()}
        out["arms"][arm] = {"handoff_tokens_mean": round(sum(h.values()) / max(1, len(h)), 1),
                            "per_task": {t: round(x, 1) for t, x in sorted(h.items())}}
    arms = out["arms"]
    if "tbs_md" in arms and "prose_digest" in arms:
        out["tbs_md_over_prose_digest"] = round(arms["tbs_md"]["handoff_tokens_mean"]
                                                / arms["prose_digest"]["handoff_tokens_mean"], 3)
    if "prose" in arms and "prose_digest" in arms:
        out["prose_over_prose_digest"] = round(arms["prose"]["handoff_tokens_mean"]
                                               / arms["prose_digest"]["handoff_tokens_mean"], 3)
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=("run", "report"))
    a = ap.parse_args(argv)
    tasks = load_tasks(TASKS_V2)
    path = DIR / "calibration.json"
    if a.cmd == "run":
        res = {m: calibrate(tasks, make_claude_receiver(flag)) for m, flag in MODELS.items()}
        path.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    calib = json.loads(path.read_text(encoding="utf-8"))
    rep = {m: handoff_tokens(json.loads((DIR / f"{m}.json").read_text(encoding="utf-8"))["rows"], calib[m])
           for m in MODELS if (DIR / f"{m}.json").exists()}
    rep["calibration_errors"] = {m: sum(bool(r["error"]) for r in calib[m]) for m in calib}
    rep["calibration_cost_usd"] = {m: round(sum(r["cost_usd"] for r in calib[m]), 4) for m in calib}
    print(json.dumps(rep, indent=1))
    (DIR / "handoff_tokens.json").write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
