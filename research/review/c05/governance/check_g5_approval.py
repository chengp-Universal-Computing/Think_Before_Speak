"""Governance reviewer script (C05), check G5. Read-only.

Usage: python3 check_g5_approval.py <tree_at_bf3ad7f> <clone>

Searches governance/, reports/, research/ (excluding research/review/c05/, other reviewers'
folders) for approval wording. Files added or changed since dde1634 (Cycle 05) get every hit
printed with path:line and an 160-character snippet; older files get per-file counts plus the
hits of the strongest patterns (an owner/founder said to have approved/decided/authorized).
"""
import re
import subprocess
import sys
from pathlib import Path

T, C = Path(sys.argv[1]), Path(sys.argv[2])
changed = set(subprocess.run(["git", "diff", "--name-only", "dde1634", "bf3ad7f", "--", "governance", "reports", "research"],
                             cwd=C, capture_output=True, text=True).stdout.split())
BROAD = re.compile(r"\b(approved|approves|approve|approval|authori[sz]ed|authori[sz]es|ratified|signed[- ]off|"
                   r"promoted|adopted|accepted|confirmed|decided)\b", re.I)
STRONG = re.compile(r"\b(founder|owner|operator|human)\b[^.|]{0,40}\b(approved|decided|authori[sz]ed|accepted|confirmed|ratified|chose)\b"
                    r"|\b(approved|authori[sz]ed|ratified)\b[^.|]{0,30}\bby the (founder|owner|operator|human)\b"
                    r"|\bAPPROVED\b", re.I)
NEG = re.compile(r"\b(not|never|no|unapproved|without|until|awaiting|needs?|requires?|pending|proposed|stays?|cannot|may not|isn't|is not)\b", re.I)
files = []
for top in ("governance", "reports", "research"):
    for p in sorted((T / top).rglob("*")):
        rel = str(p.relative_to(T))
        if rel.startswith("research/review/c05/") or not p.is_file():
            continue
        if p.suffix not in (".md", ".json", ".txt", ".py", ".jsonl"):
            continue
        files.append(rel)
print(f"files scanned: {len(files)}; changed since dde1634 (in scope): {len([f for f in files if f in changed])}")
old_counts = {}
strong_old = []
for rel in files:
    try:
        lines = (T / rel).read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        continue
    if rel in changed:
        if rel.endswith(".jsonl") or "usage-run" in rel or rel.endswith("reconciliation.json") or "all_sessions" in rel:
            # ledger-like data: count only
            n = sum(1 for l in lines if BROAD.search(l))
            print(f"[C05 data, count only] {rel}: {n}")
            continue
        for i, l in enumerate(lines, 1):
            for m in BROAD.finditer(l):
                s = max(0, m.start() - 80)
                snip = l[s:m.end() + 80].replace("\t", " ")
                neg = bool(NEG.search(l[max(0, m.start() - 60):m.end() + 40]))
                print(f"[C05] {rel}:{i} [{m.group(0)}] neg_context={neg} :: {snip}")
                break
    else:
        n = 0
        for i, l in enumerate(lines, 1):
            if BROAD.search(l):
                n += 1
            m = STRONG.search(l)
            if m:
                strong_old.append((rel, i, l[max(0, m.start() - 70):m.end() + 70]))
        if n:
            old_counts[rel] = n
print(f"older files with broad hits: {len(old_counts)}; total broad hit lines: {sum(old_counts.values())}")
print(f"older strong hits: {len(strong_old)}")
for rel, i, s in strong_old:
    print(f"[OLD-STRONG] {rel}:{i} :: {s}")
