"""The candidate pool (ADR-0005 §4): each candidate, its control, its status and its evidence.

``research/candidates/pool.json`` (schema ``tbs.pool/0.1``). The research champion stays apart,
in ``orchestrator/checkpoints/champion.json``, which only the runner's benchmark gate writes.

    python3 -m research.pool check [--pool research/candidates/pool.json]

Statuses, in order: ``built``, ``frozen``, ``reviewed``, ``batch_passed``, ``preregistered``,
``scored``; then one end: ``promoted``, ``rejected`` or ``retired``. A step is legal when it is
the next one in that order, or an end; ``rejected`` and ``retired`` may follow any status before
an end, and ``promoted`` only ``scored``. One more step, from ADR-0005's Review (item 2): a
``second_scorer`` may go from ``reviewed`` to ``preregistered``, because a second scorer is
reported apart and decides nothing; ``promoted`` still needs ``batch_passed``.

The check is deterministic. It verifies:
- unique ids, known kinds and roles, and a status equal to the last step of the history;
- the file; from ``frozen`` on (ends included), its sha256;
- the control, the byte-identical predecessor: another file (also on a case-insensitive file
  system), not byte-identical to the candidate, and unchanged (or none, with a note);
- each step legal, with times in order and evidence files that exist;
- ``reviewed``: a reported ``code_review`` record of this candidate at this hash, reported no
  later than the step;
- ``batch_passed``: a reported ``batch`` record of this candidate at this hash, in the
  ``committed`` tier, with outcome ``passed`` (matching its result file), first run no later
  than the step, and its commit verified with git (the CLI always runs the git check; a library
  call without ``git`` cannot pass this step);
- ``preregistered``: a top-level experiment record (``research/experiments/<name>.md``) that
  states the candidate's hash (12 hex digits or more), so the pool, a review record or a note in
  an experiment's folder cannot serve;
- ``promoted``: ``batch_passed`` and ``preregistered`` earlier in the history, and an owner
  approval reference;
- an ``admitted`` first step (a candidate that predates the pool) states its basis, and cannot
  be ``batch_passed`` or ``promoted``. Its earlier history is the cited records', not the pool's.
Review records cited as evidence must pass ``python3 -m research.review check`` as well.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any

from research import review

SCHEMA = "tbs.pool/0.1"
KINDS = ("evaluator", "linker", "representation", "process")
ROLES = ("primary", "second_scorer", "component")
LADDER = ("built", "frozen", "reviewed", "batch_passed", "preregistered", "scored")
ENDS = ("promoted", "rejected", "retired")
STATUSES = LADDER + ENDS
NO_ADMIT = ("batch_passed", "promoted")
ROOT = Path(__file__).resolve().parent.parent
POOL = ROOT / "research" / "candidates" / "pool.json"
_HEX64 = re.compile(r"[0-9a-f]{64}")
PREREG_DIGITS = 12


def sha256_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(path: Path = POOL) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def step_error(prev: str, nxt: str, role: str | None) -> str | None:
    """Why ``prev -> nxt`` is illegal, or None when it is legal."""
    if prev in ENDS:
        return f"nothing follows the end status {prev}"
    if nxt in ("rejected", "retired"):
        return None
    if nxt == "promoted":
        return None if prev == "scored" else "promoted must follow scored"
    if prev in LADDER and nxt in LADDER:
        i, j = LADDER.index(prev), LADDER.index(nxt)
        if j == i + 1:
            return None
        if prev == "reviewed" and nxt == "preregistered":
            return None if role == "second_scorer" else "only a second_scorer may skip batch_passed"
    return f"{prev} -> {nxt} is not a legal step"


def _rel_ok(root: Path, rel: Any) -> Path | None:
    n = review.norm(rel)
    return None if n is None else root / n


def _text(p: Path) -> str:
    return p.read_bytes().decode("utf-8", errors="replace")


def _review_records(root: Path, evidence: list[Any], tag: str, out: list[str],
                    git: review.GitProbe | None) -> list[dict[str, Any]]:
    """The review records among ``evidence``, each validated (with the git checks when ``git``
    is given); unreadable or malformed records are reported and left out."""
    recs = []
    for ev in evidence:
        p = _rel_ok(root, ev)
        if p is None or not p.is_file():
            continue
        if review.norm(ev).startswith("research/review/records/") and p.suffix == ".json":
            try:
                rec = review.load(p)
            except (ValueError, UnicodeDecodeError):
                out.append(f"{tag}: {p.name}: not a readable JSON record")
                continue
            for line in review.problems(rec, root, name=p.stem, git=git):
                out.append(f"{tag}: {p.name}: {line}")
            if isinstance(rec, dict):
                recs.append(rec)
    return recs


def _reported_at(rec: dict[str, Any]) -> Any:
    rv = rec.get("reviewer")
    return rv.get("reported_at") if isinstance(rv, dict) else None


def _is_prereg_record(rel: str | None) -> bool:
    """A top-level experiment record, ``research/experiments/<name>.md``."""
    return bool(rel) and rel.startswith("research/experiments/") and rel.count("/") == 2 and rel.endswith(".md")


def _matches(rec: dict[str, Any], entry: dict[str, Any]) -> bool:
    c = rec.get("candidate")
    return isinstance(c, dict) and c.get("pool_id") == entry.get("id") and c.get("sha256") == entry.get("sha256")


def problems(pool: dict[str, Any], root: Path = ROOT, git: review.GitProbe | None = None) -> list[str]:
    """Every way ``pool`` fails to hold on the tree at ``root``; empty when it holds. ``git``
    verifies the commits of ``committed`` batches; without it, ``batch_passed`` cannot hold."""
    if not isinstance(pool, dict) or pool.get("schema") != SCHEMA:
        return [f"schema is not {SCHEMA!r}"]
    entries = pool.get("candidates")
    if not isinstance(entries, list) or not entries:
        return ["candidates: missing or empty"]
    out: list[str] = []
    ids: set[str] = set()
    for i, e in enumerate(entries):
        if not isinstance(e, dict):
            out.append(f"candidate {i}: not an object")
            continue
        cid = e.get("id")
        tag = cid if isinstance(cid, str) and cid else f"candidate {i}"
        if not isinstance(cid, str) or not cid:
            out.append(f"candidate {i}: id must be a non-empty string")
        elif cid in ids:
            out.append(f"{tag}: duplicate id")
        else:
            ids.add(cid)
        if e.get("kind") not in KINDS:
            out.append(f"{tag}: kind must be one of {', '.join(KINDS)}")
        role = e.get("role")
        if role not in ROLES:
            out.append(f"{tag}: role must be one of {', '.join(ROLES)}")
        status = e.get("status")
        if status not in STATUSES:
            out.append(f"{tag}: status {status!r} is not one of {', '.join(STATUSES)}")
        fp = _rel_ok(root, e.get("file"))
        digest = e.get("sha256")
        if fp is None or not fp.is_file():
            out.append(f"{tag}: file {e.get('file')!r} is missing")
        elif status != "built":
            if not isinstance(digest, str) or not _HEX64.fullmatch(digest):
                out.append(f"{tag}: from frozen on, sha256 must be 64 lowercase hex digits")
            elif sha256_file(fp) != digest:
                out.append(f"{tag}: file has changed since it was frozen (sha256 mismatch)")
        ctrl = e.get("control")
        if ctrl is None:
            if not isinstance(e.get("control_note"), str) or not e["control_note"].strip():
                out.append(f"{tag}: no control and no control_note saying why")
        else:
            cfile = ctrl.get("file") if isinstance(ctrl, dict) else None
            cp = _rel_ok(root, cfile)
            if cp is None or not cp.is_file():
                out.append(f"{tag}: control file is missing")
            elif review.norm(cfile) == review.norm(e.get("file")) or (fp is not None and review._same_file(cp, fp)):
                out.append(f"{tag}: the control must be another file than the candidate")
            elif sha256_file(cp) != ctrl.get("sha256"):
                out.append(f"{tag}: control has changed (sha256 mismatch)")
            elif isinstance(digest, str) and ctrl.get("sha256") == digest:
                out.append(f"{tag}: the control is byte-identical to the candidate, so it is not a predecessor")
        hist = e.get("history")
        if not isinstance(hist, list) or not hist:
            out.append(f"{tag}: history is missing or empty")
            continue
        out += _history_problems(e, hist, tag, root, git)
        if isinstance(hist[-1], dict) and hist[-1].get("status") != status:
            out.append(f"{tag}: status {status} is not the last step of the history ({hist[-1].get('status')})")
    return out


def _history_problems(e: dict[str, Any], hist: list[Any], tag: str, root: Path,
                      git: review.GitProbe | None = None) -> list[str]:
    out: list[str] = []
    seen: list[str] = []
    last_t = None
    for k, step in enumerate(hist):
        stag = f"{tag} step {k + 1}"
        if not isinstance(step, dict):
            out.append(f"{stag}: not an object")
            continue
        st = step.get("status")
        if st not in STATUSES:
            out.append(f"{stag}: status {st!r} is not known")
            continue
        t = review.parse_time(step.get("at"))
        if t is None:
            out.append(f"{stag}: at must be an ISO time ending in Z")
        elif last_t is not None and t < last_t:
            out.append(f"{stag}: steps are out of time order")
        last_t = t or last_t
        evidence = step.get("evidence")
        if not isinstance(evidence, list) or not evidence:
            out.append(f"{stag}: evidence must be a non-empty list of files")
            evidence = []
        for ev in evidence:
            p = _rel_ok(root, ev)
            if p is None or not p.is_file():
                out.append(f"{stag}: evidence {ev!r} is missing")
        recs = _review_records(root, evidence, stag, out, git)
        if "admitted" in step and not isinstance(step["admitted"], bool):
            out.append(f"{stag}: admitted must be true or false")
        if step.get("admitted") is True:
            if k != 0:
                out.append(f"{stag}: only the first step may be admitted")
            if not isinstance(step.get("basis"), str) or not step["basis"].strip():
                out.append(f"{stag}: an admitted step states its basis")
            if st in NO_ADMIT:
                out.append(f"{stag}: {st} cannot be admitted; it needs the pool's own evidence")
            seen.append(st)
            continue
        if k == 0 and st != "built":
            out.append(f"{stag}: a history starts at built, or with an admitted step")
        if seen:
            err = step_error(seen[-1], st, e.get("role"))
            if err:
                out.append(f"{stag}: {err}")
        if st == "reviewed":
            ok = [r for r in recs if review.counts_as_review(r) and _matches(r, e)]
            if not ok:
                out.append(f"{stag}: reviewed needs a reported code_review record of this candidate at this hash")
            elif t is not None and all((review.parse_time(_reported_at(r)) or t) > t for r in ok):
                out.append(f"{stag}: the step is dated before its review was reported")
        if st == "batch_passed":
            ok = [r for r in recs if review.batch_passed(r) and _matches(r, e)]
            if not ok:
                out.append(f"{stag}: batch_passed needs a passed batch record in the committed tier, "
                           "of this candidate at this hash")
            elif git is None:
                out.append(f"{stag}: batch_passed needs the git check of its committed batch "
                           "(python3 -m research.pool check runs it)")
            elif not [r for r in ok if not review.problems(r, root, name=r.get("id"), git=git)]:
                out.append(f"{stag}: batch_passed needs a committed batch whose record passes the git check")
            elif t is not None and all((review.parse_time(r["batch"].get("first_run_at")) or t) > t for r in ok):
                out.append(f"{stag}: the step is dated before the batch's first run")
        if st == "preregistered":
            d = e.get("sha256") if isinstance(e.get("sha256"), str) else ""
            texts = [_text(root / review.norm(ev)) for ev in evidence
                     if _is_prereg_record(review.norm(ev)) and (root / review.norm(ev)).is_file()]
            if len(d) < PREREG_DIGITS or not any(d[:PREREG_DIGITS] in x for x in texts):
                out.append(f"{stag}: preregistered needs an experiment record (research/experiments/*.md) "
                           "that states the candidate's hash")
        if st == "promoted":
            if "batch_passed" not in seen or "preregistered" not in seen:
                out.append(f"{stag}: promoted needs batch_passed and preregistered earlier in the history")
            if not isinstance(step.get("owner_approval"), str) or not step["owner_approval"].strip():
                out.append(f"{stag}: promoted needs an owner approval reference")
        seen.append(st)
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("command", choices=["check"])
    ap.add_argument("--pool", type=Path, default=POOL)
    a = ap.parse_args(argv)
    try:
        pool = load(a.pool)
    except (OSError, ValueError) as exc:  # missing, non-UTF-8 or non-JSON
        print(f"cannot read {a.pool} ({type(exc).__name__})")
        print("FAIL: 0 candidates, 1 problems")
        return 1
    found = problems(pool, ROOT, git=review.git_probe(ROOT))
    for line in found:
        print(line)
    n = len(pool.get("candidates") or []) if isinstance(pool, dict) and isinstance(pool.get("candidates"), list) else 0
    print(f"{'FAIL' if found else 'ok'}: {n} candidates, {len(found)} problems")
    return 1 if found else 0


if __name__ == "__main__":
    raise SystemExit(main())
