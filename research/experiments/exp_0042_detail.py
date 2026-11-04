"""EXP-0042 detail: per-arm and per-task figures from the two committed chunks (no model call).

    python3 -m research.experiments.exp_0042_detail [--json OUT]

Reads ``research/experiments/EXP-0042/runs/heldout/{haiku,sonnet}.json`` with the scoring the
frozen driver's ``analyse`` uses (EXP-0034's gold account, the dropped checks removed by
``exp_0024_report.rescore``), and prints, for each receiver and arm, the rows, errors, retried
jobs, seconds, mean input and output tokens and dollars, and, for each task, the counted required
checks passed in each arm and the ids of the failed ones. It decides nothing: the questions are
``exp_0042.analyse``'s. Written by runner session 49 after the run, so it is not part of the
pre-registration; ``tests/test_exp_0042_detail.py`` checks that its pooled success equals the
analysis file's.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

from research.experiments import exp_0034 as e34
from research.experiments import exp_0034_analysis as an
from research.experiments import exp_0042 as x

ARM_ORDER = ("3", "3V", "3S", "3SV")


def rows_and_keep(out: Path = x.OUT) -> tuple[list[dict[str, Any]], dict[str, set[str]]]:
    """The analysed rows (rescored with the dropped checks removed) and the counted checks."""
    from research.experiments.exp_0024_report import rescore
    tasks = x.load_tasks()
    by_id = {t["id"]: t for t in tasks}
    keep, info = e34.gold_account(tasks, x.E34_OUT)
    dropped: dict[str, set[str]] = {}
    for key in info["dropped"]:
        tid, cid = key.split(":", 1)
        dropped.setdefault(tid, set()).add(cid)
    rows = []
    for m in x.RECEIVERS:
        d = json.loads((out / f"{x.chunk_name(m)}.json").read_text(encoding="utf-8"))
        rows += (d.get("rows") or []) + (d.get("missing") or [])
    return rescore(by_id, rows, dropped), keep


def detail(out: Path = x.OUT) -> dict[str, Any]:
    rows, keep = rows_and_keep(out)
    res: dict[str, Any] = {}
    for m in x.RECEIVERS:
        name = e34.short(m)
        arms: dict[str, Any] = {}
        tasks: dict[str, dict[str, Any]] = {}
        for arm in ARM_ORDER:
            rs = an.rows_for(rows, arm, m)
            ok = an.called(rows, arm, m)
            counted_rows = an._forced(an.scored(rows, arm, m), rows, keep)  # as compare() scores them
            arms[arm] = {
                "rows": len(rs), "errors": an.errors(rows, arm, m),
                "retried": sum(1 for r in rs if len(r.get("attempts") or []) > 1),
                "seconds_sum": round(sum(float(r.get("seconds") or 0.0) for r in rs), 2),
                "input_tokens_mean": round(an._mean([r["input_tokens"] for r in ok]), 1),
                "output_tokens_mean": round(an._mean([r["output_tokens"] for r in ok]), 1),
                "usd": round(sum(float(r.get("cost_usd") or 0.0) for r in rs), 6),
                "success": an.success(counted_rows, keep),
            }
            for t, trs in sorted(an.by_task(counted_rows).items()):
                passed, counted = 0, 0
                failed: Counter[str] = Counter()
                for r in trs:
                    for c in r.get("checks") or []:
                        if c.get("kind") == "required" and c["id"] in keep.get(t, set()):
                            counted += 1
                            passed += bool(c.get("passed"))
                            if not c.get("passed"):
                                failed[c["id"]] += 1
                tasks.setdefault(t, {})[arm] = {"passed": passed, "counted": counted,
                                                "failed": dict(sorted(failed.items()))}
        res[name] = {"arms": arms, "tasks": tasks}
    return res


def lines(res: dict[str, Any]) -> list[str]:
    out = []
    for name, d in res.items():
        out.append(f"{name}: arm rows errors retried seconds in_tokens out_tokens usd success")
        for arm, a in d["arms"].items():
            out.append(f"  {arm:<4} {a['rows']:>3} {a['errors']:>2} {a['retried']:>2} {a['seconds_sum']:>8.1f} "
                       f"{a['input_tokens_mean']:>8.1f} {a['output_tokens_mean']:>8.1f} {a['usd']:>9.6f} "
                       f"{a['success']:.4f}")
        out.append(f"{name}: task  " + "  ".join(f"{a:>12}" for a in ARM_ORDER))
        for t, per in d["tasks"].items():
            cells = []
            for arm in ARM_ORDER:
                c = per.get(arm)
                if c is None:
                    cells.append(f"{'-':>12}")
                    continue
                cells.append(f"{c['passed']:>5}/{c['counted']:<6}")
            fails = "; ".join(f"{arm} " + ",".join(f"{k}x{v}" for k, v in per[arm]["failed"].items())
                              for arm in ARM_ORDER if per.get(arm, {}).get("failed"))
            out.append(f"  {t:<5} " + "  ".join(cells) + (f"  failed: {fails}" if fails else ""))
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("--json", type=Path)
    a = ap.parse_args(argv)
    res = detail()
    print("\n".join(lines(res)))
    if a.json:
        a.json.write_text(json.dumps(res, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
