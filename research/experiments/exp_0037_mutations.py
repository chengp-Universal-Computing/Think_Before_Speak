"""EXP-0037: are the reproduction harness's tests vacuous? Undo each review fix in a copy and rerun.

    python3 -m research.experiments.exp_0037_mutations

Each mutation copies ``research/``, ``tbs/``, ``docs/``, ``tests/`` and ``reports/`` to a temporary directory,
replaces one piece of ``research/reproduce/__init__.py`` (or of the registry) with what the review
found wrong, runs ``python3 -m unittest tests.test_reproduce`` there, and prints whether the tests
failed. ``TEST_MUTATIONS`` do the same to ``tests/test_reproduce.py``, for fixes made in the
tests' own rules (W4, W8). A mutation is ``caught`` only when the run fails a named test; a run
whose test module does not load, or that fails without naming a test, is ``INVALID`` (W15: any
non-zero exit used to count as caught), and one that passes is ``SURVIVED``. The unmutated copy
runs first as a control, and no mutant runs unless it passes (R9: with a failing baseline, every
mutant counted as caught). Nothing in the working tree is changed.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TARGET = "research/reproduce/__init__.py"
TESTS = "tests/test_reproduce.py"
LOAD_FAILURE = "unittest.loader._FailedTest"  # how unittest names a test module that did not import

# (review finding, what the mutation does, old text, new text); each old text occurs exactly once
MUTATIONS = (
    ("V4", "read the committed files after the driver has run, and skip the unchanged check",
     "    before = {rel: (root / rel).read_bytes() for rel in case.committed()}  # read before the driver runs\n"
     "    run = _execute(case, root, before)\n",
     "    run = _execute(case, root, {rel: (root / rel).read_bytes() for rel in case.committed()})\n"
     "    before = {rel: (root / rel).read_bytes() for rel in case.committed()}\n"),
    ("V5", "check needs_local before a missing committed file",
     "    missing = [rel for rel in case.committed() if not (root / rel).is_file()]\n"
     "    if missing:\n        return Result(case, MISSING, \", \".join(missing))\n"
     "    if case.unreproducible:\n        return Result(case, UNREPRODUCIBLE, case.unreproducible)\n"
     "    if case.needs_local and not local:\n        return Result(case, LOCAL)\n",
     "    if case.needs_local and not local:\n        return Result(case, LOCAL)\n"
     "    missing = [rel for rel in case.committed() if not (root / rel).is_file()]\n"
     "    if missing:\n        return Result(case, MISSING, \", \".join(missing))\n"
     "    if case.unreproducible:\n        return Result(case, UNREPRODUCIBLE, case.unreproducible)\n"),
    ("V3", "a GENERATOR_TIME mask that also hides the entries count",
     'GENERATOR_TIME = (r"(entries, )\\d+\\.\\d+ s$", r"\\1<seconds> s")',
     'GENERATOR_TIME = (r"\\d+ (entries, )\\d+\\.\\d+ s$", r"\\1<seconds> s")'),
    ("V3", "an ITEM_SECONDS mask that hides every number line",
     "ITEM_SECONDS = (r'^(   \"seconds\": )[0-9.eE+-]+(,?)$', r\"\\1<seconds>\\2\")",
     "ITEM_SECONDS = (r'^(\\s*\"\\w+\": )[0-9.eE+-]+(,?)$', r\"\\1<seconds>\\2\")"),
    ("V2", "a fact cited to the wrong record line",
     '(REC[31], 248, "runs 36 standing and 10 stale-check"',
     '(REC[31], 1, "runs 36 standing and 10 stale-check"'),
    ("V2", "a fact whose witness number is not in the capture",
     '(REC[29], 93, "22 shared cases mismatch", r"packet choice 9 removed: shared cases 22 mismatches")',
     '(REC[29], 93, "22 shared cases mismatch (19 before)", r"packet choice 9 removed: shared cases 22 mismatches")'),
    ("V1", "EXP-0027/mutations without its facts",
     'stdout=_x("EXP-0027/mutations"), facts=EXP27_TABLE + EXP27_NOW, counts=EXP27_REJECTS,',
     'stdout=_x("EXP-0027/mutations"), facts=(),'),
    ("V14", "decode with errors='replace'",
     'return data.decode("utf-8", "surrogateescape")',
     'return data.decode("utf-8", "replace")'),
    ("V9", "capture runs in the real tree (no sandbox copy)",
     "        if case.sandbox:\n            cwd = tmp / \"tree\"\n            _copy_tree(root, cwd)\n"
     "        out_path = tmp / \"out\" if OUT in case.args else None\n",
     "        if False:\n            cwd = tmp / \"tree\"\n            _copy_tree(root, cwd)\n"
     "        out_path = tmp / \"out\" if OUT in case.args else None\n"),
    ("V10", "the EXP-0036/h02-k6 quote read with '...' as a wildcard",
     "quotes=((REC[36], 49, 55, False),)", "quotes=((REC[36], 49, 55, True),)"),
    # session 49: the second review's W5, W9 and W10
    ("W5", "run_case does not report a change elsewhere in the tree",
     "    problems += changes\n    if case.stdout:", "    if case.stdout:"),
    ("W5", "capture does not check the rest of the tree",
     "    problems += changes\n    if case.out:", "    if case.out:"),
    ("W5", "the tree leaves out untracked files git does not ignore",
     '["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"]', '["git", "ls-files", "-z", "--cached"]'),
    ("W9", "check unreproducible before a missing committed file",
     "    missing = [rel for rel in case.committed() if not (root / rel).is_file()]\n"
     "    if missing:\n        return Result(case, MISSING, \", \".join(missing))\n"
     "    if case.unreproducible:\n        return Result(case, UNREPRODUCIBLE, case.unreproducible)\n",
     "    if case.unreproducible:\n        return Result(case, UNREPRODUCIBLE, case.unreproducible)\n"
     "    missing = [rel for rel in case.committed() if not (root / rel).is_file()]\n"
     "    if missing:\n        return Result(case, MISSING, \", \".join(missing))\n"),
    ("W10", "capture reads a committed file the driver deleted",
     "                 if not (root / rel).is_file() or (root / rel).read_bytes() != before[rel]]  # W10\n",
     "                 if (root / rel).read_bytes() != before[rel]]  # W10\n"),
    ("W11", "EXP-0031/mutations without its count of killed mutants",
     "counts=((REC[31], 249, \"It kills all 46\", r'\"killed\": true\\b', 46),\n", "counts=(\n"),
    ("W11", "EXP-0027/conformance without the counts that line 313's 'no mismatches' implies",
     "facts=COUNTS_312 + DERIVED_312 + (", "facts=COUNTS_312 + ("),
    ("W1", "call-costs over every experiment, not EXP-0034 and earlier",
     '("--through", "EXP-0034"), stdout=_x("call-costs"),', 'stdout=_x("call-costs"),'),
    # session 50: the second review's W7, W4 and V12 (W15: V12's fix had no test)
    ("W7", "uncommitted lists only the compared files and the drivers, as before",
     "        strict.update(inputs(c, root, memo, gone))\n",
     "        strict.update((*c.committed(), c.driver_file()))\n"),
    ("W7", "string constants that name a module are not followed",
     "        elif isinstance(node, ast.Constant) and isinstance(node.value, str):", "        elif False:"),
    ("W7", "a package __init__'s relative imports resolved as a module's",
     '    package = module.split(".") if path.name == "__init__.py" else module.split(".")[:-1]',
     '    package = module.split(".")[:-1]'),
    ("W7", "the packages on the way to a module are left out",
     "        for i in range(1, len(parts) + 1):  # importing a.b.c also runs a/__init__.py and a/b/__init__.py",
     "        for i in range(len(parts), len(parts) + 1):"),
    ("W7", "the records the links cite are left out",
     "    found.update(link[0] for link in (*case.quotes, *case.facts, *case.counts))", "    pass"),
    ("W7", "the arguments that are tree files are left out",
     "        if (root / arg).is_file():\n            found.add(Path(arg).as_posix())\n",
     "        if False:\n            found.add(Path(arg).as_posix())\n"),
    ("W4", "EXP-0031/mutations without the count of whole killed rows (a null load_error; applied)",
     '                 (REC[31], 249, "It kills all 46", WHOLE_ROW, 46),)),', "                 )),"),
    ("V12", "line 108's pattern requires 'with a budget 0' again",
     r'r"dev\.json arm 3: packets 2 load 2\b[^\n]*\ndev\.json arm 3L',
     r'r"dev\.json arm 3: packets 2 load 2 with a budget 0\ndev\.json arm 3L'),
    ("W12", "the unreproducible case's rerun figure no longer that of its output file",
     "(matched_sender_ratio_median 1.4409, ", "(matched_sender_ratio_median 1.44, "),
    ("W13", "EXP-0041/rev7's stdout capture without its quote",
     'stdout=_x("EXP-0041/rev7"), quotes=((REC[41], 128, 130, False),)),', 'stdout=_x("EXP-0041/rev7")),'),
    ("W13", "EXP-0040/sizes without its stdout capture",
     'out=f"{E}/EXP-0040/sizes.json", stdout=_x("EXP-0040/sizes"), quotes=((REC[40], 80, 83, False),)),',
     'out=f"{E}/EXP-0040/sizes.json"),'),
    # session 52: the third review's R1 to R3, R6 and R8
    ("R1", "the driver runs without the open hook",
     "capture_output=True, timeout=case.timeout, env=_env(hook_dir, log_dir))",
     "capture_output=True, timeout=case.timeout, env=_env())"),
    ("R1", "the hook records no module files at exit",
     "                    files.add(os.path.abspath(name))\n", "                    pass\n"),
    ("R1", "the records of the driver's child processes are dropped",
     '        driver = driver or record.get("ppid") == parent\n',
     '        driver = driver or record.get("ppid") == parent\n'
     '        if record.get("ppid") != parent:\n            continue\n'),
    ("R1", "the files a run opened are not checked",
     "        (local if c.needs_local else strict).update(opened.get(c.name) or ())\n", "        pass\n"),
    ("R2", "git status without --ignored",
     '"--untracked-files=all", "--ignored", "--"', '"--untracked-files=all", "--"'),
    ("R2", "an ignored file that a local case opened counts",
     "        elif path in strict:\n", "        else:\n"),
    ("R3", "inputs missing from the tree are dropped, as before",
     "    paths = sorted(strict | local)\n", "    paths = sorted(p for p in strict | local if (root / p).exists())\n"),
    ("R3", "a deleted tracked module is not followed",
     "        if path.is_file() or rel in gone:\n", "        if path.is_file():\n"),
    ("R6", "a module file before a package of the same name, as before",
     '    for path in (base / "__init__.py", base.parent / f"{base.name}.py"):',
     '    for path in (base.parent / f"{base.name}.py", base / "__init__.py"):'),
    ("R8", "git status read without -z (quoted paths)",
     '["status", "--porcelain", "-z",', '["status", "--porcelain",'),
    ("W11", "a whole killed row need not say it was applied (the third review's probe)",
     "WHOLE_ROW = (r'\"applied\": true,\\n +\"failures\": (?:", "WHOLE_ROW = (r'\"failures\": (?:"),
    # session 53: the fourth review's Q1, Q3, Q5 and Q6
    ("Q1", "a deletion staged with git rm is not followed, as before",
     "    deleted.update(p for p in (os.fsdecode(f) for f in at_head.split(b\"\\0\") if f)"
     " if not (root / p).exists())  # Q1\n", ""),
    ("Q3", "the hook records an open that only writes, as before",
     "                    return  # Q3: an open that only writes reads no input\n", "                    pass\n"),
    ("Q5", "a whole killed row may have 0 failures and 0 errors, as before",
     r'"failures": (?:[1-9]\d*,\n +"errors": \d+|\d+,\n +"errors": [1-9]\d*),', r'"failures": \d+,\n +"errors": \d+,'),
    ("Q6", "a tracked file the run tried to open after it was deleted is dropped, as before",
     "(os.path.lexists(path) and not os.path.isfile(path))", "not os.path.isfile(path)"),
    # session 59: the third review's R4
    ("R4", "a sandboxed driver's changes to other files of its copy are not checked, as before",
     "            run.copy_changes = copy_changes(copy_before, copy_state(cwd), case.sandbox)  # R4\n",
     "            pass\n"),
    # session 60: the loose links of W2 and W11's last probe
    ("W11", "EXP-0027/mutations without the link of its rows at 4 and 1 (the third review's probe)",
     'stdout=_x("EXP-0027/mutations"), facts=EXP27_TABLE + EXP27_NOW, counts=EXP27_REJECTS,',
     'stdout=_x("EXP-0027/mutations"), facts=EXP27_TABLE, counts=EXP27_REJECTS,'),
    ("W2", "EXP-0027/mutations without the count of its 54 reject lines",
     'stdout=_x("EXP-0027/mutations"), facts=EXP27_TABLE + EXP27_NOW, counts=EXP27_REJECTS,',
     'stdout=_x("EXP-0027/mutations"), facts=EXP27_TABLE + EXP27_NOW,'),
    # session 60: the fifth review's F3
    ("F3", "the copy's links are followed and its links to folders skipped, as before",
     "        for name in [d for d in dirnames if (here / d).is_symlink()] + filenames:  # F3: links to folders\n"
     "            p = here / name\n"
     "            try:\n"
     "                state[p.relative_to(root).as_posix()] = (\n"
     "                    f\"link {os.readlink(p)}\" if p.is_symlink()\n"
     "                    else hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else \"special file\")\n"
     "            except OSError as e:\n"
     "                state[p.relative_to(root).as_posix()] = f\"unreadable ({type(e).__name__})\"\n",
     "        for name in filenames:\n"
     "            p = here / name\n"
     "            state[p.relative_to(root).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()\n"),
    ("F3", "the copy's empty folders are not recorded, as before",
     "            state[here.relative_to(root).as_posix() + \"/\"] = \"empty directory\"  # F3\n",
     "            pass\n"),
)

# the same for the rules in the tests themselves (session 50); each old text occurs once in TESTS
TEST_MUTATIONS = (
    ("W8", "the number rule is a substring test again",
     "    return all(n in found for n in NUMBER.findall(witness))",
     "    return all(n in matched for n in NUMBER.findall(witness))"),
    ("W8", "the old number pattern, which takes a list's comma into the number",
     r'NUMBER = re.compile(r"(?<![\w.-])\d+(?:,\d{3})*(?:\.\d+)?(?![\w])")',
     r'NUMBER = re.compile(r"(?<![\w.-])\d[\d,]*(?:\.\d+)?(?![\w])")'),
    ("W4", "a number-free fact left out of the pinned list",
     "    (\"call-costs\", rp.REC[34], 908): \"the regex pins the audit's clean line\",\n", ""),
    # session 52: the third review's R7, and the W11 probes that still passed
    ("R7", "the fast real cases run on the live tree again",
     "                res = rp.run_case(case, root=copy)\n", "                res = rp.run_case(case)\n"),
    ("W11", "the conformance check compares only the mismatch list",
     '    return json.loads(text) == {"counts": want, "mismatches": []}\n',
     '    return json.loads(text)["mismatches"] == []\n'),
    ("W11", "EXP-0031's baselines are not checked",
     "    return len(targets) == 2 and all(", "    return True or all("),
    # session 60: the loose links of W1, W2 and W3
    ("W1", "call-costs' rows and total are not checked against the records",
     "    return all(checks)\n", "    return True\n"),
    ("W2", "EXP-0027/mutations' reject names are not checked against the conformance file",
     '    return "== reject reasons\\n" in text and names == [r["name"] for r in data["rejects"]]\n',
     "    return True\n"),
    ("W3", "the case writers' names are not checked against the conformance file",
     "    return [n for n in defined if n not in have]\n", "    return []\n"),
    # session 60: the fifth review's F1 and F2
    ("F1", "call-costs' Cycle 1 rows are not compared with tests/test_call_costs.py's table",
     "              {k: (r[0], r[4]) for k, r in rows.items() if k in CYCLE1} == CYCLE1,\n", ""),
    ("F1", "call-costs' row names and their order are not checked",
     '              names == sorted(CYCLE1) + ["EXP-0024", "EXP-0034", "total", "smoke"],\n', ""),
    ("F2", "EXP-0027/mutations' planted rows are not counted against the record's table",
     '    return len(section) == 2 and len(table) > 0 and len(section[1].strip("\\n").split("\\n")) == len(table)\n',
     "    return True\n"),
    ("F1", "call-costs' Cycle 1 rows are not summed against reports/CYCLE_01.md lines 143 and 144",
     "              [sum(rows[k][i] for k in CYCLE1 if k in rows) for i in range(4)] == cycle1,\n", ""),
    ("F5", "the sum through EXP-0024 is taken from the capture, not from EXP-0024 line 1275",
     '    calls_24, usd_24 = int(m.group(1).replace(",", "")), float(m.group(2))\n',
     '    calls_24 = sum(r[0] for k, r in rows.items() if k <= "EXP-0024")\n'
     '    usd_24 = sum(r[4] for k, r in rows.items() if k <= "EXP-0024")\n'),
    ("F8", "the reject section's header is not required",
     '    return "== reject reasons\\n" in text and names == [r["name"] for r in data["rejects"]]\n',
     '    return names == [r["name"] for r in data["rejects"]]\n'),
)


def applicable(text: str, mutations: tuple = MUTATIONS) -> list[str]:
    """Each mutation's id and whether its old text occurs exactly once (for the tests)."""
    return [f"{i}:{text.count(old)}" for i, (_, _, old, _) in enumerate(mutations)]


FIXTURES = {"setUpClass", "tearDownClass", "setUpModule", "tearDownModule"}  # R9: not tests


def verdict(returncode: int, stderr: str) -> tuple[str, list[str]]:
    """'caught' when the run failed a named test, 'survived' when it passed, and 'invalid' when it
    failed in another way: a test module that did not load, or no test named (W15; an error in a
    class or module fixture names no test, R9)."""
    failing = sorted(set(re.findall(r"^(?:FAIL|ERROR): (\w+)", stderr, flags=re.M)) - FIXTURES)
    if returncode == 0:
        return "survived", failing
    if LOAD_FAILURE in stderr or not failing:
        return "invalid", failing
    return "caught", failing


def run_one(old: str | None, new: str | None, target: str = TARGET) -> tuple[str, str]:
    """Run the tests in a copy with one mutation applied (none when ``old`` is None: the control)."""
    with tempfile.TemporaryDirectory(prefix="tbs-mut-") as tmp:
        copy = Path(tmp)
        for d in ("research", "tbs", "docs", "tests", "reports"):  # reports: CYCLE_01.md's totals (F1)
            shutil.copytree(ROOT / d, copy / d, ignore=shutil.ignore_patterns("__pycache__"))
        path = copy / target
        text = path.read_text(encoding="utf-8")
        if old is not None and text.count(old) != 1:
            return "invalid", f"not applicable ({text.count(old)} matches)"
        if old is not None:
            path.write_text(text.replace(old, new), encoding="utf-8")
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        try:
            cp = subprocess.run([sys.executable, "-m", "unittest", "tests.test_reproduce"], cwd=copy,
                                capture_output=True, text=True, env=env, timeout=900)
        except subprocess.TimeoutExpired:
            return "invalid", "timed out after 900 s"
        status, failing = verdict(cp.returncode, cp.stderr)
        tail = [x for x in cp.stderr.splitlines() if x.startswith(("FAILED", "OK", "Ran"))]
        return status, " ".join(tail) + (f" [{', '.join(failing)}]" if failing else "")


def main() -> int:
    """Exit 0 when every mutant is caught, 1 when one is not, and 2 when the unmutated copy (the
    control, run first) fails its tests, since then every mutant would count as caught (R9)."""
    control, detail = run_one(None, None)
    print(f"control  {'passes' if control == 'survived' else 'FAILS'} (the unmutated copy): {detail}")
    if control != "survived":
        print("no mutant run: the unmutated copy must pass its tests first")
        return 2
    rows = [(m, TARGET) for m in MUTATIONS] + [(m, TESTS) for m in TEST_MUTATIONS]
    counts = {"caught": 0, "survived": 0, "invalid": 0}
    for (finding, what, old, new), target in rows:
        status, detail = run_one(old, new, target)
        counts[status] += 1
        label = {"caught": "caught  ", "survived": "SURVIVED", "invalid": "INVALID "}[status]
        where = " (in the tests)" if target == TESTS else ""
        print(f"{finding:<4} {label} {what}{where}: {detail}")
    print(f"{len(rows)} mutations, {counts['caught']} caught, {counts['survived']} survived, "
          f"{counts['invalid']} invalid")
    return 0 if counts["caught"] == len(rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
