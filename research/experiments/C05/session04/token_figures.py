"""Session 4 (Cycle 05): arithmetic behind reports/RESEARCH_INTEGRITY_RECONCILIATION.md's token rows.

Every input below is a figure printed in a committed report, cited by file and line (at 13062db).
The script reads those lines back and stops if a figure is not on its line, so a figure cannot
be typed wrongly here without the check failing. No git, no network. Run from the repository root:

    python3 research/experiments/C05/session04/token_figures.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]

# (name, value, file, 1-based line that must contain the figure as printed)
FIGURES = [
    ("final: sessions 1-64 complete count", 2616246740, "reports/FINAL_RESEARCH_REPORT.md", 308),
    ("final: sessions 1-64 ledger", 1523467310, "reports/FINAL_RESEARCH_REPORT.md", 308),
    ("final: calls EXP-0001..0048 input", 10725988, "reports/FINAL_RESEARCH_REPORT.md", 313),
    ("final: calls EXP-0001..0048 output", 7081278, "reports/FINAL_RESEARCH_REPORT.md", 313),
    ("final: sessions 1-64 plus calls", 2634054006, "reports/FINAL_RESEARCH_REPORT.md", 326),
    ("final: sessions 1-54 complete count", 2104719715, "reports/FINAL_RESEARCH_REPORT.md", 267),
    ("final: sessions 1-54 ledger", 1068534294, "reports/FINAL_RESEARCH_REPORT.md", 267),
    ("final: cycle 2 complete count", 647732580, "reports/FINAL_RESEARCH_REPORT.md", 265),
    ("audit: cycle 1 reconstructed", 319487693, "reports/TOKEN_LEDGER_AUDIT.md", 53),
    ("audit: cycle 2 ledger", 269916810, "reports/TOKEN_LEDGER_AUDIT.md", 54),
    ("audit: cycle 2 reconstructed", 648075917, "reports/TOKEN_LEDGER_AUDIT.md", 54),
    ("audit: cycle 3 reconstructed", 1137499442, "reports/TOKEN_LEDGER_AUDIT.md", 55),
    ("audit: sessions 1-67 ledger", 1631887489, "reports/TOKEN_LEDGER_AUDIT.md", 57),
    ("audit: sessions 1-67 reconstructed", 2743426123, "reports/TOKEN_LEDGER_AUDIT.md", 57),
    ("audit: sessions 1-64 reconstructed", 2616590077, "reports/TOKEN_LEDGER_AUDIT.md", 90),
    ("audit: sessions 65-67 added", 126836046, "reports/TOKEN_LEDGER_AUDIT.md", 70),
    ("audit: session 38 cut-off call", 343337, "reports/TOKEN_LEDGER_AUDIT.md", 63),
]


def fmt(n):
    return format(n, ",")


def main():
    v = {}
    bad = 0
    for name, value, rel, line in FIGURES:
        text = (ROOT / rel).read_text(encoding="utf-8").splitlines()[line - 1]
        ok = fmt(value) in text
        bad += not ok
        print(("ok   " if ok else "MISS ") + name + " = " + fmt(value) + "  (" + rel + ":" + str(line) + ")")
        v[name] = value
    if bad:
        print("FIGURES_NOT_FOUND " + str(bad))
        return 1
    calls = v["final: calls EXP-0001..0048 input"] + v["final: calls EXP-0001..0048 output"]
    print("calls EXP-0001..0048, input plus output = " + fmt(calls))
    s = v["final: sessions 1-64 complete count"] + calls
    print("final report's sessions 1-64 plus calls, recomputed = " + fmt(s)
          + " (equal to its printed figure: " + str(s == v["final: sessions 1-64 plus calls"]) + ")")
    d64 = v["audit: sessions 1-64 reconstructed"] - v["final: sessions 1-64 complete count"]
    print("sessions 1-64: reconstructed minus final report's complete count = " + fmt(d64)
          + " (equal to session 38's cut-off call: " + str(d64 == v["audit: session 38 cut-off call"]) + ")")
    d67 = v["audit: sessions 1-67 reconstructed"] - v["audit: sessions 1-64 reconstructed"]
    print("sessions 65-67 = reconstructed 1-67 minus reconstructed 1-64 = " + fmt(d67)
          + " (equal to the audit's 65-67 figure: " + str(d67 == v["audit: sessions 65-67 added"]) + ")")
    print("same scope as the final report's figure, reconstructed (sessions 1-64 plus calls) = "
          + fmt(v["audit: sessions 1-64 reconstructed"] + calls))
    print("whole run, reconstructed (sessions 1-67 plus calls) = "
          + fmt(v["audit: sessions 1-67 reconstructed"] + calls))
    r54 = (v["audit: cycle 1 reconstructed"] + v["audit: cycle 2 reconstructed"]
           + v["audit: cycle 3 reconstructed"])
    print("sessions 1-54 reconstructed (cycles 1-3) = " + fmt(r54))
    print("sessions 1-54 missed by the ledger, reconstructed = "
          + format(100 * (1 - v["final: sessions 1-54 ledger"] / r54), ".2f") + "%  (final report: "
          + format(100 * (1 - v["final: sessions 1-54 ledger"] / v["final: sessions 1-54 complete count"]), ".2f") + "%)")
    print("cycle 2 missed by the ledger, reconstructed = "
          + format(100 * (1 - v["audit: cycle 2 ledger"] / v["audit: cycle 2 reconstructed"]), ".2f")
          + "%  (final report's count: "
          + format(100 * (1 - v["audit: cycle 2 ledger"] / v["final: cycle 2 complete count"]), ".2f") + "%)")
    print("sessions 1-67 missed by the ledger = "
          + format(100 * (1 - v["audit: sessions 1-67 ledger"] / v["audit: sessions 1-67 reconstructed"]), ".2f") + "%")
    print("sessions 1-64 missed by the ledger, reconstructed = "
          + format(100 * (1 - v["final: sessions 1-64 ledger"] / v["audit: sessions 1-64 reconstructed"]), ".2f")
          + "%  (final report: "
          + format(100 * (1 - v["final: sessions 1-64 ledger"] / v["final: sessions 1-64 complete count"]), ".2f") + "%)")
    print("TOKEN_FIGURES_DONE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
