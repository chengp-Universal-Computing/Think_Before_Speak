"""EXP-0038, runner session 49: do the drill's new tests (version 3) catch the old behaviour?

    python3 research/experiments/EXP-0038/drill_mutations.py

Each mutant is applied to a temporary copy of the tree (research, tbs, docs, tests, gates and the
orchestrator code, without its state), and the drill's tests run there. Nothing in the working tree
changes. E8: start() without ensure_branch (version 2's resume). E2: a drill that writes no stale
lock. E10 (session 50): the gates kill moved from the gate call into commit_all, the second
review's probe. E7 and E6 (session 51): the drill misreads the two observations those pins rest on.
A mutant is one or more (old, new) edits, each of whose old text occurs once."""
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
TARGET = "research/experiments/exp_0038_recovery_drill.py"
GATES_KILL = '            if point == "gates" and counts["gates"] == KILL_AT:\n                kill("gates")\n'
COMMIT_ALL = "        def commit_all(self, message, exclude=None):\n"
MUTANTS = (
    ("E8", "start() runs without ensure_branch (version 2's resume)",
     (('            r.git.ensure_branch(r.cfg["branch"])\n            return r.run()', "            return r.run()"),)),
    ("E2", "the drill writes no stale lock",
     (("        lock_path.write_text(str(pid))\n", "        pass\n"),)),
    ("E10", "the gates kill moved from the gate call into commit_all",
     ((GATES_KILL, ""), (COMMIT_ALL, COMMIT_ALL + GATES_KILL))),  # both bodies are indented alike
    # session 51: the observations behind the E7 and E6 pins
    ("E7", "a session record without integrated is read as committed",
     (('"state_integrated": {str(s["n"]): s.get("integrated") for s', '"state_integrated": {str(s["n"]): s.get("integrated", "committed") for s'),)),
    ("E6", "the state's work commit is read from its checkpoint_commit",
     (('("state", cyc.get("work_commit"))', '("state", cyc.get("checkpoint_commit"))'),)),
)


def copy_tree(dest: Path) -> None:
    for d in ("research", "tbs", "docs", "tests", "gates"):
        shutil.copytree(ROOT / d, dest / d, ignore=shutil.ignore_patterns("__pycache__", "state"))
    shutil.copytree(ROOT / "orchestrator", dest / "orchestrator",
                    ignore=shutil.ignore_patterns("__pycache__", "state", "token_ledger", "checkpoints"))


for fid, what, edits in MUTANTS:
    with tempfile.TemporaryDirectory(prefix="tbs-s49-drill-") as tmp:
        copy = Path(tmp)
        copy_tree(copy)
        p = copy / TARGET
        text = p.read_text(encoding="utf-8")
        counts = [text.count(old) for old, _ in edits]
        if counts != [1] * len(edits):
            print(fid, "not applicable", counts)
            continue
        for old, new in edits:
            text = text.replace(old, new)
        p.write_text(text, encoding="utf-8")
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        cp = subprocess.run([sys.executable, "-m", "unittest", "tests.test_exp_0038_recovery_drill"], cwd=copy,
                            capture_output=True, text=True, env=env, timeout=600)
        failing = sorted(set(re.findall(r"^(?:FAIL|ERROR): (\w+)", cp.stderr, flags=re.M)))
        tail = [x for x in cp.stderr.splitlines() if x.startswith(("Ran", "OK", "FAILED"))]
        print(fid, "caught" if cp.returncode else "SURVIVED", what, "|", " ".join(tail), failing)
