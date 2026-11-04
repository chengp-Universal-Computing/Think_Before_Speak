"""EXP-0031: the pre-declared check of stale TBS handoffs, applied to every tbs-received session.

EXP-0022's heuristic (`wrote_tbs_handoff`) counts a sender as having rebuilt handoff.json only if
it saw one of two things:
- a shell command that names handoff.json together with `compose` or `build_handoff`;
- a Write of handoff.json.

Helpers named like `orchestrator/state/s28_handoff.py` escape it. This check is direct.

A receiver's packet is *fresh* if two things hold:
- its delivered handoff starts with "# TBS Packet: <intent>" (render_markdown's title line);
- <intent> equals an intent its sender passed to compose. That is either the first argument after
  `compose` in one of the sender's shell commands, or the INTENT constant of a helper under
  orchestrator/state/ that one of the sender's shell commands ran (the helper's current file).

Prints booleans, counts and sha256 hashes only; no handoff text.

    python3 -m research.experiments.exp_0031_stale_check --cycle 2
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import shlex
import subprocess
import sys
from pathlib import Path
from typing import Any

from research.experiments import exp_0022 as x22

REPO = Path(__file__).resolve().parents[2]
TITLE = "# TBS Packet: "
COMPOSE = re.compile(r"\bcompose\s+")
HELPER = re.compile(r"python3?\s+(orchestrator/state/[\w.-]+\.py)")


def helper_intents(source: str) -> list[str]:
    """String values assigned to a module-level-or-nested name INTENT, where literal."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "INTENT" for t in node.targets):
            try:
                value = ast.literal_eval(node.value)
            except (ValueError, TypeError, SyntaxError, MemoryError, RecursionError):
                continue
            if isinstance(value, str):
                out.append(value)
    return out


def helpers_run(rows: list[dict[str, Any]], repo: Path) -> list[str]:
    """Repository paths of the orchestrator/state helpers the session's shell commands ran."""
    seen: list[str] = []
    for c in x22.tool_calls(rows):
        if c["name"] == "Bash":
            for m in HELPER.finditer(str(c["input"].get("command") or "")):
                if m.group(1) not in seen and (repo / m.group(1)).exists():
                    seen.append(m.group(1))
    return seen


def compose_intents(rows: list[dict[str, Any]], repo: Path) -> list[str]:
    """Every intent the session passed to compose, from its shell commands and the helpers they ran."""
    out = []
    for c in x22.tool_calls(rows):
        if c["name"] != "Bash":
            continue
        cmd = str(c["input"].get("command") or "")
        for m in COMPOSE.finditer(cmd):
            try:
                tokens = shlex.split(cmd[m.end():])
            except ValueError:
                continue
            if tokens:
                out.append(tokens[0])
        for m in HELPER.finditer(cmd):
            path = repo / m.group(1)
            if path.exists():
                out += helper_intents(path.read_text(encoding="utf-8"))
    return out


def delivered_intent(handoff: str | None) -> str | None:
    if not handoff:
        return None
    first = handoff.splitlines()[0]
    return first[len(TITLE):] if first.startswith(TITLE) else None


def rows_for(repo: Path, transcripts: Path, n: int) -> list[dict[str, Any]]:
    rec = json.loads((repo / "orchestrator/state/sessions" / f"session_{n:04d}.json").read_text(encoding="utf-8"))
    path = transcripts / f"{rec['session_id']}.jsonl"
    return x22.read_jsonl(path) if path.exists() else []


def check(repo: Path, transcripts: Path, cycle: int, sessions: list[int]) -> list[dict[str, Any]]:
    ledger = {e["session"]: e for e in x22.read_jsonl(repo / "orchestrator/token_ledger/ledger.jsonl")
              if e.get("cycle") == cycle}
    out = []
    for n in sessions:
        if ledger[n]["mode"] != "tbs":
            continue
        _, handoff = x22.extract_handoff(x22.first_prompt(rows_for(repo, transcripts, n)) or "")
        sender_rows = rows_for(repo, transcripts, n - 1)
        intents = compose_intents(sender_rows, repo)
        got = delivered_intent(handoff)
        out.append({"session": n, "sender": n - 1,
                    "heuristic_saw_rebuild": x22.wrote_tbs_handoff(sender_rows),
                    "title_found": got is not None, "sender_intents": len(intents),
                    "fresh": got is not None and got in intents,
                    "delivered_intent_sha256": x22.sha256_text(got) if got is not None else None,
                    "helpers": {p: x22.sha256_file(repo / p) for p in helpers_run(sender_rows, repo)}})
    return out


def sources(repo: Path, transcripts: Path, sessions: list[int]) -> dict[str, Any]:
    """HEAD, the ledger and every receiver's and sender's session record and transcript, by sha256."""
    out: dict[str, Any] = {"head": subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"],
                                                  capture_output=True, text=True).stdout.strip(),
                           "code": x22.sha256_file(Path(__file__)),
                           "ledger": x22.sha256_file(repo / "orchestrator/token_ledger/ledger.jsonl"),
                           "sessions": {}}
    for n in sorted({m for s in sessions for m in (s - 1, s)}):
        rec_path = repo / "orchestrator/state/sessions" / f"session_{n:04d}.json"
        if rec_path.exists():
            rec = json.loads(rec_path.read_text(encoding="utf-8"))
            out["sessions"][str(n)] = {"record": x22.sha256_file(rec_path),
                                       "transcript": x22.sha256_file(transcripts / f"{rec['session_id']}.jsonl")}
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m research.experiments.exp_0031_stale_check")
    ap.add_argument("--cycle", type=int, default=2)
    ap.add_argument("--sessions", help="sessions, e.g. 25-35 (default: every ledger session of the cycle)")
    ap.add_argument("--transcripts", help="transcript directory (default: Claude Code's for this repo)")
    ap.add_argument("--out", help="write results JSON here")
    a = ap.parse_args(argv)
    sessions = x22.parse_sessions(a.sessions) if a.sessions else x22.cycle_sessions(REPO, a.cycle)
    transcripts = Path(a.transcripts) if a.transcripts else x22.transcript_dir(REPO)
    rows = check(REPO, transcripts, a.cycle, sessions)
    text = json.dumps({"experiment": "EXP-0031", "check": "stale_tbs", "cycle": a.cycle, "rows": rows,
                       "sources": sources(REPO, transcripts, sessions)}, indent=1, sort_keys=True)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
