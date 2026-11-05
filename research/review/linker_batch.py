"""Scorer for a held-back batch of a linker candidate (ADR-0005 §2, duty 2; ADR-0006 §3).

The item format and the pass rule are REV-0009's (``research/review/briefs/REV-0009.md``), fixed
before its batch was written. This scorer was written by runner session 57 from that brief
before the batch existed; it has never been run on the batch by its author.

    python3 -m research.review.linker_batch BATCH --link tbs.candidates.linker_v2:link \\
        --out research/review/batches/REV-0009-result.json

Each item has a ``workspace`` (concept objects, as ``tbs.resolver.Unit`` takes them), a
``message`` and a ``part``:

- **``spec``** items test the candidate's docstring. ``require`` lists entries the output must
  hold, each ``{"kind", "text", "candidates"}``: an entry of that kind whose text is exactly
  ``text`` and whose candidates' ids, in order, are ``candidates`` (empty for ``unresolved``).
  ``forbid`` lists ``{"concept": id}``: no ``linked`` or ``ambiguous`` entry names that id.
  A ``require`` entry not found is a **miss**; a forbidden concept named is a **leak**.
- **``meaning``** items test what the message means. ``mentions`` lists ``{"text", "defined",
  "concept"}``: ``text`` is an exact substring of the message (its first occurrence is the
  span); a defined mention names the concept it refers to, a gap has ``defined`` false and no
  concept. Both the candidate and the control (linker v1, ``tbs.linker.link``) are scored with
  EXP-0024's registered reading (``exp_0024_analysis.linker_detail``): a correct link is a
  ``linked`` entry overlapping a defined mention that names its concept; a wrong link is a gap
  overlapped by any ``linked`` entry, or a defined mention overlapped by ``linked`` entries none
  of which names its concept.

**Invalid** items are reported and not scored: not an object, an unknown ``part``, a message
that is not a non-empty string, a workspace ``Unit`` rejects, a ``require``, ``forbid`` or
``mentions`` entry not of the form above, a mention text not in the message, or an id in
``candidates``, ``forbid`` or a mention that is not a workspace concept's id.

**The pass rule** (REV-0009's brief): the candidate passes only when
1. no valid item has a **fault** (the candidate raises, or takes more than 1 s on the item);
2. no valid ``spec`` item has a miss or a leak;
3. pooled over the valid ``meaning`` items, the candidate's wrong links are no more than the
   control's, and its correct links are no fewer than the control's.

The result file (``tbs.review-batch-result/0.1``) keeps the review module's three summary keys:
``faults`` lists the items with a fault; ``contract_violations`` the spec items with a miss, and,
only when the pooled correct links are fewer than the control's, the meaning items where the
candidate has fewer correct links than the control; ``false_readings`` the spec items with a
leak, and, only when the pooled wrong links exceed the control's, the meaning items where the
candidate has more wrong links than the control. So the outcome follows the summary, as
``research.review`` checks. Per-item counts for both linkers are reported on every row.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from research.experiments.exp_0024_analysis import linker_detail
from tbs import linker as control_linker
from tbs.resolver import Unit

RESULT_SCHEMA = "tbs.review-batch-result/0.1"
MAX_SECONDS = 1.0
PARTS = ("spec", "meaning")
KINDS = ("linked", "ambiguous", "unresolved")
ROOT = Path(__file__).resolve().parent.parent.parent


def _ids(item: dict[str, Any]) -> set[str]:
    return {c.get("id") for c in item.get("workspace") or [] if isinstance(c, dict)}


def format_problem(item: Any) -> str:
    """Why ``item`` does not follow the brief's format, or "" when it does."""
    if not isinstance(item, dict):
        return "the item is not an object"
    if item.get("part") not in PARTS:
        return f"part must be one of {', '.join(PARTS)}"
    msg = item.get("message")
    if not isinstance(msg, str) or not msg.strip():
        return "message must be a non-empty string"
    if not isinstance(item.get("workspace"), list):
        return "workspace must be a list of concepts"
    ids = _ids(item)
    if item["part"] == "spec":
        req, forbid = item.get("require", []), item.get("forbid", [])
        if not isinstance(req, list) or not isinstance(forbid, list) or not (req or forbid):
            return "a spec item needs require or forbid entries (lists)"
        for r in req:
            if not (isinstance(r, dict) and r.get("kind") in KINDS and isinstance(r.get("text"), str) and r["text"]
                    and isinstance(r.get("candidates"), list) and all(isinstance(c, str) for c in r["candidates"])):
                return f"require entry {r!r} is not {{kind, text, candidates}}"
            if any(c not in ids for c in r["candidates"]):
                return f"require entry {r!r} names an id the workspace lacks"
        for f in forbid:
            if not (isinstance(f, dict) and isinstance(f.get("concept"), str)):
                return f"forbid entry {f!r} is not {{concept}}"
            if f["concept"] not in ids:
                return f"forbid entry {f!r} names an id the workspace lacks"
    else:
        ments = item.get("mentions")
        if not isinstance(ments, list) or not ments:
            return "a meaning item needs a non-empty mentions list"
        for m in ments:
            if not (isinstance(m, dict) and isinstance(m.get("text"), str) and m["text"]
                    and isinstance(m.get("defined"), bool)):
                return f"mention {m!r} is not {{text, defined, concept}}"
            if m["text"] not in msg:
                return f"mention text {m['text']!r} is not in the message"
            if m["defined"] and m.get("concept") not in ids:
                return f"mention {m!r} names a concept the workspace lacks"
            if not m["defined"] and m.get("concept") is not None:
                return f"gap mention {m!r} names a concept"
    return ""


def entries_of(link: Callable[..., Any], item: dict[str, Any]) -> list[dict[str, Any]]:
    unit = Unit(item["workspace"])
    return [{"kind": e.kind, "text": e.text, "span": [e.start, e.end], "candidates": [c[1] for c in e.candidates]}
            for e in link(item["message"], [unit.concepts[k] for k in unit.keys()])]


def gold_of(item: dict[str, Any]) -> list[dict[str, Any]]:
    out = []
    for m in item["mentions"]:
        i = item["message"].find(m["text"])
        out.append({"span": [i, i + len(m["text"])], "defined": m["defined"], "concept": m.get("concept")})
    return out


def score_item(item: Any, link: Callable[..., Any]) -> dict[str, Any]:
    problem = format_problem(item)
    if problem:
        return {"id": item.get("id") if isinstance(item, dict) else None, "valid": False,
                "error": f"format: {problem}"}
    row: dict[str, Any] = {"id": item.get("id"), "part": item["part"], "valid": True}
    try:
        Unit(item["workspace"])
        control = entries_of(control_linker.link, item)
    except Exception as e:  # noqa: BLE001 - an item the control cannot read is reported, not scored
        row.update(valid=False, error=f"{type(e).__name__}: {e}")
        return row
    t0 = time.perf_counter()
    try:
        got = entries_of(link, item)
    except Exception as e:  # noqa: BLE001 - a candidate exception is a fault
        row.update(fault=f"{type(e).__name__}: {e}", seconds=round(time.perf_counter() - t0, 4))
        return row
    seconds = time.perf_counter() - t0
    row["seconds"] = round(seconds, 4)
    if seconds > MAX_SECONDS:
        row["fault"] = f"took {seconds:.3f} s"
    row["entries"] = [{k: e[k] for k in ("kind", "text", "candidates")} for e in got]
    if item["part"] == "spec":
        have = [(e["kind"], e["text"], e["candidates"]) for e in got]
        row["misses"] = [r for r in item.get("require", []) if (r["kind"], r["text"], r["candidates"]) not in have]
        named = {c for e in got if e["kind"] in ("linked", "ambiguous") for c in e["candidates"]}
        row["leaks"] = [f for f in item.get("forbid", []) if f["concept"] in named]
        row["control_misses"] = len([r for r in item.get("require", [])
                                     if (r["kind"], r["text"], r["candidates"])
                                     not in [(e["kind"], e["text"], e["candidates"]) for e in control]])
    else:
        gold = gold_of(item)
        row["candidate"] = linker_detail(got, gold)
        row["control"] = linker_detail(control, gold)
    return row


def load_link(spec: str) -> Callable[..., Any]:
    module, _, name = spec.partition(":")
    return getattr(importlib.import_module(module), name)


def summarise(rows: list[dict[str, Any]]) -> dict[str, Any]:
    valid = [r for r in rows if r["valid"]]
    spec = [r for r in valid if r["part"] == "spec" and not r.get("fault")]
    meaning = [r for r in valid if r["part"] == "meaning" and "candidate" in r]
    pooled = {who: {k: sum(r[who][k] for r in meaning) for k in ("linked_correct", "wrong_links", "defined", "gaps",
                                                                   "gaps_flagged", "extra_links")}
              for who in ("candidate", "control")}
    more_wrong = pooled["candidate"]["wrong_links"] > pooled["control"]["wrong_links"]
    fewer_right = pooled["candidate"]["linked_correct"] < pooled["control"]["linked_correct"]
    return {
        "items": len(rows), "valid": len(valid), "invalid": [r["id"] for r in rows if not r["valid"]],
        "spec_items": len(spec), "meaning_items": len(meaning),
        "misses": sum(len(r["misses"]) for r in spec), "leaks": sum(len(r["leaks"]) for r in spec),
        "pooled_meaning": pooled,
        "faults": [r["id"] for r in valid if r.get("fault")],
        "contract_violations": [r["id"] for r in spec if r["misses"]]
        + ([r["id"] for r in meaning if r["candidate"]["linked_correct"] < r["control"]["linked_correct"]]
           if fewer_right else []),
        "false_readings": [r["id"] for r in spec if r["leaks"]]
        + ([r["id"] for r in meaning if r["candidate"]["wrong_links"] > r["control"]["wrong_links"]]
           if more_wrong else []),
    }


def score(batch_path: Path, link_spec: str) -> dict[str, Any]:
    raw = batch_path.read_bytes()
    batch = json.loads(raw.decode("utf-8"))
    link = load_link(link_spec)
    module_file = Path(importlib.import_module(link_spec.partition(":")[0]).__file__)
    rows = [score_item(it, link) for it in batch["items"]]
    summary = summarise(rows)
    failed = summary["false_readings"] or summary["contract_violations"] or summary["faults"]
    rel = (lambda p: str(p.resolve().relative_to(ROOT)) if p.resolve().is_relative_to(ROOT) else str(p))
    return {"schema": RESULT_SCHEMA, "review": batch.get("review"),
            "batch": {"file": rel(batch_path), "sha256": hashlib.sha256(raw).hexdigest()},
            "candidate": {"file": rel(module_file), "sha256": hashlib.sha256(module_file.read_bytes()).hexdigest(),
                          "link": link_spec},
            "control": {"file": rel(Path(control_linker.__file__)),
                        "sha256": hashlib.sha256(Path(control_linker.__file__).read_bytes()).hexdigest()},
            "scorer": {"file": rel(Path(__file__)), "sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},
            "scored_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "outcome": "failed" if failed else "passed", "summary": summary, "items": rows}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("batch", type=Path)
    ap.add_argument("--link", required=True, help="module:function, called as link(text, concepts)")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    res = score(a.batch, a.link)
    s = res["summary"]
    p = s["pooled_meaning"]
    print(f"{res['outcome']}: {s['valid']} of {s['items']} items valid ({s['spec_items']} spec, "
          f"{s['meaning_items']} meaning); spec misses {s['misses']}, leaks {s['leaks']}; faults {len(s['faults'])}; "
          f"meaning: correct links {p['candidate']['linked_correct']} vs control {p['control']['linked_correct']}, "
          f"wrong links {p['candidate']['wrong_links']} vs control {p['control']['wrong_links']}; "
          f"invalid {', '.join(str(x) for x in s['invalid']) or 'none'}")
    for r in res["items"]:
        for m in r.get("misses", []):
            print(f"  miss {r['id']}: {m}")
        for lk in r.get("leaks", []):
            print(f"  leak {r['id']}: {lk}")
        if r.get("fault"):
            print(f"  fault {r['id']}: {r['fault']}")
    if a.out:
        a.out.write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
