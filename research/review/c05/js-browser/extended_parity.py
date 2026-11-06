"""J3 follow-up: are the mutants that survive the committed 415-case fixture real (non-equivalent)?

Builds a larger case set with exp_0026's own generators (new seed) plus hand-written witnesses,
computes Python det_v2p's output for each, writes it in the committed fixture's format into each
mutant copy made by mutants_js.py (and into an unmutated copy), and runs the unchanged parity
script there. Reviewer script (js-browser, Cycle 05). Writes only under $TMPDIR/c05rev-js-browser/.
"""
import json
import os
import random
import shutil
import subprocess
import sys
from pathlib import Path

TMP = Path(os.environ.get("TMPDIR", "/tmp/claude-501"))
TREE = TMP / "c05rev-js-browser" / "tree"
MUT = TMP / "c05rev-js-browser" / "mut"
EXT = TMP / "c05rev-js-browser" / "ext"
NODE = os.environ.get("NODE", "/private/tmp/claude-501/-Users-user-Think-Before-Speak/"
                      "06973bac-e110-4601-adb4-f38e456658af/scratchpad/node/node-v24.22.2-darwin-x64/bin/node")
sys.path.insert(0, str(TREE))
os.chdir(TREE)
from research.experiments import exp_0026_det_v2p_parity as exp  # noqa: E402

WITNESSES = [
    "Make it faster by 20 %.",
    "Make it faster by %.",
    "Make it 20 % faster.",
    "It should be better yet.",
    "Do it better yet, please.",
    "Keep it under the limit, which is about ten or so items per user in total.",
    "Stay within the limit for the five of the seven teams.",
    "Keep the cost under the cap we set for the two big users and three small teams.",
    "It must not exceed the quota for any one of the three teams in our group here.",
    "Use a smaller batch, 2 x faster than before.",
    "Make it 2 much faster.",
    "Stay under the limit: 1 2 3 4 5 6 7.",
    "The page should be faster, much faster, way faster.",
    "Make it fast and faster and fastest.",
]


def render(cases):
    body = ",\n".join(json.dumps(c, ensure_ascii=True, separators=(",", ":")) for c in cases)
    return ("// Reviewer extended fixture (not committed).\n"
            f"export const CASES = [\n{body}\n];\n")


def main():
    rng = random.Random(7)
    texts = [(f"w:{i}", t) for i, t in enumerate(WITNESSES)]
    texts += [(f"r:{i}", exp.random_text(rng)) for i in range(3000)]
    texts += [(f"s:{i}", exp.structured_text(rng)) for i in range(3000)]
    cases = [{"id": n, "text": t, "expected": exp.result(exp.v2p, t)} for n, t in texts]
    fixture = render(cases)
    print(f"extended cases: {len(cases)}")
    if EXT.exists():
        shutil.rmtree(EXT)
    EXT.mkdir(parents=True)
    dirs = [("unmutated", None)] + [(d.name, d) for d in sorted(MUT.iterdir()) if d.is_dir()]
    for name, d in dirs:
        dst = EXT / name
        src = d if d is not None else TREE
        shutil.copytree(src / "extension", dst / "extension")
        shutil.copytree(src / "tests" / "js", dst / "tests" / "js")
        (dst / "tests" / "js" / "det_v2p_cases.js").write_text(fixture, encoding="utf-8")
        p = subprocess.run([NODE, "tests/js/det_v2p_parity.js"], cwd=dst, capture_output=True,
                           text=True, timeout=300)
        lines = p.stdout.strip().splitlines() or [""]
        first = next((x for x in lines if x.startswith("DIFF ")), "")
        print(f"{name} exit={p.returncode} last={lines[-1]!r} first_diff={first!r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
