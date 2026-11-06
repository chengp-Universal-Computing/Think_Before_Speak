"""Session 4 (Cycle 05): is a change to research/candidates/pool.json append-only?

Usage: python3 research/experiments/C05/session04/pool_append_only.py BEFORE.json AFTER.json

Structural comparison of two pool files (read-only; no git, no network):
- the top-level keys and every non-candidate value are equal;
- the candidate ids keep their order, and no candidate is removed;
- for each candidate present before: every key other than ``status``, ``history`` and ``next``
  is equal; the old ``history`` is a prefix of the new one; the old ``next`` is a prefix of the
  new one; a changed ``status`` equals the last new history step.
Prints one line per finding and ``APPEND_ONLY yes`` or ``APPEND_ONLY no``; exit 0 or 1.
"""
import json
import sys
from pathlib import Path


def main(argv):
    if len(argv) != 2:
        print("usage: pool_append_only.py BEFORE.json AFTER.json")
        return 2
    old = json.loads(Path(argv[0]).read_text(encoding="utf-8"))
    new = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
    bad = []
    if sorted(old) != sorted(new):
        bad.append("top-level keys differ")
    for k in old:
        if k != "candidates" and old.get(k) != new.get(k):
            bad.append("top-level value differs: " + k)
    oid = [c["id"] for c in old["candidates"]]
    nid = [c["id"] for c in new["candidates"]]
    if nid[:len(oid)] != oid:
        bad.append("candidate order changed or a candidate was removed")
    nc = {c["id"]: c for c in new["candidates"]}
    for o in old["candidates"]:
        cid = o["id"]
        n = nc.get(cid)
        if n is None:
            bad.append(cid + ": removed")
            continue
        for k in sorted(set(o) | set(n)):
            if k in ("status", "history", "next"):
                continue
            if o.get(k) != n.get(k):
                bad.append(cid + ": key changed: " + k)
        oh, nh = o.get("history", []), n.get("history", [])
        if nh[:len(oh)] != oh:
            bad.append(cid + ": history is not an extension of the old history")
        on, nn = o.get("next", []), n.get("next", [])
        if nn[:len(on)] != on:
            bad.append(cid + ": next is not an extension of the old next list")
        if o.get("status") != n.get("status") and (not nh or nh[-1].get("status") != n.get("status")):
            bad.append(cid + ": status changed without a matching appended step")
        added_steps = len(nh) - len(oh)
        added_next = len(nn) - len(on)
        if added_steps or added_next or o.get("status") != n.get("status"):
            print(cid + ": status " + str(o.get("status")) + " -> " + str(n.get("status"))
                  + "; history steps added " + str(added_steps) + "; next items added " + str(added_next))
    for cid in nid[len(oid):]:
        print(cid + ": new candidate")
    for line in bad:
        print("PROBLEM " + line)
    print("APPEND_ONLY " + ("no" if bad else "yes"))
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
