"""J3 negative control: mutate the JS port (extension/det_v2p.js) in separate copies and run the
parity test on each. Reviewer script (js-browser, Cycle 05). Reads the clean archive of bf3ad7f,
writes only under $TMPDIR/c05rev-js-browser/mut/.

Usage: python3 mutants_js.py  (env NODE, JSC optional; defaults below)
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

TMP = Path(os.environ.get("TMPDIR", "/tmp/claude-501"))
TREE = TMP / "c05rev-js-browser" / "tree"
MUT = TMP / "c05rev-js-browser" / "mut"
NODE = os.environ.get("NODE", "/private/tmp/claude-501/-Users-user-Think-Before-Speak/"
                      "06973bac-e110-4601-adb4-f38e456658af/scratchpad/node/node-v24.22.2-darwin-x64/bin/node")
JSC = os.environ.get("JSC", "/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc")
TARGET = "extension/det_v2p.js"

MUTANTS = [
    ("M0_control", None, None),
    ("M1_split_no_question_mark", 'isIn(t[i - 1], ".!?")', 'isIn(t[i - 1], ".!")'),
    ("M2_no_opening_pronoun", "if (i === 0) openingPronoun(c, s, fullText);", "/* M2 removed */"),
    ("M3_overlap_boundary", "i === sentIdx && start < e && end > s", "i === sentIdx && start <= e && end >= s"),
    ("M4_limit_window_6_to_5", "if (quantityNear(toks, st, en, 3, 6)) continue;",
     "if (quantityNear(toks, st, en, 3, 5)) continue;"),
    ("M5_vq_lookback_2_to_1", "toks.slice(Math.max(0, idx[0] - 2), idx[0])", "toks.slice(Math.max(0, idx[0] - 1), idx[0])"),
    ("M6_percent_not_quantity", 'S.NUMBER_WORDS.has(low) || tok === "%" || ', "S.NUMBER_WORDS.has(low) || "),
    ("M7_better_yet_exception", 'nxt === "yet" || nxt === "off"', 'nxt === "off"'),
    ("M8_questions_no_dedupe", "if (!questions.includes(a.question)) questions.push(a.question);",
     "questions.push(a.question);"),
    ("M9_goal_verbs_always", 'if (c.has("vague", i)) return;', "/* M9 removed */"),
]


def run(engine, cwd):
    args = [engine] + (["-m"] if Path(engine).name == "jsc" else []) + ["tests/js/det_v2p_parity.js"]
    p = subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=120)
    lines = p.stdout.strip().splitlines() or [""]
    return p.returncode, lines[-1], sum(1 for x in lines if x.startswith("DIFF "))


def main():
    if MUT.exists():
        shutil.rmtree(MUT)
    MUT.mkdir(parents=True)
    print(f"tree={TREE}")
    print(f"node={NODE}")
    print(f"jsc={JSC}")
    for name, old, new in MUTANTS:
        d = MUT / name
        shutil.copytree(TREE / "extension", d / "extension")
        shutil.copytree(TREE / "tests" / "js", d / "tests" / "js")
        f = d / TARGET
        src = f.read_text(encoding="utf-8")
        if old is not None:
            n = src.count(old)
            if n != 1:
                print(f"{name}: pattern occurs {n} times, mutant not applied")
                continue
            f.write_text(src.replace(old, new), encoding="utf-8")
        changed = f.read_text(encoding="utf-8") != (TREE / TARGET).read_text(encoding="utf-8")
        for label, eng in (("node", NODE), ("jsc", JSC)):
            rc, last, diffs = run(eng, d)
            print(f"{name} [{label}] changed={changed} exit={rc} diffs_printed={diffs} last={last!r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
