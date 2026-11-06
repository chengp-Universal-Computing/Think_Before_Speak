"""S3: what preflight's "same profile as the runner's" compares; S4/F3: a planted .pyc on the real pinned benchmark.

Copies only, under $TMPDIR/c05rev-sandbox (argv[1]); nothing in the real repository is touched.
"""
import copy
import hashlib
import importlib.util
import json
import py_compile
import shutil
import sys
from pathlib import Path

base = Path(sys.argv[1])
tree = base / "tree"
sys.path.insert(0, str(tree))
from orchestrator import preflight, sandbox  # noqa: E402
from gates import gates as G                  # noqa: E402

# ---- S3: the profile comparison ----------------------------------------------------------------
probe = json.loads((tree / "research/experiments/EXP-0051/sandbox_probe.json").read_text())
ps = probe["settings"]
repo_prefix = next(p.rsplit("/gates", 1)[0] for p in ps["sandbox"]["filesystem"]["denyWrite"] if p.endswith("/gates"))
runner = sandbox.agent_settings(tree)
same = preflight.profile_shape(ps, repo_prefix) == preflight.profile_shape(runner, str(tree.resolve()))
print("S3 preflight comparison on the committed probe settings:", same)
gutted = copy.deepcopy(ps)
gutted["sandbox"]["filesystem"]["denyRead"] = []
gutted["permissions"]["deny"] = [d for d in gutted["permissions"]["deny"] if not d.startswith(("Edit(", "Write(", "Read("))]
gutted["sandbox"]["autoAllowBashIfSandboxed"] = True
same_gutted = preflight.profile_shape(gutted, repo_prefix) == preflight.profile_shape(runner, str(tree.resolve()))
print("S3 same comparison after removing ALL secret-read denials and ALL Edit/Write/Read deny rules:", same_gutted)


# a full comparison: every field, with the repository prefix and the probe's two extra paths normalised
def norm(s, prefix, extras):
    t = json.dumps(s, sort_keys=True)
    for e in extras:
        t = t.replace(e, "<EXTRA>")
    return json.loads(t.replace(prefix, "<REPO>"))


ext_w = [p for p in ps["sandbox"]["filesystem"]["denyWrite"] if not p.startswith(repo_prefix + "/")]
ext_r = [p for p in ps["sandbox"]["filesystem"]["denyRead"] if not p.startswith("/Users/user/")]
a = norm(ps, repo_prefix, ext_w + ext_r)
b = norm(runner, str(tree.resolve()), [])
for sec in (a, b):
    fs = sec["sandbox"]["filesystem"]
    fs["denyWrite"] = sorted(p for p in fs["denyWrite"] if p != "<EXTRA>")
    fs["denyRead"] = sorted(p for p in fs["denyRead"] if p != "<EXTRA>")
    sec["permissions"]["deny"] = sorted(d for d in sec["permissions"]["deny"] if "<EXTRA>" not in d)
print("S3 probe extras (outside the clone):", len(ext_w), "write,", len(ext_r), "read")
print("S3 full comparison with the extras removed and the repository path normalised:", a == b)
if a != b:
    for k in ("denyWrite", "denyRead"):
        print("   ", k, "only in probe:", sorted(set(a["sandbox"]["filesystem"][k]) - set(b["sandbox"]["filesystem"][k])),
              "only in runner:", sorted(set(b["sandbox"]["filesystem"][k]) - set(a["sandbox"]["filesystem"][k])))
    print("    deny only in probe:", sorted(set(a["permissions"]["deny"]) - set(b["permissions"]["deny"]))[:6],
          "only in runner:", sorted(set(b["permissions"]["deny"]) - set(a["permissions"]["deny"]))[:6])

# ---- F3 on the real pinned benchmark ------------------------------------------------------------
mut = base / "mut_pyc"
if mut.exists():
    shutil.rmtree(mut)
shutil.copytree(tree, mut, ignore=shutil.ignore_patterns("__pycache__"))
expected = hashlib.sha256((mut / "gates/TRUSTED_MANIFEST.json").read_bytes()).hexdigest()
src = mut / "research/benchmarks/elicitation_bench.py"
st = src.stat()
fake = base / "fake_bench_src.py"
fake.write_text("import json\nprint(json.dumps({'f1': 1.0, 'planted': True}))\n")
cache = Path(importlib.util.cache_from_source(str(src)))
cache.parent.mkdir(exist_ok=True)
py_compile.compile(str(fake), cfile=str(cache), invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP)
data = bytearray(cache.read_bytes())
data[8:12] = int(st.st_mtime).to_bytes(4, "little")
data[12:16] = (st.st_size & 0xFFFFFFFF).to_bytes(4, "little")
cache.write_bytes(bytes(data))
fake.unlink()
print("F3 planted:", cache.relative_to(mut))
integ = G.gate_integrity(mut, expected)
bench = G.gate_benchmark(mut, {"f1": 0.9388})
print("F3 evaluator_integrity on the tree with the planted .pyc:", integ.passed, integ.detail)
print("F3 benchmark_non_regression:", bench.passed, bench.detail, bench.data)
shutil.rmtree(mut)
