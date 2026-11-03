"""Trusted Evaluation Gates.

Gates are deterministic checks that decide whether candidate work may enter
the development branch. They do not ask a model for an opinion. The gate code
and benchmark data are themselves protected: their hashes are pinned in
gates/TRUSTED_MANIFEST.json, and the runner records the manifest's own hash
when a run starts. A candidate that edits a protected file fails the
integrity gate; only a person re-pinning with `python -m gates pin` changes
what counts as trusted.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

MANIFEST = "gates/TRUSTED_MANIFEST.json"
PROTECTED = (
    "gates/__init__.py",
    "gates/__main__.py",
    "gates/gates.py",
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
        have = _sha(p) if p.exists() else None
        if have != want:
            changed.append(rel)
    missing_from_pin = [rel for rel in PROTECTED if rel not in pinned]
    ok = not changed and not missing_from_pin
    return GateResult("evaluator_integrity", ok,
                      "protected files match pin" if ok else f"changed: {changed + missing_from_pin}",
                      {"changed": changed + missing_from_pin})


def gate_tests(repo: Path, timeout: int = 900) -> GateResult:
    try:
        cp = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
                            cwd=repo, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return GateResult("unit_tests", False, f"timed out after {timeout}s")
    tail = (cp.stderr or cp.stdout).strip().splitlines()[-3:]
    m = re.search(r"Ran (\d+) tests?", cp.stderr or "")
    return GateResult("unit_tests", cp.returncode == 0, " | ".join(tail),
                      {"ran": int(m.group(1)) if m else None, "returncode": cp.returncode})


def gate_secrets(repo: Path, files: list[str]) -> GateResult:
    hits = []
    for rel in files:
        if SECRET_FILENAMES.search(rel):
            hits.append((rel, "secret-like filename"))
            continue
        p = repo / rel
        if not p.is_file() or p.stat().st_size > MAX_FILE_BYTES:
            continue
        try:
            text = p.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for name, pat in SECRET_PATTERNS:
            if pat.search(text):
                hits.append((rel, name))
    return GateResult("no_secrets", not hits, "clean" if not hits else f"found: {hits}", {"hits": hits})


def gate_file_size(repo: Path, files: list[str], limit: int = MAX_FILE_BYTES) -> GateResult:
    big = [(f, (repo / f).stat().st_size) for f in files
           if (repo / f).is_file() and (repo / f).stat().st_size > limit]
    return GateResult("file_size", not big, "ok" if not big else f"too large: {big}", {"large": big})


def gate_benchmark(repo: Path, champion: dict[str, Any] | None) -> GateResult:
    cp = subprocess.run([sys.executable, "-m", "research.benchmarks.elicitation_bench", "--json"],
                        cwd=repo, capture_output=True, text=True, timeout=300)
    if cp.returncode != 0:
        return GateResult("benchmark_non_regression", False, f"benchmark crashed: {cp.stderr.strip()[-300:]}")
    score = json.loads(cp.stdout)
    best = (champion or {}).get("f1")
    ok = best is None or score["f1"] + 1e-9 >= best - REGRESSION_TOLERANCE
    detail = f"f1={score['f1']:.4f}" + (f" champion={best:.4f}" if best is not None else " (no champion yet)")
    return GateResult("benchmark_non_regression", ok, detail, score)


def run_gates(repo: Path, changed_files: list[str], expected_manifest_hash: str | None,
              champion: dict[str, Any] | None, run_tests: Callable[[Path], GateResult] | None = None) -> GateReport:
    repo = Path(repo)
    results = [gate_integrity(repo, expected_manifest_hash)]
    results.append(gate_secrets(repo, changed_files))
    results.append(gate_file_size(repo, changed_files))
    results.append((run_tests or gate_tests)(repo))
    results.append(gate_benchmark(repo, champion))
    return GateReport(results)
