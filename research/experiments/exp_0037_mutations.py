"""EXP-0037: are the reproduction harness's tests vacuous? Undo each review fix in a copy and rerun.

    python3 -m research.experiments.exp_0037_mutations

Each mutation copies ``research/``, ``tbs/``, ``docs/`` and ``tests/`` to a temporary directory,
replaces one piece of ``research/reproduce/__init__.py`` (or of the registry) with what the review
found wrong, runs ``python3 -m unittest tests.test_reproduce`` there, and prints whether the tests
failed. A mutation the tests do not catch is printed as ``SURVIVED``. Nothing in the working tree
is changed.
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
     "    if case.needs_local and not local:\n        return Result(case, LOCAL)\n",
     "    if case.needs_local and not local:\n        return Result(case, LOCAL)\n"
     "    missing = [rel for rel in case.committed() if not (root / rel).is_file()]\n"
     "    if missing:\n        return Result(case, MISSING, \", \".join(missing))\n"),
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
     'stdout=_x("EXP-0027/mutations"), facts=EXP27_TABLE,',
     'stdout=_x("EXP-0027/mutations"), facts=(),'),
    ("V14", "decode with errors='replace'",
     'return data.decode("utf-8", "surrogateescape")',
     'return data.decode("utf-8", "replace")'),
    ("V9", "capture runs in the real tree (no sandbox copy)",
     "        if case.sandbox:\n            cwd = tmp / \"tree\"\n            _copy_tree(root, cwd)\n"
     "        out_path = tmp / \"out\" if OUT in case.args else None\n        try:",
     "        if False:\n            cwd = tmp / \"tree\"\n            _copy_tree(root, cwd)\n"
     "        out_path = tmp / \"out\" if OUT in case.args else None\n        try:"),
    ("V10", "the EXP-0036/h02-k6 quote read with '...' as a wildcard",
     "quotes=((REC[36], 49, 55, False),)", "quotes=((REC[36], 49, 55, True),)"),
)


def applicable(text: str) -> list[str]:
    """Each mutation's id and whether its old text occurs exactly once (for the tests)."""
    return [f"{i}:{text.count(old)}" for i, (_, _, old, _) in enumerate(MUTATIONS)]


def run_one(old: str, new: str) -> tuple[bool, str]:
    with tempfile.TemporaryDirectory(prefix="tbs-mut-") as tmp:
        copy = Path(tmp)
        for d in ("research", "tbs", "docs", "tests"):
            shutil.copytree(ROOT / d, copy / d, ignore=shutil.ignore_patterns("__pycache__"))
        path = copy / TARGET
        text = path.read_text(encoding="utf-8")
        if text.count(old) != 1:
            return False, f"not applicable ({text.count(old)} matches)"
        path.write_text(text.replace(old, new), encoding="utf-8")
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        cp = subprocess.run([sys.executable, "-m", "unittest", "tests.test_reproduce"], cwd=copy,
                            capture_output=True, text=True, env=env, timeout=900)
        tail = [x for x in cp.stderr.splitlines() if x.startswith(("FAILED", "OK", "Ran"))]
        failing = sorted(set(re.findall(r"^(?:FAIL|ERROR): (\w+)", cp.stderr, flags=re.M)))
        return cp.returncode != 0, " ".join(tail) + (f" [{', '.join(failing)}]" if failing else "")


def main() -> int:
    survived = 0
    for finding, what, old, new in MUTATIONS:
        caught, detail = run_one(old, new)
        survived += not caught
        print(f"{finding:<4} {'caught  ' if caught else 'SURVIVED'} {what}: {detail}")
    print(f"{len(MUTATIONS)} mutations, {len(MUTATIONS) - survived} caught, {survived} survived")
    return 1 if survived else 0


if __name__ == "__main__":
    raise SystemExit(main())
