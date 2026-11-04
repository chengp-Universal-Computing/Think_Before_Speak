"""Review records (ADR-0005 §2): one ``tbs.review/0.1`` record per Reviewer duty on a frozen candidate.

Records live in ``research/review/records/REV-NNNN.json``; the briefs they cite in
``research/review/briefs/``, filled from the template ``research/review/BRIEF.md``.

    python3 -m research.review check [--git] [RECORD ...]

Exit 0 when every record holds; 1 with one line per problem. A record is checked for:
- its schema, id (``REV-NNNN``, matching the file name) and duty (``code_review`` or ``batch``);
- the candidate file, unchanged since the review (its sha256);
- the template and the filled brief, unchanged (their sha256), and the template's version;
- ``reported`` or ``not_reported``: a review whose report never arrived has no findings and no
  batch outcome, and never counts as a review;
- each finding: a class, ``reproduced`` and ``fixed`` booleans, ``fixed`` only if reproduced, and
  a fix that names a new file (a frozen candidate is never fixed in place);
- a batch: its file unchanged, a tier (``committed`` or ``hash_and_time``, see BRIEF.md), the time
  it was fixed, a first run after that time, and an outcome only with a first run and a result
  file. ``committed`` names the commit that added the batch once a run is recorded (a batch
  written in the current session has no commit yet, and no run); with ``--git`` the check
  verifies that the commit is an ancestor of HEAD, holds the batch at its sha256, and was
  committed before the first run.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
from datetime import datetime
from pathlib import Path, PurePosixPath
from typing import Any, Callable

SCHEMA = "tbs.review/0.1"
RESULT_SCHEMA = "tbs.review-batch-result/0.1"
BRIEF_VERSION = "tbs.review-brief/0.1"
DUTIES = ("code_review", "batch")
STATUSES = ("reported", "not_reported")
CLASSES = ("false_reading", "contract", "robustness", "miss", "other")
TIERS = ("committed", "hash_and_time")
OUTCOMES = ("passed", "failed")
ROOT = Path(__file__).resolve().parent.parent.parent
RECORDS = ROOT / "research" / "review" / "records"
_ID = re.compile(r"REV-\d{4}")
_HEX64 = re.compile(r"[0-9a-f]{64}")
_COMMIT = re.compile(r"[0-9a-f]{7,40}")

# (commit, path) -> (is ancestor of HEAD, sha256 of the file at that commit or None, commit time)
GitProbe = Callable[[str, str], tuple[bool, str | None, datetime | None]]


def sha256_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def parse_time(value: Any) -> datetime | None:
    """An ISO 8601 UTC time ending in ``Z``, or None."""
    if not isinstance(value, str) or not value.endswith("Z"):
        return None
    try:
        return datetime.fromisoformat(value[:-1] + "+00:00")
    except ValueError:
        return None


def norm(rel: Any) -> str | None:
    """``rel`` as a normal repository-relative POSIX path, or None if it is not one (absolute,
    with ``..``, a backslash or a NUL, or empty)."""
    if not isinstance(rel, str) or not rel or "\x00" in rel or "\\" in rel:
        return None
    p = PurePosixPath(rel)
    if p.is_absolute() or ".." in p.parts:
        return None
    parts = [x for x in p.parts if x not in ("", ".")]
    return "/".join(parts) or None


def _same_file(a: Path, b: Path) -> bool:
    """True when both exist and are one file (a case variant on a case-insensitive file system,
    or a link); False otherwise."""
    try:
        return a.exists() and b.exists() and os.path.samefile(a, b)
    except OSError:
        return False


def _obj(rec: dict[str, Any], key: str, out: list[str]) -> dict[str, Any]:
    value = rec.get(key)
    if value is None:
        return {}
    if not isinstance(value, dict):
        out.append(f"{key} must be an object")
        return {}
    return value


def _file_ok(root: Path, rel: Any, digest: Any, what: str) -> list[str]:
    rel = norm(rel)
    if rel is None:
        return [f"{what}: path must be relative and inside the repository"]
    if not isinstance(digest, str) or not _HEX64.fullmatch(digest):
        return [f"{what}: sha256 must be 64 lowercase hex digits"]
    p = root / rel
    if not p.is_file():
        return [f"{what}: {rel} is missing"]
    if sha256_file(p) != digest:
        return [f"{what}: {rel} has changed since the review (sha256 mismatch)"]
    return []


def git_probe(root: Path) -> GitProbe:
    def probe(commit: str, path: str) -> tuple[bool, str | None, datetime | None]:
        anc = subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", commit, "HEAD"],
                             capture_output=True).returncode == 0
        blob = subprocess.run(["git", "-C", str(root), "show", f"{commit}:{path}"], capture_output=True)
        digest = hashlib.sha256(blob.stdout).hexdigest() if blob.returncode == 0 else None
        t = subprocess.run(["git", "-C", str(root), "show", "-s", "--format=%cI", commit],
                           capture_output=True, text=True)
        when = datetime.fromisoformat(t.stdout.strip()) if t.returncode == 0 and t.stdout.strip() else None
        return anc, digest, when
    return probe


def problems(rec: dict[str, Any], root: Path = ROOT, name: str | None = None,
             git: GitProbe | None = None) -> list[str]:
    """Every way one record fails; empty when it holds. ``git`` enables the commit checks."""
    if not isinstance(rec, dict) or rec.get("schema") != SCHEMA:
        return [f"schema is not {SCHEMA!r}"]
    out: list[str] = []
    rid = rec.get("id")
    if not isinstance(rid, str) or not _ID.fullmatch(rid):
        out.append("id must look like REV-0001")
    elif name is not None and name != rid:
        out.append(f"id {rid} does not match the file name {name}")
    duty = rec.get("duty")
    if duty not in DUTIES:
        out.append(f"duty must be one of {', '.join(DUTIES)}")
    cand = _obj(rec, "candidate", out)
    if not isinstance(cand.get("pool_id"), str) or not cand.get("pool_id"):
        out.append("candidate: pool_id is missing")
    out += _file_ok(root, cand.get("file"), cand.get("sha256"), "candidate")
    brief = _obj(rec, "brief", out)
    if brief.get("template_version") != BRIEF_VERSION:
        out.append(f"brief: template_version must be {BRIEF_VERSION!r}")
    out += _file_ok(root, brief.get("template"), brief.get("template_sha256"), "brief template")
    out += _file_ok(root, brief.get("file"), brief.get("sha256"), "filled brief")
    rv = _obj(rec, "reviewer", out)
    launched = parse_time(rv.get("launched_at"))
    if launched is None:
        out.append("reviewer: launched_at must be an ISO time ending in Z")
    status = rec.get("status")
    findings = rec.get("findings")
    batch = rec.get("batch")
    if status not in STATUSES:
        out.append(f"status must be one of {', '.join(STATUSES)}")
    if not isinstance(findings, list):
        out.append("findings must be a list")
        findings = []
    if not isinstance(rec.get("independence"), str) \
            or not re.search(r"(?<![A-Za-z])partial\b", rec["independence"], re.I):
        out.append("independence must say that independence is partial (the word 'partial', not 'impartial')")
    if status == "not_reported":
        if findings:
            out.append("not_reported: a review whose report never arrived has no findings")
        if isinstance(batch, dict) and batch.get("outcome") is not None:
            out.append("not_reported: no batch outcome without a report")
    if status == "reported":
        reported = parse_time(rv.get("reported_at"))
        if reported is None:
            out.append("reported: reviewer.reported_at must be an ISO time ending in Z")
        elif launched is not None and reported < launched:
            out.append("reviewer: reported_at is before launched_at")
    for i, f in enumerate(findings):
        tag = f"finding {f.get('id', i) if isinstance(f, dict) else i}"
        if not isinstance(f, dict):
            out.append(f"{tag}: not an object")
            continue
        if f.get("class") not in CLASSES:
            out.append(f"{tag}: class must be one of {', '.join(CLASSES)}")
        if not isinstance(f.get("summary"), str) or not f["summary"].strip():
            out.append(f"{tag}: summary is missing")
        for k in ("reproduced", "fixed"):
            if not isinstance(f.get(k), bool):
                out.append(f"{tag}: {k} must be true or false")
        if f.get("fixed") is True:
            if f.get("reproduced") is not True:
                out.append(f"{tag}: fixed without being reproduced")
            fix = norm(f.get("fixed_in"))
            cfile = norm(cand.get("file"))
            if fix is None:
                out.append(f"{tag}: a fix must name a new file inside the repository (fixed_in)")
            elif fix == cfile or (cfile and _same_file(root / fix, root / cfile)) \
                    or ((root / fix).is_file() and sha256_file(root / fix) == cand.get("sha256")):
                out.append(f"{tag}: a fix must name a new file (fixed_in), not the frozen candidate")
            elif not (root / fix).is_file():
                out.append(f"{tag}: fixed_in {fix} is missing")
    if duty == "batch":
        if not isinstance(batch, dict):
            out.append("batch: a batch review needs a batch object")
        else:
            out += batch_problems(batch, root, git, cand.get("sha256"))
    elif batch is not None:
        out.append("batch: only a batch review has a batch")
    return out


def _result_problems(b: dict[str, Any], root: Path, cand_sha: Any) -> list[str]:
    """The result file a batch outcome rests on: inside the repository, the scorer's schema, the
    same batch and candidate hashes, and the same outcome."""
    rel = norm(b.get("result"))
    if rel is None or not (root / rel).is_file():
        return ["batch: an outcome needs a result file inside the repository"]
    try:
        res = json.loads((root / rel).read_text(encoding="utf-8"))
    except (ValueError, UnicodeDecodeError):
        return [f"batch: result {rel} is not readable JSON"]
    if not isinstance(res, dict) or res.get("schema") != RESULT_SCHEMA:
        return [f"batch: result {rel} is not a {RESULT_SCHEMA} file"]
    out = []
    if res.get("outcome") != b.get("outcome"):
        out.append(f"batch: outcome {b.get('outcome')!r} does not match the result file's {res.get('outcome')!r}")
    summary = res.get("summary")
    keys = ("false_readings", "contract_violations", "faults")
    if not isinstance(summary, dict) or not all(isinstance(summary.get(k), list) for k in keys):
        out.append(f"batch: result {rel} has no summary of false readings, contract violations and faults")
    else:
        follows = "failed" if any(summary[k] for k in keys) else "passed"
        if res.get("outcome") != follows:
            out.append(f"batch: the result's outcome {res.get('outcome')!r} does not follow its own summary "
                       f"({follows!r} by the pass rule)")
    scored = parse_time(res.get("scored_at"))
    first = parse_time(b.get("first_run_at"))
    if scored is None:
        out.append(f"batch: result {rel} has no scored_at time")
    elif first is not None and scored < first:
        out.append("batch: the result's scored_at is before the stated first run")
    if not isinstance(res.get("batch"), dict) or res["batch"].get("sha256") != b.get("sha256"):
        out.append("batch: the result file scores another batch")
    if not isinstance(res.get("candidate"), dict) or res["candidate"].get("sha256") != cand_sha:
        out.append("batch: the result file scores another candidate")
    return out


def batch_problems(b: dict[str, Any], root: Path, git: GitProbe | None = None,
                   cand_sha: Any = None) -> list[str]:
    out = _file_ok(root, b.get("file"), b.get("sha256"), "batch")
    tier = b.get("tier")
    if tier not in TIERS:
        out.append(f"batch: tier must be one of {', '.join(TIERS)}")
    fixed = parse_time(b.get("fixed_at"))
    if fixed is None:
        out.append("batch: fixed_at must be an ISO time ending in Z")
    first = b.get("first_run_at")
    first_t = parse_time(first)
    if first is not None and first_t is None:
        out.append("batch: first_run_at must be null or an ISO time ending in Z")
    if fixed and first_t and first_t <= fixed:
        out.append("batch: the first run must come after the batch was fixed")
    outcome = b.get("outcome")
    if outcome is not None:
        if outcome not in OUTCOMES:
            out.append(f"batch: outcome must be null or one of {', '.join(OUTCOMES)}")
        if first_t is None:
            out.append("batch: an outcome needs first_run_at")
        out += _result_problems(b, root, cand_sha)
    if tier == "committed":
        commit = b.get("commit")
        if commit is None and first is None:
            pass  # written in this session; the runner's commit is named before the first run
        elif not isinstance(commit, str) or not _COMMIT.fullmatch(commit):
            out.append("batch: the committed tier names the commit that added the batch before the first run")
        elif git is not None:
            anc, digest, when = git(commit, b.get("file", ""))
            if not anc:
                out.append(f"batch: commit {commit} is not an ancestor of HEAD")
            if digest != b.get("sha256"):
                out.append(f"batch: commit {commit} does not hold the batch at its sha256")
            if first_t is not None and (when is None or when >= first_t):
                out.append(f"batch: commit {commit} is not before the first run")
    elif tier == "hash_and_time" and b.get("commit") is not None:
        out.append("batch: hash_and_time names no commit")
    return out


def counts_as_review(rec: Any, duty: str = "code_review") -> bool:
    """True for a reported review of the given duty (the pool's ``reviewed`` test)."""
    return (isinstance(rec, dict) and rec.get("schema") == SCHEMA and rec.get("duty") == duty
            and rec.get("status") == "reported")


def batch_passed(rec: Any) -> bool:
    """True only for a reported batch review in the committed tier whose outcome is passed. The
    commit itself is verified only by ``problems(..., git=...)``, which the pool runs."""
    b = rec.get("batch") if isinstance(rec, dict) else None
    return (counts_as_review(rec, "batch") and isinstance(b, dict) and b.get("tier") == "committed"
            and b.get("outcome") == "passed")


def load(path: Path) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def record_paths(root: Path = ROOT) -> list[Path]:
    return sorted((root / "research" / "review" / "records").glob("REV-*.json"))
