"""Reviewer's own mutants, applied on disk to a COPY of the tree (argv[1]), one at a time, each
restored afterwards; the two test modules run in a subprocess with -B."""
import re, subprocess, sys
from pathlib import Path
COPY = Path(sys.argv[1])
SFS = "research/benchmarks/selected_fact_set.py"
HAR = "research/benchmarks/vnext_harness.py"
M = [
 ("O1 the blank line after the title not checked", SFS,
  'if lines[1:2] != [""] or status is None or shown is None', 'if status is None or shown is None'),
 ("O2 an empty Clarify section accepted", SFS,
  '        if not questions:\n            probs.append("the Clarify section lists no question")',
  '        if False:\n            probs.append("the Clarify section lists no question")'),
 ("O3 any name starting 'fact ' read as no key", SFS,
  '"" if name == f"fact {n}" else name', '"" if name.startswith("fact ") else name'),
 ("O4 numbers not word characters", SFS,
  'return unicodedata.category(ch)[0] in "LMN"', 'return unicodedata.category(ch)[0] in "LM"'),
 ("O5 occurs ignores the value's first character", SFS,
  'before_ok = start == 0 or not (_word_char(text[start - 1]) and _word_char(value[0]))',
  'before_ok = start == 0 or not _word_char(text[start - 1])'),
 ("O6 manifest make mode catches ValueError only", HAR,
  '        made = dataset_manifest(args.root)\n    except (OSError, ValueError) as e:',
  '        made = dataset_manifest(args.root)\n    except ValueError as e:'),
 ("O7 the task id checked after the intent and context (not first)", HAR,
  '    if not is_slug(task_id):\n        raise HarnessDefect(f"the task id {task_id!r} is not a slug")\n    p = sfs_mod.text_problem(intent)',
  '    p = sfs_mod.text_problem(intent)'),
 ("O8 identity reads back the canonical markdown, not the delivered one", SFS,
  'parse_markdown(packet_markdown, doc["hash"])', 'parse_markdown(markdown, doc["hash"])'),
 ("O9 the status line's prefix not checked", SFS,
  ' and rest[1].startswith(_MD_STATUS_WORDS):', ':'),
 ("O10 the role line's prefix not checked", SFS,
  'rest[0].startswith(_MD_ROLE) and rest[1]', 'rest[1]'),
 ("O11 the title's prefix not checked", SFS,
  'if not lines[0].startswith(MD_TITLE) or lines[0] == MD_TITLE:', 'if lines[0] == MD_TITLE:'),
 ("O12 context_problem refuses only LF in ids", HAR,
  '        p = sfs_mod.text_problem(d)\n        if p:\n            return f"the document id',
  '        p = "contains a line break" if "\\n" in str(d) else ""\n        if p:\n            return f"the document id'),
 ("O13 word characters: letters, numbers and Mn marks only (not Mc, Me)", SFS,
  'return unicodedata.category(ch)[0] in "LMN"', 'return unicodedata.category(ch)[0] in "LN" or unicodedata.category(ch) == "Mn"'),
 ("O14 parse_markdown no longer refuses a non-string", SFS,
  '    if not isinstance(text, str):\n        return "", [], ["the markdown is not text"]\n', ''),
 ("O15 manifest --expect check by truthiness", HAR,
  'if args.verify is None and args.expect is not None:', 'if args.verify is None and args.expect:'),
]
def run():
    p = subprocess.run([sys.executable, "-B", "-m", "unittest", "tests.test_selected_fact_set", "tests.test_vnext_harness"],
                       cwd=COPY, capture_output=True, text=True, timeout=300)
    ran = re.search(r"Ran (\d+) tests", p.stderr)
    bad = sorted(set(re.findall(r"^(?:FAIL|ERROR): (\S+)", p.stderr, re.M)))
    return p.returncode, ran.group(1) if ran else "?", bad
print("baseline:", run(), flush=True)
surv = []
for name, rel, old, new in M:
    f = COPY / rel
    src = f.read_text(encoding="utf-8")
    if src.count(old) != 1:
        print(f"{name}: SNIPPET FOUND {src.count(old)} TIMES, not applied", flush=True); surv.append(name + " (not applied)"); continue
    if name.startswith("O7"):
        mutated = src.replace(old, new).replace("    if isinstance(sfs, Mapping):\n        p = _driver_problem",
            '    if not is_slug(task_id):\n        raise HarnessDefect(f"the task id {task_id!r} is not a slug")\n    if isinstance(sfs, Mapping):\n        p = _driver_problem')
    else:
        mutated = src.replace(old, new)
    f.write_text(mutated, encoding="utf-8")
    try:
        code, ran, bad = run()
    finally:
        f.write_text(src, encoding="utf-8")
    if not bad:
        surv.append(name)
    print(f"{name}: exit {code}, ran {ran}, failing {bad if bad else 'NONE (survives)'}", flush=True)
print("restored baseline:", run())
print(f"survivors: {len(surv)} of {len(M)}: {surv}")
print("OWN_DONE")
