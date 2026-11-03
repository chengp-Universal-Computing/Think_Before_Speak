"""EXP-0009 pilot analysis: are long, trap-dense threads off the ceiling for haiku?

Implements the rule in EXP-0009-long-thread-ceiling-pilot.md:
- a question is *confirmed* if at least one reference run (opus or sonnet) answers it as the
  gold does, and *suspect* if every reference run disagrees with the gold;
- haiku's error rate is computed on confirmed questions plus suspect questions that the
  session's review kept (``--keep task:qid``);
- go if that error rate is at least 5%.

    python3 -m research.experiments.exp_0009 [--keep P01:q7 ...]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

DIR = Path(__file__).parent / "EXP-0009"
REFERENCE = ("opus", "sonnet")
TEST = "haiku"
GO_ERROR_RATE = 0.05


def per_question(rows: list[dict[str, Any]]) -> dict[str, list[bool]]:
    """task:qid -> list of correct flags over runs (rows with errors count as wrong)."""
    out: dict[str, list[bool]] = {}
    for r in rows:
        for q in r["per_question"]:
            out.setdefault(f"{r['task'].split('-')[0]}:{q['id']}", []).append(bool(q["correct"]))
    return out


def classify(ref: dict[str, dict[str, list[bool]]]) -> dict[str, str]:
    keys = sorted({k for m in ref.values() for k in m})
    return {k: "confirmed" if any(any(m.get(k, [])) for m in ref.values()) else "suspect" for k in keys}


def analyse(runs: dict[str, list[dict[str, Any]]], keep: set[str] = frozenset()) -> dict[str, Any]:
    ref = {m: per_question(runs[m]) for m in REFERENCE if m in runs}
    status = classify(ref)
    scored = {k for k, s in status.items() if s == "confirmed" or k in keep}
    out: dict[str, Any] = {"questions": len(status),
                           "confirmed": sum(s == "confirmed" for s in status.values()),
                           "suspect": sorted(k for k, s in status.items() if s == "suspect"),
                           "suspect_kept": sorted(keep & set(status)), "models": {}}
    for m, rows in runs.items():
        pq = per_question(rows)
        flags = [f for k in scored for f in pq.get(k, [])]
        wrong = {k: sum(not f for f in pq.get(k, [])) for k in sorted(scored) if not all(pq.get(k, [True]))}
        out["models"][m] = {"runs": len(rows), "errors": sum(bool(r["error"]) for r in rows),
                            "answers": len(flags), "wrong": sum(not f for f in flags),
                            "error_rate": round(sum(not f for f in flags) / max(1, len(flags)), 4),
                            "wrong_by_question": wrong}
    if TEST in out["models"]:
        rate = out["models"][TEST]["error_rate"]
        out["decision"] = "go" if rate >= GO_ERROR_RATE else "no-go"
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--keep", nargs="*", default=[], help="suspect questions the review kept (task:qid)")
    a = ap.parse_args(argv)
    runs = {m: json.loads((DIR / f"{m}.json").read_text(encoding="utf-8"))["rows"]
            for m in (TEST, *REFERENCE) if (DIR / f"{m}.json").exists()}
    res = analyse(runs, set(a.keep))
    print(json.dumps(res, indent=1))
    (DIR / "analysis.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
