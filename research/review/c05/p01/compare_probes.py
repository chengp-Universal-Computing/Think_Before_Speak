"""Side-by-side view of probe titles, unpatched vs patched. Usage: python3 -I -B compare_probes.py BASE PATCHED"""
import json
import sys

base = {d["probe"]: d for d in map(json.loads, open(sys.argv[1]))}
pat = {d["probe"]: d for d in map(json.loads, open(sys.argv[2]))}
for name in base:
    b, p = base[name], pat.get(name, {})
    print(f"== {name}")
    if "error" in b or "error" in p:
        print("  ERROR base:", b.get("error"), "| patched:", p.get("error"))
        continue
    for i, (tb, tp) in enumerate(zip(b["titles"], p["titles"])):
        mark = "  same" if tb == tp else "  DIFF"
        print(f"{mark} [{i}] base:    {tb}")
        if tb != tp:
            print(f"         patched: {tp}")
    if len(b["titles"]) != len(p["titles"]):
        print("  title count differs:", len(b["titles"]), len(p["titles"]))
    print("  candidates base:", b["candidates"], "| patched:", p["candidates"])
    print("  records (patched):", json.dumps(p["session_records"][:3]))
