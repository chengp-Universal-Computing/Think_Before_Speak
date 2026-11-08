"""Where usage comes from, and how complete each source is (Cycle 05; EXP-0050).

Sources, best first:

1. **The CLI's result object** (``claude -p --output-format json`` prints one;
   ``--output-format stream-json --verbose`` prints one per segment, after a ``system`` ``init``
   event that names the session). Its ``modelUsage`` is cumulative for the process and includes
   subagents; ``total_cost_usd`` is the client-side cost estimate on the same basis. Its
   ``usage`` excludes subagents and, when a background notification re-invoked the session,
   covers only the last segment: the 48-hour run's ledger used it, and lost 40.5% of the tokens
   (``reports/TOKEN_LEDGER_AUDIT.md``). So only ``modelUsage`` makes a ``final`` report; a result
   without it gives a ``partial`` one.
2. **The session's transcripts** (``~/.claude/projects/<project>/<session_id>.jsonl``, and
   ``<session_id>/subagents/*.jsonl``): per API call usage, one entry per message id (a message
   with several content blocks is written as several lines with the same id; the last line wins).
   They exist even when the process was killed, so they reconstruct a session that never printed
   a result. A call cut off mid-stream is logged without a ``stop_reason``; such calls are counted
   and reported (``interrupted``), because their input was processed. A call cut off before its
   first message line leaves no trace, so a killed session's transcripts are a lower bound
   (``partial``), never ``final``.
3. **CLI ``cost-state`` events** in older transcripts (CLI 2.1.317 wrote them; 2.1.319 does
   not): cumulative ``modelUsage`` per model. Used only to cross-check history.

No source here is a provider bill. Subscription use is not billed per token; dollar figures are
the CLI's list-price estimates.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping

from .usage_ledger import FIELDS, LedgerError, usage_from_model_usage


def projects_dir(cwd: Path, home: Path | None = None) -> Path:
    """Claude Code keeps a project's transcripts under its path with non-alphanumerics as '-'."""
    return (home or Path.home()) / ".claude/projects" / re.sub(r"[^A-Za-z0-9]", "-", str(Path(cwd).resolve()))


def json_objects(text: str) -> list[dict[str, Any]]:
    """Every JSON object in ``text``: a whole-document object or array, or one object per line."""
    text = text.strip()
    if not text:
        return []
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        data = None
    if isinstance(data, dict):
        return [data]
    if isinstance(data, list):
        return [d for d in data if isinstance(d, dict)]
    out = []
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("{"):
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                continue  # a torn last line of a killed process
            if isinstance(d, dict):
                out.append(d)
    return out


def results(text: str) -> list[dict[str, Any]]:
    return [d for d in json_objects(text) if d.get("type") == "result" or ("usage" in d and "result" in d)]


def session_id(text: str) -> str | None:
    """The session id from a ``system`` ``init`` event, else from any result."""
    objs = json_objects(text)
    for d in objs:
        if d.get("type") == "system" and d.get("subtype") == "init" and d.get("session_id"):
            return str(d["session_id"])
    for d in reversed(objs):
        if d.get("session_id"):
            return str(d["session_id"])
    return None


@dataclass
class ResultUsage:
    usage: dict[str, int] | None
    complete: bool
    scope: str
    source: str
    cost_usd: float | None
    notes: list[str] = field(default_factory=list)


def usage_from_results(found: list[Mapping[str, Any]]) -> ResultUsage:
    """Usage from the result objects of one process (the last ``modelUsage`` is cumulative)."""
    if not found:
        return ResultUsage(None, False, "self", "none", None, ["no result object"])
    last = found[-1]
    cost = last.get("total_cost_usd", last.get("cost_usd"))
    cost = float(cost) if isinstance(cost, (int, float)) else None
    notes = [f"{len(found)} result objects"] if len(found) > 1 else []
    mu = last.get("modelUsage")
    if isinstance(mu, Mapping) and not mu:
        # an empty modelUsage is a complete zero only when nothing says a call was made (ledger review F1, g02 N8):
        # no API time, a zero legacy usage, no cost, and no earlier result with a non-zero modelUsage
        def zero_usage(u: Any) -> bool:  # a non-numeric value is no proof of zero (g02 N13a)
            if u is None:
                return True
            if not isinstance(u, Mapping):
                return False
            vals = [u.get(k) for k in FIELDS]
            return all(v is None or (isinstance(v, (int, float)) and not isinstance(v, bool) and v == 0) for v in vals)

        def zero_cost(r: Mapping[str, Any]) -> bool:
            c = r.get("total_cost_usd", r.get("cost_usd"))
            return c is None or (isinstance(c, (int, float)) and not isinstance(c, bool) and c == 0)

        def zero_model_usage(m: Any) -> bool:
            if not isinstance(m, Mapping):
                return m is None
            try:
                return not sum(usage_from_model_usage(m).values())
            except (TypeError, ValueError, AttributeError, LedgerError):
                return False
        earlier = found[:-1]
        signals = {
            "duration_api_ms": last.get("duration_api_ms") == 0,
            "usage": zero_usage(last.get("usage")),
            "cost": zero_cost(last),
            "earlier modelUsage": all(zero_model_usage(r.get("modelUsage")) for r in earlier),
            "earlier usage and cost": all(zero_usage(r.get("usage")) and zero_cost(r) for r in earlier),  # g02 N13b
        }
        if not all(signals.values()):
            return ResultUsage({k: 0 for k in FIELDS}, False, "self", "cli_result.usage", cost,
                               notes + [f"empty modelUsage, but a call may have been made "
                                        f"(signals: {', '.join(k for k, ok in signals.items() if not ok)}): "
                                        "usage unknown, not zero"])
    if isinstance(mu, Mapping):  # present (and, if empty, with no API time: no call was made)
        return ResultUsage(usage_from_model_usage(mu), True, "self_and_children", "cli_result.modelUsage", cost, notes)
    u = last.get("usage")
    if isinstance(u, Mapping):
        part = {k: int(u.get(k) or 0) for k in FIELDS}
        return ResultUsage(part, False, "self", "cli_result.usage", cost,
                           notes + ["no modelUsage: usage excludes subagents and earlier segments"])
    return ResultUsage(None, False, "self", "none", cost, notes + ["result has no usage"])


@dataclass
class TranscriptUsage:
    usage: dict[str, int]
    messages: int
    interrupted: int
    files: int
    subagent_files: int
    cost_state_tokens: int | None
    notes: list[str] = field(default_factory=list)


def file_messages(path: Path) -> tuple[list[dict[str, int]], int]:
    """(per-message usage in order, how many messages ended without a stop_reason)."""
    order: list[str] = []
    usage: dict[str, dict[str, int]] = {}
    stop: dict[str, Any] = {}
    with open(path, encoding="utf-8", errors="replace") as f:
        for n, line in enumerate(f):
            if '"assistant"' not in line:
                continue
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            msg = ev.get("message") if isinstance(ev, dict) else None
            if ev.get("type") != "assistant" or not isinstance(msg, dict) or not isinstance(msg.get("usage"), dict):
                continue
            mid = str(msg.get("id") or f"line-{n}")
            if mid not in usage:
                order.append(mid)
            usage[mid] = {k: int(msg["usage"].get(k) or 0) for k in FIELDS}
            stop[mid] = msg.get("stop_reason")
    return [usage[m] for m in order], sum(1 for m in order if stop[m] is None)


def cost_state_tokens(path: Path) -> int | None:
    found = None
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            if '"cost-state"' not in line:
                continue
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(ev, dict) and ev.get("type") == "cost-state":
                found = ev
    if not found:
        return None
    return sum(int(u.get(k) or 0) for u in (found.get("modelUsage") or {}).values()
               for k in ("inputTokens", "outputTokens", "cacheReadInputTokens", "cacheCreationInputTokens"))


def transcript_usage(project: Path, sid: str) -> TranscriptUsage | None:
    """Usage of session ``sid`` and its subagents from its transcripts, or None if there are none."""
    main = Path(project) / f"{sid}.jsonl"
    if not main.exists():
        return None
    files = [main] + sorted((Path(project) / sid / "subagents").glob("*.jsonl"))
    sums = dict.fromkeys(FIELDS, 0)
    messages = interrupted = 0
    for f in files:
        msgs, cut = file_messages(f)
        messages += len(msgs)
        interrupted += cut
        for u in msgs:
            for k in FIELDS:
                sums[k] += u[k]
    notes = [f"{interrupted} call(s) without a stop_reason (cut off mid-stream) are counted"] if interrupted else []
    return TranscriptUsage(sums, messages, interrupted, len(files), len(files) - 1, cost_state_tokens(main), notes)
