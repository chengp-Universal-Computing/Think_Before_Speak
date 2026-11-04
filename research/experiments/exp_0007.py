"""EXP-0007: fresh held-out elicitation set (v3).

    python3 -m research.experiments.exp_0007 prepare   # merge authors' texts, stage blind labelling
    python3 -m research.experiments.exp_0007 predict   # all five systems over the frozen v3 texts
    python3 -m research.experiments.exp_0007 gold      # validate and copy labels, derive gold
    python3 -m research.experiments.exp_0007 score     # primary and secondary analyses

Raw author and labeller files live in git-ignored ``orchestrator/state``; the merged texts,
labels and derived gold go to ``research/benchmarks/elicitation_v3/``. Scoring uses the
unchanged ``elicitation_v2_bench`` harness (same matcher, gold derivation and bootstrap).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any

from research.benchmarks import elicitation_v2_bench as eb

ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / "orchestrator/state"
WORK = STATE / "elic_v3_work"
V3 = ROOT / "research/benchmarks/elicitation_v3"
OUT = ROOT / "research/experiments/EXP-0007"
GUIDELINE = ROOT / "research/benchmarks/elicitation_v2/GUIDELINE.md"
RAW = (("C", WORK / "texts_c.jsonl", [f"y{i:02d}" for i in range(1, 31)]),
       ("D", WORK / "texts_d.jsonl", [f"y{i:02d}" for i in range(31, 61)]))
LABELLERS = {"a": STATE / "label_v3_a", "b": STATE / "label_v3_b"}
KINDS = ("vague", "unquantified", "dangling_reference", "placeholder", "undefined_acronym",
         "contradiction", "missing_information")
SYSTEMS = ("det_v1", "det_v0", "det_v2", "model_haiku", "model_opus")


def sha(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _squash(s: str) -> str:
    return " ".join(str(s).lower().split())


def validate_texts(rows: list[dict[str, Any]], ids: list[str]) -> list[str]:
    problems = []
    if sorted(str(r.get("id")) for r in rows) != sorted(ids):
        problems.append(f"ids are not exactly {ids[0]}..{ids[-1]}")
    for r in rows:
        if not str(r.get("text") or "").strip():
            problems.append(f"{r.get('id')}: empty text")
        if r.get("author_intent") not in ("clear", "unclear"):
            problems.append(f"{r.get('id')}: bad author_intent {r.get('author_intent')!r}")
    return problems


def validate_labels(rows: list[dict[str, Any]], texts: list[dict[str, Any]]) -> list[str]:
    """Labels must cover every text in input order, with verbatim spans and known kinds."""
    problems = []
    if [r.get("id") for r in rows] != [t["id"] for t in texts]:
        problems.append("label ids are not the text ids in input order")
    by_id = {t["id"]: _squash(t["text"]) for t in texts}
    for r in rows:
        if not isinstance(r.get("issues"), list):
            problems.append(f"{r.get('id')}: issues is not a list")
            continue
        for it in r["issues"]:
            if not isinstance(it, dict) or it.get("kind") not in KINDS:
                problems.append(f"{r.get('id')}: bad kind in {it!r}")
            elif _squash(it.get("span", "")) not in by_id.get(r.get("id"), "") or not str(it.get("span", "")).strip():
                problems.append(f"{r.get('id')}: span not verbatim: {it.get('span')!r}")
    return problems


def prepare() -> int:
    rows, problems = [], []
    for author, path, ids in RAW:
        got = eb.load_jsonl(path)
        problems += [f"{path.name}: {p}" for p in validate_texts(got, ids)]
        rows += [{"id": r["id"], "text": str(r["text"]).strip(), "author": author,
                  "author_intent": r.get("author_intent")} for r in got]
    if problems:
        print(json.dumps({"problems": problems}, indent=2))
        return 2
    rows.sort(key=lambda r: r["id"])
    V3.mkdir(parents=True, exist_ok=True)
    texts = V3 / "texts.jsonl"
    texts.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    blind = "".join(json.dumps({"id": r["id"], "text": r["text"]}, ensure_ascii=False) + "\n" for r in rows)
    for d in LABELLERS.values():
        d.mkdir(parents=True, exist_ok=True)
        (d / "to_label.jsonl").write_text(blind, encoding="utf-8")
        shutil.copyfile(GUIDELINE, d / "GUIDELINE.md")
    words = sorted(len(r["text"].split()) for r in rows)
    print(json.dumps({"texts": str(texts.relative_to(ROOT)), "items": len(rows), "texts_sha256": sha(texts),
                      "guideline_sha256": sha(GUIDELINE),
                      "author_intent": dict(Counter(r["author_intent"] for r in rows)),
                      "words_min_median_max": [words[0], words[len(words) // 2], words[-1]]}, indent=2))
    return 0


def predict_det_v2(texts: list[dict[str, Any]]) -> dict[str, Any]:
    from tbs.candidates import elicitation_det_v2 as d2
    t0 = time.time()
    preds = {t["id"]: {"issues": [{"kind": a.kind, "span": a.span, "question": a.question}
                                  for a in d2.elicit(t["text"]).ambiguities], "error": ""} for t in texts}
    meta = {"elicitor": "det_v2", "model": None, "items": len(texts), "wall_seconds": round(time.time() - t0, 1),
            "jobs": 1, "errors": 0, "calls": 0, "cost_usd": 0.0,
            "module_sha256": sha(ROOT / "tbs/candidates/elicitation_det_v2.py")}
    return {"meta": meta, "predictions": preds}


def predict() -> int:
    texts_path = V3 / "texts.jsonl"
    out = OUT / "v3"
    out.mkdir(parents=True, exist_ok=True)
    worst = 0
    for name, args in (("det_v1", ["--elicitor", "det_v1"]), ("det_v0", ["--elicitor", "det_v0"]),
                       ("model_haiku", ["--elicitor", "model", "--model", "haiku", "--jobs", "4"]),
                       ("model_opus", ["--elicitor", "model", "--model", "opus", "--jobs", "4"])):
        rc = eb.main(["predict", "--texts", str(texts_path), "--out", str(out / f"{name}.json")] + args)
        print(f"{name} exit={rc}", file=sys.stderr, flush=True)
        worst = max(worst, rc)
    res = predict_det_v2(eb.load_jsonl(texts_path))
    res["meta"].update({"texts_file": str(texts_path), "texts_sha256": sha(texts_path)})
    (out / "det_v2.json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(res["meta"], indent=2))
    return worst


def gold() -> int:
    texts = eb.load_jsonl(V3 / "texts.jsonl")
    problems = []
    for who, d in LABELLERS.items():
        rows = eb.load_jsonl(d / "labels.jsonl")
        problems += [f"labeller {who}: {p}" for p in validate_labels(rows, texts)]
    if problems:
        print(json.dumps({"problems": problems}, indent=2))
        return 2
    for who, d in LABELLERS.items():
        shutil.copyfile(d / "labels.jsonl", V3 / f"labels_{who}.jsonl")
    return eb.main(["build-gold", "--texts", str(V3 / "texts.jsonl"), "--a", str(V3 / "labels_a.jsonl"),
                    "--b", str(V3 / "labels_b.jsonl"), "--out", str(V3 / "gold.jsonl")])


def _kind_breakdown(gold_rows: list[dict], preds: dict[str, Any]) -> dict[str, Any]:
    """Recall by agreed kind and false positives by predicted kind (kind-agnostic matching)."""
    recall: dict[str, list[int]] = {}
    fp_kinds: Counter = Counter()
    for g in gold_rows:
        pred = eb.clean_issues((preds.get(g["id"]) or {}).get("issues"))
        issues = g["issues"]
        pairs = eb.max_matching(len(issues), len(pred),
                                lambda i, j: any(eb.spans_match(s, pred[j]["span"]) for s in issues[i]["spans"]))
        hit = {i for i, _ in pairs}
        used = {j for _, j in pairs}
        for i, it in enumerate(issues):
            k = it["kind"] or "kind_disputed"
            recall.setdefault(k, [0, 0])
            recall[k][0] += i in hit
            recall[k][1] += 1
        for j, p in enumerate(pred):
            if j not in used and not any(eb.spans_match(d["span"], p["span"]) for d in g.get("disputed", [])):
                fp_kinds[p["kind"]] += 1
    return {"recall_by_kind": {k: f"{a}/{b}" for k, (a, b) in sorted(recall.items())},
            "fp_by_kind": dict(fp_kinds.most_common())}


def score() -> int:
    v3_gold = V3 / "gold.jsonl"
    files = [OUT / "v3" / f"{s}.json" for s in SYSTEMS]
    eb.main(["score", *map(str, files), "--gold", str(v3_gold), "--out", str(OUT / "v3" / "scores.json")])
    gold_rows = eb.load_gold(v3_gold)
    preds = {s: json.loads((OUT / "v3" / f"{s}.json").read_text(encoding="utf-8"))["predictions"] for s in SYSTEMS}
    per = {s: eb.score(gold_rows, preds[s])["per_item"] for s in SYSTEMS}
    texts = {t["id"]: t for t in eb.load_jsonl(V3 / "texts.jsonl")}
    sec: dict[str, Any] = {"det_v2_vs_model_haiku": eb.compare(gold_rows, per["model_haiku"], per["det_v2"]),
                           "det_v2_vs_model_opus": eb.compare(gold_rows, per["model_opus"], per["det_v2"]),
                           "by_author": {}, "kinds": {}}
    for author in ("C", "D"):
        ids = {i for i, t in texts.items() if t["author"] == author}
        sec["by_author"][author] = {s: eb.aggregate([x for x in per[s] if x["id"] in ids])["f1"] for s in SYSTEMS}
    for s in SYSTEMS:
        sec["kinds"][s] = _kind_breakdown(gold_rows, preds[s])
    # same-model check, as in EXP-0005: every system against each labeller alone
    from research.experiments.exp_0005_analyze import single_labeller_gold
    labels = {w: {r["id"]: r.get("issues", []) for r in eb.load_jsonl(V3 / f"labels_{w}.jsonl")} for w in "ab"}
    tl = list(texts.values())
    single = {w: single_labeller_gold(tl, labels[w]) for w in "ab"}
    sec["agreement"] = eb.agreement(eb.load_jsonl(v3_gold), labels["a"], labels["b"])
    sec["single_labeller_f1"] = {s: {f"vs_{w}": eb.score(single[w], preds[s])["summary"]["f1"] for w in "ab"}
                                 for s in SYSTEMS}
    # det_v2 on older data (v1: single labeller, exact gold; v2: its development set, in-sample)
    other = {}
    for name, texts_path, gold_path in (
            ("v1_dev", eb.HERE / "data/elicitation_v1.jsonl", eb.HERE / "data/elicitation_v1.jsonl"),
            ("v1_holdout", eb.HERE / "data/elicitation_holdout_v1.jsonl", eb.HERE / "data/elicitation_holdout_v1.jsonl"),
            ("v2_in_sample", eb.TEXTS, eb.GOLD)):
        g = eb.load_gold(gold_path)
        rows = eb.load_jsonl(texts_path)
        p2 = predict_det_v2(rows)["predictions"]
        from research.benchmarks.elicitation_v2_bench import deterministic
        f1 = deterministic("det_v1")
        p1 = {t["id"]: {"issues": f1(t["text"])} for t in rows}
        s1, s2 = eb.score(g, p1), eb.score(g, p2)
        other[name] = {"det_v1": s1["summary"], "det_v2": s2["summary"],
                       "det_v2_vs_det_v1": eb.compare(g, s1["per_item"], s2["per_item"])}
    sec["det_v2_on_other_data"] = other
    sec["fp_and_fn_spans"] = {s: {"fp": [(x["id"], sp) for x in per[s] for sp in x["fp_spans"]],
                                  "fn": [(x["id"], sp) for x in per[s] for sp in x["fn_spans"]]} for s in SYSTEMS}
    (OUT / "v3" / "secondary.json").write_text(json.dumps(sec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in sec.items() if k != "fp_and_fn_spans"}, indent=1, ensure_ascii=False))
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=("prepare", "predict", "gold", "score"))
    a = ap.parse_args(argv)
    return {"prepare": prepare, "predict": predict, "gold": gold, "score": score}[a.cmd]()


if __name__ == "__main__":
    raise SystemExit(main())
