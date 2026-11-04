"""EXP-0030: audit of the checker v2 candidate against recorded artifacts (runner session 35).

Descriptive. Nothing is rescored: every registered result keeps its v1 score (directive rule 6).
The script re-reads stored artifacts, scores each with v1 (``work_order.check_artifact``) and v2
(``checker_v2.check_artifact``), and lists every check whose result differs (a *flip*).

- ``design``: EXP-0024's 21 recorded checker misses (review.json), the forms v2 was written from;
  in-sample, so passing them shows only that the rules do what they say.
- ``gold_h01_k7``: the gold runs behind the check session 34 dropped (H01:k7); seen, also in-sample.
- ``exp0024``: every EXP-0024 row (dev, held-out, gold): flips by arm and level, each required
  flip joined to the review's class, and referent outcome changes. Arm 1 must not newly pass.
- ``references``: every task's reference artifact must still pass every v2 check.
- ``null``: the null receiver's artifact must pass no required check.
- ``mutations``: each design miss with its value replaced by the superseded, distractor or another
  wrong value: v2 must fail the required check and fire the same-item forbidden check.
- ``out_of_sample``: the work-order runs (EXP-0013, 0015, 0016, 0017) on tasks v2 was not written
  from, read only after v2 was frozen (sha256 recorded in EXP-0030); their flips are for review.

    python3 -m research.experiments.exp_0030_checker_v2 --out research/experiments/EXP-0030/audit.json
    python3 -m research.experiments.exp_0030_checker_v2 --checker research.benchmarks.checker_v2_0_1 \\
        --out research/experiments/EXP-0030/audit_v0.1.json      # the first audit, of version 0.1
"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

from research.benchmarks import checker_v2 as v2
from research.benchmarks import cross_context, work_order

ROOT = Path(__file__).resolve().parents[2]
CC = ROOT / "research/benchmarks/cross_context_v1"
RUNS = ROOT / "research/experiments/EXP-0024/runs"
REVIEW = ROOT / "research/experiments/EXP-0024/review.json"
WO_TASKS = (ROOT / "research/benchmarks/work_order_pilot/tasks.json",
            ROOT / "research/benchmarks/work_order_pilot2/tasks.json")
OUT_OF_SAMPLE = {"EXP-0013": ("haiku.json", "opus.json", "sonnet.json"), "EXP-0015": ("receivers.json",),
                 "EXP-0016": ("receivers.json",), "EXP-0017": ("receivers.json",)}
# Mutations of the design misses: check -> (value as stated, replacement, same-item forbidden check).
MUTATIONS = {"H07:k1": (("3", "2", "k2"), ("3", "5", "k3")), "H06:k5": (("72", "48", "f5"),),
             "H04:k7": (("45", "30", None),), "H06:k4": (("7", "10", None),)}


def _load(p: Path) -> Any:
    return json.loads(p.read_text(encoding="utf-8"))


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def flips(task: dict[str, Any], text: str) -> list[dict[str, Any]]:
    """Checks whose v1 and v2 results differ, with v2's view and match. Views only add matches,
    so a required check can only go from fail to pass and a forbidden one from pass to fail."""
    a = {c["id"]: c for c in work_order.check_artifact(task, text)}
    out = []
    for c in v2.check_artifact(task, text):
        if c["passed"] != a[c["id"]]["passed"]:
            assert c["passed"] is (c["kind"] == "required"), (task.get("id"), c["id"], "a view removed a match")
            out.append({"check": c["id"], "kind": c["kind"], "tags": c["tags"], "v1": a[c["id"]]["passed"],
                        "v2": c["passed"], "view": c["view"], "match": c["match"]})
    return out


def _cc_tasks() -> dict[str, dict[str, Any]]:
    return {t["id"]: t for f in ("dev.json", "heldout.json") for t in cross_context.load_tasks(CC / f)}


def design(rows: dict[str, dict[str, Any]], tasks: dict[str, dict[str, Any]], review: dict[str, Any]) -> dict[str, Any]:
    items = []
    for it in review["items"]:
        if it["class"] != "checker_miss":
            continue
        t, text = tasks[it["task"]], rows[it["key"]]["text"]
        a = {c["id"]: c for c in work_order.check_artifact(t, text)}[it["check"]]
        b = {c["id"]: c for c in v2.check_artifact(t, text)}[it["check"]]
        items.append({"n": it["n"], "key": it["key"], "check": it["check"], "v1": a["passed"], "v2": b["passed"],
                      "view": b["view"], "match": b["match"]})
    return {"items": items, "n": len(items), "v1_pass": sum(i["v1"] for i in items),
            "v2_pass": sum(i["v2"] for i in items),
            "v2_pass_by_check": dict(Counter(i["check"] for i in items if i["v2"]).items()),
            "v2_fail": [i["key"] + ":" + i["check"] for i in items if not i["v2"]]}


def gold_h01(gold_rows: list[dict[str, Any]], tasks: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    out = []
    for r in gold_rows:
        if r["task"] != "H01" or r.get("error"):
            continue
        a = {c["id"]: c for c in work_order.check_artifact(tasks["H01"], r["text"])}["k7"]
        b = {c["id"]: c for c in v2.check_artifact(tasks["H01"], r["text"])}["k7"]
        out.append({"key": r["key"], "v1": a["passed"], "v2": b["passed"], "view": b["view"], "match": b["match"]})
    return out


def exp0024(tasks: dict[str, dict[str, Any]], review: dict[str, Any]) -> dict[str, Any]:
    classes = {(it["key"], it["check"]): it["class"] for it in review["items"]}
    req, forb, ref_changes, recompute_mismatch = [], [], [], 0
    counts: Counter[str] = Counter()
    n_rows = 0
    for phase in ("dev", "heldout", "gold"):
        for r in _load(RUNS / f"{phase}.json")["rows"]:
            if r.get("error"):
                continue
            n_rows += 1
            t, text = tasks[r["task"]], r["text"]
            stored = r["checks"] if isinstance(r["checks"], list) else None
            if stored is not None:
                v1now = {c["id"]: c["passed"] for c in work_order.check_artifact(t, text)}
                recompute_mismatch += sum(v1now[c["id"]] != c["passed"] for c in stored)
            for f in flips(t, text):
                row = {"phase": phase, "key": r["key"], "arm": r["arm"], "level": r.get("level"), **f}
                if f["kind"] == "required":
                    row["review_class"] = classes.get((r["key"], f["check"]))
                    req.append(row)
                else:
                    forb.append(row)
                counts[f"{phase} arm {r['arm']} {r.get('level')} {f['kind']}"] += 1
            o1 = cross_context.referent_outcomes(t, text)
            o2 = v2.referent_outcomes(t, text)
            for rid in o1:
                if o1[rid]["outcome"] != o2[rid]["outcome"]:
                    ref_changes.append({"phase": phase, "key": r["key"], "arm": r["arm"], "level": r.get("level"),
                                        "referent": rid, "defined": o1[rid]["defined"],
                                        "v1": o1[rid]["outcome"], "v2": o2[rid]["outcome"]})
    return {"rows": n_rows, "v1_recompute_mismatches": recompute_mismatch, "flip_counts": dict(sorted(counts.items())),
            "required_flips": req, "forbidden_flips": forb,
            "required_flips_by_review_class": dict(Counter(str(x["review_class"]) for x in req)),
            "arm1_required_flips": [x["key"] + ":" + x["check"] for x in req if x["arm"] == "1"],
            "referent_changes": ref_changes,
            "referent_transitions": dict(Counter(f"{x['phase']} arm {x['arm']} {x['v1']}->{x['v2']}"
                                                 for x in ref_changes))}


def references(cc: dict[str, dict[str, Any]], wo: dict[str, dict[str, Any]]) -> dict[str, Any]:
    bad = []
    for tid, t in {**cc, **wo}.items():
        for c in v2.check_artifact(t, t["reference_artifact"]):
            if not c["passed"]:
                bad.append(f"{tid}:{c['id']}")
    return {"tasks": len(cc) + len(wo), "failing_checks": bad}


def null(cc: dict[str, dict[str, Any]], wo: dict[str, dict[str, Any]]) -> dict[str, Any]:
    out = {}
    for tid, t in {**cc, **wo}.items():
        text = work_order.null_receiver("", t).text
        out[tid] = [c["id"] for c in v2.check_artifact(t, text) if c["kind"] == "required" and c["passed"]]
    return {"required_passes": {k: v for k, v in out.items() if v}, "tasks": len(out)}


def giveaways(cc: dict[str, dict[str, Any]], wo: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Required checks v2 matches in what a receiver is told without context: the cross-context
    message and work order, and the work-order tasks' work order (their acceptance rules)."""
    out = {}
    for tid, t in cc.items():
        for part in ("message", "work_order"):
            hits = [c["id"] for c in v2.check_artifact(t, t[part]) if c["kind"] == "required" and c["passed"]]
            if hits:
                out[f"{tid}.{part}"] = hits
    for tid, t in wo.items():
        hits = [c["id"] for c in v2.check_artifact(t, t["work_order"]) if c["kind"] == "required" and c["passed"]]
        if hits:
            out[f"{tid}.work_order"] = hits
    return {"hits": out}


def foreign(rows: list[tuple[str, str, str]], tasks: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Each artifact scored on the required checks of every other task in its set: a pass there
    is most likely spurious (or a shared value), so v2-only foreign passes measure loosening."""
    n = v1_pass = v2_pass = 0
    only_v2 = []
    for key, tid, text in rows:
        vs = v2.views(text)
        for other, t in tasks.items():
            if other == tid:
                continue
            for c in t["checks"]:
                if c["kind"] != "required":
                    continue
                n += 1
                a = work_order.first_match(c["any_of"], text) is not None
                b = v2.first_match(c["any_of"], text, vs)
                v1_pass += a
                v2_pass += b is not None
                if b is not None and not a:
                    only_v2.append({"key": key, "foreign_task": other, "check": c["id"], "view": b[0], "match": b[1]})
    return {"artifact_check_pairs": n, "v1_pass": v1_pass, "v2_pass": v2_pass, "v2_only": only_v2}


def _mutate(text: str, line_no: int, old: str, new: str) -> str | None:
    lines = text.split("\n")
    token = re.compile(r"(?<![\d.])" + re.escape(old) + r"(?![\d.])")
    for i in range(max(0, line_no - 1), min(len(lines), line_no + 2)):
        if token.search(lines[i]):
            lines[i] = token.sub(new, lines[i])
            return "\n".join(lines)
    return None


def mutations(rows: dict[str, dict[str, Any]], tasks: dict[str, dict[str, Any]], review: dict[str, Any]) -> dict[str, Any]:
    out = []
    for it in review["items"]:
        if it["class"] != "checker_miss":
            continue
        for old, new, forbidden in MUTATIONS[f"{it['task']}:{it['check']}"]:
            text = _mutate(rows[it["key"]]["text"], it["line"], old, new)
            if text is None:
                out.append({"key": it["key"], "check": it["check"], "mutation": f"{old}->{new}", "applied": False})
                continue
            res = {c["id"]: c for c in v2.check_artifact(tasks[it["task"]], text)}
            out.append({"key": it["key"], "check": it["check"], "mutation": f"{old}->{new}", "applied": True,
                        "required_passes": res[it["check"]]["passed"],
                        "required_view": res[it["check"]]["view"], "required_match": res[it["check"]]["match"],
                        "forbidden": forbidden,
                        "forbidden_fires": (not res[forbidden]["passed"]) if forbidden else None})
    return {"items": out, "n": len(out), "applied": sum(x["applied"] for x in out),
            "required_still_passes": [x["key"] + ":" + x["check"] + ":" + x["mutation"] for x in out
                                      if x.get("required_passes")],
            "forbidden_silent": [x["key"] + ":" + x["check"] + ":" + x["mutation"] for x in out
                                 if x.get("forbidden") and not x.get("forbidden_fires")]}


def _recorded_classes() -> dict[str, dict[tuple[str, str], str]]:
    """Classes earlier reviews gave, keyed (row key, check id)."""
    e = ROOT / "research/experiments"
    out: dict[str, dict[tuple[str, str], str]] = {}
    r13 = _load(e / "EXP-0013/review.json")["classes"]
    out["EXP-0013"] = {}
    for k, cls in r13.items():
        tid, cid, model, rep = k.split(":")
        out["EXP-0013"][(f"{tid}:{model}:{rep}", cid)] = cls
    out["EXP-0015"] = {(i["row"], i["check"]): i["class"] for i in _load(e / "EXP-0015/review.json")["items"]}
    labels = _load(e / "EXP-0017/trap_labels.json")
    out["EXP-0017"] = {(i["key"], i["check"]): labels.get(i["rid"], "?") for i in _load(e / "EXP-0017/trap_key.json")}
    return out


def out_of_sample(wo: dict[str, dict[str, Any]]) -> dict[str, Any]:
    e = ROOT / "research/experiments"
    recorded = _recorded_classes()
    res: dict[str, Any] = {}
    for exp, files in OUT_OF_SAMPLE.items():
        flipped, n_rows, n_checks, mismatch = [], 0, 0, 0
        for f in files:
            for r in _load(e / exp / f)["rows"]:
                if r.get("error"):
                    continue
                text = r.get("text") if "text" in r else r.get("artifact")
                if text is None:
                    continue
                t = wo[r["task"]]
                n_rows += 1
                n_checks += len(t["checks"])
                key = r.get("key") or f"{r['task']}:{f.split('.')[0]}:{r['repeat']}"
                if isinstance(r.get("checks"), list) and r["checks"] and "passed" in r["checks"][0]:
                    v1now = {c["id"]: c["passed"] for c in work_order.check_artifact(t, text)}
                    mismatch += sum(v1now[c["id"]] != c["passed"] for c in r["checks"])
                for fl in flips(t, text):
                    fl.update({"file": f, "key": key, "arm": r.get("arm"),
                               "recorded_class": recorded.get(exp, {}).get((key, fl["check"]))})
                    flipped.append(fl)
        rec = recorded.get(exp, {})
        rec_misses = [k for k, c in rec.items() if c == "checker_miss"]
        res[exp] = {"rows": n_rows, "checks_scored": n_checks, "v1_recompute_mismatches": mismatch,
                    "flips": flipped, "flip_counts": dict(Counter(f"{x['kind']} {x['v1']}->{x['v2']}" for x in flipped)),
                    "recorded_checker_misses": len(rec_misses),
                    "recorded_required_misses_now_passing": sorted(
                        f"{k[0]}:{k[1]}" for k in rec_misses
                        if any(x["key"] == k[0] and x["check"] == k[1] and x["kind"] == "required" for x in flipped))}
    return res


def main(argv: list[str] | None = None) -> int:
    global v2
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--checker", default="research.benchmarks.checker_v2",
                    help="the candidate module (research.benchmarks.checker_v2_0_1 reproduces the first audit)")
    a = ap.parse_args(argv)
    v2 = importlib.import_module(a.checker)
    cc = _cc_tasks()
    wo = {t["id"]: t for p in WO_TASKS for t in work_order.load_tasks(p)}
    review = _load(REVIEW)
    rows = {r["key"]: r for r in _load(RUNS / "heldout.json")["rows"]}
    res = {"schema": "exp0030.checker_v2_audit/1", "checker_v2": v2.VERSION,
           "checker_v2_sha256": _sha(Path(v2.__file__)),
           "design": design(rows, cc, review), "gold_h01_k7": gold_h01(_load(RUNS / "gold.json")["rows"], cc),
           "exp0024": exp0024(cc, review), "references": references(cc, wo), "null": null(cc, wo),
           "mutations": mutations(rows, cc, review), "out_of_sample": out_of_sample(wo),
           "giveaways": giveaways(cc, wo)}
    held = {t["id"]: t for t in cross_context.load_tasks(CC / "heldout.json")}
    dev = {t["id"]: t for t in cross_context.load_tasks(CC / "dev.json")}
    e = ROOT / "research/experiments"
    wo_rows = [(r.get("key") or f"{r['task']}:{f}:{r['repeat']}", r["task"], r.get("text") or r.get("artifact") or "")
               for exp, files in OUT_OF_SAMPLE.items() for f in files for r in _load(e / exp / f)["rows"]
               if not r.get("error")]
    res["foreign"] = {
        "exp0024_heldout": foreign([(r["key"], r["task"], r["text"]) for r in rows.values() if not r.get("error")], held),
        "exp0024_dev": foreign([(r["key"], r["task"], r["text"]) for r in _load(RUNS / "dev.json")["rows"]
                                if not r.get("error")], dev),
        "work_order": foreign(wo_rows, wo)}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    d, x = res["design"], res["exp0024"]
    print(f"checker_v2 {res['checker_v2_sha256'][:16]}")
    print(f"design: v1 {d['v1_pass']}/{d['n']}, v2 {d['v2_pass']}/{d['n']}; by check {d['v2_pass_by_check']}; v2 fails {d['v2_fail']}")
    print("gold H01:k7:", [(g["key"], g["v1"], g["v2"], g["view"]) for g in res["gold_h01_k7"]])
    print(f"exp0024: {x['rows']} rows, v1 recompute mismatches {x['v1_recompute_mismatches']}")
    print(f"  required flips {len(x['required_flips'])} by review class {x['required_flips_by_review_class']}; "
          f"arm 1 {x['arm1_required_flips']}")
    print(f"  forbidden flips {len(x['forbidden_flips'])}; referent changes {x['referent_transitions']}")
    print(f"  flip counts {x['flip_counts']}")
    print(f"references: {res['references']}")
    print(f"null: {res['null']}")
    m = res["mutations"]
    print(f"mutations: {m['applied']}/{m['n']} applied; required still passes {m['required_still_passes']}; "
          f"forbidden silent {m['forbidden_silent']}")
    for exp, o in res["out_of_sample"].items():
        print(f"{exp}: {o['rows']} rows, {o['checks_scored']} checks, v1 mismatches {o['v1_recompute_mismatches']}, "
              f"flips {o['flip_counts']}, recorded misses {o['recorded_checker_misses']}, "
              f"recorded required misses now passing {o['recorded_required_misses_now_passing']}")
    print(f"giveaways: {res['giveaways']}")
    for name, f in res["foreign"].items():
        print(f"foreign {name}: {f['artifact_check_pairs']} pairs, v1 pass {f['v1_pass']}, v2 pass {f['v2_pass']}, "
              f"v2 only {len(f['v2_only'])}")
        for x in f["v2_only"]:
            print(f"   {x['key']} on {x['foreign_task']}:{x['check']} ({x['view']}) {x['match']!r}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
