"""Session 10: mutants of the code runner session 10 changed for the fix check vnext-infra-fixes3
(research/review/c05/vnext-infra-fixes3/REVIEW.md, F1 to F3), and that check's surviving mutant X1.
After session 9's mutate_check.py (which stays as it was): each mutant is applied in memory only; the
mutated source of research/benchmarks/selected_fact_set.py is exec'd into the imported module, both
test modules run, and the original source is exec'd back. No file on disk is written.

    python3 -B research/experiments/C05/session10/mutate_check.py
"""
import contextlib
import io
import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..")))

import research.benchmarks.selected_fact_set as S  # noqa: E402
import tests.test_selected_fact_set as T1  # noqa: E402
import tests.test_vnext_harness as T2  # noqa: E402

SRC = open(S.__file__, encoding="utf-8").read()

MUTANTS = {
    "X1 parse_packet catches ValueError only, not RecursionError (the check's X1, F2)": (
        "    except (ValueError, RecursionError) as e:   # PacketError is a ValueError",
        "    except ValueError as e:   # PacketError is a ValueError"),
    "Q1 the concept type check off (F1)": (
        "    shape = _concept_type_problems(doc)\n", "    shape = []\n"),
    "Q2 the last guard around the read-back off (F1)": (
        "    try:\n        return _read_packet(doc, packet_markdown)\n"
        "    except (AttributeError, KeyError, TypeError, ValueError, RecursionError) as e:  # its F1: last guard\n"
        "        return \"\", [], [f\"the packet is not in the form render_packet writes ({type(e).__name__})\"]\n",
        "    return _read_packet(doc, packet_markdown)\n"),
    "Q3 parse_packet's text guard off (F3)": (
        "    if not isinstance(packet_json, str) or not isinstance(packet_markdown, str):\n"
        "        return \"\", [], [\"the packet JSON and its markdown must be text\"]\n", ""),
    "Q4 the SFS key-type guard off (F3)": (
        "    if not all(isinstance(k, str) for k in sfs):  # fix check vnext-infra-fixes3 F3: sorted() would raise\n"
        "        return [\"SFS field names must be text\"]\n", ""),
    "Q5 the fact key-type guard off (F3)": (
        "    if not all(isinstance(k, str) for k in f):  # fix check vnext-infra-fixes3 F3\n"
        "        return [\"field names must be text\"]\n", ""),
    "Q6 the source key-type guard off (F3)": (
        "not isinstance(s, Mapping) or not all(isinstance(k, str) for k in s)  # F3 of that check",
        "not isinstance(s, Mapping)  # F3 of that check"),
    "Q7 attribute keys not checked to be text (F1)": (
        "        if not isinstance(a, Mapping) or not all(isinstance(k, str) for k in a):\n",
        "        if not isinstance(a, Mapping):\n"),
    "Q8 open question items not checked to be text (F1)": (
        "        if not isinstance(q, list) or not all(isinstance(x, str) for x in q):\n",
        "        if not isinstance(q, list):\n"),
    "Q9 the definition's type not checked (F1)": (
        '        for name in ("id", "name", "kind", "definition"):\n',
        '        for name in ("id", "name", "kind"):\n'),
    "Q10 concepts that are not a list not refused (F1)": (
        "    if not isinstance(concepts, list):\n        return [\"the packet's concepts are not a list\"]\n", ""),
}


def run():
    loader = unittest.TestLoader()
    suite = unittest.TestSuite([loader.loadTestsFromModule(T1), loader.loadTestsFromModule(T2)])
    with contextlib.redirect_stderr(io.StringIO()):
        res = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(suite)
    bad = [str(t[0]).split(" ")[0] for t in res.failures + res.errors]
    return res.testsRun, sorted(set(bad))


n, bad = run()
print(f"baseline: ran {n}, failing {bad}")
survivors = []
for name, (old, new) in MUTANTS.items():
    if SRC.count(old) != 1:
        print(f"{name}: SNIPPET NOT FOUND EXACTLY ONCE ({SRC.count(old)})")
        survivors.append(name + " (not applied)")
        continue
    exec(compile(SRC.replace(old, new), S.__file__, "exec"), S.__dict__)
    try:
        n, bad = run()
    finally:
        exec(compile(SRC, S.__file__, "exec"), S.__dict__)
    if not bad:
        survivors.append(name)
    print(f"{name}: ran {n}, failing tests {bad if bad else 'NONE (mutant survives)'}")

n, bad = run()
print(f"restored: ran {n}, failing {bad}")
print(f"survivors: {len(survivors)} of {len(MUTANTS)}: {survivors}")
print("MUT10_DONE")
