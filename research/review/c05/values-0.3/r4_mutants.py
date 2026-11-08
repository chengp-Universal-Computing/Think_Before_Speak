"""Reviewer script 4: negative controls. Mutate values 0.3 in the mutation copy, run the candidate's
new tests and my adversarial probe on each mutant, restore, re-run. Usage: python3 -I r4_mutants.py <mut_tree> <probe>"""
import hashlib
import re
import subprocess
import sys
from pathlib import Path

tree, probe = Path(sys.argv[1]), sys.argv[2]
target = tree / "tbs/candidates/render02_values_0_3.py"
orig = target.read_bytes()
SHA = "c6adec6f3326bfacba626103f345572b7fa0a0b0efe33f98ad00f8794dafed6b"
assert hashlib.sha256(orig).hexdigest() == SHA
src = orig.decode("utf-8")

TOKEN_LINE = ('    return "".join(escape(ch) if unicodedata.category(ch) in ESCAPED_CATEGORIES else ch for ch in text)')
assert src.count(TOKEN_LINE) == 1
MUTANTS = {
    "M1 escaping is a no-op": (TOKEN_LINE, "    return text"),
    "M2 escape Zl/Zp only (U+0085 raw)": ('ESCAPED_CATEGORIES = MARKED_CATEGORIES + ("Cs",)', 'ESCAPED_CATEGORIES = ("Zl", "Zp")'),
    "M3 escape boundaries only (Cf raw)": ('ESCAPED_CATEGORIES = MARKED_CATEGORIES + ("Cs",)', 'ESCAPED_CATEGORIES = ("Cc", "Zl", "Zp", "Cs")'),
    "M4 uppercase hex": ('format(n, "04x")', 'format(n, "04X")'),
    "M5 no surrogate pairs above U+FFFF": ("    if n > 0xFFFF:\n", "    if False:\n"),
    "M6 marked key keeps 0.2's json.dumps": ('    return "attribute " + json_token(key)', '    return v02.key_text(key)'),
    "M7 values keep 0.2's form (keys fixed)": ("    return value if isinstance(value, str) else json_token(value)",
                                               "    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)"),
    "M8 attributes line keeps 0.2's form": ('        return [f"- attributes: {json_token(attrs)}"]',
                                            '        return [f"- attributes: {json.dumps(attrs, ensure_ascii=False)}"]'),
}


def tests():
    p = subprocess.run([sys.executable, "-B", "-m", "unittest", "tests.test_render02_values_0_3"], cwd=tree,
                       capture_output=True, text=True)
    ran = re.search(r"Ran (\d+) tests", p.stderr)
    tail = p.stderr.strip().splitlines()[-1]
    return p.returncode, ran.group(1) if ran else "?", tail


def probe_problems():
    p = subprocess.run([sys.executable, "-I", "-B", probe, str(tree)], capture_output=True, text=True)
    m = re.search(r"^problems: (\d+)", p.stdout, re.M)
    m2 = re.search(r"^P2 holds on 0.2:.*on 0.3: (.*)$", p.stdout, re.M)
    return (m.group(1) if m else "?:" + p.stderr[-200:]), (m2.group(1) if m2 else "?")


try:
    for name, (old, new) in MUTANTS.items():
        assert src.count(old) == 1, name
        target.write_text(src.replace(old, new), encoding="utf-8")
        code, ran, tail = tests()
        probs, p2 = probe_problems()
        print(f"{name}: unittest exit {code}, ran {ran}, {tail} | my probe problems {probs}, P2 on 0.3 {p2}")
finally:
    target.write_bytes(orig)
assert hashlib.sha256(target.read_bytes()).hexdigest() == SHA
code, ran, tail = tests()
probs, p2 = probe_problems()
print(f"restored (sha256 ok): unittest exit {code}, ran {ran}, {tail} | my probe problems {probs}, P2 on 0.3 {p2}")
