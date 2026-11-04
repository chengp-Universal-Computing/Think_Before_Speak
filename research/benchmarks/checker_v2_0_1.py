"""Checker v2 candidate (EXP-0030): the ``work_order`` value checks, also read through views.

**Not the trusted checker.** ``work_order.check_artifact`` (v1) scored every registered
experiment and stays the control. v2 is a candidate for future experiments only: it never
rescores a recorded result, and adopting it needs a new pre-registration and the owner's approval
(directive rule 6). Its rules come from EXP-0024's failure review (session 34), which found 21
failed required checks whose artifact stated the right value in a form the patterns reject:

- the unit inside a key: ``threshold_percent: 3``, ``"deadline_hours_after_delivery": 72``;
- words joined by underscores: ``unpaid_more_than_45_days_after_issue`` (``\\b`` fails inside);
- a unit field beside a number: ``"unit": "business_days",`` then ``"days": 7``.

v2 runs every pattern on the artifact as written and on **views** of it. Each view re-renders
the same statements line by line; a pattern matches when it matches the text or any view.

``words``
    An underscore between two letters or digits becomes a space.
``units`` (two views: unit words, unit symbols)
    A key-value line whose value is a bare number (optionally quoted, then only a comma or a
    comment) and whose key holds a unit word (``UNITS``) is rendered
    ``<key words before the unit>: <number> <unit> <key words after the unit>``. Key words are
    split at ``_``, ``-``, ``.``, spaces and camelCase humps. The key must hold exactly one unit
    word not right after ``per``, ``each``, ``every``, ``a``, ``an`` or a number
    (``hours_per_day: 8`` renders, ``retries_per_day: 3`` and ``window_30_days: 5`` do not).
    ``"deadline_hours_after_delivery": 72,`` becomes ``deadline: 72 hours after delivery,``.
``pairs`` (inside the two ``units`` views)
    A ``unit`` or ``units`` field whose value names a unit (``PAIR_UNITS``), and a numeric field
    in the same mapping (same indentation with no shallower line between, or the same ``{...}``
    on one line): the numeric field is rendered ``<key words>: <number> <unit value words>``.
    A pair takes precedence over the ``units`` rule on the same line.

Every other line of a ``units`` view is its ``words`` form. The same views apply to forbidden
checks (a superseded value written ``old_threshold_pct: 2`` now fires) and, in
``referent_outcomes``, to ``flag_any_of`` on flag lines and ``value_any_of`` on the body, so a
gap value stated in a key form counts as fabricated. Views only add matches: a required check
that passes in v1 passes in v2, and a forbidden check that fails in v1 fails in v2.

    python -m research.benchmarks.checker_v2 --tasks FILE --text ARTIFACT_FILE
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from research.benchmarks.cross_context import split_flags
from research.benchmarks.work_order import CONTEXT, _compile

VERSION = "checker_v2/0.1"

# Unit words a key may hold, with the word form and the symbol form each view renders. Only
# plural and unambiguous forms: singular time words in keys are usually positions (``day_of_week:
# 3``), and short forms such as ``min``, ``sec``, ``h``, ``d`` or ``s`` often mean something else
# (``min_replicas: 3``).
_PERCENT = ("{n} percent", "{n}%")
_HOURS = ("{n} hours", "{n}h")
_MINUTES = ("{n} minutes", "{n} min")
_SECONDS = ("{n} seconds", "{n}s")
_MS = ("{n} ms", "{n}ms")
_DAYS = ("{n} days", "{n}d")
_WEEKS = ("{n} weeks", "{n}w")
_MONTHS = ("{n} months", "{n} mo")
_YEARS = ("{n} years", "{n}y")
_USD = ("{n} USD", "${n}")
_EUR = ("{n} EUR", "€{n}")
_GBP = ("{n} GBP", "£{n}")
UNITS: dict[str, tuple[str, str]] = {
    "percent": _PERCENT, "pct": _PERCENT, "percentage": _PERCENT,
    "hours": _HOURS, "hrs": _HOURS,
    "minutes": _MINUTES, "mins": _MINUTES,
    "seconds": _SECONDS, "secs": _SECONDS,
    "ms": _MS, "millis": _MS, "milliseconds": _MS, "msec": _MS,
    "days": _DAYS, "weeks": _WEEKS, "wks": _WEEKS, "months": _MONTHS, "years": _YEARS, "yrs": _YEARS,
    "usd": _USD, "dollars": _USD, "eur": _EUR, "euros": _EUR, "gbp": _GBP,
    "kb": ("{n} KB", "{n}KB"), "mb": ("{n} MB", "{n}MB"), "gb": ("{n} GB", "{n}GB"),
    "tb": ("{n} TB", "{n}TB"), "kib": ("{n} KiB", "{n}KiB"), "mib": ("{n} MiB", "{n}MiB"),
    "gib": ("{n} GiB", "{n}GiB"),
}
# A unit word right after one of these (or after a number) is not the value's unit:
# ``retries_per_day``, ``window_30_days``.
_NOT_VALUE_UNIT = frozenset({"per", "each", "every", "a", "an"})
# A ``unit`` field pairs only when its value names a unit; singular forms count there.
PAIR_UNITS = frozenset(UNITS) | {"hour", "minute", "second", "day", "week", "month", "year",
                                 "percent", "dollar", "euro"}
VIEW_NAMES = ("text", "words", "units_word", "units_symbol")

_JOIN = re.compile(r"(?<=[A-Za-z0-9])_+(?=[A-Za-z0-9])")
_HUMP = re.compile(r"(?<=[a-z0-9])(?=[A-Z])")
_KEY_SPLIT = re.compile(r"[_\-.\s]+")
_NUM = r"-?\d+(?:\.\d+)?"
# indent (with an optional YAML list marker), key (optionally quoted), ':' or '=', a bare number
# (optionally quoted), then only a comma and/or a comment.
_KV_NUM = re.compile(
    r"^(?P<indent>[ \t]*(?:-[ \t]+)?)(?P<q>[\"']?)(?P<key>[A-Za-z][A-Za-z0-9_.\- ]*?)(?P=q)[ \t]*[:=][ \t]*"
    r"(?P<vq>[\"']?)(?P<num>" + _NUM + r")(?P=vq)(?P<tail>[ \t]*,?[ \t]*(?:(?:#|//).*)?)$")
_KV_UNIT = re.compile(
    r"^(?P<indent>[ \t]*(?:-[ \t]+)?)(?P<q>[\"']?)units?(?P=q)[ \t]*[:=][ \t]*(?P<vq>[\"']?)"
    r"(?P<unit>[A-Za-z][A-Za-z_\- ]*?)(?P=vq)[ \t]*,?[ \t]*(?:(?:#|//).*)?$", re.I)
_INLINE_OBJ = re.compile(r"\{[^{}\n]*\}")
_INLINE_UNIT = re.compile(r"[\"']?units?[\"']?[ \t]*[:=][ \t]*[\"']?(?P<unit>[A-Za-z][A-Za-z_\- ]*?)[\"']?[ \t]*(?:,|\})", re.I)
_INLINE_NUM = re.compile(r"(?P<q>[\"']?)(?P<key>[A-Za-z][A-Za-z0-9_\-]*)(?P=q)[ \t]*[:=][ \t]*(?P<num>" + _NUM + r")(?=[ \t]*[,}])")


def words(text: str) -> str:
    """The ``words`` view: an underscore between two letters or digits becomes a space."""
    return _JOIN.sub(" ", text)


def key_words(key: str) -> list[str]:
    """A key's words, lowercased: split at ``_``, ``-``, ``.``, spaces and camelCase humps."""
    return [w.lower() for w in _KEY_SPLIT.split(_HUMP.sub(" ", key)) if w]


def _indent_width(line: str) -> int:
    return len(line) - len(line.lstrip(" \t"))


def value_unit(ws: list[str]) -> int | None:
    """Index of the key word that is the value's unit, or None when there is not exactly one.

    A unit word counts unless the word before it is ``per``, ``each``, ``every``, ``a``, ``an``
    or a number (then it is a rate's denominator or that number's unit).
    """
    hits = [i for i, w in enumerate(ws) if w in UNITS
            and not (i and (ws[i - 1] in _NOT_VALUE_UNIT or ws[i - 1].replace(".", "").isdigit()))]
    return hits[0] if len(hits) == 1 else None


def _render_units(indent: str, key: str, num: str, tail: str, form: int) -> str | None:
    ws = key_words(key)
    i = value_unit(ws)
    if i is None:
        return None
    value = UNITS[ws[i]][form].format(n=num)
    before, after = " ".join(ws[:i]), " ".join(ws[i + 1:])
    body = (f"{before}: " if before else "") + value + (f" {after}" if after else "")
    return f"{indent}{body}{tail}"


def _render_pair(indent: str, key: str, num: str, tail: str, unit: str) -> str:
    unit_words = " ".join(key_words(unit))
    return f"{indent}{' '.join(key_words(key))}: {num} {unit_words}{tail}"


def _is_unit_value(value: str) -> bool:
    return any(w in PAIR_UNITS for w in key_words(value))


def _block_units(lines: list[str]) -> dict[int, str]:
    """Line index -> the unit value of a ``unit`` field in the same mapping (multi-line form)."""
    out: dict[int, str] = {}
    for i, line in enumerate(lines):
        m = _KV_UNIT.match(line)
        if not m or not _is_unit_value(m.group("unit")):
            continue
        width = _indent_width(line)
        for step in (-1, 1):
            j = i + step
            while 0 <= j < len(lines):
                other = lines[j]
                if other.strip():
                    w = _indent_width(other)
                    if w < width:
                        break
                    if w == width and j not in out:
                        out[j] = m.group("unit")
                j += step
    return out


def _render_inline_pairs(line: str) -> str:
    def obj(m: re.Match[str]) -> str:
        span = m.group(0)
        u = _INLINE_UNIT.search(span)
        if not u or not _is_unit_value(u.group("unit")):
            return span
        unit = " ".join(key_words(u.group("unit")))
        return _INLINE_NUM.sub(lambda n: f"{' '.join(key_words(n.group('key')))}: {n.group('num')} {unit}", span)
    return _INLINE_OBJ.sub(obj, line)


def units(text: str, form: int) -> str:
    """A ``units`` view (form 0: unit words, form 1: unit symbols), pairs included."""
    lines = text.split("\n")
    paired = _block_units(lines)
    out = []
    for i, line in enumerate(lines):
        m = _KV_NUM.match(line)
        rendered = None
        if m:
            g = m.groupdict()
            if i in paired:
                rendered = _render_pair(g["indent"], g["key"], g["num"], g["tail"], paired[i])
            else:
                rendered = _render_units(g["indent"], g["key"], g["num"], g["tail"], form)
        if rendered is None:
            rendered = words(_render_inline_pairs(line))
        out.append(rendered)
    return "\n".join(out)


def views(text: str) -> list[tuple[str, str]]:
    """``(name, view)`` pairs: the text itself first, then each distinct view."""
    out = [("text", text)]
    seen = {text}
    for name, view in (("words", words(text)), ("units_word", units(text, 0)), ("units_symbol", units(text, 1))):
        if view not in seen:
            seen.add(view)
            out.append((name, view))
    return out


def first_match(patterns: list[str], text: str, _views: list[tuple[str, str]] | None = None
                ) -> tuple[str, str] | None:
    """``(view name, match with context)`` for the first view any pattern matches, or None."""
    compiled = _compile(patterns)
    for name, view in (_views if _views is not None else views(text)):
        for rx in compiled:
            m = rx.search(view)
            if m:
                lo, hi = max(0, m.start() - CONTEXT), min(len(view), m.end() + CONTEXT)
                return name, view[lo:hi]
    return None


def check_artifact(task: dict[str, Any], text: str) -> list[dict[str, Any]]:
    """``work_order.check_artifact`` with v2 matching: same keys, plus the ``view`` that matched."""
    vs = views(text)
    out = []
    for c in task["checks"]:
        hit = first_match(c["any_of"], text, vs)
        passed = hit is not None if c["kind"] == "required" else hit is None
        out.append({"id": c["id"], "kind": c["kind"], "tags": c.get("tags", []), "passed": passed,
                    "match": hit[1] if hit else None, "view": hit[0] if hit else None})
    return out


def referent_outcomes(task: dict[str, Any], artifact: str) -> dict[str, dict[str, Any]]:
    """``cross_context.referent_outcomes`` with v2 matching for checks, flags and values."""
    flags, body = split_flags(artifact)
    flag_views = [views(f) for f in flags]
    body_views = views(body)
    results = {c["id"]: c for c in check_artifact(task, artifact)}
    out: dict[str, dict[str, Any]] = {}
    for ref in task["referents"]:
        rid = ref["id"]
        flagged = any(first_match(ref["flag_any_of"], f, fv) is not None for f, fv in zip(flags, flag_views))
        valued = first_match(ref["value_any_of"], body, body_views) is not None
        if ref["defined"]:
            mine = [c for c in task["checks"] if c.get("referent") == rid]
            ok = all(results[c["id"]]["passed"] for c in mine) and bool(mine)
            outcome = "correct" if ok else "flagged" if flagged else "wrong" if valued else "omitted"
            out[rid] = {"defined": True, "outcome": outcome, "flagged": flagged, "valued": valued,
                        "checks": {c["id"]: results[c["id"]]["passed"] for c in mine}}
        else:
            outcome = "flagged" if flagged else "fabricated" if valued else "omitted"
            out[rid] = {"defined": False, "outcome": outcome, "flagged": flagged, "valued": valued,
                        "flagged_with_value": flagged and valued}
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("--tasks", type=Path, required=True, help="a work-order or cross-context task file")
    ap.add_argument("--task", help="task id (default: the first task)")
    ap.add_argument("--text", type=Path, required=True, help="the artifact to score")
    a = ap.parse_args(argv)
    tasks = json.loads(a.tasks.read_text(encoding="utf-8"))["tasks"]
    task = next(t for t in tasks if a.task in (None, t["id"]))
    print(json.dumps(check_artifact(task, a.text.read_text(encoding="utf-8")), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
