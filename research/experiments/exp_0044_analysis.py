"""EXP-0044 analysis: Q9, Q9L, Q9c, Q1r, Q1s, Q5r, Q5v2, Q6r and Q6v2 (analysis plan §6, as amended).

Written by runner session 58 on 2026-11-04, before any EXP-0044 model call and before any v3
task's text was read. Pure functions over result rows and per-task packet counts, tested on
synthetic rows. EXP-0034's registered analysis (``exp_0034_analysis``, frozen) is reused by
import: rows, scoring with missing material as every counted required check failed (its P4),
``compare``, ``success_conditions``, ``paired_only`` and ``break_even``. Row format and the
meaning of ``keep`` are that module's.

What this module adds (Amendment 2):

- **Constants (P19):** ``MIN_TASKS`` 7 (a verdict decides when ``compare(...)['tasks'] >= 7`` for
  its two arms), the bootstrap seed 44, and the size bound 1.25 (Amendment 4, quoting EXP-0045 §1).
- **Q9 (P1, P3, P13), arm 3S2 against arm 3S; Q9L, arm 3L2 against arm 3L, reported.** Linker v2
  is better only if all four hold:
  1. ``not at_least(success_b, success_a)``: arm a's pooled success exceeds arm b's by more than
     ``EPS`` (P13);
  2. on no task is arm a's success more than 0.20 below arm b's;
  3. the size bound: arm a's pooled rendered characters are at most 1.25 times arm b's, summed
     over the tasks where both arms have a packet (3S and 3S2 share the sender, so a task with
     no accepted sender workspace has neither packet);
  4. on the packets (P1): the forbidden checks whose ``any_of`` patterns match the packet
     (``work_order.first_match``, the matching ``exp_0024_runs.carried`` uses for required
     checks), pooled over the same tasks, are no more for arm a than for arm b.
  Reported beside it, not deciding: haiku's artifact count of forbidden values kept out, over the
  (task, repeat) pairs where both arms have a called row with no error, every forbidden check
  counted (P2); the forbidden checks failed on rows where a required check of the same item passed
  (P18); the tasks whose two packets are byte-identical, and conditions 1 and 2 on the others (P13).
- **Q1r and Q1s:** ``exp_0034_analysis.q1`` with ``decides`` at 7 tasks.
- **Q5r and Q5v2, Q6r and Q6v2 (P15):** EXP-0034's Q5 and Q6 with the 3S arm as a parameter:
  3S for the replication, 3S2 for the new test. The formulas are ``exp_0034_analysis.q5`` and
  ``q6``'s, unchanged; the tests check that with arm 3S they give the same values.
- **Q9c (reported):** per arm, the carried and not-carried split of the receiver's passes.
- **Completeness (P16):** ``missing_jobs`` lists the (arm, task, repeat) jobs that have no row; a
  question is decided only when its arms' rows are complete (and the gold verdicts exist, which
  the assembly checks).

Version 2 (session 58, before registration and before any EXP-0044 model call) fixes the analysis
review's findings A1 to A4, A6 to A8, A11 and A12 (``research/experiments/EXP-0044/analysis_review.md``).
Main points:
- the report gives nothing but problems until both gold runs exist, since every required check
  would otherwise be listed as suspect (A8);
- the arms come from the record's no-v2 note, not a flag (A1);
- the material is rebuilt against linker v2's file hashes, not the pool's later steps (A2).
A5 (conditions 3 and 4 have no minimum number of packet tasks; the 7-task rule counts tasks with
missing material, as P19 words it), A9 and A10 are stated in the record, not changed.
"""

from __future__ import annotations

from typing import Any, Iterable

from research.benchmarks.work_order import first_match
from research.experiments import exp_0034_analysis as an
from research.experiments.exp_0024_analysis import EPS, at_least

MIN_TASKS = 7                 # P19 (7 of 8 tasks; EXP-0034's P25 asked for 10 of 12)
BOOTSTRAP = (10_000, 44)      # plan §6 and §11: seed 44
SIZE_BOUND = 1.25             # Amendment 4, quoting EXP-0045 §1
TASK_MARGIN = an.TASK_MARGIN  # -0.20
M_STATED = an.M_STATED        # 10
MISSING = an.MISSING
QUESTION_ARMS = {"Q9": ("3S2", "3S"), "Q9L": ("3L2", "3L"), "Q1r": ("3", "2"), "Q1s": ("3", "2"),
                 "Q5r": ("3S", "2"), "Q5v2": ("3S2", "2"), "Q6r": ("3S", "5"), "Q6v2": ("3S2", "5")}
CARRIED_ARMS = ("3", "3L", "3L2", "3S", "3S2")      # Q9c


def _nan(*xs: float) -> bool:
    return an._nan(*xs)


def decides(c: dict[str, Any]) -> bool:
    return c["tasks"] >= MIN_TASKS


def missing_jobs(rows: Iterable[dict[str, Any]], arms: Iterable[str], receiver: str, tasks: Iterable[str],
                 repeats: int = 2) -> list[str]:
    """P16: the jobs of these arms, receiver, tasks and repeats that have no row (a missing-material
    row or an error row counts as present; a job the cost cap skipped has none)."""
    have = {(r["arm"], r["task"], r.get("repeat", 0)) for r in rows
            if r.get("model") == receiver and r.get("level", "G0") == "G0"}
    return [f"{a} {t} r{k}" for a in arms for t in sorted(tasks) for k in range(repeats) if (a, t, k) not in have]


# ---- packets (Q9's conditions 3 and 4, P13, Q9c) -----------------------------------------------

def packet_counts(task: dict[str, Any], text: str) -> dict[str, int]:
    """One packet's rendered characters (code points), the forbidden checks its text matches and
    the required checks it carries, with ``first_match`` on each check's ``any_of``. The carried
    count is over every required check, dropped ones included; Q9c's ``carried_split`` counts the
    kept ones only (review A12)."""
    return {"chars": len(text),
            "forbidden": sum(1 for c in task["checks"] if c["kind"] == "forbidden" and first_match(c["any_of"], text)),
            "carried_all_required": sum(1 for c in task["checks"]
                                        if c["kind"] == "required" and first_match(c["any_of"], text))}


def _both(packets: dict[str, dict[str, Any]], a: str, b: str) -> list[str]:
    return sorted(t for t, p in packets.items() if p.get(a) is not None and p.get(b) is not None)


def size_condition(packets: dict[str, dict[str, Any]], a: str, b: str) -> dict[str, Any]:
    """Condition 3: sum of arm a's characters <= 1.25 x arm b's, over the tasks with both packets.
    ``packets[task][arm]`` is ``packet_counts``'s dict, or None when the arm has no packet."""
    tasks = _both(packets, a, b)
    sa = sum(packets[t][a]["chars"] for t in tasks)
    sb = sum(packets[t][b]["chars"] for t in tasks)
    return {"tasks": tasks, "chars_a": sa, "chars_b": sb, "ratio": sa / sb if sb else float("nan"),
            "bound": SIZE_BOUND, "holds": bool(tasks) and sb > 0 and at_least(SIZE_BOUND * sb, sa)}


def forbidden_condition(packets: dict[str, dict[str, Any]], a: str, b: str) -> dict[str, Any]:
    """Condition 4 (P1): the pooled forbidden matches of arm a's packets are no more than arm b's."""
    tasks = _both(packets, a, b)
    fa = sum(packets[t][a]["forbidden"] for t in tasks)
    fb = sum(packets[t][b]["forbidden"] for t in tasks)
    return {"tasks": tasks, "forbidden_a": fa, "forbidden_b": fb, "holds": bool(tasks) and at_least(fb, fa)}


def identical_tasks(texts: dict[str, dict[str, str | None]], a: str, b: str) -> list[str]:
    """P13: the tasks whose two packets are byte-identical."""
    return sorted(t for t, m in texts.items() if m.get(a) is not None and m.get(a) == m.get(b))


def packetless_tasks(texts: dict[str, dict[str, str | None]], a: str, b: str) -> list[str]:
    """The tasks where either arm has no packet (for 3S and 3S2: no accepted sender workspace).
    They are neither identical nor differing (review A4)."""
    return sorted(t for t, m in texts.items() if m.get(a) is None or m.get(b) is None)


# ---- artifacts (P2, P18) -------------------------------------------------------------------------

def artifact_forbidden(rows: list[dict[str, Any]], a: str, b: str, receiver: str) -> dict[str, Any]:
    """P2 (reported): forbidden checks kept out (passed) by each arm's artifacts, over the (task,
    repeat) pairs where both arms have a called row with no error; every forbidden check counts."""
    ca = {(r["task"], r.get("repeat", 0)): r for r in an.called(rows, a, receiver)}
    cb = {(r["task"], r.get("repeat", 0)): r for r in an.called(rows, b, receiver)}
    pairs = sorted(set(ca) & set(cb))

    def kept(r: dict[str, Any]) -> tuple[int, int]:
        fs = [c for c in r.get("checks") or [] if c.get("kind") == "forbidden"]
        return sum(1 for c in fs if c.get("passed")), len(fs)

    ka = [kept(ca[p]) for p in pairs]
    kb = [kept(cb[p]) for p in pairs]
    return {"pairs": len(pairs), "kept_a": [sum(x for x, _ in ka), sum(n for _, n in ka)],
            "kept_b": [sum(x for x, _ in kb), sum(n for _, n in kb)]}


def forbidden_failed_with_item_passed(rows: list[dict[str, Any]], arm: str, receiver: str,
                                      tasks: list[dict[str, Any]]) -> dict[str, int]:
    """P18 (reported): over called rows of this arm, the forbidden checks failed, and those failed
    on a row where a required check of the same item passed."""
    item = {(t["id"], c["id"]): c.get("item") for t in tasks for c in t["checks"]}
    failed = with_item = 0
    for r in an.called(rows, arm, receiver):
        passed_items = {item.get((r["task"], c["id"])) for c in r.get("checks") or []
                        if c.get("kind") == "required" and c.get("passed")}
        for c in r.get("checks") or []:
            if c.get("kind") == "forbidden" and not c.get("passed"):
                failed += 1
                it = item.get((r["task"], c["id"]))
                with_item += it is not None and it in passed_items
    return {"forbidden_failed": failed, "with_required_of_item_passed": with_item}


# ---- the questions ------------------------------------------------------------------------------

def q9(rows: list[dict[str, Any]], receiver: str, packets: dict[str, dict[str, Any]],
       keep: dict[str, set[str]] | None, a: str = "3S2", b: str = "3S",
       identical: Iterable[str] = (), tasks: list[dict[str, Any]] | None = None,
       packetless: Iterable[str] = ()) -> dict[str, Any]:
    """Q9 (a=3S2, b=3S) or Q9L (a=3L2, b=3L): the four conditions; ``better`` only if all hold.
    ``on_differing_tasks`` leaves out the identical tasks and those without both packets (P13)."""
    c = an.compare(rows, a, b, receiver, keep)
    per = list(c["per_task_diff"].values())
    size, forb = size_condition(packets, a, b), forbidden_condition(packets, a, b)
    cond = {"1_pooled_greater": (not _nan(c["success_a"], c["success_b"]))
            and not at_least(c["success_b"], c["success_a"]),
            "2_no_task_below_0_20": bool(per) and at_least(min(per), TASK_MARGIN),
            "3_size_bound": size["holds"], "4_forbidden_in_packets": forb["holds"]}
    ident = sorted(set(identical))
    nopk = sorted(set(packetless))
    differ = an.compare(rows, a, b, receiver, keep, exclude=sorted(set(ident) | set(nopk)))
    per_d = list(differ["per_task_diff"].values())
    out = {**c, "conditions": cond, "better": all(cond.values()), "failing": [k for k, v in cond.items() if not v],
           "decides": decides(c), "size": size, "forbidden_packets": forb,
           "artifact_forbidden": artifact_forbidden(rows, a, b, receiver),
           "identical_tasks": ident, "packetless_tasks": nopk,
           "on_differing_tasks": {"tasks": differ["tasks"], "pooled_diff": differ["pooled_diff"],
                                  "1_pooled_greater": (not _nan(differ["success_a"], differ["success_b"]))
                                  and not at_least(differ["success_b"], differ["success_a"]),
                                  "2_no_task_below_0_20": bool(per_d) and at_least(min(per_d), TASK_MARGIN)},
           "bootstrap_95": bootstrap_diff(rows, a, b, receiver, keep)}
    if tasks is not None:
        out["forbidden_with_item_passed"] = {arm: forbidden_failed_with_item_passed(rows, arm, receiver, tasks)
                                             for arm in (a, b)}
    return out


def q1(rows: list[dict[str, Any]], receiver: str, keep: dict[str, set[str]] | None = None) -> dict[str, Any]:
    """Q1r (haiku) and Q1s (sonnet): EXP-0034's Q1, deciding at 7 tasks."""
    res = an.q1(rows, receiver, keep)
    return {**res, "decides": decides(res)}


def q5(rows: list[dict[str, Any]], receiver: str, arm: str, sender_tokens: float, sender_usd: float,
       keep: dict[str, set[str]] | None = None, m: int = M_STATED) -> dict[str, Any]:
    """Q5r (arm 3S) or Q5v2 (arm 3S2) against arm 2: ``exp_0034_analysis.q5``'s formulas."""
    c = an.compare(rows, arm, "2", receiver, keep)
    cond = an.success_conditions(c)
    r3s = an._mean([r["input_tokens"] for r in an.called(rows, arm, receiver)])
    r2 = an._mean([r["input_tokens"] for r in an.called(rows, "2", receiver)])
    u3s = an._mean([r["cost_usd"] for r in an.spent(rows, arm, receiver)])
    u2 = an._mean([r["cost_usd"] for r in an.spent(rows, "2", receiver)])
    cost_tokens = r3s + sender_tokens / m
    cond["tokens"] = (not _nan(cost_tokens, r2)) and at_least(an.TOKEN_RATIO * r2, cost_tokens)

    def ok(target: float, cost: float) -> bool:
        return (not _nan(target, cost)) and at_least(target, cost)

    return {**c, "conditions": cond, "yes": all(cond.values()), "decides": decides(c),
            "m": m, "cost_tokens": cost_tokens, "arm2_tokens": r2, "receiver_tokens": r3s,
            "cost_tokens_m1": r3s + sender_tokens, "tokens_ok_m1": ok(an.TOKEN_RATIO * r2, r3s + sender_tokens),
            "m_star_tokens": an.break_even(sender_tokens, an.TOKEN_RATIO * r2, r3s),
            "cost_usd": u3s + sender_usd / m, "arm2_usd": u2, "receiver_usd": u3s,
            "usd_ok": ok(an.TOKEN_RATIO * u2, u3s + sender_usd / m),
            "usd_ok_m1": ok(an.TOKEN_RATIO * u2, u3s + sender_usd),
            "m_star_usd": an.break_even(sender_usd, an.TOKEN_RATIO * u2, u3s),
            "paired_only": an.paired_only(rows, arm, "2", receiver, keep)}


def bootstrap_diff(rows: list[dict[str, Any]], a: str, b: str, receiver: str,
                   keep: dict[str, set[str]] | None, exclude: Iterable[str] = ()) -> tuple[float, float]:
    """``exp_0034_analysis.bootstrap_diff`` with EXP-0044's seed (44) and resamples (10,000)."""
    return an.bootstrap_diff(rows, a, b, receiver, keep, n=BOOTSTRAP[0], seed=BOOTSTRAP[1], exclude=exclude)


def q6(rows: list[dict[str, Any]], receiver: str, arm: str, sender_usd: float, writer_usd: float,
       keep: dict[str, set[str]] | None = None, m: int = M_STATED, bootstrap: bool = True,
       apart: Iterable[str] = ()) -> dict[str, Any]:
    """Q6r (arm 3S) or Q6v2 (arm 3S2) against arm 5: ``exp_0034_analysis.q6``'s rule and formulas."""
    ap = sorted(set(apart))
    c = an.compare(rows, arm, "5", receiver, keep, exclude=ap)
    d = c["pooled_diff"]
    matched = (not _nan(d)) and at_least(an.MATCH, abs(d))
    r3s = an._mean([r["cost_usd"] for r in an.spent(rows, arm, receiver) if r["task"] not in ap])
    r5 = an._mean([r["cost_usd"] for r in an.spent(rows, "5", receiver) if r["task"] not in ap])

    def verdict(mm: int) -> dict[str, Any]:
        tbs, nl = sender_usd / mm + r3s, writer_usd + r5
        if _nan(tbs, nl):
            cheaper = None
        elif not at_least(abs(tbs - nl), an.NO_COST_DIFF_USD):
            cheaper = "no cost difference"
        else:
            cheaper = arm if tbs < nl else "5"
        return {"m": mm, f"usd_{arm}": tbs, "usd_5": nl, "cheaper": cheaper}

    out = {**c, "matched": matched, "decides": decides(c), "apart": ap,
           "receiver_usd": {arm: r3s, "5": r5},
           "per_task_beyond_0_20": [t for t, x in c["per_task_diff"].items() if not at_least(-TASK_MARGIN, abs(x))],
           "m_star_usd": an.break_even(sender_usd, writer_usd + r5, r3s),
           "paired_only": an.paired_only(rows, arm, "5", receiver, keep, exclude=ap)}
    if matched:
        out["cost"] = verdict(m)
        out["cost_m1"] = verdict(1)
    else:
        out["higher_success"] = None if _nan(d) else (arm if d > 0 else "5")
    if bootstrap:
        out["bootstrap_95"] = bootstrap_diff(rows, arm, "5", receiver, keep, exclude=ap)
    return out


def carried_split(tasks: list[dict[str, Any]], rows: list[dict[str, Any]], keep: dict[str, set[str]] | None,
                  texts: dict[str, dict[str, str | None]], receiver: str,
                  arms: Iterable[str] = CARRIED_ARMS) -> dict[str, Any]:
    """Q9c (reported): per arm, the counted required values its packet carries, and the receiver's
    passes on carried and not-carried values (scored rows; missing material carries nothing)."""
    out: dict[str, Any] = {}
    counted = {t["id"]: {c["id"] for c in t["checks"] if c["kind"] == "required"
                         and (keep is None or c["id"] in keep.get(t["id"], set()))} for t in tasks}
    by_id = {t["id"]: t for t in tasks}
    for arm in arms:
        carried = {}
        for tid, t in by_id.items():
            text = texts.get(tid, {}).get(arm)
            ids = {c["id"] for c in t["checks"] if c["kind"] == "required" and text and first_match(c["any_of"], text)}
            carried[tid] = ids & counted[tid]
        acc = {"carried": [0, 0], "not_carried": [0, 0]}
        for r in an._forced(an.scored(rows, arm, receiver), rows, keep):
            for c in r["checks"]:
                if c["kind"] != "required" or c["id"] not in counted.get(r["task"], set()):
                    continue
                side = acc["carried" if c["id"] in carried.get(r["task"], set()) else "not_carried"]
                side[0] += bool(c["passed"])
                side[1] += 1
        out[arm] = {"carried": [sum(len(v) for v in carried.values()), sum(len(v) for v in counted.values())],
                    "passed": acc}
    return out


# ---- the assembly: the registered questions on the held-out rows ----------------------------------
#
# As ``exp_0034_report.report``, with EXP-0044's arms and questions. ``keep`` is the confirmed and
# kept required checks; while a suspect check has no verdict, or a gold run lacks a task, only the
# gold account is returned. Rows are rescored without the dropped checks (EXP-0024's reading 2).
# Unlike EXP-0034, a missing chunk or a job the cost cap skipped does not stop every question:
# each question is decided only when its own arms' rows are complete (P16, ``missing_jobs``).

PRIMARY, SECOND = "claude-haiku-5-5", "claude-sonnet-5-5"


def v2_file_problems() -> list[str]:
    """Linker v2's two files at the addendum's sha256. The report rebuilds the material the run
    used, so it checks the files, not the pool's later steps (review A2)."""
    from research.experiments import exp_0044 as drv
    out = []
    for rel, digest in ((drv.V2_FILE, drv.V2_SHA256), (drv.V2_COMPILE, drv.V2_COMPILE_SHA256)):
        p = drv.ROOT / rel
        if not p.is_file() or drv.sha256_file(p) != digest:
            out.append(f"{rel}: not at the addendum's sha256")
    return out


def materials(tasks: list[dict[str, Any]], out: Any, v2: bool = True) -> dict[str, dict[str, str | None]]:
    """Each arm's receiver material per task (None where arm 3S's, 3S2's or 5's was not accepted)."""
    from research.experiments import exp_0044 as drv
    senders, writers = drv.base.load_material(out, tasks)
    arms = ("2", "3", "3L", "3S", "5") + (drv.V2_ARMS if v2 else ())
    mats: dict[str, dict[str, str | None]] = {}
    for t in tasks:
        m: dict[str, str | None] = {}
        for arm in arms:
            try:
                m[arm] = drv.material(t, arm, workspace=senders.get(t["id"]), digest=writers.get(t["id"]),
                                      check=v2_file_problems)
            except LookupError:
                m[arm] = None
        mats[t["id"]] = m
    return mats


def packet_table(tasks: list[dict[str, Any]], mats: dict[str, dict[str, str | None]],
                 arms: Iterable[str] = CARRIED_ARMS) -> dict[str, dict[str, Any]]:
    """``packets[task][arm]``: ``packet_counts`` of each packet arm's material, or None."""
    by_id = {t["id"]: t for t in tasks}
    return {tid: {arm: (packet_counts(by_id[tid], m[arm]) if m.get(arm) is not None else None)
                  for arm in arms if arm in m} for tid, m in mats.items()}


def _decision(q: dict[str, Any], value: Any, final: bool) -> dict[str, Any]:
    why = []
    if not final:
        why.append("not final (see pending)")
    if q["missing_jobs"]:
        why.append(f"{len(q['missing_jobs'])} jobs have no row (P16)")
    if not q["decides"]:
        why.append(f"{q['tasks']} tasks, fewer than {MIN_TASKS} (indicative)")
    return {"value": value, "decided": not why, "why_not": why}


def report(tasks: list[dict[str, Any]], out: Any, v2: bool = True) -> dict[str, Any]:
    import json
    from pathlib import Path

    from research.experiments import exp_0034_report as rep34
    from research.experiments import exp_0044 as drv
    from research.experiments.exp_0024_report import rescore, rescore_mismatches
    out = Path(out)
    by_id = {t["id"]: t for t in tasks}
    ids = [t["id"] for t in tasks]
    chunks = drv.heldout_chunks(v2)
    missing = [c for c in chunks if not (out / f"{c}.json").is_file()]
    mprobs = drv.base.material_problems(tasks, out)
    if mprobs:                                        # review A3: task ids only
        return {"final": False, "material_problems": mprobs, "chunks_missing": missing}
    gprobs = rep34.gold_problems(tasks, out)
    if gprobs:      # review A8: before both gold runs, every required check would be listed as suspect
        return {"final": False, "gold_problems": gprobs, "chunks_missing": missing}
    keep, info = drv.base.gold_account(tasks, out)
    account = {k: info[k] for k in ("required", "confirmed", "suspect", "kept", "dropped", "pending",
                                    "gold_rows", "gold_errors", "gold_rows_by_label")}
    if info["pending"]:
        return {"final": False, "gold": account, "chunks_missing": missing}
    rows = drv.base.load_rows(out, "heldout")
    unknown = sorted({r["task"] for r in rows} - set(by_id))
    if unknown:
        raise ValueError(f"rows for tasks not in the task file: {unknown}")
    gold_chunks = [f"gold/{drv.base.short(m)}" for m in drv.GOLD_MODELS]
    skipped = {n: len(json.loads((out / f"{n}.json").read_text(encoding="utf-8")).get("skipped") or [])
               for n in list(chunks) + gold_chunks if (out / f"{n}.json").is_file()}
    pending = []
    mismatches = rescore_mismatches(by_id, rows)
    if mismatches:
        pending.append(f"{len(mismatches)} stored rows differ from a fresh scoring of their text")
    dropped: dict[str, set[str]] = {}
    for key in info["dropped"]:
        tid, cid = key.split(":", 1)
        dropped.setdefault(tid, set()).add(cid)
    rows = rescore(by_id, rows, dropped)
    s = drv.base.material_costs(out, tasks, "sender")
    w = drv.base.material_costs(out, tasks, "writer")
    apart = drv.base.models_apart(out, tasks)
    mats = materials(tasks, out, v2)
    pk = packet_table(tasks, mats, CARRIED_ARMS if v2 else ("3", "3L", "3S"))
    final = not pending
    res: dict[str, Any] = {"final": final, "pending": pending, "gold": account, "chunks_missing": missing,
                           "skipped_jobs": skipped, "rescore_mismatches": mismatches, "tasks": ids, "v2_arms": v2,
                           "S_tokens": s["mean_tokens"], "S_usd": s["mean_usd"], "W_usd": w["mean_usd"],
                           "sender_costs": s, "writer_costs": w, "models_apart": apart, "packets": pk}
    for model in (PRIMARY, SECOND):
        name = drv.base.short(model)

        def jobs(q: str) -> list[str]:
            return missing_jobs(rows, QUESTION_ARMS[q], model, ids, drv.REPEATS["heldout"])   # review A11

        res[f"q1_{name}"] = {**q1(rows, model, keep), "missing_jobs": jobs("Q1r")}
        res[f"q5r_{name}"] = {**q5(rows, model, "3S", s["mean_tokens"], s["mean_usd"], keep), "missing_jobs": jobs("Q5r")}
        res[f"q6r_{name}"] = {**q6(rows, model, "3S", s["mean_usd"], w["mean_usd"], keep, apart=apart),
                              "missing_jobs": jobs("Q6r")}
        if v2:
            res[f"q9_{name}"] = {**q9(rows, model, pk, keep, "3S2", "3S", identical_tasks(mats, "3S2", "3S"), tasks,
                                      packetless_tasks(mats, "3S2", "3S")), "missing_jobs": jobs("Q9")}
            res[f"q9L_{name}"] = {**q9(rows, model, pk, keep, "3L2", "3L", identical_tasks(mats, "3L2", "3L"), tasks,
                                       packetless_tasks(mats, "3L2", "3L")), "missing_jobs": jobs("Q9L")}
            res[f"q5v2_{name}"] = {**q5(rows, model, "3S2", s["mean_tokens"], s["mean_usd"], keep),
                                   "missing_jobs": jobs("Q5v2")}
            res[f"q6v2_{name}"] = {**q6(rows, model, "3S2", s["mean_usd"], w["mean_usd"], keep, apart=apart),
                                   "missing_jobs": jobs("Q6v2")}
        res[f"carried_{name}"] = carried_split(tasks, rows, keep, mats, model, CARRIED_ARMS if v2 else ("3", "3L", "3S"))
    verdicts = {"Q1r (haiku, decides)": _decision(res["q1_haiku"], res["q1_haiku"]["yes"], final),
                "Q1s (sonnet, reported)": _decision(res["q1_sonnet"], res["q1_sonnet"]["yes"], final),
                "Q5r (haiku, decides)": _decision(res["q5r_haiku"], res["q5r_haiku"]["yes"], final),
                "Q6r matched (haiku, decides)": _decision(res["q6r_haiku"], res["q6r_haiku"]["matched"], final)}
    if v2:
        verdicts["Q9 better (haiku, decides)"] = _decision(res["q9_haiku"], res["q9_haiku"]["better"], final)
        verdicts["Q9L better (haiku, reported)"] = _decision(res["q9L_haiku"], res["q9L_haiku"]["better"], final)
        verdicts["Q5v2 (haiku, decides)"] = _decision(res["q5v2_haiku"], res["q5v2_haiku"]["yes"], final)
        verdicts["Q6v2 matched (haiku, decides)"] = _decision(res["q6v2_haiku"], res["q6v2_haiku"]["matched"], final)
    else:
        verdicts["Q9"] = {"value": None, "decided": False, "why_not": ["not run (the dated no-v2 note)"]}
    for label, key in (("Q6r", "q6r_haiku"), ("Q6v2", "q6v2_haiku")):       # review A7: Q6's whole rule
        if key in res:
            verdicts[f"{label} cheaper at M = 10 (haiku)"] = _decision(
                res[key], (res[key].get("cost") or {}).get("cheaper"), final)
            verdicts[f"{label} higher success if not matched (haiku)"] = _decision(
                res[key], res[key].get("higher_success"), final)
    res["verdicts"] = verdicts
    res["q1_sonnet_all_required"] = q1(rows, SECOND, None)                  # review A6 (reported)
    res["q1_sonnet_opus_confirmed"] = q1(rows, SECOND, rep34.opus_keep(tasks, drv.base.load_rows(out, "gold")))
    res["sizes"] = rep34.per_task_sizes(tasks, rows, mats)
    arms = drv.arms_for(v2)
    res["by_arm"] = {f"{drv.base.short(m)} {a}": rep34.cell(rows, a, m, keep) for m in (PRIMARY, SECOND) for a in arms}
    res["by_task"] = {t: {f"{drv.base.short(m)} {a}": rep34.cell([r for r in rows if r["task"] == t], a, m, keep, rows)
                          for m in (PRIMARY, SECOND) for a in arms} for t in ids}
    return res


def main(argv: list[str] | None = None) -> int:
    import argparse
    import json

    from research.benchmarks import cross_context as cc
    from research.experiments import exp_0034_report as rep34
    from research.experiments import exp_0044 as drv
    ap = argparse.ArgumentParser(description="EXP-0044 analysis: the registered questions on the held-out rows")
    ap.add_argument("--out", default=str(drv.OUT))
    args = ap.parse_args(argv)
    probs = drv.task_problems("heldout") + drv.pin_problems() + drv.registration_problems()
    if probs:
        print(json.dumps({"problems": probs}, indent=1))
        return 1
    tasks = cc.load_tasks(drv.TASKS["heldout"])
    v2 = not drv.no_v2_noted()                        # review A1: the record decides the arms, not a flag
    print(json.dumps(rep34.clean(report(tasks, args.out, v2=v2)), indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
