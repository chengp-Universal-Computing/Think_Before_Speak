"""EXP-0038, runner session 49: do the drill's new tests (version 3) catch the old behaviour?

    python3 research/experiments/EXP-0038/drill_mutations.py

Each mutant is applied to a temporary copy of the tree (research, tbs, docs, tests, gates and the
orchestrator code, without its state), and the drill's tests run there. Nothing in the working tree
changes. E8: start() without ensure_branch (version 2's resume). E2: a drill that writes no stale
lock."""
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
TARGET = "research/experiments/exp_0038_recovery_drill.py"
MUTANTS = (
    ("E8", "start() runs without ensure_branch (version 2's resume)",
     '            r.git.ensure_branch(r.cfg["branch"])\n            return r.run()', "            return r.run()"),
    ("E2", "the drill writes no stale lock",
     "        lock_path.write_text(str(pid))\n", "        pass\n"),
)


def copy_tree(dest: Path) -> None:
    for d in ("research", "tbs", "docs", "tests", "gates"):
        shutil.copytree(ROOT / d, dest / d, ignore=shutil.ignore_patterns("__pycache__", "state"))
    shutil.copytree(ROOT / "orchestrator", dest / "orchestrator",
                    ignore=shutil.ignore_patterns("__pycache__", "state", "token_ledger", "checkpoints"))


for fid, what, old, new in MUTANTS:
    with tempfile.TemporaryDirectory(prefix="tbs-s49-drill-") as tmp:
        copy = Path(tmp)
        copy_tree(copy)
        p = copy / TARGET
        text = p.read_text(encoding="utf-8")
        n = text.count(old)
        if n != 1:
            print(fid, "not applicable", n)
            continue
        p.write_text(text.replace(old, new), encoding="utf-8")
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        cp = subprocess.run([sys.executable, "-m", "unittest", "tests.test_exp_0038_recovery_drill"], cwd=copy,
                            capture_output=True, text=True, env=env, timeout=600)
        failing = sorted(set(re.findall(r"^(?:FAIL|ERROR): (\w+)", cp.stderr, flags=re.M)))
        tail = [x for x in cp.stderr.splitlines() if x.startswith(("Ran", "OK", "FAILED"))]
        print(fid, "caught" if cp.returncode else "SURVIVED", what, "|", " ".join(tail), failing)
