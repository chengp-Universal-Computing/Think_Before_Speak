"""vNext benchmark harness: arm assembly, seeded assignment, dataset manifests (no model calls).

**Status: PROPOSED benchmark infrastructure, PENDING the founder.** Written 2026-11-06 by runner
session 5 of Cycle 05 (``run-28617b6b``) for taskbook v3.1 §11 and
``research/proposals/CONTEXT_SELECTION_VNEXT.md`` §5. Taskbook line 854 allows benchmark
infrastructure in Cycle 05; line 858 forbids a confirmatory run until frozen evaluation assets and
approval are in place. Nothing here calls a model, reads ``research/benchmarks/data/`` or writes
outside the paths it is given.

- ``assemble(task_id, context, sfs, summary=None)``: the four arms of one task from one permitted
  context and one Selected Fact Set (``research.benchmarks.selected_fact_set``). A is the full
  context; B the conventional model summary, recorded only when a summary text is supplied (it
  needs a model call, so this cycle never produces one); C the SFS as prose; D the same SFS as a
  TBS packet. Assembly refuses an SFS that fails its checks or whose spans are not in the context,
  and refuses to return arms C and D unless the fact-identity check passes. Every arm text is
  hashed and measured (characters, UTF-8 bytes, whitespace words; model tokens are UNKNOWN here,
  since counting them needs the model's tokenizer).
- ``assignment(task_ids, arms, seed)``: a seeded, balanced assignment. Items are ranked by the
  SHA-256 of seed, salt and item, which, unlike ``random.shuffle``, does not depend on the Python
  version. Each task, in seeded order, gets the next row of a Williams design over a seeded arm
  order: ``order[j]`` is the arm of the task's j-th slot. When the number of tasks is a multiple
  of the design's rows (the number of arms if it is even, twice it if odd), each arm takes each
  slot equally often and each ordered pair of arms is adjacent equally often, so ``order[0]`` alone
  also allocates tasks to arms in equal numbers. ``verify_assignment`` recomputes a record from its
  seed and compares it with the registered hash when given.
- ``dataset_manifest(root)`` and ``verify_manifest(root, manifest, expected_hash)``: every regular
  file under a directory with its size and SHA-256, the manifest's own digest, and the differences
  later. Symbolic links, special files and unreadable directories are refused, so a manifest cannot
  silently cover a file outside its tree or leave one out. Empty directories are not recorded.

    python3 -m research.benchmarks.vnext_harness check SFS.json [--context DIR]
    python3 -m research.benchmarks.vnext_harness arms SFS.json --task ID --context DIR [--summary FILE]
    python3 -m research.benchmarks.vnext_harness assign --seed SEED --arms A B C D --tasks T1 T2 ...
    python3 -m research.benchmarks.vnext_harness manifest DIR [--verify MANIFEST.json [--expect HASH]]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Mapping, Sequence

from research.benchmarks import selected_fact_set as sfs_mod
from tbs import packet02
from tbs.canonical import digest, is_slug

ARMS_SCHEMA = "tbs.vnext-arms/0.1"
ASSIGNMENT_SCHEMA = "tbs.vnext-assignment/0.1"
MANIFEST_SCHEMA = "tbs.dataset-manifest/0.1"
ASSIGNMENT_ALGORITHM = "sha256-rank, Williams design (vnext_harness 0.1)"
ARM_NAMES = {"A": "full context", "B": "conventional model summary",
             "C": "selected facts as prose", "D": "the same selected facts as a TBS packet"}
_SEED = re.compile(r"[A-Za-z0-9._-]{1,64}")
_SEP = chr(0x1F)          # unit separator: cannot occur in a seed, salt or slug


# ---------------------------------------------------------------------------- measuring and context
def measure(text: str) -> dict[str, Any]:
    """The hash and sizes of one arm's text. Model tokens are not counted here (UNKNOWN)."""
    raw = text.encode("utf-8")
    return {"sha256": "sha256:" + hashlib.sha256(raw).hexdigest(), "chars": len(text),
            "utf8_bytes": len(raw), "words": len(text.split()), "model_tokens": "UNKNOWN"}


def load_context(root: str | Path) -> dict[str, str]:
    """A permitted context from a directory: document id (POSIX path relative to ``root``) to
    its text, read as strict UTF-8. Symbolic links are refused."""
    root = Path(root)
    out = {}
    for rel in _files(root):
        out[rel] = (root / rel).read_bytes().decode("utf-8")
    return out


def context_digest(context: Mapping[str, str]) -> str:
    """The digest of a permitted context: each document id with the SHA-256 of its UTF-8 text."""
    return digest({d: hashlib.sha256(t.encode("utf-8")).hexdigest() for d, t in context.items()})


def render_full_context(intent: str, context: Mapping[str, str]) -> str:
    """Arm A: the intent, then every document in id order under a ``Document <id>:`` line."""
    parts = [intent]
    for d in sorted(context):
        parts.append(f"Document {d}:\n" + context[d].rstrip("\n"))
    return "\n\n".join(parts) + "\n"


# ---------------------------------------------------------------------------- arm assembly
def assemble(task_id: str, context: Mapping[str, str], sfs: Mapping[str, Any],
             summary: str | None = None) -> dict[str, Any]:
    """The arms of one task, with hashes, sizes and the C/D identity check. Raises ``ValueError``
    when the SFS is invalid, belongs to another task, cites a span the context does not hold, or
    when arms C and D do not carry exactly the same facts."""
    bad = sfs_mod.verify(sfs, context)
    if bad:
        raise ValueError("the SFS fails its checks: " + "; ".join(bad[:5]))
    if sfs["task_id"] != task_id:
        raise ValueError(f"the SFS is for task {sfs['task_id']!r}, not {task_id!r}")
    prose = sfs_mod.render_prose(sfs)
    packet, markdown = sfs_mod.render_packet(sfs)
    packet_json = packet02.to_json(packet)
    check = sfs_mod.identity(sfs, prose, packet_json, markdown)
    if check["outcome"] != "PASS":
        raise ValueError("arms C and D differ: " + "; ".join(check["problems"][:5]))
    full = render_full_context(sfs["intent"], context)
    arms: dict[str, Any] = {
        "A": {"name": ARM_NAMES["A"], "produced": True, "text": full, **measure(full)},
        "B": ({"name": ARM_NAMES["B"], "produced": True, "text": summary, **measure(summary)}
              if summary is not None else
              {"name": ARM_NAMES["B"], "produced": False,
               "reason": "a conventional summary needs a model call; none is made here"}),
        "C": {"name": ARM_NAMES["C"], "produced": True, "text": prose, **measure(prose)},
        "D": {"name": ARM_NAMES["D"], "produced": True, "text": markdown, **measure(markdown),
              "packet_hash": packet["hash"], "packet_json_sha256": measure(packet_json)["sha256"]},
    }
    return {"schema": ARMS_SCHEMA, "task_id": task_id, "context": context_digest(context),
            "documents": len(context), "sfs": sfs_mod.sfs_digest(sfs),
            "facts_by_role": sfs_mod.facts_by_role(sfs), "identity": check, "arms": arms}


# ---------------------------------------------------------------------------- seeded assignment
def rank(seed: str, salt: str, item: str) -> str:
    """The SHA-256 rank of ``item`` under ``seed`` and ``salt`` (hex)."""
    return hashlib.sha256(_SEP.join((seed, salt, item)).encode("utf-8")).hexdigest()


def seeded_order(items: Sequence[str], seed: str, salt: str) -> list[str]:
    """``items`` (distinct slugs) in the order of their seeded ranks; the input order is ignored."""
    _check_seed(seed)
    if not all(is_slug(i) or re.fullmatch(r"[A-Z]", i or "") for i in items):
        raise ValueError("items must be slugs or single capital letters")
    if len(set(items)) != len(items):
        raise ValueError("items must be distinct")
    return sorted(items, key=lambda i: (rank(seed, salt, i), i))


def _check_seed(seed: Any) -> None:
    if not isinstance(seed, str) or not _SEED.fullmatch(seed):
        raise ValueError("a seed is 1 to 64 characters from A-Z, a-z, 0-9, '.', '_' and '-'")


def williams_rows(k: int) -> list[list[int]]:
    """A Williams design for ``k`` arms (as indexes): ``k`` rows for an even ``k``, ``2k`` (the
    rows and their reverses) for an odd one. Each index takes each slot equally often, and each
    ordered pair of different indexes is adjacent (first-order carryover) equally often."""
    if k < 1:
        raise ValueError("a design needs at least one arm")
    seq, lo, hi = [0], 1, k - 1
    while len(seq) < k:
        seq.append(lo if len(seq) % 2 else hi)
        if len(seq) % 2:
            hi -= 1
        else:
            lo += 1
    rows = [[(x + r) % k for x in seq] for r in range(k)]
    return rows + [row[::-1] for row in rows] if k % 2 else rows


def assignment(task_ids: Sequence[str], arms: Sequence[str], seed: str) -> dict[str, Any]:
    """A seeded, balanced assignment record (see the module docstring), with its digest."""
    tasks = seeded_order(list(task_ids), seed, "tasks")
    base = seeded_order(list(arms), seed, "arms")
    if not tasks or not base:
        raise ValueError("an assignment needs tasks and arms")
    design = williams_rows(len(base))
    rows = [{"task_id": t, "order": [base[x] for x in design[i % len(design)]]}
            for i, t in enumerate(tasks)]
    body = {"schema": ASSIGNMENT_SCHEMA, "algorithm": ASSIGNMENT_ALGORITHM, "seed": seed,
            "arms": sorted(arms), "task_ids": sorted(task_ids), "assignment": rows}
    return {**body, "balance": balance(rows, base), "hash": digest(body)}


def balance(rows: Sequence[Mapping[str, Any]], arms: Sequence[str]) -> dict[str, list[int]]:
    """For each arm, how often it takes each slot."""
    return {a: [sum(1 for r in rows if r["order"][j] == a) for j in range(len(arms))]
            for a in sorted(arms)}


def carryover(rows: Sequence[Mapping[str, Any]]) -> dict[str, int]:
    """How often each ordered pair of arms is adjacent (``"A>B"``: B in the slot after A)."""
    out: dict[str, int] = {}
    for r in rows:
        for a, b in zip(r["order"], r["order"][1:]):
            out[f"{a}>{b}"] = out.get(f"{a}>{b}", 0) + 1
    return dict(sorted(out.items()))


def verify_assignment(record: Mapping[str, Any], expected_hash: str | None = None) -> list[str]:
    """Recompute an assignment record from its seed, arms and tasks and list every difference.
    ``expected_hash`` is the registered hash: a record recomputed in full under another seed is
    self-consistent, so only the registered hash tells it apart."""
    try:
        again = assignment(record["task_ids"], record["arms"], record["seed"])
    except (KeyError, TypeError, ValueError) as e:
        return [f"the record cannot be recomputed: {e}"]
    probs = []
    for k in ("schema", "algorithm", "arms", "task_ids", "assignment", "balance", "hash"):
        if record.get(k) != again[k]:
            probs.append(f"{k} differs from the recomputed record")
    extra = sorted(set(record) - set(again))
    if extra:
        probs.append(f"unexpected fields: {extra}")
    if expected_hash is not None and record.get("hash") != expected_hash:
        probs.append("the hash is not the registered one")
    return probs


# ---------------------------------------------------------------------------- dataset manifests
def _files(root: Path) -> list[str]:
    if root.is_symlink() or not root.is_dir():
        raise ValueError(f"{root} is not a directory (or is a symbolic link)")
    out = []

    def fail(err: OSError) -> None:              # os.walk would skip an unreadable directory
        raise ValueError(f"cannot read {err.filename}: {err.strerror}")

    for here, dirs, files in os.walk(root, onerror=fail):
        for name in sorted(dirs) + sorted(files):
            p = Path(here) / name
            if p.is_symlink():
                raise ValueError(f"symbolic link refused: {p.relative_to(root).as_posix()}")
        dirs.sort()
        for name in sorted(files):
            p = Path(here) / name
            if not p.is_file():
                raise ValueError(f"not a regular file: {p.relative_to(root).as_posix()}")
            out.append(p.relative_to(root).as_posix())
    return sorted(out)


def dataset_manifest(root: str | Path) -> dict[str, Any]:
    """Every regular file under ``root``: POSIX path, size and SHA-256, sorted by path, and the
    digest of that list. The directory's own name and location are not part of it."""
    root = Path(root)
    files = []
    for rel in _files(root):
        raw = (root / rel).read_bytes()
        files.append({"path": rel, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()})
    return {"schema": MANIFEST_SCHEMA, "files": files, "hash": digest(files)}


def verify_manifest(root: str | Path, manifest: Mapping[str, Any],
                    expected_hash: str | None = None) -> list[str]:
    """Every difference between ``root`` now and ``manifest``: a manifest that is not exactly the
    form ``dataset_manifest`` writes (fields, entries of exactly ``{path, bytes, sha256}``, no path
    twice, sorted), whose digest does not match its file list, or whose hash is not the registered
    ``expected_hash``; and files missing, added or changed. A self-consistent forged manifest is
    found only through ``expected_hash``."""
    if not isinstance(manifest, Mapping):
        return ["a manifest is a JSON object"]
    probs = []
    if sorted(manifest) != ["files", "hash", "schema"]:
        probs.append("manifest fields must be schema, files and hash")
    if manifest.get("schema") != MANIFEST_SCHEMA:
        probs.append(f"schema must be {MANIFEST_SCHEMA!r}")
    files = manifest.get("files")
    if not isinstance(files, list):
        return probs + ["the manifest has no file list"]
    good = [f for f in files if isinstance(f, Mapping) and sorted(f) == ["bytes", "path", "sha256"]
            and isinstance(f["path"], str) and type(f["bytes"]) is int and f["bytes"] >= 0
            and isinstance(f["sha256"], str) and re.fullmatch(r"[0-9a-f]{64}", f["sha256"])]
    if len(good) != len(files):
        probs.append(f"{len(files) - len(good)} entr(ies) are not exactly {{path, bytes, sha256}}")
    paths = [f["path"] for f in good]
    if len(set(paths)) != len(paths):
        probs.append("a path is listed twice")
    if paths != sorted(paths):
        probs.append("the file list is not sorted by path")
    try:
        if manifest.get("hash") != digest(files):
            probs.append("the manifest's hash is not the digest of its file list")
    except (TypeError, ValueError):
        probs.append("the file list has no canonical form")
    if expected_hash is not None and manifest.get("hash") != expected_hash:
        probs.append("the manifest's hash is not the registered one")
    now = {f["path"]: f for f in dataset_manifest(root)["files"]}
    then = {f["path"]: f for f in good}
    probs += [f"missing: {p}" for p in sorted(set(then) - set(now), key=str)]
    probs += [f"added: {p}" for p in sorted(set(now) - set(then))]
    probs += [f"changed: {p}" for p in sorted(set(now) & set(then)) if now[p] != then[p]]
    return probs


# ---------------------------------------------------------------------------- command line
def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m research.benchmarks.vnext_harness",
                                 description="vNext benchmark infrastructure (no model calls).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="check an SFS file, and its spans against a context")
    c.add_argument("sfs")
    c.add_argument("--context")
    a = sub.add_parser("arms", help="assemble a task's arms as JSON on stdout")
    a.add_argument("sfs")
    a.add_argument("--task", required=True, help="the task the SFS must belong to")
    a.add_argument("--context", required=True)
    a.add_argument("--summary")
    s = sub.add_parser("assign", help="a seeded, balanced assignment record")
    s.add_argument("--seed", required=True)
    s.add_argument("--arms", nargs="+", required=True)
    s.add_argument("--tasks", nargs="+", required=True)
    m = sub.add_parser("manifest", help="a dataset manifest, or verify one")
    m.add_argument("root")
    m.add_argument("--verify")
    m.add_argument("--expect", help="the registered manifest hash")
    args = ap.parse_args(argv)
    if args.cmd == "check":
        doc = json.loads(Path(args.sfs).read_text(encoding="utf-8"))
        context = load_context(args.context) if args.context else None
        probs = sfs_mod.verify(doc, context)
        print(json.dumps({"outcome": "PASS" if not probs else "FAIL", "problems": probs,
                          "sfs": sfs_mod.sfs_digest(doc) if not sfs_mod.problems(doc) else None},
                         indent=2, ensure_ascii=False))
        return 0 if not probs else 1
    if args.cmd == "arms":
        doc = json.loads(Path(args.sfs).read_text(encoding="utf-8"))
        summary = Path(args.summary).read_text(encoding="utf-8") if args.summary else None
        try:
            rec = assemble(args.task, load_context(args.context), doc, summary)
        except ValueError as e:
            print(json.dumps({"outcome": "FAIL", "problems": [str(e)]}, indent=2))
            return 1
        print(json.dumps(rec, indent=2, ensure_ascii=False))
        return 0
    if args.cmd == "assign":
        print(json.dumps(assignment(args.tasks, args.arms, args.seed), indent=2))
        return 0
    if args.verify:
        probs = verify_manifest(args.root, json.loads(Path(args.verify).read_text(encoding="utf-8")),
                                args.expect)
        print(json.dumps({"outcome": "PASS" if not probs else "FAIL", "problems": probs}, indent=2))
        return 0 if not probs else 1
    print(json.dumps(dataset_manifest(args.root), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
