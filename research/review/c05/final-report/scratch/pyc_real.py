"""Session 3 integrity check of the real working tree against sandbox Reviewer findings F1 and F3.

F1: a module at the repository root that shadows a standard-library module runs inside the trusted
gate process. F3: a planted .pyc (with the source's mtime and size) is imported instead of the source.

Read only: lists root-level Python files and the sys.path-sensitive names among them, then checks
every .pyc in a __pycache__ folder of the tree (outside .git) against a fresh compile of its source.

    python3 research/experiments/C05/session03/pyc_and_shadow_check.py > research/experiments/C05/session03/pyc_and_shadow_check.out 2>&1
"""
import importlib.util
import marshal
import sys
from pathlib import Path

ROOT = Path("/Users/user/Think_Before_Speak")
print("tree:", ROOT)
print("python:", sys.version.split()[0], "magic:", importlib.util.MAGIC_NUMBER.hex())

# F1: root-level files that Python could import instead of a standard-library module
std = set(sys.stdlib_module_names)
root_py = sorted(p.name for p in ROOT.iterdir() if p.suffix in (".py", ".pth") or (p.is_dir() and (p / "__init__.py").exists()))
print("root-level .py/.pth files and packages:", root_py)
shadow = [n for n in root_py if n.removesuffix(".py") in std or n in ("sitecustomize.py", "usercustomize.py") or n.endswith(".pth")]
print("F1 shadowing names at the root:", shadow)


def same_code(a, b):
    """Compare two code objects field by field, ignoring the file name; recurse into nested code."""
    if type(a) is not type(b):
        return False
    if not hasattr(a, "co_code"):
        return a == b
    keys = ("co_code", "co_names", "co_varnames", "co_freevars", "co_cellvars", "co_argcount",
            "co_posonlyargcount", "co_kwonlyargcount", "co_flags", "co_name", "co_qualname", "co_linetable",
            "co_exceptiontable", "co_firstlineno")
    if any(getattr(a, k, None) != getattr(b, k, None) for k in keys):
        return False
    ca, cb = a.co_consts, b.co_consts
    return len(ca) == len(cb) and all(same_code(x, y) for x, y in zip(ca, cb))


tag = sys.implementation.cache_tag
checked = mismatched = other_tag = orphan = unreadable = 0
bad = []
for pyc in sorted(ROOT.rglob("__pycache__/*.pyc")):
    rel = pyc.relative_to(ROOT)
    if rel.parts[0] == ".git":
        continue
    name = pyc.name
    if f".{tag}" not in name:
        other_tag += 1
        continue
    stem = name.split(f".{tag}")[0]
    src = pyc.parent.parent / f"{stem}.py"
    if not src.exists():
        orphan += 1
        continue
    data = pyc.read_bytes()
    try:
        if data[:4] != importlib.util.MAGIC_NUMBER:
            other_tag += 1
            continue
        flags = int.from_bytes(data[4:8], "little")
        opt = ""
        if ".opt-" in name:
            opt = name.split(".opt-")[1].split(".")[0]
        planted_code = marshal.loads(data[16:])
        fresh = compile(src.read_bytes(), str(src), "exec", dont_inherit=True,
                        optimize={"": -1, "1": 1, "2": 2}.get(opt, -1))
    except Exception as exc:  # noqa: BLE001
        unreadable += 1
        bad.append((str(rel), f"unreadable: {exc!r}"))
        continue
    checked += 1
    if not same_code(planted_code, fresh):
        mismatched += 1
        st = src.stat()
        hdr_mtime = int.from_bytes(data[8:12], "little")
        hdr_size = int.from_bytes(data[12:16], "little")
        stale = (flags == 0) and (hdr_mtime != int(st.st_mtime) & 0xFFFFFFFF or hdr_size != st.st_size & 0xFFFFFFFF)
        bad.append((str(rel), "stale cache (header does not match the source; Python would recompile)" if stale
                    else "CODE DIFFERS FROM SOURCE with a header Python would accept"))

print(f"F3 .pyc files checked: {checked}; differing from a fresh compile: {mismatched}; "
      f"other interpreter tags: {other_tag}; no source: {orphan}; unreadable: {unreadable}")
for rel, why in bad:
    print("  ", rel, "->", why)
accepted_bad = [b for b in bad if b[1].startswith("CODE DIFFERS")]
print("F3 caches Python would load whose code differs from the source:", len(accepted_bad))
