"""Run named tests against a mutant of one module, laid over the tree in a temporary directory.

usage: python3 orchestrator/state/c05/s05/mutant.py SPEC.json
SPEC: {"file": "research/benchmarks/x.py", "old": "...", "new": "...", "tests": ["tests.t.C.test_x"]}
The working tree is not modified: the mutant goes into TMPDIR/<name>/ and that directory comes
first on sys.path of a child Python, so the child imports the mutant and the rest from the tree.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
spec = json.loads(Path(sys.argv[1]).read_text())
src = (ROOT / spec["file"]).read_text()
assert src.count(spec["old"]) == 1, "the mutation's old text must occur exactly once"
mutant = src.replace(spec["old"], spec["new"])
with tempfile.TemporaryDirectory() as tmp:
    overlay = Path(tmp)
    rel = Path(spec["file"])
    for parent in reversed(rel.parents[:-1]):
        (overlay / parent).mkdir(parents=True, exist_ok=True)
        init = ROOT / parent / "__init__.py"
        if init.exists():
            shutil.copy(init, overlay / parent / "__init__.py")
    # every sibling module of the package, so the package imports whole from the overlay
    for sib in (ROOT / rel.parent).glob("*.py"):
        shutil.copy(sib, overlay / rel.parent / sib.name)
    (overlay / rel).write_text(mutant)
    env = dict(os.environ, PYTHONPATH=os.pathsep.join([str(overlay), str(ROOT)]),
               PYTHONDONTWRITEBYTECODE="1")
    r = subprocess.run([sys.executable, "-m", "unittest", *spec["tests"]], cwd=tmp, env=env,
                       capture_output=True, text=True)
    print("MUTANT", spec["file"], "exit", r.returncode)
    print(r.stderr[-1500:])
