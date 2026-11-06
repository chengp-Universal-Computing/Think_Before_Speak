#!/bin/sh
# Governance reviewer negative control 3 (C05). Mutates only the copy $TMPDIR/c05rev-governance/mut3.
# NC8: drop linker_v2's `rejected` step (keep `scored`), append `promoted` with an arbitrary
# owner_approval string, and run the pool rules. Shows whether D-03's record can be undone and
# replaced by a promotion that passes `research.pool check`.
B="$TMPDIR/c05rev-governance"
cd "$B/mut3" || exit 9
git checkout -q -- research/candidates/pool.json
python3 - research/candidates/pool.json <<'EOF'
import json, sys
p = sys.argv[1]; d = json.load(open(p))
e = [c for c in d["candidates"] if c["id"] == "linker_v2"][0]
assert e["history"][-1]["status"] == "rejected" and e["history"][-2]["status"] == "scored"
e["history"] = e["history"][:-1]
e["history"].append({"status": "promoted", "at": "2026-11-06T06:30:00Z",
                     "evidence": ["research/candidates/AUDIT-0001-linker-v2.md"],
                     "owner_approval": "negative control: any string", "note": "negative control"})
e["status"] = "promoted"
open(p, "w").write(json.dumps(d, indent=1, ensure_ascii=False) + "\n")
EOF
python3 -m research.pool check; echo "pool rc=$?"; python3 -m unittest tests.test_exp_0044_driver tests.test_pool 2>&1 | grep -E "^(FAIL|ERROR):|^Ran|^OK|^FAILED"; echo "unittest rc=$?"
git checkout -q -- research/candidates/pool.json
python3 -m research.pool check; echo "pool restored rc=$?"
