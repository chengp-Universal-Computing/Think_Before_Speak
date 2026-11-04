"""EXP-0012 pilot analysis: long-thread clarification picks re-scored on blind gold v3b.

Implements the rule in EXP-0012-long-thread-clarification-relabel.md. No receiver calls: the
saved EXP-0010 and EXP-0011 rows store the candidate ids each run picked.

- Each saved file is scored under the original (author) gold and under gold v3b
  (``paired_handoff_v3_clar_relabel/gold_v3b.json``). Required-ask recall counts v3b-required
  candidates; unneeded asks are picks of v3b not-required candidates; disputed picks are
  counted separately and excluded from both.
- Files are pooled per model (haiku 18 runs, opus 8, sonnet 8).
- Go for a clarification-centred v3 if v3b has at least 2 required candidates and haiku's
  pooled recall on them is at most 0.5. No-go otherwise.

    python3 -m research.experiments.exp_0012     # writes EXP-0012/analysis.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from research.benchmarks import clar_relabel as cr
from research.benchmarks.paired_handoff import load_tasks

EXP = Path(__file__).parent
OUT = EXP / "EXP-0012" / "analysis.json"
BENCH = Path(cr.__file__).parent
TASK_FILES = {  # frozen sha256 recorded in EXP-0010 and EXP-0011
    "cued": (BENCH / "paired_handoff_v3_combine_pilot" / "tasks.json",
             "c6be8e2ed04bff1585d794dbf80bcd62c081e5ea4096db854796c04d15b72d3c"),
    "uncued": (BENCH / "paired_handoff_v3_cue_ablation" / "tasks.json",
               "daa72bbdf2ce1a1defafbff14a87e03491dd305b5aad85d2e715c3bfb697a811"),
}
FILES = {  # model -> [(saved rows, condition)]
    "haiku": [("EXP-0010/haiku.json", "cued"), ("EXP-0011/haiku_cued.json", "cued"),
              ("EXP-0011/haiku.json", "uncued")],
    "opus": [("EXP-0010/opus.json", "cued"), ("EXP-0011/opus.json", "uncued")],
    "sonnet": [("EXP-0010/sonnet.json", "cued"), ("EXP-0011/sonnet.json", "uncued")],
}
MIN_REQUIRED = 2
MAX_HAIKU_RECALL = 0.5


def original_gold(tasks: list[dict[str, Any]]) -> dict[str, Any]:
    return {t["id"]: {"required": [c["id"] for c in t["clarifications"] if c.get("required")],
                      "not_required": [c["id"] for c in t["clarifications"] if not c.get("required")],
                      "disputed": []} for t in tasks}


def score(rows: list[dict[str, Any]], gold: dict[str, Any]) -> dict[str, Any]:
    tp = fp = fn = disp = 0
    picks: dict[str, int] = {}
    for r in rows:
        g = gold[r["task"]]
        picked = set(r.get("clarify") or [])
        req, notreq = set(g["required"]), set(g["not_required"])
        tp, fp, fn = tp + len(picked & req), fp + len(picked & notreq), fn + len(req - picked)
        disp += len(picked & set(g["disputed"]))
        for cid in picked:
            picks[f"{r['task']}:{cid}"] = picks.get(f"{r['task']}:{cid}", 0) + 1
    return {"runs": len(rows), "required_asks": tp + fn, "asked": tp, "missed": fn, "unneeded": fp,
            "disputed_picks": disp,
            "recall": round(tp / (tp + fn), 4) if tp + fn else None,
            "precision": round(tp / (tp + fp), 4) if tp + fp else None,
            "picks": dict(sorted(picks.items()))}


def decide(gold: dict[str, Any], haiku: dict[str, Any]) -> dict[str, Any]:
    n_req = sum(len(g["required"]) for g in gold.values())
    rec = haiku["recall"]
    go = n_req >= MIN_REQUIRED and rec is not None and rec <= MAX_HAIKU_RECALL
    return {"v3b_required": n_req, "haiku_pooled_recall": rec,
            "rule": f"go if v3b_required >= {MIN_REQUIRED} and haiku pooled recall <= {MAX_HAIKU_RECALL}",
            "decision": "go: clarification-centred v3" if go else "no-go: work-applying v3"}


def analyse(rows_by_file: dict[str, list[dict[str, Any]]], tasks: list[dict[str, Any]],
            gold_v3b: dict[str, Any]) -> dict[str, Any]:
    golds = {"original": original_gold(tasks), "v3b": gold_v3b}
    out: dict[str, Any] = {"gold_v3b": gold_v3b, "files": {}, "pooled": {}}
    for model, files in FILES.items():
        mine = [(f, cond) for f, cond in files if f in rows_by_file]
        for f, cond in mine:
            out["files"][f] = {"model": model, "condition": cond,
                               **{g: score(rows_by_file[f], gold) for g, gold in golds.items()}}
        if mine:
            pooled = [r for f, _ in mine for r in rows_by_file[f]]
            out["pooled"][model] = {g: score(pooled, gold) for g, gold in golds.items()}
    if "haiku" in out["pooled"]:
        out["decision"] = decide(gold_v3b, out["pooled"]["haiku"]["v3b"])
    return out


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.parse_args(argv)
    for cond, (path, sha) in TASK_FILES.items():
        if _sha(path) != sha:
            raise SystemExit(f"{path} changed since it was frozen ({cond})")
    s = cr.SETS["v3pilot"]
    tasks = load_tasks(s.tasks)
    la, lb = cr.load_labels(s.labels["a"]), cr.load_labels(s.labels["b"])
    gold = json.loads(s.gold.read_text(encoding="utf-8"))["tasks"]
    if gold != cr.derive_gold(tasks, la, lb):
        raise SystemExit("gold_v3b.json does not match the label files; re-run clar_relabel build")
    rows = {}
    for files in FILES.values():
        for f, cond in files:
            data = json.loads((EXP / f).read_text(encoding="utf-8"))
            if Path(data["meta"]["tasks_file"]).name != "tasks.json" or \
                    Path(data["meta"]["tasks_file"]).parent.name != TASK_FILES[cond][0].parent.name:
                raise SystemExit(f"{f}: tasks file {data['meta']['tasks_file']} is not the {cond} file")
            rows[f] = data["rows"]
    res = analyse(rows, tasks, gold)
    res["agreement"] = cr.agreement(tasks, la, lb, gold)
    res["labels"] = {"a": la, "b": lb}
    res["sha256"] = {p.name: _sha(p) for p in (s.materials, s.labels["a"], s.labels["b"], s.gold)}
    print(json.dumps({k: res[k] for k in ("decision", "agreement", "pooled")}, indent=1))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
