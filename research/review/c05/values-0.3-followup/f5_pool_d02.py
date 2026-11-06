"""Reviewer script (values-0.3-followup), finding F5: does the candidate registry record D-02 for
values 0.2? Prints, for each pool.json given, 0.2's status, whether its entry still carries the
Cycle 4 promotion proposal, and whether D-02 appears in 0.2's entry or anywhere in the file.

Usage: python3 -I <this file> <label>=<pool.json> [<label>=<pool.json> ...]
"""
import json
import sys

for arg in sys.argv[1:]:
    label, path = arg.split("=", 1)
    raw = open(path, encoding="utf-8").read()
    pool = json.loads(raw)
    cands = pool["candidates"] if isinstance(pool, dict) and "candidates" in pool else pool
    e = next(c for c in cands if c.get("id") == "render02_values_0_2")
    s = json.dumps(e, ensure_ascii=True)
    proposal = [n[:60] for n in e.get("next", []) if "PROPOSED FOR PROMOTION" in n]
    has_03 = any(c.get("id") == "render02_values_0_3" for c in cands)
    print(f"{label}: 0.2 status={e.get('status')!r}; 0.2 next steps holding 'PROPOSED FOR PROMOTION': {len(proposal)} "
          f"{proposal}; 'D-02' in 0.2's entry: {'D-02' in s}; 'D-02' anywhere in pool.json: {'D-02' in raw}; "
          f"0.3 entry present: {has_03}")
