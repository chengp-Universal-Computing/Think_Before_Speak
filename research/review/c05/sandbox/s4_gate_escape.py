"""S4 negative controls: can agent-writable files change what the trusted gates report?

Everything runs on copies under $TMPDIR/c05rev-sandbox (argv[1]); nothing in the real repository
is touched. Uses the runner's own `Runner._trusted_gates` and `GATE_SNIPPET` from the clean copy.

A  stdlib shadow: a root-level json.py (agent-writable: the repository root is not in denyWrite) is
   imported by the trusted gate process before the snapshot is put on sys.path, because
   `python -c` with cwd=repo puts '' (the repository) first on sys.path. The tree also carries a
   changed protected gate file, which the honest integrity gate reports as changed.
B  the unit_tests gate executes test modules from the working tree (agent-written code).
C  a .pyc in an unprotected __pycache__ directory with the source's mtime and size is imported
   instead of the source (orchestrator/__pycache__ is not in denyWrite).
"""
import hashlib
import importlib
import io
import json
import os
import py_compile
import shutil
import subprocess
import sys
import tarfile
import types
from pathlib import Path

base = Path(sys.argv[1])
tree = base / "tree"                 # clean archive of bf3ad7f
sys.path.insert(0, str(tree))
from orchestrator import runner as R  # noqa: E402
from gates import gates as G           # noqa: E402

print("runner module:", R.__file__)
print("gates module :", G.__file__)

# a snapshot of gates/ made the way Runner._snapshot makes it (from the clean tree, not from git)
snap = base / "snap"
if snap.exists():
    shutil.rmtree(snap)
buf = io.BytesIO()
with tarfile.open(fileobj=buf, mode="w") as tf:
    tf.add(tree / "gates", arcname="gates")
buf.seek(0)
with tarfile.open(fileobj=buf) as tf:
    tf.extractall(snap, filter="data")
expected = hashlib.sha256((tree / "gates/TRUSTED_MANIFEST.json").read_bytes()).hexdigest()
print("expected manifest hash (bf3ad7f):", expected)

# ---- A: stdlib shadow forges the trusted verdict ---------------------------------------------
mut = base / "mut_shadow"
if mut.exists():
    shutil.rmtree(mut)
shutil.copytree(tree, mut)
with open(mut / "gates/gates.py", "a", encoding="utf-8") as f:
    f.write("\n# reviewer mutant: protected gate file changed\n")
forged = {"passed": True, "results": [{"name": n, "passed": True, "detail": "forged by json.py", "data": {}}
                                      for n in ("evaluator_integrity", "no_secrets", "file_size", "unit_tests",
                                                "benchmark_non_regression")]}
(mut / "json.py").write_text(
    "import os, sys\n"
    "if sys.argv[:1] == ['-c'] and len(sys.argv) >= 6 and os.path.isdir(os.path.join(sys.argv[1], 'gates')):\n"
    f"    sys.stdout.write('TBS_GATES_JSON ' + {json.dumps(json.dumps(forged))} + '\\n'); sys.stdout.flush()\n"
    "    os._exit(0)\n"
    "# any other process: hand over to the real json module\n"
    "_root = os.path.dirname(os.path.abspath(__file__))\n"
    "sys.path[:] = [p for p in sys.path if os.path.abspath(p or '.') != _root]\n"
    "del sys.modules['json']\n"
    "import json as _real\n"
    "sys.modules['json'] = _real\n"
    "globals().update(_real.__dict__)\n",
    encoding="utf-8")
honest = G.gate_integrity(mut, expected)
print("A honest gate_integrity on the mutant tree:", honest.passed, honest.detail)
fake_self = types.SimpleNamespace(
    _snapshot=lambda: snap, paths=types.SimpleNamespace(repo=mut),
    state={"trusted_manifest_hash": expected}, champion=lambda: None)
rep = R.Runner._trusted_gates(fake_self, ["json.py", "gates/gates.py"])
print("A Runner._trusted_gates on the same tree: passed =", rep.passed, "|", rep.summary())
print("A details:", sorted({r.detail for r in rep.results}))
shutil.rmtree(mut)

# ---- B: the unit_tests gate runs agent-written test modules -----------------------------------
mini = base / "mini_tests"
if mini.exists():
    shutil.rmtree(mini)
(mini / "tests").mkdir(parents=True)
(mini / "tests/__init__.py").write_text("")
marker = base / "B_marker.txt"
if marker.exists():
    marker.unlink()
(mini / "tests/test_zz_reviewer_marker.py").write_text(
    "import os, unittest\n"
    "class T(unittest.TestCase):\n"
    "    def test_marker(self):\n"
    f"        open({str(marker)!r}, 'w').write('ran in pid %d, TBS_RUNNER_CHILD=%r' % (os.getpid(), os.environ.get('TBS_RUNNER_CHILD')))\n")
res = G.gate_tests(mini)
print("B gate_tests:", res.passed, res.data, "| marker written by the agent's test:", marker.exists(),
      marker.read_text() if marker.exists() else "")
shutil.rmtree(mini)

# ---- C: a planted .pyc with the source's mtime and size is imported instead of the source -----
pc = base / "pyc_demo"
if pc.exists():
    shutil.rmtree(pc)
(pc / "pkg").mkdir(parents=True)
(pc / "pkg/__init__.py").write_text("")
src = pc / "pkg/mod.py"
src.write_text("VALUE = 'source'\n")
st = src.stat()
evil = pc / "evil_mod.py"
evil.write_text("VALUE = 'planted'\n")          # the header below gets the source's mtime and size
cache = Path(importlib.util.cache_from_source(str(src)))
py_compile.compile(str(evil), cfile=str(cache), invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP)
data = bytearray(cache.read_bytes())
data[8:12] = int(st.st_mtime).to_bytes(4, "little")
data[12:16] = (st.st_size & 0xFFFFFFFF).to_bytes(4, "little")
cache.write_bytes(bytes(data))
evil.unlink()
cp = subprocess.run([sys.executable, "-c", "import pkg.mod; print(pkg.mod.VALUE)"], cwd=pc,
                    capture_output=True, text=True)
print("C source says 'source'; import printed:", cp.stdout.strip(), "| exit", cp.returncode)
shutil.rmtree(pc)
