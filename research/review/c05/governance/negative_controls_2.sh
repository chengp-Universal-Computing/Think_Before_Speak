#!/bin/sh
# Governance reviewer negative controls, part 2 (C05). Mutates only copies under $TMPDIR/c05rev-governance/.
B="$TMPDIR/c05rev-governance"
echo "== NC5: research.pool check with linker_v2's scored and rejected steps removed (status back to preregistered)"
cd "$B/mut3" || exit 9
git checkout -q -- research/candidates/pool.json
python3 - research/candidates/pool.json <<'EOF'
import json, sys
p = sys.argv[1]; d = json.load(open(p))
e = [c for c in d["candidates"] if c["id"] == "linker_v2"][0]
e["history"] = e["history"][:5]; e["status"] = "preregistered"
open(p, "w").write(json.dumps(d, indent=1, ensure_ascii=False) + "\n")
EOF
python3 -m research.pool check; echo "pool (scored+rejected removed) rc=$?"
git checkout -q -- research/candidates/pool.json

echo "== NC6: tests.test_exp_0044_driver at dde1634 in an archive without .git (baseline for NC0)"
rm -rf "$B/mut4"; mkdir -p "$B/mut4"
(cd "$B/clone" && git archive dde1634) | tar -x -C "$B/mut4"
cd "$B/mut4" && python3 -m unittest tests.test_exp_0044_driver 2>&1 | tail -2
echo "== NC7: which tests error in the bf3ad7f archive, and why"
cd "$B/tree" && python3 -m unittest tests.test_exp_0044_driver 2>&1 | grep -E '^ERROR:' | sed 's/ (.*//' | sort | uniq -c
cd "$B/tree" && python3 -m unittest tests.test_exp_0044_driver 2>&1 | grep -m2 -E 'fatal|CalledProcessError|not a git'
