"""EXP-0005 v2 analysis: pre-registered scoring plus exploratory breakdowns.

    python3 -m research.experiments.exp_0005_analyze

Pre-registered: every system scored on the agreed gold, with paired comparisons against
det_v1 (bootstrap CI of the F1 difference, McNemar on readiness).
Exploratory, not pre-registered: recall per gold kind, and each system scored against
each single labeller. The latter checks whether a model elicitor agrees more with the
labeller that runs on its own model (same-model bias).
"""

from __future__ import annotations

import json
from pathlib import Path

from research.benchmarks import elicitation_v2_bench as eb

ROOT = Path(__file__).resolve().parents[2]
PRED = ROOT / "research/experiments/EXP-0005/v2"
SYSTEMS = ("det_v1", "det_v0", "model_haiku", "model_opus")


def single_labeller_gold(texts: list[dict], labels: dict[str, list]) -> list[dict]:
    rows = [{"id": t["id"], "text": t["text"],
             "gold": [[i["kind"], i["span"]] for i in eb.clean_issues(labels[t["id"]])]} for t in texts]
    return eb.from_v1(rows)


def main() -> int:
    texts = eb.load_jsonl(eb.TEXTS)
    gold = eb.load_jsonl(eb.GOLD)
    la = {r["id"]: r.get("issues", []) for r in eb.load_jsonl(eb.LABELS_A)}
    lb = {r["id"]: r.get("issues", []) for r in eb.load_jsonl(eb.LABELS_B)}
    preds = {s: json.loads((PRED / f"{s}.json").read_text(encoding="utf-8")) for s in SYSTEMS}
    out: dict = {"agreement": eb.agreement(gold, la, lb), "systems": {}, "paired_vs_det_v1": {},
                 "exploratory": {"recall_by_gold_kind": {}, "single_labeller": {}, "by_author": {}}}
    per = {}
    for s, data in preds.items():
        sc = eb.score(gold, data["predictions"])
        per[s] = sc["per_item"]
        m = data["meta"]
        out["systems"][s] = {**sc["summary"], "errors": m.get("errors", 0), "calls": m.get("calls", 0),
                             "cost_usd": m.get("cost_usd", 0.0), "wall_seconds": m.get("wall_seconds"),
                             "issues_predicted": sum(len(p["issues"]) for p in data["predictions"].values())}
        # recall per agreed gold kind (kind-agnostic match, as in the primary metric)
        by_kind: dict[str, list[int]] = {}
        for g in gold:
            p = eb.clean_issues(data["predictions"][g["id"]]["issues"])
            for issue in g["issues"]:
                k = issue["kind"] or "kind_disputed"
                hit = any(eb.spans_match(sp, x["span"]) for sp in issue["spans"] for x in p)
                acc = by_kind.setdefault(k, [0, 0])
                acc[0], acc[1] = acc[0] + hit, acc[1] + 1
        out["exploratory"]["recall_by_gold_kind"][s] = {k: f"{h}/{n}" for k, (h, n) in sorted(by_kind.items())}
        # false positives by the kind the system gave them (computed here, not in the frozen harness)
        fp_kinds: dict[str, int] = {}
        for g, x in zip(gold, sc["per_item"]):
            p = eb.clean_issues(data["predictions"][g["id"]]["issues"])
            for span in x["fp_spans"]:
                k = next((i["kind"] for i in p if i["span"] == span), "?")
                fp_kinds[k] = fp_kinds.get(k, 0) + 1
        out["exploratory"].setdefault("fp_by_predicted_kind", {})[s] = dict(sorted(fp_kinds.items()))
        for who, labels in (("labeller_a_opus", la), ("labeller_b_sonnet", lb)):
            sm = eb.score(single_labeller_gold(texts, labels), data["predictions"])["summary"]
            out["exploratory"]["single_labeller"].setdefault(s, {})[who] = {
                k: sm[k] for k in ("precision", "recall", "f1", "readiness_accuracy")}
        for author in ("A", "B"):
            ids = {t["id"] for t in texts if t.get("author") == author}
            sub = [x for x in sc["per_item"] if x["id"] in ids]
            sm = eb.aggregate(sub)
            out["exploratory"]["by_author"].setdefault(s, {})[author] = {
                k: sm[k] for k in ("tp", "fp", "fn", "f1", "readiness_accuracy")}
    for s in SYSTEMS[1:]:
        out["paired_vs_det_v1"][s] = eb.compare(gold, per["det_v1"], per[s])
    # each labeller scored against the other, as a reference for "agreement between careful readers"
    for who, labels, other in (("a_vs_b_gold", la, lb), ("b_vs_a_gold", lb, la)):
        sm = eb.score(single_labeller_gold(texts, other), {k: {"issues": v} for k, v in labels.items()})["summary"]
        out["exploratory"]["single_labeller"].setdefault("labellers", {})[who] = {
            k: sm[k] for k in ("precision", "recall", "f1", "readiness_accuracy")}
    print(json.dumps(out, indent=1, ensure_ascii=False))
    (ROOT / "research/experiments/EXP-0005/v2_analysis.json").write_text(
        json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
