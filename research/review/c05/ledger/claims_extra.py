"""L8 extra checks (counts only): EXP-0051 probe figures, the cost_state_audit rebuild claim, the
48-hour ledger's failure and timeout counts, and the runner's --session-id flag.

    python3 research/review/c05/ledger/claims_extra.py > research/review/c05/ledger/claims_extra.out 2>&1
"""
import json
import os
import re
import sys
from pathlib import Path

TMP = Path(os.environ.get("TMPDIR", "/tmp"))
TREE = TMP / "c05rev-ledger/tree"
PROJ = Path.home() / ".claude/projects/-Users-user-Think-Before-Speak"
sys.path.insert(0, str(TREE))
from research.experiments import session_usage  # noqa: E402

# 1. EXP-0051 sandbox probe: every integer-valued field under boundary/sigint whose key mentions usage or tokens
probe = json.loads((TREE / "research/experiments/EXP-0051/sandbox_probe.json").read_text())


def walk(o, p=""):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from walk(v, f"{p}/{k}")
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from walk(v, f"{p}[{i}]")
    else:
        yield p, o


for part in ("boundary", "sigint"):
    for p, v in walk(probe.get(part)):
        if isinstance(v, (int, float)) and not isinstance(v, bool) and re.search(r"token|usage|total|model", p, re.I):
            print(f"probe {part}{p} = {v}")

# 2. cost_state_audit.json (sessions 1 to 64) against a rebuild with the same tool
session_usage.projects_dir = lambda repo=None: PROJ
rebuilt = session_usage.build(sessions_dir=Path("/Users/user/Think_Before_Speak/orchestrator/state/sessions"), projects=PROJ)
old = json.loads((TREE / "orchestrator/token_ledger/cost_state_audit.json").read_text())
old_by = {e["session"]: e for e in old["sessions"]}
new_by = {e["session"]: e for e in rebuilt["sessions"]}
same = [n for n in old_by if n in new_by and old_by[n] == new_by[n]]
print(f"cost_state_audit: committed sessions {min(old_by)}..{max(old_by)} ({len(old_by)}); rebuilt {len(new_by)}; "
      f"identical entries {len(same)}; differing {sorted(set(old_by) - set(same))[:10]}")

# 3. the 48-hour run's legacy ledger: failures and timeouts
rows = [json.loads(x) for x in (TREE / "orchestrator/token_ledger/ledger.jsonl").read_text().splitlines() if x.strip()]
print("legacy ledger rows", len(rows), "ok False", sum(1 for r in rows if r.get("ok") is False),
      "keys with timeout", sorted({k for r in rows for k in r if "time" in k.lower()}))
st = [json.loads(p.read_text()) for p in sorted(Path("/Users/user/Think_Before_Speak/orchestrator/state/sessions").glob("session_00[0-9][0-9].json"))]
print("48-hour session files", len(st), "timed_out True", sum(1 for s in st if s.get("timed_out")),
      "exit_code != 0", sum(1 for s in st if s.get("exit_code") not in (0, None)))

# 4. runner: --session-id is passed
src = (TREE / "orchestrator/runner.py").read_text().splitlines()
for i, line in enumerate(src, 1):
    if "--session-id" in line:
        print(f"orchestrator/runner.py:{i}: {line.strip()}")
