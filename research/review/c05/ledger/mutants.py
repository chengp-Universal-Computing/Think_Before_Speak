"""Negative controls for the usage ledger (review topic `ledger`, checks L4 and L5).

Each mutant copies the clean tree ($TMPDIR/c05rev-ledger/tree, an archive of bf3ad7f) to its own
directory, applies one textual change to the code under review, checks the change applied exactly
once, and runs the named test modules there. A mutant is "killed" when the tests fail.

    python3 research/review/c05/ledger/mutants.py > research/review/c05/ledger/mutants.out 2>&1
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

TMP = Path(os.environ.get("TMPDIR", "/tmp"))
TREE = TMP / "c05rev-ledger/tree"
MUT = TMP / "c05rev-ledger/mut"

LEDGER = "orchestrator/usage_ledger.py"
SOURCES = "orchestrator/usage_sources.py"
RUNNER = "orchestrator/runner.py"
T_LEDGER = ["tests.test_usage_ledger"]
T_RUNNER = ["tests.test_runner_v2.FailClosedUsage"]

MUTANTS = [
    ("M1 dedup removed", LEDGER,
     'if ev["event_id"] in seen_ids or content in seen_content:', "if False:", T_LEDGER),
    ("M2 content dedup removed (id dedup kept)", LEDGER,
     'if ev["event_id"] in seen_ids or content in seen_content:', 'if ev["event_id"] in seen_ids:', T_LEDGER),
    ("M3 cache read counted twice in total()", LEDGER,
     "return sum(int(usage.get(k) or 0) for k in FIELDS) if usage else 0",
     "return (sum(int(usage.get(k) or 0) for k in FIELDS) + int(usage.get('cache_read_input_tokens') or 0)) if usage else 0",
     T_LEDGER),
    ("M4 input-includes-cache not normalized (cache double counted)", LEDGER,
     'out["input_tokens"] -= cache', "pass", T_LEDGER),
    ("M5 UNKNOWN treated as 0 (unknown not an open item)", LEDGER,
     "return len(self.unknown) + len(self.partial) + len(self.conflicts) + len(self.corrupt)",
     "return len(self.partial) + len(self.conflicts) + len(self.corrupt)", T_LEDGER),
    ("M6 partial treated as final", LEDGER,
     'state[inv] = ("partial", _max_fields(e["usage"] for e in partials), partials[-1],',
     'state[inv] = ("final", _max_fields(e["usage"] for e in partials), partials[-1],', T_LEDGER),
    ("M7 budget_decision fail-open (dispatch on incomplete totals)", LEDGER,
     "    if totals.complete:\n        ok = used < budget", "    if True:\n        ok = used < budget", T_LEDGER),
    ("M8 torn line not ended before next append", LEDGER,
     'os.write(fd, b"\\n")  # end a torn line left by a crash', "pass  # mutant", T_LEDGER),
    ("M9 corrupt lines ignored (not reported)", LEDGER,
     "    corrupt = [dict(c) for c in corrupt]\n", "    corrupt = []\n", T_LEDGER),
    ("M10 source: last result usage instead of modelUsage (the v1 bug)", SOURCES,
     'mu = last.get("modelUsage")', "mu = None", T_LEDGER),
    ("M11 runner ignores usage_unknown (dispatches anyway)", RUNNER,
     '            if not decision["may_dispatch"]:\n                if decision["complete"]:',
     '            if not decision["may_dispatch"] and decision["complete"]:\n                if decision["complete"]:',
     T_RUNNER),
    ("M12 runner records a partial result as final", RUNNER,
     'self.usage.append(make_event(inv, "partial", usage=lower,', 'self.usage.append(make_event(inv, "final", usage=lower,',
     T_RUNNER),
    ("M13 runner writes no started event", RUNNER,
     '        self.usage.append(make_event(inv, "started", kind="session", lineage_id=sid, source="runner",\n'
     '                                     at=iso(now), event_id=f"{inv}/started"))\n', "", T_LEDGER + T_RUNNER),
    ("M14 fsync removed", LEDGER, "                os.fsync(fd)\n", "", T_LEDGER),
]


def main() -> int:
    if MUT.exists():
        shutil.rmtree(MUT)
    MUT.mkdir(parents=True)
    rows = []
    for name, rel, old, new, tests in MUTANTS:
        d = MUT / name.split()[0]
        shutil.copytree(TREE, d)
        p = d / rel
        src = p.read_text()
        n = src.count(old)
        if n != 1:
            rows.append((name, f"NOT APPLIED (pattern found {n} times)", None))
            continue
        p.write_text(src.replace(old, new))
        cp = subprocess.run([sys.executable, "-m", "unittest", *tests], cwd=d, capture_output=True, text=True,
                            timeout=600)
        tail = [ln for ln in cp.stderr.splitlines() if ln.startswith(("Ran ", "OK", "FAILED"))]
        failing = sorted({ln.split("(")[1].split(")")[0].split(".")[-1]
                          for ln in cp.stderr.splitlines() if ln.startswith(("FAIL:", "ERROR:"))})
        rows.append((name, f"exit {cp.returncode} {' | '.join(tail)}", failing))
    for name, res, failing in rows:
        verdict = "KILLED" if res.startswith("exit 1") else ("SURVIVED" if res.startswith("exit 0") else "N/A")
        print(f"{verdict:8} {name}: {res}")
        for f in failing or []:
            print(f"           failing: {f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
