"""EXP-0024 driver, part 2 of 2: the packet arms, the arm-4 digests, the runs, the cost cap and scoring.

Part 1 (``research/experiments/exp_0024.py``, registered by hash) holds the prompt strings and the
inputs of arms 1 and 2; it is imported, not changed. This part adds, as the pre-registration
(``EXP-0024-cross-context-preregistration.md`` sections 4, 6, 7 and 9) fixes them:

- arm 3: the author's defined referents' concepts in mention order, closed with spec section 5
  defaults, as a ``tbs.packet/0.2`` packet whose intent is the message, rendered by
  ``tbs.packet02.render_markdown``;
- arm 3L: ``tbs.packet02.compile_message`` (linker v1 on the message; its open mentions listed);
- arm 4: one ``claude -p`` digest of arm 3's rendering (CLI default model, no tools, empty cwd),
  with a budget of arm 3's rendered word count, accepted by part 1's ``digest_issues``, one retry;
- jobs, a shared cost cap (no call starts once the recorded total reaches it), up to 8 calls at
  once, one retry on a CLI error or timeout;
- scoring rows in the form ``exp_0024_analysis`` reads, and the validity checks of section 9.

Model calls happen only through ``run_jobs`` and ``write_digests`` with a call factory; the
tests use fakes. ``make_cli_call`` refuses to run with ``ANTHROPIC_API_KEY`` set.

    python3 -m research.experiments.exp_0024_runs validity --tasks FILE
    python3 -m research.experiments.exp_0024_runs sizes --tasks FILE
    python3 -m research.experiments.exp_0024_runs run --phase dev --tasks DEV_FILE
    python3 -m research.experiments.exp_0024_runs run --phase heldout --tasks HELDOUT_FILE
    python3 -m research.experiments.exp_0024_runs run --phase gold --tasks HELDOUT_FILE
    python3 -m research.experiments.exp_0024_runs run --phase elicit --tasks FILE

``run`` writes ``<out>/<phase>.json`` (scored rows with the artifacts; ``elicit_<task file
stem>.json`` for the elicitors) and keeps the dollar total in ``<out>/spend.json``, so the USD 15
cap holds across phases (default ``--out``: ``research/experiments/EXP-0024/runs``). It refuses
to overwrite an existing result file unless ``--force`` is given. Arm-4 digests are written once
per task set (``digests_dev.json``, ``digests_heldout.json``) and reused.
"""

from __future__ import annotations

import argparse
import json
import re
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Callable

from research.benchmarks import cross_context as cc
from research.benchmarks.work_order import check_artifact, first_match
from research.experiments import exp_0024 as part1
from tbs import packet02
from tbs.resolver import Unit

RECEIVER_MODEL = "haiku"
GOLD_MODELS = (("opus", None), ("sonnet", "sonnet"))       # opus is the CLI default (section 7)
COST_CAP_USD = 15.0
MAX_PARALLEL = 8
TIMEOUT_S = 300.0
REPEATS = {"heldout": 2, "dev": 1}
TODO_RE = re.compile(r"\b(?:TODO|TBD)\b")


# ---- the packet arms and arm 4 ------------------------------------------------------------

def arm3_primaries(task: dict[str, Any]) -> list[str]:
    """The author's defined referents' concepts, in the order their mentions appear, each once."""
    msg = task["message"]
    defined = sorted((r for r in task["referents"] if r["defined"]), key=lambda r: msg.find(r["mention"]))
    return list(dict.fromkeys(r["concept"] for r in defined))


def packet_for(task: dict[str, Any], arm: str) -> dict[str, Any]:
    unit = Unit(task["workspace"])
    if arm == "3":
        return packet02.build(unit, task["message"], arm3_primaries(task))
    if arm == "3L":
        return packet02.compile_message(task["message"], unit)
    raise ValueError(f"arm {arm} has no packet")


def material(task: dict[str, Any], arm: str, digests: dict[str, dict[str, Any]] | None = None) -> str:
    """What the receiver gets besides the message, for every arm. Arm 4 needs an accepted digest."""
    if arm in ("1", "2"):
        return part1.material(task, arm)
    if arm in ("3", "3L"):
        return packet02.render_markdown(packet_for(task, arm))
    if arm == "4":
        d = (digests or {}).get(task["id"])
        if not d or not d.get("accepted"):
            raise LookupError(f"{task['id']}: no accepted arm-4 digest")
        return d["text"]
    raise ValueError(f"unknown arm {arm!r}")


_PROSE_ID = re.compile(r"[a-z]+(?:-[a-z]+)*")


def digest_issues(text: str, budget: int, concept_ids: list[str]) -> list[str]:
    """Part 1's acceptance rules for an arm-4 digest, with repair (c) (EXP-0024, after the dev
    run and before any held-out digest): a concept id made only of lowercase words joined by
    hyphens ("start-time") is also an ordinary English compound, so it counts as a named id only
    when written in backticks. Ids with digits, ``_`` or ``.`` count wherever they appear, as in
    part 1. Part 1's other rules are unchanged."""
    issues = [x for x in part1.digest_issues(text, budget, concept_ids) if not x.startswith("names concept ids")]
    named = [i for i in concept_ids if re.search(r"[-_.]", i)
             and re.search(r"(?<![\w-])" + re.escape(i) + r"(?![\w-])", text)
             and (not _PROSE_ID.fullmatch(i) or f"`{i}`" in text)]
    if named:
        issues.append(f"names concept ids {named}")
    return issues


def digest_record(digests: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """The digests file: ``rows``, one per digest call (the call-cost audit's form), and
    ``tasks``, what arm 4 uses, with no cost fields."""
    rows = [{"task": tid, "attempt": i, **a} for tid, d in digests.items() for i, a in enumerate(d["attempts"])
            if "cost_usd" in a]
    tasks = {tid: {"budget": d["budget"], "accepted": d["accepted"], "text": d["text"],
                   "attempts": len(d["attempts"])} for tid, d in digests.items()}
    return {"rows": rows, "tasks": tasks}


def digest_budget(task: dict[str, Any]) -> tuple[int, str, list[str]]:
    """Arm 4's word budget (arm 3's rendered words), arm 3's rendering and its concept ids."""
    doc = packet_for(task, "3")
    text = packet02.render_markdown(doc)
    return len(text.split()), text, [c["id"] for c in doc["concepts"]]


def write_digests(tasks: list[dict[str, Any]], call: Callable[[str], Any],
                  spend: "Spend | None" = None) -> dict[str, dict[str, Any]]:
    """One digest per task, at most two attempts; the first accepted attempt is used."""
    out: dict[str, dict[str, Any]] = {}
    for t in tasks:
        budget, notes, ids = digest_budget(t)
        prompt = part1.digest_prompt(notes, budget)
        attempts = []
        for _ in range(2):
            if spend is not None and not spend.allow():
                attempts.append({"error": "cost_cap"})
                break
            r = call(prompt)
            if spend is not None:
                spend.add(r.cost_usd)
            text = (r.text or "").strip()
            issues = ["no reply: " + r.error] if r.error or not text else digest_issues(text, budget, ids)
            attempts.append({"text": text, "issues": issues, "words": len(text.split()), "error": r.error,
                             "input_tokens": r.input_tokens, "output_tokens": r.output_tokens,
                             "cost_usd": r.cost_usd, "model_reported": getattr(r, "model", "")})
            if not issues:
                break
        ok = [a for a in attempts if a.get("issues") == []]
        out[t["id"]] = {"budget": budget, "accepted": bool(ok), "text": ok[0]["text"] if ok else "",
                        "attempts": attempts}
    return out


# ---- jobs, the cost cap and running ---------------------------------------------------------

class Spend:
    """The recorded dollar total, shared by every call; no call starts once it reaches the cap."""

    def __init__(self, cap: float = COST_CAP_USD, start: float = 0.0):
        self.cap, self.total, self._lock = cap, start, threading.Lock()

    def allow(self) -> bool:
        with self._lock:
            return self.total < self.cap

    def add(self, usd: float) -> None:
        with self._lock:
            self.total += float(usd or 0.0)


def receiver_jobs(tasks: list[dict[str, Any]], arms: tuple[str, ...] = part1.ARMS,
                  levels: tuple[str, ...] = part1.LEVELS, repeats: int = 2, model: str | None = RECEIVER_MODEL,
                  digests: dict[str, dict[str, Any]] | None = None, label: str = "") -> list[dict[str, Any]]:
    """One job per task, arm, level and repeat. A missing arm-4 digest gives a recorded skip."""
    jobs = []
    for t in tasks:
        for arm in arms:
            try:
                text = material(t, arm, digests)
            except LookupError as e:
                text, missing = "", str(e)
            else:
                missing = ""
            for level in levels:
                for rep in range(repeats):
                    job = {"key": f"{t['id']}.{arm}.{level}.{label or (model or 'default')}.r{rep}",
                           "task": t["id"], "arm": arm, "level": level, "repeat": rep, "model": model,
                           "label": label or (model or "default"), "system": part1.SYSTEM[level]}
                    if missing:
                        job["missing"] = missing
                    else:
                        job["prompt"] = part1.build_prompt(t, arm, level, text)
                    jobs.append(job)
    return jobs


def run_jobs(jobs: list[dict[str, Any]], make_call: Callable[[dict[str, Any]], Callable[[str], Any]],
             spend: Spend, max_parallel: int = MAX_PARALLEL,
             log: Callable[[str], None] = print) -> list[dict[str, Any]]:
    """Run each job once (one retry on a CLI error or timeout). Jobs not started because of the
    cost cap, or without material, are returned with an error and no text."""
    def one(job: dict[str, Any]) -> dict[str, Any]:
        row = {k: v for k, v in job.items() if k not in ("prompt", "system")}
        row["prompt_chars"] = len(job.get("prompt", ""))
        if "missing" in job:
            row.update(text="", error="missing_material", attempts=[])
            return row
        call, attempts, r, usd = make_call(job), [], None, 0.0
        for _ in range(2):
            if not spend.allow():
                attempts.append("cost_cap")
                break
            r = call(job["prompt"])
            spend.add(r.cost_usd)
            usd += float(r.cost_usd or 0.0)
            attempts.append(r.error)
            if not r.error:
                break
        if r is None:
            row.update(text="", error="cost_cap", attempts=attempts)
            return row
        # cost_usd sums both attempts of a retried job, so the dollars are complete
        row.update(text=r.text, error=r.error, attempts=attempts, seconds=round(r.seconds, 2),
                   input_tokens=r.input_tokens, output_tokens=r.output_tokens, cost_usd=usd,
                   model_reported=getattr(r, "model", ""))
        log(f"{job['key']:<40} {r.seconds:6.1f}s out={r.output_tokens:<6} err={r.error or '-'} "
            f"total=${spend.total:.2f}")
        return row

    with ThreadPoolExecutor(max_workers=max_parallel) as ex:
        return list(ex.map(one, jobs))


def make_cli_call(job: dict[str, Any]) -> Callable[[str], Any]:
    """A fresh ``claude -p`` per call: no tools, empty cwd, the job's model and system prompt."""
    from research.benchmarks.paired_handoff import make_claude_receiver
    receive = make_claude_receiver(job.get("model"), timeout_s=TIMEOUT_S, system_prompt=job["system"])
    return lambda prompt: receive(prompt, {})


# ---- scoring ----------------------------------------------------------------------------------

def score(task: dict[str, Any], row: dict[str, Any]) -> dict[str, Any]:
    """A result row for ``exp_0024_analysis``: check results, referent outcomes, flags and TODOs."""
    text = row.get("text") or ""
    flags, _body = cc.split_flags(text)
    out = dict(row)
    out["checks"] = [{"id": c["id"], "kind": c["kind"], "passed": c["passed"]} for c in check_artifact(task, text)]
    out["referents"] = cc.referent_outcomes(task, text)
    out["flag_lines"] = len(flags)
    out["todo_mentions"] = len(TODO_RE.findall(text))
    out["est_tokens_read"] = round(row.get("prompt_chars", 0) / 4)
    return out


# ---- validity checks (section 9) and sizes ----------------------------------------------------

def carried(task: dict[str, Any], text: str) -> list[str]:
    return [c["id"] for c in task["checks"] if c["kind"] == "required" and first_match(c["any_of"], text)]


def derived_ids(task: dict[str, Any]) -> list[str]:
    return [c["id"] for c in task["checks"] if c["kind"] == "required" and "derived" in c.get("tags", [])]


def inputs_missing(task: dict[str, Any], text: str) -> list[str]:
    """Derived checks with an input that ``text`` does not state (checker repair (a): a derived
    value is stated nowhere, so a receiver must be given its inputs instead)."""
    return [c["id"] for c in task["checks"] if c["id"] in derived_ids(task)
            and not all(first_match(pats, text) for pats in c.get("inputs", []))]


def validity(task: dict[str, Any]) -> dict[str, Any]:
    """Oracle and null receivers, arm 1 and arm 2 inputs, and arm 3's carried share for one task.

    Section 9 reads, after checker repair (a): arm 2's input states every required value except
    the derived ones, and every input of each derived one."""
    oracle = cc.referent_outcomes(task, task["reference_artifact"])
    null = cc.referent_outcomes(task, "")
    req = [c["id"] for c in task["checks"] if c["kind"] == "required"]
    derived = derived_ids(task)
    arm1 = part1.build_prompt(task, "1", "G0")
    arm2 = part1.build_prompt(task, "2", "G0")
    arm3 = material(task, "3")
    return {
        "task": task["id"],
        "checker_issues": cc.validate_task(task),
        "oracle_ok": all(o["outcome"] == ("correct" if o["defined"] else "flagged") for o in oracle.values()),
        "oracle_checks_ok": all(c["passed"] for c in check_artifact(task, task["reference_artifact"])),
        "null_ok": all(o["outcome"] == "omitted" for o in null.values()),
        "arm1_values": carried(task, arm1),
        "derived": derived,
        "arm2_missing": [c for c in req if c not in derived and c not in carried(task, arm2)],
        "arm2_inputs_missing": inputs_missing(task, arm2),
        "arm3_carried": len(carried(task, arm3)), "required": len(req),
        "arm3_not_carried": [c for c in req if c not in carried(task, arm3)],
        "arm3_inputs_missing": inputs_missing(task, arm3),
    }


def sizes(task: dict[str, Any]) -> dict[str, Any]:
    """Characters and words of each arm's material (no model calls)."""
    out: dict[str, Any] = {"task": task["id"]}
    for arm in ("2", "3", "3L"):
        text = material(task, arm)
        out[arm] = {"chars": len(text), "words": len(text.split())}
    doc = packet_for(task, "3L")
    out["3L_status"] = doc["status"]
    out["3L_mentions"] = len(doc["mentions"])
    out["3L_concepts"] = len(doc["concepts"])
    out["3_concepts"] = len(packet_for(task, "3")["concepts"])
    return out


# ---- the second labeller and the gold for Q4 (section 3) ------------------------------------------

def label_issues(task: dict[str, Any], labels: list[dict[str, Any]]) -> list[str]:
    """The labeller brief's own rules: each mention is in the message, and each evidence string is
    in one context document (or null when not defined)."""
    texts = [d["text"] for d in task["context"]]
    out = []
    for i, lab in enumerate(labels):
        if not isinstance(lab, dict) or not isinstance(lab.get("mention"), str) or "defined" not in lab:
            out.append(f"{task['id']} label {i}: needs mention and defined")
            continue
        if not lab["mention"] or lab["mention"] not in task["message"]:
            out.append(f"{task['id']} label {i}: mention is not in the message")
        ev = lab.get("evidence")
        if lab["defined"] and not (isinstance(ev, str) and ev and any(ev in t for t in texts)):
            out.append(f"{task['id']} label {i}: evidence is not in a context document")
    return out


def gold(task: dict[str, Any], labels: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Section 3: gold is the author's referents that the labeller matches. A referent is matched
    when a label's span overlaps its mention and that label's defined-or-gap value agrees (if
    several labels overlap, one agreeing label is enough). The rest are left out of Q4 and
    counted. A label whose mention is not in the message cannot be placed and matches nothing.
    Written before any label existed."""
    from research.experiments.exp_0024_analysis import locate, overlaps
    msg = task["message"]
    placed = [(locate(msg, lab.get("mention") or ""), bool(lab.get("defined"))) for lab in labels
              if isinstance(lab, dict)]
    matched, disagreed = [], []
    for r in task["referents"]:
        span = locate(msg, r["mention"])
        hits = [d for s, d in placed if s is not None and span is not None and overlaps(s, span)]
        if r["defined"] in hits:
            matched.append({"id": r["id"], "span": list(span), "defined": r["defined"],
                            "concept": r.get("concept")})
        else:
            disagreed.append({"id": r["id"], "defined": r["defined"],
                              "why": "label disagrees" if hits else "no overlapping label"})
    return matched, {"task": task["id"], "referents": len(task["referents"]), "labels": len(placed),
                     "matched": len(matched), "left_out": disagreed, "label_issues": label_issues(task, labels)}


# ---- phases (section 7) -------------------------------------------------------------------------

PHASES = ("dev", "heldout", "gold", "elicit")
ELICITOR_MODELS = (("haiku", "haiku"), ("opus", None))      # opus is the CLI default


def load_spend(out: Path) -> Spend:
    """The cap is shared by every phase, so the recorded total carries across invocations."""
    p = out / "spend.json"
    return Spend(COST_CAP_USD, json.loads(p.read_text(encoding="utf-8"))["total_usd"] if p.exists() else 0.0)


def save_spend(out: Path, spend: Spend, phase: str, added: float) -> None:
    p = out / "spend.json"
    data = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"cap_usd": COST_CAP_USD, "phases": []}
    data["total_usd"] = round(spend.total, 6)
    data["phases"].append({"phase": phase, "usd": round(added, 6)})
    p.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")


def run_elicitors(tasks: list[dict[str, Any]], spend: Spend,
                  make_elicitor: Callable[[str | None], Any]) -> list[dict[str, Any]]:
    """Q4's model baselines: the model elicitor (guideline v2) on each message alone."""
    rows = []
    for label, model in ELICITOR_MODELS:
        elicitor = make_elicitor(model)
        for t in tasks:
            row = {"task": t["id"], "label": label, "model": model}
            if not spend.allow():
                rows.append({**row, "error": "cost_cap", "issues": []})
                continue
            asked = elicitor.ask(t["message"])
            usd = sum(r.cost_usd for r in asked.replies)
            spend.add(usd)
            rows.append({**row, "error": asked.error, "issues": asked.issues or [], "cost_usd": usd,
                         "input_tokens": sum(r.input_tokens for r in asked.replies),
                         "output_tokens": sum(r.output_tokens for r in asked.replies),
                         "replies": len(asked.replies),
                         "model_reported": ",".join(sorted({r.model for r in asked.replies if r.model}))})
    return rows


def run_phase(phase: str, tasks: list[dict[str, Any]], out: Path,
              make_call: Callable[[dict[str, Any]], Callable[[str], Any]] = None,
              make_elicitor: Callable[[str | None], Any] | None = None,
              log: Callable[[str], None] = print, name: str | None = None,
              force: bool = False) -> dict[str, Any]:
    """Run one phase and write ``out/<name or phase>.json``; digests are written once per task set
    and reused. An existing result file is never overwritten unless ``force`` is set, so a
    repeated command cannot replace results or spend twice by accident. Returns the summary."""
    make_call = make_call or make_cli_call
    out.mkdir(parents=True, exist_ok=True)
    target = out / f"{name or phase}.json"
    if target.exists() and not force:
        raise FileExistsError(f"{target} exists; pass force=True (--force) to run this phase again")
    spend = load_spend(out)
    start = spend.total
    result: dict[str, Any] = {"phase": phase, "tasks": [t["id"] for t in tasks]}
    if phase == "elicit":
        if make_elicitor is None:
            from tbs.model_elicitor import ModelElicitor
            make_elicitor = lambda model: ModelElicitor(model=model)   # noqa: E731
        result["rows"] = run_elicitors(tasks, spend, make_elicitor)
    else:
        if phase in ("dev", "heldout"):
            dpath = out / f"digests_{phase}.json"
            if dpath.exists():
                digests = json.loads(dpath.read_text(encoding="utf-8"))["tasks"]
            else:
                writer = make_call({"model": None, "system": part1.DIGEST_SYSTEM})
                digests = write_digests(tasks, writer, spend)
                dpath.write_text(json.dumps(digest_record(digests), indent=1, ensure_ascii=False) + "\n",
                                 encoding="utf-8")
            jobs = receiver_jobs(tasks, repeats=REPEATS[phase], digests=digests)
        elif phase == "gold":
            jobs = [j for label, model in GOLD_MODELS
                    for j in receiver_jobs(tasks, arms=("2",), levels=("G0",), repeats=1, model=model, label=label)]
        else:
            raise ValueError(f"unknown phase {phase!r}")
        by_id = {t["id"]: t for t in tasks}
        done = run_jobs(jobs, make_call, spend, log=log)
        # One row per model call (the call-cost audit, research/experiments/call_costs.py); jobs
        # that made no call (no material, or the cap) are listed apart.
        result["rows"] = [score(by_id[r["task"]], r) for r in done if "cost_usd" in r]
        result["skipped"] = [r for r in done if "cost_usd" not in r]
    result["usd"] = round(spend.total - start, 6)
    result["total_usd"] = round(spend.total, 6)
    target.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    save_spend(out, spend, phase, spend.total - start)
    return result


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("command", choices=("validity", "sizes", "run"))
    ap.add_argument("--tasks", required=True)
    ap.add_argument("--phase", choices=PHASES, help="for run")
    ap.add_argument("--out", default="research/experiments/EXP-0024/runs", help="for run")
    ap.add_argument("--force", action="store_true", help="for run: replace an existing result file")
    args = ap.parse_args(argv)
    tasks = cc.load_tasks(Path(args.tasks))
    if args.command == "run":
        if not args.phase:
            ap.error("run needs --phase")
        # elicit runs on each task file (dev and held-out), so its file is named by the task file
        name = f"elicit_{Path(args.tasks).stem}" if args.phase == "elicit" else None
        res = run_phase(args.phase, tasks, Path(args.out), name=name, force=args.force)
        print(json.dumps({"phase": res["phase"], "rows": len(res["rows"]), "usd": res["usd"],
                          "total_usd": res["total_usd"],
                          "errors": sum(1 for r in res["rows"] if r.get("error"))}, indent=1))
        return 0
    fn = validity if args.command == "validity" else sizes
    rows = [fn(t) for t in tasks]
    print(json.dumps(rows, indent=1, ensure_ascii=False))
    if args.command == "validity":
        bad = [r["task"] for r in rows if r["checker_issues"] or not (r["oracle_ok"] and r["oracle_checks_ok"]
                                                                       and r["null_ok"]) or r["arm1_values"]
               or r["arm2_missing"] or r["arm2_inputs_missing"]]
        return 1 if bad else 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
