"""Check the token and cost figures in a cycle report's summary against the committed records.

Sessions 14 and 15 each found a hand-copied figure in the Cycle 1 summary that the records did
not support (an experiment-call total and a cost ranking). This module recomputes each figure:
- ledger figures from `orchestrator/token_ledger/ledger.jsonl`;
- complete session counts from `orchestrator/token_ledger/cost_state_audit.json`
  (`research/experiments/session_usage.py`);
- experiment calls from the committed per-call rows (`research/experiments/call_costs.py`).

Every claim names its sessions ("sessions 1 to 14") or experiments ("from EXP-0003 to
EXP-0021"), so it stays checkable after later sessions add ledger rows or experiments. Only the
summary section is read (from "## Cycle N summary" to the next "## " heading), with whitespace
collapsed so that a sentence may wrap. A figure must equal the recomputed value written at the
precision the text uses. A claim whose sentence is missing is reported as not found.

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


def summary_section(text: str) -> str:
    """The summary section with whitespace collapsed; empty if there is none."""
    m = re.search(r"^## Cycle \d+ summary[ \t]*$", text, re.M)
    if not m:
        return ""
    rest = text[m.end():]
    end = re.search(r"^## ", rest, re.M)
    return " ".join((rest[:end.start()] if end else rest).split())


def number(text: str) -> int:
    return int(text.replace(",", ""))


def same(value: float, text: str) -> bool:
    """True if `value`, written with as many decimals as `text` has, is `text`."""
    places = len(text.split(".", 1)[1]) if "." in text else 0
    return f"{value:.{places}f}" == text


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


class Records:
    def __init__(self, ledger: Path = LEDGER, audit: Path = AUDIT, experiments: Path = call_costs.ROOT):
        self.rows = [json.loads(x) for x in ledger.read_text(encoding="utf-8").splitlines() if x.strip()]
        self.audit = json.loads(audit.read_text(encoding="utf-8"))
        self.experiments = per_experiment(experiments)

    def ledger(self, n: int) -> dict[str, Any]:
        rows = [r for r in self.rows if int(r["session"]) <= n]
        usage = [r.get("usage") or {} for r in rows]
        return {"sessions": sorted(int(r["session"]) for r in rows),
                "tokens": sum(session_usage.ledger_tokens(u) for u in usage),
                "cache_read": sum(int(u.get("cache_read_input_tokens") or 0) for u in usage),
                "cost_usd": sum(float(r.get("cost_usd") or 0.0) for r in rows)}

    def cost_state(self, n: int) -> dict[str, Any]:
        return session_usage.totals([e for e in self.audit["sessions"] if int(e["session"]) <= n])

    def calls(self, first: str, last: str, kind: str = "calls") -> tuple[dict[str, Any], list[str]]:
        """Summed `kind` rows of experiments first..last, and the experiments that have any."""
        acc, names = call_costs.blank(), []
        for name, slots in sorted(self.experiments.items()):
            if first <= name <= last and slots[kind]["calls"]:
                names.append(name)
                for key in acc:
                    acc[key] += slots[kind][key]
        return acc, names


def _ledger(m: re.Match, rec: Records, ctx: dict[str, Any]) -> list[str]:
    n = int(m["n"])
    led = rec.ledger(n)
    problems = [] if led["sessions"] == list(range(1, n + 1)) else [f"the ledger has sessions {led['sessions']}"]
    if led["tokens"] != number(m["tokens"]):
        problems.append(f"tokens are {led['tokens']:,}")
    if not same(led["cost_usd"], m["usd"]):
        problems.append(f"dollars are {led['cost_usd']:.6f}")
    if not led["tokens"] or not same(100 * led["cache_read"] / led["tokens"], m["cache"]):
        problems.append("the cache-read share differs")
    ctx["ledger_n"] = n
    return problems


def _complete(m: re.Match, rec: Records, ctx: dict[str, Any]) -> list[str]:
    n = int(m["n"])
    t = rec.cost_state(n)
    problems = []
    if not t["sessions"] == t["with_cost_state"] == t["sessions_cost_matches_ledger"] == n:
        problems.append(f"{t['sessions_cost_matches_ledger']} of {t['sessions']} sessions match, not {n}")
    if t["cost_state_tokens"] != number(m["tokens"]):
        problems.append(f"cost-state tokens are {t['cost_state_tokens']:,}")
    if t["missing_from_ledger_tokens"] != number(m["missing"]):
        problems.append(f"missing tokens are {t['missing_from_ledger_tokens']:,}")
    if not t["cost_state_tokens"] or not same(100 * t["missing_from_ledger_tokens"] / t["cost_state_tokens"], m["pct"]):
        problems.append("the missing share differs")
    ctx["cost_state_n"] = n
    return problems


def _ceiling(m: re.Match, rec: Records, ctx: dict[str, Any]) -> list[str]:
    if "ledger_n" not in ctx or "cost_state_n" not in ctx:
        return ["needs the ledger and complete-count sentences"]
    problems = []
    if not same(100 * rec.cost_state(ctx["cost_state_n"])["cost_state_tokens"] / CEILING, m["complete"]):
        problems.append("the complete count's share differs")
    if not same(100 * rec.ledger(ctx["ledger_n"])["tokens"] / CEILING, m["ledger"]):
        problems.append("the ledger's share differs")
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
    t = rec.cost_state(n)
    problems = [] if t["sessions"] == t["with_cost_state"] == n else [f"the audit has {t['with_cost_state']} of {n} sessions"]
    tokens = t["cost_state_tokens"] + acc["input_tokens"] + acc["output_tokens"]
    if tokens != number(m["tokens"]):
        problems.append(f"tokens are {tokens:,}")
    if not same(100 * tokens / CEILING, m["pct"]):
        problems.append("the ceiling share differs")
    if not same(t["cost_state_cost_usd"] + acc["cost_usd"], m["usd"]):
        problems.append(f"dollars are {t['cost_state_cost_usd'] + acc['cost_usd']:.6f}")
    return problems


def _gap(m: re.Match, rec: Records, ctx: dict[str, Any]) -> list[str]:
    n = int(m["n"])
    t = rec.cost_state(n)
    problems = [] if t["sessions"] == t["with_cost_state"] == n else [f"the audit has {t['with_cost_state']} of {n} sessions"]
    if t["missing_from_ledger_tokens"] != number(m["missing"]):
        problems.append(f"missing tokens are {t['missing_from_ledger_tokens']:,}")
    if not t["cost_state_tokens"] or not same(100 * t["missing_from_ledger_tokens"] / t["cost_state_tokens"], m["pct"]):
        problems.append("the missing share differs")
    return problems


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
)


def check_text(text: str, records: Records) -> tuple[list[str], list[str]]:
    """(claims found, problems). A claim that is not found is a problem too."""
    summary = summary_section(text)
    found, problems, ctx = [], [], {}
    for name, pattern, fn in CLAIMS:
        m = re.search(pattern, summary)
        if not m:
            problems.append(f"{name}: sentence not found")
            continue
        found.append(name)
        problems.extend(f"{name}: {p} (text: {m.group(0)!r})" for p in fn(m, records, ctx))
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
