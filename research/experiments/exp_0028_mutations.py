"""EXP-0028: do the session 31 checks catch what they are for? A digest-only receiver and planted faults.

1. A digest-only receiver: it checks the schema, every concept digest, the packet digest and that
   a pinned import's package is given and matches, and nothing else. It is the smallest port that
   could claim to verify packets. It is run on the rejects of the shared cases as session 30 left
   them (from git, commit dc39ecb) and as they are now.
2. Planted faults, one at a time, each checked against the shared cases
   (``exp_0027_packet_conformance.check``) and, for the first two, the unit tests:
   - closure choice 8 reverted (``tbs/closure.py`` as of commit dc39ecb);
   - packet choice 9 removed (``verify_closure`` does nothing);
   - seven conditions of ``verify_closure`` disabled, one at a time.
3. EXP-0024's packets: every arm-3 and arm-3L packet of the dev and held-out tasks is loaded
   under the new check. Only counts are printed, so the held-out tasks stay unread.

    python3 -m research.experiments.exp_0028_mutations

Deterministic; no model calls. Reads git objects with ``git show``; writes nothing.
"""

from __future__ import annotations

import inspect
import io
import json
import subprocess
import sys
import types
import unittest

from research.experiments import exp_0027_packet_conformance as x
from tbs import closure, packet02
from tbs.canonical import concept_digest

BEFORE = "dc39ecb"        # the session 30 commit, where this session started


def git_show(path: str) -> str:
    return subprocess.run(["git", "show", f"{BEFORE}:{path}"], cwd=x.ROOT, capture_output=True, text=True,
                          check=True).stdout


def digest_only_load(text: str, packages) -> None:
    """Raise ``PacketError`` unless the digests verify; check nothing else."""
    doc = json.loads(text)
    if doc.get("schema") != packet02.SCHEMA:
        raise packet02.PacketError("schema")
    for c in [*doc["concepts"], *(c for i in doc["imports"] for c in i.get("concepts", []))]:
        if c.get("hash") != concept_digest(c):
            raise packet02.PacketError("concept digest")
    for i in doc["imports"]:
        if "concepts" not in i:
            p = (packages or {}).get(i["name"])
            if p is None or (p["version"], p["hash"]) != (i["version"], i["hash"]):
                raise packet02.PacketError("pinned package")
    if doc["hash"] != packet02.packet_digest(doc):
        raise packet02.PacketError("packet digest")


def digest_only_on(data: dict) -> dict:
    by_name = {c["name"]: c for c in data["cases"]}
    caught, missed = 0, []
    for edit in data["rejects"]:
        case = by_name[edit["base"]]
        doc, pkgs = x.build_case(case)
        out = x.edited(doc, edit)
        try:
            digest_only_load(json.dumps(out, indent=2, ensure_ascii=False) + "\n", x.edit_packages(edit, case, pkgs))
            missed.append(edit["name"])
        except (packet02.PacketError, KeyError, TypeError, ValueError):
            caught += 1
    return {"rejects": len(data["rejects"]), "digest_only_rejects": caught, "digest_only_accepts": missed}


def hand_mismatches(data: dict) -> list[str]:
    try:
        res = x.check(data)
    except Exception as e:  # noqa: BLE001 - a planted fault may crash the builder
        return [f"crash {type(e).__name__}: {e}"]
    return [m for m in res["mismatches"] if "pinned block" not in m]


def unit_failures(names: list[str]) -> str:
    suite = unittest.defaultTestLoader.loadTestsFromNames(names)
    res = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(suite)
    return f"{res.testsRun} tests, {len(res.failures)} failures, {len(res.errors)} errors"


def old_closure() -> types.ModuleType:
    mod = types.ModuleType("tbs_closure_" + BEFORE)
    sys.modules[mod.__name__] = mod          # dataclasses look the module up
    exec(compile(git_show("tbs/closure.py"), f"tbs/closure.py@{BEFORE}", "exec"), mod.__dict__)
    return mod


def disabled(line: str):
    """``verify_closure`` with one condition replaced by ``False``."""
    src = inspect.getsource(packet02.verify_closure)
    if src.count(line) != 1:
        raise SystemExit(f"line not found once: {line!r}")
    head = line[:len(line) - len(line.lstrip())]
    keyword = "elif" if line.strip().startswith("elif") else "if"
    src = src.replace(line, f"{head}{keyword} False:")
    ns = dict(packet02.__dict__)
    exec(compile(src, "verify_closure (planted)", "exec"), ns)
    return ns["verify_closure"]


def main() -> None:
    data = json.loads(x.CASES.read_text(encoding="utf-8"))
    before = json.loads(git_show("docs/protocol/conformance/packets-0.2.json"))
    print("== 1. a digest-only receiver")
    print("session 30 file:", json.dumps(digest_only_on(before)))
    now = digest_only_on(data)
    print("now:", json.dumps({k: v if k != "digest_only_accepts" else len(v) for k, v in now.items()}))
    print("  accepted by it:", ", ".join(now["digest_only_accepts"]))

    print("== 2. planted faults")
    import tests.test_closure as tc
    import tests.test_packet02 as tp
    unit_names = ["tests.test_closure", "tests.test_packet02", "tests.test_packet_conformance"]
    print("no fault: shared cases", len(hand_mismatches(data)), "mismatches; unit", unit_failures(unit_names))

    old = old_closure()
    saved = (closure.close, packet02.close, tc.close)
    closure.close = packet02.close = tc.close = old.close
    try:
        bad = hand_mismatches(data)
        print(f"closure choice 8 reverted ({BEFORE}): shared cases {len(bad)} mismatches; first: {bad[:2]}")
        print("  unit", unit_failures(unit_names))
    finally:
        closure.close, packet02.close, tc.close = saved

    real = packet02.verify_closure
    faults = [("packet choice 9 removed", lambda doc, unit: None)]
    for label, line in [
            ("the breadth-first order check disabled", "    if queue != carried:"),
            ("the left_out reason check disabled",
             "                if entries[triple] != want or (want == BUDGET and not budget):"),
            ("the unused left_out entry check disabled", "    if spare:"),
            ("the max_concepts check disabled",
             "    if cl[\"max_concepts\"] is not None and len(carried) > cl[\"max_concepts\"]:"),
            ("the max_chars check disabled", "        if size > cl[\"max_chars\"]:"),
            ("the unused import check disabled", "        if not any(pkg == name for pkg, _k in imported):"),
            ("the intent primary check disabled", "            elif qualified(res.found[1]) not in doc[\"primary\"]:"),
            # added after the independent review
            ("the entry count check disabled",
             "    if Counter(t for t, _r in listed) != Counter(t for t, _r in matched):"),
            ("the entry order check disabled",
             "    if [t for t, r in listed if r != BUDGET] != [t for t, r in matched if r != BUDGET]:"),
            ("the nearest-scope entry check disabled",
             "                if res.found and not res.found[0] and t is not None and "
             "(t.section or res.found[1][0] == key[0]):"),
            ("the count-budget order check disabled",
             "    if count_only and first_budget is not None and first_budget < last_append:")]:
        faults.append((label, disabled(line)))
    for label, fn in faults:
        packet02.verify_closure = fn
        try:
            bad = hand_mismatches(data)
            print(f"{label}: shared cases {len(bad)} mismatches; first: {bad[:2]}")
            if fn is faults[0][1]:
                print("  unit", unit_failures(unit_names))
        finally:
            packet02.verify_closure = real
    del tp

    print("== 3. EXP-0024 packets under the new check (counts only)")
    from research.benchmarks import cross_context as cc
    from research.experiments import exp_0024_runs as runs
    for name in ("dev.json", "heldout.json"):
        tasks = cc.load_tasks(x.ROOT / "research/benchmarks/cross_context_v1" / name)
        for arm in ("3", "3L"):
            docs = [runs.packet_for(t, arm) for t in tasks]
            loaded = sum(1 for d in docs if packet02.load(packet02.to_json(d)) == d)
            budgets = sum(1 for d in docs if d["closure"]["max_concepts"] is not None
                          or d["closure"]["max_chars"] is not None)
            print(f"{name} arm {arm}: packets {len(docs)} load {loaded} with a budget {budgets}")


if __name__ == "__main__":
    main()
