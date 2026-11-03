"""Check the token, cost and session figures in a cycle report's summary against the records.

Sessions 14 and 15 each found a hand-copied figure in the Cycle 1 summary that the records did
not support (an experiment-call total and a cost ranking). Session 16 extended the check from 8
sentences to 22. Session 17 added the Status paragraph's two sentences and the summary's statement
of how many sentences are checked, 25 in all. This module recomputes each figure:
- ledger figures from `orchestrator/token_ledger/ledger.jsonl`;
- complete session counts, and the per-session facts behind the ledger's gap (exact sessions,
  subagents, earlier results), from `orchestrator/token_ledger/cost_state_audit.json`
  (`research/experiments/session_usage.py`);
- experiment calls from the committed per-call rows (`research/experiments/call_costs.py`).
  Every experiment among the cycle's records ("22 experiment records (EXP-0001 to EXP-0022)")
  that has calls or smoke runs must lie inside the stated call range. Later cycles' experiments
  fall outside the records range, so they do not affect this cycle's summary.

Every claim names its sessions ("sessions 1 to 14") or experiments ("from EXP-0003 to
EXP-0021"), so it stays checkable after later sessions add ledger rows or experiments. Only the
report's Status paragraph (from "**Status:" to the first blank line, if it comes before the
summary) and the summary section (from "## Cycle N summary" to the next "## " heading) are read,
with whitespace collapsed so that a sentence may wrap. A figure must equal the recomputed value
written at the precision the text uses. A claim whose sentence is missing is reported as not found.

The sentences that say how far the summary goes must agree: each names the same last session N
("sessions 1 to 14", "In all 14 sessions", "through session 14", the Status paragraph's "final
through session 14"), or N + 1 as the session that wrote it ("Session 15's row is added when it
ends", "Session 15 rebuilt it with session 14's row", "(session 15)" after the test count). A
partly updated summary fails that check. Four of those sentences, the gate record, the
usage-limit bullet and the Status paragraph's two, rest on the git-ignored runner log or only on
the other sentences, so only their session numbers are checked. The test count is not
checked: no committed record holds it, and the live count changes with later cycles' tests. The
number of checked sentences that the summary states is checked against `CLAIMS`.

    python3 -m research.experiments.summary_numbers reports/CYCLE_01.md
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Callable

from research.experiments import call_costs, session_usage

REPO = Path(__file__).resolve().parents[2]
LEDGER = REPO / "orchestrator/token_ledger/ledger.jsonl"
AUDIT = REPO / "orchestrator/token_ledger/cost_state_audit.json"
CEILING = 6_000_000_000
NUM = r"[\d,]+"
DEC = r"\d+(?:\.\d+)?"
EXP = r"EXP-\d{4}"
SESSIONS = r"\d+(?: to \d+)?(?:(?:, | and )\d+(?: to \d+)?)*"  # "1 and 9 to 14", "2, 4 and 5"
INTS = r"\d+(?:(?:, | and )\d+)*"  # "3, 1 and 6"
TAILS = r"\d+ of \d+(?:(?:, | and )\d+ of \d+)*"  # "9 of 39, 27 of 110 and 20 of 111"


def summary_section(text: str) -> str:
    """The Status paragraph before the summary, if any, and the summary section, with whitespace
    collapsed; empty if there is no summary section."""
    m = re.search(r"^## Cycle \d+ summary[ \t]*$", text, re.M)
    if not m:
        return ""
    rest = text[m.end():]
    end = re.search(r"^## ", rest, re.M)
    status = re.search(r"^\*\*Status:[^\n]*(?:\n[^\n]+)*", text[:m.start()], re.M)
    return " ".join(((status.group(0) if status else "") + "\n" + (rest[:end.start()] if end else rest)).split())


def number(text: str) -> int:
    return int(text.replace(",", ""))


def same(value: float, text: str) -> bool:
    """True if `value`, written with as many decimals as `text` has, is `text`."""
    places = len(text.split(".", 1)[1]) if "." in text else 0
    return f"{value:.{places}f}" == text


def percent(part: float, whole: float) -> str:
    """For problem messages: the share to three decimals, to be rounded to the text's precision."""
    return f"{100 * part / whole:.3f}%" if whole else "undefined (no tokens)"


def items(text: str) -> list[str]:
    return re.split(r", | and ", text)


def session_list(text: str) -> list[int]:
    """'1 and 9 to 14' -> [1, 9, 10, 11, 12, 13, 14]; '2, 4 and 5' -> [2, 4, 5]."""
    out: list[int] = []
    for item in items(text):
        first, _, last = item.partition(" to ")
        out.extend(range(int(first), int(last or first) + 1))
    return out


def ints(text: str) -> list[int]:
    return [int(x) for x in items(text)]


def tails(text: str) -> list[tuple[int, int]]:
    """'9 of 39 and 27 of 110' -> [(9, 39), (27, 110)]."""
    return [(int(a), int(b)) for a, b in (item.split(" of ") for item in items(text))]


def listing(parts: list[str]) -> str:
    """['2', '4', '5'] -> '2, 4 and 5', the form the summary uses."""
    if not parts:
        return "none"
    return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]


def say(sessions: list[int]) -> str:
    """[1, 9, 10, 11] -> '1 and 9 to 11'; [2, 4, 5] -> '2, 4 and 5'. Inverse of `session_list`."""
    runs: list[list[int]] = []
    for s in sessions:
        if runs and s == runs[-1][-1] + 1:
            runs[-1].append(s)
        else:
            runs.append([s])
    parts: list[str] = []
    for run in runs:
        parts.extend([f"{run[0]} to {run[-1]}"] if len(run) > 2 else [str(s) for s in run])
    return listing(parts)


def exact(entry: dict[str, Any]) -> bool:
    """One result, no subagents, and the ledger row holds the whole cost state."""
    return (bool(entry.get("cost_state")) and entry["missing_from_ledger_tokens"] == 0
            and not entry.get("result_index") and not entry["transcripts"]["subagent_files"])


def per_experiment(root: Path = call_costs.ROOT) -> dict[str, dict[str, dict[str, Any]]]:
    """call_costs' tally, kept per experiment for both calls and smoke runs."""
    out: dict[str, dict[str, dict[str, Any]]] = {}
    for path in sorted(root.glob("EXP-*/**/*.json")):
        rel = path.relative_to(root).as_posix()
        rule = call_costs.rule_for(rel)
        if rule is None or rule[1] == call_costs.EXCLUDED:
            continue
        rows = call_costs.rows_of(json.loads(path.read_text(encoding="utf-8")), rule[2])
        slot = out.setdefault(rel.split("/")[0], {"calls": call_costs.blank(), "smoke": call_costs.blank()})
        call_costs.add(slot["smoke" if rule[1] == call_costs.SMOKE else "calls"], rows)
    return out


def experiment_records(root: Path = call_costs.ROOT) -> list[str]:
    """Experiments with a markdown record: 'EXP-0001' for EXP-0001-elicitor-rules.md."""
    return sorted({p.name[:8] for p in root.glob("EXP-[0-9][0-9][0-9][0-9]-*.md")})


class Records:
    def __init__(self, ledger: Path = LEDGER, audit: Path = AUDIT, experiments: Path = call_costs.ROOT):
        self.rows = [json.loads(x) for x in ledger.read_text(encoding="utf-8").splitlines() if x.strip()]
        self.audit = json.loads(audit.read_text(encoding="utf-8"))
        self.experiments = per_experiment(experiments)
        self.records = experiment_records(experiments)

    def ledger(self, n: int) -> dict[str, Any]:
        rows = [r for r in self.rows if int(r["session"]) <= n]
        usage = [r.get("usage") or {} for r in rows]
        return {"sessions": sorted(int(r["session"]) for r in rows),
                "tokens": sum(session_usage.ledger_tokens(u) for u in usage),
                "cache_read": sum(int(u.get("cache_read_input_tokens") or 0) for u in usage),
                "cost_usd": sum(float(r.get("cost_usd") or 0.0) for r in rows)}

    def entries(self, n: int) -> list[dict[str, Any]]:
        """The audit record's sessions 1 to n."""
        return [e for e in self.audit["sessions"] if int(e["session"]) <= n]

    def cost_state(self, n: int) -> dict[str, Any]:
        return session_usage.totals(self.entries(n))

    def calls(self, first: str, last: str, kind: str = "calls") -> tuple[dict[str, Any], list[str]]:
        """Summed `kind` rows of experiments first..last, and the experiments that have any."""
        acc, names = call_costs.blank(), []
        for name, slots in sorted(self.experiments.items()):
            if first <= name <= last and slots[kind]["calls"]:
                names.append(name)
                for key in acc:
                    acc[key] += slots[kind][key]
        return acc, names


def named(ctx: dict[str, Any], claim: str, last: int) -> None:
    """Record the last session a sentence covers, for the agreement check in `check_text`."""
    ctx.setdefault("last_session", {})[claim] = last


def _ledger(m: re.Match, rec: Records, ctx: dict[str, Any]) -> list[str]:
    n = int(m["n"])
    named(ctx, "ledger", n)
    led = rec.ledger(n)
    problems = [] if led["sessions"] == list(range(1, n + 1)) else [f"the ledger has sessions {led['sessions']}"]
    if led["tokens"] != number(m["tokens"]):
        problems.append(f"tokens are {led['tokens']:,}")
    if not same(led["cost_usd"], m["usd"]):
        problems.append(f"dollars are {led['cost_usd']:.6f}")
    if not led["tokens"] or not same(100 * led["cache_read"] / led["tokens"], m["cache"]):
        problems.append(f"the cache-read share is {percent(led['cache_read'], led['tokens'])}")
    ctx["ledger_n"] = n
    return problems


def _complete(m: re.Match, rec: Records, ctx: dict[str, Any]) -> list[str]:
    n = int(m["n"])
    named(ctx, "complete_count", n)
    t = rec.cost_state(n)
    problems = []
    if not t["sessions"] == t["with_cost_state"] == t["sessions_cost_matches_ledger"] == n:
        problems.append(f"{t['sessions_cost_matches_ledger']} of {t['sessions']} sessions match, not {n}")
    if t["cost_state_tokens"] != number(m["tokens"]):
        problems.append(f"cost-state tokens are {t['cost_state_tokens']:,}")
    if t["missing_from_ledger_tokens"] != number(m["missing"]):
        problems.append(f"missing tokens are {t['missing_from_ledger_tokens']:,}")
    problems += _share(t, m["pct"])
    ctx["cost_state_n"] = n
    return problems


def _ceiling(m: re.Match, rec: Records, ctx: dict[str, Any]) -> list[str]:
    if "ledger_n" not in ctx or "cost_state_n" not in ctx:
        return ["needs the ledger and complete-count sentences"]
    problems = []
    complete, ledger = rec.cost_state(ctx["cost_state_n"])["cost_state_tokens"], rec.ledger(ctx["ledger_n"])["tokens"]
    if not same(100 * complete / CEILING, m["complete"]):
        problems.append(f"the complete count's share is {percent(complete, CEILING)}")
    if not same(100 * ledger / CEILING, m["ledger"]):
        problems.append(f"the ledger's share is {percent(ledger, CEILING)}")
    return problems


def _calls(m: re.Match, rec: Records, ctx: dict[str, Any]) -> list[str]:
    acc, names = rec.calls(m["first"], m["last"])
    problems = [] if names and (names[0], names[-1]) == (m["first"], m["last"]) else [
        f"experiments with calls in that range are {names[:1]} to {names[-1:]}"]
    for key, group in (("calls", "calls"), ("errors", "errors"), ("input_tokens", "input"), ("output_tokens", "output")):
        if acc[key] != number(m[group]):
            problems.append(f"{key} are {acc[key]:,}")
    if not same(acc["cost_usd"], m["usd"]):
        problems.append(f"dollars are {acc['cost_usd']:.6f}")
    ctx["range"], ctx["calls"] = (m["first"], m["last"]), acc
    return problems


def _largest(m: re.Match, rec: Records, ctx: dict[str, Any]) -> list[str]:
    if "range" not in ctx:
        return ["needs the experiment-call sentence"]
    first, last = ctx["range"]
    costs = {n: s["calls"]["cost_usd"] for n, s in rec.experiments.items() if first <= n <= last and s["calls"]["calls"]}
    top = sorted(costs, key=lambda n: -costs[n])[:3]
    said = [(m[f"e{i}"], m[f"u{i}"]) for i in (1, 2, 3)]
    if [n for n, _ in said] != top:
        return [f"the three largest are {top}"]
    return [f"{n} costs {costs[n]:.6f}" for n, usd in said if not same(costs[n], usd)]


def _smoke(m: re.Match, rec: Records, ctx: dict[str, Any]) -> list[str]:
    if "range" not in ctx:
        return ["needs the experiment-call sentence"]
    acc, _ = rec.calls(*ctx["range"], kind="smoke")
    problems = [] if acc["calls"] == number(m["calls"]) else [f"smoke calls are {acc['calls']}"]
    return problems + ([] if same(acc["cost_usd"], m["usd"]) else [f"smoke dollars are {acc['cost_usd']:.6f}"])


def _total(m: re.Match, rec: Records, ctx: dict[str, Any]) -> list[str]:
    if "calls" not in ctx:
        return ["needs the experiment-call sentence"]
    n, acc = int(m["n"]), ctx["calls"]
    named(ctx, "total_recorded_use", n)
    t = rec.cost_state(n)
    problems = [] if t["sessions"] == t["with_cost_state"] == n else [f"the audit has {t['with_cost_state']} of {n} sessions"]
    tokens = t["cost_state_tokens"] + acc["input_tokens"] + acc["output_tokens"]
    if tokens != number(m["tokens"]):
        problems.append(f"tokens are {tokens:,}")
    if not same(100 * tokens / CEILING, m["pct"]):
        problems.append(f"the ceiling share is {percent(tokens, CEILING)}")
    if not same(t["cost_state_cost_usd"] + acc["cost_usd"], m["usd"]):
        problems.append(f"dollars are {t['cost_state_cost_usd'] + acc['cost_usd']:.6f}")
    return problems


def _gap(m: re.Match, rec: Records, ctx: dict[str, Any]) -> list[str]:
    n = int(m["n"])
    named(ctx, "ledger_gap", n)
    ctx["gap_n"] = n
    t = rec.cost_state(n)
    problems = [] if t["sessions"] == t["with_cost_state"] == n else [f"the audit has {t['with_cost_state']} of {n} sessions"]
    if t["missing_from_ledger_tokens"] != number(m["missing"]):
        problems.append(f"missing tokens are {t['missing_from_ledger_tokens']:,}")
    return problems + _share(t, m["pct"])


def _ledger_has(rec: Records, n: int) -> list[str]:
    have = rec.ledger(n)["sessions"]
    return [] if have == list(range(1, n + 1)) else [f"the ledger has sessions {say(have)}, not 1 to {n}"]


def _audit_has(rec: Records, n: int) -> list[str]:
    t = rec.cost_state(n)
    return [] if t["sessions"] == t["with_cost_state"] == n else [f"the audit has {t['with_cost_state']} of {n} sessions"]


def _share(t: dict[str, Any], pct: str) -> list[str]:
    """The ledger's gap as a share of the complete count, written at the text's precision."""
    missing, tokens = t["missing_from_ledger_tokens"], t["cost_state_tokens"]
    return [] if tokens and same(100 * missing / tokens, pct) else [f"the missing share is {percent(missing, tokens)}"]


def _next_row(m: re.Match, rec: Records, ctx: dict[str, Any]) -> list[str]:
    n = int(m["next"]) - 1
    named(ctx, "ledger_next", n)
    return _ledger_has(rec, n)


def _rebuilt(m: re.Match, rec: Records, ctx: dict[str, Any]) -> list[str]:
    n = int(m["n"])
    named(ctx, "audit_rebuilt", n)
    named(ctx, "audit_rebuilt_by", int(m["by"]) - 1)
    return _audit_has(rec, n)


def _complete_before(m: re.Match, rec: Records, ctx: dict[str, Any]) -> list[str]:
    n = int(m["n"])
    t = rec.cost_state(n)
    problems = _audit_has(rec, n) + _share(t, m["pct"])
    if t["cost_state_tokens"] != number(m["tokens"]):
        problems.append(f"cost-state tokens are {t['cost_state_tokens']:,}")
    return problems


def _transcripts(m: re.Match, rec: Records, ctx: dict[str, Any]) -> list[str]:
    if "cost_state_n" not in ctx:
        return ["needs the complete-count sentence"]
    t = rec.cost_state(ctx["cost_state_n"])
    ok = t["sessions_transcripts_match_cost_state"] == t["sessions"]
    return [] if ok else [f"{t['sessions_transcripts_match_cost_state']} of {t['sessions']} sessions match"]


def _exact_sessions(m: re.Match, rec: Records, ctx: dict[str, Any]) -> list[str]:
    if "cost_state_n" not in ctx:
        return ["needs the complete-count sentence"]
    have = [e["session"] for e in rec.entries(ctx["cost_state_n"]) if exact(e)]
    return [] if session_list(m["sessions"]) == have else [f"the exact sessions are {say(have)}"]


def _subagents(m: re.Match, rec: Records, ctx: dict[str, Any]) -> list[str]:
    if "cost_state_n" not in ctx:
        return ["needs the complete-count sentence"]
    n = ctx["cost_state_n"]
    tokens = rec.cost_state(n)["subagent_tokens"]
    problems = [] if tokens == number(m["tokens"]) else [f"subagent tokens are {tokens:,}"]
    have = [e["session"] for e in rec.entries(n) if (e.get("transcripts") or {}).get("subagent_files")]
    if session_list(m["sessions"]) != have:
        problems.append(f"the sessions with subagents are {say(have)}")
    return problems


def _earlier(m: re.Match, rec: Records, ctx: dict[str, Any]) -> list[str]:
    if "cost_state_n" not in ctx:
        return ["needs the complete-count sentence"]
    n = ctx["cost_state_n"]
    multi = [e for e in rec.entries(n) if (e.get("result_index") or 0) > 0]
    problems = []
    if session_list(m["sessions"]) != [e["session"] for e in multi]:
        problems.append(f"the sessions with more than one result are {say([e['session'] for e in multi])}")
    if ints(m["indexes"]) != [e["result_index"] for e in multi]:
        problems.append(f"their result_index values are {listing([str(e['result_index']) for e in multi])}")
    have = [((e.get("transcripts") or {}).get("ledger_equals_last_messages"),
             (e.get("transcripts") or {}).get("main_messages")) for e in multi]
    if tails(m["tails"]) != have:
        problems.append(f"their ledger rows are the last {listing([f'{a} of {b}' for a, b in have])} messages")
    earlier = rec.cost_state(n)["earlier_segment_tokens"]
    if earlier != number(m["tokens"]):
        problems.append(f"earlier-segment tokens are {earlier:,}")
    return problems


def _gap_causes(m: re.Match, rec: Records, ctx: dict[str, Any]) -> list[str]:
    if "gap_n" not in ctx:
        return ["needs the gap sentence"]
    have = [e["session"] for e in rec.entries(ctx["gap_n"]) if (e.get("result_index") or 0) > 0]
    return [] if session_list(m["sessions"]) == have else [f"the sessions with more than one result are {say(have)}"]


def _gap_since(m: re.Match, rec: Records, ctx: dict[str, Any]) -> list[str]:
    """'(18% through session 13; sessions 9 to 14 are exact)': the exact sessions after the last gap."""
    if "gap_n" not in ctx:
        return ["needs the gap sentence"]
    n = int(m["n"])
    problems = _audit_has(rec, n) + _share(rec.cost_state(n), m["pct"])
    entries = rec.entries(ctx["gap_n"])
    last_gap = max((e["session"] for e in entries if not exact(e)), default=0)
    since = [e["session"] for e in entries if exact(e) and e["session"] > last_gap]
    if session_list(m["sessions"]) != since:
        problems.append(f"the exact sessions after the last one with a gap are {say(since)}")
    return problems


def _covers(m: re.Match, rec: Records, ctx: dict[str, Any]) -> list[str]:
    """Owner item 7: the result's dollars equal the cost state in all n sessions, gaps included."""
    n = int(m["n"])
    named(ctx, "total_cost_covers", n)
    t = rec.cost_state(n)
    problems = [] if t["sessions"] == t["with_cost_state"] == t["sessions_cost_matches_ledger"] == n else [
        f"{t['sessions_cost_matches_ledger']} of {t['sessions']} sessions match, not {n}"]
    gaps = [e["session"] for e in rec.entries(n) if e.get("cost_state") and e["missing_from_ledger_tokens"] > 0]
    if session_list(m["sessions"]) != gaps:
        problems.append(f"the sessions with a gap are {say(gaps)}")
    return problems


def _option_b(m: re.Match, rec: Records, ctx: dict[str, Any]) -> list[str]:
    """Owner item 7: in k of n sessions the dollars match and the tokens equal the transcripts' sums."""
    n = int(m["n"])
    named(ctx, "option_b", n)
    entries = rec.entries(n)
    both = sum(1 for e in entries if e.get("cost_state") and e["cost_matches_ledger"] and e["transcripts_match_cost_state"])
    problems = _audit_has(rec, n)
    if both != int(m["k"]):
        problems.append(f"both hold in {both} sessions")
    return problems


def _gate_record(m: re.Match, rec: Records, ctx: dict[str, Any]) -> list[str]:
    """The deliverables row. The gate record itself is in the git-ignored runner log; only the
    session numbers are checked: the tests were run by the session after the last one named."""
    n = int(m["n"])
    named(ctx, "gate_record", n)
    named(ctx, "tests_run_by", int(m["by"]) - 1)
    return _ledger_has(rec, n)


def _usage_limit(m: re.Match, rec: Records, ctx: dict[str, Any]) -> list[str]:
    """The runner log is git-ignored, so only the session number is checked."""
    n = int(m["n"])
    named(ctx, "usage_limit", n)
    return _ledger_has(rec, n)


def _records(m: re.Match, rec: Records, ctx: dict[str, Any]) -> list[str]:
    """'22 experiment records (EXP-0001 to EXP-0022)' are the cycle's experiments. Every one of them
    with calls or smoke runs must lie inside the experiment-call sentence's range, or the total
    recorded use would leave it out. Later cycles' experiments are outside this range and ignored."""
    if "range" not in ctx:
        return ["needs the experiment-call sentence"]
    first, last = m["first"], m["last"]
    ids = [x for x in rec.records if first <= x <= last]
    problems = [] if ids and (ids[0], ids[-1]) == (first, last) else [
        f"the records in that range run from {ids[:1]} to {ids[-1:]}"]
    if len(ids) != number(m["count"]):
        problems.append(f"there are {len(ids)} records in that range")
    lo, hi = ctx["range"]
    outside = sorted(n for n, s in rec.experiments.items() if first <= n <= last and not lo <= n <= hi
                     and (s["calls"]["calls"] or s["smoke"]["calls"]))
    if outside:
        problems.append(f"experiments with calls outside {lo} to {hi}: {outside}")
    return problems


def _status(m: re.Match, rec: Records, ctx: dict[str, Any]) -> list[str]:
    """The Status paragraph's 'final through session N'. It rests on the other sentences, so only
    the session number is checked."""
    n = int(m["n"])
    named(ctx, "status", n)
    return _ledger_has(rec, n)


def _status_by(m: re.Match, rec: Records, ctx: dict[str, Any]) -> list[str]:
    """'Session N+1 did the same through session N and marked it final.'"""
    n = int(m["n"])
    named(ctx, "status_through", n)
    named(ctx, "status_by", int(m["by"]) - 1)
    return _ledger_has(rec, n)


def _claim_count(m: re.Match, rec: Records, ctx: dict[str, Any]) -> list[str]:
    """The summary's own statement of how many sentences this module checks."""
    return [] if int(m["k"]) == len(CLAIMS) else [f"this module checks {len(CLAIMS)} sentences"]


Check = Callable[[re.Match, Records, dict[str, Any]], list[str]]

# (name, sentence pattern, check). Checks run in this order; later ones use earlier ones' context.
CLAIMS: tuple[tuple[str, str, Check], ...] = (
    ("ledger", rf"sessions 1 to (?P<n>\d+) used (?P<tokens>{NUM}) tokens and \$(?P<usd>{DEC}), and "
               rf"(?P<cache>{DEC})% of the tokens were cache reads", _ledger),
    ("complete_count", rf"In all (?P<n>\d+) sessions the cost state's dollars equal the ledger's\. (?:- )?"
                       rf"Its tokens total \*\*(?P<tokens>{NUM})\*\*, so the ledger misses (?P<missing>{NUM}) "
                       rf"\((?P<pct>{DEC})%", _complete),
    ("ceiling_share", rf"The complete count is (?P<complete>{DEC})% of the 6B soft ceiling, where the ledger "
                      rf"alone says (?P<ledger>{DEC})%", _ceiling),
    ("experiment_calls", rf"The total is \*\*(?P<calls>{NUM}) calls with (?P<errors>{NUM}) errors, (?P<input>{NUM}) "
                         rf"input tokens \(cache included\) and (?P<output>{NUM}) output tokens, \$(?P<usd>{DEC})\*\*, "
                         rf"from (?P<first>{EXP}) to (?P<last>{EXP})", _calls),
    ("largest_experiments", rf"The largest are (?P<e1>{EXP}) \(\$(?P<u1>{DEC})\), (?P<e2>{EXP}) \(\$(?P<u2>{DEC})\) "
                            rf"and (?P<e3>{EXP}) \(\$(?P<u3>{DEC})\)", _largest),
    ("smoke_runs", rf"Smoke runs add (?P<calls>{NUM}) calls and \$(?P<usd>{DEC})", _smoke),
    ("total_recorded_use", rf"Total recorded use through session (?P<n>\d+):\*\* (?P<tokens>{NUM}) tokens "
                           rf"\((?P<pct>{DEC})% of the ceiling\) and \$(?P<usd>{DEC})", _total),
    ("ledger_gap", rf"That is (?P<missing>{NUM}) tokens, (?P<pct>{DEC})% of the sessions' true count through "
                   rf"session (?P<n>\d+)", _gap),
    # Added by session 16: the rest of the audit's figures, and the sentences that name the last session.
    ("ledger_next", r"Session (?P<next>\d+)'s row is added when it ends", _next_row),
    ("audit_rebuilt", r"Session (?P<by>\d+) rebuilt it with session (?P<n>\d+)'s row", _rebuilt),
    ("complete_before", rf"through session (?P<n>\d+) it was (?P<pct>{DEC})% of (?P<tokens>{NUM})", _complete_before),
    ("transcripts_sum", r"In every session that total equals the session's main transcript plus its subagent "
                        r"transcripts", _transcripts),
    ("exact_sessions", rf"Sessions (?P<sessions>{SESSIONS}) are exact: one result each and no subagents",
     _exact_sessions),
    ("subagents", rf"\*\*Subagents\*\* are never in the ledger's `usage`: (?P<tokens>{NUM}) tokens, in sessions "
                  rf"(?P<sessions>{SESSIONS})\.", _subagents),
    ("earlier_results", rf"\*\*Sessions (?P<sessions>{SESSIONS}) emitted more than one result\*\* \(`result_index` "
                        rf"(?P<indexes>{INTS})\), and `parse_output` keeps the last\. Their ledger rows equal exactly "
                        rf"the last (?P<tails>{TAILS}) messages, so (?P<tokens>{NUM}) tokens of their earlier "
                        rf"segments are missing", _earlier),
    ("gap_causes", rf"It leaves out subagents and, in sessions (?P<sessions>{SESSIONS}), every segment before the "
                   rf"last result", _gap_causes),
    ("gap_since", rf"\((?P<pct>{DEC})% through session (?P<n>\d+); sessions (?P<sessions>{SESSIONS}) are exact\)",
     _gap_since),
    ("total_cost_covers", rf"it equals the cost state in all (?P<n>\d+) sessions, including sessions "
                          rf"(?P<sessions>{SESSIONS})\.", _covers),
    ("option_b", r"In (?P<k>\d+) of (?P<n>\d+) sessions its dollars equal the ledger's and its tokens equal the "
                 r"transcripts' message sums", _option_b),
    ("gate_record", r"tests pass and all 5 gates pass \(session (?P<by>\d+)\)\. Every runner session, 1 to "
                    r"(?P<n>\d+), passed every gate", _gate_record),
    ("usage_limit", r"has not met a real limit message \(none occurred in sessions 1 to (?P<n>\d+)\)", _usage_limit),
    ("experiment_records", rf"(?P<count>\d+) experiment records \((?P<first>{EXP}) to (?P<last>{EXP})\)", _records),
    # Added by session 17: the Status paragraph says how far the final summary goes.
    ("status", r"\*\*Status: the summary is final through session (?P<n>\d+);", _status),
    ("status_by", r"Session (?P<by>\d+) did the same through session (?P<n>\d+) and marked it final\.",
     _status_by),
    ("claim_count", r"`research/experiments/summary_numbers\.py` checks (?P<k>\d+) sentences", _claim_count),
)


def check_text(text: str, records: Records) -> tuple[list[str], list[str]]:
    """(claims found, problems). A claim that is not found is a problem too, and so is a summary
    whose sentences disagree on the last session they cover."""
    summary = summary_section(text)
    found, problems, ctx = [], [], {}
    for name, pattern, fn in CLAIMS:
        m = re.search(pattern, summary)
        if not m:
            problems.append(f"{name}: sentence not found")
            continue
        found.append(name)
        problems.extend(f"{name}: {p} (text: {m.group(0)!r})" for p in fn(m, records, ctx))
    last = ctx.get("last_session", {})
    if len(set(last.values())) > 1:
        problems.append("last_session: the sentences cover different last sessions: "
                        + ", ".join(f"{claim} {n}" for claim, n in last.items()))
    return found, problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("report", type=Path, help="a cycle report, e.g. reports/CYCLE_01.md")
    args = ap.parse_args(argv)
    found, problems = check_text(args.report.read_text(encoding="utf-8"), Records())
    print(f"{len(found)} of {len(CLAIMS)} claims found: {', '.join(found)}")
    print("consistent" if not problems else "\n".join(problems))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
