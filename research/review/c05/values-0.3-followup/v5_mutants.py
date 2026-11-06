"""Reviewer negative controls (values-0.3-followup): mutate values 0.3 in separate copies of the
a6f6d64 archive and check that the candidate's own tests catch each mutant.

Usage: python3 <this file> <pristine archive of a6f6d64> <work dir>
Each mutant gets a fresh copy (<work dir>/mut_<name>); the pristine archive is never written.
"""
import hashlib
import re
import shutil
import subprocess
import sys
from pathlib import Path

src = Path(sys.argv[1]).resolve()
work = Path(sys.argv[2]).resolve()
REL = "tbs/candidates/render02_values_0_3.py"
orig = (src / REL).read_bytes()
print("pristine 0.3 sha256", hashlib.sha256(orig).hexdigest())

MUTANTS = {
    # U+0085 (NEL, category Cc) is a str.splitlines boundary that json.dumps(ensure_ascii=False) leaves raw
    "drop_Cc": ('ESCAPED_CATEGORIES = MARKED_CATEGORIES + ("Cs",)',
                'ESCAPED_CATEGORIES = tuple(c for c in MARKED_CATEGORIES if c != "Cc") + ("Cs",)'),
    # wrong low surrogate for odd offsets above U+FFFF: the token no longer decodes to the value
    "low_surrogate_3fe": ("_hex4(0xDC00 + (n & 0x3FF))", "_hex4(0xDC00 + (n & 0x3FE))"),
    # leave ASCII-range controls raw (only U+007F is affected: json.dumps already escapes U+0000-U+001F)
    "skip_ascii_controls": ("escape(ch) if unicodedata.category(ch) in ESCAPED_CATEGORIES else ch",
                            "escape(ch) if unicodedata.category(ch) in ESCAPED_CATEGORIES and ord(ch) >= 0x80 else ch"),
}

for name, (old, new) in MUTANTS.items():
    dst = work / f"mut_{name}"
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__"))
    text = (dst / REL).read_text(encoding="utf-8")
    n = text.count(old)
    assert n == 1, (name, n)
    (dst / REL).write_text(text.replace(old, new), encoding="utf-8")
    mutated = (dst / REL).read_bytes()
    p = subprocess.run([sys.executable, "-m", "unittest", "tests.test_render02_values_0_3"], cwd=dst,
                       capture_output=True, text=True)
    tail = [ln for ln in p.stderr.splitlines() if re.match(r"^(Ran \d+ tests|OK|FAILED)", ln)]
    print(f"mutant {name}: replaced 1 occurrence; sha256 {hashlib.sha256(mutated).hexdigest()[:16]}; "
          f"exit {p.returncode}; {' | '.join(tail)}")
    failing = sorted(set(re.findall(r"^(?:FAIL|ERROR): (test_\w+)", p.stderr, flags=re.M)))
    print("   failing tests:", ", ".join(failing))

print("pristine 0.3 unchanged:", (src / REL).read_bytes() == orig)
