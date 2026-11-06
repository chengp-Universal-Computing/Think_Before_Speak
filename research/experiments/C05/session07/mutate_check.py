"""Session 7: mutants of research/benchmarks/vnext_harness.py's new code (the frozen intent, the
assign example, assign --verify), after session 5's mutate_check.py. Each mutant is applied in
memory only: the mutated source is exec'd into the imported module, both test modules run, and
the original source is exec'd back. The file on disk is never written.

    python3 -B research/experiments/C05/session07/mutate_check.py
"""
import contextlib
import io
import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..")))

import research.benchmarks.vnext_harness as H  # noqa: E402
import tests.test_selected_fact_set as T1  # noqa: E402
import tests.test_vnext_harness as T2  # noqa: E402

SRC = open(H.__file__, encoding="utf-8").read()
NFC = '__import__("unicodedata").normalize("NFC", '

MUTANTS = {
    "N1 frozen-intent comparison off": (
        'if written.encode("utf-8", "surrogatepass") != intent.encode("utf-8"):', "if False:"),
    "N2 comparison after case folding": (
        'if written.encode("utf-8", "surrogatepass") != intent.encode("utf-8"):',
        'if written.casefold() != intent.casefold():'),
    "N3 comparison after NFC normalisation": (
        'if written.encode("utf-8", "surrogatepass") != intent.encode("utf-8"):',
        f'if {NFC}written) != {NFC}intent):'),
    "N4 frozen-intent domain check off": (
        "    p = sfs_mod.text_problem(intent)\n    if p:", "    p = sfs_mod.text_problem(intent)\n    if False:"),
    "N5 arm A from the SFS's intent (equivalent while N1's check holds)": (
        "full = render_full_context(intent, context)", 'full = render_full_context(sfs["intent"], context)'),
    "N6 CLI passes the SFS's own intent": (
        "summary, intent=args.intent)",
        'summary, intent=doc.get("intent") if isinstance(doc, dict) else args.intent)'),
    "N7 assign --verify ignores --expect": (
        "probs = verify_assignment(record, args.expect)", "probs = verify_assignment(record)"),
    "N8 --verify without --expect allowed": (
        "        if args.expect is None:\n            s.error(", "        if False:\n            s.error("),
    "N9 --verify with --seed, --arms or --tasks allowed": (
        "        if given:\n            s.error(", "        if False:\n            s.error("),
    "N10 --expect without --verify allowed": (
        "            if args.expect is not None:\n                s.error(",
        "            if False:\n                s.error("),
    "N11 making a record without all of --seed, --arms, --tasks allowed": (
        "            if len(given) != 3:", "            if False:"),
    "N12 an unreadable record raises": (
        "            record = _read_json(args.verify)\n        except ValueError as e:",
        "            record = _read_json(args.verify)\n        except ZeroDivisionError as e:"),
    "N13 the docstring's assign example back to T1 T2": (
        "--tasks t01 t02 ...", "--tasks T1 T2 ..."),
    # added after the fresh check (research/review/c05/session07-harness-check/FINDINGS.md); the
    # checker's own survivors first (its m08, m11, m16b, m26, m29, m30, m31)
    "N14 only the first 60 characters compared (K2, m08)": (
        'if written.encode("utf-8", "surrogatepass") != intent.encode("utf-8"):',
        'if written[:60] != intent[:60]:'),
    "N15 ASCII-only comparison (K2, m11)": (
        'if written.encode("utf-8", "surrogatepass") != intent.encode("utf-8"):',
        'if written.encode("ascii", "ignore") != intent.encode("ascii", "ignore"):'),
    "N16 the driver's fields checked after the SFS checks (L1; was K3's m16b)": (
        "    if isinstance(sfs, Mapping):\n        p = _driver_problem(task_id, intent, sfs)\n"
        "        if p:\n            raise HarnessDefect(p)\n    bad = sfs_mod.verify(sfs, context)\n"
        "    if bad:\n        raise SelectionFailure(\"the SFS fails its checks: \" + \"; \".join(bad[:5]))\n",
        "    bad = sfs_mod.verify(sfs, context)\n"
        "    if bad:\n        raise SelectionFailure(\"the SFS fails its checks: \" + \"; \".join(bad[:5]))\n"
        "    if isinstance(sfs, Mapping):\n        p = _driver_problem(task_id, intent, sfs)\n"
        "        if p:\n            raise HarnessDefect(p)\n"),
    "N17 options counted as given by truthiness (K4, m26)": (
        "if getattr(args, k) is not None]", "if getattr(args, k)]"),
    "N18 docstring arms line without --intent (K4, m29)": (
        "arms SFS.json --task ID --intent TEXT --context DIR", "arms SFS.json --task ID --context DIR"),
    "N19 docstring assign --verify line dropped (K4, m30)": (
        "    python3 -m research.benchmarks.vnext_harness assign --verify RECORD.json --expect HASH\n", ""),
    "N20 docstring assign --verify line without --expect (K4, m31)": (
        "assign --verify RECORD.json --expect HASH\n", "assign --verify RECORD.json\n"),
    "N21 record fields compared with Python == (K6)": (
        "return canonical_json(a) == canonical_json(b)", "return a == b"),
    "N22 duplicate keys accepted (K6)": (
        "object_pairs_hook=_no_duplicate_keys)", "object_pairs_hook=dict)"),
    "N23 --expect format check off (K7)": (
        'if not re.fullmatch(r"sha256:[0-9a-f]{64}", args.expect):', "if False:"),
    "N24 invalid values when making a record raise (K7)": (
        "            except ValueError as e:\n                s.error(str(e))",
        "            except ZeroDivisionError as e:\n                s.error(str(e))"),
    "N25 a too-deep JSON file raises (K7, L3)": (
        "    except RecursionError:\n        raise ValueError", "    except ZeroDivisionError:\n        raise ValueError"),
    "N26 a selection failure raised as a harness defect (K9)": (
        'raise SelectionFailure("the SFS fails its checks: "', 'raise HarnessDefect("the SFS fails its checks: "'),
    "N27 the CLI's kinds swapped (K9)": (
        'kind = ("harness_defect" if isinstance(e, HarnessDefect) else',
        'kind = ("harness_defect" if isinstance(e, SelectionFailure) else'),
    "N28 the first difference always at character 0 (K5)": (
        "i = next((k for k, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))", "i = 0"),
    "N29 a record that is not an object not named as such": (
        "    if not isinstance(record, Mapping):\n        return", "    if False:\n        return"),
    # added after the fix-check (research/review/c05/session07-fixcheck/FINDINGS_code.md, L1 to L7)
    "N30 a value without a canonical form counted as the same (L6, its M1)": (
        "    except (TypeError, ValueError, RecursionError):\n        return False",
        "    except (TypeError, ValueError, RecursionError):\n        return True"),
    "N31 HarnessDefect a subclass of SelectionFailure (L6, its M2)": (
        "class HarnessDefect(ValueError):", "class HarnessDefect(SelectionFailure):"),
    "N32 an unreadable file raises OSError (L2)": (
        "    except OSError as e:\n        raise ValueError(f\"{path}: {e.strerror or e}\") from None",
        "    except ZeroDivisionError as e:\n        raise ValueError(f\"{path}: {e.strerror or e}\") from None"),
    "N33 check reads its SFS without the strict reader (L3)": (
        "            doc = _read_json(args.sfs)\n            context = load_context",
        "            doc = json.loads(Path(args.sfs).read_text(encoding=\"utf-8\"))\n            context = load_context"),
    "N34 manifest --verify reads without the strict reader (L3)": (
        "verify_manifest(args.root, _read_json(args.verify), args.expect)",
        "verify_manifest(args.root, json.loads(Path(args.verify).read_text(encoding=\"utf-8\")), args.expect)"),
    "N35 a missing intent left to the SFS checks (L1)": (
        "    if not isinstance(written, str):\n        return", "    if False:\n        return"),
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
        continue
    exec(compile(SRC.replace(old, new), H.__file__, "exec"), H.__dict__)
    try:
        n, bad = run()
    finally:
        exec(compile(SRC, H.__file__, "exec"), H.__dict__)
    if not bad:
        survivors.append(name)
    print(f"{name}: ran {n}, failing tests {bad if bad else 'NONE (mutant survives)'}")
n, bad = run()
print(f"restored: ran {n}, failing {bad}")
print(f"survivors: {len(survivors)} of {len(MUTANTS)}: {survivors}")
print("MUT_DONE")
