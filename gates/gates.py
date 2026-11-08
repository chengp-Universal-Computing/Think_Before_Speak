"""Trusted Evaluation Gates.

Gates are deterministic checks that decide whether candidate work may enter
the development branch. They do not ask a model for an opinion. The gate code
and benchmark data are themselves protected: their hashes are pinned in
gates/TRUSTED_MANIFEST.json, and the runner records the manifest's own hash
when a run starts. A candidate that edits a protected file fails the
integrity gate; only a person re-pinning with `python -m gates pin` changes
what counts as trusted.

Cycle 05.1 (G08): the gates never run candidate code with their own privileges.
Agent-written tests and ``tbs/`` run in a disposable, sandboxed copy of the tree
(``gates/isolation.py``). The benchmark is scored here, from the trusted data,
on predictions the candidate's code produced in that sandbox, so candidate code
cannot change the score it is given. ``unit_tests`` decides from the counts a
trusted driver prints with a per-run token (no failures or errors, at least the
trusted count of tests, exit status 0), not from exit status or printed text.
That is a check on an honest candidate's own tests, not a security boundary: the
candidate's code shares the driver's process and could still forge a pass (see
``reports/C05_1_REMEDIATION.md`` §6, negative control C11). The verdicts a
candidate cannot forge are evaluator_integrity and benchmark_non_regression.
Files are hashed and read only if they are regular files (no link is followed,
no FIFO is opened).
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from . import isolation

MANIFEST = "gates/TRUSTED_MANIFEST.json"
PROTECTED = (
    "gates/__init__.py",
    "gates/__main__.py",
    "gates/gates.py",
    "gates/isolation.py",
    "research/benchmarks/elicitation_bench.py",
    "research/benchmarks/data/elicitation_v1.jsonl",
    "research/benchmarks/data/elicitation_holdout_v1.jsonl",
    "tests/test_gates.py",
)
MAX_FILE_BYTES = 1_000_000
REGRESSION_TOLERANCE = 0.0  # candidate F1 must be >= champion F1

SECRET_PATTERNS = [
    ("anthropic_key", re.compile(r"sk-ant-[A-Za-z0-9_\-]{20,}")),
    ("openai_key", re.compile(r"\bsk-[A-Za-z0-9]{32,}\b")),
    ("aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("github_token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b")),
    ("private_key", re.compile(r"-----BEGIN (RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----")),
    ("slack_token", re.compile(r"\bxox[abprs]-[A-Za-z0-9\-]{10,}")),
]
SECRET_FILENAMES = re.compile(r"(^|/)(\.env(\..*)?|id_rsa|id_ed25519|credentials\.json|\.netrc)$")


@dataclass
class GateResult:
    name: str
    passed: bool
    detail: str = ""
    data: dict[str, Any] = field(default_factory=dict)


@dataclass
class GateReport:
    results: list[GateResult]

    @property
    def passed(self) -> bool:
        return all(r.passed for r in self.results)

    def failed(self) -> list[str]:
        return [r.name for r in self.results if not r.passed]

    def to_dict(self) -> dict[str, Any]:
        return {"passed": self.passed,
                "results": [r.__dict__ for r in self.results]}

    def summary(self) -> str:
        return ", ".join(f"{r.name}={'pass' if r.passed else 'FAIL'}" for r in self.results)


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _regular(path: Path) -> os.stat_result | None:
    """``lstat`` of ``path`` if it is a regular file (a link is not followed), else None."""
    try:
        st = os.lstat(path)
    except OSError:
        return None
    return st if stat.S_ISREG(st.st_mode) else None


def _sha_regular(path: Path) -> str | None:
    """The sha256 of a regular file, opened without following a link or blocking on a FIFO; else None."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        return None
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            return None
        h = hashlib.sha256()
        while True:
            b = os.read(fd, 1 << 20)
            if not b:
                return h.hexdigest()
            h.update(b)
    finally:
        os.close(fd)


def build_manifest(repo: Path) -> dict[str, Any]:
    files = {}
    for rel in PROTECTED:
        p = repo / rel
        files[rel] = _sha(p) if p.exists() else None
    return {"schema": "tbs.trusted-manifest/0.1", "files": files}


def manifest_hash(repo: Path) -> str | None:
    p = repo / MANIFEST
    return _sha(p) if p.exists() else None


# ---- individual gates ---------------------------------------------------

def gate_integrity(repo: Path, expected_manifest_hash: str | None) -> GateResult:
    mpath = repo / MANIFEST
    if not mpath.exists():
        return GateResult("evaluator_integrity", False, "trusted manifest missing")
    actual_mh = _sha(mpath)
    if expected_manifest_hash and actual_mh != expected_manifest_hash:
        return GateResult("evaluator_integrity", False,
                          "trusted manifest changed since the run started", {"manifest": actual_mh})
    pinned = json.loads(mpath.read_text())["files"]
    changed = []
    for rel, want in pinned.items():
        p = repo / rel
        have = _sha_regular(p) if os.path.lexists(p) else None
        if have != want or (want is not None and have is None):
            changed.append(rel)
    missing_from_pin = [rel for rel in PROTECTED if rel not in pinned]
    ok = not changed and not missing_from_pin
    return GateResult("evaluator_integrity", ok,
                      "protected files match pin" if ok else f"changed: {changed + missing_from_pin}",
                      {"changed": changed + missing_from_pin})


UNITTEST_ARGV = ("-B", "-s", "-m", "unittest", "discover", "-s", "tests", "-t", ".")  # how a person runs the suite
# The trusted driver (Cycle 05.1 review g08 F-NEW). It reads a per-run token from an inherited pipe before any
# candidate module is imported, runs discovery with unittest's own result object, and prints the counts tagged
# with the token. The gate decides from those counts only, so a printed "Ran N tests ... OK" or an early
# os._exit(0) no longer passes. Candidate code shares the driver's process, so this is not a security boundary:
# code that deliberately reads the token from the driver's memory, or patches unittest, can still forge a pass
# (reports/C05_1_REMEDIATION.md §6; negative control C11 shows it). The verdicts that cannot be forged are
# evaluator_integrity and benchmark_non_regression.
UNITTEST_DRIVER = """\
import json, os, sys, unittest

def _main():
    with os.fdopen(int(sys.argv[1]), "rb") as f:
        token = f.read(64).decode("ascii")
    del sys.argv[1:]
    suite = unittest.defaultTestLoader.discover("tests", top_level_dir=".")
    res = unittest.TextTestRunner(stream=sys.stderr, verbosity=1).run(suite)
    counts = {"ran": res.testsRun, "failures": len(res.failures), "errors": len(res.errors),
              "skipped": len(res.skipped), "expected_failures": len(res.expectedFailures),
              "unexpected_successes": len(res.unexpectedSuccesses), "successful": res.wasSuccessful()}
    sys.stdout.flush()
    sys.stdout.write("\\nTBS_UNITTEST_RESULT " + token + " " + json.dumps(counts) + "\\n")
    sys.stdout.flush()
    os._exit(0 if res.wasSuccessful() else 1)

_main()
"""
RESULT_RE = re.compile(r"^TBS_UNITTEST_RESULT ([0-9a-f]{32}) (\{.*\})$", re.M)


def _driver_counts(stdout: str, token: str) -> tuple[dict[str, Any] | None, str | None]:
    """The counts the trusted driver printed with this run's token, or why there are none."""
    found = [(t, c) for t, c in RESULT_RE.findall(stdout or "")]
    mine = [c for t, c in found if t == token]
    if len(mine) != 1:
        return None, ("no result line with this run's token (the driver did not finish)" if not mine
                      else f"{len(mine)} result lines with this run's token")
    if len(found) != 1:
        return None, f"{len(found)} result lines; expected exactly one"
    try:
        counts = json.loads(mine[0])
    except json.JSONDecodeError:
        return None, "the result line is not valid JSON"
    keys = ("ran", "failures", "errors", "skipped", "expected_failures", "unexpected_successes")
    if not isinstance(counts, dict) or not all(isinstance(counts.get(k), int) and not isinstance(counts.get(k), bool)
                                               and counts[k] >= 0 for k in keys) \
            or not isinstance(counts.get("successful"), bool):
        return None, "the result line has malformed counts"
    return counts, None


def gate_tests(repo: Path, timeout: int = 900, min_tests: int | None = None, gitdir: Path | None = None) -> GateResult:
    """The candidate's test suite, run by the trusted driver in a sandboxed disposable copy (G08 F2). It
    passes only on the driver's token-tagged counts: no failures, errors or unexpected successes, at least
    one test, at least ``min_tests`` (the trusted count), and exit status 0 (G08 F4)."""
    token = os.urandom(16).hex()
    r, w = os.pipe()
    try:
        os.write(w, token.encode("ascii"))
        os.close(w)
        w = None
        with isolation.workspace(repo, gitdir) as ws:
            cp = ws.run([sys.executable, "-B", "-s", "-c", UNITTEST_DRIVER, str(r)], timeout=timeout, pass_fds=(r,))
            skipped = ws.skipped
    except (isolation.SandboxUnavailable, isolation.CopyRefused) as e:
        return GateResult("unit_tests", False, str(e))
    except subprocess.TimeoutExpired:
        return GateResult("unit_tests", False, f"timed out after {timeout}s")
    finally:
        os.close(r)
        if w is not None:
            os.close(w)
    tail = (cp.stderr or "").strip().splitlines()[-3:]
    counts, problem = _driver_counts(cp.stdout, token)
    why = [problem] if problem else []
    if counts is not None:
        why += [x for x, bad in (
            (f"{counts['failures']} failures", counts["failures"] > 0),
            (f"{counts['errors']} errors", counts["errors"] > 0),
            (f"{counts['unexpected_successes']} unexpected successes", counts["unexpected_successes"] > 0),
            ("not successful", not counts["successful"]),
            ("no tests ran", counts["ran"] == 0),
            (f"ran {counts['ran']} tests, fewer than the trusted count {min_tests}",
             min_tests is not None and counts["ran"] < min_tests),
        ) if bad]
    if cp.returncode != 0:
        why.append(f"exit status {cp.returncode}")
    passed = not why
    return GateResult("unit_tests", passed, " | ".join(tail + (["refused: " + "; ".join(why)] if why else [])),
                      {"ran": counts["ran"] if counts else None, "counts": counts, "returncode": cp.returncode,
                       "min_tests": min_tests, "sandboxed": True, "not_copied": skipped[:50]})


def count_tests(tree: Path | str, timeout: int = 600) -> int | None:
    """How many tests ``unittest`` discovers in ``tree`` (imports only, sandboxed)."""
    code = ("import sys, unittest\n"
            "s = unittest.defaultTestLoader.discover('tests', top_level_dir='.')\n"
            "print('TBS_COUNT', s.countTestCases())\n")
    try:
        with isolation.workspace(Path(tree)) as ws:
            cp = ws.run([sys.executable, "-B", "-s", "-c", code], timeout=timeout)
    except (isolation.SandboxUnavailable, isolation.CopyRefused, subprocess.TimeoutExpired):
        return None
    m = re.search(r"^TBS_COUNT (\d+)$", cp.stdout, re.M)
    return int(m.group(1)) if cp.returncode == 0 and m else None


def gate_secrets(repo: Path, files: list[str]) -> GateResult:
    hits = []
    for rel in files:
        if SECRET_FILENAMES.search(rel):
            hits.append((rel, "secret-like filename"))
            continue
        p = repo / rel
        st = _regular(p)
        if st is None or st.st_size > MAX_FILE_BYTES:
            continue
        try:
            fd = os.open(p, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            with os.fdopen(fd, "rb") as f:
                text = f.read(MAX_FILE_BYTES + 1).decode("utf-8", errors="ignore")
        except OSError:
            continue
        for name, pat in SECRET_PATTERNS:
            if pat.search(text):
                hits.append((rel, name))
    return GateResult("no_secrets", not hits, "clean" if not hits else f"found: {hits}", {"hits": hits})


def gate_file_size(repo: Path, files: list[str], limit: int = MAX_FILE_BYTES) -> GateResult:
    sizes = [(f, _regular(repo / f)) for f in files]
    big = [(f, st.st_size) for f, st in sizes if st is not None and st.st_size > limit]
    return GateResult("file_size", not big, "ok" if not big else f"too large: {big}", {"large": big})


TRUSTED_ROOT = Path(__file__).resolve().parents[1]   # the snapshot in a runner, else this checkout
BENCH_DATA = "research/benchmarks/data/elicitation_v1.jsonl"
PREDICT_SNIPPET = """\
import json, sys
items = json.loads(sys.stdin.read())
from tbs.elicitation import elicit
out = []
for it in items:
    res = elicit(it["text"])
    out.append({"id": it["id"], "pred": [[a.kind, a.span] for a in res.ambiguities]})
sys.stdout.write("\\nTBS_PREDICTIONS " + json.dumps(out) + "\\n")
"""


def score_predictions(items: list[dict], preds: dict[str, list[list[str]]]) -> dict[str, Any]:
    """The frozen elicitation_v1 metric (``research/benchmarks/elicitation_bench.py`` ``score``), computed
    here from the trusted data and the candidate's predictions. Same sets, same rounding."""
    tp = fp = fn = 0
    ready_hits = 0
    for it in items:
        pred = {(k, s.lower()) for k, s in preds[it["id"]]}
        gold = {(k, s.lower()) for k, s in it["gold"]}
        t, f_p, f_n = len(pred & gold), len(pred - gold), len(gold - pred)
        tp, fp, fn = tp + t, fp + f_p, fn + f_n
        ready_hits += int((not pred) == (not gold))
    p = tp / (tp + fp) if tp + fp else 1.0
    r = tp / (tp + fn) if tp + fn else 1.0
    f1 = 2 * p * r / (p + r) if p + r else 0.0
    return {"benchmark": "elicitation_v1", "items": len(items), "tp": tp, "fp": fp, "fn": fn,
            "precision": round(p, 4), "recall": round(r, 4), "f1": round(f1, 4),
            "readiness_accuracy": round(ready_hits / len(items), 4)}


def _parse_predictions(stdout: str, ids: list[str]) -> dict[str, list[list[str]]]:
    lines = [l for l in stdout.splitlines() if l.startswith("TBS_PREDICTIONS ")]
    if len(lines) != 1:
        raise ValueError(f"expected one predictions line, got {len(lines)}")
    data = json.loads(lines[0][len("TBS_PREDICTIONS "):])
    if not isinstance(data, list) or [d.get("id") if isinstance(d, dict) else None for d in data] != ids:
        raise ValueError("predictions do not list the benchmark's items in order")
    out = {}
    for d in data:
        pred = d.get("pred")
        if not isinstance(pred, list) or not all(isinstance(x, list) and len(x) == 2 and all(isinstance(y, str) for y in x)
                                                 for x in pred):
            raise ValueError(f"malformed prediction for {d.get('id')}")
        out[d["id"]] = pred
    return out


def gate_benchmark(repo: Path, champion: dict[str, Any] | None, trusted_root: Path | None = None) -> GateResult:
    """Non-regression on elicitation_v1. The candidate's ``tbs`` makes predictions in the sandbox; the score
    is computed here from the trusted data (G08: the evaluator is independent of the candidate)."""
    data = Path(trusted_root or TRUSTED_ROOT) / BENCH_DATA
    try:
        items = [json.loads(l) for l in data.read_text().splitlines() if l.strip()]
    except OSError as e:
        return GateResult("benchmark_non_regression", False, f"trusted benchmark data missing: {e}")
    ids = [it["id"] for it in items]
    try:
        with isolation.workspace(repo) as ws:
            cp = ws.run([sys.executable, "-B", "-s", "-c", PREDICT_SNIPPET], timeout=300,
                        stdin=json.dumps([{"id": it["id"], "text": it["text"]} for it in items]))
    except (isolation.SandboxUnavailable, isolation.CopyRefused) as e:
        return GateResult("benchmark_non_regression", False, str(e))
    except subprocess.TimeoutExpired:
        return GateResult("benchmark_non_regression", False, "the candidate's predictions timed out after 300 s")
    try:
        if cp.returncode != 0:
            raise ValueError(f"exit status {cp.returncode}: {cp.stderr.strip()[-300:]}")
        preds = _parse_predictions(cp.stdout, ids)
    except (ValueError, json.JSONDecodeError) as e:
        return GateResult("benchmark_non_regression", False, f"benchmark crashed: {e}")
    score = score_predictions(items, preds)
    score["scorer"] = "trusted"
    best = (champion or {}).get("f1")
    ok = best is None or score["f1"] + 1e-9 >= best - REGRESSION_TOLERANCE
    detail = f"f1={score['f1']:.4f}" + (f" champion={best:.4f}" if best is not None else " (no champion yet)")
    return GateResult("benchmark_non_regression", ok, detail, score)


def run_gates(repo: Path, changed_files: list[str], expected_manifest_hash: str | None,
              champion: dict[str, Any] | None, run_tests: Callable[[Path], GateResult] | None = None,
              min_tests: int | None = None, trusted_root: Path | None = None, gitdir: str | None = None) -> GateReport:
    repo = Path(repo)
    results = [gate_integrity(repo, expected_manifest_hash)]
    results.append(gate_secrets(repo, changed_files))
    results.append(gate_file_size(repo, changed_files))
    results.append(run_tests(repo) if run_tests else
                   gate_tests(repo, min_tests=min_tests, gitdir=Path(gitdir) if gitdir else None))
    results.append(gate_benchmark(repo, champion, trusted_root))
    return GateReport(results)
