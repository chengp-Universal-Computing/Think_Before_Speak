"""EXP-0024 analysis, part 2: the run files through the registered decision rules.

Part 1, ``research/experiments/exp_0024_analysis.py`` (registered by hash, ``34aebedc...``), holds
pre-registration section 8's rules as pure functions over result rows. It is imported, not changed.
This part reads what ``exp_0024_runs`` writes and feeds those functions. It was written in runner
session 33, before any held-out receiver, gold or elicitor call, and tested on the dev run and on
synthetic rows. The readings it fixes (EXP-0024, "The analysis assembly"):

1. **Gold check** (section 7, EXP-0013's rule). A required check of a held-out task is
   ``confirmed`` if the opus or the sonnet gold run (arm 2, G0) passes it, among runs without an
   error, and ``suspect`` otherwise, also when no gold run of its task is free of errors. Each
   suspect needs a verdict (``--keep T:k`` or ``--drop T:k``), given from ``worksheet``, which
   reads only ``gold.json``. Section 7 puts the gold check before the analysis, so until every
   suspect has a verdict ``heldout`` reports the gold check's account and nothing about the
   receivers. Scored checks are the confirmed ones and the kept ones.
2. **Dropped checks leave every score.** Every question and table reads the rows rescored
   without the dropped checks. A defined referent whose every required check was dropped leaves
   the referent outcomes (``referents_left_out``); a task with no scored check left leaves Q1 and
   Q2 (``tasks_without_scored_checks``), so part 1's ``min()`` never meets a NaN. With nothing
   dropped, rescoring must reproduce every stored row; a row that differs keeps the result open.
3. **Rows, errors and ``final``.** Rows with an error after the driver's one retry are left out
   and counted, receiver and elicitor rows alike (part 1's rule). Q2 compares arms 3 and 4 on the
   tasks where both have a G0 row without an error. ``final`` is true only for the held-out phase
   when nothing below is pending: a job the cost cap stopped, in any phase (section 7 makes no
   decision on an unfinished phase); a task without an arm-2 or an arm-3 G0 row, which Q1's
   per-task rule would skip; no task with both arms 3 and 4; a model elicitor with no row; no
   labels; a stored row that differs from its fresh scoring; Q4 method code that differs from the
   recorded versions (``CODE``).
4. **Q4's items.**
   - Linker v1: every entry (``linked``, ``ambiguous`` and ``unresolved``) of ``tbs.linker.link``
     on the message against the task's workspace, as arm 3L's packet gets them, at its own span.
   - det_v1 and det_v2: their ``dangling_reference`` items on the message alone.
   - The model elicitors: the ``dangling_reference`` issues of their row. A model's rates are over
     the tasks where it has a row without an error.
   - Elicitor items are placed with part 1's ``locate`` (the first exact occurrence). An item it
     cannot place is a false positive, as registered. How many of those a case- and
     space-insensitive search would find is reported, not used.
   - Gold: held-out, the referents ``exp_0024_runs.gold`` matches on the second labeller's labels;
     dev (no labeller), every author referent, reported apart.
5. **Reported, not decisive** (section 8, "every rate by arm, G and task"), from the rescored
   rows: per arm and level, and again per task, required passes, forbidden checks kept out,
   outcome shares, flag lines, TODO mentions, mean input, output and estimated read tokens,
   dollars and call seconds; per task at G0, required passes by arm; arm 3's carried share and
   each arm's passes on carried and on not-carried values; the digests and the skipped jobs.

    python3 -m research.experiments.exp_0024_report heldout [--keep H01:k3 ...] [--drop H02:k5 ...] [--out FILE]
    python3 -m research.experiments.exp_0024_report dev [--out FILE]
    python3 -m research.experiments.exp_0024_report worksheet    # each suspect check and its gold runs

No model calls happen in this module.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any, Callable, Iterable

from research.benchmarks import cross_context as cc
from research.benchmarks.work_order import check_artifact
from research.experiments import exp_0024 as driver1
from research.experiments import exp_0024_analysis as an
from research.experiments import exp_0024_runs as runs
from tbs import elicitation as det_v1
from tbs.candidates import elicitation_det_v2 as det_v2
from tbs.linker import link
from tbs.resolver import Unit

ROOT = Path(__file__).resolve().parents[2]
TASKS = {"dev": ROOT / "research/benchmarks/cross_context_v1/dev.json",
         "heldout": ROOT / "research/benchmarks/cross_context_v1/heldout.json"}
RUNS = ROOT / "research/experiments/EXP-0024/runs"
LABELS = ROOT / "research/experiments/EXP-0024/labels.json"
MODELS = tuple(label for label, _model in runs.ELICITOR_MODELS)
SURFACE = {"det_v1": det_v1, "det_v2": det_v2}
#: The Q4 methods that run at analysis time, as recorded: linker v1 at its freeze (EXP-0024),
#: det_v1 and det_v2 as in EXP-0007 and EXP-0026.
CODE = {"tbs/linker.py": "6a908ca13fc337e4448c5e0b51a0739fad0f68fd6038994aef4fd9e66e4e7f2d",
        "tbs/elicitation.py": "25a68ff2f32702f799deac57b05b02f4a978c40321685de095bd5a6246d29a85",
        "tbs/candidates/elicitation_det_v2.py": "8c542b06854cbb4eb067d211457f08778bbe8c728ab21bbdae083a4251b64bfc"}


def code_changes() -> list[str]:
    return [p for p, h in CODE.items() if hashlib.sha256((ROOT / p).read_bytes()).hexdigest() != h]


# ---- the gold check (section 7) -----------------------------------------------------------------

def gold_status(tasks: list[dict[str, Any]], gold_rows: list[dict[str, Any]]) -> dict[str, str]:
    """``task:check`` -> ``confirmed`` or ``suspect`` for every required check (reading 1)."""
    passed = {f"{t['id']}:{c['id']}": False for t in tasks for c in t["checks"] if c["kind"] == "required"}
    for r in gold_rows:
        if r.get("error"):
            continue
        for c in r["checks"]:
            key = f"{r['task']}:{c['id']}"
            if key in passed and c["passed"]:
                passed[key] = True
    return {k: "confirmed" if v else "suspect" for k, v in passed.items()}


def gold_check(tasks: list[dict[str, Any]], gold_rows: list[dict[str, Any]], keep: Iterable[str] = (),
               drop: Iterable[str] = ()) -> tuple[dict[str, set[str]], dict[str, Any]]:
    """The scored checks per task (confirmed plus kept) and the gold check's account. A verdict
    must name a suspect check, once."""
    status = gold_status(tasks, gold_rows)
    suspect = sorted(k for k, s in status.items() if s == "suspect")
    keep, drop = set(keep), set(drop)
    both, stray = sorted(keep & drop), sorted((keep | drop) - set(suspect))
    if both or stray:
        raise ValueError(f"a verdict must name a suspect check once: kept and dropped {both}, not suspect {stray}")
    scored: dict[str, set[str]] = {t["id"]: set() for t in tasks}
    for k, s in status.items():
        if s == "confirmed" or k in keep:
            tid, cid = k.split(":", 1)
            scored[tid].add(cid)
    info = {"required": len(status), "confirmed": len(status) - len(suspect), "suspect": suspect,
            "kept": sorted(keep), "dropped": sorted(drop),
            "pending": [k for k in suspect if k not in keep and k not in drop],
            "gold_rows": len(gold_rows), "gold_errors": sum(1 for r in gold_rows if r.get("error")),
            "gold_rows_by_label": dict(sorted(Counter(str(r.get("label")) for r in gold_rows).items()))}
    return scored, info


def worksheet(tasks: list[dict[str, Any]], gold_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Each suspect check with its patterns and each gold run's result on it, for the verdicts.
    The artifacts themselves are the rows' ``text`` in ``gold.json``, under the keys listed."""
    by_id = {t["id"]: t for t in tasks}
    out = []
    for key, s in gold_status(tasks, gold_rows).items():
        if s != "suspect":
            continue
        tid, cid = key.split(":", 1)
        check = next(c for c in by_id[tid]["checks"] if c["id"] == cid)
        seen = []
        for r in gold_rows:
            if r["task"] != tid:
                continue
            res = {c["id"]: c for c in check_artifact(by_id[tid], r.get("text") or "")}[cid]
            seen.append({"key": r.get("key"), "label": r.get("label"), "error": r.get("error"),
                         "passed": res["passed"], "match": res["match"]})
        out.append({"check": key, "item": check.get("item"), "tags": check.get("tags", []),
                    "referent": check.get("referent"), "any_of": check["any_of"], "runs": seen})
    return out


# ---- rescoring (reading 2) ------------------------------------------------------------------------

def lost_referents(task: dict[str, Any], dropped: set[str]) -> set[str]:
    """Defined referents whose every required check is dropped."""
    before = {c.get("referent") for c in task["checks"] if c["kind"] == "required"}
    after = {c.get("referent") for c in task["checks"] if c["kind"] == "required" and c["id"] not in dropped}
    return {r["id"] for r in task["referents"] if r["defined"] and r["id"] in before - after}


def without(task: dict[str, Any], dropped: set[str]) -> dict[str, Any]:
    """The task without its dropped checks (unchanged when nothing is dropped). A defined referent
    left with no required check has nothing to be correct against, so it leaves the referent
    outcomes too."""
    if not dropped:
        return task
    lost = lost_referents(task, dropped)
    return {**task, "checks": [c for c in task["checks"] if c["id"] not in dropped],
            "referents": [r for r in task["referents"] if r["id"] not in lost]}


def rescore(by_id: dict[str, dict[str, Any]], rows: list[dict[str, Any]],
            dropped: dict[str, set[str]]) -> list[dict[str, Any]]:
    return [runs.score(without(by_id[r["task"]], dropped.get(r["task"], set())), r) for r in rows]


def rescore_mismatches(by_id: dict[str, dict[str, Any]], rows: list[dict[str, Any]]) -> list[str]:
    """Rows whose stored checks or referent outcomes differ from a fresh scoring of their text."""
    out = []
    for r in rows:
        s = runs.score(by_id[r["task"]], r)
        if s["checks"] != r["checks"] or s["referents"] != r["referents"]:
            out.append(r.get("key", f"{r['task']}.{r['arm']}.{r['level']}.r{r['repeat']}"))
    return out


# ---- reported, not decisive (reading 5) -------------------------------------------------------

def _mean(xs: list[float]) -> float | None:
    return round(sum(xs) / len(xs), 1) if xs else None


def required_counts(rows: list[dict[str, Any]], keep: dict[str, set[str]] | None) -> list[int]:
    res = [p for r in rows for p in an.required_results(r, keep)]
    return [sum(res), len(res)]


def by_arm_level(rows: list[dict[str, Any]], keep: dict[str, set[str]] | None) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for arm in driver1.ARMS:
        for level in driver1.LEVELS:
            rs = [r for r in rows if r["arm"] == arm and r["level"] == level]
            if not rs:
                continue
            ok = [r for r in rs if not r.get("error")]
            forbidden = [c["passed"] for r in ok for c in r["checks"] if c["kind"] == "forbidden"]
            out[f"{arm} {level}"] = {
                "runs": len(rs), "errors": len(rs) - len(ok),
                "required_passed": required_counts(ok, keep),
                "forbidden_kept_out": [sum(forbidden), len(forbidden)],
                "defined": an.outcome_shares(ok, True), "gaps": an.outcome_shares(ok, False),
                "flag_lines": sum(r.get("flag_lines", 0) for r in ok),
                "todo_mentions": sum(r.get("todo_mentions", 0) for r in ok),
                "input_tokens_mean": _mean([r.get("input_tokens", 0) for r in ok]),
                "output_tokens_mean": _mean([r.get("output_tokens", 0) for r in ok]),
                "est_tokens_read_mean": _mean([r.get("est_tokens_read", 0) for r in ok]),
                "usd": round(sum(float(r.get("cost_usd") or 0.0) for r in rs), 6),
                "seconds_mean": _mean([r.get("seconds", 0.0) for r in ok]),
            }
    return out


def per_task_g0(rows: list[dict[str, Any]], keep: dict[str, set[str]] | None) -> dict[str, Any]:
    out: dict[str, dict[str, list[int]]] = {}
    for r in rows:
        if r.get("error") or r["level"] != "G0":
            continue
        cell = out.setdefault(r["task"], {}).setdefault(r["arm"], [0, 0])
        res = an.required_results(r, keep)
        cell[0] += sum(res)
        cell[1] += len(res)
    return {t: dict(sorted(v.items())) for t, v in sorted(out.items())}


def carried_split(tasks: list[dict[str, Any]], rows: list[dict[str, Any]],
                  keep: dict[str, set[str]] | None) -> dict[str, Any]:
    """Section 8, Q1's extra reports: the scored required values arm 3's rendering carries, and each
    arm's passes (G0) on carried and on not-carried values."""
    carried = {t["id"]: set(runs.carried(t, runs.material(t, "3"))) for t in tasks}

    def counts(task_id: str) -> set[str]:
        task = next(t for t in tasks if t["id"] == task_id)
        req = {c["id"] for c in task["checks"] if c["kind"] == "required"}
        return req if keep is None else req & keep.get(task_id, set())

    scored = {t["id"]: counts(t["id"]) for t in tasks}
    arms: dict[str, dict[str, list[int]]] = {}
    for r in rows:
        if r.get("error") or r["level"] != "G0":
            continue
        acc = arms.setdefault(r["arm"], {"carried": [0, 0], "not_carried": [0, 0]})
        for c in r["checks"]:
            if c["kind"] != "required" or c["id"] not in scored[r["task"]]:
                continue
            side = acc["carried" if c["id"] in carried[r["task"]] else "not_carried"]
            side[0] += bool(c["passed"])
            side[1] += 1
    return {"arm3_carries": [sum(len(scored[t] & carried[t]) for t in scored), sum(len(s) for s in scored.values())],
            "not_carried": {t: sorted(scored[t] - carried[t]) for t in sorted(scored)},
            "passed_G0": dict(sorted(arms.items()))}


def digest_summary(digests: dict[str, Any] | None) -> dict[str, Any]:
    if not digests:
        return {}
    return {tid: {"budget": d["budget"], "accepted": d["accepted"], "attempts": d["attempts"],
                  "words": len(d["text"].split())} for tid, d in sorted(digests.get("tasks", {}).items())}


# ---- Q4: the sender-side measure (reading 4) ------------------------------------------------------

def linker_entries(task: dict[str, Any]) -> list[dict[str, Any]]:
    """Linker v1's entries on the message, as ``packet02.compile_message`` gets them for arm 3L."""
    unit = Unit(task["workspace"])
    return [{"kind": e.kind, "text": e.text, "span": [e.start, e.end], "candidates": [c[1] for c in e.candidates]}
            for e in link(task["message"], [unit.concepts[k] for k in unit.keys()])]


def surface_items(task: dict[str, Any], which: str) -> list[str]:
    """The ``dangling_reference`` spans of det_v1 or det_v2 on the message alone."""
    return [a.span for a in SURFACE[which].elicit(task["message"]).ambiguities if a.kind == "dangling_reference"]


def _squash(s: str) -> str:
    return " ".join(s.lower().split())


def place(message: str, texts: list[str]) -> tuple[list[tuple[int, int] | None], int]:
    """Part 1's placement, and how many unplaced items a case- and space-insensitive search finds."""
    spans = [an.locate(message, s) for s in texts]
    loose = sum(1 for s, sp in zip(texts, spans) if sp is None and _squash(s) and _squash(s) in _squash(message))
    return spans, loose


def gold_from_labels(task: dict[str, Any], labels: dict[str, list[dict[str, Any]]]) -> tuple[list, dict[str, Any]]:
    return runs.gold(task, labels.get(task["id"], []))


def gold_from_authors(task: dict[str, Any]) -> tuple[list, dict[str, Any]]:
    """Dev only: every author referent (no second labeller saw the dev tasks)."""
    out = []
    for r in task["referents"]:
        span = an.locate(task["message"], r["mention"])
        if span is not None:
            out.append({"id": r["id"], "span": list(span), "defined": r["defined"], "concept": r.get("concept")})
    return out, {"task": task["id"], "referents": len(task["referents"]), "matched": len(out),
                 "source": "author referents"}


def q4(tasks: list[dict[str, Any]], golds: dict[str, list[dict[str, Any]]], elicit_rows: list[dict[str, Any]],
       surface: dict[str, Callable[[dict[str, Any]], list[str]]] | None = None) -> dict[str, Any]:
    """Section 8, Q4. ``surface`` maps det_v1 and det_v2 to their item function (tests pass
    fakes); by default ``surface_items``."""
    surface = surface or {m: (lambda t, m=m: surface_items(t, m)) for m in SURFACE}
    by_key = {(r["task"], r["label"]): r for r in elicit_rows}
    methods = ("linker", *surface, *MODELS)
    parts: dict[str, list[dict[str, Any]]] = {m: [] for m in methods}
    unplaced, loose = Counter(), Counter()
    left_out: dict[str, list[str]] = {m: [] for m in MODELS}
    detail: Counter = Counter()
    per_task: dict[str, dict[str, Any]] = {}
    for t in tasks:
        gold = golds[t["id"]]
        spans = [tuple(g["span"]) for g in gold]
        entries = linker_entries(t)
        found = {"linker": an.detection([tuple(e["span"]) for e in entries], spans)}
        detail.update(an.linker_detail(entries, gold))
        texts = {m: fn(t) for m, fn in surface.items()}
        for m in MODELS:
            row = by_key.get((t["id"], m))
            if row is None or row.get("error"):
                left_out[m].append(t["id"])
                continue
            texts[m] = [i["span"] for i in row.get("issues") or [] if i.get("kind") == "dangling_reference"]
        for m, items in texts.items():
            placed, n_loose = place(t["message"], items)
            found[m] = an.detection(placed, spans)
            unplaced[m] += sum(s is None for s in placed)
            loose[m] += n_loose
        for m, d in found.items():
            parts[m].append(d)
        per_task[t["id"]] = found
    rates = {m: an.rates(parts[m]) for m in methods}
    models = [rates[m] for m in MODELS if parts[m]]
    return {"rates": rates, "decision": an.q4_decision(rates["linker"], rates["det_v2"], models),
            "linker_detail": {k: detail.get(k, 0) for k in ("defined", "linked_correct", "gaps", "gaps_flagged",
                                                              "wrong_links", "extra_links")},
            "unplaced_items": {m: unplaced.get(m, 0) for m in methods if m != "linker"},
            "unplaced_but_found_loosely": {m: loose.get(m, 0) for m in methods if m != "linker"},
            "model_rows_left_out": left_out, "per_task": per_task}


# ---- the whole analysis ---------------------------------------------------------------------------

def analyse(phase: str, tasks: list[dict[str, Any]], rows: list[dict[str, Any]], *,
            gold_rows: list[dict[str, Any]] | None = None, gold_skipped: list[dict[str, Any]] | None = None,
            labels: dict[str, list[dict[str, Any]]] | None = None, elicit_rows: list[dict[str, Any]] | None = None,
            keep: Iterable[str] = (), drop: Iterable[str] = (), skipped: list[dict[str, Any]] | None = None,
            digests: dict[str, Any] | None = None,
            surface: dict[str, Callable[[dict[str, Any]], list[str]]] | None = None) -> dict[str, Any]:
    """Section 8 on one phase's receiver rows (readings 1 to 5 of the module docstring). For the
    held-out phase nothing about the receivers is reported until the gold check has run and every
    suspect has a verdict."""
    if phase not in TASKS:
        raise ValueError(f"unknown phase {phase!r}")
    by_id = {t["id"]: t for t in tasks}
    unknown = sorted({r["task"] for r in rows} - set(by_id))
    if unknown:
        raise ValueError(f"rows for tasks not in the task file: {unknown}")
    head = {"phase": phase, "tasks": list(by_id), "rows": len(rows),
            "row_errors": sum(1 for r in rows if r.get("error")),
            "skipped": [{"key": s.get("key"), "error": s.get("error")} for s in skipped or []]}
    pending: list[str] = []
    stopped = [s for s in (skipped or []) + (gold_skipped or []) if s.get("error") != "missing_material"]
    stopped += [r for r in elicit_rows or [] if r.get("error") == "cost_cap"]
    if stopped:
        pending.append(f"{len(stopped)} jobs did not run (cost cap), so a phase did not finish and no "
                       "decision is made on it (section 7)")
    scored: dict[str, set[str]] | None = None
    if phase == "dev":
        if keep or drop:
            raise ValueError("the dev phase has no gold check, so it takes no verdicts")
        gold_info: dict[str, Any] = {"run": False, "why": "dev tasks have no gold check (section 7)"}
        pending.append("dev results are reported apart and never decide anything")
    elif gold_rows is None:
        return {**head, "final": False, "gold_check": {"run": False},
                "pending": pending + ["the gold check has not run (run --phase gold); nothing about the "
                                      "receivers is reported before its verdicts (section 7)"]}
    else:
        scored, gold_info = gold_check(tasks, gold_rows, keep, drop)
        gold_info["run"] = True
        if gold_info["pending"]:
            return {**head, "final": False, "gold_check": gold_info,
                    "pending": pending + [f"{len(gold_info['pending'])} suspect checks need a verdict (see "
                                          "worksheet); nothing about the receivers is reported before then"]}
    dropped: dict[str, set[str]] = {}
    for key in gold_info.get("dropped", []):
        tid, cid = key.split(":", 1)
        dropped.setdefault(tid, set()).add(cid)
    mismatches = rescore_mismatches(by_id, rows)
    if mismatches:
        pending.append(f"{len(mismatches)} stored rows differ from a fresh scoring of their text")
    srows = rescore(by_id, rows, dropped)          # the stored rows, when nothing is dropped
    left_out = sorted(f"{tid}:{rid}" for tid, ids in dropped.items() for rid in lost_referents(by_id[tid], ids))
    no_checks = sorted(t for t in by_id if scored is not None and not scored[t])
    decide = [r for r in srows if r["task"] not in no_checks]

    q1_out = an.q1(decide, scored)
    q1_out["nan_tasks"] = sorted(t for t, d in q1_out["per_task_diff"].items() if d != d)
    q1_missing = sorted(t for t in by_id if t not in no_checks and t not in q1_out["per_task_diff"])
    if q1_missing or q1_out["nan_tasks"]:
        pending.append(f"Q1's per-task rule cannot be applied to {q1_missing + q1_out['nan_tasks']}: no arm-2 or "
                       "arm-3 G0 row without an error")

    def g0(arm: str) -> set[str]:
        return {r["task"] for r in decide if r["arm"] == arm and r["level"] == "G0" and not r.get("error")}

    paired = g0("3") & g0("4")
    q2_out = {**an.q2([r for r in decide if r["arm"] not in ("3", "4") or r["task"] in paired], scored),
              "paired_tasks": sorted(paired), "tasks_not_paired": sorted(set(by_id) - paired - set(no_checks))}
    if not paired:
        pending.append("Q2 has no task with both arm 3 and arm 4")

    golds: dict[str, list[dict[str, Any]]] = {}
    gold_q4 = []
    for t in tasks:
        g, info = gold_from_labels(t, labels or {}) if phase == "heldout" else gold_from_authors(t)
        golds[t["id"]] = g
        gold_q4.append(info)
    if phase == "heldout" and not labels:
        pending.append("no labels, so Q4 has no gold")
    q4_out = q4(tasks, golds, elicit_rows or [], surface)
    for m in MODELS:
        if len(q4_out["model_rows_left_out"][m]) == len(tasks):
            pending.append(f"the model elicitor {m} has no row without an error")
    changed = code_changes()
    if changed:
        pending.append(f"Q4 method code differs from the recorded versions: {changed}")

    return {
        **head, "final": phase == "heldout" and not pending, "pending": pending, "gold_check": gold_info,
        "rescore_mismatches": mismatches, "referents_left_out": left_out,
        "tasks_without_scored_checks": no_checks, "code_changed": changed,
        "q1": q1_out, "q2": q2_out, "q3": an.q3(srows), "q4_gold": gold_q4, "q4": q4_out,
        "reported": {"by_arm_level": by_arm_level(srows, scored), "per_task_G0": per_task_g0(srows, scored),
                     "by_task": {t: by_arm_level([r for r in srows if r["task"] == t], scored) for t in by_id},
                     "carried": carried_split(tasks, srows, scored), "digests": digest_summary(digests),
                     "usd": round(sum(float(r.get("cost_usd") or 0.0) for r in rows), 6)},
    }


def _read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("phase", choices=("heldout", "dev", "worksheet"))
    ap.add_argument("--keep", nargs="*", default=[], help="suspect checks the review kept (task:check)")
    ap.add_argument("--drop", nargs="*", default=[], help="suspect checks the review dropped (task:check)")
    ap.add_argument("--runs", default=str(RUNS), help="the run folder (default %(default)s)")
    ap.add_argument("--out", default="", help="also write the result to this file")
    a = ap.parse_args(argv)
    run_dir = Path(a.runs)
    phase = "heldout" if a.phase == "worksheet" else a.phase
    tasks = cc.load_tasks(TASKS[phase])
    gold = _read(run_dir / "gold.json") if phase == "heldout" else None
    if a.phase == "worksheet":
        if gold is None:
            print(f"no {run_dir / 'gold.json'}: the gold phase has not run")
            return 1
        print(json.dumps(worksheet(tasks, gold["rows"]), indent=1, ensure_ascii=False))
        return 0
    data = _read(run_dir / f"{phase}.json")
    if data is None:
        print(f"no {run_dir / f'{phase}.json'}: the {phase} phase has not run")
        return 1
    elicit = _read(run_dir / f"elicit_{TASKS[phase].stem}.json")
    labels = _read(LABELS)
    res = analyse(phase, tasks, data["rows"], gold_rows=gold["rows"] if gold else None,
                  gold_skipped=gold.get("skipped") if gold else None,
                  labels=labels["labels"] if labels and phase == "heldout" else None,
                  elicit_rows=elicit["rows"] if elicit else None, keep=a.keep, drop=a.drop,
                  skipped=data.get("skipped"), digests=_read(run_dir / f"digests_{phase}.json"))
    text = json.dumps(res, indent=1, ensure_ascii=False) + "\n"
    if a.out:
        Path(a.out).write_text(text, encoding="utf-8")
    print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
