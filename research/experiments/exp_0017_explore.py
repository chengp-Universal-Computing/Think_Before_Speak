"""EXP-0017 exploratory analyses (run after the pre-registered analysis; not decision rules).

    python3 -m research.experiments.exp_0017_explore fails             # every failed required check
    python3 -m research.experiments.exp_0017_explore output            # output size and cost, paired
    python3 -m research.experiments.exp_0017_explore context t002 t003 # wider blind trap window

``context`` reads ``EXP-0017/trap_key.json`` but prints only the rid, check, item and artifact
text, never the arm, run key or handoff, so it can be used during blind labelling.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from research.benchmarks import blind_sender as bs
from research.benchmarks import work_order as wo
from research.benchmarks.paired_handoff import sign_test
from research.experiments import exp_0016
from research.experiments import exp_0017 as x

TASKS = Path(__file__).resolve().parents[1] / "benchmarks" / "work_order_pilot2" / "tasks.json"
SET_ASIDE = re.compile(r"exclu|remov|prohibit|reject|supersed|deprecat|do_not|not_used|legacy", re.I)


def required_failures(tasks: list[dict[str, Any]], rows: list[dict[str, Any]],
                      packets: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Failed required checks, each with whether the arm's rendering carries the value."""
    by_id = {t["id"]: t for t in tasks}
    lost = {}
    for p in packets:
        r = x.renderings(p["task"], p["packet"])
        lost[p["key"]] = {arm: set(bs.fidelity(by_id[p["task"]], exp_0016.normalize(bs.scrub_hashes(r[arm])))["lost"])
                          for arm in x.ARMS}
    out = []
    for r in x.score(tasks, rows):
        if r["error"]:
            continue
        items = {c["id"]: c["item"] for c in by_id[r["task"]]["checks"]}
        for c in r["checks"]:
            if c["kind"] == "required" and not c["passed"]:
                arm = "md" if r["arm"] == "saved" else r["arm"]
                out.append({"arm": r["arm"], "key": r["key"], "check": c["id"], "item": items[c["id"]],
                            "carried": c["id"] not in lost[r["handoff"]][arm],
                            "todo_lines": [ln.strip() for ln in (r["text"] or "").splitlines() if "TODO" in ln][:3]})
    return out


def _mean(xs: list[float]) -> float:
    return sum(xs) / len(xs)


def output_pairs(rows: list[dict[str, Any]], a: str = "compact", b: str = "md") -> dict[str, Any]:
    """Per-handoff means of output size and cost, arm a against arm b (sign test over handoffs)."""
    per: dict[str, dict[str, list[tuple[float, ...]]]] = {}
    for r in rows:
        if r["error"]:
            continue
        text = r["text"] or ""
        per.setdefault(r["handoff"], {}).setdefault(r["arm"], []).append(
            (r["output_tokens"], len(text), sum(bool(SET_ASIDE.search(ln)) for ln in text.splitlines()),
             r["cost_usd"] or 0.0, r["input_tokens"] + r["output_tokens"]))
    keys = sorted(k for k, v in per.items() if a in v and b in v)
    out: dict[str, Any] = {"handoffs": len(keys)}
    for i, name in enumerate(("output_tokens", "artifact_chars", "set_aside_header_lines", "cost_usd",
                              "total_tokens")):
        ma = [_mean([t[i] for t in per[k][a]]) for k in keys]
        mb = [_mean([t[i] for t in per[k][b]]) for k in keys]
        hi = sum(p > q for p, q in zip(ma, mb))
        lo = sum(p < q for p, q in zip(ma, mb))
        out[name] = {a: round(_mean(ma), 4), b: round(_mean(mb), 4), f"{a}_higher": hi, f"{a}_lower": lo,
                     "ties": len(keys) - hi - lo, "sign_p": round(sign_test(hi, lo), 4)}
    return out


def trap_window(item: dict[str, Any], text: str, before: int = 420, after: int = 160) -> str:
    """A wider window of the artifact around one blind trap item (no arm, key or handoff)."""
    pos = text.find(item["match"])
    head = f"===== {item['rid']}  {item['task'].split('-')[0]}:{item['check']}  [{item['item']}]"
    if pos < 0:
        return head + "\n(excerpt not found)"
    return head + "\n" + text[max(0, pos - before):pos + len(item["match"]) + after]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=("fails", "output", "context"))
    ap.add_argument("rids", nargs="*")
    a = ap.parse_args(argv)
    rows = x.ex._load(x.DIR / "receivers.json")["rows"]
    if a.cmd == "fails":
        tasks = wo.load_tasks(TASKS)
        for f in required_failures(tasks, rows + x.saved_control_rows(), x.load_packets()):
            print(json.dumps(f, ensure_ascii=False))
    elif a.cmd == "output":
        print(json.dumps(output_pairs(rows), indent=1))
    else:
        key = {it["rid"]: it for it in x.ex._load(x.DIR / "trap_key.json")}
        texts = {r["key"]: r["text"] or "" for r in rows}
        for rid in a.rids:
            print(trap_window(key[rid], texts[key[rid]["key"]]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
