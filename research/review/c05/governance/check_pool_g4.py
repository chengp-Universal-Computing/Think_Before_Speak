"""Governance reviewer script (C05), check G4. Read-only; uses `git show` in the clone.

Usage: python3 check_pool_g4.py <clone>

Compares research/candidates/pool.json at dde1634 and bf3ad7f structurally:
every candidate other than linker_v2 identical; for linker_v2 every key other than
status/history/next identical, the old history a prefix of the new one, the old next list a
prefix of the new one, and the appended steps' evidence files present at bf3ad7f.
Then lists the EXP-0044 / EXP-0045 files changed between dde1634 and bf3ad7f.
"""
import json
import subprocess
import sys
from pathlib import Path

C = Path(sys.argv[1])


def show(rev, rel):
    return subprocess.run(["git", "show", f"{rev}:{rel}"], cwd=C, capture_output=True, text=True, check=True).stdout


old = json.loads(show("dde1634", "research/candidates/pool.json"))
new = json.loads(show("bf3ad7f", "research/candidates/pool.json"))
oc = {c["id"]: c for c in old["candidates"]}
nc = {c["id"]: c for c in new["candidates"]}
print("top-level keys equal:", sorted(old) == sorted(new),
      "non-candidate top-level values equal:", all(old[k] == new[k] for k in old if k != "candidates"))
print("candidate ids old:", list(oc), "\ncandidate ids new:", list(nc))
print("order of candidates unchanged:", [c["id"] for c in old["candidates"]] == [c["id"] for c in new["candidates"]][:len(oc)])
for cid in oc:
    if cid == "linker_v2":
        continue
    print(f"  {cid}: identical={oc[cid] == nc[cid]}")
o, n = oc["linker_v2"], nc["linker_v2"]
changed_keys = [k for k in set(o) | set(n) if o.get(k) != n.get(k)]
print("linker_v2 changed keys:", sorted(changed_keys))
print("linker_v2 status:", o["status"], "->", n["status"])
oh, nh = o["history"], n["history"]
print(f"history old={len(oh)} new={len(nh)} old_is_prefix={nh[:len(oh)] == oh}")
print("history statuses old:", [h["status"] for h in oh])
print("history statuses new:", [h["status"] for h in nh])
for h in nh[len(oh):]:
    ev = h.get("evidence", [])
    exist = {e: (C / e).is_file() for e in ev}
    print(f"  appended step {h['status']} at {h['at']}: evidence {exist}")
on, nn = o["next"], n["next"]
print(f"next old={len(on)} new={len(nn)} old_is_prefix={nn[:len(on)] == on}")
# EXP-0044 / EXP-0045 files
cp = subprocess.run(["git", "diff", "--name-status", "dde1634", "bf3ad7f", "--",
                     "research/experiments/EXP-0044-cross-context-v3-preregistration.md",
                     "research/experiments/EXP-0044", "research/experiments/EXP-0045-linker-v2.md",
                     "research/experiments/EXP-0045", "research/experiments/exp_0044.py",
                     "research/experiments/exp_0045.py", "research/benchmarks/cross_context_v3",
                     "tbs/candidates/linker_v2.py", "tbs/candidates/packet02_linker_v2.py",
                     "research/review/records/REV-0008.json", "research/review/records/REV-0009.json",
                     "research/review/batches/REV-0009-linker-v2.json", "research/review/linker_batch.py"],
                    cwd=C, capture_output=True, text=True)
print("EXP-0044/0045 related files changed dde1634..bf3ad7f:", repr(cp.stdout.strip()) or "none", "rc", cp.returncode)
cp = subprocess.run(["git", "ls-tree", "-r", "--name-only", "bf3ad7f", "--", "research/experiments/"],
                    cwd=C, capture_output=True, text=True)
names = [x for x in cp.stdout.split() if "0044" in x or "0045" in x]
print("files matching 0044/0045 under research/experiments at bf3ad7f:", len(names))
cp = subprocess.run(["git", "diff", "--name-status", "dde1634", "bf3ad7f", "--"] + names,
                    cwd=C, capture_output=True, text=True)
print("of those changed:", repr(cp.stdout.strip()) or "none")
cp = subprocess.run(["git", "diff", "--name-status", "dde1634", "bf3ad7f"], cwd=C, capture_output=True, text=True)
allc = [l for l in cp.stdout.splitlines() if "0044" in l or "0045" in l or "linker" in l]
print("any changed path mentioning 0044/0045/linker:", allc)
