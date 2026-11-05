"""EXP-0042 driver: values 0.2 to receivers, the receiver add-on of ADR-0005 §6.

Written by runner session 48 before any EXP-0042 model call, and registered by sha256 in
``research/experiments/EXP-0042-values-receivers-preregistration.md`` before the first call.
Version 2 (session 48, before any call) answers the code review's F1 to F7
(``research/experiments/EXP-0042/driver_review.md``; regression tests in
``tests/test_exp_0042_review.py``). Version 3 (session 48, before any call) answers the check's
F9: EXP-0034's folders that the reused loaders read by glob must hold exactly the registered files.
Version 4 (session 48, before any call) answers F11: ``analyse`` reruns the refusal checks on the
inputs (pins, task file, stored materials, REV-0006 conditions), and any problem they find makes
the analysis not final.

    python3 -m research.experiments.exp_0042 check          # every refusal condition; no call
    python3 -m research.experiments.exp_0042 sizes          # deterministic prompt sizes; no call
    python3 -m research.experiments.exp_0042 run            # the receiver calls (cap USD 5)
    python3 -m research.experiments.exp_0042 analyse [--json OUT]

**Tasks:** ``cross_context_v2``'s 12 held-out tasks (EXP-0034's frozen file), at G0.

**Arms**, each with EXP-0034's receiver prompt (``exp_0034.build_prompt``):
- ``3``: the author's closure (``exp_0024_runs.packet_for(task, "3")``) rendered by
  ``packet02.render_markdown``. This is EXP-0034's arm 3 material, run again now as the
  concurrent control.
- ``3V``: the same packet rendered by values 0.2 (``render02_values_0_2.render_values``), in
  arm 3's slot.
- ``3S``: EXP-0034's accepted sender-built workspace (``exp_0034.load_material``, checked against
  its recorded sha256), compiled by ``exp_0034.packet_3s`` and rendered by ``render_markdown``.
  This is EXP-0034's arm 3S material, run again now as the concurrent control.
- ``3SV``: the same packet as ``3S`` rendered by values 0.2, in arm 3S's slot.

**Runs:** receivers ``claude-haiku-5-5`` then ``claude-sonnet-5-5`` (EXP-0034's ids), 2 repeats,
one chunk per receiver (``<out>/heldout/<receiver>.json``), through ``exp_0034.run_chunk``: up to
8 calls at once, one retry on a CLI error or timeout, a reply that reports another model rerun
once, every call journaled as it returns, a killed chunk's journal filed with its dollars, and a
chunk this driver version wrote is never run again (so a killed run resumes). Within a chunk the
jobs go task by task, repeat by repeat, in the arm order 3, 3V, 3S, 3SV, so each values arm runs
beside its markdown control. A task without an accepted sender workspace gets ``missing`` 3S and
3SV jobs (no call; scored as failed).

**Cost cap:** USD 5 for every call of this experiment, in its own ``<out>/spend.json`` (written
with ``cap_usd`` 5.0 before the first call); no call starts once the recorded total reaches it.

**Refusals,** before any call (``problems``):
- a pinned file differs (``PINNED``: EXP-0034's pins, the candidate, EXP-0034's driver and
  analysis, EXP-0024's prompts, runs and report code, checker v1 (``cross_context.py`` and
  ``work_order.py``), EXP-0039's packet code, REV-0006's condition check and EXP-0040's stored
  measurement), or EXP-0034's run files that this driver reads (gold rows and verdicts, held-out
  senders, writers and receiver chunks) differ from their registered digest (``inputs_digest``;
  review F2, F3), or EXP-0034's ``gold/`` and ``heldout/`` folders, which the reused loaders read
  by glob, hold other files than those (``e34_folder_problems``; review F9);
- the held-out task file differs from the frozen one, or a sender workspace differs from its
  recorded sha256;
- a task's markdown or values material differs from the sha256 that EXP-0040's committed
  measurement (``research/experiments/EXP-0040/sizes.json``) stored for that packet, or that
  measurement found a required value lost (``measured_problems``; review F3);
- a condition of one of REV-0006's ten findings occurs on EXP-0039's 62 packets
  (``exp_0040_rev_repro.on_data``);
- the output folder holds a chunk written by another driver version or experiment, or chunks
  without a spend file, or a spend file with another cap or with less than the written chunks'
  dollars (``out_problems``; review F1, F5).

**Scoring and analysis:** checker v1 (``exp_0024_runs.score``) scores each row when its chunk is
written. ``analyse`` reads only the two chunks this driver version wrote, and only when each holds
exactly the registered jobs (review F6). It uses EXP-0034's gold account (``exp_0034.gold_account``
over EXP-0034's gold rows and verdicts) for the counted required checks, rescored with the
dropped checks removed (``exp_0024_report.rescore``), and EXP-0034's comparison
(``exp_0034_analysis.compare`` and ``success_conditions``: pooled difference at least -0.05,
every task at least -0.20). The token condition is this experiment's: the values arm's mean input
tokens at most 0.90 of its control's. A row whose reply reports a model other than its job's is
left out of success and tokens, as a CLI error is, and counted (review F4). The analysis is
**final** only with both chunks valid, no job stopped by the cost cap (before its first call or
before its retry; review F7), no stored row that differs from a fresh scoring, no row from
another model, and every input refusal check still passing at analysis time (review F11).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any, Callable

from research.benchmarks import cross_context as cc
from research.experiments import exp_0024 as part1
from research.experiments import exp_0024_runs as runs
from research.experiments import exp_0034 as e34
from research.experiments import exp_0034_analysis as an
from research.experiments.exp_0024_analysis import at_least
from tbs import packet02
from tbs.candidates.render02_values_0_2 import render_values

ROOT = Path(__file__).resolve().parent.parent.parent
OUT = ROOT / "research/experiments/EXP-0042/runs"
E34_OUT = e34.OUT
E34_RUNS = "research/experiments/EXP-0034/runs"
ARMS = ("3", "3V", "3S", "3SV")
CONTROL = {"3V": "3", "3SV": "3S"}
SLOT = {"3": "3", "3V": "3", "3S": "3S", "3SV": "3S"}          # the arm whose EXP-0034 prompt is used
RECEIVERS = e34.RECEIVERS
HELDOUT_IDS = tuple(f"H{n}" for n in range(11, 23))
REPEATS = 2
LEVEL = e34.LEVEL
COST_CAP_USD = 5.0
TOKEN_RATIO = 0.90
EXPERIMENT = "EXP-0042"
CANDIDATE = "tbs/candidates/render02_values_0_2.py"
STORED = "research/experiments/EXP-0040/sizes.json"
PINNED = {
    **e34.PINNED,
    CANDIDATE: "03492bb4d79f38ac3abb11dee69e6e8099e77bb4d24e11dde3a90b94654d71a6",
    "research/experiments/exp_0034.py": "fc17d0d26be769fcc3a6e85e3a1ad2cb99f5a9fb4e5dc7149bfdf382bff56673",
    "research/experiments/exp_0034_analysis.py": "135f40583010f0b83e6de3b10a1827c25c7d61aebb0609fdb72673f67b266a94",
    "research/experiments/exp_0024.py": "a4af4444a5677a58a485125c67e2c1ce51510734375ac2306a9a90530ac78057",
    "research/experiments/exp_0024_runs.py": "428f99816e8327545789a50cc652b8ce98e927914e904658e7a82d6f311083e4",
    "research/experiments/exp_0024_report.py": "9f0b0a71c325c2b1989f6cd4d1a5bb029869505cbe1a9c1aefab4aeddb4fb866",
    "research/benchmarks/cross_context.py": "4c84949ca15db7b1e7535ea85fe88c36888cb41209cddac2d6a59e55869fa8c5",
    "research/benchmarks/work_order.py": "7f16f70556bc3478358e2a5221fe8591f5d0e21a46e2706f3300913824d1615b",
    "research/experiments/exp_0039_renderings.py": "e24ce337a3eb6945805484a9aba7801084ae004bfe2cc7ae7575234b0775c200",
    "research/experiments/exp_0040_rev_repro.py": "420642c1559b9c2759a4ad0b513a9da8dbec6ee7deaec3bbcbb518433f3a4e20",
    STORED: "b3f79514f6997d3361bdd663954559b3a3ca71fb6d14f83db2c84b7a2dbf0240",
}
E34_INPUTS_SHA256 = "b336108b7baf9a979476373fa02dfcab522c9b96b228bc9d517f8f4a7788b66c"


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def sha16(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def driver_sha256() -> str:
    return sha256_file(Path(__file__))


def e34_inputs(task_ids: tuple[str, ...] = HELDOUT_IDS) -> list[str]:
    """EXP-0034's run files this driver reads: the gold rows and verdicts (the counted checks), the
    held-out senders and writers (``load_material`` reads both) and the held-out receiver chunks
    (the drift report)."""
    files = [f"{E34_RUNS}/gold/opus.json", f"{E34_RUNS}/gold/sonnet.json", f"{E34_RUNS}/gold_verdicts.json"]
    files += [f"{E34_RUNS}/{kind}/{t}.json" for kind in ("senders", "writers") for t in task_ids]
    files += [f"{E34_RUNS}/heldout/{e34.short(m)}_arm{a}.json" for m in RECEIVERS for a in e34.ORDER]
    return sorted(files)


def inputs_digest(root: Path = ROOT, files: list[str] | None = None) -> str:
    """One sha256 over each input file's path and sha256 ("missing" for a missing file)."""
    h = hashlib.sha256()
    for rel in e34_inputs() if files is None else files:
        p = root / rel
        d = sha256_file(p) if p.is_file() else "missing"
        h.update(rel.encode("utf-8") + b"\0" + d.encode("ascii") + b"\n")
    return h.hexdigest()


def e34_folder_problems(root: Path = ROOT) -> list[str]:
    """EXP-0034's folders that the reused loaders read by glob (``load_rows``: the gold rows, and
    the held-out chunks of the drift report) must hold exactly the files the digest names (review
    F9)."""
    named = e34_inputs()
    out = []
    for folder in ("gold", "heldout"):
        prefix = f"{E34_RUNS}/{folder}/"
        want = sorted(f for f in named if f.startswith(prefix))
        d = root / E34_RUNS / folder
        got = sorted(prefix + p.name for p in d.glob("*.json")) if d.is_dir() else []
        if got != want:
            out.append(f"EXP-0034's {folder}/ folder holds other files than the registered ones "
                       f"(extra {sorted(set(got) - set(want))}, missing {sorted(set(want) - set(got))})")
    return out


def pin_problems(root: Path = ROOT, pinned: dict[str, str] | None = None) -> list[str]:
    out = []
    for rel, digest in (PINNED if pinned is None else pinned).items():
        p = root / rel
        if not p.is_file():
            out.append(f"{rel}: missing")
        elif sha256_file(p) != digest:
            out.append(f"{rel}: sha256 differs from the registered pin")
    if inputs_digest(root) != E34_INPUTS_SHA256:
        out.append("EXP-0034's run files differ from the registered digest (E34_INPUTS_SHA256)")
    out += e34_folder_problems(root)
    return out


def load_tasks() -> list[dict[str, Any]]:
    return cc.load_tasks(e34.TASKS["heldout"])


def packets(task: dict[str, Any], workspace: list[dict[str, Any]] | None) -> dict[str, dict[str, Any]]:
    """The two packets a task's arms render: the author's closure, and the sender-built one."""
    out = {"3": runs.packet_for(task, "3")}
    if workspace:
        out["3S"] = e34.packet_3s(task, workspace)
    return out


def materials(task: dict[str, Any], workspace: list[dict[str, Any]] | None) -> dict[str, str]:
    """Each arm's material for one task; 3S and 3SV are absent without an accepted workspace."""
    out: dict[str, str] = {}
    for arm, doc in packets(task, workspace).items():
        out[arm] = packet02.render_markdown(doc)
        out[arm + "V"] = render_values(doc)
    return out


def receiver_jobs(tasks: list[dict[str, Any]], model: str, senders: dict[str, Any],
                  repeats: int = REPEATS) -> list[dict[str, Any]]:
    """One receiver's jobs: task by task, repeat by repeat, arm by arm (3, 3V, 3S, 3SV)."""
    jobs = []
    for t in tasks:
        texts = materials(t, senders.get(t["id"]))
        for rep in range(repeats):
            for arm in ARMS:
                job = {"key": f"{t['id']}.{arm}.{LEVEL}.{e34.short(model)}.r{rep}", "task": t["id"], "arm": arm,
                       "level": LEVEL, "repeat": rep, "model": model, "label": e34.short(model),
                       "role": "receiver", "system": part1.SYSTEM[LEVEL]}
                if arm in texts:
                    job["prompt"] = e34.build_prompt(t, SLOT[arm], texts[arm])
                else:
                    job["missing"] = f"{t['id']}: no accepted arm-3S workspace"
                jobs.append(job)
    return jobs


def chunk_name(model: str) -> str:
    return f"heldout/{e34.short(model)}"


# ---- refusals ---------------------------------------------------------------------------------

def rev6_problems() -> list[str]:
    """A REV-0006 condition that occurs on EXP-0039's 62 packets (which include every packet here)."""
    from research.experiments.exp_0040_rev_repro import on_data
    counts = on_data()
    return [f"{k}: its condition occurs on {v} of EXP-0039's packets" for k, v in counts.items()
            if k != "packets" and v]


def measured_problems(tasks: list[dict[str, Any]], senders: dict[str, Any], root: Path = ROOT) -> list[str]:
    """Each task's markdown and values material against the sha256 that EXP-0040's committed
    measurement stored for the same packet (review F3), and that measurement's survival."""
    stored = {(r["task"], r["arm"]): r["renderings"]
              for r in json.loads((root / STORED).read_text(encoding="utf-8"))["rows"] if r["set"] == "v2"}
    out = []
    for t in tasks:
        for arm, doc in packets(t, senders.get(t["id"])).items():
            r = stored.get((t["id"], arm))
            if r is None:
                out.append(f"{t['id']} arm {arm}: not in EXP-0040's stored measurement")
                continue
            for name, text in (("md", packet02.render_markdown(doc)), ("values02", render_values(doc))):
                if sha16(text) != r[name]["sha256"]:
                    out.append(f"{t['id']} arm {arm}: the {name} material differs from EXP-0040's stored sha256")
            if not r["values02"]["survives"]:
                out.append(f"{t['id']} arm {arm}: EXP-0040 found a required value lost in values 0.2")
    return out


def _read_json(p: Path) -> Any:
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def out_problems(out: Path) -> list[str]:
    """What in the output folder forbids a run (review F1 and F5). A chunk this driver version
    wrote is allowed: it is reused, never run again."""
    found = []
    me = driver_sha256()
    chunks = []
    if (out / "heldout").is_dir():
        for p in sorted((out / "heldout").glob("*.json")):
            d = _read_json(p)
            if not isinstance(d, dict):
                found.append(f"{p.relative_to(out)}: unreadable")
                continue
            if d.get("driver_sha256") != me or d.get("experiment", EXPERIMENT) != EXPERIMENT:
                found.append(f"{p.relative_to(out)}: written by another driver version or experiment")
            chunks.append(d)
    sp = out / "spend.json"
    if sp.exists():
        data = _read_json(sp)
        if not isinstance(data, dict):
            found.append("spend.json: unreadable")
        else:
            if data.get("cap_usd") != COST_CAP_USD:
                found.append(f"spend.json: cap_usd {data.get('cap_usd')!r} is not {COST_CAP_USD}")
            written = sum(float(c.get("usd") or 0.0) for c in chunks)
            if float(data.get("total_usd") or 0.0) + 1e-9 < written:
                found.append(f"spend.json: total_usd {data.get('total_usd')!r} is less than the written chunks' "
                             f"USD {written:.6f}")
    elif chunks:
        found.append("spend.json is missing while chunks are written")
    return found


def problems(out: Path = OUT, pins: Callable[[], list[str]] = pin_problems) -> list[str]:
    """Every reason not to make a call. Empty when the run may start."""
    found = list(pins())
    found += e34.task_problems("heldout")
    if found:
        return found
    tasks = load_tasks()
    try:
        senders, _ = e34.load_material(E34_OUT, tasks)
    except (OSError, ValueError) as e:
        return [f"EXP-0034's sender workspaces: {type(e).__name__}: {e}"]
    found += measured_problems(tasks, senders)
    found += rev6_problems()
    found += out_problems(out)
    return found


# ---- the run ----------------------------------------------------------------------------------

def load_spend(out: Path) -> runs.Spend:
    p = out / "spend.json"
    total = json.loads(p.read_text(encoding="utf-8")).get("total_usd", 0.0) if p.exists() else 0.0
    return runs.Spend(COST_CAP_USD, total)


def run(out: Path = OUT, make_call: e34.MakeCall = e34.make_cli_call, log: Callable[[str], None] = print,
        version: Callable[[], str] = e34.cli_version, pins: Callable[[], list[str]] = pin_problems) -> dict[str, Any]:
    """Both receivers' chunks, haiku first. Refuses before any call while ``problems`` is non-empty."""
    found = problems(out, pins)
    if found:
        raise RuntimeError("no call is made: " + "; ".join(found))
    tasks = load_tasks()
    senders, _ = e34.load_material(E34_OUT, tasks)
    out.mkdir(parents=True, exist_ok=True)
    sp = out / "spend.json"
    if not sp.exists():
        e34._write_atomic(sp, json.dumps({"cap_usd": COST_CAP_USD, "phases": [], "total_usd": 0.0}, indent=1) + "\n")
    spend = load_spend(out)
    meta = {"experiment": EXPERIMENT, "driver_sha256": driver_sha256(), "cli_version": version()}
    summary: dict[str, Any] = {"chunks": []}
    start = spend.total
    for model in RECEIVERS:
        res = e34.run_chunk(chunk_name(model), receiver_jobs(tasks, model, senders), tasks, out, make_call,
                            spend, meta, log)
        summary["chunks"].append({"chunk": chunk_name(model), "rows": len(res["rows"]), "missing": len(res["missing"]),
                                  "skipped": len(res["skipped"]),
                                  "errors": sum(1 for r in res["rows"] if r.get("error"))})
    summary["usd"] = round(spend.total - start, 6)
    summary["total_usd"] = round(spend.total, 6)
    return summary


# ---- deterministic sizes ----------------------------------------------------------------------

def sizes() -> dict[str, Any]:
    """Prompt and material characters per arm over the held-out tasks; no call."""
    tasks = load_tasks()
    senders, _ = e34.load_material(E34_OUT, tasks)
    per: dict[str, dict[str, int]] = {a: {"material": 0, "prompt": 0, "tasks": 0} for a in ARMS}
    ratios: dict[str, list[float]] = {"3V": [], "3SV": []}
    for t in tasks:
        texts = materials(t, senders.get(t["id"]))
        plen = {a: len(e34.build_prompt(t, SLOT[a], texts[a])) for a in texts}
        for a in texts:
            per[a]["material"] += len(texts[a])
            per[a]["prompt"] += plen[a]
            per[a]["tasks"] += 1
        for v, c in CONTROL.items():
            if v in plen:
                ratios[v].append(plen[v] / plen[c])
    out = {"tasks": len(tasks), "arms": per}
    for v, c in CONTROL.items():
        rs = ratios[v]
        out[f"{v}_over_{c}"] = {"prompt_total": round(per[v]["prompt"] / per[c]["prompt"], 4),
                                "material_total": round(per[v]["material"] / per[c]["material"], 4),
                                "prompt_per_task_min": round(min(rs), 4), "prompt_per_task_max": round(max(rs), 4)}
    return out


# ---- the analysis (fixed by the pre-registration) ----------------------------------------------

def question(rows: list[dict[str, Any]], a: str, b: str, receiver: str,
             keep: dict[str, set[str]] | None) -> dict[str, Any]:
    """Arm ``a`` (values) against arm ``b`` (its markdown control) for one receiver."""
    c = an.compare(rows, a, b, receiver, keep)
    cond = an.success_conditions(c)
    ta = an._mean([r["input_tokens"] for r in an.called(rows, a, receiver)])
    tb = an._mean([r["input_tokens"] for r in an.called(rows, b, receiver)])
    ratio = ta / tb if tb and not an._nan(tb) else float("nan")
    cond["tokens"] = (not an._nan(ratio)) and at_least(TOKEN_RATIO, ratio)
    return {**c, "input_tokens_mean": {a: ta, b: tb}, "token_ratio": ratio, "conditions": cond,
            "yes": all(cond.values()), "decides": c["tasks"] >= an.MIN_TASKS}


def drift(rows: list[dict[str, Any]], old_rows: list[dict[str, Any]], arm: str, receiver: str,
          keep: dict[str, set[str]] | None) -> dict[str, Any]:
    """The concurrent control against EXP-0034's run of the same arm (reported, never deciding)."""
    old = [{**r, "arm": arm + "@34"} for r in old_rows if r["arm"] == arm]
    c = an.compare(rows + old, arm, arm + "@34", receiver, keep)
    return {"success_now": c["success_a"], "success_exp0034": c["success_b"], "pooled_diff": c["pooled_diff"],
            "tasks": c["tasks"]}


def chunks(out: Path, tasks: list[dict[str, Any]], senders: dict[str, Any]
           ) -> tuple[dict[str, dict[str, Any]], list[str]]:
    """The two chunk records by receiver, and why they cannot be analysed as registered (review F6):
    a missing chunk, a stray file in ``heldout/``, a chunk from another driver version or
    experiment, or a chunk whose jobs are not exactly the registered ones."""
    me, found, recs = driver_sha256(), [], {}
    names = {f"{e34.short(m)}.json" for m in RECEIVERS}
    if (out / "heldout").is_dir():
        stray = sorted(p.name for p in (out / "heldout").glob("*.json") if p.name not in names)
        if stray:
            found.append(f"stray files in heldout/: {stray}")
    for m in RECEIVERS:
        p = out / f"{chunk_name(m)}.json"
        d = _read_json(p) if p.is_file() else None
        if not isinstance(d, dict):
            found.append(f"no readable chunk {chunk_name(m)}")
            continue
        if d.get("driver_sha256") != me or d.get("experiment") != EXPERIMENT:
            found.append(f"{chunk_name(m)}: written by another driver version or experiment")
        keys = sorted(r.get("key", "") for part in ("rows", "missing", "skipped") for r in d.get(part) or [])
        if keys != sorted(j["key"] for j in receiver_jobs(tasks, m, senders)):
            found.append(f"{chunk_name(m)}: its jobs are not the registered ones")
        recs[m] = d
    return recs, found


def _other_model(r: dict[str, Any]) -> bool:
    return not r.get("error") and r.get("model_reported") != r.get("model")


def input_problems(tasks: list[dict[str, Any]], senders: dict[str, Any],
                   pins: Callable[[], list[str]] = pin_problems) -> list[str]:
    """The refusal checks on the inputs, rerun at analysis time (review F11)."""
    return list(pins()) + e34.task_problems("heldout") + measured_problems(tasks, senders) + rev6_problems()


def analyse(out: Path = OUT, pins: Callable[[], list[str]] = pin_problems) -> dict[str, Any]:
    from research.experiments.exp_0024_report import rescore, rescore_mismatches
    tasks = load_tasks()
    by_id = {t["id"]: t for t in tasks}
    senders, _ = e34.load_material(E34_OUT, tasks)
    keep, info = e34.gold_account(tasks, E34_OUT)
    if info["pending"]:
        raise RuntimeError("EXP-0034's gold account has pending checks")
    dropped: dict[str, set[str]] = {}
    for key in info["dropped"]:
        tid, cid = key.split(":", 1)
        dropped.setdefault(tid, set()).add(cid)
    recs, pending = chunks(out, tasks, senders)
    pending += [f"input check: {p}" for p in input_problems(tasks, senders, pins)]
    rows = [r for d in recs.values() for r in (d.get("rows") or []) + (d.get("missing") or [])]
    skipped = sum(len(d.get("skipped") or []) for d in recs.values())
    capped = [r.get("key") for r in rows if "cost_cap" in (r.get("attempts") or [])]
    if skipped or capped:
        pending.append(f"{skipped + len(capped)} jobs were stopped by the cost cap (before a call or a retry), "
                       f"so no question is decided")
    mismatches = rescore_mismatches(by_id, rows)
    if mismatches:
        pending.append(f"{len(mismatches)} stored rows differ from a fresh scoring of their text")
    rows = rescore(by_id, rows, dropped)
    other = [r["key"] for r in rows if _other_model(r)]
    if other:
        pending.append(f"{len(other)} rows' replies report another model than their job's; they are left out")
    rows = [{**r, "error": "model_mismatch"} if _other_model(r) else r for r in rows]
    old = rescore(by_id, e34.load_rows(E34_OUT, "heldout"), dropped)
    res: dict[str, Any] = {"final": not pending, "pending": pending, "rows": len(rows),
                           "model_mismatch": len(other), "cost_cap_stopped": skipped + len(capped),
                           "tasks": [t["id"] for t in tasks], "token_ratio_bar": TOKEN_RATIO}
    for model in RECEIVERS:
        name = e34.short(model)
        for v, c in CONTROL.items():
            res[f"{v}_vs_{c}_{name}"] = question(rows, v, c, model, keep)
            res[f"{v}_vs_{c}_{name}_paired"] = an.paired_only(rows, v, c, model, keep)
        for arm in ("3", "3S"):
            res[f"drift_{arm}_{name}"] = drift(rows, old, arm, model, keep)
    spend = _read_json(out / "spend.json")
    res["usd"] = spend.get("total_usd") if isinstance(spend, dict) else None
    return res


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("command", choices=["check", "sizes", "run", "analyse"])
    ap.add_argument("--json", type=Path)
    a = ap.parse_args(argv)
    if a.command == "check":
        found = problems()
        for line in found:
            print(line)
        print(f"{'FAIL' if found else 'ok'}: {len(found)} problems")
        return 1 if found else 0
    if a.command == "sizes":
        res = sizes()
    elif a.command == "run":
        res = run()
    else:
        res = analyse()
    text = json.dumps(res, indent=1, ensure_ascii=False, default=sorted)
    print(text)
    if a.json:
        a.json.parent.mkdir(parents=True, exist_ok=True)
        a.json.write_text(text + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
