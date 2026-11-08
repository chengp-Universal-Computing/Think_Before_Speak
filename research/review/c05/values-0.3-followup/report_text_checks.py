"""Reviewer script (values-0.3-followup): reproduce the text-level findings about
reports/VALUES_02_SECURITY_REVIEW.md (at bf3ad7f) against the pre-launch review and the candidate.

Usage: python3 <this file> <report at bf3ad7f> <pre-launch REVIEW.md> <archive of a6f6d64>
Prints line numbers and short quotes of repository text only. Deterministic.
"""
import re
import sys
from pathlib import Path

report = Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()
review = Path(sys.argv[2]).read_text(encoding="utf-8").splitlines()
tree = Path(sys.argv[3])

print("== A. Each pre-launch finding: severity in the review vs the report, and where the report states a disposition")
DISP = re.compile(r"\b(fixed|open|founder|decide|decision|accept|won't|not fixed|deferred|PENDING)\b", re.I)
for fid in ("F1", "F2", "F3", "F4", "F5"):
    rv = [(i + 1, ln) for i, ln in enumerate(review) if ln.startswith(f"**{fid} (")]
    sev_rv = re.search(r"\((high|medium|low)\)", rv[0][1]).group(1) if rv else None
    rows = [(i + 1, ln) for i, ln in enumerate(report) if ln.startswith(f"| {fid} |")]
    sev_rp = rows[0][1].split("|")[2].strip() if rows else None
    mentions = [i + 1 for i, ln in enumerate(report) if re.search(rf"\b(finding )?{fid}\b", ln)]
    disp = [i + 1 for i, ln in enumerate(report) if re.search(rf"finding {fid}\b", ln) and DISP.search(ln)]
    print(f"{fid}: review line {rv[0][0] if rv else None} severity {sev_rv}; report row line "
          f"{rows[0][0] if rows else None} severity {sev_rp}; report lines naming {fid}: {mentions}; "
          f"lines that name 'finding {fid}' with a disposition word: {disp}")
sec9 = next(i for i, ln in enumerate(report) if ln.startswith("## 9."))
print("section 9 items:", [ln[:60] for ln in report[sec9:] if re.match(r"^\d\. ", ln)])

print("\n== B. F4's docstring wording is still in the frozen candidate")
src = (tree / "tbs/candidates/render02_values_0_3.py").read_text(encoding="utf-8").splitlines()
for i, ln in enumerate(src):
    if "hide part of a key" in ln or "reorder or hide" in ln:
        print(f"render02_values_0_3.py:{i + 1}: {ln.strip()}")

print("\n== C. The report's input-domain sentence and what the cited protocol sections say")
for i, ln in enumerate(report):
    if "protocol allows every string" in ln:
        print(f"report:{i + 1}: {ln.strip()}")
        print(f"report:{i + 2}: {report[i + 1].strip()}")
proto = (tree / "docs/protocol/tbs-0.2.md").read_text(encoding="utf-8").splitlines()
def section(start, stop):
    a = next(i for i, ln in enumerate(proto) if ln.startswith(start))
    b = next(i for i, ln in enumerate(proto) if i > a and ln.startswith(stop))
    return a, proto[a:b]
a2, s2 = section("## 2. Names", "## 3.")
print(f"protocol section 2 (lines {a2 + 1}-{a2 + len(s2)}): rows:",
      [ln.split("|")[1].strip() for ln in s2 if ln.startswith("| ") and not ln.startswith("| Name") and "---" not in ln])
print("  section 2 mentions 'attribute':", any("attribute" in ln.lower() for ln in s2))
a72, s72 = section("### 7.2", "### 7.3")
for j, ln in enumerate(s72):
    if "rejected" in ln or "lone surrogates" in ln:
        print(f"protocol:{a72 + j + 1}: {ln.strip()}")
a9, s9 = section("## 9. Packet fields", "## 10.")
print("  section 9 field table has a row for attributes:", any(ln.startswith("| `attributes`") for ln in s9))

print("\n== D. Wording")
for i, ln in enumerate(report):
    if "one decision is the founder" in ln:
        print(f"report:{i + 1}: {ln.strip()}")
    if "no registered threshold on P1 exists" in ln:
        print(f"report:{i + 1}: ...no registered threshold on P1 exists...")
for i, ln in enumerate(review):
    if "found no registered threshold" in ln:
        m = re.search(r"I found no registered threshold[^.]*\.", ln)
        print(f"review:{i + 1}: {m.group(0) if m else ''}")
