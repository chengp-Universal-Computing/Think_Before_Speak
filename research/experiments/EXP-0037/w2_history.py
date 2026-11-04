"""EXP-0037 second review, W2: where EXP-0027/mutations' two differing rows come from.

    python3 research/experiments/EXP-0037/w2_history.py

EXP-0027's planted-fault table (its lines 124 to 132) was written at dc39ecb, and two of its rows
differ from today's output: line 129 ("the intent's references ignored ... | 2 cases") and line
132 ("the `left_out` override dropped | 5"). The mutation driver
(``research/experiments/exp_0027_mutations.py``) has not changed since dc39ecb, so the change is in
what it reads: the conformance cases (``docs/protocol/conformance/packets-0.2.json``) or the code it
plants faults in (``tbs/packet02.py``).

For each tree below, the script extracts committed files (``git archive``) into a temporary
directory, runs ``python3 -m research.experiments.exp_0027_mutations`` there, and prints the two
rows. The mixed trees take one commit's tree and another commit's cases file, to tell the cases
from the code. Nothing in the working tree changes; written by runner session 49.
"""

from __future__ import annotations

import io
import os
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CASES = "docs/protocol/conformance/packets-0.2.json"
ROWS = ("the intent's references ignored", "left_out override dropped")
# (label, commit of the tree, commit of the cases file)
TREES = (
    ("dc39ecb (EXP-0027's commit)", "dc39ecb", "dc39ecb"),
    ("3c32f4b (session 31)", "3c32f4b", "3c32f4b"),
    ("f222b04 (session 32)", "f222b04", "f222b04"),
    ("HEAD", "HEAD", "HEAD"),
    ("dc39ecb code, HEAD cases", "dc39ecb", "HEAD"),
    ("HEAD code, dc39ecb cases", "HEAD", "dc39ecb"),
)


def git(*args: str) -> bytes:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, check=True).stdout


def run_tree(tree: str, cases: str) -> tuple[int, str]:
    with tempfile.TemporaryDirectory(prefix="tbs-w2-") as tmp:
        with tarfile.open(fileobj=io.BytesIO(git("archive", "--format=tar", tree))) as tf:
            tf.extractall(tmp, filter="data")
        (Path(tmp) / CASES).write_bytes(git("show", f"{cases}:{CASES}"))
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
        cp = subprocess.run([sys.executable, "-m", "research.experiments.exp_0027_mutations"], cwd=tmp,
                            capture_output=True, text=True, env=env, timeout=600)
        return cp.returncode, cp.stdout + (cp.stderr if cp.returncode else "")


def main() -> int:
    print("HEAD", git("rev-parse", "--short", "HEAD").decode().strip())
    for label, tree, cases in TREES:
        code, out = run_tree(tree, cases)
        print(f"== {label}: exit {code}")
        for line in out.splitlines():
            if any(r in line for r in ROWS):
                print("  " + line[:330])
    return 0


if __name__ == "__main__":
    sys.exit(main())
