"""EXP-0017: compact packet rendering, non-inferiority on the saved condensed packets.

Implements EXP-0017-compact-render-noninferiority.md. The 24 packets the EXP-0015 (150 words) and
EXP-0016 (75 and 40 words) packet senders wrote are rendered two ways:

- ``md``: ``blind_sender.render_tbs_md`` (the Composer's ``render_markdown``), byte-identical to
  what the EXP-0015/16 packet receivers read;
- ``compact``: ``tbs.candidates.compact_render.render_compact`` of the same Composer packet.

Each rendering goes into the unchanged ``work_order.WORK_PROMPT`` and is read by haiku x 3, in
one shuffled batch, so the ``md`` arm is a concurrent control. The saved EXP-0015/16 packet
receiver rows are a second, historical control.

    python3 -m research.experiments.exp_0017 plan      --tasks F --sha256 H   # no model call
    python3 -m research.experiments.exp_0017 receivers --tasks F --sha256 H
    python3 -m research.experiments.exp_0017 analyze   --tasks F --sha256 H
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import time
from pathlib import Path
from typing import Any

from research.benchmarks import blind_sender as bs
from research.benchmarks import work_order as wo
from research.benchmarks.paired_handoff import build_packet, sign_test
from research.experiments import exp_0015 as ex
from tbs.candidates.compact_render import render_compact

HERE = Path(__file__).parent
DIR = HERE / "EXP-0017"
SOURCES = ("EXP-0015", "EXP-0016")
ARMS = ("md", "compact")
RECEIVER_MODEL = "haiku"
REPEATS = 3
SEED = 17
MARGIN = 0.01          # non-inferiority margin on the required-failure rate (absolute)
TOKEN_CUT = 0.03       # minimum relative cut in mean receiver input tokens
BOOT = 10_000
MAX_ERROR_SHARE = 0.10
TRAP_TOLERANCE = 1     # compact may have at most this many more real forbidden uses than md


# ---- handoffs ------------------------------------------------------------------------------------

def load_packets(root: Path = HERE) -> list[dict[str, Any]]:
    """The packet senders' replies from EXP-0015 and EXP-0016, parsed. Every one must render."""
    out = []
    for src in SOURCES:
        for r in ex._load(root / src / "senders.json")["rows"]:
            if r["form"] != "tbs":
                continue
            pkt = bs.parse_packet_reply(r.get("text") or "")
            issues = bs.packet_issues(pkt) if pkt is not None else ["reply is not a JSON object"]
            if r.get("error") or issues:
                raise ValueError(f"{src} {r['key']}: saved packet does not render: {r.get('error') or issues}")
            out.append({"key": r["key"], "source": src, "task": r["task"], "sender": r["sender"],
                        "repeat": r["repeat"], "budget": r.get("budget") or ex.BUDGET, "packet": pkt})
    return out


def renderings(task_id: str, pkt: dict[str, Any]) -> dict[str, str]:
    md = bs.render_tbs_md(task_id, pkt)
    compact = render_compact(build_packet({"id": task_id, "intent": pkt["intent"], "concepts": pkt["concepts"]}))
    return {"md": md, "compact": compact}


def receiver_jobs(tasks: list[dict[str, Any]], packets: list[dict[str, Any]],
                  seed: int = SEED) -> list[dict[str, Any]]:
    by_id = {t["id"]: t for t in tasks}
    jobs = []
    for p in packets:
        t = by_id[p["task"]]
        texts = renderings(p["task"], p["packet"])
        for arm in ARMS:
            prompt = wo.WORK_PROMPT.format(handoff=texts[arm], work_order=t["work_order"].strip())
            for rep in range(REPEATS):
                jobs.append({"key": f"{p['key']}~{arm}~{RECEIVER_MODEL}{rep}", "task": p["task"], "arm": arm,
                             "handoff": p["key"], "source": p["source"], "budget": p["budget"],
                             "receiver": RECEIVER_MODEL, "model": RECEIVER_MODEL, "repeat": rep,
                             "handoff_chars": len(texts[arm]), "handoff_words": len(texts[arm].split()),
                             "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest()[:16],
                             "prompt": prompt})
    random.Random(seed).shuffle(jobs)
    return jobs


def saved_control_rows(root: Path = HERE) -> list[dict[str, Any]]:
    """The EXP-0015/16 packet receiver rows, relabelled as arm ``saved``."""
    rows = []
    for src in SOURCES:
        for r in ex._load(root / src / "receivers.json")["rows"]:
            if r["arm"] == "tbs":
                rows.append({**r, "arm": "saved", "source": src})
    return rows


# ---- scoring and analysis ------------------------------------------------------------------------

def score(tasks: list[dict[str, Any]], rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Per run: failed required checks, raw forbidden matches, TODOs. Error rows are kept, unscored."""
    out = []
    for r in ex.score_receivers(tasks, rows):
        req = [c for c in r["checks"] if c["kind"] == "required"]
        forb = [c for c in r["checks"] if c["kind"] == "forbidden"]
        out.append({**r, "req_total": len(req), "req_failed": sum(not c["passed"] for c in req),
                    "forb_raw": sum(not c["passed"] for c in forb)})
    return out


def per_handoff(scored: list[dict[str, Any]], arm: str) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for r in scored:
        if r["arm"] != arm or r["error"]:
            continue
        h = out.setdefault(r["handoff"], {"runs": 0, "req_failed": 0, "req_total": 0, "forb_raw": 0, "todo": 0,
                                          "input_tokens": 0, "output_tokens": 0})
        h["runs"] += 1
        for k in ("req_failed", "req_total", "forb_raw", "todo", "input_tokens", "output_tokens"):
            h[k] += r[k]
    return out


def boot_upper(pairs: list[tuple[int, int, int, int]], n: int = BOOT, seed: int = SEED, q: float = 0.95) -> float:
    """One-sided upper ``q`` bound of rate(a) - rate(b), resampling handoffs (clusters) with replacement.

    ``pairs``: per handoff (failed_a, total_a, failed_b, total_b)."""
    rng = random.Random(seed)
    k = len(pairs)
    diffs = []
    for _ in range(n):
        fa = ta = fb = tb = 0
        for _ in range(k):
            a, b, c, d = pairs[rng.randrange(k)]
            fa, ta, fb, tb = fa + a, ta + b, fb + c, tb + d
        diffs.append(fa / ta - fb / tb)
    diffs.sort()
    return diffs[min(n - 1, math.ceil(q * n) - 1)]


def compare(a: dict[str, dict[str, Any]], b: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Arm a (candidate) against arm b (control) on the handoffs both have."""
    keys = sorted(set(a) & set(b))
    pairs = [(a[k]["req_failed"], a[k]["req_total"], b[k]["req_failed"], b[k]["req_total"]) for k in keys]
    fa, ta = sum(p[0] for p in pairs), sum(p[1] for p in pairs)
    fb, tb = sum(p[2] for p in pairs), sum(p[3] for p in pairs)
    diff = fa / ta - fb / tb if ta and tb else None
    upper = boot_upper(pairs) if pairs else None
    ra, rb = sum(a[k]["runs"] for k in keys), sum(b[k]["runs"] for k in keys)
    tok_a = sum(a[k]["input_tokens"] for k in keys) / ra if ra else None
    tok_b = sum(b[k]["input_tokens"] for k in keys) / rb if rb else None
    fewer_tokens = sum(a[k]["input_tokens"] / a[k]["runs"] < b[k]["input_tokens"] / b[k]["runs"] for k in keys)
    w = l = t = 0   # set-aside (raw forbidden) per handoff, mean per run: a lower = win for a
    for k in keys:
        d = b[k]["forb_raw"] / b[k]["runs"] - a[k]["forb_raw"] / a[k]["runs"]
        w, l, t = w + (d > 0), l + (d < 0), t + (d == 0)
    return {
        "handoffs": len(keys), "runs": [ra, rb],
        "required_failed": [fa, fb], "required_total": [ta, tb],
        "rate_diff": None if diff is None else round(diff, 5),
        "rate_diff_upper95": None if upper is None else round(upper, 5),
        "non_inferior": upper is not None and upper < MARGIN,
        "input_tokens_mean": [None if tok_a is None else round(tok_a, 1), None if tok_b is None else round(tok_b, 1)],
        "token_cut": None if not tok_b else round((tok_b - tok_a) / tok_b, 4),
        "handoffs_with_fewer_tokens": fewer_tokens,
        "output_tokens_mean": [round(sum(a[k]["output_tokens"] for k in keys) / ra, 1) if ra else None,
                               round(sum(b[k]["output_tokens"] for k in keys) / rb, 1) if rb else None],
        "forbidden_raw": [sum(a[k]["forb_raw"] for k in keys), sum(b[k]["forb_raw"] for k in keys)],
        "forbidden_pairs": {"candidate_fewer": w, "candidate_more": l, "ties": t,
                            "sign_p": round(sign_test(w, l), 4)},
        "todo_mean": [round(sum(a[k]["todo"] for k in keys) / ra, 2) if ra else None,
                      round(sum(b[k]["todo"] for k in keys) / rb, 2) if rb else None],
    }


def analyze(tasks: list[dict[str, Any]], rows: list[dict[str, Any]],
            saved: list[dict[str, Any]]) -> dict[str, Any]:
    scored = score(tasks, rows)
    scored_saved = score(tasks, saved)
    arms = {arm: per_handoff(scored, arm) for arm in ARMS}
    arms["saved"] = per_handoff(scored_saved, "saved")
    errors = {arm: sum(bool(r["error"]) for r in scored if r["arm"] == arm) for arm in ARMS}
    runs = {arm: sum(r["arm"] == arm for r in scored) for arm in ARMS}
    inconclusive = any(runs[a] == 0 or errors[a] / runs[a] > MAX_ERROR_SHARE for a in ARMS)
    primary = compare(arms["compact"], arms["md"])
    token_ok = primary["token_cut"] is not None and primary["token_cut"] >= TOKEN_CUT
    by_budget = {}
    for b in sorted({r["budget"] for r in rows}):
        keys = {r["handoff"] for r in rows if r["budget"] == b}
        sub = {arm: {k: v for k, v in arms[arm].items() if k in keys} for arm in ("compact", "md", "saved")}
        by_budget[str(b)] = {"compact_vs_md": compare(sub["compact"], sub["md"]),
                             "compact_vs_saved": compare(sub["compact"], sub["saved"])}
    # does the md arm reproduce the saved prompt? same prompt -> same input tokens
    tok_match = {k: (round(arms["md"][k]["input_tokens"] / arms["md"][k]["runs"], 1),
                     round(arms["saved"][k]["input_tokens"] / arms["saved"][k]["runs"], 1))
                 for k in sorted(set(arms["md"]) & set(arms["saved"]))}
    return {
        "runs": runs, "errors": errors, "inconclusive": inconclusive,
        "rule1_non_inferiority": {**primary, "margin": MARGIN},
        "rule2_tokens": {"token_cut": primary["token_cut"], "threshold": TOKEN_CUT, "passed": token_ok},
        "decision_before_trap_guard": ("inconclusive" if inconclusive else
                                       "adopt if trap guard passes" if primary["non_inferior"] and token_ok
                                       else "do not adopt"),
        "secondary_compact_vs_saved": compare(arms["compact"], arms["saved"]),
        "replication_md_vs_saved": compare(arms["md"], arms["saved"]),
        "by_budget": by_budget,
        "md_vs_saved_input_tokens": tok_match,
        "md_saved_token_mismatches": sorted(k for k, (x, y) in tok_match.items() if x != y),
        "per_handoff": {k: {arm: arms[arm].get(k) for arm in (*ARMS, "saved")} for k in sorted(arms["md"])},
    }


# ---- blind trap review ---------------------------------------------------------------------------

def trap_items(tasks: list[dict[str, Any]], rows: list[dict[str, Any]], seed: int = SEED) -> list[dict[str, Any]]:
    """Every forbidden match in the new arms, shuffled; ``rid`` is the only link to the arm."""
    by_id = {t["id"]: t for t in tasks}
    items = []
    for r in score(tasks, rows):
        if r["error"]:
            continue
        checks = {c["id"]: c for c in by_id[r["task"]]["checks"]}
        for c in r["checks"]:
            if c["kind"] == "forbidden" and not c["passed"]:
                items.append({"key": r["key"], "arm": r["arm"], "task": r["task"], "check": c["id"],
                              "item": checks[c["id"]]["item"], "match": c["match"]})
    random.Random(seed).shuffle(items)
    for i, it in enumerate(items):
        it["rid"] = f"t{i:03d}"
    return items


def trap_guard(items: list[dict[str, Any]], labels: dict[str, str]) -> dict[str, Any]:
    """labels: rid -> "wrong_value" | "checker_miss". Every item needs a label."""
    missing = [it["rid"] for it in items if it["rid"] not in labels]
    bad = sorted({v for v in labels.values() if v not in ("wrong_value", "checker_miss")})
    if missing or bad:
        raise ValueError(f"unlabelled {missing[:5]}... or unknown labels {bad}")
    real = {arm: sum(labels[it["rid"]] == "wrong_value" for it in items if it["arm"] == arm) for arm in ARMS}
    raw = {arm: sum(it["arm"] == arm for it in items) for arm in ARMS}
    return {"raw": raw, "wrong_value": real, "tolerance": TRAP_TOLERANCE,
            "passed": real["compact"] <= real["md"] + TRAP_TOLERANCE}


# ---- CLI -----------------------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=("plan", "receivers", "analyze", "traps", "guard"))
    ap.add_argument("--tasks", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=DIR)
    ap.add_argument("--sha256", default=None, help="refuse to run unless the task file has this sha256")
    a = ap.parse_args(argv)
    if a.sha256 and hashlib.sha256(a.tasks.read_bytes()).hexdigest() != a.sha256:
        raise SystemExit(f"{a.tasks} does not match the frozen sha256 {a.sha256}")
    tasks = wo.load_tasks(a.tasks)
    packets = load_packets()
    rec_f = a.out / "receivers.json"
    if a.cmd == "plan":
        jobs = receiver_jobs(tasks, packets)
        sizes: dict[str, dict[str, int]] = {}
        for j in jobs:
            sizes.setdefault(j["handoff"], {})[j["arm"]] = j["handoff_chars"]
        md, cp = sum(v["md"] for v in sizes.values()), sum(v["compact"] for v in sizes.values())
        print(json.dumps({"packets": len(packets), "jobs": len(jobs), "md_chars": md, "compact_chars": cp,
                          "ratio": round(cp / md, 4), "first_jobs": [j["key"] for j in jobs[:4]]}, indent=1))
        return 0
    if a.cmd == "receivers":
        if rec_f.exists():
            raise SystemExit(f"{rec_f} exists; receivers run once")
        t0 = time.time()
        rows = ex.run_calls(receiver_jobs(tasks, packets), lambda j: ex.claude_call(j["model"], wo.RECEIVER_SYSTEM))
        ex._dump(rec_f, {"meta": {"started_at": t0, "wall_seconds": round(time.time() - t0, 1), "seed": SEED,
                                  "system_prompt": wo.RECEIVER_SYSTEM}, "rows": rows})
        print(json.dumps({"rows": len(rows), "errors": sum(bool(r["error"]) for r in rows)}))
        return 0
    rows = ex._load(rec_f)["rows"]
    if a.cmd == "analyze":
        res = analyze(tasks, rows, saved_control_rows())
        ex._dump(a.out / "analysis.json", res)
        print(json.dumps({k: v for k, v in res.items() if k != "per_handoff"}, indent=1))
        return 0
    items = trap_items(tasks, rows)
    if a.cmd == "traps":   # blind listing: no arm, key or handoff
        ex._dump(a.out / "trap_key.json", items)
        for it in items:
            print(f"{it['rid']}  {it['task'].split('-')[0]}:{it['check']}  [{it['item']}]  ...{it['match']}...")
        print(f"{len(items)} items")
        return 0
    labels = ex._load(a.out / "trap_labels.json")
    g = trap_guard(items, labels)
    ex._dump(a.out / "trap_guard.json", g)
    print(json.dumps(g, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
