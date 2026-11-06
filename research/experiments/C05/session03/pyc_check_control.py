"""Positive control for pyc_and_shadow_check.py: plant a .pyc and a root json.py in a copy; the check must flag both.

    python3 research/experiments/C05/session03/pyc_check_control.py COPY > research/experiments/C05/session03/pyc_check_control.out 2>&1

COPY: a fresh `git archive bf3ad7f` extraction (only COPY is changed).
"""
import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path

copy = Path(sys.argv[1]).resolve()
here = Path(__file__).resolve()
src = copy / "tbs/concept.py"
st = src.stat()
code = compile("print('planted')\n", str(src), "exec", dont_inherit=True)
import marshal  # noqa: E402
header = importlib.util.MAGIC_NUMBER + (0).to_bytes(4, "little") + (int(st.st_mtime) & 0xFFFFFFFF).to_bytes(4, "little") \
    + (st.st_size & 0xFFFFFFFF).to_bytes(4, "little")
cache = Path(importlib.util.cache_from_source(str(src)))
cache.parent.mkdir(exist_ok=True)
cache.write_bytes(header + marshal.dumps(code))
probe = subprocess.run([sys.executable, "-c", "import tbs.concept"], cwd=copy, capture_output=True, text=True)
print("import tbs.concept in the copy (planted .pyc) printed:", (probe.stdout + probe.stderr).strip()[:200])
(copy / "json.py").write_text("raise SystemExit('shadow')\n")
target = copy / "research/experiments/C05/session03"
target.mkdir(parents=True, exist_ok=True)
shutil.copy(here.parent / "pyc_and_shadow_check.py", target / "pyc_and_shadow_check.py")
out = subprocess.run([sys.executable, "-I", str(target / "pyc_and_shadow_check.py")], capture_output=True, text=True)
print(out.stdout + out.stderr)
