"""EXP-0018 exploratory analyses (after the registered analysis; none of them decides anything).

    python3 -m research.experiments.exp_0018_explore failed          # why packets failed; counterfactuals
    python3 -m research.experiments.exp_0018_explore without-failed  # rules 1-3 without failed handoffs
    python3 -m research.experiments.exp_0018_explore lost [ARM]      # each lost value, read near its keywords

``failed`` scores two counterfactual repairs of an unrenderable packet. ``drop`` removes unknown
fields. ``relations`` moves a field named after a relation type, holding ``[type, target]`` pairs
or bare targets, into ``relations``: the slip seen in EXP-0018, which loses nothing.
"""

from __future__ import annotations

import argparse
import json
import re
from typing import Any

from research.benchmarks import blind_sender as bs
from research.benchmarks import work_order as wo
from research.experiments import exp_0015 as ex
from research.experiments import exp_0018 as e18
from tbs.concept import RELATION_TYPES


def repair_relations(packet: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    """Move relation-type-named fields into ``relations`` when every item names a known concept."""
    ids = {c.get("id") for c in packet.get("concepts", []) if isinstance(c, dict)}
    out, notes = [], []
    for c in packet.get("concepts", []):
        c = dict(c)
        for f in [f for f in c if f not in bs.SPEC_FIELDS and f in RELATION_TYPES]:
            items = c[f] if isinstance(c[f], list) else [c[f]]
            pairs = [it if isinstance(it, list) and len(it) == 2 else [f, it] for it in items]
            if all(t == f and target in ids for t, target in pairs):
                c["relations"] = list(c.get("relations") or []) + pairs
                del c[f]
                notes.append(f"{c.get('id')}: moved {f} into relations")
        out.append(c)
    return {**packet, "concepts": out}, notes


def drop_unknown(packet: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    notes = [f"{c.get('id')}: dropped {sorted(set(c) - bs.SPEC_FIELDS)}" for c in packet.get("concepts", [])
             if set(c) - bs.SPEC_FIELDS]
    return {**packet, "concepts": [{k: v for k, v in c.items() if k in bs.SPEC_FIELDS}
                                   for c in packet.get("concepts", [])]}, notes


def failed(task: dict[str, Any], rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out = []
    for r in rows:
        if r["form"] != "tbs":
            continue
        packet = bs.parse_packet_reply(r.get("text") or "")
        issues = bs.packet_issues(packet) if packet is not None else ["reply is not a JSON object"]
        if not issues:
            continue
        row: dict[str, Any] = {"key": r["key"], "issues": issues,
                               "concepts": len(packet["concepts"]) if packet else None}
        for name, fix in (("relations", repair_relations), ("drop", drop_unknown)):
            if packet is None:
                continue
            fixed, notes = fix(packet)
            left = bs.packet_issues(fixed)
            row[name] = {"notes": notes, "issues_left": left}
            if not left:
                md = bs.render_tbs_md(task["id"], fixed)
                f = bs.fidelity(task, e18.normalize(bs.scrub_hashes(md)), e18.excluded(task))
                row[name].update(carried=f["carried"], required=f["required"], lost=f["lost"], words=len(md.split()))
        out.append(row)
    return out


def without_failed(task: dict[str, Any], senders: list[dict[str, Any]], receivers: list[dict[str, Any]]) -> dict:
    out = {}
    for arm in e18.BUDGETS:
        s = [r for r in senders if r["arm"] == arm and e18.build_handoff(task, r)["valid"]]
        keys = {r["key"] for r in s}
        res = e18.analyze_arm(task, s, [r for r in receivers if r["handoff"] in keys])
        out[arm] = {k: res[k] for k in ("handoffs", "rule1_loss", "rule2_sender_pairs", "rule3_receiver_pairs")}
    return out


KEYS = {"W01.k18": r"queue|outbound", "W02.k1": r"pg12|old primary|source", "W02.k7": r"lock|flag",
        "W02.k13": r"retain|retention|decommission|\b10\s*d", "W02.k14": r"dns|cname|invoices-rw|record",
        "W03.k7": r"slack|#cardauth|warning", "W04.k11": r"429|too many|exceed",
        "W04.k4": r"\bpro\b", "W04.k6": r"enterprise", "W02.k5": r"chg|ticket|73214",
        "W03.k2": r"cardauth-primary|schedule|pagerduty", "W02.k8": r"750|POST"}


def lost(task: dict[str, Any], rows: list[dict[str, Any]], arm: str) -> list[dict[str, Any]]:
    items = {c["id"]: c["item"] for c in task["checks"]}
    out = []
    for r in rows:
        h = e18.build_handoff(task, r)
        if r["arm"] != arm or not h["valid"]:
            continue
        for cid in h["fidelity"]["lost"]:
            text = h["receiver_text"]
            snips = [text[max(0, m.start() - 50):m.end() + 50].replace("\n", " / ")
                     for m in re.finditer(KEYS.get(cid, r"$^"), text, re.I)][:2]
            out.append({"handoff": r["key"], "check": cid, "item": items[cid], "near": snips})
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=("failed", "without-failed", "lost"))
    ap.add_argument("arm", nargs="?", default="b150")
    a = ap.parse_args(argv)
    task = wo.load_tasks(e18.TASKS)[0]
    senders = ex._load(e18.DIR / "senders.json")["rows"]
    if a.cmd == "failed":
        print(json.dumps(failed(task, senders), indent=1))
    elif a.cmd == "without-failed":
        print(json.dumps(without_failed(task, senders, ex._load(e18.DIR / "receivers.json")["rows"]), indent=1))
    else:
        print(json.dumps(lost(task, senders, a.arm), indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
