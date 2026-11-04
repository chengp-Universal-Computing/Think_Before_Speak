"""Work-order benchmark (pilot, EXP-0013): the receiver applies a handoff to produce an artifact.

Quiz answers about a handoff sit at the ceiling in every design tried (EXP-0003 to EXP-0011).
Here the receiver does not answer questions: it gets the handoff and a short work order
("Write the GA launch config for thumbr as one YAML document") and writes the artifact. The
work order names the artifact and its scope but lists no fields and states no values, so the
receiver must find every relevant fact itself.

A deterministic checker scores the artifact against the task's checks. Each check is a list of
case-insensitive Python regexes (``any_of``) for one value:

  required   a current value the artifact must state (passes if any pattern matches)
  forbidden  a superseded or distractor value it must not state (passes if none matches)

Checks are value patterns, not field names, because the receiver picks its own structure.
Tags say what a check tests: required checks are ``direct``, ``changed`` (the current value of a
decision that changed) or ``derived`` (exact arithmetic over two or more stated facts);
forbidden checks are ``superseded`` or ``distractor``.

Every task carries the author's ``reference_artifact``. ``--check`` verifies, from the task file
alone:
- every evidence and trap-evidence string is an exact substring of the thread;
- every pattern compiles;
- the reference artifact passes every check;
- every forbidden check matches one of its own trap-evidence strings, so it detects the value as
  the thread states it;
- no required pattern matches the work order, which must not give values away;
- each ``changed`` required check has a ``superseded`` forbidden check on the same ``item``;
- the pilot's mix (``PILOT_SPEC``).

``--spec v2`` (EXP-0015) adds: every derived check has ``inputs`` (two or more pattern lists, one
per stated fact it is computed from, each matching the thread), and the thread's last message is
at most 40 words and states no required value.

    python -m research.benchmarks.work_order --tasks FILE --check [--spec pilot|v2]
    python -m research.benchmarks.work_order --tasks FILE --receiver claude --model haiku --repeats 3 --out F
"""

from __future__ import annotations

import argparse
import json
import re
import time
from pathlib import Path
from typing import Any, Callable

from research.benchmarks.paired_handoff import Reply, claude_command, make_claude_receiver

SCHEMA = "tbs.work-order-tasks/0.1"
CHECK_KINDS = ("required", "forbidden")
TAGS = {"required": ("direct", "changed", "derived"), "forbidden": ("superseded", "distractor")}
PILOT_SPEC = {"words": (2000, 2600), "checks": (16, 24), "required_min": 10, "forbidden_min": 6,
              "changed_min": 4, "derived_min": 3, "distractor_min": 3, "work_order_max_words": 60}
# EXP-0015 (condensed handoffs): the thread's last message is a short request that lists no
# contents and states no required value, and every derived check carries ``inputs`` (one pattern
# list per stated fact the computation uses) so a handoff that passes the inputs can be credited.
V2_SPEC = {**PILOT_SPEC, "derived_inputs": True, "last_message_max_words": 40}
SPECS = {"pilot": PILOT_SPEC, "v2": V2_SPEC}
CONTEXT = 40  # characters kept on each side of a match, for review
_SPEAKER = re.compile(r"^[A-Z][\w .'()-]{0,40}:\s", re.M)


def last_message(prose: str) -> str:
    """The thread's last message: from the last ``Name: ...`` line start to the end."""
    starts = [m.start() for m in _SPEAKER.finditer(prose)]
    if starts:
        return prose[starts[-1]:].strip()
    lines = [ln for ln in prose.strip().splitlines() if ln.strip()]
    return lines[-1].strip() if lines else ""

RECEIVER_SYSTEM = (
    "You are a software engineer who has just received a handoff from a colleague. "
    "You have no tools, no repository access and no other context. "
    "Work strictly from the handoff. Never guess."
)

WORK_PROMPT = """A colleague handed you the following task.

=== HANDOFF START ===
{handoff}
=== HANDOFF END ===

Your work order: {work_order}

- Use only the handoff. Where the handoff records a decision that was later changed, use the
  current decision.
- Include every value the work needs that the handoff gives. Where the work needs a value the
  handoff does not give, write TODO instead of guessing.
- Reply with only the artifact: no explanation, no comments and no history of earlier decisions.
"""


# ---- task loading and validation ----------------------------------------------

def load_tasks(path: Path) -> list[dict[str, Any]]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("schema") != SCHEMA:
        raise ValueError(f"unsupported task schema {data.get('schema')!r}")
    return data["tasks"]


def _compile(patterns: list[str]) -> list[re.Pattern[str]]:
    return [re.compile(p, re.I) for p in patterns]


def first_match(patterns: list[str], text: str) -> str | None:
    """The first match of any pattern, with context, or None."""
    for rx in _compile(patterns):
        m = rx.search(text)
        if m:
            lo, hi = max(0, m.start() - CONTEXT), min(len(text), m.end() + CONTEXT)
            return text[lo:hi]
    return None


def check_artifact(task: dict[str, Any], text: str) -> list[dict[str, Any]]:
    """Score one artifact. A required check passes on a match, a forbidden one on no match."""
    out = []
    for c in task["checks"]:
        hit = first_match(c["any_of"], text)
        passed = hit is not None if c["kind"] == "required" else hit is None
        out.append({"id": c["id"], "kind": c["kind"], "tags": c.get("tags", []), "passed": passed,
                    "match": hit})
    return out


def validate_task(task: dict[str, Any], spec: dict[str, Any] | None = None) -> list[str]:
    """Rules for one task. An empty list means it is well formed (and fits ``spec`` if given)."""
    tid = task.get("id", "?")
    issues: list[str] = []
    for key in ("id", "prose", "work_order", "reference_artifact", "checks"):
        if not task.get(key):
            issues.append(f"{tid}: missing {key}")
    if issues:
        return issues
    prose, checks = task["prose"], task["checks"]
    if len({c.get("id") for c in checks}) != len(checks):
        issues.append(f"{tid}: duplicate check id")
    for c in checks:
        cid = f"{tid}:{c.get('id')}"
        kind = c.get("kind")
        if kind not in CHECK_KINDS:
            issues.append(f"{cid}: bad kind {kind!r}")
            continue
        tags = c.get("tags") or []
        if not tags or any(t not in TAGS[kind] for t in tags):
            issues.append(f"{cid}: tags {tags} must be from {list(TAGS[kind])}")
        if not c.get("item"):
            issues.append(f"{cid}: missing item")
        pats = c.get("any_of")
        if not pats or not all(isinstance(p, str) and p for p in pats):
            issues.append(f"{cid}: any_of must be a non-empty list of patterns")
            continue
        try:
            _compile(pats)
        except re.error as e:
            issues.append(f"{cid}: bad pattern ({e})")
            continue
        ev, trap = c.get("evidence") or [], c.get("trap_evidence") or []
        if not ev:
            issues.append(f"{cid}: no evidence")
        issues += [f"{cid}: evidence not in thread: {s!r}" for s in ev if s not in prose]
        issues += [f"{cid}: trap_evidence not in thread: {s!r}" for s in trap if s not in prose]
        ref_hit = first_match(pats, task["reference_artifact"])
        if kind == "required":
            if ref_hit is None:
                issues.append(f"{cid}: reference artifact does not match this required check")
            if first_match(pats, task["work_order"]) is not None:
                issues.append(f"{cid}: work order gives this value away")
            if "derived" in tags and len(ev) < 2:
                issues.append(f"{cid}: derived check needs two or more evidence strings")
            if "inputs" in c or ("derived" in tags and spec and spec.get("derived_inputs")):
                issues += _inputs_issues(cid, c.get("inputs"), prose, "derived" in tags)
        else:
            if "inputs" in c:
                issues.append(f"{cid}: only derived required checks take inputs")
            if ref_hit is not None:
                issues.append(f"{cid}: reference artifact matches this forbidden check: {ref_hit!r}")
            if not trap:
                issues.append(f"{cid}: forbidden check needs trap_evidence")
            elif not any(first_match(pats, s) for s in trap):
                issues.append(f"{cid}: no pattern matches its own trap_evidence")
    superseded_items = {c.get("item") for c in checks
                        if c.get("kind") == "forbidden" and "superseded" in (c.get("tags") or [])}
    for c in checks:
        if c.get("kind") == "required" and "changed" in (c.get("tags") or []) \
                and c.get("item") not in superseded_items:
            issues.append(f"{tid}:{c.get('id')}: changed check has no superseded forbidden check "
                          f"on item {c.get('item')!r}")
    if spec:
        issues += _spec_issues(task, spec)
    return issues


def _inputs_issues(cid: str, inputs: Any, prose: str, derived: bool) -> list[str]:
    """``inputs``: two or more pattern lists, one per stated fact a derived value is computed from."""
    if not derived:
        return [f"{cid}: only derived required checks take inputs"]
    if not (isinstance(inputs, list) and len(inputs) >= 2
            and all(isinstance(e, list) and e and all(isinstance(p, str) and p for p in e) for e in inputs)):
        return [f"{cid}: derived check needs inputs: two or more non-empty lists of patterns"]
    out = []
    for i, pats in enumerate(inputs):
        try:
            _compile(pats)
        except re.error as e:
            out.append(f"{cid}: inputs[{i}] bad pattern ({e})")
            continue
        if first_match(pats, prose) is None:
            out.append(f"{cid}: inputs[{i}] matches nothing in the thread")
    return out


def _count(checks: list[dict[str, Any]], kind: str, tag: str | None = None) -> int:
    return sum(c.get("kind") == kind and (tag is None or tag in (c.get("tags") or [])) for c in checks)


def _spec_issues(task: dict[str, Any], spec: dict[str, Any]) -> list[str]:
    tid, checks = task["id"], task["checks"]
    words = len(task["prose"].split())
    issues = []
    lo, hi = spec["words"]
    if not lo <= words <= hi:
        issues.append(f"{tid}: thread has {words} words, want {lo} to {hi}")
    lo, hi = spec["checks"]
    if not lo <= len(checks) <= hi:
        issues.append(f"{tid}: {len(checks)} checks, want {lo} to {hi}")
    for kind, tag, key in (("required", None, "required_min"), ("forbidden", None, "forbidden_min"),
                           ("required", "changed", "changed_min"), ("required", "derived", "derived_min"),
                           ("forbidden", "distractor", "distractor_min")):
        n = _count(checks, kind, tag)
        if n < spec[key]:
            issues.append(f"{tid}: {n} {tag or kind} checks, want at least {spec[key]}")
    n = len(task["work_order"].split())
    if n > spec["work_order_max_words"]:
        issues.append(f"{tid}: work order has {n} words, want at most {spec['work_order_max_words']}")
    if spec.get("last_message_max_words"):
        last = last_message(task["prose"])
        n = len(last.split())
        if n > spec["last_message_max_words"]:
            issues.append(f"{tid}: last message has {n} words, want at most {spec['last_message_max_words']}")
        leaked = [c.get("id") for c in checks if c.get("kind") == "required" and c.get("any_of")
                  and first_match(c["any_of"], last) is not None]
        if leaked:
            issues.append(f"{tid}: last message states required values {leaked}")
    return issues


def task_stats(task: dict[str, Any]) -> dict[str, Any]:
    checks = task["checks"]
    return {"words": len(task["prose"].split()), "checks": len(checks),
            "required": _count(checks, "required"), "forbidden": _count(checks, "forbidden"),
            **{tag: sum(tag in (c.get("tags") or []) for c in checks)
               for tags in TAGS.values() for tag in tags},
            "work_order_words": len(task["work_order"].split())}


# ---- receivers, running and summarizing ------------------------------------------

Receiver = Callable[[str, dict[str, Any]], Reply]


def build_prompt(task: dict[str, Any]) -> str:
    return WORK_PROMPT.format(handoff=task["prose"].strip(), work_order=task["work_order"].strip())


def oracle_receiver(prompt: str, task: dict[str, Any]) -> Reply:
    return Reply(task["reference_artifact"])


def null_receiver(prompt: str, task: dict[str, Any]) -> Reply:
    return Reply("")


def run(tasks: list[dict[str, Any]], receiver: Receiver, repeats: int = 1, arm: str = "prose",
        log: Callable[[str], None] = lambda s: None) -> list[dict[str, Any]]:
    rows = []
    for rep in range(repeats):
        for task in tasks:
            reply = receiver(build_prompt(task), task)
            checks = check_artifact(task, reply.text) if not reply.error else []
            failed = sum(not c["passed"] for c in checks)
            rows.append({"task": task["id"], "arm": arm, "repeat": rep, "error": reply.error,
                         "seconds": round(reply.seconds, 3), "input_tokens": reply.input_tokens,
                         "output_tokens": reply.output_tokens, "cost_usd": reply.cost_usd,
                         "model": reply.model, "failed": failed, "total": len(checks),
                         "checks": checks, "artifact": reply.text})
            log(f"{task['id']:<32} rep={rep} failed={failed}/{len(checks)} "
                f"in={reply.input_tokens} {reply.seconds:.1f}s {reply.error}")
    return rows


def summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    ok = [r for r in rows if not r["error"]]
    checks = [c for r in ok for c in r["checks"]]
    by: dict[str, list[int]] = {}
    for c in checks:
        for key in [c["kind"], *(f"{c['kind']}:{t}" for t in c["tags"])]:
            acc = by.setdefault(key, [0, 0])
            acc[0], acc[1] = acc[0] + (not c["passed"]), acc[1] + 1
    n = len(rows)
    return {"runs": n, "errors": n - len(ok), "checks": len(checks),
            "failed": sum(not c["passed"] for c in checks),
            "failure_rate": round(sum(not c["passed"] for c in checks) / max(1, len(checks)), 4),
            "by_class": {k: {"failed": f, "total": t, "rate": round(f / t, 4)} for k, (f, t) in sorted(by.items())},
            "input_tokens_mean": round(sum(r["input_tokens"] for r in rows) / max(1, n), 1),
            "output_tokens_mean": round(sum(r["output_tokens"] for r in rows) / max(1, n), 1),
            "seconds_mean": round(sum(r["seconds"] for r in rows) / max(1, n), 2),
            "cost_usd_total": round(sum(r["cost_usd"] for r in rows), 4)}


def make_receiver(model: str | None) -> Receiver:
    """A fresh ``claude -p`` per call with this benchmark's system prompt (no tools, empty cwd)."""
    return make_claude_receiver(model, system_prompt=RECEIVER_SYSTEM)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--tasks", type=Path, required=True)
    ap.add_argument("--receiver", choices=("claude", "oracle", "null"), default="oracle")
    ap.add_argument("--model", default=None)
    ap.add_argument("--repeats", type=int, default=1)
    ap.add_argument("--check", action="store_true", help="validate the task file only; no receiver calls")
    ap.add_argument("--no-spec", action="store_true", help="skip the mix rules")
    ap.add_argument("--spec", choices=sorted(SPECS), default="pilot",
                    help="mix rules: pilot (EXP-0013) or v2 (EXP-0015: derived inputs, short last message)")
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args(argv)
    tasks = load_tasks(a.tasks)
    spec = None if a.no_spec else SPECS[a.spec]
    issues = [i for t in tasks for i in validate_task(t, spec)]
    print(json.dumps({"tasks": len(tasks), "ok": not issues, "issues": issues,
                      "stats": {t["id"]: task_stats(t) for t in tasks}}, indent=1))
    if issues:
        return 2
    if a.check:
        return 0
    receiver = {"oracle": oracle_receiver, "null": null_receiver}.get(a.receiver) or make_receiver(a.model)
    t0 = time.time()
    rows = run(tasks, receiver, a.repeats, log=lambda s: print(s, flush=True))
    summary = summarize(rows)
    meta = {"receiver": a.receiver, "model": a.model, "repeats": a.repeats, "tasks_file": str(a.tasks),
            "started_at": t0, "wall_seconds": round(time.time() - t0, 1),
            "command": claude_command(a.model, RECEIVER_SYSTEM) if a.receiver == "claude" else None}
    print(json.dumps(summary, indent=1))
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps({"meta": meta, "summary": summary, "rows": rows}, indent=1) + "\n",
                         encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
