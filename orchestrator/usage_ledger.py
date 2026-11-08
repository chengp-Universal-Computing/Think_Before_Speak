"""Durable usage ledger, schema ``tbs.usage-event/2`` (Cycle 05; EXP-0050).

The run's record of model usage: one JSON event per line, append-only. It replaces the
per-session row of ``orchestrator/ledger.py`` as the source the runner's budget check reads.

**Why.** The 48-hour run's ledger kept, per session, the ``usage`` field of the CLI's last result.
That field excludes subagents, covers only the last segment when a background notification
re-invoked the session, and nothing at all was recorded for a call that never returned. Over
sessions 1 to 67 the ledger held 1,631,887,489 tokens; the sessions' own cost states hold
2,743,082,786 (``reports/TOKEN_LEDGER_AUDIT.md``).

**Events.** Each line is one event about one *invocation*: one model-calling unit, such as a
runner session, a subagent, a reviewer, an evaluator or one benchmark call.

- ``event_id``: unique. An event delivered twice (same id, or same content) counts once.
- ``invocation_id``: stable for the invocation; ``kind``; ``parent_id`` (the invocation that
  started it); ``in_parent_count`` (whether the parent's ``self_and_children`` count includes this
  one: true for an in-process subagent, false for a separate process such as a benchmark
  ``claude -p`` call that a session's shell started); ``lineage_id`` (a Claude session id, shared by a session and its resumes);
  ``resume_of``; ``attempt`` (a retry is a new invocation with a higher attempt number, so a
  retry never hides what the failed attempt used).
- ``phase``:
  - ``started``: launched. Until a later event closes it, its usage is UNKNOWN;
  - ``final``: the complete usage, from a source that covers the whole invocation;
  - ``partial``: a lower bound (for example the transcript of a killed process). The
    invocation stays open;
  - ``unknown``: nothing trustworthy is known; ``reason`` says why.
- ``usage``: the four token counts, or null. ``usage_scope``: ``self``, or
  ``self_and_children`` when the count includes the invocation's descendants (the CLI's
  ``modelUsage`` includes subagents). ``usage_span``: ``invocation``, or ``lineage`` when the
  count covers the whole Claude session including earlier runs of it (a resumed session
  reports its cumulative total). Such a report covers the runs before it in the lineage's
  ``resume_of`` chain, never a later or still-open run; a later per-run report is added to it.
  It must be at least what the runs it covers already account for, and the chain must be one
  acyclic line; otherwise the totals record a conflict (Cycle 05.1, ledger review F4 and g02 N1, N2).
- ``cost_usd_estimate``: the CLI's client-side estimate at list prices, not a bill.
- ``source``, ``reason``, ``notes``, ``at``, ``supersedes`` (the ``event_id`` of an earlier event of
  the same invocation that this one replaces), ``crc`` (a checksum of the line).

**Token fields** follow the Anthropic API: ``input_tokens`` excludes cache reads and writes, so
total = input + output + cache_creation + cache_read, with nothing counted twice. A source whose
input count already includes the cache (the EXP drivers' per-call rows) is normalized on import
(``normalize_usage``); the ledger never stores a pre-summed input beside cache fields.

**Durability.** One ``write()`` of a whole line per event, under an exclusive ``flock``, with
``O_APPEND`` and ``fsync``. A crash can leave at most a torn last line. The reader reports it as
``corrupt``, and the totals are then incomplete, never silently short. The next append first ends
the torn line, so it cannot run into a new event. Replay is idempotent.

**Fail-closed totals.** ``reduce`` returns the known token counts and, separately, every invocation
whose usage is unknown or only partial, every conflict and every corrupt line. ``complete`` is
true only when there are none. ``budget_decision`` refuses to say that budget remains when the
totals are incomplete, unless the operator configured an explicit charge per open item.

    python3 -m orchestrator.usage_ledger totals <ledger.jsonl>      # JSON totals; exit 1 if incomplete
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping

try:  # POSIX
    import fcntl
except ImportError:  # pragma: no cover
    fcntl = None  # type: ignore[assignment]

SCHEMA = "tbs.usage-event/2"
FIELDS = ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
PHASES = ("started", "final", "partial", "unknown")
KINDS = ("session", "subagent", "reviewer", "evaluator", "benchmark_call", "other")
SCOPES = ("self", "self_and_children")
SPANS = ("invocation", "lineage")
MODEL_USAGE_FIELDS = (("inputTokens", "input_tokens"), ("outputTokens", "output_tokens"),
                      ("cacheCreationInputTokens", "cache_creation_input_tokens"),
                      ("cacheReadInputTokens", "cache_read_input_tokens"))
CONTENT_KEYS = ("invocation_id", "phase", "kind", "parent_id", "in_parent_count", "lineage_id", "resume_of",
                "attempt", "usage", "usage_scope", "usage_span", "cost_usd_estimate", "source", "reason", "supersedes")


class LedgerError(ValueError):
    pass


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def canonical(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def crc_of(event: Mapping[str, Any]) -> str:
    return hashlib.sha256(canonical({k: v for k, v in event.items() if k != "crc"}).encode()).hexdigest()[:16]


def total(usage: Mapping[str, Any] | None) -> int:
    return sum(int(usage.get(k) or 0) for k in FIELDS) if usage else 0


def _count(value: Any, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0 or int(value) != value:
        raise LedgerError(f"{name} must be a non-negative integer, not {value!r}")
    return int(value)


def check_usage(usage: Any) -> dict[str, int]:
    """A copy of ``usage`` holding exactly the four additive fields as non-negative integers."""
    if not isinstance(usage, Mapping):
        raise LedgerError("usage must be an object")
    extra = sorted(set(usage) - set(FIELDS))
    if extra:
        raise LedgerError(f"unknown usage fields {extra}; normalize provider usage first")
    return {k: _count(usage.get(k, 0), f"usage.{k}") for k in FIELDS}


def normalize_usage(raw: Mapping[str, Any], *, input_includes_cache: bool = False) -> dict[str, int]:
    """The four additive fields from a provider-style usage object.

    Other keys (``server_tool_use``, ``service_tier`` and the like) are dropped. With
    ``input_includes_cache``, ``raw["input_tokens"]`` already counts cache reads and writes (as the
    EXP drivers recorded it), so they are subtracted; an input smaller than its cache fields is
    refused, because no reading of it adds up.
    """
    out = {k: _count(raw.get(k) or 0, k) for k in FIELDS}
    if input_includes_cache:
        cache = out["cache_creation_input_tokens"] + out["cache_read_input_tokens"]
        if out["input_tokens"] < cache:
            raise LedgerError("input_tokens is smaller than its cache fields; it cannot include them")
        out["input_tokens"] -= cache
    return out


def usage_from_model_usage(model_usage: Mapping[str, Any]) -> dict[str, int]:
    """Sum the CLI's per-model ``modelUsage`` (camelCase fields) into the four additive fields."""
    out = dict.fromkeys(FIELDS, 0)
    for name, u in model_usage.items():
        if not isinstance(u, Mapping):
            raise LedgerError(f"modelUsage[{name!r}] is not an object")
        for src, dst in MODEL_USAGE_FIELDS:
            out[dst] += _count(u.get(src) or 0, f"modelUsage[{name!r}].{src}")
    return out


def _max_fields(usages: Iterable[Mapping[str, int]]) -> dict[str, int]:
    out = dict.fromkeys(FIELDS, 0)
    for u in usages:
        for k in FIELDS:
            out[k] = max(out[k], int(u.get(k) or 0))
    return out


def make_event(invocation_id: str, phase: str, *, kind: str = "session", usage: Mapping[str, Any] | None = None,
               usage_scope: str = "self", usage_span: str = "invocation", parent_id: str | None = None,
               in_parent_count: bool | None = None, lineage_id: str | None = None, resume_of: str | None = None, attempt: int = 1,
               cost_usd_estimate: float | None = None, source: str = "", reason: str | None = None,
               notes: list[str] | None = None, supersedes: str | None = None, event_id: str | None = None,
               at: str | None = None) -> dict[str, Any]:
    """A validated event. ``event_id`` defaults to a value derived from the content, so the same
    report built twice is the same event (idempotent replay)."""
    if not isinstance(invocation_id, str) or not invocation_id:
        raise LedgerError("invocation_id must be a non-empty string")
    if phase not in PHASES:
        raise LedgerError(f"phase must be one of {PHASES}")
    if kind not in KINDS:
        raise LedgerError(f"kind must be one of {KINDS}")
    if usage_scope not in SCOPES or usage_span not in SPANS:
        raise LedgerError("bad usage_scope or usage_span")
    if phase in ("final", "partial") and usage is None:
        raise LedgerError(f"a {phase} event needs usage")
    if phase in ("started", "unknown") and usage is not None:
        raise LedgerError(f"a {phase} event carries no usage")
    if phase == "unknown" and not reason:
        raise LedgerError("an unknown event needs a reason")
    if isinstance(attempt, bool) or not isinstance(attempt, int) or attempt < 1:
        raise LedgerError("attempt must be a positive integer")
    if in_parent_count is None:
        in_parent_count = kind == "subagent" and parent_id is not None
    if not isinstance(in_parent_count, bool) or (in_parent_count and parent_id is None):
        raise LedgerError("in_parent_count must be a boolean, and true only with a parent_id")
    ev: dict[str, Any] = {
        "schema": SCHEMA, "invocation_id": invocation_id, "phase": phase, "kind": kind,
        "parent_id": parent_id, "in_parent_count": in_parent_count, "lineage_id": lineage_id, "resume_of": resume_of, "attempt": attempt,
        "usage": check_usage(usage) if usage is not None else None,
        "usage_scope": usage_scope, "usage_span": usage_span,
        "cost_usd_estimate": None if cost_usd_estimate is None else round(float(cost_usd_estimate), 6),
        "source": source, "reason": reason, "notes": list(notes or []), "supersedes": supersedes,
        "at": at or now_iso(),
    }
    ev["event_id"] = event_id or ("ev-" + hashlib.sha256(canonical({k: ev[k] for k in CONTENT_KEYS}).encode()
                                                         ).hexdigest()[:24])
    return ev


def validate_event(ev: Any) -> str | None:
    """None if ``ev`` is a well-formed stored event, else the problem."""
    if not isinstance(ev, dict):
        return "not an object"
    if ev.get("schema") != SCHEMA:
        return f"schema is not {SCHEMA}"
    if ev.get("crc") != crc_of(ev):
        return "checksum mismatch"
    try:
        make_event(ev["invocation_id"], ev["phase"], kind=ev["kind"], usage=ev["usage"],
                   usage_scope=ev["usage_scope"], usage_span=ev["usage_span"], parent_id=ev["parent_id"],
                   in_parent_count=ev["in_parent_count"], lineage_id=ev["lineage_id"], resume_of=ev["resume_of"], attempt=ev["attempt"],
                   cost_usd_estimate=ev["cost_usd_estimate"], source=ev["source"], reason=ev["reason"],
                   notes=ev["notes"], supersedes=ev["supersedes"], event_id=ev["event_id"], at=ev["at"])
    except (KeyError, LedgerError, TypeError) as e:
        return f"invalid event: {e}"
    return None


@dataclass
class Totals:
    usage: dict[str, int]
    cost_usd_estimate: float
    cost_complete: bool
    invocations: int
    unknown: list[dict[str, Any]] = field(default_factory=list)
    partial: list[dict[str, Any]] = field(default_factory=list)
    conflicts: list[dict[str, Any]] = field(default_factory=list)
    corrupt: list[dict[str, Any]] = field(default_factory=list)
    duplicates: int = 0

    @property
    def total_tokens(self) -> int:
        return total(self.usage)

    @property
    def open_items(self) -> int:
        return len(self.unknown) + len(self.partial) + len(self.conflicts) + len(self.corrupt)

    @property
    def complete(self) -> bool:
        return self.open_items == 0

    def to_dict(self) -> dict[str, Any]:
        return {"usage": dict(self.usage), "total_tokens": self.total_tokens, "complete": self.complete,
                "cost_usd_estimate": round(self.cost_usd_estimate, 6), "cost_complete": self.cost_complete,
                "invocations": self.invocations, "unknown": self.unknown, "partial": self.partial,
                "conflicts": self.conflicts, "corrupt": self.corrupt, "duplicates": self.duplicates}


def reduce(events: Iterable[Mapping[str, Any]], corrupt: Iterable[Mapping[str, Any]] = ()) -> Totals:
    """Fold events into totals, fail-closed (see the module docstring)."""
    seen_ids: dict[str, str] = {}
    seen_content: set[str] = set()
    dups = 0
    by_inv: dict[str, list[Mapping[str, Any]]] = {}
    conflicts: list[dict[str, Any]] = []
    id_conflicts: list[tuple[str, str, dict[str, Any]]] = []
    for ev in events:
        content = canonical({k: ev.get(k) for k in CONTENT_KEYS})
        if ev["event_id"] in seen_ids:
            dups += 1
            if seen_ids[ev["event_id"]] != content:  # the same id with other content: never silently dropped
                id_conflicts.append((ev["invocation_id"], ev["event_id"], {
                    "invocation_id": ev["invocation_id"],
                    "reason": f"event id {ev['event_id']} was recorded twice with different content; the first is "
                              "kept; append an event of this invocation that supersedes this id to resolve it"}))
            continue
        if content in seen_content:
            dups += 1
            seen_ids.setdefault(ev["event_id"], content)  # so a later, different event under this id is a conflict
            continue
        seen_ids[ev["event_id"]] = content
        seen_content.add(content)
        by_inv.setdefault(ev["invocation_id"], []).append(ev)

    meta: dict[str, dict[str, Any]] = {}
    state: dict[str, tuple[str, dict[str, int] | None, Mapping[str, Any] | None, str | None]] = {}
    superseded_ids = {inv: {e["supersedes"] for e in evs if e.get("supersedes")} for inv, evs in by_inv.items()}
    conflicts += [c for inv, eid, c in id_conflicts if eid not in superseded_ids.get(inv, set())]
    for inv, evs in by_inv.items():
        m: dict[str, Any] = {}
        for key in ("kind", "parent_id", "in_parent_count", "lineage_id", "resume_of"):
            vals = {e.get(key) for e in evs if e.get(key) is not None}
            if len(vals) > 1:
                conflicts.append({"invocation_id": inv, "reason": f"events disagree on {key}: {sorted(map(str, vals))}"})
            m[key] = sorted(vals, key=str)[0] if vals else None
        meta[inv] = m
        superseded = {e["supersedes"] for e in evs if e.get("supersedes")}
        live = [e for e in evs if e["event_id"] not in superseded]
        finals = [e for e in live if e["phase"] == "final"]
        partials = [e for e in live if e["phase"] == "partial"]
        unknowns = [e for e in live if e["phase"] == "unknown"]
        if finals:
            shapes = {canonical([e["usage"], e["usage_scope"], e["usage_span"]]) for e in finals}
            if len(shapes) > 1:
                conflicts.append({"invocation_id": inv, "reason": f"{len(shapes)} different final reports; "
                                  "the largest count per field is used until one supersedes the others"})
                state[inv] = ("final", _max_fields(e["usage"] for e in finals), finals[-1], None)
            else:
                state[inv] = ("final", dict(finals[-1]["usage"]), finals[-1], None)
        elif partials:
            state[inv] = ("partial", _max_fields(e["usage"] for e in partials), partials[-1],
                          partials[-1].get("reason") or "partial report only")
        elif unknowns:
            state[inv] = ("unknown", None, unknowns[-1], unknowns[-1]["reason"])
        else:
            state[inv] = ("unknown", None, None, "started, never closed (killed, crashed or no final response)")

    covered: set[str] = set()
    roots: list[str] = []  # invocations whose descendants are inside some counted report
    # a lineage-span report covers the invocations before it in its lineage's resume_of chain
    lineages: dict[str, list[str]] = {}
    for inv, m in meta.items():
        if m["lineage_id"]:
            lineages.setdefault(m["lineage_id"], []).append(inv)
    for lid, invs in lineages.items():
        spans = [i for i in invs if state[i][2] is not None and state[i][2].get("usage_span") == "lineage"
                 and state[i][1] is not None]
        if not spans:
            continue
        chain = _chain_order(invs, meta)
        if not _is_linear(chain, meta):
            # without resume_of links the runs' order is unknown, so no report can be said to cover another
            conflicts.append({"invocation_id": spans[0], "reason": f"lineage {lid}: a lineage-span report, but the "
                              "order of the lineage's invocations is unknown (no single resume_of chain); "
                              "nothing is treated as covered"})
            continue
        ordered = [i for i in chain if i in spans]
        for a, b in zip(ordered, ordered[1:]):
            if any(state[b][1][k] < state[a][1][k] for k in FIELDS):
                conflicts.append({"invocation_id": b, "reason": f"lineage {lid}: a later cumulative report is "
                                  f"smaller than {a}'s"})
        rep = max(spans, key=lambda i: (total(state[i][1]), chain.index(i)))
        # a cumulative report covers the runs before it, never a later or still-open resume (ledger review F4)
        before = chain[:chain.index(rep)]
        problem = _lineage_bound_problem(before + [rep], state)
        if problem:  # a cumulative report smaller than what it covers would hide usage (g02 N2)
            conflicts.append({"invocation_id": rep, "reason": f"lineage {lid}: {problem}; nothing is treated as "
                              "covered, so the known figure over-counts rather than under-counts (g02 N12)"})
            continue
        covered.update(before)
        if state[rep][2].get("usage_scope") == "self_and_children":
            roots.extend(before + [rep])  # the cumulative count includes those runs' subagents
    # a self_and_children report covers the invocation's descendants
    roots.extend(inv for inv, (_p, usage, ev, _r) in state.items()
                 if inv not in covered and ev is not None and usage is not None
                 and ev.get("usage_scope") == "self_and_children")
    children: dict[str, list[str]] = {}
    for inv, m in meta.items():
        if m["parent_id"] and m["in_parent_count"]:
            children.setdefault(m["parent_id"], []).append(inv)
    for root in roots:
        stack = list(children.get(root, []))
        while stack:
            c = stack.pop()
            if c not in covered:
                covered.add(c)
                stack.extend(children.get(c, []))

    sums = dict.fromkeys(FIELDS, 0)
    cost, cost_complete = 0.0, True
    unknown, partial = [], []
    for inv in by_inv:
        if inv in covered:
            continue
        phase, usage, ev, reason = state[inv]
        if usage is not None:
            for k in FIELDS:
                sums[k] += usage[k]
            if ev is not None and ev.get("cost_usd_estimate") is not None:
                cost += float(ev["cost_usd_estimate"])
            else:
                cost_complete = False
        else:
            cost_complete = False
        if phase == "partial":
            partial.append({"invocation_id": inv, "reason": reason, "lower_bound_tokens": total(usage)})
        elif phase == "unknown":
            unknown.append({"invocation_id": inv, "reason": reason})
    corrupt = [dict(c) for c in corrupt]
    if corrupt:
        cost_complete = False
    return Totals(usage=sums, cost_usd_estimate=cost, cost_complete=cost_complete, invocations=len(by_inv),
                  unknown=unknown, partial=partial, conflicts=conflicts, corrupt=corrupt, duplicates=dups)


def _is_linear(chain: list[str], meta: Mapping[str, Mapping[str, Any]]) -> bool:
    """True when the chain is one acyclic line: each invocation after the first resumes the one before it,
    and the first resumes nothing in the lineage (a cycle would otherwise pass as a line: g02 N1)."""
    if meta[chain[0]].get("resume_of") in set(chain):
        return False
    return all(meta[b].get("resume_of") == a for a, b in zip(chain, chain[1:]))


def _lineage_bound_problem(chain: list[str], state: Mapping[str, tuple]) -> str | None:
    """Walk a lineage up to its representative: each lineage-span report must be at least the last earlier
    lineage-span report plus the per-run reports after it (a lower bound, in the report's scope)."""
    acc = dict.fromkeys(FIELDS, 0)
    for i in chain:
        _phase, usage, ev, _reason = state[i]
        if usage is None or ev is None:
            continue  # no count to bound with (a run that never closed: the report covers it by design)
        if ev.get("usage_span") == "lineage":
            if ev.get("usage_scope") == "self" and any(
                    state[j][2] is not None and state[j][2].get("usage_scope") == "self_and_children"
                    for j in chain[:chain.index(i)]):
                return f"{i}'s report counts only itself (scope self) but covers runs counted with their children"
            short = [k for k in FIELDS if usage[k] < acc[k]]
            if short:
                return (f"{i}'s cumulative report is smaller than the runs before it account for "
                        f"({', '.join(f'{k} {usage[k]} < {acc[k]}' for k in short)})")
            acc = dict(usage)
        else:
            acc = {k: acc[k] + usage[k] for k in FIELDS}
    return None


def _chain_order(invs: list[str], meta: Mapping[str, Mapping[str, Any]]) -> list[str]:
    """Invocations of one lineage, each after the one it resumes (stable otherwise)."""
    rank: dict[str, int] = {}

    def depth(i: str, seen: tuple[str, ...] = ()) -> int:
        if i in rank:
            return rank[i]
        parent = meta[i].get("resume_of")
        d = 0 if not parent or parent not in meta or parent in seen else depth(parent, seen + (i,)) + 1
        rank[i] = d
        return d

    return sorted(invs, key=lambda i: (depth(i), invs.index(i)))


def budget_decision(totals: Totals, budget: int, policy: str = "stop", charge_per_open_item: int = 0) -> dict[str, Any]:
    """Whether the scheduler may start more work. Never says yes on incomplete totals unless the
    operator chose ``policy="charge"`` with an explicit positive ``charge_per_open_item``."""
    used = totals.total_tokens
    if totals.complete:
        ok = used < budget
        return {"may_dispatch": ok, "complete": True, "used_known": used, "charged": used, "budget": budget,
                "reason": "within budget" if ok else "token budget reached"}
    if policy == "charge" and charge_per_open_item > 0:
        charged = used + totals.open_items * charge_per_open_item
        ok = charged < budget
        return {"may_dispatch": ok, "complete": False, "used_known": used, "charged": charged, "budget": budget,
                "reason": f"{totals.open_items} open item(s) charged {charge_per_open_item:,} tokens each"
                          + ("" if ok else "; budget reached")}
    return {"may_dispatch": False, "complete": False, "used_known": used, "charged": None, "budget": budget,
            "reason": f"usage is not known for {totals.open_items} item(s) (unknown {len(totals.unknown)}, "
                      f"partial {len(totals.partial)}, conflicts {len(totals.conflicts)}, corrupt lines "
                      f"{len(totals.corrupt)}); reconcile them (python3 -m orchestrator reconcile) before "
                      "more work is dispatched"}


class UsageLedger:
    """An append-only ``tbs.usage-event/2`` file."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self._lock = threading.Lock()

    def append(self, event: Mapping[str, Any]) -> dict[str, Any]:
        ev = dict(event)
        ev.pop("crc", None)
        problem = validate_event({**ev, "crc": crc_of(ev)})
        if problem:
            raise LedgerError(problem)
        ev["crc"] = crc_of(ev)
        line = (canonical(ev) + "\n").encode("ascii")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._lock:
            fd = os.open(self.path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
            try:
                if fcntl is not None:
                    fcntl.flock(fd, fcntl.LOCK_EX)
                size = os.fstat(fd).st_size
                if size:
                    with open(self.path, "rb") as f:
                        f.seek(size - 1)
                        if f.read(1) != b"\n":
                            os.write(fd, b"\n")  # end a torn line left by a crash
                written = os.write(fd, line)
                if written != len(line):
                    raise OSError(f"short write to {self.path}: {written} of {len(line)} bytes")
                os.fsync(fd)
            finally:
                if fcntl is not None:
                    fcntl.flock(fd, fcntl.LOCK_UN)
                os.close(fd)
        return ev

    def record(self, invocation_id: str, phase: str, **kw: Any) -> dict[str, Any]:
        return self.append(make_event(invocation_id, phase, **kw))

    def read(self) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        """(events, corrupt lines). A missing file is an empty ledger."""
        if not self.path.exists():
            return [], []
        events, corrupt = [], []
        data = self.path.read_bytes()
        for n, raw in enumerate(data.split(b"\n"), 1):
            if not raw.strip():
                continue
            try:
                ev = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                corrupt.append({"line": n, "reason": "not JSON (a torn or damaged line)"})
                continue
            problem = validate_event(ev)
            if problem:
                corrupt.append({"line": n, "reason": problem})
                continue
            events.append(ev)
        return events, corrupt

    def totals(self) -> Totals:
        events, corrupt = self.read()
        return reduce(events, corrupt)

    def invocation_state(self, invocation_id: str) -> str | None:
        """``final``, ``partial`` or ``unknown`` for a known invocation, else None."""
        events, _ = self.read()
        evs = [e for e in events if e["invocation_id"] == invocation_id]
        if not evs:
            return None
        sub = reduce(evs)
        if sub.unknown:
            return "unknown"
        if sub.partial:
            return "partial"
        return "final"


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 2 or args[0] != "totals":
        print(__doc__.strip().splitlines()[-1].strip(), file=sys.stderr)
        return 2
    t = UsageLedger(Path(args[1])).totals()
    print(json.dumps(t.to_dict(), indent=2, sort_keys=True))
    return 0 if t.complete else 1


if __name__ == "__main__":
    sys.exit(main())
