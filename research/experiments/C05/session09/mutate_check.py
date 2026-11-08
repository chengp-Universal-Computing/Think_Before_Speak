"""Session 9: mutants of the code runner session 9 changed for the vnext-infra review
(research/review/c05/vnext-infra/REVIEW.md, F1, F3 to F6 and F8) and of the review's surviving
mutants M8, M18 and R2. After session 7's mutate_check.py: each mutant is applied in memory only.
For research/benchmarks/selected_fact_set.py and vnext_harness.py, the mutated source is exec'd
into the imported module, both test modules run, and the original source is exec'd back. For
tbs/packet02.py (R2) only the one mutated function is exec'd into the module and the original
function object is put back. No file on disk is written.

    python3 -B research/experiments/C05/session09/mutate_check.py
"""
import contextlib
import inspect
import io
import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..")))

import research.benchmarks.selected_fact_set as S  # noqa: E402
import research.benchmarks.vnext_harness as H  # noqa: E402
import tbs.packet02 as P  # noqa: E402
import tests.test_selected_fact_set as T1  # noqa: E402
import tests.test_vnext_harness as T2  # noqa: E402

SRC = {"S": open(S.__file__, encoding="utf-8").read(), "H": open(H.__file__, encoding="utf-8").read()}
MOD = {"S": S, "H": H}

MUTANTS = {
    # F1: the markdown read-back
    "P1 identity skips the markdown read-back (F1)": ("S",
        '             ("D markdown", parse_markdown(packet_markdown, doc["hash"]), []))', "             )"),
    "P2 identity does not pass the packet's hash": ("S",
        'parse_markdown(packet_markdown, doc["hash"])', "parse_markdown(packet_markdown)"),
    "P3 the hash line's value not compared": ("S",
        "if packet_hash is not None and shown.group(1) != packet_hash:", "if False:"),
    "P4 a missing fact's question not taken from the Clarify list": ("S",
        "            facts[labels[label]][5] = q", "            pass"),
    "P5 the status line not compared with the Clarify section": ("S",
        'if (status == "needs_clarification") != clarify:', "if False:"),
    "P6 the Clarify order and repeats not checked": ("S",
        "if len(set(asked)) != len(asked) or order != sorted(order):", "if False:"),
    "P7 the kind not checked against the role": ("S",
        'if role not in ROLES or status_of is None or kind != ("constraint" if role == "constraint"',
        'if role not in ROLES or status_of is None or False and ("constraint" if role == "constraint"'),
    "P8 an empty name accepted": ("S",
        'if not heading.startswith("### ") or not name:', 'if not heading.startswith("### "):'),
    "P9 the heading's ### not checked": ("S",
        'if not heading.startswith("### ") or not name:', "if not name:"),
    "P10 the markdown's final newline not checked": ("S",
        '        probs.append("the markdown must end with exactly one newline")', "        pass"),
    "P11 the blank line after the hash line not checked": ("S",
        'if lines[1:2] != [""] or status is None or shown is None or lines[4:5] != [""]:',
        'if lines[1:2] != [""] or status is None or shown is None:'),
    "P12 the heading's name always read as the key": ("S",
        '"" if name == f"fact {n}" else name, status_of', "name, status_of"),
    "P13 a certainty line other than uncertain accepted": ("S",
        "uncertain = attrs[0] == _MD_CERTAINTY", 'uncertain = attrs[0].startswith("- certainty: ")'),
    "P14 a question for a concept not read accepted silently": ("S",
        '            probs.append(f"the Clarify section names {label}, which is not a concept read here")',
        "            pass"),
    "P15 a malformed Clarify line accepted silently": ("S",
        """                probs.append(f"line {i + 1} is not a '- [fN] question' line: {lines[i][:60]!r}")""",
        "                pass"),
    "P16 an attribute block of another length accepted": ("S",
        "if len(rest) == 2 and rest[0].startswith(_MD_ROLE)", "if len(rest) >= 2 and rest[0].startswith(_MD_ROLE)"),
    "P17 parse_prose's final newline not checked (session 5's M1, whose snippet now occurs twice)": ("S",
        '        probs.append("the text must end with exactly one newline")', "        pass"),
    "P18 parse_packet's sender and receiver check off (session 5's M19)": ("S",
        '    if doc["sender"] or doc["receiver"]:', "    if False:"),
    # added after the fix check (research/review/c05/vnext-infra-fixes/), after its mutants O1 to O15
    "P19 the blank line after the title not checked (its O1)": ("S",
        'if lines[1:2] != [""] or status is None', "if status is None"),
    "P20 an empty Clarify section accepted (its O2)": ("S",
        '            probs.append("the Clarify section lists no question")', "            pass"),
    "P21 any name starting 'fact ' read as no key (its O3)": ("S",
        '"" if name == f"fact {n}" else name, status_of', '"" if name.startswith("fact ") else name, status_of'),
    "P22 the status line's prefix not checked (its O9)": ("S",
        "status = MD_STATUS.get(lines[2]) if len(lines) > 2 else None",
        'status = MD_STATUS.get("- status: " + lines[2].split(": ", 1)[-1]) if len(lines) > 2 else None'),
    "P23 the role line's prefix not checked (its O10)": ("S",
        "if len(rest) == 2 and rest[0].startswith(_MD_ROLE) and rest[1].startswith(_MD_STATUS_WORDS):",
        "if len(rest) == 2 and rest[1].startswith(_MD_STATUS_WORDS):"),
    "P24 repeated Clarify questions not checked": ("S",
        "if len(set(asked)) != len(asked) or order != sorted(order):", "if order != sorted(order):"),
    "P25 a Clarify label converted with int() (the fix check's totality failure)": ("S",
        "order = [known[label] for label in asked if label in known]", "order = [int(label[1:]) for label in asked]"),
    "W3 word characters: letters, numbers and Mn marks only (its O13)": ("S",
        'return unicodedata.category(ch)[0] in "LMN"',
        'return unicodedata.category(ch)[0] in "LN" or unicodedata.category(ch) == "Mn"'),
    "W4 the before-boundary ignores the value's first character (its O5)": ("S",
        "before_ok = start == 0 or not (_word_char(text[start - 1]) and _word_char(value[0]))",
        "before_ok = start == 0 or not _word_char(text[start - 1])"),
    "P26 the status attribute line's prefix not checked (its O9)": ("S",
        "if len(rest) == 2 and rest[0].startswith(_MD_ROLE) and rest[1].startswith(_MD_STATUS_WORDS):",
        "if len(rest) == 2 and rest[0].startswith(_MD_ROLE):"),
    "P27 parse_packet catches only PacketError (narrow check FY1)": ("S",
        "    except (ValueError, RecursionError) as e:   # PacketError is a ValueError",
        "    except packet02.PacketError as e:   # PacketError is a ValueError"),
    # F8: whole tokens
    "W1 the old rule: str.isalnum (F8)": ("S",
        'return unicodedata.category(ch)[0] in "LMN"', "return ch.isalnum()"),
    "W2 combining marks not word characters": ("S",
        'return unicodedata.category(ch)[0] in "LMN"', 'return unicodedata.category(ch)[0] in "LN"'),
    # the review's survivors
    "M8 a missing fact counts as grounding (review F5)": ("S",
        'memo[n] = f["role"] != "missing" and bool(', "memo[n] = bool("),
    "M18 special files accepted (review F5)": ("H", "if not p.is_file():", "if False:"),
    # F3 and F6
    "T1 a task id that is not a slug passes to the SFS checks (F3)": ("H",
        "    if not is_slug(task_id):\n        raise HarnessDefect", "    if False:\n        raise HarnessDefect"),
    "C1 assemble does not check the context (F6)": ("H",
        "    p = context_problem(context)\n    if p:\n        raise HarnessDefect(p)", "    pass"),
    "C2 document ids not checked in context_problem": ("H",
        "        p = sfs_mod.text_problem(d)\n        if p:", "        p = sfs_mod.text_problem(d)\n        if False:"),
    "C3 a document that is not text accepted": ("H",
        "        if not isinstance(context[d], str):", "        if False:"),
    "C4 load_context does not check document ids": ("H",
        "        p = sfs_mod.text_problem(rel)\n        if p:", "        p = sfs_mod.text_problem(rel)\n        if False:"),
    "C5 arm A keeps trailing newlines (the documented rstrip removed)": ("H",
        'context[d].rstrip("\\n"))', "context[d])"),
    # F4
    "F1 manifest --expect without --verify accepted (F4)": ("H",
        "if args.verify is None and args.expect is not None:", "if False:"),
    "F2 manifest make mode raises (F4)": ("H",
        "        made = dataset_manifest(args.root)\n    except (OSError, ValueError) as e:",
        "        made = dataset_manifest(args.root)\n    except ZeroDivisionError as e:"),
    "T2 the task id checked after the intent and the context (its O7)": ("H",
        "    if not is_slug(task_id):\n        raise HarnessDefect(f\"the task id {task_id!r} is not a slug\")\n"
        "    p = sfs_mod.text_problem(intent)\n    if p:\n        raise HarnessDefect(f\"the frozen intent {p}\")\n",
        "    p = sfs_mod.text_problem(intent)\n    if p:\n        raise HarnessDefect(f\"the frozen intent {p}\")\n"
        "    if not is_slug(task_id):\n        raise HarnessDefect(f\"the task id {task_id!r} is not a slug\")\n"),
    "F3 manifest make mode catches ValueError only (its O6)": ("H",
        "        made = dataset_manifest(args.root)\n    except (OSError, ValueError) as e:",
        "        made = dataset_manifest(args.root)\n    except ValueError as e:"),
    "F4 manifest --expect checked by truthiness (its O15)": ("H",
        "if args.verify is None and args.expect is not None:", "if args.verify is None and args.expect:"),
    "F5 manifest --verify '' taken as make mode again (its FX3)": ("H",
        "    if args.verify is not None:      # so", "    if args.verify:      # so"),
}

R2 = ("R2 the markdown drops the certainty attribute (review F5; tbs/packet02.py _concept_lines)",
      '            lines.append(f"- {k}: {_text(v, text)}")',
      '            if k != "certainty":\n                lines.append(f"- {k}: {_text(v, text)}")')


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
for name, (which, old, new) in MUTANTS.items():
    src, mod = SRC[which], MOD[which]
    if src.count(old) != 1:
        print(f"{name}: SNIPPET NOT FOUND EXACTLY ONCE ({src.count(old)})")
        survivors.append(name + " (not applied)")
        continue
    exec(compile(src.replace(old, new), mod.__file__, "exec"), mod.__dict__)
    try:
        n, bad = run()
    finally:
        exec(compile(src, mod.__file__, "exec"), mod.__dict__)
    if not bad:
        survivors.append(name)
    print(f"{name}: ran {n}, failing tests {bad if bad else 'NONE (mutant survives)'}")

name, old, new = R2
original = P._concept_lines
fsrc = inspect.getsource(original)
if fsrc.count(old) != 1:
    print(f"{name}: SNIPPET NOT FOUND EXACTLY ONCE ({fsrc.count(old)})")
    survivors.append(name + " (not applied)")
else:
    exec(compile(fsrc.replace(old, new), P.__file__, "exec"), P.__dict__)
    try:
        n, bad = run()
    finally:
        P._concept_lines = original
    if not bad:
        survivors.append(name)
    print(f"{name}: ran {n}, failing tests {bad if bad else 'NONE (mutant survives)'}")

n, bad = run()
print(f"restored: ran {n}, failing {bad}")
print("packet02._concept_lines restored:", P._concept_lines is original)
total = len(MUTANTS) + 1
print(f"survivors: {len(survivors)} of {total}: {survivors}")
print("MUT_DONE")
