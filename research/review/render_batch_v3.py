"""Scorer for a held-back batch of a 0.2 rendering candidate (ADR-0005 §2, duty 2), version 3.

Version 3 (runner session 48, 2026-11-04) is ``render_batch.py`` version 2 (sha256
``80eee7f27ac4...``, frozen) with one change, in a path that is not part of the pass rule.
Version 2 renders the control on every valid item, and the control (``render_markdown``)
raises on an item whose concept ``attributes`` is a string or null. That stopped version 2's
first run on REV-0007's batch at 12:58:26Z, before any item was reported. Version 3 catches an
exception from the control: the row gets ``control_error``, each of its misses and leaks gets
``control_has: null``, and the summary lists those items under ``control_errors``. Misses,
leaks, faults, invalid items and the outcome are computed exactly as in version 2; on a batch
where the control never raises, the result equals version 2's apart from ``scorer``,
``scored_at`` and the empty ``control_errors`` list (``tests/test_render_batch_v3.py``).

The item format and the pass rule are REV-0005's (``research/review/briefs/REV-0005.md``), fixed
before its batch was written. Version 2 was written by runner session 46 from that brief while
the batch was being written, without opening the batch. Version 3 was written without opening
REV-0007's batch.

    python3 -m research.review.render_batch_v3 BATCH --render tbs.candidates.render02_values_0_2:render_values \\
        --out research/review/batches/REV-0007-result.json

For each item: ``packages`` become ``tbs.package.build(name, version, concepts, exports=...)``
and the workspace's imports; with ``primaries`` a list, ``packet02.build(unit, message,
primaries, packages=..., **options)``, with ``primaries`` null, ``packet02.compile_message``.
Then ``doc = packet02.load(packet02.to_json(doc), packages)`` and the candidate renders
``render(doc, packages)``. An item whose build or load raises is **invalid**: reported, not
scored. So is an item that does not follow the brief's format: not an object, or ``keep`` and
``drop`` not lists of ``{"text": str, "under": str or null}`` and of strings. (Version 2, session
46, 12:18Z: this format rule was added before anyone ran the scorer on the batch and before the
Developer opened the batch; version 1 would have stopped the whole run on such an item.) On a
valid item:

- **miss:** a ``keep`` text is not in the rendering, or (with ``under``, a whole heading line)
  not after a line equal to ``under`` and before the next line that starts with ``#``. With
  ``under`` appearing more than once, any of its blocks may hold the text;
- **leak:** a ``drop`` text is in the rendering;
- **fault:** the candidate raises, or takes more than 1 s on the item.

The candidate passes only with no miss, no leak and no fault on any valid item. Reported apart:
the invalid items, for each miss or leak whether the control (``render_markdown(doc,
packages)``) contains the same text (null when the control raised), and the items on which the
control raised. The result file (``tbs.review-batch-result/0.1``) keeps the
review module's three summary keys: ``false_readings`` lists the items with a leak,
``contract_violations`` the items with a miss, and ``faults`` the items with a fault.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from tbs import package, packet02
from tbs.resolver import Unit

RESULT_SCHEMA = "tbs.review-batch-result/0.1"
MAX_SECONDS = 1.0
ROOT = Path(__file__).resolve().parent.parent.parent


def build_item(item: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any] | None]:
    """The item's packet document, round-tripped through ``load``, and its packages (or None)."""
    pkgs = {p["name"]: package.build(p["name"], p["version"], p["concepts"], exports=p.get("exports"))
            for p in item.get("packages") or []}
    unit = Unit(item["workspace"], imports={n: package.as_unit(d) for n, d in pkgs.items()})
    opts = dict(item.get("options") or {})
    packages = pkgs or None
    if item.get("primaries") is None:
        doc = packet02.compile_message(item["message"], unit, packages=packages, **opts)
    else:
        doc = packet02.build(unit, item["message"], item["primaries"], packages=packages, **opts)
    return packet02.load(packet02.to_json(doc), packages), packages


def blocks_under(text: str, heading: str) -> list[str]:
    """The text after each line equal to ``heading``, up to the next line that starts with ``#``."""
    lines = text.split("\n")
    out = []
    for i, line in enumerate(lines):
        if line == heading:
            block = []
            for nxt in lines[i + 1:]:
                if nxt.startswith("#"):
                    break
                block.append(nxt)
            out.append("\n".join(block))
    return out


def kept(text: str, k: dict[str, Any]) -> bool:
    if k.get("under") is None:
        return k["text"] in text
    return any(k["text"] in b for b in blocks_under(text, k["under"]))


def format_problem(item: Any) -> str:
    """Why ``item`` does not follow the brief's format, or "" when it does."""
    if not isinstance(item, dict):
        return "the item is not an object"
    keep, drop = item.get("keep", []), item.get("drop", [])
    if not isinstance(keep, list) or not isinstance(drop, list):
        return "keep and drop must be lists"
    for k in keep:
        if not (isinstance(k, dict) and isinstance(k.get("text"), str)
                and (k.get("under") is None or isinstance(k.get("under"), str))):
            return f"keep entry {k!r} is not {{text, under}}"
    for d in drop:
        if not isinstance(d, str):
            return f"drop entry {d!r} is not a string"
    return ""


def score_item(item: dict[str, Any], render: Callable[..., str]) -> dict[str, Any]:
    problem = format_problem(item)
    if problem:
        return {"id": item.get("id") if isinstance(item, dict) else None, "valid": False,
                "error": f"format: {problem}"}
    row: dict[str, Any] = {"id": item.get("id"), "valid": True}
    try:
        doc, packages = build_item(item)
    except Exception as e:  # noqa: BLE001 - an item that does not build is reported, not scored
        row.update(valid=False, error=f"{type(e).__name__}: {e}")
        return row
    t0 = time.perf_counter()
    try:
        text = render(doc, packages)
    except Exception as e:  # noqa: BLE001 - a candidate exception is a fault
        row.update(fault=f"{type(e).__name__}: {e}", seconds=round(time.perf_counter() - t0, 4),
                   misses=[], leaks=[])
        return row
    seconds = time.perf_counter() - t0
    row["seconds"] = round(seconds, 4)
    if seconds > MAX_SECONDS:
        row["fault"] = f"took {seconds:.3f} s"
    try:
        control: str | None = packet02.render_markdown(doc, packages)
    except Exception as e:  # noqa: BLE001 - the control is a diagnostic, not part of the pass rule
        control = None
        row["control_error"] = f"{type(e).__name__}: {e}"
    row["misses"] = [{"text": k["text"], "under": k.get("under"),
                      "control_has": None if control is None else kept(control, k)}
                     for k in item.get("keep", []) if not kept(text, k)]
    row["leaks"] = [{"text": d, "control_has": None if control is None else d in control}
                    for d in item.get("drop", []) if d in text]
    row["sha256"] = hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]
    return row


def load_render(spec: str) -> Callable[..., str]:
    module, _, name = spec.partition(":")
    return getattr(importlib.import_module(module), name)


def score(batch_path: Path, render_spec: str) -> dict[str, Any]:
    raw = batch_path.read_bytes()
    batch = json.loads(raw.decode("utf-8"))
    render = load_render(render_spec)
    module_file = Path(importlib.import_module(render_spec.partition(":")[0]).__file__)
    rows = [score_item(it, render) for it in batch["items"]]
    valid = [r for r in rows if r["valid"]]
    summary = {"items": len(rows), "valid": len(valid), "invalid": [r["id"] for r in rows if not r["valid"]],
               "false_readings": [r["id"] for r in valid if r.get("leaks")],
               "contract_violations": [r["id"] for r in valid if r.get("misses")],
               "faults": [r["id"] for r in valid if r.get("fault")],
               "keep": sum(len(it.get("keep", [])) for it in batch["items"] if not format_problem(it)),
               "drop": sum(len(it.get("drop", [])) for it in batch["items"] if not format_problem(it)),
               "misses": sum(len(r.get("misses", [])) for r in valid),
               "leaks": sum(len(r.get("leaks", [])) for r in valid),
               "control_errors": [r["id"] for r in valid if r.get("control_error")]}
    failed = summary["false_readings"] or summary["contract_violations"] or summary["faults"]
    rel = (lambda p: str(p.resolve().relative_to(ROOT)) if p.resolve().is_relative_to(ROOT) else str(p))
    return {"schema": RESULT_SCHEMA, "review": batch.get("review"),
            "batch": {"file": rel(batch_path), "sha256": hashlib.sha256(raw).hexdigest()},
            "candidate": {"file": rel(module_file), "sha256": hashlib.sha256(module_file.read_bytes()).hexdigest(),
                          "render": render_spec},
            "scorer": {"file": rel(Path(__file__)), "sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},
            "scored_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "outcome": "failed" if failed else "passed", "summary": summary, "items": rows}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("batch", type=Path)
    ap.add_argument("--render", required=True, help="module:function, called as render(doc, packages)")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    res = score(a.batch, a.render)
    s = res["summary"]
    print(f"{res['outcome']}: {s['valid']} of {s['items']} items valid; misses {s['misses']} in "
          f"{len(s['contract_violations'])} items, leaks {s['leaks']} in {len(s['false_readings'])} items, "
          f"faults {len(s['faults'])}; invalid {', '.join(s['invalid']) or 'none'}")
    for r in res["items"]:
        for m in r.get("misses", []):
            print(f"  miss {r['id']}: {m['text']!r} under {m['under']!r} (control has it: {m['control_has']})")
        for lk in r.get("leaks", []):
            print(f"  leak {r['id']}: {lk['text']!r} (control has it: {lk['control_has']})")
        if r.get("fault"):
            print(f"  fault {r['id']}: {r['fault']}")
        if r.get("control_error"):
            print(f"  control error {r['id']}: {r['control_error']}")
    if a.out:
        a.out.write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
