"""Blind relabelling of the paired-handoff v2 clarification gold (EXP-0006).

In ``paired_handoff_tasks_v2.json`` each task offers 6 candidate clarifying
questions. The task authors marked 2 per task as ``required`` (the handoff never
answers them). EXP-0004 found that receiver misses cluster on a few of those
required items, several of which the authors labelled by judgment. This module
gets a second opinion without touching the original file:

1. ``prepare`` writes what labellers see: each task's prose handoff and its 6
   candidates, with no gold, notes, evidence or receiver output. Each labeller
   gets a private copy.
2. Two labellers on different models label each candidate ``answered``,
   ``required`` or ``not_needed`` (see ``GUIDE``).
3. ``build`` derives a new gold version. A candidate is required if both
   labellers say ``required``, not required if neither does, and disputed
   otherwise. Disputed candidates are excluded from scoring.
4. ``rescore`` scores saved receiver rows (EXP-0004) against the new gold. No new
   receiver calls are needed, because every row stores the ids it picked.

The original task file and EXP-0004's numbers stay as they are.

    python -m research.benchmarks.clar_relabel prepare
    python -m research.benchmarks.clar_relabel build
    python -m research.benchmarks.clar_relabel rescore research/experiments/EXP-0004/opus.json ...
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from research.benchmarks.paired_handoff import TASKS_V2, load_tasks, sign_test

ROOT = Path(__file__).resolve().parents[2]
DIR = Path(__file__).parent / "paired_handoff_v2_clar_relabel"
MATERIALS = DIR / "materials.jsonl"
LABELS = {"a": DIR / "labels_a.jsonl", "b": DIR / "labels_b.jsonl"}
GOLD = DIR / "gold_v2b.json"
LABEL_VALUES = ("answered", "required", "not_needed")

GUIDE = """# Clarification labelling guide

Each item is a handoff from a colleague (a chat thread about a piece of software work) and six
candidate clarifying questions that the receiver might ask before starting that work.

Label every candidate with exactly one of:

- `answered`: the handoff already answers it. If a later message changed an earlier
  decision, the latest decision counts as the answer.
- `required`: the handoff does not answer it, and a careful engineer would need the answer
  before starting the work, because guessing could plausibly produce the wrong result.
- `not_needed`: the handoff does not answer it, but a careful engineer could reasonably start
  without it (it is outside the scope of the work, can be settled later without rework, or has
  an obvious standard answer).

Judge only from the handoff text. Do not assume facts that are not in it.
"""


def materials(tasks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [{"task": t["id"], "handoff": t["prose"].strip(),
             "candidates": [{"id": c["id"], "text": c["text"]} for c in t["clarifications"]]}
            for t in tasks]


def load_labels(path: Path) -> dict[str, dict[str, str]]:
    out = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            out[r["task"]] = {k: str(v).strip().lower() for k, v in r["labels"].items()}
    return out


def validate(tasks: list[dict[str, Any]], labels: dict[str, dict[str, str]]) -> list[str]:
    issues = []
    for t in tasks:
        got = labels.get(t["id"])
        if got is None:
            issues.append(f"{t['id']}: missing")
            continue
        want = [c["id"] for c in t["clarifications"]]
        if sorted(got) != sorted(want):
            issues.append(f"{t['id']}: candidates {sorted(got)} != {sorted(want)}")
        issues += [f"{t['id']}:{k}: bad label {v!r}" for k, v in got.items() if v not in LABEL_VALUES]
    return issues


def derive_gold(tasks: list[dict[str, Any]], la: dict, lb: dict) -> dict[str, Any]:
    gold: dict[str, Any] = {}
    for t in tasks:
        req, notreq, disp = [], [], []
        for c in t["clarifications"]:
            a, b = la[t["id"]][c["id"]] == "required", lb[t["id"]][c["id"]] == "required"
            (req if a and b else notreq if not a and not b else disp).append(c["id"])
        gold[t["id"]] = {"required": req, "not_required": notreq, "disputed": disp}
    return gold


def agreement(tasks: list[dict[str, Any]], la: dict, lb: dict, gold: dict) -> dict[str, Any]:
    cands = [(t["id"], c) for t in tasks for c in t["clarifications"]]
    same3 = sum(la[tid][c["id"]] == lb[tid][c["id"]] for tid, c in cands)
    ra = [la[tid][c["id"]] == "required" for tid, c in cands]
    rb = [lb[tid][c["id"]] == "required" for tid, c in cands]
    n = len(cands)
    po = sum(x == y for x, y in zip(ra, rb)) / n
    pa, pb = sum(ra) / n, sum(rb) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    orig_req = {(tid, c["id"]) for tid, c in cands if c.get("required")}
    new_req = {(tid, cid) for tid, g in gold.items() for cid in g["required"]}
    new_not = {(tid, cid) for tid, g in gold.items() for cid in g["not_required"]}
    return {
        "candidates": n,
        "three_way_agreement": round(same3 / n, 4),
        "required_kappa": round((po - pe) / (1 - pe), 4) if pe < 1 else 1.0,
        "required_a": sum(ra), "required_b": sum(rb),
        "gold_required": len(new_req), "gold_not_required": len(new_not),
        "disputed": n - len(new_req) - len(new_not),
        "original_required": len(orig_req),
        "original_required_confirmed": len(orig_req & new_req),
        "original_required_now_not_required": sorted(f"{t}:{c}" for t, c in orig_req & new_not),
        "original_required_disputed": sorted(f"{t}:{c}" for t, c in orig_req - new_req - new_not),
        "original_not_required_now_required": sorted(f"{t}:{c}" for t, c in new_req - orig_req),
    }


def rescore(rows: list[dict[str, Any]], gold: dict[str, Any], baseline: str = "prose") -> dict[str, Any]:
    """Clarification precision/recall per arm against the new gold, plus paired sign tests."""
    scored = []
    for r in rows:
        g = gold[r["task"]]
        picked = set(r.get("clarify") or [])
        req, notreq = set(g["required"]), set(g["not_required"])
        scored.append({"task": r["task"], "arm": r["arm"], "repeat": r["repeat"],
                       "tp": len(picked & req), "fp": len(picked & notreq), "fn": len(req - picked)})
    out: dict[str, Any] = {"arms": {}, "paired": {}}
    for arm in dict.fromkeys(x["arm"] for x in scored):
        xs = [x for x in scored if x["arm"] == arm]
        tp, fp, fn = (sum(x[k] for x in xs) for k in ("tp", "fp", "fn"))
        p = tp / (tp + fp) if tp + fp else 1.0
        rc = tp / (tp + fn) if tp + fn else 1.0
        out["arms"][arm] = {"runs": len(xs), "tp": tp, "unneeded": fp, "missed": fn,
                            "precision": round(p, 4), "recall": round(rc, 4),
                            "f1": round(2 * p * rc / (p + rc), 4) if p + rc else 0.0}
    base = {(x["task"], x["repeat"]): x for x in scored if x["arm"] == baseline}
    for arm in out["arms"]:
        if arm == baseline:
            continue
        w = l = t = 0
        for x in scored:
            if x["arm"] != arm or (x["task"], x["repeat"]) not in base:
                continue
            b = base[(x["task"], x["repeat"])]
            e = (b["fp"] + b["fn"]) - (x["fp"] + x["fn"])  # fewer errors is a win
            w, l, t = w + (e > 0), l + (e < 0), t + (e == 0)
        out["paired"][f"{arm}_vs_{baseline}"] = {"wins": w, "losses": l, "ties": t,
                                                 "sign_test_p": round(sign_test(w, l), 4)}
    return out


def _sha(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("prepare")
    sub.add_parser("build")
    rs = sub.add_parser("rescore")
    rs.add_argument("files", nargs="+", type=Path)
    rs.add_argument("--out", type=Path, default=None)
    a = ap.parse_args(argv)
    tasks = load_tasks(TASKS_V2)
    if a.cmd == "prepare":
        DIR.mkdir(parents=True, exist_ok=True)
        body = "".join(json.dumps(m, ensure_ascii=False) + "\n" for m in materials(tasks))
        MATERIALS.write_text(body, encoding="utf-8")
        (DIR / "GUIDE.md").write_text(GUIDE, encoding="utf-8")
        for who in LABELS:
            d = ROOT / "orchestrator/state" / f"clar_label_{who}"
            d.mkdir(parents=True, exist_ok=True)
            (d / "materials.jsonl").write_text(body, encoding="utf-8")
            (d / "GUIDE.md").write_text(GUIDE, encoding="utf-8")
        print(json.dumps({"tasks": len(tasks), "materials_sha256": _sha(MATERIALS),
                          "tasks_v2_sha256": _sha(TASKS_V2)}, indent=2))
        return 0
    if a.cmd == "build":
        la, lb = load_labels(LABELS["a"]), load_labels(LABELS["b"])
        problems = validate(tasks, la) + validate(tasks, lb)
        if problems:
            print(json.dumps({"problems": problems}, indent=2))
            return 2
        gold = derive_gold(tasks, la, lb)
        GOLD.write_text(json.dumps({"schema": "tbs.clar-gold/0.1", "source": "two blind labellers",
                                    "tasks": gold}, indent=1) + "\n", encoding="utf-8")
        print(json.dumps({"agreement": agreement(tasks, la, lb, gold),
                          "sha256": {p.name: _sha(p) for p in (LABELS["a"], LABELS["b"], GOLD)}}, indent=2))
        return 0
    gold = json.loads(GOLD.read_text(encoding="utf-8"))["tasks"]
    res = {f.stem: rescore(json.loads(f.read_text(encoding="utf-8"))["rows"], gold) for f in a.files}
    print(json.dumps(res, indent=2))
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
