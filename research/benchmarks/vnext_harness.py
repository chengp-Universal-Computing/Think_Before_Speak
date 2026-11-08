"""vNext benchmark harness: arm assembly, seeded assignment, dataset manifests (no model calls).

**Status: PROPOSED benchmark infrastructure, PENDING the founder.** Written 2026-11-06 by runner
session 5 of Cycle 05 (``run-28617b6b``) for taskbook v3.1 §11 and
``research/proposals/CONTEXT_SELECTION_VNEXT.md`` §5. Taskbook line 854 allows benchmark
infrastructure in Cycle 05; line 858 forbids a confirmatory run until frozen evaluation assets and
approval are in place. Nothing here calls a model, reads ``research/benchmarks/data/`` or writes
outside the paths it is given. Changed by runner session 7 (2026-11-06) for the preregistration
proposal's fresh check (``research/review/c05/session06-prereg-check/FINDINGS.md``): ``assemble``
takes the task's frozen intent (P1), the ``assign`` example uses valid task ids (P16), and
``assign --verify`` checks a record against its registered hash (proposal §10 item 6). The same
session then answered a fresh check of that change
(``research/review/c05/session07-harness-check/FINDINGS.md``, K1 to K11). Changed by runner
session 9 (2026-11-06) for the independent review ``research/review/c05/vnext-infra/REVIEW.md``:
F3 (a task id that is not a slug is a ``HarnessDefect``), F4 (the ``manifest`` CLI), F6
(document ids checked against the text domain; arm A's trailing-newline rule documented), and
tests for its mutants M18 (with ``selected_fact_set``'s F1, F8, M8 and R2).

- ``assemble(task_id, context, sfs, summary=None, *, intent)``: the four arms of one task from one
  permitted context and one Selected Fact Set (``research.benchmarks.selected_fact_set``).
  ``intent`` is the task's frozen intent: arm A is that intent and the full context; B the
  conventional model summary, recorded only when a summary text is supplied (it needs a model
  call, so this cycle never produces one); C the SFS as prose; D the same SFS as a TBS packet.
  Assembly refuses a task id that is not a slug, a frozen intent outside the SFS text domain, a
  context whose document ids are outside it (runner session 9, review F3 and F6), an SFS that
  fails its checks, whose spans are not in the context, or whose intent is not the frozen intent byte for byte (so
  the selector cannot write into the head of arms A, C and D), and refuses to return arms C and D
  unless the fact-identity check passes. A refusal is a ``SelectionFailure`` (the SFS is not an
  object or fails its own checks) or a ``HarnessDefect`` (a fault in what the driver writes or in
  the renderers, checked first, which stops a run). The CLI's ``arms`` prints it as ``kind``, and
  adds a third kind, ``input_error``: a file that cannot be read (the SFS, the summary or the
  context), or a context directory that ``load_context`` refuses (a symbolic link, a special file,
  or a document id outside the text domain; that last fault given to ``assemble`` as a mapping is a
  ``HarnessDefect``), which stops a run too. Every arm text is hashed and measured (characters, UTF-8 bytes, whitespace words;
  model tokens are UNKNOWN here, since counting them needs the model's tokenizer). Arm B is the
  summary text alone, without the frozen intent at its head (a question for the founder).
- ``assignment(task_ids, arms, seed)``: a seeded, balanced assignment. Items are ranked by the
  SHA-256 of seed, salt and item, which, unlike ``random.shuffle``, does not depend on the Python
  version. Each task, in seeded order, gets the next row of a Williams design over a seeded arm
  order: ``order[j]`` is the arm of the task's j-th slot. When the number of tasks is a multiple
  of the design's rows (the number of arms if it is even, twice it if odd), each arm takes each
  slot equally often and each ordered pair of arms is adjacent equally often, so ``order[0]`` alone
  also allocates tasks to arms in equal numbers. ``verify_assignment`` recomputes a record from its
  seed, compares every field as canonical JSON (types included), and compares the registered hash
  when given; ``assign --verify`` requires that hash, since a record recomputed in full under
  another seed is self-consistent, and refuses a record file that gives a key twice.
- ``dataset_manifest(root)`` and ``verify_manifest(root, manifest, expected_hash)``: every regular
  file under a directory with its size and SHA-256, the manifest's own digest, and the differences
  later. Symbolic links, special files and unreadable directories are refused, so a manifest cannot
  silently cover a file outside its tree or leave one out. Empty directories are not recorded.

    python3 -m research.benchmarks.vnext_harness check SFS.json [--context DIR]
    python3 -m research.benchmarks.vnext_harness arms SFS.json --task ID --intent TEXT --context DIR [--summary FILE]
    python3 -m research.benchmarks.vnext_harness assign --seed SEED --arms A B C D --tasks t01 t02 ...
    python3 -m research.benchmarks.vnext_harness assign --verify RECORD.json --expect HASH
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
from tbs.canonical import canonical_json, digest, is_slug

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
    its text, read as strict UTF-8. Symbolic links are refused, and so is a document id outside
    the SFS text domain (the rule ``context_problem`` checks), since arm A writes each id on a line
    of its own. A refused id raises ``ValueError``."""
    root = Path(root)
    out = {}
    for rel in _files(root):
        p = sfs_mod.text_problem(rel)
        if p:
            raise ValueError(f"document id {rel!r} {p}")
        out[rel] = (root / rel).read_bytes().decode("utf-8")
    return out


def context_problem(context: Any) -> str:
    """Why ``context`` cannot be a permitted context, or ``""``: it must map document ids to
    texts, and every id must be in the SFS text domain (one line, no control or invisible format
    character, no leading or trailing whitespace, no ``[[`` or ``]]``). Arm A writes ``Document
    <id>:`` on a line of its own, so an id with a line break would forge lines in arm A (review
    F6 of ``research/review/c05/vnext-infra/REVIEW.md``). Document texts are not limited: they are
    the frozen task material, given verbatim."""
    if not isinstance(context, Mapping):
        return "the context is not a mapping of document ids to texts"
    for d in sorted(context, key=str):
        p = sfs_mod.text_problem(d)
        if p:
            return f"the document id {d!r} {p}"
        if not isinstance(context[d], str):
            return f"the document {d!r} is not text"
    return ""


def context_digest(context: Mapping[str, str]) -> str:
    """The digest of a permitted context: each document id with the SHA-256 of its UTF-8 text."""
    return digest({d: hashlib.sha256(t.encode("utf-8")).hexdigest() for d, t in context.items()})


def render_full_context(intent: str, context: Mapping[str, str]) -> str:
    """Arm A: the intent, then every document in id order under a ``Document <id>:`` line, the
    parts joined by one blank line. Each document's trailing newlines are dropped before the join
    (``rstrip("\\n")``), so arm A carries each document's text except its trailing newlines; the
    context digest covers the files as they are (review F6; whether to keep this is for the
    founder). A document's own text can hold a line such as ``Document x:``, which arm A does not
    escape (the delimiters are a choice for the founder)."""
    parts = [intent]
    for d in sorted(context):
        parts.append(f"Document {d}:\n" + context[d].rstrip("\n"))
    return "\n\n".join(parts) + "\n"


# ---------------------------------------------------------------------------- arm assembly
class SelectionFailure(ValueError):
    """The SFS fails its own checks (schema, verification rules, spans): the selector's failure,
    which the sender driver's retry, removal and repair rules handle (preregistration proposal §3)."""


class HarnessDefect(ValueError):
    """The task id is not a slug, the frozen intent is outside the text domain, the context fails
    ``context_problem`` (it is not a mapping, a document id is outside the text domain, or a
    document is not text), the SFS's task or intent is not the task's, or arms C and D differ: a
    defect of the harness, the driver or the task files, which stops a run before any
    receiver call (proposal §3, second check R4). The proposal has the driver, not the selector,
    write the frozen intent into the SFS; this module assumes the driver sets the task id too (a
    choice for the founder)."""


def first_difference(a: str, b: str) -> str:
    """Where two texts first differ: the index (from 0), both lengths and the code points there."""
    i = next((k for k, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    at = [f"U+{ord(s[i]):04X}" if i < len(s) else "the end of the text" for s in (a, b)]
    return f"at index {i} (from 0) of lengths {len(a)} and {len(b)}, {at[0]} against {at[1]}"


def _driver_problem(task_id: str, intent: str, sfs: Mapping[str, Any]) -> str:
    """Why the fields the driver writes (the task id and the frozen intent) are wrong, or ``""``.
    Checked before the SFS's own checks, so a driver fault is a ``HarnessDefect`` whatever else
    the selector got wrong (preregistration proposal §3, second check R4)."""
    if sfs.get("task_id") != task_id:
        return f"the SFS is for task {sfs.get('task_id')!r}, not {task_id!r}"
    written = sfs.get("intent")
    if not isinstance(written, str):
        return "the SFS has no intent text, though the driver writes the frozen intent into it"
    if written.encode("utf-8", "surrogatepass") != intent.encode("utf-8"):
        return ("the SFS's intent is not the task's frozen intent, "
                + first_difference(written, intent) + " (the SFS's first)")
    return ""


def assemble(task_id: str, context: Mapping[str, str], sfs: Mapping[str, Any],
             summary: str | None = None, *, intent: str) -> dict[str, Any]:
    """The arms of one task, with hashes, sizes and the C/D identity check. ``intent`` is the
    task's frozen intent (preregistration proposal §3). Raises ``HarnessDefect`` when the frozen
    intent is outside the SFS text domain; when the SFS (an object) belongs to another task, or
    lacks an intent text, or has one that is not the frozen one byte for byte (no normalisation),
    whatever else is wrong with it; or when arms C and D do not carry exactly the same facts.
    Raises ``SelectionFailure`` when the SFS is not an object, or fails its own checks, or cites a
    span the context does not hold. Both are ``ValueError``; neither is a subclass of the other.
    Runner session 9 added two ``HarnessDefect`` checks, made before the driver's fields and the
    SFS checks: a task id that is not a slug, checked first (the driver writes it; review F3), and,
    after the frozen intent, a context that fails ``context_problem`` (review F6)."""
    if not is_slug(task_id):
        raise HarnessDefect(f"the task id {task_id!r} is not a slug")
    p = sfs_mod.text_problem(intent)
    if p:
        raise HarnessDefect(f"the frozen intent {p}")
    p = context_problem(context)
    if p:
        raise HarnessDefect(p)
    if isinstance(sfs, Mapping):
        p = _driver_problem(task_id, intent, sfs)
        if p:
            raise HarnessDefect(p)
    bad = sfs_mod.verify(sfs, context)
    if bad:
        raise SelectionFailure("the SFS fails its checks: " + "; ".join(bad[:5]))
    prose = sfs_mod.render_prose(sfs)
    packet, markdown = sfs_mod.render_packet(sfs)
    packet_json = packet02.to_json(packet)
    check = sfs_mod.identity(sfs, prose, packet_json, markdown)
    if check["outcome"] != "PASS":
        raise HarnessDefect("arms C and D differ: " + "; ".join(check["problems"][:5]))
    full = render_full_context(intent, context)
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


def _same(a: Any, b: Any) -> bool:
    """Equal as canonical JSON, so that ``3.0`` is not ``3`` and ``true`` is not ``1``."""
    try:
        return canonical_json(a) == canonical_json(b)
    except (TypeError, ValueError, RecursionError):
        return False


def verify_assignment(record: Mapping[str, Any], expected_hash: str | None = None) -> list[str]:
    """Recompute an assignment record from its seed, arms and tasks and list every difference.
    Each field must equal the recomputed one as canonical JSON, types included. ``expected_hash``
    is the registered hash: a record recomputed in full under another seed is self-consistent, so
    only the registered hash tells it apart."""
    if not isinstance(record, Mapping):
        return ["an assignment record is a JSON object"]
    try:
        again = assignment(record["task_ids"], record["arms"], record["seed"])
    except (KeyError, TypeError, ValueError, RecursionError) as e:
        return [f"the record cannot be recomputed: {e}"]
    probs = []
    for k in ("schema", "algorithm", "arms", "task_ids", "assignment", "balance", "hash"):
        if not _same(record.get(k), again[k]):
            probs.append(f"{k} differs from the recomputed record")
    extra = sorted(set(record) - set(again), key=str)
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
def _no_duplicate_keys(pairs: Sequence[tuple[str, Any]]) -> dict[str, Any]:
    """A ``json.loads`` hook that refuses a key given twice in one object."""
    out: dict[str, Any] = {}
    for k, v in pairs:
        if k in out:
            raise ValueError(f"the key {k!r} is given twice in one object")
        out[k] = v
    return out


def _read_text(path: str) -> str:
    """A file's text as strict UTF-8. Raises ``ValueError`` for any file that cannot be read."""
    try:
        return Path(path).read_text(encoding="utf-8")
    except OSError as e:
        raise ValueError(f"{path}: {e.strerror or e}") from None


def _read_json(path: str) -> Any:
    """A JSON file, read strictly: UTF-8, no key given twice in one object, not nested too deeply
    to parse. Raises ``ValueError`` (fix checks K6, K7, L2 and L3)."""
    text = _read_text(path)
    try:
        return json.loads(text, object_pairs_hook=_no_duplicate_keys)
    except RecursionError:
        raise ValueError(f"{path}: nested too deeply to parse") from None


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
    a.add_argument("--intent", required=True,
                   help="the task's frozen intent; the SFS's intent must be the same text")
    a.add_argument("--context", required=True)
    a.add_argument("--summary")
    s = sub.add_parser(
        "assign", help="a seeded, balanced assignment record, or verify one",
        description="Two modes. Make a record: --seed SEED --arms ARM ... --tasks TASK ... (all "
                    "three). Verify one: --verify RECORD.json --expect HASH (both), which "
                    "recomputes the record from its own seed, arms and tasks.")
    s.add_argument("--seed", help="making: 1 to 64 characters from A-Z a-z 0-9 . _ -")
    s.add_argument("--arms", nargs="+", metavar="ARM",
                   help="making: arm ids, each a slug or a single capital letter")
    s.add_argument("--tasks", nargs="+", metavar="TASK",
                   help="making: task ids, each a slug (such as t01) or a single capital letter")
    s.add_argument("--verify", metavar="RECORD.json", help="verifying: the record to recompute")
    s.add_argument("--expect", metavar="HASH",
                   help="verifying, required: the registered hash, sha256: and 64 lowercase hex digits")
    m = sub.add_parser("manifest", help="a dataset manifest, or verify one")
    m.add_argument("root")
    m.add_argument("--verify")
    m.add_argument("--expect", help="the registered manifest hash")
    args = ap.parse_args(argv)
    if args.cmd == "check":
        try:
            doc = _read_json(args.sfs)
            context = load_context(args.context) if args.context else None
        except (OSError, ValueError) as e:
            print(json.dumps({"outcome": "FAIL", "problems": [f"cannot be read: {e}"], "sfs": None},
                             indent=2, ensure_ascii=False))
            return 1
        probs = sfs_mod.verify(doc, context)
        print(json.dumps({"outcome": "PASS" if not probs else "FAIL", "problems": probs,
                          "sfs": sfs_mod.sfs_digest(doc) if not sfs_mod.problems(doc) else None},
                         indent=2, ensure_ascii=False))
        return 0 if not probs else 1
    if args.cmd == "arms":
        try:
            doc = _read_json(args.sfs)
            summary = _read_text(args.summary) if args.summary else None
            rec = assemble(args.task, load_context(args.context), doc, summary, intent=args.intent)
        except (OSError, ValueError) as e:
            kind = ("harness_defect" if isinstance(e, HarnessDefect) else
                    "selection_failure" if isinstance(e, SelectionFailure) else "input_error")
            print(json.dumps({"outcome": "FAIL", "kind": kind, "problems": [str(e)]}, indent=2))
            return 1
        print(json.dumps(rec, indent=2, ensure_ascii=False))
        return 0
    if args.cmd == "assign":
        given = [f"--{k}" for k in ("seed", "arms", "tasks") if getattr(args, k) is not None]
        if args.verify is None:
            if args.expect is not None:
                s.error("--expect needs --verify")
            if len(given) != 3:
                s.error("--seed, --arms and --tasks are all required, or --verify RECORD.json "
                        "--expect HASH")
            try:
                rec = assignment(args.tasks, args.arms, args.seed)
            except ValueError as e:
                s.error(str(e))
            print(json.dumps(rec, indent=2))
            return 0
        if given:
            s.error(f"--verify takes the seed, arms and tasks from the record, not {' '.join(given)}")
        if args.expect is None:
            s.error("--verify needs --expect HASH, the registered hash: a record recomputed in "
                    "full under another seed is self-consistent")
        if not re.fullmatch(r"sha256:[0-9a-f]{64}", args.expect):
            s.error("--expect must be sha256: followed by 64 lowercase hex digits")
        try:
            record = _read_json(args.verify)
        except ValueError as e:
            probs = [f"the record cannot be read: {e}"]
        else:
            probs = verify_assignment(record, args.expect)
        print(json.dumps({"outcome": "PASS" if not probs else "FAIL", "problems": probs}, indent=2))
        return 0 if not probs else 1
    if args.verify is None and args.expect is not None:      # review F4, as assign does
        m.error("--expect needs --verify")
    if args.verify is not None:      # so --verify "" is a FAIL ("cannot be read"), not make mode
        try:
            probs = verify_manifest(args.root, _read_json(args.verify), args.expect)
        except (OSError, ValueError) as e:
            probs = [f"cannot be read: {e}"]
        print(json.dumps({"outcome": "PASS" if not probs else "FAIL", "problems": probs}, indent=2))
        return 0 if not probs else 1
    try:                                                      # review F4: no traceback
        made = dataset_manifest(args.root)
    except (OSError, ValueError) as e:
        print(json.dumps({"outcome": "FAIL", "problems": [f"cannot be read: {e}"]}, indent=2))
        return 1
    print(json.dumps(made, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
