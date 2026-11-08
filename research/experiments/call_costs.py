"""Model calls made by experiment drivers, summed from their committed per-call records.

The token ledger (`orchestrator/token_ledger/ledger.jsonl`) holds each runner session's own
CLI result: `orchestrator/agent.py` reads only the session process's last result. Its token
counts miss the session's subagents and earlier results; `session_usage.py` recovers the
complete count. Experiment drivers call `claude -p` as separate processes, so their calls are in
neither. This module sums those calls from the rows committed under `research/experiments/EXP-*/`.

A "costed dict" is any JSON object with a numeric `cost_usd` or `total_cost_usd`. Every
committed file that holds one must match a rule in `RULES`:
- `calls`: the listed paths select one row per model call;
- `smoke`: the same, for smoke runs made before an experiment (totalled apart);
- `excluded`: the file holds only summaries of rows counted elsewhere.

`audit()` reports every costed dict that is neither a selected row nor the file's own `meta`
summary, and every `meta` block whose `calls` and `cost_usd` disagree with the rows (the
deterministic elicitors' `meta` must say 0 calls and $0). A test keeps
the audit empty on the committed tree, so a new record format cannot drop out of the total
unnoticed.

Input tokens are as the drivers recorded them: input plus cache creation plus cache reads
(`research/benchmarks/paired_handoff.py`, `tbs/model_elicitor.py`).

    python3 -m research.experiments.call_costs          # table by experiment
    python3 -m research.experiments.call_costs --json   # the same numbers as JSON
    python3 -m research.experiments.call_costs --through EXP-0034   # only EXP-0034 and earlier

``--through`` (runner session 49) reads only the experiment folders up to the named one, so a
table a record reported can be reproduced after later experiments add rows (EXP-0037 second
review, W1).
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
COST_KEYS = ("cost_usd", "total_cost_usd")
CALLS, SMOKE, EXCLUDED = "calls", "smoke", "excluded"
META_COST_TOLERANCE = 0.00005 + 1e-9  # half a unit in the 4th decimal

# (pattern relative to research/experiments, category, space-separated row paths or a reason).
# The first matching pattern wins. In fnmatch, "*" also matches "/".
RULES: tuple[tuple[str, str, str], ...] = (
    ("EXP-0003/smoke.json", SMOKE, "rows[]"),
    ("EXP-0004/smoke.json", SMOKE, "rows[]"),
    ("EXP-0005/smoke_haiku.json", SMOKE, "predictions.*.replies[]"),
    ("EXP-0005/v2_analysis.json", EXCLUDED, "summary of the EXP-0005/v2 elicitor runs"),
    ("EXP-0019/analysis.json", EXCLUDED, "summary of EXP-0019/senders.json"),
    ("EXP-0050/reconciliation.json", EXCLUDED, "Cycle 05 summary: embeds this module's tally of rows counted elsewhere"),
    ("EXP-000[57]/*/model_*.json", CALLS, "predictions.*.replies[]"),
    ("EXP-0008/calibration.json", CALLS, "opus[] haiku[]"),
    ("EXP-002[01]/elicitor.json", CALLS, "rows[].replies[]"),
    ("EXP-*/*.json", CALLS, "rows[]"),
)


def cost_of(node: Any) -> float | None:
    if isinstance(node, dict):
        for key in COST_KEYS:
            value = node.get(key)
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                return float(value)
    return None


def costed_dicts(node: Any) -> list[dict]:
    """Every costed dict in `node`, not descending into one (its parts are not separate calls)."""
    found, stack = [], [node]
    while stack:
        cur = stack.pop()
        if isinstance(cur, dict):
            if cost_of(cur) is not None:
                found.append(cur)
            else:
                stack.extend(cur.values())
        elif isinstance(cur, list):
            stack.extend(cur)
    return found


def select(node: Any, path: str) -> list[Any]:
    """Follow a dotted path. `key[]` takes every item of a list, `*` every value of a dict."""
    nodes = [node]
    for part in path.split("."):
        many = part.endswith("[]")
        key = part[:-2] if many else part
        nxt: list[Any] = []
        for cur in nodes:
            if not isinstance(cur, dict):
                continue
            values = list(cur.values()) if key == "*" else ([cur[key]] if key in cur else [])
            for value in values:
                if many:
                    if isinstance(value, list):
                        nxt.extend(value)
                else:
                    nxt.append(value)
        nodes = nxt
    return nodes


def rule_for(rel: str) -> tuple[str, str, str] | None:
    for rule in RULES:
        if fnmatch.fnmatchcase(rel, rule[0]):
            return rule
    return None


def rows_of(data: Any, paths: str) -> list[Any]:
    rows: list[Any] = []
    for path in paths.split():
        rows.extend(select(data, path))
    return rows


def _tokens(row: dict, key: str) -> int | None:
    raw = row.get("raw_usage") if isinstance(row.get("raw_usage"), dict) else {}
    value = row.get(key, raw.get(key))
    return int(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def blank() -> dict[str, Any]:
    return {"calls": 0, "errors": 0, "cost_usd": 0.0, "input_tokens": 0, "output_tokens": 0,
            "rows_without_tokens": 0}


def add(acc: dict[str, Any], rows: list[Any]) -> None:
    for row in rows:
        cost = cost_of(row)
        if cost is None:
            continue
        acc["calls"] += 1
        acc["errors"] += 1 if row.get("error") else 0
        acc["cost_usd"] += cost
        inp, out = _tokens(row, "input_tokens"), _tokens(row, "output_tokens")
        if inp is None or out is None:
            acc["rows_without_tokens"] += 1
        acc["input_tokens"] += inp or 0
        acc["output_tokens"] += out or 0


def _files(root: Path, through: str | None = None):
    for path in sorted(root.glob("EXP-*/**/*.json")):
        rel = path.relative_to(root).as_posix()
        if through is not None and rel.split("/")[0] > through:
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        if costed_dicts(data):
            yield rel, data


def audit(root: Path = ROOT, through: str | None = None) -> list[str]:
    """Problems that would make the tally incomplete or inconsistent. Empty means none."""
    problems = []
    for rel, data in _files(root, through):
        rule = rule_for(rel)
        if rule is None:
            problems.append(f"{rel}: no rule matches")
            continue
        if rule[1] == EXCLUDED:
            continue
        rows = rows_of(data, rule[2])
        picked = {id(r) for r in rows}
        meta = data.get("meta") if isinstance(data, dict) else None
        stray = [d for d in costed_dicts(data) if id(d) not in picked and d is not meta]
        if stray:
            problems.append(f"{rel}: {len(stray)} costed dicts outside {rule[2]!r}")
        uncosted = sum(1 for r in rows if cost_of(r) is None)
        if uncosted:
            problems.append(f"{rel}: {uncosted} selected rows have no cost")
        if isinstance(meta, dict) and cost_of(meta) is not None:
            acc = blank()
            add(acc, rows)
            # research/benchmarks/elicitation_v2_bench.py rounds meta cost to 4 decimals
            if meta.get("calls") != acc["calls"] or abs(cost_of(meta) - acc["cost_usd"]) > META_COST_TOLERANCE:
                problems.append(f"{rel}: meta says {meta.get('calls')} calls ${cost_of(meta):.6f}, "
                                f"rows give {acc['calls']} calls ${acc['cost_usd']:.6f}")
    return problems


def tally(root: Path = ROOT, through: str | None = None) -> dict[str, Any]:
    by_exp: dict[str, dict[str, Any]] = {}
    smoke = blank()
    for rel, data in _files(root, through):
        rule = rule_for(rel)
        if rule is None or rule[1] == EXCLUDED:
            continue
        target = smoke if rule[1] == SMOKE else by_exp.setdefault(rel.split("/")[0], blank())
        add(target, rows_of(data, rule[2]))
    total = blank()
    for acc in by_exp.values():
        for key in total:
            total[key] += acc[key]
    return {"experiments": dict(sorted(by_exp.items())), "total": total, "smoke": smoke}


def _line(name: str, acc: dict[str, Any]) -> str:
    return (f"{name:<10} {acc['calls']:>6,} {acc['errors']:>6,} {acc['input_tokens']:>12,} "
            f"{acc['output_tokens']:>11,} {acc['cost_usd']:>9.2f}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("--json", action="store_true", help="print JSON instead of a table")
    ap.add_argument("--through", metavar="EXP-NNNN",
                    help="read only the experiment folders up to this one (by name, e.g. EXP-0034)")
    args = ap.parse_args(argv)
    if args.through is not None and not re.fullmatch(r"EXP-\d{4}", args.through):
        ap.error("--through takes an experiment name such as EXP-0034")
    problems = audit(through=args.through)
    result = tally(through=args.through)
    if args.json:
        print(json.dumps({**result, "audit": problems}, indent=2, sort_keys=True))
        return 1 if problems else 0
    print(f"{'experiment':<10} {'calls':>6} {'errors':>6} {'input tok':>12} {'output tok':>11} {'USD':>9}")
    for name, acc in result["experiments"].items():
        print(_line(name, acc))
    print(_line("total", result["total"]))
    print(_line("smoke", result["smoke"]))
    print("audit: " + ("clean" if not problems else "; ".join(problems)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
