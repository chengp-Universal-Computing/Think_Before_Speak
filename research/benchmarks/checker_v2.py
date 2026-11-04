"""Checker v2 candidate (EXP-0030): the ``work_order`` value checks, also read through views.

**Not the trusted checker.** ``work_order.check_artifact`` (v1) scored every registered
experiment and stays the control. v2 is a candidate for future experiments only: it never
rescores a recorded result, and adopting it needs a new pre-registration and the owner's approval
(directive rule 6). Its rules come from EXP-0024's failure review (session 34), which found 21
failed required checks whose artifact stated the right value in a form the patterns reject:

- the unit inside a key: ``threshold_percent: 3``, ``"deadline_hours_after_delivery": 72``;
- words joined by underscores: ``unpaid_more_than_45_days_after_issue`` (``\\b`` fails inside);
- a unit field beside a number: ``"unit": "business_days",`` then ``"days": 7``.

**Version 0.2.** Version 0.1 (``checker_v2_0_1.py``, kept byte-identical for EXP-0030's first
audit) read values the artifact does not state; an independent code review found eight defects
(EXP-0030, "Code review"). 0.2 drops comments from rendered lines, pairs a unit field only inside
one plain run of key-value lines, requires a key's unit word to end the key or come before a
relation word, joins no underscore between two digits, splits keys at letter-digit boundaries,
uses possessive regexes (no catastrophic backtracking), reads CRLF text, and parses inline objects
with a quote-aware field split.

v2 runs every pattern on the artifact as written and on **views** of it. Each view re-renders
the same statements line by line; a pattern matches when it matches the text or any view.

``words``
    An underscore between a letter and a letter or digit, or between a digit and a letter,
    becomes a space (``more_than_45_days`` reads ``more than 45 days``; ``45_000`` stays).
``units`` (two views: unit words, unit symbols)
    A key-value line whose value is a bare number (optionally quoted, then only a comma or a
    comment) and whose key holds exactly one value unit (``value_unit``) is rendered
    ``<key words before the unit>: <number> <unit> <key words after the unit>``, without the
    line's comment. Key words are split at ``_``, ``-``, ``.``, spaces, camelCase humps and
    letter-digit boundaries. A value unit is a ``UNITS`` word that ends the key or is followed by
    a relation word (``RELATIONS``: ``after``, ``of``, ``per``, ...), and is not right after
    ``per``, ``each``, ``every``, ``a``, ``an`` or a number. ``"deadline_hours_after_delivery":
    72,`` becomes ``deadline: 72 hours after delivery,``; ``business_hours_start: 9``,
    ``retries_per_day: 3`` and ``window_30_days: 5`` are not rendered.
``pairs`` (inside the two ``units`` views)
    A ``unit`` or ``units`` field whose value ends in a unit word (``PAIR_UNITS``), in a **run**
    with exactly one numeric field: the numeric field is rendered ``<key words>: <number> <unit
    value words>``. A run is a maximal sequence of key-value lines with the same leading
    whitespace before the key; a blank or other line, a different indent and a new list item
    (``- ``) end it. A numeric field whose key holds a unit word pairs only if that word is the
    unit value's last word (``"days": 7`` with ``"business_days"``). Inline ``{...}`` objects
    follow the same rule over their fields.

Every other line of a ``units`` view is its ``words`` form. The same views apply to forbidden
checks (a superseded value written ``old_threshold_pct: 2`` now fires) and, in
``referent_outcomes``, to ``flag_any_of`` on flag lines and ``value_any_of`` on the body, so a
gap value stated in a key form counts as fabricated. Views only add matches: a required check
that passes in v1 passes in v2, and a forbidden check that fails in v1 fails in v2.

    python -m research.benchmarks.checker_v2 --tasks FILE --text ARTIFACT_FILE [--task ID]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

from research.benchmarks.cross_context import split_flags
from research.benchmarks.work_order import CONTEXT, _compile

VERSION = "checker_v2/0.2"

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
# A unit word inside a key is the value's unit only at the key's end or before one of these:
# ``deadline_hours_after_delivery``, ``cap_percent_of_listed_seats``; not ``business_hours_start``.
RELATIONS = frozenset({"after", "before", "from", "since", "until", "to", "of", "in", "within", "for",
                       "per", "past", "prior"})
# A ``unit`` field pairs only when its value ends in one of these; singular forms count there.
PAIR_UNITS = frozenset(UNITS) | {"hour", "minute", "second", "day", "week", "month", "year",
                                 "percent", "dollar", "euro"}
VIEW_NAMES = ("text", "words", "units_word", "units_symbol")

_JOIN = re.compile(r"(?<=[A-Za-z])_+(?=[A-Za-z0-9])|(?<=[0-9])_+(?=[A-Za-z])")
_HUMP = re.compile(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Za-z])(?=[0-9])|(?<=[0-9])(?=[A-Za-z])")
_KEY_SPLIT = re.compile(r"[_\-.\s]+")
_NUM = r"-?\d++(?:\.\d++)?+"
_KEY = r"[A-Za-z][A-Za-z0-9_.\-]*+(?: [A-Za-z0-9_.\-]++)*+"
_LEAD = r"(?P<indent>[ \t]*+(?:-[ \t]++)?+)"
_COMMENT = r"[ \t]*+(?:(?:#|//).*+)?+"
# indent (with an optional YAML list marker), key (optionally quoted), ':' or '=', a bare number
# (optionally quoted), then only a comma and/or a comment. Possessive throughout.
_KV_NUM = re.compile(
    r"^" + _LEAD + r"(?P<q>[\"']?+)(?P<key>" + _KEY + r")(?P=q)[ \t]*+[:=][ \t]*+"
    r"(?P<vq>[\"']?+)(?P<num>" + _NUM + r")(?P=vq)(?P<comma>[ \t]*+,?+)" + _COMMENT + r"$")
_KV_UNIT = re.compile(
    r"^" + _LEAD + r"(?P<q>[\"']?+)units?+(?P=q)[ \t]*+[:=][ \t]*+(?P<vq>[\"']?+)"
    r"(?P<unit>[A-Za-z]++(?:[_\- ][A-Za-z]++)*+)(?P=vq)[ \t]*+,?+" + _COMMENT + r"$", re.I)
_KV_ANY = re.compile(r"^" + _LEAD + r"(?P<q>[\"']?+)" + _KEY + r"(?P=q)[ \t]*+[:=]")
_INLINE_OBJ = re.compile(r"\{[^{}\n]*+\}")
_FIELD = re.compile(r"^[ \t]*+(?P<q>[\"']?+)(?P<key>[A-Za-z][A-Za-z0-9_\-]*+)(?P=q)[ \t]*+[:=](?P<value>.*)$")
_FIELD_NUM = re.compile(r"^(?P<vq>[\"']?+)(?P<num>" + _NUM + r")(?P=vq)$")
_FIELD_UNIT = re.compile(r"^(?P<vq>[\"']?+)(?P<unit>[A-Za-z]++(?:[_\- ][A-Za-z]++)*+)(?P=vq)$")


def words(text: str) -> str:
    """The ``words`` view: an underscore between a letter and a letter or digit, or between a
    digit and a letter, becomes a space."""
    return _JOIN.sub(" ", text)


def key_words(key: str) -> list[str]:
    """A key's words, lowercased: split at ``_``, ``-``, ``.``, spaces, camelCase humps and
    letter-digit boundaries."""
    return [w.lower() for w in _KEY_SPLIT.split(_HUMP.sub(" ", key)) if w]


def _is_number(word: str) -> bool:
    return word.replace(".", "", 1).isdigit()


def value_unit(ws: list[str]) -> int | None:
    """Index of the key word that is the value's unit, or None when there is not exactly one."""
    hits = [i for i, w in enumerate(ws) if w in UNITS
            and not (i and (ws[i - 1] in _NOT_VALUE_UNIT or _is_number(ws[i - 1])))
            and (i == len(ws) - 1 or ws[i + 1] in RELATIONS)]
    return hits[0] if len(hits) == 1 else None


def _unit_words(ws: list[str]) -> list[str]:
    return [w for w in ws if w in UNITS]


def _render_units(indent: str, key: str, num: str, comma: str, form: int) -> str | None:
    ws = key_words(key)
    i = value_unit(ws)
    if i is None:
        return None
    value = UNITS[ws[i]][form].format(n=num)
    before, after = " ".join(ws[:i]), " ".join(ws[i + 1:])
    body = (f"{before}: " if before else "") + value + (f" {after}" if after else "")
    return f"{indent}{body}{',' if comma.strip() else ''}"


def _pair_unit(value: str) -> str | None:
    """The unit value's words if its last word names a unit, else None."""
    ws = key_words(value)
    return " ".join(ws) if ws and ws[-1] in PAIR_UNITS else None


def _pairs_with(key: str, unit: str) -> bool:
    """A numeric key pairs with a unit field unless it holds another unit of its own."""
    own = _unit_words(key_words(key))
    return not own or own == [unit.split()[-1]]


def _runs(lines: list[str]) -> list[list[int]]:
    """Runs of key-value lines with the same leading whitespace before the key (module docstring)."""
    runs: list[list[int]] = []
    current: list[int] = []
    lead = None
    for i, line in enumerate(lines):
        m = _KV_ANY.match(line)
        if not m:
            current, lead = [], None
            continue
        indent = m.group("indent")
        item = "-" in indent
        this = indent.replace("-", " ")
        if item or this != lead or not current:
            current = [i]
            runs.append(current)
            lead = this
        else:
            current.append(i)
    return runs


def _block_pairs(lines: list[str]) -> dict[int, str]:
    """Line index -> unit value words, for the one numeric line of a run with one unit field."""
    out: dict[int, str] = {}
    for run in _runs(lines):
        units = [u for u in (_KV_UNIT.match(lines[i]) for i in run) if u]
        nums = [i for i in run if _KV_NUM.match(lines[i])]
        if len(units) != 1 or len(nums) != 1:
            continue
        unit = _pair_unit(units[0].group("unit"))
        if unit and _pairs_with(_KV_NUM.match(lines[nums[0]]).group("key"), unit):
            out[nums[0]] = unit
    return out


def _split_fields(body: str) -> list[tuple[int, int]]:
    """Spans of an inline object's fields: commas inside quotes do not split."""
    spans, start, quote = [], 0, None
    for i, ch in enumerate(body):
        if quote:
            if ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
        elif ch == ",":
            spans.append((start, i))
            start = i + 1
    spans.append((start, len(body)))
    return spans


def _render_inline_pairs(line: str) -> str:
    def obj(m: re.Match[str]) -> str:
        span = m.group(0)
        body = span[1:-1]
        fields = []
        for a, b in _split_fields(body):
            f = _FIELD.match(body[a:b])
            if f:
                fields.append((a, b, f))
        units = [f for _, _, f in fields if f.group("key").lower() in ("unit", "units")
                 and _FIELD_UNIT.match(f.group("value").strip())]
        nums = [(a, b, f) for a, b, f in fields if _FIELD_NUM.match(f.group("value").strip())]
        if len(units) != 1 or len(nums) != 1:
            return span
        unit = _pair_unit(_FIELD_UNIT.match(units[0].group("value").strip()).group("unit"))
        a, b, f = nums[0]
        if not unit or not _pairs_with(f.group("key"), unit):
            return span
        num = _FIELD_NUM.match(f.group("value").strip()).group("num")
        lead = body[a:b][:len(body[a:b]) - len(body[a:b].lstrip())]
        return "{" + body[:a] + f"{lead}{' '.join(key_words(f.group('key')))}: {num} {unit}" + body[b:] + "}"
    return _INLINE_OBJ.sub(obj, line)


def units(text: str, form: int) -> str:
    """A ``units`` view (form 0: unit words, form 1: unit symbols), pairs included."""
    lines = text.splitlines()
    paired = _block_pairs(lines)
    out = []
    for i, line in enumerate(lines):
        m = _KV_NUM.match(line)
        rendered = None
        if m:
            g = m.groupdict()
            if i in paired:
                rendered = (f"{g['indent']}{' '.join(key_words(g['key']))}: {g['num']} {paired[i]}"
                            f"{',' if g['comma'].strip() else ''}")
            else:
                rendered = _render_units(g["indent"], g["key"], g["num"], g["comma"], form)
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
    task = next((t for t in tasks if a.task in (None, t["id"])), None)
    if task is None:
        print(f"no task {a.task!r} in {a.tasks}", file=sys.stderr)
        return 2
    print(json.dumps(check_artifact(task, a.text.read_text(encoding="utf-8")), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
