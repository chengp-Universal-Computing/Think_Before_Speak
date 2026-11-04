"""Complete per-session usage, from each runner session's own CLI cost state.

A ledger row (`orchestrator/token_ledger/ledger.jsonl`) holds the CLI result's `usage` and
`total_cost_usd`, as `orchestrator/agent.py` parses them. Session 14 found two gaps in `usage`:
- it never includes the session's subagents (Agent tool);
- when a session emits more than one result (`result_index` > 0), `parse_output` keeps the
  last one, and its `usage` and `num_turns` cover only the last segment.

`total_cost_usd` is cumulative and complete.

Each session's local transcript (`~/.claude/projects/<project>/<session_id>.jsonl`) holds a
`cost-state` event with the CLI's cumulative `modelUsage` per model and `totalCostUSD`. This
module reads it and writes derived numbers only, with each transcript's sha256. It writes no
transcript text. Token totals count input, output, cache-creation and cache-read tokens, as the
ledger does (`orchestrator/ledger.py`). `thinkingTokens` is reported apart and is not added.

    python3 -m research.experiments.session_usage --out orchestrator/token_ledger/cost_state_audit.json
    python3 -m research.experiments.session_usage --check orchestrator/token_ledger/cost_state_audit.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
LEDGER = REPO / "orchestrator/token_ledger/ledger.jsonl"
SESSIONS = REPO / "orchestrator/state/sessions"
MODEL_FIELDS = ("inputTokens", "outputTokens", "cacheReadInputTokens", "cacheCreationInputTokens")
LEDGER_FIELDS = ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")
COST_TOLERANCE = 1e-6


def projects_dir(repo: Path = REPO) -> Path:
    """Claude Code keeps a project's transcripts under its path with non-alphanumerics as '-'."""
    return Path.home() / ".claude/projects" / re.sub(r"[^A-Za-z0-9]", "-", str(repo))


def cost_state(transcript: Path) -> dict[str, Any] | None:
    """The last `cost-state` event of a transcript, or None."""
    found = None
    with open(transcript, encoding="utf-8") as f:
        for line in f:
            if '"cost-state"' not in line:
                continue
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(ev, dict) and ev.get("type") == "cost-state":
                found = ev
    return found


def transcript_messages(transcript: Path) -> list[dict[str, int]]:
    """Per-message usage of a transcript's assistant messages, in order, one per message id.

    A message with several content blocks is written as several lines with the same id; the
    last line's usage is kept.
    """
    order: list[str] = []
    usage: dict[str, dict[str, int]] = {}
    with open(transcript, encoding="utf-8") as f:
        for n, line in enumerate(f):
            if '"assistant"' not in line:
                continue
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            msg = ev.get("message") if isinstance(ev, dict) else None
            if ev.get("type") != "assistant" or not isinstance(msg, dict) or not isinstance(msg.get("usage"), dict):
                continue
            mid = str(msg.get("id") or f"line-{n}")
            if mid not in usage:
                order.append(mid)
            usage[mid] = {k: int(msg["usage"].get(k) or 0) for k in LEDGER_FIELDS}
    return [usage[m] for m in order]


def last_messages_matching(messages: list[dict[str, int]], target: dict[str, Any]) -> int | None:
    """The smallest m whose last m messages sum, field by field, to `target`; None if none does."""
    want = {k: int(target.get(k) or 0) for k in LEDGER_FIELDS}
    acc = dict.fromkeys(LEDGER_FIELDS, 0)
    for m, u in enumerate(reversed(messages), 1):
        for k in LEDGER_FIELDS:
            acc[k] += u[k]
        if acc == want:
            return m
    return None


def model_tokens(usage: dict[str, Any]) -> int:
    return sum(int(usage.get(k) or 0) for k in MODEL_FIELDS)


def ledger_tokens(usage: dict[str, Any]) -> int:
    return sum(int(usage.get(k) or 0) for k in LEDGER_FIELDS)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def audit_session(row: dict[str, Any], session: dict[str, Any], transcript: Path | None) -> dict[str, Any]:
    out: dict[str, Any] = {
        "session": row["session"], "cycle": row.get("cycle"), "mode": row.get("mode"),
        "ledger_tokens": ledger_tokens(row.get("usage") or {}),
        "ledger_cost_usd": round(float(row.get("cost_usd") or 0.0), 6),
        "ledger_num_turns": row.get("num_turns"),
    }
    m = re.search(r'result_index\\?"\s*:\s*(\d+)', str(session.get("stdout_tail") or ""))
    out["result_index"] = int(m.group(1)) if m else None
    state = cost_state(transcript) if transcript and transcript.exists() else None
    if state is None:
        out["cost_state"] = None
        return out
    by_model = {name: {"tokens": model_tokens(u), "output_tokens": int(u.get("outputTokens") or 0),
                       "thinking_tokens": int(u.get("thinkingTokens") or 0),
                       "cost_usd": round(float(u.get("costUSD") or 0.0), 6)}
                for name, u in sorted((state.get("modelUsage") or {}).items())}
    total = sum(v["tokens"] for v in by_model.values())
    cost = float(state.get("totalCostUSD") or 0.0)
    out["cost_state"] = {
        "tokens": total, "cost_usd": round(cost, 6), "models": by_model,
        "transcript_sha256": sha256(transcript),
    }
    out["missing_from_ledger_tokens"] = total - out["ledger_tokens"]
    out["cost_matches_ledger"] = abs(cost - float(row.get("cost_usd") or 0.0)) <= COST_TOLERANCE
    messages = transcript_messages(transcript)
    subagents = sorted((transcript.parent / transcript.stem / "subagents").glob("*.jsonl"))
    sub_tokens = sum(sum(u.values()) for f in subagents for u in transcript_messages(f))
    out["transcripts"] = {
        "main_messages": len(messages),
        "main_tokens": sum(sum(u.values()) for u in messages),
        "subagent_files": len(subagents),
        "subagent_tokens": sub_tokens,
        "subagent_sha256": [sha256(f) for f in subagents],
        "ledger_equals_last_messages": last_messages_matching(messages, row.get("usage") or {}),
    }
    out["transcripts_match_cost_state"] = out["transcripts"]["main_tokens"] + sub_tokens == total
    return out


def build(ledger: Path = LEDGER, sessions_dir: Path = SESSIONS, projects: Path | None = None) -> dict[str, Any]:
    projects = projects or projects_dir()
    rows = [json.loads(line) for line in ledger.read_text(encoding="utf-8").splitlines() if line.strip()]
    entries = []
    for row in rows:
        sfile = sessions_dir / f"session_{int(row['session']):04d}.json"
        session = json.loads(sfile.read_text(encoding="utf-8")) if sfile.exists() else {}
        sid = session.get("session_id")
        entries.append(audit_session(row, session, projects / f"{sid}.jsonl" if sid else None))
    return {"schema": "tbs.cost_state_audit/0.1", "sessions": entries, "totals": totals(entries)}


def totals(entries: list[dict[str, Any]]) -> dict[str, Any]:
    have = [e for e in entries if e.get("cost_state")]
    return {
        "sessions": len(entries), "with_cost_state": len(have),
        "ledger_tokens": sum(e["ledger_tokens"] for e in entries),
        "ledger_cost_usd": round(sum(e["ledger_cost_usd"] for e in entries), 6),
        "cost_state_tokens": sum(e["cost_state"]["tokens"] for e in have),
        "cost_state_cost_usd": round(sum(e["cost_state"]["cost_usd"] for e in have), 6),
        "missing_from_ledger_tokens": sum(e["missing_from_ledger_tokens"] for e in have),
        "subagent_tokens": sum(e["transcripts"]["subagent_tokens"] for e in have),
        "earlier_segment_tokens": sum(e["transcripts"]["main_tokens"] - e["ledger_tokens"] for e in have),
        "sessions_cost_matches_ledger": sum(1 for e in have if e["cost_matches_ledger"]),
        "sessions_transcripts_match_cost_state": sum(1 for e in have if e["transcripts_match_cost_state"]),
        "sessions_with_more_than_one_result": [e["session"] for e in entries if (e.get("result_index") or 0) > 0],
    }


def check(record: dict[str, Any]) -> list[str]:
    """Internal consistency of a written record. Empty means consistent."""
    problems = []
    for e in record["sessions"]:
        cs = e.get("cost_state")
        if not cs:
            problems.append(f"session {e['session']}: no cost state")
            continue
        if sum(v["tokens"] for v in cs["models"].values()) != cs["tokens"]:
            problems.append(f"session {e['session']}: model tokens do not sum to the total")
        if cs["tokens"] - e["ledger_tokens"] != e["missing_from_ledger_tokens"]:
            problems.append(f"session {e['session']}: missing_from_ledger_tokens is wrong")
        if e["missing_from_ledger_tokens"] < 0:
            problems.append(f"session {e['session']}: the ledger has more tokens than the cost state")
        if not e["cost_matches_ledger"]:
            problems.append(f"session {e['session']}: cost state ${cs['cost_usd']} != ledger ${e['ledger_cost_usd']}")
        tr = e["transcripts"]
        if (tr["main_tokens"] + tr["subagent_tokens"] == cs["tokens"]) != e["transcripts_match_cost_state"]:
            problems.append(f"session {e['session']}: transcripts_match_cost_state is wrong")
        if tr["subagent_files"] != len(tr["subagent_sha256"]):
            problems.append(f"session {e['session']}: subagent hashes do not match the file count")
    if totals(record["sessions"]) != record["totals"]:
        problems.append("totals do not match the sessions")
    return problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--out", type=Path, help="build from the local transcripts and write the record here")
    g.add_argument("--check", type=Path, help="check a written record's internal consistency")
    args = ap.parse_args(argv)
    if args.check:
        problems = check(json.loads(args.check.read_text(encoding="utf-8")))
        print("consistent" if not problems else "\n".join(problems))
        return 1 if problems else 0
    record = build()
    args.out.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    t = record["totals"]
    print(f"wrote {args.out}: {t['sessions']} sessions, ledger {t['ledger_tokens']:,} tokens "
          f"${t['ledger_cost_usd']:.2f}; cost state {t['cost_state_tokens']:,} tokens ${t['cost_state_cost_usd']:.2f}; "
          f"missing from ledger {t['missing_from_ledger_tokens']:,}")
    problems = check(record)
    print("consistent" if not problems else "\n".join(problems))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
