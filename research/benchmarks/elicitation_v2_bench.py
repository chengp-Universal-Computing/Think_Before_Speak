"""Elicitation benchmark v2: independently written texts, two blind labellers.

v1 (``elicitation_bench.py``, protected) was written and labelled by the agent
that wrote the deterministic elicitor, in the same session. It scores exact
(kind, span) pairs, so it partly measures agreement with that elicitor's own
span conventions (for example, "unquantified" spans are whole sentences). v2
changes three things:

1. **Texts** were written by two fresh subagents. They saw neither the elicitor
   nor its data, only a plain description of how real requests leave things open.
2. **Labels.** Two more fresh subagents, running on different models, labelled
   every text independently against ``elicitation_v2/GUIDELINE.md``. Neither saw
   the other's labels or any elicitor output.
3. **Gold** is what the two labellers agree on. An issue both flagged (matching
   spans) is gold. An issue only one flagged is *disputed*: predicting it is
   neither rewarded nor penalised. An item's ready/not-ready verdict is gold only
   when both labellers agree.

Span matching is lenient. Two spans match when the word tokens of one form a
contiguous run inside the other ("a few" matches "retry a few times"), and
matching is one-to-one within an item. The kind does not have to match for an
issue to count. Kind accuracy is reported separately, on matched issues whose
kind both labellers agreed on.

    python -m research.benchmarks.elicitation_v2_bench build-gold
    python -m research.benchmarks.elicitation_v2_bench predict --elicitor det_v1 --out det_v1.json
    python -m research.benchmarks.elicitation_v2_bench predict --elicitor model --model haiku --jobs 4 --out haiku.json
    python -m research.benchmarks.elicitation_v2_bench score det_v1.json haiku.json

``--texts`` and ``--gold`` also accept the v1 data files (rows with a ``gold``
list of [kind, span]), so v1 can be re-scored with the lenient matcher.

Status: these labels are not protected. The data becomes trusted only after a
person reviews it, moves it to ``research/benchmarks/data/`` and re-pins.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Callable

HERE = Path(__file__).parent
V2_DIR = HERE / "elicitation_v2"
TEXTS = V2_DIR / "texts.jsonl"
LABELS_A = V2_DIR / "labels_a.jsonl"
LABELS_B = V2_DIR / "labels_b.jsonl"
GOLD = V2_DIR / "gold.jsonl"
MAX_JOBS = 4          # bounded concurrency for model calls; never more
MAX_FAILURES = 5      # stop a model run after this many failed items

_TOKEN_RE = re.compile(r"\w+|[^\w\s]")


# ---- span matching ---------------------------------------------------------------

def span_tokens(span: str) -> tuple[str, ...]:
    """Lower-cased tokens; punctuation at the ends is trimmed when words remain."""
    toks = _TOKEN_RE.findall(str(span).lower())
    words = [i for i, t in enumerate(toks) if re.match(r"\w", t)]
    if words:
        toks = toks[words[0]: words[-1] + 1]
    return tuple(toks)


def _contains(big: tuple[str, ...], small: tuple[str, ...]) -> bool:
    n, m = len(big), len(small)
    return 0 < m <= n and any(big[i:i + m] == small for i in range(n - m + 1))


def _squash(s: str) -> str:
    return " ".join(str(s).lower().split())


def spans_match(a: str, b: str) -> bool:
    ta, tb = span_tokens(a), span_tokens(b)
    if not ta or not tb:
        return False
    if _contains(ta, tb) or _contains(tb, ta):
        return True
    # spans made only of symbols ("???", "[ ]") have no word tokens to compare
    for x, y in ((a, b), (b, a)):
        if not re.search(r"\w", str(x)) and _squash(x) and _squash(x) in _squash(y):
            return True
    return False


def max_matching(n_left: int, n_right: int, edge: Callable[[int, int], bool]) -> list[tuple[int, int]]:
    """Maximum bipartite matching (Kuhn's algorithm); deterministic for a given order."""
    adj = [[j for j in range(n_right) if edge(i, j)] for i in range(n_left)]
    match_r = [-1] * n_right

    def assign(i: int, seen: set[int]) -> bool:
        for j in adj[i]:
            if j in seen:
                continue
            seen.add(j)
            if match_r[j] == -1 or assign(match_r[j], seen):
                match_r[j] = i
                return True
        return False

    for i in range(n_left):
        assign(i, set())
    return sorted((i, j) for j, i in enumerate(match_r) if i != -1)


# ---- data ------------------------------------------------------------------------

def load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]


def sha256_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def clean_issues(issues: Any) -> list[dict[str, Any]]:
    out = []
    for it in issues or []:
        if isinstance(it, dict) and str(it.get("span") or "").strip():
            out.append({"kind": str(it.get("kind") or "").strip().lower(),
                        "span": str(it["span"]).strip(), "question": str(it.get("question") or "")})
    return out


def combine(texts: list[dict[str, Any]], labels_a: dict[str, list], labels_b: dict[str, list]) -> list[dict[str, Any]]:
    """Gold items from two independent label sets (agreed issues, disputed issues, readiness)."""
    gold = []
    for t in texts:
        if t["id"] not in labels_a or t["id"] not in labels_b:
            raise ValueError(f"{t['id']} is missing from a label set")
        a, b = clean_issues(labels_a[t["id"]]), clean_issues(labels_b[t["id"]])
        pairs = max_matching(len(a), len(b), lambda i, j: spans_match(a[i]["span"], b[j]["span"]))
        agreed = [{"spans": [a[i]["span"], b[j]["span"]],
                   "kind": a[i]["kind"] if a[i]["kind"] == b[j]["kind"] else None,
                   "kinds": [a[i]["kind"], b[j]["kind"]],
                   "questions": [a[i]["question"], b[j]["question"]]} for i, j in pairs]
        mi, mj = {i for i, _ in pairs}, {j for _, j in pairs}
        disputed = [{"span": a[i]["span"], "kind": a[i]["kind"], "by": "a"} for i in range(len(a)) if i not in mi]
        disputed += [{"span": b[j]["span"], "kind": b[j]["kind"], "by": "b"} for j in range(len(b)) if j not in mj]
        ready = True if not a and not b else (False if a and b else None)
        gold.append({"id": t["id"], "text": t["text"], "ready": ready, "issues": agreed, "disputed": disputed})
    return gold


def from_v1(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """v1 rows (single labeller, exact gold) in the v2 gold shape."""
    return [{"id": it["id"], "text": it["text"], "ready": not it["gold"],
             "issues": [{"spans": [s], "kind": k, "kinds": [k], "questions": []} for k, s in it["gold"]],
             "disputed": []} for it in items]


def load_gold(path: Path) -> list[dict[str, Any]]:
    rows = load_jsonl(path)
    return from_v1(rows) if rows and "gold" in rows[0] else rows


def cohen_kappa(x: list[bool], y: list[bool]) -> float:
    n = len(x)
    if not n:
        return 0.0
    po = sum(a == b for a, b in zip(x, y)) / n
    px, py = sum(x) / n, sum(y) / n
    pe = px * py + (1 - px) * (1 - py)
    return 1.0 if pe == 1 else (po - pe) / (1 - pe)


def agreement(gold: list[dict[str, Any]], labels_a: dict, labels_b: dict) -> dict[str, Any]:
    ra = [not clean_issues(labels_a[g["id"]]) for g in gold]
    rb = [not clean_issues(labels_b[g["id"]]) for g in gold]
    na = sum(len(clean_issues(labels_a[g["id"]])) for g in gold)
    nb = sum(len(clean_issues(labels_b[g["id"]])) for g in gold)
    matched = sum(len(g["issues"]) for g in gold)
    kinds_same = sum(1 for g in gold for i in g["issues"] if i["kind"])
    return {
        "items": len(gold),
        "ready_a": sum(ra), "ready_b": sum(rb),
        "readiness_agree": sum(a == b for a, b in zip(ra, rb)),
        "readiness_kappa": round(cohen_kappa(ra, rb), 4),
        "gold_ready": sum(g["ready"] is True for g in gold),
        "gold_not_ready": sum(g["ready"] is False for g in gold),
        "readiness_disputed": sum(g["ready"] is None for g in gold),
        "issues_a": na, "issues_b": nb, "issues_agreed": matched,
        "issues_disputed": sum(len(g["disputed"]) for g in gold),
        "issue_f1_b_vs_a": round(2 * matched / (na + nb), 4) if na + nb else 1.0,
        "kind_agreement_on_agreed": round(kinds_same / matched, 4) if matched else None,
    }


# ---- scoring ---------------------------------------------------------------------

def score_item(g: dict[str, Any], pred: list[dict[str, Any]]) -> dict[str, Any]:
    issues = g["issues"]
    pairs = max_matching(len(issues), len(pred),
                         lambda i, j: any(spans_match(s, pred[j]["span"]) for s in issues[i]["spans"]))
    mi, mp = {i for i, _ in pairs}, {j for _, j in pairs}
    ignored = [j for j in range(len(pred)) if j not in mp
               and any(spans_match(d["span"], pred[j]["span"]) for d in g.get("disputed", []))]
    fp = [j for j in range(len(pred)) if j not in mp and j not in ignored]
    kind_n = sum(1 for i, _ in pairs if issues[i]["kind"])
    kind_ok = sum(1 for i, j in pairs if issues[i]["kind"] and pred[j].get("kind") == issues[i]["kind"])
    return {"id": g["id"], "tp": len(pairs), "fp": len(fp), "fn": len(issues) - len(pairs),
            "ignored": len(ignored), "kind_ok": kind_ok, "kind_n": kind_n,
            "gold_ready": g["ready"], "pred_ready": not pred,
            "fp_spans": [pred[j]["span"] for j in fp],
            "fn_spans": [issues[i]["spans"][0] for i in range(len(issues)) if i not in mi]}


def prf(tp: int, fp: int, fn: int) -> tuple[float, float, float]:
    p = tp / (tp + fp) if tp + fp else 1.0
    r = tp / (tp + fn) if tp + fn else 1.0
    return p, r, (2 * p * r / (p + r) if p + r else 0.0)


def aggregate(per_item: list[dict[str, Any]]) -> dict[str, Any]:
    tp, fp, fn = (sum(x[k] for x in per_item) for k in ("tp", "fp", "fn"))
    p, r, f1 = prf(tp, fp, fn)
    judged = [x for x in per_item if x["gold_ready"] is not None]
    kind_n = sum(x["kind_n"] for x in per_item)
    return {"items": len(per_item), "tp": tp, "fp": fp, "fn": fn,
            "ignored": sum(x["ignored"] for x in per_item),
            "precision": round(p, 4), "recall": round(r, 4), "f1": round(f1, 4),
            "readiness_items": len(judged),
            "readiness_accuracy": round(sum(x["pred_ready"] == x["gold_ready"] for x in judged) / len(judged), 4)
            if judged else None,
            "false_ready": sum(x["pred_ready"] and x["gold_ready"] is False for x in judged),
            "false_not_ready": sum((not x["pred_ready"]) and x["gold_ready"] is True for x in judged),
            "kind_accuracy": round(sum(x["kind_ok"] for x in per_item) / kind_n, 4) if kind_n else None,
            "kind_n": kind_n}


def sign_test(wins: int, losses: int) -> float:
    """Exact two-sided sign test (also McNemar's exact test on discordant pairs)."""
    n = wins + losses
    if n == 0:
        return 1.0
    k = min(wins, losses)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def bootstrap_f1_diff(base: list[dict], cand: list[dict], n: int = 2000, seed: int = 0) -> dict[str, Any]:
    """Paired bootstrap over items of F1(cand) - F1(base); deterministic for a seed."""
    rng = random.Random(seed)
    k = len(base)

    def f1(rows, idx):
        return prf(sum(rows[i]["tp"] for i in idx), sum(rows[i]["fp"] for i in idx),
                   sum(rows[i]["fn"] for i in idx))[2]

    full = list(range(k))
    diffs = []
    for _ in range(n):
        idx = [rng.randrange(k) for _ in range(k)]
        diffs.append(f1(cand, idx) - f1(base, idx))
    diffs.sort()
    return {"f1_diff": round(f1(cand, full) - f1(base, full), 4),
            "ci95": [round(diffs[int(0.025 * n)], 4), round(diffs[int(0.975 * n) - 1], 4)],
            "share_le_0": round(sum(d <= 0 for d in diffs) / n, 4), "resamples": n, "seed": seed}


def compare(gold: list[dict], base_items: list[dict], cand_items: list[dict]) -> dict[str, Any]:
    b = {x["id"]: x for x in base_items}
    c = {x["id"]: x for x in cand_items}
    ids = [g["id"] for g in gold]
    wins = losses = 0
    for g in gold:
        if g["ready"] is None:
            continue
        bc = b[g["id"]]["pred_ready"] == g["ready"]
        cc = c[g["id"]]["pred_ready"] == g["ready"]
        wins, losses = wins + (cc and not bc), losses + (bc and not cc)
    return {"readiness": {"cand_only_correct": wins, "base_only_correct": losses,
                          "mcnemar_p": round(sign_test(wins, losses), 4)},
            "f1": bootstrap_f1_diff([b[i] for i in ids], [c[i] for i in ids])}


def score(gold: list[dict[str, Any]], predictions: dict[str, Any]) -> dict[str, Any]:
    per_item = []
    for g in gold:
        p = predictions.get(g["id"])
        issues = clean_issues((p or {}).get("issues"))
        per_item.append(score_item(g, issues))
    return {"summary": aggregate(per_item), "per_item": per_item}


# ---- predicting ------------------------------------------------------------------

def deterministic(name: str) -> Callable[[str], list[dict[str, Any]]]:
    if name == "det_v1":
        from tbs.elicitation import elicit
    elif name == "det_v0":
        from tbs.controls.elicitation_v0 import elicit
    else:
        raise ValueError(f"unknown deterministic elicitor {name!r}")
    return lambda text: [{"kind": a.kind, "span": a.span, "question": a.question} for a in elicit(text).ambiguities]


def predict(texts: list[dict[str, Any]], elicitor: str, model: str | None = None, jobs: int = 1,
            log: Callable[[str], None] = lambda s: None, model_factory=None) -> dict[str, Any]:
    t0 = time.time()
    preds: dict[str, Any] = {}
    meta: dict[str, Any] = {"elicitor": elicitor, "model": model}
    if elicitor in ("det_v1", "det_v0"):
        fn = deterministic(elicitor)
        for t in texts:
            preds[t["id"]] = {"issues": fn(t["text"]), "error": ""}
    elif elicitor == "model":
        from tbs.model_elicitor import ModelElicitor, claude_command
        me = (model_factory or ModelElicitor)(model=model)
        meta.update({"prompt_hash": me.prompt_hash, "command": claude_command(model)})
        stop = threading.Event()
        failures = [0]
        lock = threading.Lock()

        def work(t):
            if stop.is_set():
                return t["id"], {"issues": [], "error": "aborted", "replies": []}
            asked = me.ask(t["text"])
            if asked.issues is None:
                with lock:  # count in the worker so no new call starts after the cap
                    failures[0] += 1
                    if failures[0] >= MAX_FAILURES:
                        stop.set()
            return t["id"], {"issues": asked.issues or [], "error": asked.error if asked.issues is None else "",
                             "replies": [r.to_dict() for r in asked.replies]}

        with ThreadPoolExecutor(max_workers=max(1, min(jobs, MAX_JOBS))) as ex:
            futs = [ex.submit(work, t) for t in texts]
            for f in as_completed(futs):
                tid, rec = f.result()
                preds[tid] = rec
                last = rec["replies"][-1] if rec.get("replies") else {}
                log(f"{tid:<6} issues={len(rec['issues'])} in={last.get('input_tokens', 0)} "
                    f"out={last.get('output_tokens', 0)} {last.get('seconds', 0):.1f}s {rec['error']}")
    else:
        raise ValueError(f"unknown elicitor {elicitor!r}")
    preds = {t["id"]: preds[t["id"]] for t in texts}  # input order
    replies = [r for p in preds.values() for r in p.get("replies", [])]
    meta.update({"items": len(texts), "wall_seconds": round(time.time() - t0, 1),
                 "jobs": max(1, min(jobs, MAX_JOBS)) if elicitor == "model" else 1,
                 "errors": sum(bool(p["error"]) for p in preds.values()),
                 "calls": len(replies),
                 "seconds_per_call_mean": round(sum(r.get("seconds", 0.0) for r in replies) / len(replies), 2)
                 if replies else 0.0,
                 "input_tokens": sum(r.get("input_tokens", 0) for r in replies),
                 "output_tokens": sum(r.get("output_tokens", 0) for r in replies),
                 "cost_usd": round(sum(r.get("cost_usd", 0.0) for r in replies), 4),
                 "models_reported": sorted({r.get("model", "") for r in replies if r.get("model")}),
                 "non_verbatim_spans": sum(1 for p in preds.values() for i in p["issues"]
                                           if i.get("verbatim") is False)})
    return {"meta": meta, "predictions": preds}


# ---- CLI -------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build-gold", help="combine two label sets into gold.jsonl")
    b.add_argument("--texts", type=Path, default=TEXTS)
    b.add_argument("--a", type=Path, default=LABELS_A)
    b.add_argument("--b", type=Path, default=LABELS_B)
    b.add_argument("--out", type=Path, default=GOLD)
    p = sub.add_parser("predict", help="run an elicitor over texts")
    p.add_argument("--texts", type=Path, default=TEXTS)
    p.add_argument("--elicitor", choices=("det_v1", "det_v0", "model"), required=True)
    p.add_argument("--model", default=None)
    p.add_argument("--jobs", type=int, default=1)
    p.add_argument("--out", type=Path, required=True)
    s = sub.add_parser("score", help="score prediction files; the first is the baseline")
    s.add_argument("files", nargs="+", type=Path)
    s.add_argument("--gold", type=Path, default=GOLD)
    s.add_argument("--out", type=Path, default=None)
    s.add_argument("--verbose", action="store_true")
    a = ap.parse_args(argv)

    if a.cmd == "build-gold":
        texts = load_jsonl(a.texts)
        la = {r["id"]: r.get("issues", []) for r in load_jsonl(a.a)}
        lb = {r["id"]: r.get("issues", []) for r in load_jsonl(a.b)}
        gold = combine(texts, la, lb)
        a.out.write_text("".join(json.dumps(g, ensure_ascii=False) + "\n" for g in gold), encoding="utf-8")
        print(json.dumps({"agreement": agreement(gold, la, lb), "gold": str(a.out),
                          "sha256": {str(x): sha256_file(x) for x in (a.texts, a.a, a.b, a.out)}}, indent=2))
        return 0
    if a.cmd == "predict":
        texts = load_jsonl(a.texts)
        res = predict(texts, a.elicitor, a.model, a.jobs, log=lambda m: print(m, flush=True))
        res["meta"].update({"texts_file": str(a.texts), "texts_sha256": sha256_file(a.texts)})
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(json.dumps(res["meta"], indent=2))
        return 0 if not res["meta"]["errors"] else 3
    gold = load_gold(a.gold)
    results: dict[str, Any] = {"gold": str(a.gold), "gold_sha256": sha256_file(a.gold), "systems": {}, "paired": {}}
    per: dict[str, list] = {}
    for f in a.files:
        data = json.loads(f.read_text(encoding="utf-8"))
        name = f.stem
        sc = score(gold, data["predictions"])
        per[name] = sc["per_item"]
        results["systems"][name] = {**sc["summary"], "errors": data["meta"].get("errors", 0),
                                    **({"per_item": sc["per_item"]} if a.verbose else {})}
    names = list(per)
    for other in names[1:]:
        results["paired"][f"{other}_vs_{names[0]}"] = compare(gold, per[names[0]], per[other])
    print(json.dumps(results, indent=2, ensure_ascii=False))
    if a.out:
        a.out.write_text(json.dumps(results, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
