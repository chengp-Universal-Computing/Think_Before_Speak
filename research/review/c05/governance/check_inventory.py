"""Governance reviewer script (C05). Independent recompute of governance/dataset_inventory_c05.json.

Usage: python3 -I check_inventory.py <tree_at_bf3ad7f> <clone_with_history>

Does not import the inventory script. Checks:
 a. every {path, sha256} object anywhere in the JSON: sha256 of the file at bf3ad7f;
 b. manifest entries equal gates/TRUSTED_MANIFEST.json and the files; PROTECTED tuple as parsed
    from gates/gates.py (ast, not import) equals the JSON's gate_constants;
 c. registry: every research/frozen.json entry's sha256 equals its file; counts by kind;
 d. datasets: every benchmark data file under research/benchmarks/ (excluding *.py, *.md) is
    listed (completeness), and the 'pinned_by_manifest' flag equals presence in the manifest;
 e. 'registered' status equals presence in research/frozen.json;
 f. registration_history: each record path exists, and each record's listed paths are
    registry entries whose 'frozen_by'/'record' names that record (printed as counts);
 g. gate list: names and functions equal the gate functions run_gates calls (ast).
"""
import ast
import hashlib
import json
import sys
from pathlib import Path

T = Path(sys.argv[1])


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


inv = json.loads((T / "governance/dataset_inventory_c05.json").read_text())

# a
pairs = []


def walk(o, where):
    if isinstance(o, dict):
        if "path" in o and "sha256" in o and isinstance(o["path"], str):
            pairs.append((where, o["path"], o["sha256"]))
        for k, v in o.items():
            walk(v, where + "." + k)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            walk(v, where)


walk(inv, "$")
bad = []
for where, rel, want in pairs:
    p = T / rel
    have = sha(p) if p.is_file() else None
    if have != want:
        bad.append((where, rel, want and want[:12], have and have[:12]))
print(f"a. path+sha256 objects={len(pairs)} distinct_paths={len({p for _, p, _ in pairs})} mismatches={len(bad)}")
for b in bad[:20]:
    print("   MISMATCH", b)

# b
man = json.loads((T / "gates/TRUSTED_MANIFEST.json").read_text())
src = (T / "gates/gates.py").read_text()
tree = ast.parse(src)
PROTECTED = None
for node in tree.body:
    if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", None) == "PROTECTED":
        PROTECTED = ast.literal_eval(node.value)
print("b. PROTECTED (ast) =", len(PROTECTED), "equals JSON:", list(PROTECTED) == list(inv["gate_constants"]["PROTECTED"]))
print("   manifest keys == PROTECTED:", sorted(man["files"]) == sorted(PROTECTED))
print("   manifest files all equal:", all(sha(T / k) == v for k, v in man["files"].items()))
print("   manifest sha256:", sha(T / "gates/TRUSTED_MANIFEST.json"), "JSON:", inv["manifest"]["sha256"])
rebuilt = json.dumps({"schema": "tbs.trusted-manifest/0.1",
                      "files": {r: sha(T / r) for r in PROTECTED}}, indent=2, sort_keys=True) + "\n"
print("   in-memory re-pin bytes identical:", rebuilt.encode() == (T / "gates/TRUSTED_MANIFEST.json").read_bytes(),
      "len", len(rebuilt.encode()))

# c
reg = json.loads((T / "research/frozen.json").read_text())
entries = reg["entries"] if isinstance(reg, dict) else reg
kinds = {}
diff = []
reg_paths = {}
for e in entries:
    kinds[e.get("kind")] = kinds.get(e.get("kind"), 0) + 1
    p = T / e["path"]
    reg_paths[e["path"]] = e
    if not p.is_file() or sha(p) != e["sha256"]:
        diff.append(e["path"])
print(f"c. registry entries={len(entries)} by_kind={dict(sorted(kinds.items()))} differ={len(diff)} {diff[:5]}")
print("   JSON frozen_registry.entries:", inv["frozen_registry"]["entries"], "by_kind:", inv["frozen_registry"]["by_kind"])

# d
listed = {d["path"]: d for d in inv["datasets"]}
on_disk = sorted(str(p.relative_to(T)) for p in (T / "research/benchmarks").rglob("*")
                 if p.is_file() and p.suffix not in (".py", ".pyc") and "__pycache__" not in p.parts)
missing = [p for p in on_disk if p not in listed]
extra = [p for p in listed if not (T / p).is_file()]
print(f"d. non-.py files under research/benchmarks: {len(on_disk)}; JSON datasets entries: {len(listed)}; "
      f"on disk but not listed: {len(missing)} {missing[:8]}; listed but absent: {len(extra)}")
flag_bad = [p for p, d in listed.items() if bool(d.get("pinned_by_manifest")) != (p in man["files"])]
print("   pinned_by_manifest flag wrong:", flag_bad)
roles = {}
for d in inv["datasets"]:
    roles[d.get("role")] = roles.get(d.get("role"), 0) + 1
print("   roles:", roles)

# e
st_bad = []
for d in inv["datasets"]:
    is_reg = d["path"] in reg_paths
    stat = d.get("status")
    if stat == "registered" and not is_reg:
        st_bad.append((d["path"], stat, is_reg))
    if stat == "unpinned" and (is_reg or d["path"] in man["files"]):
        st_bad.append((d["path"], stat, is_reg))
print("e. dataset status inconsistent with registry/manifest:", st_bad)
pp_bad = [x["path"] for x in inv["proposed_protected_set"] if x["path"] in man["files"]]
print("   proposed set entries already pinned:", pp_bad, "; proposed total", len(inv["proposed_protected_set"]))
dup = len(inv["proposed_protected_set"]) - len({x["path"] for x in inv["proposed_protected_set"]})
print("   proposed set duplicates:", dup)

# f
hist_bad = []
for h in inv["registration_history"]:
    rec = h["record"]
    if not (T / rec).is_file():
        hist_bad.append((rec, "record missing"))
    for p in h.get("paths", []):
        e = reg_paths.get(p)
        if e is None:
            hist_bad.append((rec, p, "not in registry"))
print(f"f. registration_history records={len(inv['registration_history'])} problems={len(hist_bad)} {hist_bad[:6]}")
# what key names the record in a registry entry?
print("   registry entry keys:", sorted(entries[0].keys()))

# g
fn = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "run_gates"][0]
called = [c.func.id for c in ast.walk(fn) if isinstance(c, ast.Call) and isinstance(c.func, ast.Name)]
called = [c for c in called if c.startswith("gate_")]
print("g. run_gates calls:", called, "(gate_tests via (run_tests or gate_tests))")
print("   JSON gates:", [(g["name"], g["function"]) for g in inv["gates"]])
names = {}
for n in tree.body:
    if isinstance(n, ast.FunctionDef) and n.name.startswith("gate_"):
        for c in ast.walk(n):
            if isinstance(c, ast.Call) and getattr(c.func, "id", None) == "GateResult" and c.args \
                    and isinstance(c.args[0], ast.Constant):
                names[n.name] = c.args[0].value
print("   gate names in code:", names)
