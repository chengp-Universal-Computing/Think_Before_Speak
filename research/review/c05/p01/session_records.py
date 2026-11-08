"""Print non-transcript fields of the live runner's records for sessions 1 and 2 (read-only).

Usage: python3 -I -B session_records.py RUNNER_DIR
Prints status fields, timing, and for result_text only its length, sha256 and whether it starts
with the prefix the P01 README quotes. No transcript text is printed.
"""
import hashlib
import json
import sys
from pathlib import Path

PREFIX = "Failed to authenticate: this login reached its time limit and cannot be renewed."
FIELDS = ("exit_code", "is_error", "timed_out", "usage_limited", "no_result", "interrupted",
          "started_at", "ended_at", "result_count", "num_turns", "cost_usd", "usage_complete", "session_id")

d = Path(sys.argv[1])
for n in (1, 2):
    s = json.loads((d / "sessions" / f"session_{n:04d}.json").read_text())
    out = {k: s.get(k) for k in FIELDS if k in s}
    if "started_at" in s and "ended_at" in s:
        out["seconds"] = round(s["ended_at"] - s["started_at"], 1)
    rt = s.get("result_text") or ""
    out["result_text_len"] = len(rt)
    out["result_text_sha256"] = hashlib.sha256(rt.encode()).hexdigest()
    out["result_text_starts_with_readme_prefix"] = rt.startswith(PREFIX)
    out["keys"] = sorted(s.keys())
    print(f"session_{n:04d}.json", json.dumps(out, sort_keys=True))
    g = json.loads((d / "sessions" / f"session_{n:04d}_gates.json").read_text())
    print(f"session_{n:04d}_gates.json passed={g.get('passed')} results=" +
          json.dumps([(r['name'], r['passed']) for r in g.get('results', [])]))

st = json.loads((d / "run_state.json").read_text())
print("run_state keys:", sorted(st.keys()))
print("run_id:", st.get("run_id"), "status:", st.get("status"))
for rec in st.get("sessions", []):
    if rec.get("n") in (1, 2):
        print("run_state session", json.dumps({k: rec.get(k) for k in sorted(rec)}, sort_keys=True))
for ev in st.get("events", []):
    if ev.get("kind") in ("integrated", "session_failed") and any(f"session {n} " in ev.get("msg", ev.get("detail", ""))
                                                                   for n in (1, 2)):
        print("event", json.dumps(ev, sort_keys=True))
