"""Before a runner session finishes: were both handoff forms rewritten after the previous session ended?

Session 38 wrote only handoff.md, so session 39 (an odd-numbered, tbs-mode session) received
session 37's handoff.json. The runner delivers the file its parity selects, whatever its age
(ADR-0005, Review, item 1). This check is the sender's side of that.

    python3 -m research.experiments.handoff_fresh [--state orchestrator/state]

It finds the newest session record (orchestrator/state/sessions/session_NNNN.json, written when a
session ends), so while session N runs, that is session N-1's record. Each handoff file passes if:
- it exists and its modification time is after that session's `ended_at`;
- handoff.json loads as the runner loads it (`ConceptPacket.from_json`, then `render_markdown`);
- handoff.md is not empty and fits the runner's 12,000-character prose cut.

Exit 0 if both pass, 1 otherwise. Prints one line per file and no handoff text.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

STATE = Path(__file__).resolve().parents[2] / "orchestrator" / "state"
PROSE_CUT = 12000
RECORD = re.compile(r"session_(\d{4})\.json")


def previous_session(state: Path) -> tuple[int, float] | None:
    """(number, ended_at) of the newest session record, or None if there is none."""
    best = None
    for p in (state / "sessions").glob("session_*.json"):
        m = RECORD.fullmatch(p.name)
        if m and (best is None or int(m.group(1)) > best[0]):
            best = (int(m.group(1)), p)
    if best is None:
        return None
    rec = json.loads(best[1].read_text(encoding="utf-8"))
    return best[0], float(rec["ended_at"])


def check_json(path: Path) -> str | None:
    from tbs.composer import ConceptPacket
    try:
        ConceptPacket.from_json(path.read_text(encoding="utf-8")).render_markdown()
    except (ValueError, KeyError, TypeError, json.JSONDecodeError) as e:
        return f"does not load as the runner loads it: {type(e).__name__}"
    return None


def check_md(path: Path) -> str | None:
    n = len(path.read_text(encoding="utf-8"))
    if n == 0:
        return "is empty"
    if n > PROSE_CUT:
        return f"has {n} characters; the runner keeps only the first {PROSE_CUT}"
    return None


def check(state: Path) -> dict[str, Any]:
    prev = previous_session(state)
    rows = {}
    for name, content_check in (("handoff.json", check_json), ("handoff.md", check_md)):
        path = state / name
        if not path.exists():
            rows[name] = {"ok": False, "why": "missing"}
            continue
        mtime = path.stat().st_mtime
        if prev is not None and mtime <= prev[1]:
            rows[name] = {"ok": False, "why": f"not rewritten since session {prev[0]} ended"}
            continue
        problem = content_check(path)
        rows[name] = {"ok": problem is None, "why": problem or "fresh"}
    return {"previous_session": prev[0] if prev else None, "files": rows,
            "ok": all(r["ok"] for r in rows.values())}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m research.experiments.handoff_fresh")
    ap.add_argument("--state", default=str(STATE), help="the runner's state directory")
    a = ap.parse_args(argv)
    result = check(Path(a.state))
    prev = result["previous_session"]
    print(f"previous session: {prev if prev is not None else 'none recorded'}")
    for name, row in result["files"].items():
        print(f"{name}: {'ok' if row['ok'] else 'FAIL'} ({row['why']})")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
