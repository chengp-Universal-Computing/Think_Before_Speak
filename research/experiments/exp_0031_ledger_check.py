"""EXP-0031 supplement (descriptive, not registered): do the ledger's tokens and turns cover the
whole session?

For each session it compares two sources:
- the ledger row: A1 total tokens, A2 output tokens, A5 turns and dollars;
- the session's main-thread transcript: every API message counted once by its id, all four token
  types, and output tokens. Subagents are in separate files and are not counted.

It also counts how many times the session was re-invoked after its first prompt, that is the user
rows that carry a background-task notification. Prints and writes derived numbers only.

    python3 -m research.experiments.exp_0031_ledger_check --cycle 2 --out research/experiments/EXP-0031/ledger_check.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from research.experiments import exp_0022 as x22

REPO = Path(__file__).resolve().parents[2]
NOTIFICATION = "<task-notification>"


def user_text(row: dict[str, Any]) -> str:
    c = (row.get("message") or {}).get("content")
    if isinstance(c, list):
        return "\n".join(str(x.get("text", "")) for x in c if isinstance(x, dict) and x.get("type") == "text")
    return c if isinstance(c, str) else ""


def session_check(rows: list[dict[str, Any]], ledger_row: dict[str, Any]) -> dict[str, Any]:
    msgs = x22.api_messages(rows)
    usage = ledger_row.get("usage") or {}
    t_total = sum(sum(int(u.get(k) or 0) for k in x22.TOKEN_FIELDS) for _, u in msgs)
    t_output = sum(int(u.get("output_tokens") or 0) for _, u in msgs)
    l_total = sum(int(usage.get(k) or 0) for k in x22.TOKEN_FIELDS)
    reinvoked = sum(1 for r in rows if r.get("type") == "user" and not r.get("isSidechain")
                    and NOTIFICATION in user_text(r))
    return {"ledger_total_tokens": l_total, "ledger_output_tokens": int(usage.get("output_tokens") or 0),
            "ledger_turns": int(ledger_row.get("num_turns") or 0),
            "ledger_cost_usd": round(float(ledger_row.get("cost_usd") or 0), 4),
            "transcript_total_tokens": t_total, "transcript_output_tokens": t_output,
            "transcript_api_messages": len(msgs),
            "ledger_share_of_transcript_tokens": round(l_total / t_total, 4) if t_total else None,
            "notification_reinvocations": reinvoked}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m research.experiments.exp_0031_ledger_check")
    ap.add_argument("--cycle", type=int, default=2)
    ap.add_argument("--sessions", help="sessions, e.g. 25-35 (default: every ledger session of the cycle)")
    ap.add_argument("--transcripts", help="transcript directory (default: Claude Code's for this repo)")
    ap.add_argument("--out", help="write results JSON here")
    a = ap.parse_args(argv)
    sessions = x22.parse_sessions(a.sessions) if a.sessions else x22.cycle_sessions(REPO, a.cycle)
    transcripts = Path(a.transcripts) if a.transcripts else x22.transcript_dir(REPO)
    ledger_path = REPO / "orchestrator/token_ledger/ledger.jsonl"
    ledger = {e["session"]: e for e in x22.read_jsonl(ledger_path) if e.get("cycle") == a.cycle}
    out: dict[str, Any] = {"experiment": "EXP-0031", "check": "ledger_coverage", "cycle": a.cycle,
                           "sessions": {}, "sources": {"ledger": x22.sha256_file(ledger_path),
                                                       "code": x22.sha256_file(Path(__file__)), "transcripts": {}}}
    for n in sessions:
        rec = json.loads((REPO / "orchestrator/state/sessions" / f"session_{n:04d}.json").read_text(encoding="utf-8"))
        tpath = transcripts / f"{rec['session_id']}.jsonl"
        rows = x22.read_jsonl(tpath) if tpath.exists() else []
        out["sessions"][str(n)] = {"mode": ledger[n]["mode"], **session_check(rows, ledger[n])}
        out["sources"]["transcripts"][str(n)] = x22.sha256_file(tpath)
    # The registered summaries and flag rule, applied (unregistered) to the transcript's token counts.
    rows_t = [{"session": int(n), "mode": s["mode"], "T1_total_tokens": s["transcript_total_tokens"],
               "T2_output_tokens": s["transcript_output_tokens"], "T3_api_messages": s["transcript_api_messages"]}
              for n, s in out["sessions"].items()]
    pairs_by_name = x22.pairings(r["session"] for r in rows_t)
    out["transcript_rule"] = {}
    for metric in ("T1_total_tokens", "T2_output_tokens", "T3_api_messages"):
        summ = x22.mode_summary(rows_t, metric)
        pc = {name: x22.pair_counts(rows_t, metric, pairs) for name, pairs in pairs_by_name.items()}
        out["transcript_rule"][metric] = {"by_mode": summ, "pairs": pc, "rule": x22.flag(summ, pc)}
    text = json.dumps(out, indent=1, sort_keys=True)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(text + "\n", encoding="utf-8")
    print("| Session | Mode | Ledger tokens (M) | Transcript tokens (M) | Ledger share | Ledger turns | "
          "API messages | Re-invocations | USD |")
    print("|---|---|---|---|---|---|---|---|---|")
    for n, s in out["sessions"].items():
        share = s["ledger_share_of_transcript_tokens"]
        print(f"| {n} | {s['mode']} | {s['ledger_total_tokens'] / 1e6:.2f} | {s['transcript_total_tokens'] / 1e6:.2f} | "
              f"{'-' if share is None else format(share, '.3f')} | {s['ledger_turns']} | {s['transcript_api_messages']} | "
              f"{s['notification_reinvocations']} | {s['ledger_cost_usd']:.2f} |")
    for metric, a in out["transcript_rule"].items():
        t, nl = a["by_mode"]["tbs"], a["by_mode"]["nl"]
        p1, p2 = a["pairs"]["P1"], a["pairs"]["P2"]
        print(f"{metric}: tbs median {t['median']} (mean {t['mean']}), nl median {nl['median']} (mean {nl['mean']}); "
              f"P1 {p1['tbs_lower']}/{p1['tbs_higher']}/{p1['tied']}, P2 {p2['tbs_lower']}/{p2['tbs_higher']}/{p2['tied']}; "
              f"flagged {a['rule']['flagged']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
