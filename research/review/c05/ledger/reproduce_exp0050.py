"""L6/L8: re-run EXP-0050 in the clean copy and recount it independently (counts and hashes only).

    python3 research/review/c05/ledger/reproduce_exp0050.py > research/review/c05/ledger/reproduce_exp0050.out 2>&1

Part A runs the record's own builder (``research.experiments.exp_0050_reconcile.build``) from the
clean copy of bf3ad7f, writing to $TMPDIR, with the two inputs that a ``git archive`` lacks pointed
at their real, read-only locations: the 48-hour run's git-ignored session files (a symlink in the
copy) and this project's transcript store. It then compares the output with the committed files.

Part B recounts every session without the record's code: its own JSON parsing of the transcript
files (one entry per assistant message id, last line wins), the last ``cost-state`` event, the
committed legacy ledger rows, and the per-file sha256. No transcript text is printed or stored.
"""
import hashlib
import json
import os
import sys
from pathlib import Path

TMP = Path(os.environ.get("TMPDIR", "/tmp"))
TREE = TMP / "c05rev-ledger/tree"
REAL = Path("/Users/user/Think_Before_Speak")
PROJ = Path.home() / ".claude/projects/-Users-user-Think-Before-Speak"
OUT = TMP / "c05rev-ledger/exp0050_out"
F4 = ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")

link = TREE / "orchestrator/state/sessions"
if not link.exists():
    link.parent.mkdir(parents=True, exist_ok=True)
    link.symlink_to(REAL / "orchestrator/state/sessions")

sys.path.insert(0, str(TREE))
from research.experiments import exp_0050_reconcile as exp  # noqa: E402
from research.experiments import session_usage  # noqa: E402
from orchestrator import usage_ledger as ul  # noqa: E402

print("builder:", exp.__file__)
exp.projects_dir = lambda root: PROJ
session_usage.projects_dir = lambda repo=None: PROJ

# ---------------------------------------------------------------- Part A
rec = exp.build(OUT)
committed = json.loads((TREE / "research/experiments/EXP-0050/reconciliation.json").read_text())


def diff(a, b, path="", out=None):
    out = [] if out is None else out
    if type(a) is not type(b):
        out.append(f"{path}: type {type(a).__name__} != {type(b).__name__}")
    elif isinstance(a, dict):
        for k in sorted(set(a) | set(b), key=str):
            if k not in a or k not in b:
                out.append(f"{path}/{k}: only in {'rerun' if k in a else 'committed'}")
            else:
                diff(a[k], b[k], f"{path}/{k}", out)
    elif isinstance(a, list):
        if len(a) != len(b):
            out.append(f"{path}: length {len(a)} != {len(b)}")
        for i, (x, y) in enumerate(zip(a, b)):
            diff(x, y, f"{path}[{i}]", out)
    elif a != b:
        out.append(f"{path}: rerun {a!r} != committed {b!r}")
    return out


rerun = json.loads((OUT / "reconciliation.json").read_text())
d = diff(rerun, committed)
print(f"A1 reconciliation.json rerun vs committed: {len(d)} differences")
for line in d[:25]:
    print("   ", line)
h_new = hashlib.sha256((OUT / "usage-run-976d7098.reconstructed.jsonl").read_bytes()).hexdigest()
h_old = hashlib.sha256((TREE / "research/experiments/EXP-0050/usage-run-976d7098.reconstructed.jsonl").read_bytes()).hexdigest()
print("A2 reconstructed jsonl sha256 rerun", h_new[:16], "committed", h_old[:16], "equal", h_new == h_old)
s = rerun["all_sessions"]
print(f"A3 rerun: ledger {s['ledger_tokens']:,} reconstructed {s['reconstructed_tokens']:,} missed "
      f"{s['missed_by_ledger']:,} ({s['missed_by_ledger'] / s['reconstructed_tokens']:.1%}) agree {s['agree']} "
      f"conflict {s['conflict']} unknown {s['unknown']} cut-off {s['cut_off_calls']} USD {s['cost_usd_estimate']}")
for c, p in rerun["per_cycle"].items():
    print(f"   cycle {c} ({p['sessions']}): ledger {p['ledger_tokens']:,} reconstructed {p['reconstructed_tokens']:,} "
          f"missed {p['missed_share']:.1%} USD {p['cost_usd_estimate']}")
t = ul.UsageLedger(TREE / "research/experiments/EXP-0050/usage-run-976d7098.reconstructed.jsonl").totals()
tot = t.total_tokens
print(f"A4 committed jsonl reduced by the ledger code: total {tot:,} complete {t.complete} invocations {t.invocations} "
      f"usage {t.usage} cache_read share {t.usage['cache_read_input_tokens'] / tot:.1%} cost {t.cost_usd_estimate:.2f}")
kinds = {}
for e in ul.UsageLedger(TREE / "research/experiments/EXP-0050/usage-run-976d7098.reconstructed.jsonl").read()[0]:
    kinds[(e["kind"], e["usage_scope"], e["in_parent_count"])] = kinds.get((e["kind"], e["usage_scope"], e["in_parent_count"]), 0) + 1
print("   events by (kind, scope, in_parent_count):", kinds)
ec = rerun["experiment_calls"]["tally"]
print("A5 experiment calls total:", {k: ec.get("total", {}).get(k) for k in ("calls", "input_tokens", "output_tokens", "cost_usd")},
      "| tally keys:", sorted(ec)[:12])
print("A6 outside the runner:", [(o["session_id"][:8], o["messages"], o["tokens"]) for o in rerun["outside_the_runner"]])

# ---------------------------------------------------------------- Part B


def my_messages(path):
    usage, stop, order = {}, {}, []
    with open(path, "rb") as f:
        for n, raw in enumerate(f):
            try:
                ev = json.loads(raw)
            except ValueError:
                continue
            if not isinstance(ev, dict) or ev.get("type") != "assistant":
                continue
            m = ev.get("message")
            if not isinstance(m, dict) or not isinstance(m.get("usage"), dict):
                continue
            mid = m.get("id") or f"line-{n}"
            if mid not in usage:
                order.append(mid)
            usage[mid] = [int(m["usage"].get(k) or 0) for k in F4]
            stop[mid] = m.get("stop_reason")
    return [usage[i] for i in order], sum(1 for i in order if stop[i] is None)


def my_cost_state(path):
    last = None
    with open(path, "rb") as f:
        for raw in f:
            if b"cost-state" not in raw:
                continue
            try:
                ev = json.loads(raw)
            except ValueError:
                continue
            if isinstance(ev, dict) and ev.get("type") == "cost-state":
                last = ev
    if last is None:
        return None, None
    mu = last.get("modelUsage") or {}
    toks = sum(int(v.get(k) or 0) for v in mu.values()
               for k in ("inputTokens", "outputTokens", "cacheReadInputTokens", "cacheCreationInputTokens"))
    usd = sum(float(v.get("costUSD") or 0) for v in mu.values())
    return toks, usd


ledger_rows = {}
for line in (TREE / "orchestrator/token_ledger/ledger.jsonl").read_text().splitlines():
    if line.strip():
        r = json.loads(line)
        if r.get("session") is not None:
            ledger_rows.setdefault(r["session"], []).append(r)

agree = hash_ok = files_ok = ledger_ok = cs_ok = sid_ok = 0
bad = []
sums = {"main": 0, "sub": 0, "ledger": 0, "earlier": 0, "fields": [0, 0, 0, 0]}
multi = []
for row in committed["sessions"]:
    n, sid = row["session"], row["session_id"]
    real_sid = json.loads((REAL / f"orchestrator/state/sessions/session_{n:04d}.json").read_text()).get("session_id")
    sid_ok += real_sid == sid
    files = [PROJ / f"{sid}.jsonl"] + sorted((PROJ / sid / "subagents").glob("*.jsonl"))
    names_ok = [f.name for f in files] == [x["file"] for x in row["files"]]
    files_ok += names_ok
    per = []
    for f, x in zip(files, row["files"]):
        msgs, cut = my_messages(f)
        tok = sum(sum(m) for m in msgs)
        for i in range(4):
            sums["fields"][i] += sum(m[i] for m in msgs)
        per.append((tok, len(msgs), cut, hashlib.sha256(f.read_bytes()).hexdigest()))
        if (tok, len(msgs), cut) != (x["tokens"], x["messages"], x["cut_off_calls"]):
            bad.append(f"session {n} {f.name[:12]}: mine {(tok, len(msgs), cut)} record {(x['tokens'], x['messages'], x['cut_off_calls'])}")
    hash_ok += all(p[3] == x["sha256"] for p, x in zip(per, row["files"]))
    tr = sum(p[0] for p in per)
    cs, usd = my_cost_state(files[0])
    cs_ok += cs == row["cost_state_tokens"]
    status = "agree" if cs == tr else "conflict"
    agree += status == "agree"
    if status != row["status"] or tr != row["transcript_tokens"]:
        bad.append(f"session {n}: mine status {status} transcripts {tr} cs {cs}; record {row['status']} {row['transcript_tokens']} {row['cost_state_tokens']}")
    lr = ledger_rows.get(n, [])
    lt = sum(sum(int((r.get('usage') or {}).get(k) or 0) for k in F4) for r in lr)
    ledger_ok += len(lr) == 1 and lt == row["ledger_tokens"]
    sums["main"] += per[0][0]
    sums["sub"] += sum(p[0] for p in per[1:])
    sums["ledger"] += lt
    sums["earlier"] += per[0][0] - lt
    if n >= 65 or n == 38:
        print(f"B0 session {n}: ledger {lt:,} main {per[0][0]:,} subagents {sum(p[0] for p in per[1:]):,} "
              f"files {len(files)} cost_state {cs} transcripts {tr:,} cs_usd {usd} ledger_usd {lr[0].get('cost_usd') if lr else None}")
    if (row.get("result_index") or 0) > 0:
        multi.append(n)
print(f"B1 sessions {len(committed['sessions'])}: session ids match state files {sid_ok}; file lists match {files_ok}; "
      f"all file sha256 match {hash_ok}; cost state matches record {cs_ok}; one ledger row with the recorded tokens {ledger_ok}; "
      f"transcripts == cost state (agree) {agree}")
print("B2 mismatches:", len(bad))
for b in bad[:20]:
    print("   ", b)
print(f"B3 my sums: ledger {sums['ledger']:,} main {sums['main']:,} subagents {sums['sub']:,} "
      f"main-minus-ledger (earlier segments) {sums['earlier']:,} fields(in,out,cw,cr) {sums['fields']} "
      f"total {sum(sums['fields']):,}; sessions with result_index>0: {len(multi)}")
rows = committed["sessions"]
r64 = [r for r in rows if r["session"] <= 64]
print(f"B4 sessions 1-64: ledger {sum(r['ledger_tokens'] for r in r64):,} reconstructed {sum(r['reconstructed_tokens'] for r in r64):,} "
      f"cost state {sum(r['cost_state_tokens'] for r in r64):,}; sessions 55-64 reconstructed "
      f"{sum(r['reconstructed_tokens'] for r in rows if 55 <= r['session'] <= 64):,}")
# session 38: the last message of each subagent file (counts and time only)
r38 = next(r for r in rows if r["session"] == 38)
for f in sorted((PROJ / r38["session_id"] / "subagents").glob("*.jsonl")):
    last = None
    with open(f, "rb") as fh:
        for raw in fh:
            try:
                ev = json.loads(raw)
            except ValueError:
                continue
            if isinstance(ev, dict) and ev.get("type") == "assistant" and isinstance((ev.get("message") or {}).get("usage"), dict):
                last = ev
    m = last["message"]
    print("B5 session 38 subagent last message:", {k: m["usage"].get(k) for k in F4}, "stop_reason", m.get("stop_reason"),
          "timestamp", last.get("timestamp"))
# live run sessions 1 and 2 (authentication failures): their transcripts, counted
for sid in ("04a12e28-2ec1-4d2f-90f9-906ee9a6f00f", "15165981-c5e9-4f82-a921-6e391a1fc018"):
    f = PROJ / f"{sid}.jsonl"
    msgs, cut = my_messages(f)
    lines = sum(1 for _ in open(f, "rb"))
    print(f"B6 live {sid[:8]}: transcript lines {lines}, assistant messages with usage {len(msgs)}, tokens {sum(sum(m) for m in msgs)}, "
          f"subagent dir exists {(PROJ / sid).exists()}")
