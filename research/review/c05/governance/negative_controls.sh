#!/bin/sh
# Governance reviewer negative controls (C05). Mutates only copies under $TMPDIR/c05rev-governance/mut*.
# Usage: sh negative_controls.sh   (prints each control and its exit code)
B="$TMPDIR/c05rev-governance"
REV=/Users/user/Think_Before_Speak/research/review/c05/governance
set -u

echo "== NC0: test module tests.test_exp_0044_driver in the archive (no .git) and in the clone"
cd "$B/tree" && python3 -m unittest tests.test_exp_0044_driver 2>&1 | tail -3; echo "archive exit=$?"
cd "$B/tree" && python3 -m unittest tests.test_exp_0044_driver >/dev/null 2>&1; echo "archive rc=$?"
cd "$B/clone" && python3 -m unittest tests.test_exp_0044_driver 2>&1 | tail -3
cd "$B/clone" && python3 -m unittest tests.test_exp_0044_driver >/dev/null 2>&1; echo "clone rc=$?"

echo "== NC1: quote checker flags a one-word change in a D1 quote (copy of the tree)"
rm -rf "$B/mut1" && mkdir -p "$B/mut1" && cp -R "$B/tree/." "$B/mut1/"
python3 - "$B/mut1/governance/PROTOCOL_D1_D8_REVIEW.md" <<'EOF'
import sys
p = sys.argv[1]; s = open(p).read()
s2 = s.replace("May an unqualified name fall back to imports? | No.", "May an unqualified name fall back to imports? | Yes.", 1)
assert s2 != s; open(p, "w").write(s2)
EOF
python3 -I "$REV/check_quotes.py" "$B/mut1" "$B/clone" | grep -E '^QUOTES|QUOTE-PROBLEM governance/PROTOCOL'

echo "== NC2: quote checker flags a changed sha256 in the pin proposal"
python3 - "$B/mut1/governance/PIN_PROPOSAL_C05.md" <<'EOF'
import sys
p = sys.argv[1]; s = open(p).read()
s2 = s.replace("| `gates/gates.py` | `506a5ac5", "| `gates/gates.py` | `506a5ac6", 1)
assert s2 != s; open(p, "w").write(s2)
EOF
python3 -I "$REV/check_quotes.py" "$B/mut1" "$B/clone" | grep -E '^HASHES|HASH-PROBLEM'

echo "== NC3: governance_inventory.py --check fails after one byte of a registered data file changes"
rm -rf "$B/mut2" && mkdir -p "$B/mut2" && cp -R "$B/tree/." "$B/mut2/"
printf ' ' >> "$B/mut2/research/benchmarks/cross_context_v3/tasks/H31.json"
cd "$B/mut2" && python3 -I research/experiments/C05/governance_inventory.py --check 2>&1 | tail -2;
cd "$B/mut2" && python3 -I research/experiments/C05/governance_inventory.py --check >/dev/null 2>&1; echo "inventory --check rc=$?"
python3 -I "$REV/check_inventory.py" "$B/mut2" "$B/clone" | grep -E '^a\.|MISMATCH|^c\.'

echo "== NC4: research.frozen check and research.pool check in a mutated copy of the clone"
rm -rf "$B/mut3" && git clone -q "$B/clone" "$B/mut3"
cd "$B/mut3" && printf ' ' >> research/benchmarks/cross_context_v3/tasks/H31.json && python3 -m research.frozen check 2>&1 | tail -2; python3 -m research.frozen check >/dev/null 2>&1; echo "frozen rc=$?"
cd "$B/mut3" && git checkout -q -- research/benchmarks/cross_context_v3/tasks/H31.json
python3 - "$B/mut3/research/candidates/pool.json" <<'EOF'
import json, sys
p = sys.argv[1]; d = json.load(open(p))
e = [c for c in d["candidates"] if c["id"] == "linker_v2"][0]
e["history"].append({"status": "promoted", "at": "2026-11-06T06:00:00Z", "evidence": ["research/candidates/AUDIT-0001-linker-v2.md"], "note": "negative control"})
e["status"] = "promoted"
open(p, "w").write(json.dumps(d, indent=1, ensure_ascii=False) + "\n")
EOF
cd "$B/mut3" && python3 -m research.pool check 2>&1 | tail -3; python3 -m research.pool check >/dev/null 2>&1; echo "pool (promoted after rejected) rc=$?"
cd "$B/mut3" && git checkout -q -- research/candidates/pool.json
python3 - "$B/mut3/research/candidates/pool.json" <<'EOF'
import json, sys
p = sys.argv[1]; d = json.load(open(p))
e = [c for c in d["candidates"] if c["id"] == "linker_v2"][0]
e["history"][0]["at"] = "2026-11-04T20:21:47Z"   # edit an earlier step's time by one second
open(p, "w").write(json.dumps(d, indent=1, ensure_ascii=False) + "\n")
EOF
cd "$B/mut3" && python3 -m research.pool check 2>&1 | tail -3; python3 -m research.pool check >/dev/null 2>&1; echo "pool (earlier step edited) rc=$?"
