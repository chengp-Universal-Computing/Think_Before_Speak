"""EXP-0015 pilot: condensed handoffs under a 150-word budget, read by receivers who see only them.

Implements EXP-0015-condensed-handoff-pilot.md:

- ``senders``: 2 forms x 2 sender models x 2 repeats per task. Each sender is one isolated
  ``claude -p`` call (no tools, empty temporary cwd) on ``blind_sender.sender_prompt``.
- ``receivers``: haiku x 3 per valid handoff, which sees only the handoff and the work order,
  plus whole-thread controls (haiku x 3, opus x 1, sonnet x 1 per task).
- ``gold``: required checks that both the opus and the sonnet whole-thread runs fail (suspects).
- ``analyze``: fidelity (strict and carried), the pre-registered decision rules and the
  reported-only analyses. ``--drop TASK:kN`` removes a check by gold-check verdict.

    python3 -m research.experiments.exp_0015 senders   --tasks F
    python3 -m research.experiments.exp_0015 receivers --tasks F
    python3 -m research.experiments.exp_0015 gold      --tasks F
    python3 -m research.experiments.exp_0015 analyze   --tasks F [--drop W03-x:k4 ...]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Callable

from research.benchmarks import blind_sender as bs
from research.benchmarks import work_order as wo
from research.benchmarks.paired_handoff import Reply, make_claude_receiver, sign_test

DIR = Path(__file__).parent / "EXP-0015"
BUDGET = 150
SENDER_MODELS = {"opus": None, "haiku": "haiku"}   # None: the CLI default model (opus)
SENDER_REPEATS = 2
RECEIVER_MODEL = "haiku"
RECEIVER_REPEATS = 3
CONTROLS = (("haiku", "haiku", 3), ("opus", None, 1), ("sonnet", "sonnet", 1))
MAX_PARALLEL = 12
TIMEOUT_S = 600.0
CEILING = 0.95
SIGNAL_WINS, SIGNAL_MAX_LOSSES = 5, 1
ARMS = ("nl", "tbs")

Call = Callable[[str], Reply]


def short(task_id: str) -> str:
    return task_id.split("-")[0]


Drop = frozenset[tuple[str, str]]   # (short task id, check id) removed by gold-check verdict


def parse_drop(items: list[str]) -> Drop:
    """``W03:k4`` or ``W03-full-id:k4`` -> ("W03", "k4")."""
    out = set()
    for s in items:
        tid, sep, cid = s.partition(":")
        if not sep or not cid:
            raise ValueError(f"bad --drop {s!r}; want TASK:kN")
        out.add((short(tid), cid))
    return frozenset(out)


def task_drop(task: dict[str, Any], drop: Drop) -> frozenset[str]:
    return frozenset(cid for tid, cid in drop if tid == short(task["id"]))


# ---- running model calls ------------------------------------------------------------------------

def run_calls(jobs: list[dict[str, Any]], make_call: Callable[[dict[str, Any]], Call],
              max_parallel: int = MAX_PARALLEL, log: Callable[[str], None] = print) -> list[dict[str, Any]]:
    """Run each job's prompt once; retry once on a CLI error or timeout (infrastructure only)."""
    def one(job: dict[str, Any]) -> dict[str, Any]:
        call = make_call(job)
        attempts = []
        for _ in range(2):
            r = call(job["prompt"])
            attempts.append(r.error)
            if not r.error:
                break
        row = {k: v for k, v in job.items() if k != "prompt"}
        row.update({"text": r.text, "error": r.error, "attempts": attempts, "seconds": round(r.seconds, 2),
                    "input_tokens": r.input_tokens, "output_tokens": r.output_tokens,
                    "cost_usd": r.cost_usd, "model_reported": r.model})
        log(f"{job['key']:<34} {r.seconds:6.1f}s out={r.output_tokens:<6} err={r.error or '-'}")
        return row

    with ThreadPoolExecutor(max_workers=max_parallel) as ex:
        return list(ex.map(one, jobs))


def claude_call(model: str | None, system_prompt: str) -> Call:
    receive = make_claude_receiver(model, timeout_s=TIMEOUT_S, system_prompt=system_prompt)
    return lambda prompt: receive(prompt, {})


# ---- senders and handoffs ------------------------------------------------------------------------

def sender_jobs(tasks: list[dict[str, Any]], budget: int = BUDGET) -> list[dict[str, Any]]:
    return [{"key": f"{short(t['id'])}.{form}.{name}.r{rep}", "task": t["id"], "form": form, "sender": name,
             "repeat": rep, "prompt": bs.sender_prompt(t, form, budget)}
            for t in tasks for form in bs.FORMS for name in SENDER_MODELS for rep in range(SENDER_REPEATS)]


def _same(text: str) -> str:
    return text


def build_handoff(task: dict[str, Any], row: dict[str, Any], drop: frozenset[str] = frozenset(),
                  budget: int = BUDGET, normalize: Callable[[str], str] = _same) -> dict[str, Any]:
    """The handoff a sender reply yields: receiver text, fidelity, size and budget use.

    ``normalize`` (EXP-0016) transforms only the text fidelity is measured on; the receiver gets
    the handoff unchanged."""
    text = (row.get("text") or "").strip()
    h: dict[str, Any] = {"key": row["key"], "task": row["task"], "form": row["form"], "sender": row["sender"],
                         "repeat": row["repeat"], "valid": False, "issues": [], "receiver_text": ""}
    if row.get("error") or not text:
        h["issues"] = [f"no reply ({row.get('error') or 'empty'})"]
    elif row["form"] == "nl":
        h.update(valid=True, receiver_text=text, words=len(text.split()), budget_words=len(text.split()))
        h["fidelity"] = bs.fidelity(task, normalize(text), drop)
    else:
        packet = bs.parse_packet_reply(text)
        issues = bs.packet_issues(packet) if packet is not None else ["reply is not a JSON object"]
        if not issues:
            try:
                md = bs.render_tbs_md(task["id"], packet)
            except Exception as e:  # noqa: BLE001 - a malformed packet is a reported failure
                issues = [f"cannot render ({type(e).__name__}: {e})"]
        h["issues"] = issues
        if not issues:
            cw = bs.content_words(packet)
            h.update(valid=True, receiver_text=md, words=len(md.split()), budget_words=cw,
                     concepts=len(packet["concepts"]), packet=packet)
            h["fidelity"] = bs.fidelity(task, normalize(bs.scrub_hashes(md)), drop)
    if not h["valid"]:
        req = [c["id"] for c in task["checks"] if c["kind"] == "required" and c["id"] not in drop]
        h["fidelity"] = {"required": len(req), "required_stated": 0, "required_share": 0.0, "missing": req,
                         "derivable": [], "carried": 0, "carried_share": 0.0, "lost": req,
                         "forbidden_mentioned": []}
    h["over_budget"] = h.get("budget_words", 0) > budget
    return h


# ---- receivers -----------------------------------------------------------------------------------

def receiver_jobs(tasks: list[dict[str, Any]], handoffs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_id = {t["id"]: t for t in tasks}
    jobs = []
    for h in handoffs:
        if not h["valid"]:
            continue
        t = by_id[h["task"]]
        prompt = wo.WORK_PROMPT.format(handoff=h["receiver_text"], work_order=t["work_order"].strip())
        for rep in range(RECEIVER_REPEATS):
            jobs.append({"key": f"{h['key']}~{RECEIVER_MODEL}{rep}", "task": t["id"], "arm": h["form"],
                         "handoff": h["key"], "receiver": RECEIVER_MODEL, "model": RECEIVER_MODEL,
                         "repeat": rep, "prompt": prompt})
    for t in tasks:
        for name, model, n in CONTROLS:
            for rep in range(n):
                jobs.append({"key": f"{short(t['id'])}.thread~{name}{rep}", "task": t["id"], "arm": "thread",
                             "handoff": None, "receiver": name, "model": model, "repeat": rep,
                             "prompt": wo.build_prompt(t)})
    return jobs


def score_receivers(tasks: list[dict[str, Any]], rows: list[dict[str, Any]],
                    drop: Drop = frozenset()) -> list[dict[str, Any]]:
    by_id = {t["id"]: t for t in tasks}
    out = []
    for r in rows:
        t = by_id[r["task"]]
        td = task_drop(t, drop)
        checks = [c for c in wo.check_artifact(t, r["text"]) if c["id"] not in td] if not r["error"] else []
        out.append({**r, "checks": checks, "todo": len(re.findall(r"\bTODO\b", r["text"] or ""))})
    return out


# ---- gold check ----------------------------------------------------------------------------------

def gold(tasks: list[dict[str, Any]], rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Required checks that every opus and sonnet whole-thread run fails (suspects), with excerpts."""
    out: dict[str, Any] = {"suspects": [], "confirmed": 0}
    for t in tasks:
        runs = [r for r in rows if r["task"] == t["id"] and r["arm"] == "thread"
                and r["receiver"] in ("opus", "sonnet") and not r["error"]]
        for c in t["checks"]:
            if c["kind"] != "required":
                continue
            passed = [r["receiver"] for r in runs
                      if wo.first_match(c["any_of"], r["text"]) is not None]
            if passed:
                out["confirmed"] += 1
            else:
                out["suspects"].append({"check": f"{t['id']}:{c['id']}", "item": c["item"], "tags": c["tags"],
                                        "any_of": c["any_of"], "evidence": c["evidence"],
                                        "runs": len(runs)})
    return out


# ---- analysis ------------------------------------------------------------------------------------

def _pair_key(h: dict[str, Any]) -> tuple[str, str, int]:
    return h["task"], h["sender"], h["repeat"]


def signal(wins: int, losses: int) -> bool:
    return wins >= SIGNAL_WINS and losses <= SIGNAL_MAX_LOSSES


def paired(values: dict[tuple[str, str, int], dict[str, float]], better: str) -> dict[str, Any]:
    """Pairs (task, sender, repeat) -> {nl: x, tbs: y}. ``better`` is "higher" or "lower"."""
    wins = losses = ties = 0
    for v in values.values():
        if "nl" not in v or "tbs" not in v:
            continue
        d = v["tbs"] - v["nl"] if better == "higher" else v["nl"] - v["tbs"]
        wins, losses, ties = wins + (d > 0), losses + (d < 0), ties + (d == 0)
    return {"pairs": wins + losses + ties, "tbs_better": wins, "nl_better": losses, "ties": ties,
            "sign_p": round(sign_test(wins, losses), 4),
            "signal": "tbs" if signal(wins, losses) else "nl" if signal(losses, wins) else None}


def _rate(f: int, n: int) -> dict[str, Any]:
    return {"failed": f, "total": n, "rate": round(f / n, 4) if n else None}


def analyze(tasks: list[dict[str, Any]], sender_rows: list[dict[str, Any]], receiver_rows: list[dict[str, Any]],
            drop: Drop = frozenset(), exclude: Callable[[dict[str, Any]], bool] = lambda h: False,
            budget: int = BUDGET, normalize: Callable[[str], str] = _same) -> dict[str, Any]:
    by_id = {t["id"]: t for t in tasks}
    handoffs = [h for h in (build_handoff(by_id[r["task"]], r, task_drop(by_id[r["task"]], drop), budget, normalize)
                            for r in sender_rows) if not exclude(h)]
    hk = {h["key"]: h for h in handoffs}
    rec = [r for r in score_receivers(tasks, receiver_rows, drop) if r["handoff"] is None or r["handoff"] in hk]
    req_ids = {t["id"]: [c["id"] for c in t["checks"] if c["kind"] == "required" and c["id"] not in task_drop(t, drop)]
               for t in tasks}
    tags = {(t["id"], c["id"]): c["tags"] for t in tasks for c in t["checks"]}

    # 1. sender ceiling
    share = {arm: [h["fidelity"]["carried_share"] for h in handoffs if h["form"] == arm] for arm in ARMS}
    mean_share = {arm: round(sum(v) / len(v), 4) if v else None for arm, v in share.items()}
    ceiling = all(m is not None and m >= CEILING for m in mean_share.values())
    strict = {arm: [h["fidelity"]["required_share"] for h in handoffs if h["form"] == arm] for arm in ARMS}

    # 2. sender pairs on carried values
    sp: dict[tuple[str, str, int], dict[str, float]] = {}
    for h in handoffs:
        sp.setdefault(_pair_key(h), {})[h["form"]] = h["fidelity"]["carried"]

    # 3. receiver pairs on mean failed required checks (a failed handoff fails every required check)
    rp: dict[tuple[str, str, int], dict[str, float]] = {}
    per_handoff = {}
    for h in handoffs:
        runs = [r for r in rec if r["handoff"] == h["key"] and not r["error"]]
        n_req = len(req_ids[h["task"]])
        if not h["valid"]:
            fails = [n_req] * RECEIVER_REPEATS
        else:
            fails = [sum(not c["passed"] for c in r["checks"] if c["kind"] == "required") for r in runs]
        mean_fail = sum(fails) / len(fails) if fails else None
        per_handoff[h["key"]] = {"mean_required_failed": mean_fail, "runs": len(runs)}
        if mean_fail is not None:
            rp.setdefault(_pair_key(h), {})[h["form"]] = mean_fail

    def arm_rates(rows: list[dict[str, Any]]) -> dict[str, Any]:
        out: dict[str, Any] = {}
        for kind in ("required", "forbidden"):
            cs = [c for r in rows for c in r["checks"] if c["kind"] == kind]
            out[kind] = _rate(sum(not c["passed"] for c in cs), len(cs))
            for tag in wo.TAGS[kind]:
                ct = [c for c in cs if tag in c["tags"]]
                out[f"{kind}:{tag}"] = _rate(sum(not c["passed"] for c in ct), len(ct))
        out["runs"] = len(rows)
        out["errors"] = sum(bool(r["error"]) for r in rows)
        out["todo_mean"] = round(sum(r["todo"] for r in rows) / len(rows), 2) if rows else None
        out["input_tokens_mean"] = round(sum(r["input_tokens"] for r in rows) / len(rows), 1) if rows else None
        out["output_tokens_mean"] = round(sum(r["output_tokens"] for r in rows) / len(rows), 1) if rows else None
        return out

    rates = {arm: arm_rates([r for r in rec if r["arm"] == arm and r["receiver"] == RECEIVER_MODEL
                             and not r["error"]]) for arm in (*ARMS, "thread")}
    for name, _, _ in CONTROLS[1:]:
        rates[f"thread_{name}"] = arm_rates([r for r in rec if r["arm"] == "thread" and r["receiver"] == name
                                             and not r["error"]])
    failed_handoffs = {arm: sum(not h["valid"] for h in handoffs if h["form"] == arm) for arm in ARMS}

    # reported: does receiver failure follow fidelity?
    link = {arm: {"carried": [0, 0], "not_carried": [0, 0]} for arm in ARMS}
    for r in rec:
        if r["arm"] not in ARMS or r["error"]:
            continue
        f = hk[r["handoff"]]["fidelity"]
        carried = set(req_ids[r["task"]]) - set(f["lost"])
        for c in r["checks"]:
            if c["kind"] == "required":
                acc = link[r["arm"]]["carried" if c["id"] in carried else "not_carried"]
                acc[0], acc[1] = acc[0] + c["passed"], acc[1] + 1
    link_out = {arm: {k: {"passed": p, "total": n, "pass_rate": round(p / n, 4) if n else None}
                      for k, (p, n) in v.items()} for arm, v in link.items()}

    # reported: traps, by whether the handoff mentions the forbidden value
    traps = {arm: {"mentioned": [0, 0], "not_mentioned": [0, 0]} for arm in ARMS}
    for r in rec:
        if r["arm"] not in ARMS or r["error"]:
            continue
        mentioned = set(hk[r["handoff"]]["fidelity"]["forbidden_mentioned"])
        for c in r["checks"]:
            if c["kind"] == "forbidden":
                acc = traps[r["arm"]]["mentioned" if c["id"] in mentioned else "not_mentioned"]
                acc[0], acc[1] = acc[0] + (not c["passed"]), acc[1] + 1
    traps_out = {arm: {k: _rate(f, n) for k, (f, n) in v.items()} for arm, v in traps.items()}
    mentions = {arm: sum(len(h["fidelity"]["forbidden_mentioned"]) for h in handoffs if h["form"] == arm)
                for arm in ARMS}

    lost_by_tag: dict[str, dict[str, int]] = {arm: {} for arm in ARMS}
    for h in handoffs:
        for cid in h["fidelity"]["lost"]:
            for tag in tags[(h["task"], cid)]:
                lost_by_tag[h["form"]][tag] = lost_by_tag[h["form"]].get(tag, 0) + 1

    sizes = [{k: h.get(k) for k in ("key", "valid", "words", "budget_words", "concepts", "over_budget")}
             | {"carried": h["fidelity"]["carried"], "required": h["fidelity"]["required"],
                "strict": h["fidelity"]["required_stated"], "lost": h["fidelity"]["lost"],
                "derivable": h["fidelity"]["derivable"], "forbidden_mentioned": h["fidelity"]["forbidden_mentioned"],
                "issues": h["issues"], **per_handoff[h["key"]]} for h in handoffs]
    return {
        "dropped": sorted(f"{t}:{c}" for t, c in drop),
        "handoffs": len(handoffs),
        "failed_handoffs": failed_handoffs,
        "over_budget": {arm: sum(h["over_budget"] for h in handoffs if h["form"] == arm) for arm in ARMS},
        "rule1_sender_ceiling": {"mean_carried_share": mean_share, "threshold": CEILING, "ceiling": ceiling,
                                 "decision": "no-go (sender ceiling)" if ceiling else "go (loss occurs)",
                                 "mean_strict_share": {a: round(sum(v) / len(v), 4) if v else None
                                                       for a, v in strict.items()}},
        "rule2_sender_pairs": paired(sp, "higher"),
        "rule3_receiver_pairs": paired(rp, "lower"),
        "receiver_rates": rates,
        "fidelity_link": link_out,
        "traps": traps_out,
        "forbidden_mentions_in_handoffs": mentions,
        "lost_by_tag": lost_by_tag,
        "per_handoff": sizes,
    }


# ---- CLI -----------------------------------------------------------------------------------------

def _load(p: Path) -> Any:
    return json.loads(p.read_text(encoding="utf-8"))


def _dump(p: Path, obj: Any) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=("senders", "receivers", "gold", "analyze"))
    ap.add_argument("--tasks", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=DIR)
    ap.add_argument("--drop", nargs="*", default=[], help="TASK_ID:kN checks dropped by gold-check verdict")
    ap.add_argument("--sha256", default=None, help="refuse to run unless the task file has this sha256")
    a = ap.parse_args(argv)
    if a.sha256 and hashlib.sha256(a.tasks.read_bytes()).hexdigest() != a.sha256:
        raise SystemExit(f"{a.tasks} does not match the frozen sha256 {a.sha256}")
    tasks = wo.load_tasks(a.tasks)
    issues = [i for t in tasks for i in wo.validate_task(t, wo.V2_SPEC)]
    if issues:
        print(json.dumps({"issues": issues}, indent=1))
        return 2
    senders_f, receivers_f = a.out / "senders.json", a.out / "receivers.json"
    if a.cmd == "senders":
        if senders_f.exists():
            raise SystemExit(f"{senders_f} exists; senders run once")
        t0 = time.time()
        rows = run_calls(sender_jobs(tasks), lambda j: claude_call(SENDER_MODELS[j["sender"]], bs.SENDER_SYSTEM))
        _dump(senders_f, {"meta": {"started_at": t0, "wall_seconds": round(time.time() - t0, 1), "budget": BUDGET,
                                   "system_prompt": bs.SENDER_SYSTEM, "models": SENDER_MODELS},
                          "rows": rows})
        print(json.dumps({"rows": len(rows), "errors": sum(bool(r["error"]) for r in rows)}))
        return 0
    if a.cmd == "receivers":
        if receivers_f.exists():
            raise SystemExit(f"{receivers_f} exists; receivers run once")
        by_id = {t["id"]: t for t in tasks}
        handoffs = [build_handoff(by_id[r["task"]], r) for r in _load(senders_f)["rows"]]
        t0 = time.time()
        rows = run_calls(receiver_jobs(tasks, handoffs),
                         lambda j: claude_call(j["model"], wo.RECEIVER_SYSTEM))
        _dump(receivers_f, {"meta": {"started_at": t0, "wall_seconds": round(time.time() - t0, 1),
                                     "system_prompt": wo.RECEIVER_SYSTEM}, "rows": rows})
        print(json.dumps({"rows": len(rows), "errors": sum(bool(r["error"]) for r in rows)}))
        return 0
    rec_rows = _load(receivers_f)["rows"]
    if a.cmd == "gold":
        g = gold(tasks, rec_rows)
        _dump(a.out / "gold.json", g)
        print(json.dumps(g, indent=1))
        return 0
    drop = parse_drop(a.drop)
    sender_rows = _load(senders_f)["rows"]
    res = {"main": analyze(tasks, sender_rows, rec_rows, drop),
           "without_over_budget": analyze(tasks, sender_rows, rec_rows, drop, lambda h: h["over_budget"]),
           "without_failed_handoffs": analyze(tasks, sender_rows, rec_rows, drop, lambda h: not h["valid"])}
    _dump(a.out / "analysis.json", res)
    m = res["main"]
    print(json.dumps({k: m[k] for k in ("failed_handoffs", "over_budget", "rule1_sender_ceiling",
                                        "rule2_sender_pairs", "rule3_receiver_pairs", "fidelity_link",
                                        "traps", "forbidden_mentions_in_handoffs", "lost_by_tag")}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
