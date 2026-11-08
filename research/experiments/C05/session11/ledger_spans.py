"""Session 11: count this run's usage-ledger rows by `usage_span` (ledger review F4's form is `lineage`).

Usage (from the repository root):
    python3 -B research/experiments/C05/session11/ledger_spans.py orchestrator/token_ledger/usage-run-28617b6b.jsonl

Read-only: it reads the ledger file and prints counts; it writes nothing.
"""
import collections
import json
import sys

path = sys.argv[1]
spans = collections.Counter()
kinds = collections.Counter()
rows = 0
for line in open(path, encoding="utf-8"):
    line = line.strip()
    if not line:
        continue
    rec = json.loads(line)
    rows += 1
    spans[rec.get("usage_span")] += 1
    kinds[rec.get("kind")] += 1
print("file:", path)
print("rows:", rows)
print("rows by usage_span:", dict(sorted(spans.items(), key=lambda kv: str(kv[0]))))
print("rows by kind:", dict(sorted(kinds.items(), key=lambda kv: str(kv[0]))))
print("lineage-span rows:", spans.get("lineage", 0))
