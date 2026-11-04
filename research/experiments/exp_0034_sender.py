"""EXP-0034, arm 3S: the sender's reply as a workspace (analysis plan §3, Amendment 2 item 15).

The sender (``exp_0034_prompts.SENDER_PROMPT``) replies with one JSON list of concepts. This module
turns that reply into the workspace that linker v1 and the closure compile, with the acceptance
rule Amendment 2 fixes (the plan Reviewer's P16):

- the reply is the outermost JSON list in the text (a code fence is allowed): if the whole reply
  (or the whole fenced block) parses as JSON, it must be a list (a JSON object is not one; review
  C12); otherwise the longest JSON list that decodes at any ``[`` is used, so brackets in the
  surrounding prose, such as "[draft]" or "[2]", do not reject a valid list (review C3);
- each object that fails ``tbs.canonical.normalize_concept`` is dropped and counted;
- of duplicate ids the first is kept and the rest are counted;
- relations whose target is not a kept concept are dropped and counted;
- the reply is rejected only if no concept survives (then the driver retries once, and a second
  failure makes the task's arm 3S missing, scored as every required check failed: item 4).

Written by runner session 42 before any held-out task text was read; the driver imports it.
"""

from __future__ import annotations

import json
import re
from typing import Any

from tbs.canonical import normalize_concept

_FENCE = re.compile(r"^```(?:json)?\s*(.*?)\s*```$", re.S)


def _outermost_list(s: str) -> tuple[Any, str | None]:
    """The reply's JSON list, or (None, why not)."""
    try:
        whole = json.loads(s)
    except ValueError:
        pass
    else:
        return (whole, None) if isinstance(whole, list) else (None, "the reply is not a JSON list")
    dec = json.JSONDecoder()
    best: tuple[int, list[Any]] | None = None
    i = s.find("[")
    while i >= 0:
        try:
            obj, end = dec.raw_decode(s, i)
        except ValueError:
            obj, end = None, i
        if isinstance(obj, list) and (best is None or end - i > best[0]):
            best = (end - i, obj)
        i = s.find("[", i + 1)
    return (best[1], None) if best else (None, "no JSON list in the reply")


def parse_sender_reply(text: str) -> dict[str, Any]:
    out: dict[str, Any] = {"ok": False, "concepts": [], "objects": 0, "dropped_invalid": 0,
                           "dropped_duplicate": 0, "dropped_relations": 0, "error": None}
    s = (text or "").strip()
    m = _FENCE.match(s)
    if m:
        s = m.group(1).strip()
    items, why = _outermost_list(s)
    if why is not None:
        out["error"] = why
        return out
    out["objects"] = len(items)
    kept: list[dict[str, Any]] = []
    seen: set[str] = set()
    for obj in items:
        if not isinstance(obj, dict):
            out["dropped_invalid"] += 1
            continue
        try:
            c = normalize_concept(obj)
        except (ValueError, TypeError, AttributeError, KeyError):
            out["dropped_invalid"] += 1
            continue
        if c["id"] in seen:
            out["dropped_duplicate"] += 1
            continue
        seen.add(c["id"])
        kept.append(c)
    for c in kept:
        rels = [r for r in c.get("relations", []) if r.get("target") in seen]
        out["dropped_relations"] += len(c.get("relations", [])) - len(rels)
        c["relations"] = rels
    out["concepts"] = kept
    out["ok"] = bool(kept)
    if not kept:
        out["error"] = "no concept survived"
    return out
