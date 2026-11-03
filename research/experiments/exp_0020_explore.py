"""EXP-0020 exploratory analyses (not pre-registered; defined after seeing the questions and results).

- ``by-check``: per scored value, how often each arm's revisions recovered it (lost in the draft,
  carried in the revision) and dropped it (carried in the draft, lost in the revision).
- ``targeted``: does a question that points at a lost value recover it? Keyword rules written after
  reading the questions (non-blind):
  - direct: "unlock" or "freeze" points at the write-freeze flag (W02.k7, set at the freeze and
    removed at the unlock); "Slack" points at the warning channel (W03.k7);
  - indirect, found by a second, broader search: "what happens to requests" (beyond a burst) points
    at the 429 status (W04.k11); "old primary" or "from and to" (versions) points at the old host
    (W02.k1, inv-pg12-a1).

  Per draft that lost the value: whether such a question was asked, and how many of the 3
  revisions per arm recovered it.

    python3 -m research.experiments.exp_0020_explore by-check
    python3 -m research.experiments.exp_0020_explore targeted
"""

from __future__ import annotations

import argparse
import json
import re
from typing import Any

from research.benchmarks import work_order as wo
from research.experiments import exp_0015 as ex
from research.experiments import exp_0018 as e18
from research.experiments import exp_0020 as e20

TARGETS = {"W02.k7": re.compile(r"\bunlock|\bfreeze", re.I), "W03.k7": re.compile(r"\bslack\b", re.I),
           "W04.k11": re.compile(r"happens to requests", re.I),
           "W02.k1": re.compile(r"old primary|from and to", re.I)}


def _lost(hs: list[dict[str, Any]]) -> dict[str, set[str]]:
    return {h["draft"]: set(h["fidelity"]["lost"]) for h in hs if h["arm"] == "draft"}


def by_check(hs: list[dict[str, Any]]) -> dict[str, dict[str, list[int]]]:
    """check -> arm -> [recovered, dropped], over that arm's revisions."""
    lost0 = _lost(hs)
    out: dict[str, dict[str, list[int]]] = {}
    for h in hs:
        if h["arm"] not in e20.ARMS:
            continue
        mine = set(h["fidelity"]["lost"])
        for cid in lost0[h["draft"]] - mine:
            out.setdefault(cid, {a: [0, 0] for a in e20.ARMS})[h["arm"]][0] += 1
        for cid in mine - lost0[h["draft"]]:
            out.setdefault(cid, {a: [0, 0] for a in e20.ARMS})[h["arm"]][1] += 1
    return dict(sorted(out.items()))


def targeted(hs: list[dict[str, Any]], elicited: list[dict[str, Any]], check: str,
             pattern: re.Pattern[str]) -> list[dict[str, Any]]:
    """Drafts that lost ``check``: was a matching question asked, and how many revisions recovered it?"""
    lost0 = _lost(hs)
    asked = {e["draft"]: any(pattern.search(q) for q in e20.questions(e["issues"] or [])) for e in elicited}
    rows = []
    for draft in sorted(lost0, key=lambda k: int(k.rsplit("r", 1)[1])):
        if check not in lost0[draft]:
            continue
        rec = {a: sum(check not in h["fidelity"]["lost"] for h in hs if h["arm"] == a and h["draft"] == draft)
               for a in e20.ARMS}
        rows.append({"draft": draft, "asked": asked.get(draft, False), **rec})
    return rows


def summarize_targeted(rows: list[dict[str, Any]]) -> dict[str, Any]:
    out = {}
    for asked in (True, False):
        mine = [r for r in rows if r["asked"] is asked]
        out["asked" if asked else "not_asked"] = {"drafts": len(mine),
                                                  **{a: sum(r[a] for r in mine) for a in e20.ARMS}}
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=("by-check", "targeted"))
    a = ap.parse_args(argv)
    task = wo.load_tasks(e18.TASKS)[0]
    drafts = e20.load_drafts()
    elicited = ex._load(e20.DIR / "elicitor.json")["rows"]
    hs = e20.handoffs(task, drafts, elicited, ex._load(e20.DIR / "revisions.json")["rows"])
    if a.cmd == "by-check":
        print(json.dumps(by_check(hs), indent=1))
        return 0
    res: dict[str, Any] = {}
    for check, pat in TARGETS.items():
        rows = targeted(hs, elicited, check, pat)
        res[check] = {"per_draft": rows, "summary": summarize_targeted(rows)}
    lost_pairs = sum(len(h["fidelity"]["lost"]) for h in hs if h["arm"] == "draft")
    res["total"] = {"lost_values_in_drafts": lost_pairs,
                    **{k: sum(v["summary"]["asked"][k] for v in res.values()) for k in ("drafts", *e20.ARMS)}}
    print(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
