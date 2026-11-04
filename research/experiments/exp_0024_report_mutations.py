"""Planted faults in ``research/experiments/exp_0024_report.py`` (EXP-0024, "The analysis assembly").

Each mutant is compiled from edited source text and swapped into ``tests/test_exp_0024_report.py``;
the module file itself is never changed. Every mutant should make at least one test fail. Faults
19 to 23 are the five that the independent review (runner session 33) found passing every test of
the first version.

    python3 -m research.experiments.exp_0024_report_mutations
"""

from __future__ import annotations

import io
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PATH = ROOT / "research/experiments/exp_0024_report.py"

MUTATIONS = [
    ("1 gold check counts runs with an error",
     '    for r in gold_rows:\n        if r.get("error"):\n            continue\n        for c in r["checks"]:',
     '    for r in gold_rows:\n        for c in r["checks"]:'),
    ("2 a verdict may name a check that is not suspect", "    if both or stray:", "    if both:"),
    ("3 kept suspects are not scored", '        if s == "confirmed" or k in keep:', '        if s == "confirmed":'),
    ("4 results shown before every verdict", '        if gold_info["pending"]:', "        if False:"),
    ("5 a referent with no required check left stays",
     '            "referents": [r for r in task["referents"] if r["id"] not in lost]}',
     '            "referents": task["referents"]}'),
    ("6 Q3 reads the stored rows", '"q3": an.q3(srows)', '"q3": an.q3(rows)'),
    ("7 reported tables read the stored rows", '"by_arm_level": by_arm_level(srows, scored)',
     '"by_arm_level": by_arm_level(rows, scored)'),
    ("8 no rescoring check",
     '        if s["checks"] != r["checks"] or s["referents"] != r["referents"]:', "        if False:"),
    ("9 a scoring mismatch does not block final", "    if mismatches:", "    if False:"),
    ("10 Q2 pairing one-sided", 'r["arm"] not in ("3", "4") or r["task"] in paired',
     'r["arm"] != "3" or r["task"] in paired'),
    ("11 Q2 not paired", 'paired = g0("3") & g0("4")', 'paired = g0("3") | g0("4")'),
    ("12 tasks without scored checks stay in Q1 and Q2",
     'decide = [r for r in srows if r["task"] not in no_checks]', "decide = srows"),
    ("13 a task Q1 cannot judge does not block final", '    if q1_missing or q1_out["nan_tasks"]:', "    if False:"),
    ("14 cost-cap skips ignored", "    if stopped:", "    if False:"),
    ("15 gold skips ignored", "(skipped or []) + (gold_skipped or [])", "(skipped or [])"),
    ("16 elicitor cost-cap rows ignored",
     '    stopped += [r for r in elicit_rows or [] if r.get("error") == "cost_cap"]', "    stopped += []"),
    ("17 model rows with an error are used", '            if row is None or row.get("error"):',
     "            if row is None:"),
    ("18 every model issue is an item", 'if i.get("kind") == "dangling_reference"]', "]"),
    ("19 surface items of every kind", 'if a.kind == "dangling_reference"]', "]"),
    ("20 det_v1 and det_v2 swapped", 'SURFACE = {"det_v1": det_v1, "det_v2": det_v2}',
     'SURFACE = {"det_v1": det_v2, "det_v2": det_v1}'),
    ("21 beats compared with det_v1", 'an.q4_decision(rates["linker"], rates["det_v2"], models)',
     'an.q4_decision(rates["linker"], rates["det_v1"], models)'),
    ("22 model bar from haiku alone", "models = [rates[m] for m in MODELS if parts[m]]", 'models = [rates["haiku"]]'),
    ("23 held-out gold from the author referents",
     'g, info = gold_from_labels(t, labels or {}) if phase == "heldout" else gold_from_authors(t)',
     "g, info = gold_from_authors(t)"),
    ("24 no labels does not block final", '    if phase == "heldout" and not labels:', "    if False:"),
    ("25 a model with no row does not block final",
     '        if len(q4_out["model_rows_left_out"][m]) == len(tasks):', "        if False:"),
    ("26 changed Q4 code does not block final", "    if changed:", "    if False:"),
    ("27 loose placement not counted",
     "    loose = sum(1 for s, sp in zip(texts, spans) if sp is None and _squash(s) and _squash(s) in _squash(message))",
     "    loose = 0"),
    ("28 loose placement used as placement",
     "    spans = [an.locate(message, s) for s in texts]",
     "    spans = [an.locate(message, s) or (an.locate(message.lower(), s.lower())) for s in texts]"),
]


def source() -> str:
    return PATH.read_text(encoding="utf-8")


def failing_tests(src: str) -> int:
    """Failing tests of tests/test_exp_0024_report.py with ``src`` in place of the module."""
    import tests.test_exp_0024_report as T
    original = T.rep
    mod = types.ModuleType("research.experiments.exp_0024_report")
    mod.__file__ = str(PATH)
    exec(compile(src, str(PATH), "exec"), mod.__dict__)
    T.rep = mod
    try:
        suite = unittest.defaultTestLoader.loadTestsFromModule(T)
        res = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(suite)
    finally:
        T.rep = original
    return len(res.failures) + len(res.errors)


def main() -> int:
    src = source()
    print("unmutated failing tests:", failing_tests(src))
    survived = []
    for name, old, new in MUTATIONS:
        n = src.count(old)
        if n != 1:
            print(name, "SKIPPED: the text occurs", n, "times")
            survived.append(name)
            continue
        failing = failing_tests(src.replace(old, new))
        print(name, "failing tests:", failing)
        if not failing:
            survived.append(name)
    print("mutants", len(MUTATIONS), "survived or skipped", survived)
    return 1 if survived else 0


if __name__ == "__main__":
    raise SystemExit(main())
