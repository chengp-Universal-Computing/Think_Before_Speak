"""Multi-artifact work-order tasks built from frozen single-artifact tasks (ADR-0003, EXP-0018 prep).

A merged task puts several work-order threads one after another and ends them with one short final
request. Every check is reused unchanged under a task-prefixed id (``W03.k5``). Each check
remembers its source task and artifact number. A receiver must write each artifact in its own
block under a marker line (``=== ARTIFACT 1 ===``), and a source task's checks are scored only
on its own block. That matters because task A's patterns can match task B's values: see
``collisions``, and the table in ADR-0003's addendum.

    python3 -m research.benchmarks.multi_artifact --report    # v2 rules per task, and collisions
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path
from typing import Any

from research.benchmarks import work_order as wo

BENCH = Path(__file__).parent
SOURCES = (BENCH / "work_order_pilot" / "tasks.json", BENCH / "work_order_pilot2" / "tasks.json")
MARKER = "=== ARTIFACT {n} ==="
_MARKER_RE = re.compile(r"^\s*=== ARTIFACT (\d+) ===\s*$", re.M)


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
    return {"id": merged_id or "+".join(short(t["id"]) for t in tasks),
            "prose": "\n\n".join(parts) + "\n\n" + final_request.strip() + "\n",
            "work_order": combined_work_order(wos), "reference_artifact": "\n\n".join(refs) + "\n",
            "checks": checks, "sources": [t["id"] for t in tasks]}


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
    a = ap.parse_args(argv)
    if a.report:
        print(report([t for p in SOURCES for t in wo.load_tasks(p)]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
