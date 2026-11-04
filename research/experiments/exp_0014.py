"""EXP-0014 pilot analysis: sender-side fidelity under a shared 300-word budget.

Implements the rule in EXP-0014-sender-fidelity-pilot.md:
- for each sender model, merge its senders' files and check them with ``blind_sender``;
- fidelity is the number of required values a handoff states, by the work-order checks' own
  patterns (``tbs`` on its ``tbs_md`` rendering);
- a missing handoff, or a packet that fails validation, scores 0;
- go if either form states fewer than 90% of required values on average over the task-sender
  pairs, or if the two forms differ by 2 or more required values on some pair.

    python3 -m research.experiments.exp_0014     # writes EXP-0014/handoffs_<model>.json and analysis.json
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from research.benchmarks import blind_sender as bs
from research.benchmarks import work_order as wo

ROOT = Path(__file__).resolve().parents[2]
DIR = Path(__file__).parent / "EXP-0014"
SRC = ROOT / "orchestrator" / "state" / "sender_pilot"
TASKS = Path(wo.__file__).parent / "work_order_pilot" / "tasks.json"
MODELS = ("opus", "haiku")
FORMS = ("nl", "tbs_md")
GO_SHARE = 0.90
GO_DIFF = 2


def pairs(checks: dict[str, dict[str, Any]], tasks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """One row per (sender model, task): required values each form states (0 if missing or invalid)."""
    out = []
    for model, res in checks.items():
        for t in tasks:
            row = res["tasks"].get(t["id"], {})
            req = sum(c["kind"] == "required" for c in t["checks"])
            stated = {f: (row[f]["required_stated"] if f in row else 0) for f in FORMS}
            out.append({"model": model, "task": t["id"], "required": req, **stated,
                        "missing": {f: (row[f]["missing"] if f in row else "no valid handoff") for f in FORMS},
                        "forbidden_mentioned": {f: row[f]["forbidden_mentioned"] for f in FORMS if f in row}})
    return out


def decide(rows: list[dict[str, Any]]) -> dict[str, Any]:
    share = {f: round(sum(r[f] / r["required"] for r in rows) / max(1, len(rows)), 4) for f in FORMS}
    max_diff = max((abs(r["nl"] - r["tbs_md"]) for r in rows), default=0)
    go = any(v < GO_SHARE for v in share.values()) or max_diff >= GO_DIFF
    return {"mean_share": share, "max_pair_difference": max_diff,
            "rule": f"go if a form's mean share < {GO_SHARE} or a pair differs by >= {GO_DIFF}",
            "decision": "go: build a sender-side benchmark" if go else "no-go: sender side at the ceiling here"}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.parse_args(argv)
    tasks = wo.load_tasks(TASKS)
    DIR.mkdir(parents=True, exist_ok=True)
    checks, merge_problems = {}, {}
    for m in MODELS:
        handoffs, problems = bs.merge(tasks, SRC / m)
        (DIR / f"handoffs_{m}.json").write_text(json.dumps(handoffs, indent=1, ensure_ascii=False) + "\n",
                                                encoding="utf-8")
        merge_problems[m] = problems
        checks[m] = bs.check_handoffs(tasks, handoffs)
    rows = pairs(checks, tasks)
    res = {"merge_problems": merge_problems, "pairs": rows, "decision": decide(rows),
           "checks": checks}
    print(json.dumps({k: res[k] for k in ("merge_problems", "pairs", "decision")}, indent=1))
    (DIR / "analysis.json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
