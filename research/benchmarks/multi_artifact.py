"""Multi-artifact work-order tasks built from frozen single-artifact tasks (ADR-0003, EXP-0018 prep).

A merged task puts several work-order threads one after another and ends them with one short final
request. Every check is reused unchanged under a task-prefixed id (``W03.k5``). Each check
remembers its source task and artifact number. A receiver must write each artifact in its own
block under a marker line (``=== ARTIFACT 1 ===``), and a source task's checks are scored only
on its own block. That matters because task A's patterns can match task B's values: see
``collisions``, and the table in ADR-0003's addendum.

EXP-0018 adds the pilot task itself (``build_pilot``): all four frozen work-order tasks, each
without its own last message, under one final request. W01 and W02 get the ``inputs`` their
derived checks lack (``ADDED_INPUTS``) and fresh work orders, because the messages that listed
their contents are cut. No other part of any check changes. ``validate_merged`` applies the v2
content rules per source and scales only the size limits (``merged_limits``).
``fidelity_exclusions`` lists the required checks a whole-handoff fidelity measure cannot
attribute to one task.

    python3 -m research.benchmarks.multi_artifact --report    # v2 rules per task, and collisions
    python3 -m research.benchmarks.multi_artifact --build FILE   # write the EXP-0018 pilot task
    python3 -m research.benchmarks.multi_artifact --validate FILE
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
from pathlib import Path
from typing import Any

from research.benchmarks import work_order as wo

BENCH = Path(__file__).parent
SOURCES = (BENCH / "work_order_pilot" / "tasks.json", BENCH / "work_order_pilot2" / "tasks.json")
PILOT_FILE = BENCH / "multi_artifact_pilot" / "tasks.json"
MARKER = "=== ARTIFACT {n} ==="
_MARKER_RE = re.compile(r"^\s*=== ARTIFACT (\d+) ===\s*$", re.M)

# ---- EXP-0018 pilot task (written 2026-11-03, before any EXP-0018 model output) ----------------
# One pattern list per stated fact a derived value is computed from, on the author's path only
# (as in W03/W04). Each must match the source's own thread; ``with_inputs`` refuses anything else.
_MIN = r"\s*(?:m|min|mins|minutes?)\b"
_N = r"(?<!\d)(?<!\d[.,]){}(?![.,]?\d)"   # W04's number style: a sentence-final period is allowed
ADDED_INPUTS: dict[str, list[list[str]]] = {
    "W01.k13": [[_N.format(r"8,?400")], [_N.format("350")]],                     # 8,400 / 350 = 24
    "W01.k14": [[_N.format(r"5,?600")], [_N.format("350")]],                     # 5,600 / 350 = 16
    "W01.k15": [[r"(?<![\d.])40" + _MIN], [r"\btwice\b", r"\bdouble\b", r"(?<![\d.])2\s*[x×](?![a-z0-9])"]],
    "W01.k16": [[r"(?<![\d.])0?\.15\s*%"], [r"\bthree times\b", r"\btriple\b", r"(?<![\d.])3\s*[x×](?![a-z0-9])"]],
    "W02.k9": [[r"(?<![\d:])0?2:00(?![\d:])", r"(?<!\d)0200\s*(?:UTC|Z)\b"], [r"(?<![\d.])90" + _MIN]],
    "W02.k10": [[r"(?<![\d:])0?2:00(?![\d:])", r"(?<!\d)0200\s*(?:UTC|Z)\b"], [r"(?<![\d.])90" + _MIN],
                [r"(?<![\d.])40" + _MIN]],                                      # 02:00 + 90 min - 40 min
    "W02.k11": [[_N.format("135")], [_N.format("48")], [_N.format("22")]],     # 135 + 48 + 22 = 205
}
# W01's and W02's own work orders relied on the (cut) last message, which listed the contents and
# gave the format rules; these keep only the format rules. W03 and W04 keep their own.
PILOT_WORK_ORDERS = {
    "W01": ("Write the production rollout config for herald-dispatch as one YAML document. The rollout "
            "controller accepts only literal values, so work out any value defined by a rule instead of "
            "writing the rule."),
    "W02": ("Write the cutover runbook for the us-east invoices-db Postgres upgrade as one markdown checklist "
            "of ordered steps. Give an absolute time for every fixed time or deadline."),
}
PILOT_ORDER = ("W01", "W02", "W03", "W04")
PILOT_FINAL_REQUEST = ("Dana: Sam, all four write-ups from these threads are yours this week: the rollout "
                       "config, the cutover runbook, the paging policy and the rate-limit policy.")
PILOT_ID = "M01-four-artifact-pilot"


def short(task_id: str) -> str:
    return task_id.split("-")[0]


def cut_last_message(prose: str) -> str:
    """The thread without its last message (``work_order.last_message``)."""
    last = wo.last_message(prose)
    i = prose.rfind(last) if last else -1
    return prose[:i].rstrip() if i > 0 else prose


def collisions(tasks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Checks of task A whose patterns match task B's thread or reference artifact."""
    out = []
    for a in tasks:
        for b in tasks:
            if a is b:
                continue
            for c in a["checks"]:
                where = [w for w, text in (("thread", b["prose"]), ("reference", b.get("reference_artifact", "")))
                         if wo.first_match(c["any_of"], text) is not None]
                if where:
                    out.append({"check": f"{short(a['id'])}.{c['id']}", "kind": c["kind"], "on": short(b["id"]),
                                "where": where})
    return out


def combined_work_order(work_orders: list[str]) -> str:
    items = " ".join(f"({i}) {w.strip()}" for i, w in enumerate(work_orders, 1))
    return (f"Write {len(work_orders)} artifacts: {items} Put each artifact in its own block, starting with "
            f"its marker line on its own ({MARKER.format(n=1)}, {MARKER.format(n=2)} and so on), in that order.")


def merge(tasks: list[dict[str, Any]], final_request: str, work_orders: list[str] | None = None,
          cut_last: frozenset[str] = frozenset(), merged_id: str | None = None) -> dict[str, Any]:
    """One task from several. ``cut_last``: short ids whose own last message is removed first.

    ``work_orders`` (one per task, default: each task's own) are joined by ``combined_work_order``.
    ``final_request`` must be a ``Name: ...`` line; it becomes the merged thread's last message."""
    if not re.match(r"^[A-Z][\w .'()-]{0,40}:\s", final_request):
        raise ValueError("final_request must be one 'Name: text' message")
    parts, checks, refs = [], [], []
    for i, t in enumerate(tasks, 1):
        prose = t["prose"].strip()
        if short(t["id"]) in cut_last:
            prose = cut_last_message(prose)
        parts.append(prose)
        refs.append(f"{MARKER.format(n=i)}\n{t.get('reference_artifact', '').strip()}")
        for c in t["checks"]:
            checks.append({**c, "id": f"{short(t['id'])}.{c['id']}", "source": t["id"], "artifact": i})
    wos = work_orders or [t["work_order"] for t in tasks]
    if len(wos) != len(tasks):
        raise ValueError("one work order per task")
    spans, pos = [], 0
    for p in parts:
        spans.append([pos, pos + len(p)])
        pos += len(p) + 2
    return {"id": merged_id or "+".join(short(t["id"]) for t in tasks),
            "prose": "\n\n".join(parts) + "\n\n" + final_request.strip() + "\n",
            "work_order": combined_work_order(wos), "reference_artifact": "\n\n".join(refs) + "\n",
            "checks": checks, "sources": [t["id"] for t in tasks], "spans": spans}


def with_inputs(task: dict[str, Any], added: dict[str, list[list[str]]]) -> dict[str, Any]:
    """A copy of ``task`` whose derived checks named in ``added`` (``W01.k13``) get those inputs.

    Refuses to overwrite inputs, to add them to a check that is not derived and required, or to
    add a pattern list that matches nothing in the task's own thread."""
    t = copy.deepcopy(task)
    by_id = {f"{short(t['id'])}.{c['id']}": c for c in t["checks"]}
    for cid, inputs in added.items():
        if not cid.startswith(short(t["id"]) + "."):
            continue
        c = by_id.get(cid)
        if c is None or c["kind"] != "required" or "derived" not in c.get("tags", []):
            raise ValueError(f"{cid}: inputs go only on derived required checks")
        if c.get("inputs"):
            raise ValueError(f"{cid}: already has inputs")
        dead = [i for i, pats in enumerate(inputs) if wo.first_match(pats, t["prose"]) is None]
        if dead:
            raise ValueError(f"{cid}: inputs {dead} match nothing in the thread")
        c["inputs"] = copy.deepcopy(inputs)
    return t


def source_parts(merged: dict[str, Any]) -> list[dict[str, Any]]:
    """Each source of a merged task as a pseudo-task: its own thread span, its own checks (original
    ids), its own reference block, and the merged work order."""
    refs = split_reply(merged["reference_artifact"], len(merged["sources"])) or [""] * len(merged["sources"])
    out = []
    for i, (sid, (lo, hi)) in enumerate(zip(merged["sources"], merged["spans"]), 1):
        checks = [{k: v for k, v in c.items() if k not in ("source", "artifact")} | {"id": c["id"].split(".", 1)[1]}
                  for c in merged["checks"] if c["artifact"] == i]
        out.append({"id": sid, "prose": merged["prose"][lo:hi], "work_order": merged["work_order"],
                    "reference_artifact": refs[i - 1], "checks": checks})
    return out


def merged_limits(n: int) -> dict[str, Any]:
    """v2's size limits scaled to ``n`` sources. Content rules stay per source (``validate_merged``)."""
    v2 = wo.V2_SPEC
    return {"words": (n * v2["words"][0], n * v2["words"][1]), "checks": (n * v2["checks"][0], n * v2["checks"][1]),
            "work_order_max_words": n * v2["work_order_max_words"] + 40,
            "last_message_max_words": v2["last_message_max_words"]}


def validate_merged(merged: dict[str, Any]) -> list[str]:
    """A merged task's rules.

    Per source, on its own thread span and reference block: every v2 content rule (evidence,
    patterns, reference passes its checks, traps match, derived inputs, changed/superseded pairs,
    the minimum mix), and no required pattern in the merged work order. Merged: v2 size limits
    times the number of sources, and the merged thread's last message is short and states no
    required value of any source."""
    n = len(merged.get("sources", []))
    if n < 2 or len(merged.get("spans", [])) != n:
        return [f"{merged.get('id')}: needs two or more sources with spans"]
    lim = merged_limits(n)
    issues = []
    if split_reply(merged["reference_artifact"], n) is None:
        issues.append(f"{merged['id']}: reference artifact is not {n} marked blocks")
    per_source = {**wo.V2_SPEC, "words": (0, 10 ** 9), "work_order_max_words": lim["work_order_max_words"],
                  "last_message_max_words": 0}
    for part in source_parts(merged):
        issues += wo.validate_task(part, per_source)
    words = len(merged["prose"].split())
    if not lim["words"][0] <= words <= lim["words"][1]:
        issues.append(f"{merged['id']}: thread has {words} words, want {lim['words'][0]} to {lim['words'][1]}")
    if not lim["checks"][0] <= len(merged["checks"]) <= lim["checks"][1]:
        issues.append(f"{merged['id']}: {len(merged['checks'])} checks, want {lim['checks'][0]} to {lim['checks'][1]}")
    if len(merged["work_order"].split()) > lim["work_order_max_words"]:
        issues.append(f"{merged['id']}: work order has {len(merged['work_order'].split())} words")
    last = wo.last_message(merged["prose"])
    if len(last.split()) > lim["last_message_max_words"]:
        issues.append(f"{merged['id']}: last message has {len(last.split())} words, "
                      f"want at most {lim['last_message_max_words']}")
    leaked = [c["id"] for c in merged["checks"] if c["kind"] == "required" and wo.first_match(c["any_of"], last)]
    if leaked:
        issues.append(f"{merged['id']}: last message states required values {leaked}")
    if len({c["id"] for c in merged["checks"]}) != len(merged["checks"]):
        issues.append(f"{merged['id']}: duplicate check id")
    return issues


def fidelity_exclusions(merged: dict[str, Any]) -> dict[str, list[str]]:
    """Required checks a whole-handoff fidelity measure cannot attribute to their own task.

    A check is excluded if its value patterns, or (derived checks) any of its input pattern lists,
    match another source's thread span or reference block: a handoff that carries the other
    task's facts would then credit it. Value -> reasons."""
    parts = source_parts(merged)
    out: dict[str, list[str]] = {}
    for c in merged["checks"]:
        if c["kind"] != "required":
            continue
        for j, other in enumerate(parts, 1):
            if j == c["artifact"]:
                continue
            for where, text in (("thread", other["prose"]), ("reference", other["reference_artifact"])):
                if wo.first_match(c["any_of"], text) is not None:
                    out.setdefault(c["id"], []).append(f"value on {short(other['id'])} {where}")
                for i, pats in enumerate(c.get("inputs") or []):
                    if wo.first_match(pats, text) is not None:
                        out.setdefault(c["id"], []).append(f"inputs[{i}] on {short(other['id'])} {where}")
    return out


def build_pilot() -> dict[str, Any]:
    """The EXP-0018 task file (deterministic): W01-W04, last messages cut, one final request."""
    tasks = {short(t["id"]): t for p in SOURCES for t in wo.load_tasks(p)}
    ordered = [with_inputs(tasks[s], ADDED_INPUTS) for s in PILOT_ORDER]
    wos = [PILOT_WORK_ORDERS.get(s, tasks[s]["work_order"]) for s in PILOT_ORDER]
    merged = merge(ordered, PILOT_FINAL_REQUEST, wos, cut_last=frozenset(PILOT_ORDER), merged_id=PILOT_ID)
    merged["source_files"] = {str(p.relative_to(BENCH.parent.parent)): hashlib.sha256(p.read_bytes()).hexdigest()
                              for p in SOURCES}
    merged["fidelity_excluded"] = fidelity_exclusions(merged)
    return {"schema": wo.SCHEMA, "tasks": [merged]}


def dumps(obj: Any) -> str:
    return json.dumps(obj, indent=1, ensure_ascii=False) + "\n"


def split_reply(text: str, n: int) -> list[str] | None:
    """The blocks under markers 1..n, in order; None if a marker is missing, repeated or out of order."""
    ms = list(_MARKER_RE.finditer(text or ""))
    if [int(m.group(1)) for m in ms] != list(range(1, n + 1)):
        return None
    return [text[m.end():ms[i + 1].start() if i + 1 < len(ms) else len(text)] for i, m in enumerate(ms)]


def check_reply(merged: dict[str, Any], text: str) -> tuple[list[dict[str, Any]], bool]:
    """Score every check on its own artifact block. Returns (results, segmented).

    A reply that cannot be split is scored on the whole text with ``segmented`` False, so the
    caller's pre-registered rule decides how to count it (a format failure, or whole-text
    scores with collisions flagged)."""
    blocks = split_reply(text, len(merged["sources"]))
    out = []
    for c in merged["checks"]:
        scope = blocks[c["artifact"] - 1] if blocks is not None else (text or "")
        hit = wo.first_match(c["any_of"], scope)
        passed = hit is not None if c["kind"] == "required" else hit is None
        out.append({"id": c["id"], "kind": c["kind"], "tags": c.get("tags", []), "source": c["source"],
                    "passed": passed, "match": hit})
    return out, blocks is not None


def report(tasks: list[dict[str, Any]]) -> str:
    lines = []
    for t in tasks:
        req = [c for c in t["checks"] if c["kind"] == "required"]
        der = [c for c in req if "derived" in c.get("tags", [])]
        lines.append(f"{t['id']}: {len(t['prose'].split())} words, {len(t['checks'])} checks, {len(req)} required "
                     f"({len(der)} derived, {sum(bool(c.get('inputs')) for c in der)} with inputs)")
        lines.append(f"  v2 as-is: {wo.validate_task(t, wo.V2_SPEC) or 'ok'}")
        cut = cut_last_message(t["prose"])
        if cut != t["prose"].strip():
            issues = wo.validate_task({**t, "prose": cut}, wo.V2_SPEC)
            unstated = [c["id"] for c in req if "derived" not in c.get("tags", [])
                        and wo.first_match(c["any_of"], cut) is None]
            lines.append(f"  v2 without its last message: {issues or 'ok'}")
            lines.append(f"  non-derived required values stated only in the last message: {unstated or 'none'}")
    lines.append("collisions (A's check matching B's thread or reference artifact):")
    for c in collisions(tasks):
        lines.append(f"  {c['check']} ({c['kind']}) on {c['on']}: {', '.join(c['where'])}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--report", action="store_true", help="v2 rules per source task, and cross-task collisions")
    ap.add_argument("--build", type=Path, default=None, help="write the EXP-0018 pilot task file here")
    ap.add_argument("--validate", type=Path, default=None, help="validate a merged task file")
    a = ap.parse_args(argv)
    if a.report:
        print(report([t for p in SOURCES for t in wo.load_tasks(p)]))
    if a.build:
        text = dumps(build_pilot())
        a.build.parent.mkdir(parents=True, exist_ok=True)
        a.build.write_text(text, encoding="utf-8")
        print(json.dumps({"out": str(a.build), "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()}))
    if a.validate:
        rc = 0
        for t in wo.load_tasks(a.validate):
            issues = validate_merged(t)
            req = [c for c in t["checks"] if c["kind"] == "required"]
            excl = fidelity_exclusions(t)
            print(json.dumps({"id": t["id"], "ok": not issues, "issues": issues,
                              "words": len(t["prose"].split()), "checks": len(t["checks"]), "required": len(req),
                              "work_order_words": len(t["work_order"].split()),
                              "last_message": wo.last_message(t["prose"]),
                              "fidelity_excluded": excl, "fidelity_scored": len(req) - len(excl),
                              "stored_exclusions_match": t.get("fidelity_excluded") == excl}, indent=1))
            rc = rc or (2 if issues or t.get("fidelity_excluded") != excl else 0)
        return rc
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
