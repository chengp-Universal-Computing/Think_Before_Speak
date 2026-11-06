"""Reviewer scratch (vnext-infra): show mutants M8 and M18 are not equivalent. Applies each to
SCRATCH/mut_tree only, runs a probe there, restores the file. python3 -B SCRATCH/confirm_survivors.py"""
import subprocess
import sys
from pathlib import Path

TREE = Path("/tmp/claude-501/s08rev-vnext-infra/tree")
MUT = Path("/tmp/claude-501/s08rev-vnext-infra/scratch/mut_tree")
SFS = "research/benchmarks/selected_fact_set.py"
HAR = "research/benchmarks/vnext_harness.py"


def apply(rel, old, new):
    src = (TREE / rel).read_text()
    assert src.count(old) == 1
    (MUT / rel).write_text(src.replace(old, new))
    return src


M8 = '''
import sys; sys.path.insert(0, ".")
from research.benchmarks import selected_fact_set as S
from tests.test_selected_fact_set import example, with_fact
sfs = with_fact(example(), "approver", source=[{"document": "answers.md", "span": "Q: Who reviews?"}])
sfs = with_fact(sfs, "days", derived_from=["approver"])
print("M8 mutant on the sourced-missing case:", S.problems(sfs) or "VALID (accepted)")
'''
M18 = '''
import os, sys, tempfile; sys.path.insert(0, ".")
from research.benchmarks import vnext_harness as H
d = tempfile.mkdtemp(dir="/tmp/claude-501/s08rev-vnext-infra/scratch")
open(os.path.join(d, "a.txt"), "w").write("x")
os.mkfifo(os.path.join(d, "fifo"))
print("M18 mutant on a FIFO:", [f["path"] for f in H.dataset_manifest(d)["files"]])
'''
src = apply(SFS, 'memo[n] = f["role"] != "missing" and bool(', "memo[n] = bool(")
try:
    print(subprocess.run([sys.executable, "-B", "-c", M8], cwd=MUT, capture_output=True, text=True).stdout.strip())
finally:
    (MUT / SFS).write_text(src)
src = apply(HAR, "if not p.is_file():", "if False:")
try:
    try:
        r = subprocess.run([sys.executable, "-B", "-c", M18], cwd=MUT, capture_output=True, text=True, timeout=15)
        print(r.stdout.strip(), r.stderr.strip()[-200:])
    except subprocess.TimeoutExpired:
        print("M18 mutant on a FIFO: no answer within 15 s (blocked reading the FIFO)")
finally:
    (MUT / HAR).write_text(src)
print("restored:", all((MUT / r).read_text() == (TREE / r).read_text() for r in (SFS, HAR)))
