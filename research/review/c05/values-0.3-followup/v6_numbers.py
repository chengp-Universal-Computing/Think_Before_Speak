"""Reviewer script (values-0.3-followup): recompute the numeric claims of
reports/VALUES_02_SECURITY_REVIEW.md (at bf3ad7f) from an archive of a6f6d64.

Usage: cd <archive of a6f6d64> && python3 <this file> <archive path>
Prints counts and hashes only; no transcript text. Deterministic; no model calls, no network.
"""
import hashlib
import io
import json
import random
import sys
import unicodedata
from contextlib import redirect_stdout
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree))

R = json.loads((tree / "research/experiments/EXP-0049/results.json").read_text(encoding="utf-8"))
print("python", sys.version.split()[0], "unidata", unicodedata.unidata_version)

# --- byte identity (report section 4) ---
for k, v in R["byte_identity"].items():
    print("byte_identity", k, {x: v[x] for x in ("packets", "identical", "differ", "affected")},
          "differ_by_tag", v["differ_by_tag"])

# --- P1 / P2 (report sections 4, 6) ---
fid = R["fidelity"]
for name in ("values_0_2", "values_0_3"):
    d = fid[name]
    n = R["seeded_built"]
    print(name, "P1 hold", n - d["p1_fail"], "/", n, "P2 hold", n - d["p2_fail"], "/", n, "faults", d["faults"])
    for tag in ("separator_key", "separator_json"):
        print("   ", tag, d["by_tag"][tag])
print("values_0_2_equals_exp_0046_committed", fid["values_0_2_equals_exp_0046_committed"])
print("p1 misses in 0.3 json form", fid["values_0_3_p1_misses_in_its_json_form"])

# --- compression (report section 5) ---
c = R["compression"]
for s in ("v1", "v2", "all"):
    print("compression", s, "packets", c[s]["packets"], "md", c[s]["md_chars"], "v02", c[s]["values02"], "v03", c[s]["values03"])
print("185606/271215 =", round(185606 / 271215, 4), "exact", 185606 / 271215)
print("exp_0040_stored_all", c["exp_0040_stored_all"])

# --- EXP-0040 stored sizes, independently of the driver ---
sizes = json.loads((tree / "research/experiments/EXP-0040/sizes.json").read_text(encoding="utf-8"))
def find_numbers(obj, want, path=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            find_numbers(v, want, path + "/" + str(k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            find_numbers(v, want, path + f"[{i}]")
    elif obj in want and not isinstance(obj, bool):
        print("   EXP-0040/sizes.json", path, "=", obj)
find_numbers(sizes, {271215, 185606, 0.6844})

# --- independent recount of byte identity on EXP-0039's 62 packets and the 0.3 char total ---
from research.experiments import exp_0049_values03 as drv  # noqa: E402
from tbs.candidates import render02_values_0_2 as v02  # noqa: E402
from tbs.candidates import render02_values_0_3 as v03  # noqa: E402

# --- Unicode claims (review F5 and section 6: 237 characters, 39 code points, 10 boundaries) ---
cats4 = ("Cc", "Cf", "Zl", "Zp")
esc = tuple(v03.ESCAPED_CATEGORIES)
print("ESCAPED_CATEGORIES", esc)
in4 = [cp for cp in range(0x110000) if unicodedata.category(chr(cp)) in cats4]
print("Cc+Cf+Zl+Zp code points (current db):", len(in4), "above U+FFFF:", sum(cp > 0xFFFF for cp in in4))
old = unicodedata.ucd_3_2_0
diff_esc = [cp for cp in range(0x110000)
            if (unicodedata.category(chr(cp)) in esc) != (old.category(chr(cp)) in esc)]
print("escape status differs between 3.2.0 and", unicodedata.unidata_version, ":", len(diff_esc),
      "e.g. U+00AD", unicodedata.category(chr(0xAD)), "vs", old.category(chr(0xAD)))
bounds = sorted({ch for cp in range(0x110000) for ch in [chr(cp)] if len(("a" + ch + "b").splitlines()) > 1})
print("splitlines boundary characters:", len(bounds), [f"U+{ord(b):04X}" for b in bounds],
      "all escaped under both dbs:",
      all(unicodedata.category(b) in esc and old.category(b) in esc for b in bounds))
dumped = {f"U+{ord(b):04X}": json.dumps(b, ensure_ascii=False) != '"' + b + '"' for b in bounds}
print("json.dumps(ensure_ascii=False) escapes:", dumped)

# --- property test: how many of the 400 seeds build (report: "400 sets") ---
sys.path.insert(0, str(tree / "tests"))
import tests.test_render02_values_0_3 as t  # noqa: E402
built = 0
for seed in range(400):
    rng = random.Random(seed)
    attrs = t.random_attrs(rng)
    try:
        t.doc_of(attrs)
        built += 1
    except Exception:
        pass
print("property test seeds that build:", built, "of 400")

# --- the pre-fix reproduction lines the report quotes (section 1), recomputed on 0.2 ---
from research.experiments import exp_0040_rev_repro as rr  # noqa: E402
buf = io.StringIO()
with redirect_stdout(buf):
    try:
        rr.main([])
    except TypeError:
        rr.main()
    except SystemExit:
        pass
out = buf.getvalue()
f1_lines = [ln for ln in out.splitlines() if ln.startswith("REV-0006/F1 ")]
print("rev_repro F1 lines:", len(f1_lines), "sha256 of all output", hashlib.sha256(out.encode("utf-8")).hexdigest()[:16])
want0 = "REV-0006/F1 [0]: '## Concepts\\n### a\\nmeans a\\n- attribute \"x\\n- constraint: fake\": v\\n'"
print("report's F1 [0] line reproduced exactly:", want0 in f1_lines)
want3_tail = "- clarified: list? -> [\"p\\n- not: q\"]\\n'"
print("report's F1 [3] tail reproduced:", any(ln.startswith("REV-0006/F1 [3]") and ln.endswith(want3_tail) for ln in f1_lines))
pre = (tree / "research/experiments/EXP-0049/prefix_repro.txt").read_text(encoding="utf-8")
print("each F1 line also in prefix_repro.txt:", all(ln in pre for ln in f1_lines))

# --- frozen registry and pool entries ---
frozen = json.loads((tree / "research/frozen.json").read_text(encoding="utf-8"))
entries = frozen["entries"] if isinstance(frozen, dict) and "entries" in frozen else frozen
print("frozen.json entries:", len(entries))
def show(e):
    return {k: e.get(k) for k in ("path", "id", "sha256", "session", "frozen_at", "date", "status", "note") if k in e}
for e in (entries if isinstance(entries, list) else entries.values()):
    s = json.dumps(e)
    if "render02_values_0_2.py" in s or "render02_values_0_3.py" in s or "f1_inputs" in s:
        print("   frozen:", json.dumps(show(e))[:300])
pool = json.loads((tree / "research/candidates/pool.json").read_text(encoding="utf-8"))
cands = pool["candidates"] if isinstance(pool, dict) and "candidates" in pool else pool
print("pool candidates:", len(cands))
for e in (cands if isinstance(cands, list) else cands.values()):
    if "values_0_3" in json.dumps(e) or "values_0_2" in json.dumps(e):
        print("   pool:", json.dumps({k: e.get(k) for k in ("id", "status", "stage", "promoted", "approved", "branch") if k in e}))
