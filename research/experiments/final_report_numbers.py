"""Check the token and cost figures of the final research report against the records.

ADR-0006 §8 asks for a script that checks the token and cost figures of
`reports/FINAL_RESEARCH_REPORT.md`, written and tested before the code freeze (03:30:10Z on
2026-11-05). `summary_numbers.py` holds Cycle 1's sentences only, so this is a new claims list
over the same three records (runner session 56):
- each session's complete count, its cost state, from `orchestrator/token_ledger/cost_state_audit.json`
  (built by `research/experiments/session_usage.py` from the local transcripts);
- each session's ledger row and cycle, from `orchestrator/token_ledger/ledger.jsonl`;
- the experiment calls, from the committed per-call rows (`research/experiments/call_costs.py`).

Only the report's "## Costs" section is read, from that heading to the next "## " heading.

1. **Session rows**, in the table whose header begins `| Cycles | Sessions | Complete count`, such
   as `| 3 | 41 to 54 | 1,000 | 400 | 60.0% | $10.00 |`. The first cell names one cycle or a range
   of cycles ("1 to 3"). The sessions cell must be the ledger's sessions of those cycles: all of
   them for a finished cycle, or the first part of them for the ledger's last cycle, which may
   still be running. Every session in the row needs a cost state whose dollars equal its ledger
   row's. The complete count, the ledger's tokens, the share of the complete count that the
   ledger misses, and the dollars must each equal the recomputed value, written at the precision
   the text uses.
2. **Experiment rows**, in the table whose header begins `| Cycles | Records | Experiments with calls`,
   such as `| 3 | EXP-0033 to EXP-0043 | EXP-0034 and EXP-0042 | 585 | 0 | 1 | 2 | $10.64 |`. The
   records cell is a range of experiment records; both ends must exist. Single-cycle rows must
   follow each other without a gap or an overlap, and a row for a range of cycles must span
   their rows. The experiments cell must name exactly the experiments of the records range that
   have committed calls, as single names or as ranges whose two ends both have calls. The calls,
   errors, input and output tokens and dollars must be their sums.
3. **Sentences:** the total recorded use (the complete count of the named sessions plus the
   calls of the named records, smoke runs excluded) with its share of the 6B soft ceiling; the
   ledger's own count for the same sessions with its share; and the smoke runs. The total and
   the ledger's count must name the same sessions as the widest session row, and the total and
   the smoke runs the same records as the widest experiment row.

Rows for each entry of `REQUIRED` must be in both tables. A later session adds Cycle 4's rows.
A row or sentence that is missing is a problem, and so is a row given twice.

    python3 -m research.experiments.final_report_numbers reports/FINAL_RESEARCH_REPORT.md
    python3 -m research.experiments.final_report_numbers --sessions 3 "1 to 3" --records "EXP-0033 to EXP-0043"
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

from research.experiments import session_usage
from research.experiments.summary_numbers import CEILING, DEC, EXP, NUM, Records, items, number, percent, same

REPO = Path(__file__).resolve().parents[2]
REPORT = REPO / "reports/FINAL_RESEARCH_REPORT.md"
REQUIRED = ("1", "2", "3", "1 to 3")
SESSION_HEADER = "| Cycles | Sessions | Complete count"
EXPERIMENT_HEADER = "| Cycles | Records | Experiments with calls"
SPAN = r"\d+(?: to \d+)?"
MONEY = r"\d[\d,]*(?:\.\d+)?"
NAMES = rf"{EXP}(?: to {EXP})?(?:(?:, | and ){EXP}(?: to {EXP})?)*"

SESSION_ROW = re.compile(rf"\| (?P<cycles>{SPAN}) \| (?P<sessions>{SPAN}) \| (?P<complete>{NUM}) \| "
                         rf"(?P<ledger>{NUM}) \| (?P<pct>{DEC})% \| \$(?P<usd>{MONEY}) \|")
EXPERIMENT_ROW = re.compile(rf"\| (?P<cycles>{SPAN}) \| (?P<first>{EXP}) to (?P<last>{EXP}) \| (?P<names>{NAMES}) \| "
                            rf"(?P<calls>{NUM}) \| (?P<errors>{NUM}) \| (?P<input>{NUM}) \| (?P<output>{NUM}) \| "
                            rf"\$(?P<usd>{MONEY}) \|")
TOTAL = re.compile(rf"\*\*Total recorded use, sessions (?P<first>\d+) to (?P<last>\d+) and the calls of "
                   rf"(?P<efirst>{EXP}) to (?P<elast>{EXP}):\*\* (?P<tokens>{NUM}) tokens \((?P<pct>{DEC})% of "
                   rf"the 6B soft ceiling\) and \$(?P<usd>{MONEY})")
LEDGER = re.compile(rf"The ledger alone holds (?P<tokens>{NUM}) tokens for sessions (?P<first>\d+) to "
                    rf"(?P<last>\d+), (?P<pct>{DEC})% of the ceiling")
SMOKE = re.compile(rf"Smoke runs in (?P<efirst>{EXP}) to (?P<elast>{EXP}) add (?P<calls>{NUM}) calls and "
                   rf"\$(?P<usd>{MONEY})")


# ---- reading the report -------------------------------------------------------------------------

def costs_section(text: str) -> str:
    """From the "## Costs" heading to the next level-2 heading; empty if there is none."""
    m = re.search(r"^## Costs[ \t]*$", text, re.M)
    if not m:
        return ""
    rest = text[m.end():]
    end = re.search(r"^## ", rest, re.M)
    return rest[:end.start()] if end else rest


def table_rows(section: str, header: str) -> list[str]:
    """The body lines of the first table whose header line starts with `header`."""
    lines = section.splitlines()
    for i, line in enumerate(lines):
        if line.startswith(header):
            body = []
            for row in lines[i + 2:]:            # skip the header and the |---| rule
                if not row.startswith("|"):
                    break
                body.append(row.strip())
            return body
    return []


def span(text: str) -> list[int]:
    """'41 to 54' -> [41, ..., 54]; '3' -> [3]."""
    first, _, last = text.partition(" to ")
    return list(range(int(first), int(last or first) + 1))


def money(value: float, text: str) -> bool:
    return same(value, text.replace(",", ""))


# ---- the records -------------------------------------------------------------------------------

def cycles_of(rec: Records) -> dict[int, list[int]]:
    """The ledger's sessions of each cycle."""
    out: dict[int, list[int]] = {}
    for row in rec.rows:
        out.setdefault(int(row["cycle"]), []).append(int(row["session"]))
    return {c: sorted(s) for c, s in sorted(out.items())}


def session_totals(rec: Records, sessions: list[int]) -> tuple[dict[str, Any], list[str]]:
    """Complete count, ledger tokens and dollars of `sessions`, and why any session cannot count."""
    audit = {int(e["session"]): e for e in rec.audit["sessions"]}
    rows = {int(r["session"]): r for r in rec.rows}
    acc: dict[str, Any] = {"complete": 0, "ledger": 0, "usd": 0.0}
    problems = []
    for s in sessions:
        entry, row = audit.get(s), rows.get(s)
        if row is None:
            problems.append(f"session {s} has no ledger row")
            continue
        if entry is None or not entry.get("cost_state"):
            problems.append(f"session {s} has no cost state in the audit")
            continue
        if not entry["cost_matches_ledger"]:
            problems.append(f"session {s}: its cost state's dollars differ from its ledger row's")
        acc["complete"] += entry["cost_state"]["tokens"]
        acc["ledger"] += session_usage.ledger_tokens(row.get("usage") or {})
        acc["usd"] += float(entry["cost_state"]["cost_usd"])
    acc["missing"] = acc["complete"] - acc["ledger"]
    return acc, problems


def with_calls(rec: Records, first: str, last: str, kind: str = "calls") -> list[str]:
    return sorted(n for n, s in rec.experiments.items() if first <= n <= last and s[kind]["calls"])


def call_totals(rec: Records, names: list[str], kind: str = "calls") -> dict[str, Any]:
    acc = {"calls": 0, "errors": 0, "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0}
    for n in names:
        for key in acc:
            acc[key] += rec.experiments[n][kind][key]
    return acc


def named_experiments(rec: Records, text: str) -> tuple[list[str], list[str]]:
    """'EXP-0003 to EXP-0021' or 'EXP-0034 and EXP-0042' -> the experiments with calls it names."""
    out, problems = set(), []
    for item in items(text):
        first, _, last = item.partition(" to ")
        last = last or first
        for end in dict.fromkeys((first, last)):
            if not with_calls(rec, end, end):
                problems.append(f"{end} has no committed calls")
        out.update(with_calls(rec, first, last))
    return sorted(out), problems


# ---- the checks ---------------------------------------------------------------------------------

def check_session_row(m: re.Match, rec: Records, cycles: dict[int, list[int]]) -> list[str]:
    want_cycles = span(m["cycles"])
    missing = [c for c in want_cycles if c not in cycles]
    if missing:
        return [f"the ledger has no cycle {missing[0]}"]
    every = [s for c in want_cycles for s in cycles[c]]
    sessions = span(m["sessions"])
    if max(cycles) in want_cycles:                  # the last cycle may still be running
        ok = sessions == every[:len(sessions)]
        need = f"the first part of sessions {every[0]} to {every[-1]}"
    else:
        ok = sessions == every
        need = f"sessions {every[0]} to {every[-1]}"
    problems = [] if ok else [f"cycles {m['cycles']} are {need}"]
    acc, why = session_totals(rec, sessions)
    problems += why
    if acc["complete"] != number(m["complete"]):
        problems.append(f"the complete count is {acc['complete']:,}")
    if acc["ledger"] != number(m["ledger"]):
        problems.append(f"the ledger holds {acc['ledger']:,}")
    if not acc["complete"] or not same(100 * acc["missing"] / acc["complete"], m["pct"]):
        problems.append(f"the ledger misses {percent(acc['missing'], acc['complete'])}")
    if not money(acc["usd"], m["usd"]):
        problems.append(f"the dollars are {acc['usd']:.6f}")
    return problems


def check_experiment_row(m: re.Match, rec: Records) -> list[str]:
    first, last = m["first"], m["last"]
    problems = [f"{x} is not an experiment record" for x in dict.fromkeys((first, last)) if x not in rec.records]
    names, why = named_experiments(rec, m["names"])
    problems += why
    have = with_calls(rec, first, last)
    if names != have:
        problems.append(f"the records {first} to {last} with calls are {have}")
    acc = call_totals(rec, have)
    for key, group in (("calls", "calls"), ("errors", "errors"), ("input_tokens", "input"),
                       ("output_tokens", "output")):
        if acc[key] != number(m[group]):
            problems.append(f"{key} are {acc[key]:,}")
    if not money(acc["cost_usd"], m["usd"]):
        problems.append(f"the dollars are {acc['cost_usd']:.6f}")
    return problems


def check_record_ranges(rows: dict[str, re.Match], rec: Records) -> list[str]:
    """Single-cycle rows follow each other in the records' order; a range row spans its cycles'."""
    order = rec.records
    singles = sorted((int(k), m) for k, m in rows.items() if " to " not in k)
    problems = []
    for (c1, a), (c2, b) in zip(singles, singles[1:]):
        if c2 != c1 + 1:
            continue
        if a["last"] not in order or b["first"] not in order:
            continue
        if order.index(b["first"]) != order.index(a["last"]) + 1:
            problems.append(f"experiment rows: cycle {c2}'s records do not start right after cycle {c1}'s")
    by_cycle = dict(singles)
    for key, m in rows.items():
        if " to " not in key:
            continue
        lo, hi = span(key)[0], span(key)[-1]
        if lo in by_cycle and hi in by_cycle and (m["first"], m["last"]) != (by_cycle[lo]["first"], by_cycle[hi]["last"]):
            problems.append(f"experiment rows: cycles {key} should span {by_cycle[lo]['first']} to "
                            f"{by_cycle[hi]['last']}")
    return problems


def check_sentences(flat: str, rec: Records, widest_sessions: re.Match | None,
                    widest_records: re.Match | None) -> list[str]:
    problems = []
    m = TOTAL.search(flat)
    if not m:
        problems.append("total: sentence not found")
    else:
        sessions = list(range(int(m["first"]), int(m["last"]) + 1))
        acc, why = session_totals(rec, sessions)
        calls = call_totals(rec, with_calls(rec, m["efirst"], m["elast"]))
        tokens = acc["complete"] + calls["input_tokens"] + calls["output_tokens"]
        problems += [f"total: {p}" for p in why]
        if tokens != number(m["tokens"]):
            problems.append(f"total: the tokens are {tokens:,}")
        if not same(100 * tokens / CEILING, m["pct"]):
            problems.append(f"total: the ceiling share is {percent(tokens, CEILING)}")
        if not money(acc["usd"] + calls["cost_usd"], m["usd"]):
            problems.append(f"total: the dollars are {acc['usd'] + calls['cost_usd']:.6f}")
        if widest_sessions and sessions != span(widest_sessions["sessions"]):
            problems.append(f"total: it should name the widest session row's sessions, {widest_sessions['sessions']}")
        if widest_records and (m["efirst"], m["elast"]) != (widest_records["first"], widest_records["last"]):
            problems.append(f"total: it should name the widest experiment row's records, "
                            f"{widest_records['first']} to {widest_records['last']}")
    m = LEDGER.search(flat)
    if not m:
        problems.append("ledger: sentence not found")
    else:
        acc, why = session_totals(rec, list(range(int(m["first"]), int(m["last"]) + 1)))
        problems += [f"ledger: {p}" for p in why]
        if acc["ledger"] != number(m["tokens"]):
            problems.append(f"ledger: the tokens are {acc['ledger']:,}")
        if not same(100 * acc["ledger"] / CEILING, m["pct"]):
            problems.append(f"ledger: the ceiling share is {percent(acc['ledger'], CEILING)}")
        if widest_sessions and span(f"{m['first']} to {m['last']}") != span(widest_sessions["sessions"]):
            problems.append(f"ledger: it should name the widest session row's sessions, {widest_sessions['sessions']}")
    m = SMOKE.search(flat)
    if not m:
        problems.append("smoke: sentence not found")
    else:
        acc = call_totals(rec, with_calls(rec, m["efirst"], m["elast"], "smoke"), "smoke")
        if acc["calls"] != number(m["calls"]):
            problems.append(f"smoke: the calls are {acc['calls']}")
        if not money(acc["cost_usd"], m["usd"]):
            problems.append(f"smoke: the dollars are {acc['cost_usd']:.6f}")
        if widest_records and (m["efirst"], m["elast"]) != (widest_records["first"], widest_records["last"]):
            problems.append(f"smoke: it should name the widest experiment row's records, "
                            f"{widest_records['first']} to {widest_records['last']}")
    return problems


def _rows(lines: list[str], pattern: re.Pattern, table: str) -> tuple[dict[str, re.Match], list[str]]:
    out: dict[str, re.Match] = {}
    problems = []
    for line in lines:
        m = pattern.fullmatch(line)
        if not m:
            problems.append(f"{table}: a row is not in the checked form: {line!r}")
            continue
        if m["cycles"] in out:
            problems.append(f"{table}: cycles {m['cycles']} have two rows")
        out[m["cycles"]] = m
    problems += [f"{table}: no row for cycles {k}" for k in REQUIRED if k not in out]
    return out, problems


def check_text(text: str, rec: Records) -> tuple[list[str], list[str]]:
    """(claims checked, problems). Empty problems means every figure matches the records."""
    section = costs_section(text)
    if not section:
        return [], ["the report has no '## Costs' section"]
    cycles = cycles_of(rec)
    srows, problems = _rows(table_rows(section, SESSION_HEADER), SESSION_ROW, "session rows")
    erows, more = _rows(table_rows(section, EXPERIMENT_HEADER), EXPERIMENT_ROW, "experiment rows")
    problems += more
    found = []
    for key, m in srows.items():
        found.append(f"sessions {key}")
        problems += [f"session row {key}: {p}" for p in check_session_row(m, rec, cycles)]
    for key, m in erows.items():
        found.append(f"experiments {key}")
        problems += [f"experiment row {key}: {p}" for p in check_experiment_row(m, rec)]
    problems += check_record_ranges(erows, rec)
    widest_s = max(srows.values(), key=lambda m: len(span(m["sessions"])), default=None)
    widest_e = max(erows.values(), key=lambda m: len([x for x in rec.records if m["first"] <= x <= m["last"]]),
                   default=None)
    flat = " ".join(section.split())
    problems += check_sentences(flat, rec, widest_s, widest_e)
    found += [name for name, pat in (("total", TOTAL), ("ledger", LEDGER), ("smoke", SMOKE)) if pat.search(flat)]
    return found, problems


# ---- printing rows for the report ---------------------------------------------------------------

def session_row(rec: Records, cycles_text: str) -> str:
    cycles = cycles_of(rec)
    sessions = [s for c in span(cycles_text) for s in cycles.get(c, [])]
    acc, why = session_totals(rec, sessions)
    if why:
        raise ValueError("; ".join(why) + " (rebuild it first: python3 -m research.experiments.session_usage "
                         "--out orchestrator/token_ledger/cost_state_audit.json)")
    share = 100 * acc["missing"] / acc["complete"]
    return (f"| {cycles_text} | {sessions[0]} to {sessions[-1]} | {acc['complete']:,} | {acc['ledger']:,} | "
            f"{share:.1f}% | ${acc['usd']:.2f} |")


def experiment_row(rec: Records, cycles_text: str, records_text: str) -> str:
    first, _, last = records_text.partition(" to ")
    have = with_calls(rec, first, last or first)
    acc = call_totals(rec, have)
    return (f"| {cycles_text} | {records_text} | {', '.join(have)} | {acc['calls']:,} | {acc['errors']:,} | "
            f"{acc['input_tokens']:,} | {acc['output_tokens']:,} | ${acc['cost_usd']:.2f} |")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("report", type=Path, nargs="?", default=REPORT, help="the report (default: the final report)")
    ap.add_argument("--sessions", nargs="+", metavar="CYCLES", help="print the session rows for these cycles")
    ap.add_argument("--records", nargs="+", metavar="EXP-A to EXP-B",
                    help="print the experiment rows for these record ranges (the cycle cell is left as ?)")
    args = ap.parse_args(argv)
    rec = Records()
    if args.sessions or args.records:
        for c in args.sessions or []:
            print(session_row(rec, c))
        for r in args.records or []:
            print(experiment_row(rec, "?", r))
        return 0
    found, problems = check_text(args.report.read_text(encoding="utf-8"), rec)
    print(f"{len(found)} claims checked: {', '.join(found)}")
    print("consistent" if not problems else "\n".join(problems))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
