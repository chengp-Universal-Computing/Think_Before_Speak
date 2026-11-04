"""EXP-0031: mutation check of the standing measure's and the stale check's tests.

Each mutation is a one-place source change to research/experiments/exp_0031_standing.py or
research/experiments/exp_0031_stale_check.py. The matching test module runs against each mutant in a
fresh interpreter; a mutation is killed when at least one test fails or errors. The unmutated
modules must pass. The list includes the 20 standing and 9 stale-check mutants an independent review
wrote (session 36), adapted to the code as revised after that review.

    python3 -m research.experiments.exp_0031_mutations
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

STANDING = [
    ("near ratio 0.99", "NEAR_RATIO = 0.8", "NEAR_RATIO = 0.99"),
    ("near minimum length 0", "NEAR_MIN_CHARS = 40", "NEAR_MIN_CHARS = 0"),
    ("ratio > instead of >=", "and sm.ratio() >= NEAR_RATIO", "and sm.ratio() > NEAR_RATIO"),
    ("earlier-line length filter removed", "pool = [p for p in prev if len(p) >= NEAR_MIN_CHARS]", "pool = list(prev)"),
    ("later-line length check removed", "    if len(line) < NEAR_MIN_CHARS:\n        return False",
     "    if False:\n        return False"),
    ("later-line length off by one", "if len(line) < NEAR_MIN_CHARS:", "if len(line) <= NEAR_MIN_CHARS:"),
    ("earlier-line length off by one", "if len(p) >= NEAR_MIN_CHARS]", "if len(p) > NEAR_MIN_CHARS]"),
    ("autojunk left on", "difflib.SequenceMatcher(None, autojunk=False)", "difflib.SequenceMatcher(None)"),
    ("near checked before verbatim",
     'cls = "verbatim" if line in prev_set else "near" if is_near(line, pool, sm) else "new"',
     'cls = "near" if is_near(line, pool, sm) else "verbatim" if line in prev_set else "new"'),
    ("shares by line count, not characters", 'out[f"{k}_share"] = round(chars / total, 4) if total else None',
     'out[f"{k}_share"] = round(units / out["units"], 4) if total else None'),
    ("near tests only the first earlier line", "            return True\n    return False",
     "            return True\n        return False\n    return False"),
    ("ratio argument order swapped", "    sm.set_seq2(line)\n    for earlier in pool:\n        sm.set_seq1(earlier)",
     "    sm.set_seq1(line)\n    for earlier in pool:\n        sm.set_seq2(earlier)"),
    ("quick_ratio only, full ratio skipped",
     " and sm.quick_ratio() >= NEAR_RATIO and sm.ratio() >= NEAR_RATIO:", " and sm.quick_ratio() >= NEAR_RATIO:"),
    ("verbatim never detected", 'cls = "verbatim" if line in prev_set else', 'cls = "verbatim" if False else'),
    ("lines not normalized", "(norm(raw) for raw in text.splitlines())", "(raw for raw in text.splitlines())"),
    ("section lines not normalized", "        line = norm(raw)\n        if line and key", "        line = raw\n        if line and key"),
    ("heading needs no space", r'ATX = re.compile(r"^ {0,3}(#{1,6})(?=[ \t]|$)(.*)$")',
     r'ATX = re.compile(r"^ {0,3}(#{1,6})(.*)$")'),
    ("any number of #", r'ATX = re.compile(r"^ {0,3}(#{1,6})', r'ATX = re.compile(r"^ {0,3}(#+)'),
    ("heading indentation unlimited", r'ATX = re.compile(r"^ {0,3}(', r'ATX = re.compile(r"^ *('),
    ("closing # sequence kept in the key", 'norm(CLOSING.sub("", heading))', "norm(heading)"),
    ("duplicate keys: last wins", "prev.setdefault(key, set()).add(lines)", "prev[key] = {lines}"),
    ("fence indentation ignored", r'FENCE_OPEN = re.compile(r"^ {0,3}(', r'FENCE_OPEN = re.compile(r"^('),
    ("inline code span opens a fence", 'if run[0] == "`" and "`" in info:', "if False:"),
    ("tilde fences ignored", r'FENCE_OPEN = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")',
     r'FENCE_OPEN = re.compile(r"^ {0,3}(`{3,})(.*)$")'),
    ("a fence closes on the other character", "return bool(m) and m.group(1)[0] == char and", "return bool(m) and"),
    ("a fence closes on a shorter run", "and len(m.group(1)) >= length", "and True"),
    ("key is the last backticked token", "ticked = TICKED.search(heading)",
     "ticked = ([*TICKED.finditer(heading)] or [None])[-1]"),
    ("text before the first heading kept as a section", "    key: str | None = None\n",
     '    key: str | None = "(preamble)"\n'),
    ("heading line left out of its section", "            key, body = heading_key(heading), []\n",
     "            key, body = heading_key(heading), []\n            continue\n"),
    ("fence lines dropped from sections", "            if opened:\n                fence = opened\n",
     "            if opened:\n                fence = opened\n                continue\n"),
    ("changed counted as unchanged", '"changed" if key in prev else "new"', '"unchanged" if key in prev else "new"'),
    ("previous section not flushed at a heading", "            if key is not None:\n                out.append((key, body))\n",
     "            pass\n"),
    ("mode from the prompt, not the ledger", '"mode": ledger[n]["mode"]', '"mode": prompt_mode'),
    ("pair available when only the earlier text exists", '"available": ta is not None and tb is not None',
     '"available": ta is not None'),
    ("last same-mode pair dropped", "for i in range(len(s) - 1)]", "for i in range(len(s) - 2)]"),
    ("table not safe for missing shares", 'return "-" if x is None else f"{x:.3f}"', 'return f"{x:.3f}"'),
]

STALE = [
    ("fresh ignores the sender's intents", '"fresh": got is not None and got in intents,', '"fresh": got is not None,'),
    ("shlex failure not caught",
     "            try:\n                tokens = shlex.split(cmd[m.end():])\n            except ValueError:\n                continue\n",
     "            tokens = shlex.split(cmd[m.end():])\n"),
    ("compose without a word boundary", r'COMPOSE = re.compile(r"\bcompose\s+")', r'COMPOSE = re.compile(r"compose\s*")'),
    ("bare python not matched", r'HELPER = re.compile(r"python3?\s+', r'HELPER = re.compile(r"python3\s+'),
    ("nested INTENT ignored", "for node in ast.walk(tree):", "for node in tree.body:"),
    ("non-string INTENT accepted", "            if isinstance(value, str):\n", "            if True:\n"),
    ("literal_eval errors other than ValueError not caught",
     "except (ValueError, TypeError, SyntaxError, MemoryError, RecursionError):", "except ValueError:"),
    ("every session checked, not only tbs", 'if ledger[n]["mode"] != "tbs":', "if False:"),
    ("sender is n - 2", "sender_rows = rows_for(repo, transcripts, n - 1)", "sender_rows = rows_for(repo, transcripts, n - 2)"),
    ("title intent taken from any line", "first = handoff.splitlines()[0]",
     "first = next((x for x in handoff.splitlines() if x.startswith(TITLE)), '')"),
]

TARGETS = [
    ("research.experiments.exp_0031_standing", REPO / "research/experiments/exp_0031_standing.py",
     "tests.test_exp_0031_standing", STANDING),
    ("research.experiments.exp_0031_stale_check", REPO / "research/experiments/exp_0031_stale_check.py",
     "tests.test_exp_0031_stale_check", STALE),
]

RUNNER = """
import sys, unittest, importlib.util
name, path, tests = sys.argv[1], sys.argv[2], sys.argv[3]
spec = importlib.util.spec_from_file_location(name, path)
mod = importlib.util.module_from_spec(spec)
sys.modules[name] = mod
spec.loader.exec_module(mod)
import research.experiments as pkg
setattr(pkg, name.rsplit(".", 1)[1], mod)
suite = unittest.defaultTestLoader.loadTestsFromName(tests)
res = unittest.TextTestRunner(stream=open("/dev/null", "w"), verbosity=0).run(suite)
print(res.testsRun, len(res.failures), len(res.errors))
"""


def run(name: str, source_text: str, tests: str) -> tuple[int, int, int, str | None]:
    """(tests run, failures, errors, load error). A mutant whose module or test module cannot even
    be loaded counts as one error, with the last line of its traceback."""
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / (name.rsplit(".", 1)[1] + ".py")
        path.write_text(source_text, encoding="utf-8")
        proc = subprocess.run([sys.executable, "-c", RUNNER, name, str(path), tests], cwd=REPO,
                              capture_output=True, text=True, timeout=300)
        out = proc.stdout.split()
        if proc.returncode != 0 or len(out) != 3:
            lines = proc.stderr.strip().splitlines()
            return 0, 0, 1, lines[-1] if lines else f"exit {proc.returncode}"
        return int(out[0]), int(out[1]), int(out[2]), None


def main() -> int:
    results: dict = {"targets": []}
    clean = True
    for name, source, tests, mutations in TARGETS:
        original = source.read_text(encoding="utf-8")
        ran, fails, errors, load_error = run(name, original, tests)
        clean = clean and fails + errors == 0
        target = {"module": name, "baseline": {"tests": ran, "failures": fails, "errors": errors,
                                               "load_error": load_error}, "mutations": []}
        for label, old, new in mutations:
            if original.count(old) != 1:
                target["mutations"].append({"name": label, "applied": False, "occurrences": original.count(old)})
                continue
            ran, fails, errors, load_error = run(name, original.replace(old, new), tests)
            target["mutations"].append({"name": label, "applied": True, "failures": fails, "errors": errors,
                                        "load_error": load_error, "killed": fails + errors > 0})
        killed = sum(1 for m in target["mutations"] if m.get("killed"))
        target["killed"] = f"{killed}/{len(mutations)}"
        results["targets"].append(target)
    print(json.dumps(results, indent=1))
    return 0 if clean else 1


if __name__ == "__main__":
    sys.exit(main())
