"""EXP-0024, descriptive: do the failed forbidden checks name an old value as history, or use it?

Session 34's git-ignored ``orchestrator/state/s34_forbidden_cues.py``, committed by runner session
35 with the same cue pattern and parent rule, plus per-arm counts and a ``--json`` output. Not a
registered file: it was written after EXP-0024's analysis was final and changes no score
(directive rule 6).

For each failed forbidden check of the chosen arms at one level of EXP-0024's held-out rows, it
finds every artifact line a pattern of the check matches. The failure counts as **cued** when each
such line, or its parent key line (the nearest line above it with less indentation), carries a
set-aside cue (``CUE``: supersedes, rejected, replaced, out of date, do not use, moved from, ...).
Uncued failures are printed (and listed in the JSON) for reading one by one.

    python3 -m research.experiments.exp_0024_forbidden_cues 2,3,3L,4 G1 [--json OUT]
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

from research.benchmarks import cross_context as cc

ROOT = Path(__file__).resolve().parents[2]
TASKS = ROOT / "research/benchmarks/cross_context_v1/heldout.json"
ROWS = ROOT / "research/experiments/EXP-0024/runs/heldout.json"
CUE = re.compile(r"supersed|replac|reject|out of date|out-of-date|do not|don't|not use|ignore|moved from|"
                 r"raised from|lowered from|changed from|previous|earlier|\bold\b|instead of|overrul|"
                 r"not in effect|not_in_effect|no longer|formerly|\bwas\b|proposed|not the|was_|_was\b|"
                 r"history|prior|until it changed|from \S+ to", re.I)


def parent(lines: list[str], i: int) -> str:
    ind = len(lines[i]) - len(lines[i].lstrip())
    for j in range(i - 1, -1, -1):
        s = lines[j]
        if s.strip() and len(s) - len(s.lstrip()) < ind:
            return s.strip()
    return ""


def review(arms: list[str], level: str) -> dict:
    tasks = {t["id"]: t for t in cc.load_tasks(TASKS)}
    rows = json.loads(ROWS.read_text(encoding="utf-8"))["rows"]
    total, cued, uncued = Counter(), Counter(), []
    for r in rows:
        if r["arm"] not in arms or r["level"] != level:
            continue
        t = tasks[r["task"]]
        lines = (r.get("text") or "").splitlines()
        for c in r["checks"]:
            if c["kind"] != "forbidden" or c["passed"]:
                continue
            total[r["arm"]] += 1
            chk = next(x for x in t["checks"] if x["id"] == c["id"])
            hits = sorted({i for pat in chk["any_of"] for i, ln in enumerate(lines) if re.search(pat, ln, re.I)})
            ok = [i for i in hits if CUE.search(lines[i]) or CUE.search(parent(lines, i))]
            if ok and len(ok) == len(hits):
                cued[r["arm"]] += 1
                continue
            uncued.append({"key": r["key"], "arm": r["arm"], "check": c["id"], "tag": chk["tags"][0],
                           "item": chk["item"],
                           "lines": [{"line": i + 1, "cue": i in ok, "text": lines[i].strip()[:220],
                                      "parent": parent(lines, i)[:80]} for i in hits[:4]]})
    return {"arms": arms, "level": level, "failures": dict(total), "cued": dict(cued),
            "uncued_by_arm": dict(Counter(u["arm"] for u in uncued)), "total": sum(total.values()),
            "total_cued": sum(cued.values()), "uncued": uncued}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("arms", help="comma-separated arms, e.g. 2,3,3L,4")
    ap.add_argument("level", choices=("G0", "G1"))
    ap.add_argument("--json", type=Path, help="also write the result as JSON")
    a = ap.parse_args(argv)
    res = review(a.arms.split(","), a.level)
    for u in res["uncued"]:
        print("== %s %s %s item=%s" % (u["key"], u["check"], u["tag"], u["item"]))
        for ln in u["lines"]:
            print("   %3d [%s] %s || parent: %s" % (ln["line"], "cue" if ln["cue"] else "NO CUE", ln["text"][:170],
                                                    ln["parent"][:60]))
    print("forbidden failures", res["total"], "every matching line cued", res["total_cued"])
    print("by arm: failures", res["failures"], "cued", res["cued"], "uncued", res["uncued_by_arm"])
    if a.json:
        a.json.write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
