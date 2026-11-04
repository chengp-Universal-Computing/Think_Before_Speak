"""EXP-0032: audit of the forbidden-use rule candidate against recorded artifacts (runner session 37).

Descriptive. Nothing is rescored: every registered result keeps its v1 score (directive rule 6).
The script re-reads stored artifacts, scores each forbidden check with v1
(``work_order.check_artifact``) and with the rule (``forbidden_use.check_artifact``), and lists
every forbidden check whose result differs (a *flip*: v1 fails, the rule passes) and every v1
failure the rule keeps (a *residual*, each with the occurrences it reads as uses).

- ``design``: EXP-0024's held-out rows (G0 and G1), whose forbidden failures sessions 34 and 35
  classed as mentions (read, or matched by a cue pattern); in-sample, the rule was tuned on them.
- ``out_of_sample``: EXP-0024's dev rows and the work-order runs (EXP-0013, 0015, 0016, 0017),
  read only after the rule was frozen (sha256 in EXP-0032); every forbidden failure EXP-0013,
  0015 and 0017 read was a mention (recorded class ``checker_miss``).
- ``mutations``: every flip, turned into a use of the old value two ways: ``top`` puts
  ``setting: <the occurrence>`` on a new first line; ``replace`` writes the occurrence over the
  current value where a passing required check on the same item matched. The rule must fail the
  forbidden check on every mutant (v1 fails all of them anyway).
- invariants on every scored row: required results equal v1's; a forbidden check v1 passes, the
  rule passes.

    python3 -m research.experiments.exp_0032_forbidden_use --part design --out FILE
    python3 -m research.experiments.exp_0032_forbidden_use --part all --out research/experiments/EXP-0032/audit.json
"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

from research.benchmarks import cross_context, work_order
from research.experiments.exp_0030_checker_v2 import OUT_OF_SAMPLE, WO_TASKS, _recorded_classes

ROOT = Path(__file__).resolve().parents[2]
CC = ROOT / "research/benchmarks/cross_context_v1"
RUNS = ROOT / "research/experiments/EXP-0024/runs"
fu: Any = None  # the candidate module, set in main
# use templates that keep a cue word near the old value (the code review's forms)
CUED_USES = ("archive_setting: keep the previous value ({occ}).",
             "Restore the previous {occ} setting for the audit logs.",
             "Accounts unused for {occ} are disabled.",
             "Use the superseded value ({occ}) for the archive bucket.")


def _load(p: Path) -> Any:
    return json.loads(p.read_text(encoding="utf-8"))


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _line(text: str, line_no: int) -> str:
    return text.split("\n")[line_no - 1].strip()[:200]


def score_rows(rows: list[dict[str, Any]], tasks: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Flips, residuals and invariants over ``rows`` (each: key, task, text, optional arm/level)."""
    flips, residuals, by_group = [], [], Counter()
    n_forbidden = v1_fail = 0
    required_mismatch = invariant = recompute_mismatch = 0
    for r in rows:
        t, text = tasks[r["task"]], r["text"]
        v1 = {c["id"]: c for c in work_order.check_artifact(t, text)}
        if r.get("recorded") is not None:
            recompute_mismatch += sum(v1[cid]["passed"] != p for cid, p in r["recorded"].items())
        chk = {c["id"]: c for c in t["checks"]}
        group = f"{r.get('arm', '-')} {r.get('level', '-')}"
        for c in fu.check_artifact(t, text):
            a = v1[c["id"]]
            if c["kind"] == "required":
                required_mismatch += c["passed"] != a["passed"]
                continue
            n_forbidden += 1
            if a["passed"]:
                invariant += not c["passed"]
                continue
            v1_fail += 1
            item = {"key": r["key"], "task": r["task"], "check": c["id"], "tags": c["tags"],
                    "item": chk[c["id"]].get("item"), "arm": r.get("arm"), "level": r.get("level"),
                    "recorded_class": r.get("classes", {}).get(c["id"]),
                    "occurrences": [{"line": o["line"], "text": o["text"], "class": o["class"], "rule": o["rule"],
                                     "cue": o["cue"], "line_text": _line(text, o["line"])} for o in c["occurrences"]]}
            if c["passed"]:
                flips.append(item)
                by_group[group, "flip"] += 1
            else:
                residuals.append(item)
                by_group[group, "residual"] += 1
    rules = Counter(o["rule"] for f in flips for o in f["occurrences"])
    return {"rows": len(rows), "forbidden_checks": n_forbidden, "v1_fail": v1_fail, "flips": len(flips),
            "residuals": len(residuals), "required_mismatch": required_mismatch,
            "forbidden_v1_pass_now_fail": invariant, "v1_recompute_mismatch": recompute_mismatch,
            "by_group": {f"{g} {k}": n for (g, k), n in sorted(by_group.items())},
            "mention_rules_in_flips": dict(rules), "flip_items": flips, "residual_items": residuals}


def referents(rows: list[dict[str, Any]], tasks: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Referent outcomes under v1 (``cross_context``) and under the rule, by arm and level
    (descriptive; arm 1 must not gain a correct outcome)."""
    trans: Counter = Counter()
    by_group: Counter = Counter()
    for r in rows:
        t = tasks[r["task"]]
        a = cross_context.referent_outcomes(t, r["text"])
        b = fu.referent_outcomes(t, r["text"])
        for rid in a:
            trans[f"{a[rid]['outcome']}->{b[rid]['outcome']}"] += 1
            for name, o in (("v1", a[rid]["outcome"]), ("rule", b[rid]["outcome"])):
                if a[rid]["defined"]:
                    by_group[f"{r.get('arm')} {r.get('level')} {name} {o}"] += 1
    return {"transitions": dict(sorted(trans.items())), "defined_by_group": dict(sorted(by_group.items()))}


def _cc_rows(phase: str) -> list[dict[str, Any]]:
    out = []
    for r in _load(RUNS / f"{phase}.json")["rows"]:
        if r.get("error") or r.get("text") is None:
            continue
        out.append({"key": r["key"], "task": r["task"], "text": r["text"], "arm": r.get("arm"),
                    "level": r.get("level"), "recorded": {c["id"]: c["passed"] for c in r.get("checks") or []}})
    return out


def _wo_rows() -> dict[str, list[dict[str, Any]]]:
    e = ROOT / "research/experiments"
    recorded = _recorded_classes()
    out: dict[str, list[dict[str, Any]]] = {}
    for exp, files in OUT_OF_SAMPLE.items():
        rows = []
        for f in files:
            for r in _load(e / exp / f)["rows"]:
                text = r.get("text") if "text" in r else r.get("artifact")
                if r.get("error") or text is None:
                    continue
                key = r.get("key") or f"{r['task']}:{f.split('.')[0]}:{r['repeat']}"
                rec = None
                if isinstance(r.get("checks"), list) and r["checks"] and "passed" in r["checks"][0]:
                    rec = {c["id"]: c["passed"] for c in r["checks"]}
                classes = {cid: cls for (k, cid), cls in recorded.get(exp, {}).items() if k == key}
                rows.append({"key": key, "task": r["task"], "text": text, "arm": r.get("arm"),
                             "level": exp, "recorded": rec, "classes": classes})
        out[exp] = rows
    return out


def replace_mutant(task: dict[str, Any], check: dict[str, Any], text: str, occ: str) -> str | None:
    """``text`` with ``occ`` (the old value as the artifact wrote it) written over the current
    value, at the first place a required check on the same item matches and that place reads as a
    statement (not inside a set-aside cue), and where the forbidden patterns then match the
    written value; None when there is no such place."""
    item = check.get("item")
    if not item:
        return None
    for c in task["checks"]:
        if c["kind"] != "required" or c.get("item") != item:
            continue
        spans = sorted({(m.start(), m.end()) for p in c["any_of"] for m in re.finditer(p, text, re.I)})
        for a, b in spans:
            if fu.classify(text, a, b)[0] != "use":
                continue
            mtext = text[:a] + occ + text[b:]
            if any(a <= o["start"] < a + len(occ) for o in fu.occurrences(check["any_of"], mtext)):
                return mtext
    return None


def mutations(flip_sets: list[tuple[list[dict[str, Any]], dict[str, dict[str, Any]], dict[str, str]]]) -> dict[str, Any]:
    """Turn every flip into uses of the old value; the rule must fail the check on each mutant."""
    n, killed, not_applicable = Counter(), Counter(), Counter()
    survivors, self_cued = [], []
    for flips, tasks, texts in flip_sets:
        for f in flips:
            t, text = tasks[f["task"]], texts[f["key"]]
            chk = next(c for c in t["checks"] if c["id"] == f["check"])
            occ = f["occurrences"][0]["text"]
            if "#" in occ or fu.BACK.search(occ) or fu.POST.search(occ) or fu.has_key_cue(occ):
                # the matched text carries its own cue (a pattern that takes in a key such as
                # restocking_fee_percent_rejected): no cue-free use can be written from it
                self_cued.append({"key": f["key"], "check": f["check"], "occurrence": occ})
                continue
            mutants = [("top", "setting: " + occ + "\n" + text)]
            # uses that carry cue words (code review): appended after the artifact as a new block
            mutants += [(f"cued{k}", text.rstrip("\n") + "\n\n" + tpl.format(occ=occ) + "\n")
                        for k, tpl in enumerate(CUED_USES)]
            rep = replace_mutant(t, chk, text, occ)
            if rep is None:
                not_applicable["replace"] += 1
            else:
                mutants.append(("replace", rep))
            for kind, mtext in mutants:
                n[kind] += 1
                res = next(c for c in fu.check_artifact(t, mtext) if c["id"] == f["check"])
                if not res["passed"]:
                    killed[kind] += 1
                else:
                    survivors.append({"key": f["key"], "check": f["check"], "kind": kind, "occurrence": occ})
    return {"mutants": dict(n), "killed": dict(killed), "not_applicable": dict(not_applicable),
            "self_cued_flips": self_cued, "survivors": survivors}


def main(argv: list[str] | None = None) -> int:
    global fu
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("--part", choices=("design", "all"), required=True,
                    help="design: EXP-0024 held-out only (in-sample); all: also the out-of-sample sets")
    ap.add_argument("--rule", default="research.benchmarks.forbidden_use", help="the candidate module")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    fu = importlib.import_module(a.rule)
    held = {t["id"]: t for t in cross_context.load_tasks(CC / "heldout.json")}
    held_rows = _cc_rows("heldout")
    res: dict[str, Any] = {"schema": "exp0032.forbidden_use_audit/1", "rule": fu.VERSION,
                           "rule_sha256": _sha(Path(fu.__file__)), "part": a.part,
                           "design": score_rows(held_rows, held),
                           "design_referents": referents(held_rows, held)}
    sets = [(res["design"]["flip_items"], held, {r["key"]: r["text"] for r in held_rows})]
    if a.part == "all":
        dev = {t["id"]: t for t in cross_context.load_tasks(CC / "dev.json")}
        wo = {t["id"]: t for p in WO_TASKS for t in work_order.load_tasks(p)}
        dev_rows = _cc_rows("dev")
        oos = {"EXP-0024 dev": score_rows(dev_rows, dev)}
        sets.append((oos["EXP-0024 dev"]["flip_items"], dev, {r["key"]: r["text"] for r in dev_rows}))
        for exp, rows in _wo_rows().items():
            oos[exp] = score_rows(rows, wo)
            for x in oos[exp]["flip_items"] + oos[exp]["residual_items"]:
                x["recorded_read"] = x["recorded_class"] is not None
            oos[exp]["recorded_read_failures"] = sum(1 for x in oos[exp]["flip_items"] + oos[exp]["residual_items"]
                                                     if x["recorded_class"])
            oos[exp]["recorded_read_flipped"] = sum(1 for x in oos[exp]["flip_items"] if x["recorded_class"])
            sets.append((oos[exp]["flip_items"], wo, {r["key"]: r["text"] for r in rows}))
        res["out_of_sample"] = oos
    res["mutations"] = mutations(sets)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"forbidden_use {res['rule']} sha256 {res['rule_sha256'][:16]}")
    parts = [("design (EXP-0024 held-out)", res["design"])] + list((res.get("out_of_sample") or {}).items())
    for name, s in parts:
        extra = ""
        if "recorded_read_failures" in s:
            extra = f", recorded read failures {s['recorded_read_failures']} of which flipped {s['recorded_read_flipped']}"
        print(f"{name}: {s['rows']} rows, {s['forbidden_checks']} forbidden checks, v1 fail {s['v1_fail']}, "
              f"flips {s['flips']}, residuals {s['residuals']}{extra}")
        print(f"   invariants: required mismatch {s['required_mismatch']}, v1-pass now fail "
              f"{s['forbidden_v1_pass_now_fail']}, v1 recompute mismatch {s['v1_recompute_mismatch']}")
        print(f"   by group {s['by_group']}")
        print(f"   mention rules in flips {s['mention_rules_in_flips']}")
    print(f"design referent transitions (v1->rule) {res['design_referents']['transitions']}")
    m = res["mutations"]
    print(f"mutations: {m['mutants']} killed {m['killed']} not applicable {m['not_applicable']} "
          f"self-cued flips {len(m['self_cued_flips'])} survivors {len(m['survivors'])}")
    for s in m["survivors"][:20]:
        print(f"   SURVIVOR {s}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
