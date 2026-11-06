"""Negative controls for P01's test: mutate the patched runner.py in a scratch copy, run the test.

Usage: python3 -I -B mutants.py MUT_TREE
MUT_TREE: a scratch copy of the patched clone's working tree (with tests/test_runner_titles.py).
Each mutant replaces one exact string (asserted to occur once), runs
`python3 -B -m unittest tests.test_runner_titles` from MUT_TREE, records the outcome, and restores
the original file. Prints one line per mutant: KILLED (test failed) or SURVIVED (test passed).
"""
import subprocess
import sys
from pathlib import Path

tree = Path(sys.argv[1])
p = tree / "orchestrator/runner.py"
orig = p.read_text(encoding="utf-8")

MUTANTS = [
    ("M1 revert the call site (the unpatched title)",
     "self._default_title(k, n, rec, self._changed())",
     'f"Cycle {self.label(k)} session {n}: verified progress"'),
    ("M2 working sessions treated as failed",
     'if rec.get("ok") is not False:', 'if rec.get("ok") is not True:'),
    ("M3 failed sessions treated as working",
     'if rec.get("ok") is not False:', "if True:"),
    ("M4 ledger-only check broken",
     'what = "runner records only" if changed and set(changed) <= ledgers else "its gated changes"',
     'what = "its gated changes"'),
    ("M5 wrong exit code in the title",
     "status = f\"failed (exit {rec.get('exit_code')})\"", "status = f\"failed (exit {rec.get('ok')})\""),
    ("M6 usage-limit branch says progress",
     'status = "stopped by a usage limit"', 'status = "verified progress"'),
    ("M7 timed-out branch says progress",
     'status = "timed out"', 'status = "verified progress"'),
    ("M8 interrupted branch says progress",
     'status = "interrupted by a runner restart"', 'status = "verified progress"'),
    ("M9 non-ledger changes say progress",
     'else "its gated changes"', 'else "verified progress"'),
]

try:
    for name, old, new in MUTANTS:
        assert orig.count(old) == 1, (name, orig.count(old))
        p.write_text(orig.replace(old, new), encoding="utf-8")
        cp = subprocess.run([sys.executable, "-B", "-m", "unittest", "tests.test_runner_titles"],
                            cwd=tree, capture_output=True, text=True, timeout=300)
        last = (cp.stderr.strip().splitlines() or ["?"])[-1]
        print(f"{'KILLED  ' if cp.returncode else 'SURVIVED'} rc={cp.returncode} {name} | {last}", flush=True)
finally:
    p.write_text(orig, encoding="utf-8")
cp = subprocess.run([sys.executable, "-B", "-m", "unittest", "tests.test_runner_titles"],
                    cwd=tree, capture_output=True, text=True, timeout=300)
print(f"restored original: rc={cp.returncode} | {(cp.stderr.strip().splitlines() or ['?'])[-1]}")
