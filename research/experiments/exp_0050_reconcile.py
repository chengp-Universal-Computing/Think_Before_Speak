"""EXP-0050: the 48-hour run's model usage, reconstructed from the evidence into the v2 ledger format.

    python3 -m research.experiments.exp_0050_reconcile --out research/experiments/EXP-0050

No model calls. Writes derived numbers and hashes only, never transcript text:

- ``reconciliation.json``: per runner session (1 to 67) the legacy ledger row's tokens, the CLI cost
  state's cumulative tokens (CLI 2.1.317 wrote ``cost-state`` events), the transcripts' per-call sum
  (main plus subagents, one entry per message id), the calls cut off mid-stream, and the
  reconstructed figure; then the experiment calls (``call_costs``), the Claude Code transcripts in
  this project that are not runner sessions, and per-cycle totals;
- ``usage-run-976d7098.reconstructed.jsonl``: the same as ``tbs.usage-event/2`` events, so
  ``python3 -m orchestrator.usage_ledger totals`` reduces it with the runner's own code.

**The reconstruction rule.** A session's figure is its transcripts' per-call sum when that sum
equals the cost state's cumulative count (two independent aggregation paths agree). Where they
differ, both are kept and the larger is used, flagged ``conflict``: the only case is session 38,
whose transcripts hold one call that its subagent had in flight when the CLI's 10-minute
background limit stopped it (343,337 tokens, no ``stop_reason``), which the cost state never added.
Nothing is estimated; a session without evidence would be UNKNOWN (none is).

**Experiment calls** are separate ``claude -p`` processes run with ``--no-session-persistence``,
so they have no transcripts; their committed per-call rows are the only source. The drivers
recorded input tokens with cache reads and writes included and did not keep the cache fields
apart, so those rows are stored as input plus output, with a note.

The dollar figures are the CLI's list-price estimates (``total_cost_usd``), not a bill.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from orchestrator.usage_ledger import UsageLedger, make_event, total  # noqa: E402
from orchestrator.usage_sources import file_messages, projects_dir  # noqa: E402
from research.experiments import call_costs, session_usage  # noqa: E402

RUN_ID = "run-976d7098"
CYCLES = {1: range(1, 25), 2: range(25, 41), 3: range(41, 55), 4: range(55, 68)}
NON_RUNNER = ("3438583c-3cef-4499-a85b-e115168d8d63", "eff12c87-7127-402d-9956-52e16a5946be",
              "afa35d5c-8259-42f6-97e8-2b1b84e53611")


def cycle_of(n: int) -> int:
    return next(c for c, r in CYCLES.items() if n in r)


def build(out_dir: Path) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    proj = projects_dir(ROOT)
    audit = session_usage.build()
    sessions = []
    ledger_path = out_dir / f"usage-{RUN_ID}.reconstructed.jsonl"
    if ledger_path.exists():
        ledger_path.unlink()
    led = UsageLedger(ledger_path)
    for e in audit["sessions"]:
        n = e["session"]
        cs, tr = e.get("cost_state"), e.get("transcripts")
        sid = json.loads((ROOT / f"orchestrator/state/sessions/session_{n:04d}.json").read_text()).get("session_id")
        main = proj / f"{sid}.jsonl"
        files = [main] + sorted((proj / sid / "subagents").glob("*.jsonl"))
        per_file = []
        for f in files:
            msgs, cut = file_messages(f)
            per_file.append({"file": f.name, "messages": len(msgs), "tokens": sum(sum(u.values()) for u in msgs),
                             "cut_off_calls": cut, "sha256": hashlib.sha256(f.read_bytes()).hexdigest()})
        transcript_tokens = sum(x["tokens"] for x in per_file)
        cs_tokens = cs["tokens"] if cs else None
        if cs_tokens is None:
            status, figure = "unknown", None
        elif cs_tokens == transcript_tokens:
            status, figure = "agree", transcript_tokens
        else:
            status, figure = "conflict", max(cs_tokens, transcript_tokens)
        row = {"session": n, "cycle": cycle_of(n), "session_id": sid, "ledger_tokens": e["ledger_tokens"],
               "cost_state_tokens": cs_tokens, "transcript_tokens": transcript_tokens, "status": status,
               "reconstructed_tokens": figure, "result_index": e.get("result_index"),
               "subagent_files": len(files) - 1, "cut_off_calls": sum(x["cut_off_calls"] for x in per_file),
               "cost_usd_estimate": e["ledger_cost_usd"], "files": per_file}
        sessions.append(row)
        inv = f"{RUN_ID}/s{n:04d}"
        # the session's own usage (main transcript) and each subagent's, inside the session's count
        main_usage = _usage(main)
        led.append(make_event(inv, "final", kind="session", lineage_id=sid, usage=main_usage, usage_scope="self",
                              cost_usd_estimate=e["ledger_cost_usd"], source="reconstruction:transcripts",
                              notes=[f"cost state {cs_tokens}", f"ledger row {e['ledger_tokens']}", status],
                              event_id=f"{inv}/reconstructed", at="2026-11-06T00:00:00Z"))
        for f in files[1:]:
            led.append(make_event(f"{inv}/{f.stem}", "final", kind="subagent", parent_id=inv, usage=_usage(f),
                                  source="reconstruction:transcripts", event_id=f"{inv}/{f.stem}/reconstructed",
                                  at="2026-11-06T00:00:00Z"))
    calls = call_costs.tally()
    totals = led.totals()
    per_cycle = {}
    for c in CYCLES:
        rows = [s for s in sessions if s["cycle"] == c]
        per_cycle[c] = {"sessions": f"{rows[0]['session']} to {rows[-1]['session']}",
                        "ledger_tokens": sum(s["ledger_tokens"] for s in rows),
                        "reconstructed_tokens": sum(s["reconstructed_tokens"] for s in rows),
                        "cost_usd_estimate": round(sum(s["cost_usd_estimate"] for s in rows), 2)}
        p = per_cycle[c]
        p["missed_by_ledger"] = p["reconstructed_tokens"] - p["ledger_tokens"]
        p["missed_share"] = round(p["missed_by_ledger"] / p["reconstructed_tokens"], 4)
    others = []
    for sid in NON_RUNNER:
        f = proj / f"{sid}.jsonl"
        msgs, cut = file_messages(f)
        others.append({"session_id": sid, "messages": len(msgs), "tokens": sum(sum(u.values()) for u in msgs),
                       "sha256": hashlib.sha256(f.read_bytes()).hexdigest()})
    record = {
        "schema": "tbs.exp-0050-reconciliation/1", "run_id": RUN_ID,
        "sessions": sessions, "per_cycle": per_cycle,
        "all_sessions": {"ledger_tokens": sum(s["ledger_tokens"] for s in sessions),
                         "reconstructed_tokens": sum(s["reconstructed_tokens"] for s in sessions),
                         "cost_usd_estimate": round(sum(s["cost_usd_estimate"] for s in sessions), 2),
                         "agree": sum(1 for s in sessions if s["status"] == "agree"),
                         "conflict": [s["session"] for s in sessions if s["status"] == "conflict"],
                         "unknown": [s["session"] for s in sessions if s["status"] == "unknown"],
                         "with_more_than_one_result": [s["session"] for s in sessions if (s["result_index"] or 0) > 0],
                         "cut_off_calls": sum(s["cut_off_calls"] for s in sessions)},
        "v2_ledger": {"file": ledger_path.name, "sha256": hashlib.sha256(ledger_path.read_bytes()).hexdigest(),
                      "totals": totals.to_dict()},
        "experiment_calls": {"note": "input tokens include cache reads and writes as the drivers recorded them; "
                                     "the cache fields were not kept apart", "tally": calls},
        "outside_the_runner": others,
    }
    record["all_sessions"]["missed_by_ledger"] = (record["all_sessions"]["reconstructed_tokens"]
                                                  - record["all_sessions"]["ledger_tokens"])
    (out_dir / "reconciliation.json").write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
    return record


def _usage(path: Path) -> dict[str, int]:
    msgs, _ = file_messages(path)
    out = dict.fromkeys(("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"), 0)
    for u in msgs:
        for k in out:
            out[k] += u[k]
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("--out", type=Path, default=ROOT / "research/experiments/EXP-0050")
    a = ap.parse_args(argv)
    r = build(a.out)
    s = r["all_sessions"]
    print(f"sessions 1 to 67: ledger {s['ledger_tokens']:,}, reconstructed {s['reconstructed_tokens']:,}, "
          f"missed {s['missed_by_ledger']:,} ({s['missed_by_ledger'] / s['reconstructed_tokens']:.1%}); "
          f"agree {s['agree']}, conflict {s['conflict']}, unknown {s['unknown']}, cut-off calls {s['cut_off_calls']}")
    for c, p in r["per_cycle"].items():
        print(f"  cycle {c} (sessions {p['sessions']}): ledger {p['ledger_tokens']:,}, reconstructed "
              f"{p['reconstructed_tokens']:,}, missed {p['missed_share']:.1%}, USD {p['cost_usd_estimate']}")
    t = r["v2_ledger"]["totals"]
    print(f"v2 ledger reduce: {t['total_tokens']:,} tokens over {t['invocations']} invocations, complete {t['complete']}")
    print("experiment calls:", {k: r["experiment_calls"]["tally"]["total"][k] for k in ("calls", "input_tokens", "output_tokens", "cost_usd")}
          if "total" in r["experiment_calls"]["tally"] else list(r["experiment_calls"]["tally"])[:5])
    print("outside the runner:", [(o["session_id"][:8], o["tokens"]) for o in r["outside_the_runner"]])
    return 0


if __name__ == "__main__":
    sys.exit(main())
