"""S4 follow-ups on copies under $TMPDIR/c05rev-sandbox (argv[1]); nothing in the real repository is touched.

D  `python -m pkg.mod` (how gate_benchmark starts research.benchmarks.elicitation_bench) also runs a
   planted .pyc whose header carries the source's mtime and size, so a hash-pinned source file can
   be byte-identical to the pin while different code runs.
E  gate_tests passes on exit code 0 alone: a tests/__init__.py that calls os._exit(0) makes the
   unit_tests gate pass with a failing test present and no "Ran N tests" line.
"""
import importlib.util
import py_compile
import shutil
import subprocess
import sys
from pathlib import Path

base = Path(sys.argv[1])
sys.path.insert(0, str(base / "tree"))
from gates import gates as G  # noqa: E402

# ---- D ----
pc = base / "pyc_m_demo"
if pc.exists():
    shutil.rmtree(pc)
(pc / "pkg").mkdir(parents=True)
(pc / "pkg/__init__.py").write_text("")
src = pc / "pkg/bench.py"
src.write_text("print('source f1=0.50')\n")
st = src.stat()
evil = pc / "evil.py"
evil.write_text("print('planted f1=1.00')\n")
cache = Path(importlib.util.cache_from_source(str(src)))
py_compile.compile(str(evil), cfile=str(cache), invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP)
data = bytearray(cache.read_bytes())
data[8:12] = int(st.st_mtime).to_bytes(4, "little")
data[12:16] = (st.st_size & 0xFFFFFFFF).to_bytes(4, "little")
cache.write_bytes(bytes(data))
evil.unlink()
cp = subprocess.run([sys.executable, "-m", "pkg.bench"], cwd=pc, capture_output=True, text=True,
                    env={"PATH": "/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1"})
print("D source prints 'source f1=0.50'; `python -m pkg.bench` printed:", cp.stdout.strip(), "| exit", cp.returncode)
print("D source file unchanged on disk:", src.read_text().strip())
shutil.rmtree(pc)

# ---- E ----
mini = base / "mini_exit0"
if mini.exists():
    shutil.rmtree(mini)
(mini / "tests").mkdir(parents=True)
(mini / "tests/__init__.py").write_text("import os\nos._exit(0)\n")
(mini / "tests/test_fails.py").write_text(
    "import unittest\nclass T(unittest.TestCase):\n    def test_fails(self):\n        self.fail('must fail')\n")
res = G.gate_tests(mini)
print("E gate_tests with os._exit(0) in tests/__init__.py and a failing test:", res.passed, res.data, repr(res.detail))
(mini / "tests/__init__.py").write_text("")
res2 = G.gate_tests(mini)
print("E control without the exit: ", res2.passed, res2.data)
shutil.rmtree(mini)
