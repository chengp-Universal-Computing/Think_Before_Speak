"""Cycle 05.1: run the defect tests against the unpatched base and against a candidate commit.

    python3 -B research/experiments/C05_1/reproduce.py --candidate <commit> --out research/experiments/C05_1/reproduce

For each commit, a clean ``git archive`` copy is made in a temporary directory. The base copy gets
the candidate's ``tests/test_c05_1_*.py`` (the tests are the same files in both runs; only the code
under test differs). Each test module runs under a small ``unittest`` driver (``DRIVER``) that records every test's
outcome; its output is saved as ``<out>/<side>/<module>.out``; ``summary.json`` lists every test's outcome on both sides.
A defect is reproduced when its test fails on the base; it is repaired when the same test passes on
the candidate. No model calls; temporary repositories only.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tarfile
import io
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BASE = "35a144bb1aaab0ef4ebf0d31982ef349c6ee803d"
MODULES = ("recovery", "ledger", "failed_sessions", "agent_files", "gate_isolation", "frozen_gating")


def archive(commit: str, dest: Path) -> None:
    data = subprocess.run(["git", "archive", "--format=tar", commit], cwd=ROOT, capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(data)) as tf:
        tf.extractall(dest, filter="data")


DRIVER = """\
import json, sys, unittest
suite = unittest.defaultTestLoader.loadTestsFromName(sys.argv[1])
class R(unittest.TextTestResult):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.out = {}
    def addSuccess(self, t):
        super().addSuccess(t)
        self.out.setdefault(t.id(), "ok")
    def addFailure(self, t, e):
        super().addFailure(t, e)
        self.out[t.id()] = "FAIL"
    def addError(self, t, e):
        super().addError(t, e)
        self.out[t.id()] = "ERROR"
    def addSkip(self, t, r):
        super().addSkip(t, r)
        self.out[t.id()] = "skipped"
    def addSubTest(self, t, st, e):
        super().addSubTest(t, st, e)
        if e is not None:
            self.out[t.id()] = "FAIL" if issubclass(e[0], t.failureException) else "ERROR"
r = unittest.TextTestRunner(verbosity=2, resultclass=R).run(suite)
print("TBS_RESULTS " + json.dumps(r.out, sort_keys=True))
"""


def run(tree: Path, module: str, out: Path) -> dict:
    env = {k: v for k, v in os.environ.items() if k not in ("TBS_RUNNER_CHILD", "PYTHONPATH")}
    t0 = time.time()
    cp = subprocess.run([sys.executable, "-B", "-c", DRIVER, f"tests.test_c05_1_{module}"], cwd=tree,
                        capture_output=True, text=True, env=env, timeout=1800)
    text = cp.stderr + cp.stdout
    out.write_text(text + f"\nexit={cp.returncode}\n")
    line = next((l for l in cp.stdout.splitlines() if l.startswith("TBS_RESULTS ")), None)
    tests = {k.split("tests.test_c05_1_", 1)[-1]: v for k, v in json.loads(line[len("TBS_RESULTS "):]).items()} if line else {}
    tail = [l for l in text.splitlines() if l.startswith(("Ran ", "OK", "FAILED"))]
    return {"exit": cp.returncode, "seconds": round(time.time() - t0, 1), "tail": tail, "tests": tests}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidate", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    cand = subprocess.run(["git", "rev-parse", a.candidate], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    out = Path(a.out)
    summary = {"base": BASE, "candidate": cand, "started_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               "python": sys.version.split()[0], "results": {}}
    with tempfile.TemporaryDirectory(prefix="tbs-c051-repro-") as t:
        trees = {"base": Path(t) / "base", "candidate": Path(t) / "candidate"}
        archive(BASE, trees["base"])
        archive(cand, trees["candidate"])
        for m in MODULES:  # the candidate's tests, unchanged, on the base code
            src = trees["candidate"] / f"tests/test_c05_1_{m}.py"
            (trees["base"] / f"tests/test_c05_1_{m}.py").write_bytes(src.read_bytes())
        for side, tree in trees.items():
            d = out / side
            d.mkdir(parents=True, exist_ok=True)
            summary["results"][side] = {m: run(tree, m, d / f"{m}.out") for m in MODULES}
    summary["ended_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    rows = {}
    for side in ("base", "candidate"):
        for m, r in summary["results"][side].items():
            for k, v in r["tests"].items():
                rows.setdefault(k, {})[side] = v
    summary["per_test"] = rows
    summary["reproduced_then_repaired"] = sorted(k for k, v in rows.items() if v.get("base") in ("FAIL", "ERROR") and v.get("candidate") == "ok")
    summary["pass_on_both"] = sorted(k for k, v in rows.items() if v.get("base") == "ok" and v.get("candidate") == "ok")
    summary["not_passing_on_candidate"] = sorted(k for k, v in rows.items() if v.get("candidate") != "ok")
    (out / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    print(json.dumps({k: (len(v) if isinstance(v, list) else v) for k, v in summary.items()
                      if k in ("base", "candidate", "reproduced_then_repaired", "pass_on_both", "not_passing_on_candidate")}, indent=1))
    print("not passing on the candidate:", summary["not_passing_on_candidate"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
