"""Elicitation benchmark (v1): does the elicitor flag the ambiguities a careful
reader would flag, and stay quiet on precise requests?

Gold labels are (kind, span) pairs, compared case-insensitively. Scores are
micro precision / recall / F1 over all items, plus "readiness accuracy": how
often the elicitor's ready/not-ready verdict matches the gold verdict.

Limitation: v1 labels were written by the same agent that wrote the elicitor,
in the same session. Treat scores as a regression baseline, not as evidence of
real-world quality. An independently labelled set is a Cycle 2/3 task.

    python -m research.benchmarks.elicitation_bench [--json] [--verbose]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from tbs.elicitation import elicit

DATA = Path(__file__).parent / "data" / "elicitation_v1.jsonl"


def load(path: Path = DATA) -> list[dict]:
    return [json.loads(l) for l in path.read_text().splitlines() if l.strip()]


def score(items: list[dict], elicit_fn=elicit) -> dict:
    tp = fp = fn = 0
    ready_hits = 0
    per_item = []
    for it in items:
        res = elicit_fn(it["text"])
        pred = {(a.kind, a.span.lower()) for a in res.ambiguities}
        gold = {(k, s.lower()) for k, s in it["gold"]}
        t, f_p, f_n = len(pred & gold), len(pred - gold), len(gold - pred)
        tp, fp, fn = tp + t, fp + f_p, fn + f_n
        ready_hits += int((not pred) == (not gold))
        per_item.append({"id": it["id"], "tp": t, "fp": sorted(pred - gold), "fn": sorted(gold - pred)})
    p = tp / (tp + fp) if tp + fp else 1.0
    r = tp / (tp + fn) if tp + fn else 1.0
    f1 = 2 * p * r / (p + r) if p + r else 0.0
    return {"benchmark": "elicitation_v1", "items": len(items), "tp": tp, "fp": fp, "fn": fn,
            "precision": round(p, 4), "recall": round(r, 4), "f1": round(f1, 4),
            "readiness_accuracy": round(ready_hits / len(items), 4), "per_item": per_item}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--verbose", action="store_true")
    a = ap.parse_args()
    s = score(load())
    if not a.verbose:
        s = {k: v for k, v in s.items() if k != "per_item"}
    if a.json:
        print(json.dumps(s))
    else:
        print(json.dumps(s, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
