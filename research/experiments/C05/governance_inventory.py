#!/usr/bin/env python3
"""Cycle 05 governance inventory: gates, evaluators, benchmark data and their pins.

Builds the machine-readable companion of ``governance/GATES_AND_DATA_INVENTORY.md`` and
``governance/PIN_PROPOSAL_C05.md``:

    python3 research/experiments/C05/governance_inventory.py           # print the summary only
    python3 research/experiments/C05/governance_inventory.py --write   # also write the JSON
    python3 research/experiments/C05/governance_inventory.py --check   # exit 1 if the committed
                                                                       # JSON differs from a rebuild

Deterministic: the same tree gives the same bytes (no clock, no git HEAD, paths sorted).
Read-only except for ``--write``. It never imports the gate code or any evaluator: it reads
``gates/gates.py`` with ``ast`` and hashes files, so it runs no gate and writes no
``__pycache__`` under ``gates/``. Standard library only.

It decides nothing. "proposed_protected_set" is a proposal for the owner (FOUNDER_DECISIONS_C05,
D-06); no file is pinned by this script, and it never runs ``python3 -m gates pin``.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
OUT = Path("governance/dataset_inventory_c05.json")
MANIFEST = Path("gates/TRUSTED_MANIFEST.json")
REGISTRY = Path("research/frozen.json")
BENCH = Path("research/benchmarks")
DATA_SUFFIXES = (".json", ".jsonl")

# The governance code a candidate agent could edit today without failing any gate
# (governance/PIN_PROPOSAL_C05.md, "Proposed protected set", group A).
GOVERNANCE_CODE = {
    "research/frozen.json": "the frozen registry itself: editing it together with a listed file passes every gate today",
    "research/frozen.py": "the registry checker that tests/test_frozen_registry.py calls",
    "tests/test_frozen_registry.py": "the only gate-run check of the registry (unit_tests gate); editable today",
    "research/pool.py": "the candidate pool rules, including the promotion rule's owner-approval check",
    "tests/test_pool.py": "the pool rules' tests, including planted faults",
    "research/review/__init__.py": "the review-record validator (batch committed before first run, --git check)",
    "research/review/__main__.py": "the review validator's CLI entry point",
    "research/review/BRIEF.md": "the Reviewer brief template whose sha256 each review record states",
    "tests/test_review.py": "the review validator's tests",
    "research/reproduce/__init__.py": "the reproduction harness (cases, masks, tree-change checks)",
    "research/reproduce/__main__.py": "the reproduction harness CLI (--require-committed)",
    "tests/test_reproduce.py": "the harness's capture-to-record links (quotes, facts, counts)",
    "tests/test_reproduce_cli.py": "the harness CLI's tests",
}
# Behaviour pins for product code (ADR-0005 section 3: product modules pinned by behaviour), group C.
BEHAVIOUR_PINS = {
    "tests/test_cycle1_packets.py": "pins the 0.1 path the runner reads handoffs with (Cycle 1 renderings)",
    "research/experiments/exp_0024_packet_fingerprint.py": "prints the fingerprint of EXP-0024's 20 arm-3 and arm-3L packets",
    "docs/protocol/conformance/digests-0.2.json": "shared digest cases for a JavaScript port",
    "docs/protocol/conformance/references-0.2.json": "shared reference-parser cases",
    "docs/protocol/conformance/resolver-0.2.json": "shared resolver cases (D1, D2 defaults)",
    "docs/protocol/conformance/packets-0.2.json": "shared packet cases (closure choice 9, packet choices 9 to 11)",
}

GATES = [
    {
        "name": "evaluator_integrity",
        "function": "gates/gates.py:gate_integrity",
        "checks": "the manifest exists; if an expected manifest hash is given, the manifest's sha256 equals it; "
                  "every file listed in the manifest has its pinned sha256 (a missing file counts as None); "
                  "every path in PROTECTED is listed",
        "reads": ["gates/TRUSTED_MANIFEST.json", "every file the manifest lists"],
        "expected_hash_source": {"runner": "run state 'trusted_manifest_hash' (orchestrator/state/run_state.json, set by init)",
                                 "python3 -m gates check": "None: no manifest-hash comparison"},
    },
    {
        "name": "no_secrets",
        "function": "gates/gates.py:gate_secrets",
        "checks": "changed files only: secret-like file names, and SECRET_PATTERNS in files up to MAX_FILE_BYTES",
        "reads": ["the changed files (runner: git changes minus commit_exclude; gates check: git status --porcelain -uall)"],
    },
    {
        "name": "file_size",
        "function": "gates/gates.py:gate_file_size",
        "checks": "no changed file is larger than MAX_FILE_BYTES",
        "reads": ["the changed files"],
    },
    {
        "name": "unit_tests",
        "function": "gates/gates.py:gate_tests",
        "checks": "python -m unittest discover -s tests -t . exits 0 within 900 s",
        "reads": ["tests/ as found in the working tree (only tests/test_gates.py is pinned)"],
    },
    {
        "name": "benchmark_non_regression",
        "function": "gates/gates.py:gate_benchmark",
        "checks": "python -m research.benchmarks.elicitation_bench --json (300 s timeout); "
                  "f1 + 1e-9 >= champion f1 - REGRESSION_TOLERANCE; passes when there is no champion",
        "reads": ["research/benchmarks/elicitation_bench.py", "research/benchmarks/data/elicitation_v1.jsonl",
                  "tbs/elicitation.py (the code under test)", "orchestrator/checkpoints/champion.json"],
    },
]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rel(p: Path) -> str:
    return p.relative_to(ROOT).as_posix()


def gate_constants() -> dict[str, Any]:
    """PROTECTED, MAX_FILE_BYTES, REGRESSION_TOLERANCE and the secret-pattern names, read with ast."""
    tree = ast.parse((ROOT / "gates/gates.py").read_text(encoding="utf-8"))
    out: dict[str, Any] = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name in ("PROTECTED", "MAX_FILE_BYTES", "REGRESSION_TOLERANCE", "MANIFEST"):
                out[name] = ast.literal_eval(node.value)
            elif name == "SECRET_PATTERNS":
                out[name] = [elt.elts[0].value for elt in node.value.elts]
    out["PROTECTED"] = list(out["PROTECTED"])
    return out


def manifest_section(consts: dict[str, Any]) -> dict[str, Any]:
    text = (ROOT / MANIFEST).read_text(encoding="utf-8")
    pinned = json.loads(text)["files"]
    files = []
    for path in sorted(set(pinned) | set(consts["PROTECTED"])):
        p = ROOT / path
        cur = sha256(p) if p.exists() else None
        files.append({"path": path, "pinned_sha256": pinned.get(path), "current_sha256": cur,
                      "in_PROTECTED": path in consts["PROTECTED"], "equal": cur == pinned.get(path)})
    current = {r: (sha256(ROOT / r) if (ROOT / r).exists() else None) for r in consts["PROTECTED"]}
    would = json.dumps({"schema": "tbs.trusted-manifest/0.1", "files": current}, indent=2, sort_keys=True) + "\n"
    return {"path": MANIFEST.as_posix(), "sha256": sha256(ROOT / MANIFEST), "files": files,
            "all_equal": all(f["equal"] for f in files),
            "repin_today_would_write_identical_bytes": would == text}


def registry() -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    reg = json.loads((ROOT / REGISTRY).read_text(encoding="utf-8"))
    by_path: dict[str, dict[str, Any]] = {}
    mismatched = []
    for e in reg["entries"]:
        p = ROOT / e["path"]
        cur = sha256(p) if p.is_file() else None
        by_path[e["path"]] = {**e, "current_matches": cur == e["sha256"]}
        if cur != e["sha256"]:
            mismatched.append(e["path"])
    summary = {"path": REGISTRY.as_posix(), "sha256": sha256(ROOT / REGISTRY), "schema": reg["schema"],
               "built": reg["built"], "entries": len(reg["entries"]),
               "by_kind": dict(sorted(Counter(e["kind"] for e in reg["entries"]).items())),
               "entries_whose_file_differs": sorted(mismatched)}
    return summary, by_path


def status_of(path: str, pinned: set[str], reg: dict[str, dict[str, Any]]) -> str:
    if path in pinned:
        return "pinned"
    if path in reg:
        return "registered"
    return "unpinned"


def dataset_name(path: str) -> str:
    parts = Path(path).relative_to(BENCH).parts
    return parts[0] if len(parts) > 1 else Path(parts[0]).stem


def datasets(pinned: set[str], reg: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    out = []
    for p in sorted((ROOT / BENCH).rglob("*")):
        if not p.is_file() or "__pycache__" in p.parts or p.suffix == ".py" or p.suffix == ".pyc":
            continue
        path = rel(p)
        role = "data" if p.suffix in DATA_SUFFIXES else ("doc" if p.suffix == ".md" else "other")
        e = reg.get(path)
        out.append({"path": path, "dataset": dataset_name(path), "role": role, "bytes": p.stat().st_size,
                    "sha256": sha256(p), "pinned_by_manifest": path in pinned,
                    "frozen_by": e["frozen_by"] if e else None,
                    "stated_in": [s["record"] for s in e.get("stated", [])] if e else [],
                    "status": status_of(path, pinned, reg)})
    return out


def evaluators(pinned: set[str], reg: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """Every Python file under research/benchmarks, the batch scorers under research/review (not its
    validator), and every registry entry of kind evaluator."""
    paths = {rel(p) for p in (ROOT / BENCH).glob("*.py") if p.name != "__init__.py"}
    paths |= {rel(p) for p in (ROOT / "research/review").glob("*.py") if p.name not in ("__init__.py", "__main__.py")}
    paths |= {k for k, e in reg.items() if e["kind"] == "evaluator"}
    out = []
    for path in sorted(paths):
        e = reg.get(path)
        out.append({"path": path, "sha256": sha256(ROOT / path), "status": status_of(path, pinned, reg),
                    "registry_kind": e["kind"] if e else None, "frozen_by": e["frozen_by"] if e else None})
    return out


_DATE = re.compile(r"(20\d\d-\d\d-\d\d)")
_SESSION = re.compile(r"session (\d+)")


def record_header(path: str) -> dict[str, Any]:
    p = ROOT / path
    if not p.is_file() or p.suffix != ".md":
        return {"date": None, "session": None}
    head = "\n".join(p.read_text(encoding="utf-8").splitlines()[:10])
    d, s = _DATE.search(head), _SESSION.search(head)
    return {"date": d.group(1) if d else None, "session": int(s.group(1)) if s else None}


def history(reg: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for e in reg.values():
        if e["kind"] not in ("data", "evaluator", "batch", "module", "test"):
            continue
        stated = e.get("stated") or []
        groups[stated[0]["record"] if stated else "(no stated record)"].append(e)
    out = []
    for record in sorted(groups):
        es = sorted(groups[record], key=lambda x: x["path"])
        out.append({"record": record, "record_header": record_header(record),
                    "by_kind": dict(sorted(Counter(x["kind"] for x in es).items())),
                    "frozen_by": sorted({x["frozen_by"] for x in es}),
                    "paths": [x["path"] for x in es]})
    return out


def proposed(reg: dict[str, dict[str, Any]], pinned: set[str], data: list[dict[str, Any]],
             evals: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows: dict[str, dict[str, Any]] = {}

    def add(path: str, group: str, reason: str) -> None:
        if path in pinned or path in rows or not (ROOT / path).is_file():
            return
        e = reg.get(path)
        rows[path] = {"path": path, "group": group, "sha256": sha256(ROOT / path),
                      "registered": e is not None, "reason": reason}

    for path, why in GOVERNANCE_CODE.items():
        add(path, "A_governance_code", why)
    for path, e in sorted(reg.items()):
        if e["kind"] in ("evaluator", "data", "batch", "test"):
            add(path, f"B_registry_{e['kind']}", f"research/frozen.json kind {e['kind']}: {e['frozen_by']}")
    for path, why in BEHAVIOUR_PINS.items():
        add(path, "C_behaviour_pin", why)
    for d in data:
        if d["status"] == "unpinned" and d["role"] == "data":
            add(d["path"], "D_unpinned_benchmark_data",
                "benchmark data no pin or registry entry covers (final report, owner decision 8)")
    for ev in evals:
        if ev["status"] == "unpinned":
            add(ev["path"], "E_unregistered_evaluator",
                "an evaluator or scorer of a recorded result that no pin or registry entry covers")
    return [rows[k] for k in sorted(rows, key=lambda k: (rows[k]["group"], k))]


def build() -> dict[str, Any]:
    consts = gate_constants()
    man = manifest_section(consts)
    pinned = {f["path"] for f in man["files"] if f["pinned_sha256"] is not None}
    reg_summary, reg = registry()
    data = datasets(pinned, reg)
    evals = evaluators(pinned, reg)
    outside = [{"path": k, "kind": e["kind"], "sha256": e["sha256"], "current_matches": e["current_matches"],
                "frozen_by": e["frozen_by"]}
               for k, e in sorted(reg.items())
               if e["kind"] in ("data", "batch") and not k.startswith(BENCH.as_posix() + "/")]
    prop = proposed(reg, pinned, data, evals)
    only_data = [d for d in data if d["role"] == "data"]
    counts = {
        "benchmark_data_files": len(only_data),
        "benchmark_data_pinned": sum(d["status"] == "pinned" for d in only_data),
        "benchmark_data_registered": sum(d["status"] == "registered" for d in only_data),
        "benchmark_data_unpinned": sum(d["status"] == "unpinned" for d in only_data),
        "benchmark_data_bytes": sum(d["bytes"] for d in only_data),
        "benchmark_other_files": len(data) - len(only_data),
        "datasets": len({d["dataset"] for d in only_data}),
        "evaluator_files": len(evals),
        "evaluators_by_status": dict(sorted(Counter(e["status"] for e in evals).items())),
        "registered_data_or_batch_outside_benchmarks": len(outside),
        "proposed_protected_files": len(prop),
        "proposed_by_group": dict(sorted(Counter(r["group"] for r in prop).items())),
    }
    return {
        "schema": "tbs.governance-inventory/0.1",
        "about": "Generated by research/experiments/C05/governance_inventory.py. Descriptive; it approves "
                 "nothing. 'proposed_protected_set' is a proposal awaiting a recorded human decision "
                 "(governance/FOUNDER_DECISIONS_C05.md).",
        "gate_constants": consts,
        "gates": GATES,
        "manifest": man,
        "frozen_registry": reg_summary,
        "counts": counts,
        "evaluators": evals,
        "datasets": data,
        "registered_data_outside_benchmarks": outside,
        "registration_history": history(reg),
        "proposed_protected_set": prop,
    }


def render(doc: dict[str, Any]) -> str:
    return json.dumps(doc, indent=2, ensure_ascii=False) + "\n"


def summary(doc: dict[str, Any]) -> str:
    c, m, r = doc["counts"], doc["manifest"], doc["frozen_registry"]
    lines = [
        f"manifest {m['path']} sha256 {m['sha256']}: {len(m['files'])} files, all equal: {m['all_equal']}, "
        f"re-pin today would write identical bytes: {m['repin_today_would_write_identical_bytes']}",
        f"frozen registry: {r['entries']} entries {r['by_kind']}; files that differ: {len(r['entries_whose_file_differs'])}",
        f"benchmark data files: {c['benchmark_data_files']} in {c['datasets']} datasets ({c['benchmark_data_bytes']} bytes): "
        f"pinned {c['benchmark_data_pinned']}, registered {c['benchmark_data_registered']}, unpinned {c['benchmark_data_unpinned']}; "
        f"other files (docs) {c['benchmark_other_files']}",
        f"evaluator files: {c['evaluator_files']} {c['evaluators_by_status']}",
        f"registered data or batches outside research/benchmarks: {c['registered_data_or_batch_outside_benchmarks']}",
        f"proposed protected files (not pinned): {c['proposed_protected_files']} {c['proposed_by_group']}",
    ]
    return "\n".join(lines)


def table(doc: dict[str, Any]) -> str:
    """The dataset files as a markdown table (governance/GATES_AND_DATA_INVENTORY.md section 3)."""
    rows = ["| File | Bytes | sha256 | Status | Frozen by (registry) |", "|---|---|---|---|---|"]
    for d in doc["datasets"]:
        if d["role"] != "data":
            continue
        status = {"pinned": "(a) pinned by the manifest", "registered": "(b) registered",
                  "unpinned": "(c) unpinned"}[d["status"]]
        rows.append(f"| `{d['path']}` | {d['bytes']} | `{d['sha256']}` | {status} | {d['frozen_by'] or ''} |")
    return "\n".join(rows)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--write", action="store_true", help=f"write {OUT}")
    g.add_argument("--check", action="store_true", help=f"exit 1 if {OUT} differs from a rebuild")
    g.add_argument("--table", action="store_true", help="print the dataset table in markdown instead")
    a = ap.parse_args(argv)
    doc = build()
    text = render(doc)
    if a.table:
        print(table(doc))
        return 0
    print(summary(doc))
    if a.write:
        (ROOT / OUT).write_text(text, encoding="utf-8")
        print(f"wrote {OUT} ({len(text.encode('utf-8'))} bytes)")
    if a.check:
        old = (ROOT / OUT).read_text(encoding="utf-8") if (ROOT / OUT).exists() else None
        if old != text:
            print(f"{OUT} differs from a rebuild", file=sys.stderr)
            return 1
        print(f"{OUT} matches a rebuild")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
