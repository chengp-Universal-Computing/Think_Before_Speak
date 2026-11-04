"""EXP-0013 pilot analysis: does a work order take receivers off the ceiling?

Implements the rule in EXP-0013-work-order-pilot.md:

- A check is **confirmed** if at least one opus or sonnet run passes it, **suspect** if every opus
  and sonnet run fails it. Every suspect check needs a verdict (``--keep`` or ``--drop``) before
  a decision is made.
- haiku's raw failure rate is over the scored checks (confirmed plus kept) in its runs without
  receiver errors.
- If that rate is below 10%: **no-go**. Otherwise every haiku failure on a scored check needs a
  review class in ``EXP-0013/review.json`` (``wrong_value``, ``omitted`` or ``checker_miss``).
  Real failures are ``wrong_value`` plus ``omitted``. A real rate of at least 10% is a **go**;
  otherwise it is **checker repair**.

    python3 -m research.experiments.exp_0013 [--keep W01:k7 ...] [--drop W02:k3 ...]
    python3 -m research.experiments.exp_0013 --worksheet      # failures to review, per run
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from research.benchmarks import work_order as wo

DIR = Path(__file__).parent / "EXP-0013"
TASKS = Path(wo.__file__).parent / "work_order_pilot" / "tasks.json"
TEST, REFERENCE = "haiku", ("opus", "sonnet")
THRESHOLD = 0.10
REVIEW_CLASSES = ("wrong_value", "omitted", "checker_miss")


def outcomes(rows: list[dict[str, Any]]) -> dict[str, list[bool]]:
    """task:check -> pass/fail per run, over runs without receiver errors."""
    out: dict[str, list[bool]] = {}
    for r in rows:
        if r["error"]:
            continue
        for c in r["checks"]:
            out.setdefault(f"{r['task']}:{c['id']}", []).append(c["passed"])
    return out


def classify(runs: dict[str, list[dict[str, Any]]]) -> dict[str, str]:
    ref: dict[str, list[bool]] = {}
    for m in REFERENCE:
        for k, v in outcomes(runs.get(m, [])).items():
            ref.setdefault(k, []).extend(v)
    return {k: "confirmed" if any(v) else "suspect" for k, v in ref.items()}


def failures(rows: list[dict[str, Any]], scored: set[str], model: str) -> list[dict[str, Any]]:
    return [{"key": f"{r['task']}:{c['id']}:{model}:{r['repeat']}", "check": f"{r['task']}:{c['id']}",
             "kind": c["kind"], "tags": c["tags"], "match": c["match"]}
            for r in rows if not r["error"] for c in r["checks"]
            if not c["passed"] and f"{r['task']}:{c['id']}" in scored]


def rates(rows: list[dict[str, Any]], scored: set[str], tasks: dict[str, dict[str, Any]]) -> dict[str, Any]:
    by: dict[str, list[int]] = {}
    for r in rows:
        if r["error"]:
            continue
        for c in r["checks"]:
            if f"{r['task']}:{c['id']}" not in scored:
                continue
            for key in ["all", c["kind"], *(f"{c['kind']}:{t}" for t in c["tags"])]:
                acc = by.setdefault(key, [0, 0])
                acc[0], acc[1] = acc[0] + (not c["passed"]), acc[1] + 1
    ok = [r for r in rows if not r["error"]]
    return {"runs": len(rows), "receiver_errors": len(rows) - len(ok),
            "by_class": {k: {"failed": f, "total": t, "rate": round(f / t, 4)} for k, (f, t) in sorted(by.items())},
            "todo_mean": round(sum(r["artifact"].count("TODO") for r in ok) / max(1, len(ok)), 2),
            "output_tokens_mean": round(sum(r["output_tokens"] for r in ok) / max(1, len(ok)), 1),
            "artifact_chars_mean": round(sum(len(r["artifact"]) for r in ok) / max(1, len(ok)), 1)}


def thread_diagnostics(tasks: list[dict[str, Any]]) -> dict[str, list[str]]:
    """Reported, not decisive: derived values the thread states anyway (the author brief forbids
    it), and direct or changed values whose patterns never match the thread's own wording."""
    out: dict[str, list[str]] = {"derived_in_thread": [], "required_not_in_thread": []}
    for t in tasks:
        for c in t["checks"]:
            if c["kind"] != "required":
                continue
            hit = wo.first_match(c["any_of"], t["prose"]) is not None
            if "derived" in c["tags"] and hit:
                out["derived_in_thread"].append(f"{t['id']}:{c['id']}")
            elif "derived" not in c["tags"] and not hit:
                out["required_not_in_thread"].append(f"{t['id']}:{c['id']}")
    return out


def analyse(runs: dict[str, list[dict[str, Any]]], tasks: list[dict[str, Any]], keep: set[str] = frozenset(),
            drop: set[str] = frozenset(), review: dict[str, str] | None = None) -> dict[str, Any]:
    review = review or {}
    status = classify(runs)
    suspect = sorted(k for k, s in status.items() if s == "suspect")
    pending = [k for k in suspect if k not in keep and k not in drop]
    scored = {k for k, s in status.items() if s == "confirmed"} | (set(suspect) & set(keep))
    by_id = {t["id"]: t for t in tasks}
    res: dict[str, Any] = {"checks": len(status), "confirmed": sum(s == "confirmed" for s in status.values()),
                           "suspect": suspect, "kept": sorted(set(suspect) & set(keep)),
                           "dropped": sorted(set(suspect) & set(drop)), "scored_checks": len(scored),
                           "thread_diagnostics": thread_diagnostics(tasks),
                           "models": {m: rates(rows, scored, by_id) for m, rows in runs.items()}}
    fails = {m: failures(rows, scored, m) for m, rows in runs.items()}
    res["review_counts"] = {m: {c: sum(review.get(f["key"]) == c for f in fs) for c in REVIEW_CLASSES}
                            | {"unreviewed": sum(f["key"] not in review for f in fs)} for m, fs in fails.items()}
    bad = sorted(v for v in set(review.values()) if v not in REVIEW_CLASSES)
    if bad:
        raise ValueError(f"unknown review classes {bad}")
    if pending:
        res["decision"] = {"decision": "pending: suspect checks need a verdict", "pending": pending}
        return res
    h = res["models"].get(TEST, {}).get("by_class", {}).get("all", {"failed": 0, "total": 0, "rate": 0.0})
    dec: dict[str, Any] = {"haiku_raw": h, "threshold": THRESHOLD}
    if h["total"] == 0:
        dec["decision"] = "pending: no haiku outcomes"
    elif h["rate"] < THRESHOLD:
        dec["decision"] = "no-go: raw failure rate below threshold"
    else:
        unreviewed = [f["key"] for f in fails[TEST] if f["key"] not in review]
        real = sum(review.get(f["key"]) in ("wrong_value", "omitted") for f in fails[TEST])
        dec["haiku_real"] = {"failed": real, "total": h["total"], "rate": round(real / h["total"], 4)}
        if unreviewed:
            dec["decision"] = "pending: haiku failures need review"
            dec["unreviewed"] = unreviewed
        else:
            dec["decision"] = ("go: v3 uses work orders" if real / h["total"] >= THRESHOLD
                               else "checker repair: raw rate at threshold but real rate below")
    res["decision"] = dec
    return res


def worksheet(runs: dict[str, list[dict[str, Any]]], tasks: list[dict[str, Any]]) -> str:
    """Every failed check per run with the check's item, patterns and any match, for review."""
    checks = {f"{t['id']}:{c['id']}": c for t in tasks for c in t["checks"]}
    lines = []
    for m, rows in runs.items():
        for r in rows:
            fs = [c for c in r["checks"] if not c["passed"]]
            lines.append(f"== {m} {r['task']} rep={r['repeat']} failed={len(fs)}/{len(r['checks'])} {r['error']}")
            for c in fs:
                spec = checks[f"{r['task']}:{c['id']}"]
                lines.append(f"  {c['id']} {c['kind']}/{','.join(c['tags'])} item={spec['item']!r} "
                             f"any_of={spec['any_of']} match={c['match']!r}")
    return "\n".join(lines)


def load_runs() -> dict[str, list[dict[str, Any]]]:
    return {m: json.loads((DIR / f"{m}.json").read_text(encoding="utf-8"))["rows"]
            for m in (TEST, *REFERENCE) if (DIR / f"{m}.json").exists()}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--keep", nargs="*", default=[], help="suspect checks the review kept (task:check)")
    ap.add_argument("--drop", nargs="*", default=[], help="suspect checks the review dropped (task:check)")
    ap.add_argument("--worksheet", action="store_true")
    a = ap.parse_args(argv)
    runs, tasks = load_runs(), wo.load_tasks(TASKS)
    if a.worksheet:
        print(worksheet(runs, tasks))
        return 0
    rp = DIR / "review.json"
    review = json.loads(rp.read_text(encoding="utf-8"))["classes"] if rp.exists() else {}
    res = analyse(runs, tasks, set(a.keep), set(a.drop), review)
    print(json.dumps(res, indent=1))
    (DIR / "analysis.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
