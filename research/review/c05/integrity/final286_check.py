"""Reviewer (integrity, session 8): FINAL:286-287 under the same reconstruction as H1/H2.

Reads the figures from the files (FINAL at dde1634, extracted to FINAL_dde1634.md; the audit in
the clean copy) and stops if a figure is not on its line.
Usage: python3 -I -B final286_check.py FINAL_dde1634.md TREE
"""
import sys
from pathlib import Path


def line(path, n):
    return Path(path).read_text(encoding="utf-8").split("\n")[n - 1]


def need(path, n, s):
    t = line(path, n)
    if s not in t:
        raise SystemExit("MISS " + s + " at " + str(path) + ":" + str(n))
    print("ok   " + s + "  (" + Path(path).name + ":" + str(n) + ")")


final, tree = sys.argv[1], Path(sys.argv[2])
audit = tree / "reports" / "TOKEN_LEDGER_AUDIT.md"
need(final, 286, "2,120,969,836")
need(final, 287, "35.3%")
need(final, 267, "2,104,719,715")
need(final, 282, "9,798,275")
need(final, 282, "6,451,846")
need(audit, 63, "343,337")
s54 = 2104719715
calls43 = 9798275 + 6451846
print("FINAL:267 + FINAL:282 calls =", format(s54 + calls43, ","), "(FINAL:286 says 2,120,969,836:", s54 + calls43 == 2120969836, ")")
recon = 2120969836 + 343337
print("reconstructed (plus session 38's cut-off call) =", format(recon, ","))
print("share of 6B, as printed: %.4f%% -> %.1f%%" % (100 * 2120969836 / 6e9, 100 * 2120969836 / 6e9))
print("share of 6B, reconstructed: %.4f%% -> %.1f%%" % (100 * recon / 6e9, 100 * recon / 6e9))
s64 = 2634054006
r64 = s64 + 343337
print("FINAL:327 share as printed %.4f%% -> %.1f%%; reconstructed %.4f%% -> %.1f%%" % (100 * s64 / 6e9, 100 * s64 / 6e9, 100 * r64 / 6e9, 100 * r64 / 6e9))
