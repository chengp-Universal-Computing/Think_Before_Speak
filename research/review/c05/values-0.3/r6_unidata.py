"""Reviewer script 6: Unicode database dependence (current DB vs the stdlib's 3.2.0 DB)."""
import sys
import unicodedata
sys.path.insert(0, sys.argv[1])
from tbs import packet02 as p2                                   # noqa: E402
from tbs.resolver import Unit                                    # noqa: E402
ESC = {"Cc", "Cf", "Zl", "Zp", "Cs"}
old = unicodedata.ucd_3_2_0
bounds = [0x0A, 0x0B, 0x0C, 0x0D, 0x1C, 0x1D, 0x1E, 0x85, 0x2028, 0x2029]
print("boundaries in ESC under 3.2.0:", all(old.category(chr(c)) in ESC for c in bounds))
diff = [c for c in range(0x110000) if (unicodedata.category(chr(c)) in ESC) != (old.category(chr(c)) in ESC)]
print("code points escaped under", unicodedata.unidata_version, "but not 3.2.0 (or reverse):", len(diff),
      [f"U+{c:04X}:{old.category(chr(c))}->{unicodedata.category(chr(c))}" for c in diff[:6]])
for ident in ("a" + chr(0x2028) + "### x", "a b"):
    try:
        p2.build(Unit([{"id": ident, "name": "n", "definition": "d"}]), "go", [ident])
        print("build accepted id", ascii(ident))
    except Exception as e:
        print("build refused id", ascii(ident), type(e).__name__)
