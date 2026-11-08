#!/bin/sh
# Reviewer (integrity, session 8): I1 controls. Run from anywhere.
S=/tmp/claude-501/s08rev-integrity/scratch
T=/tmp/claude-501/s08rev-integrity/tree
SCRIPT=$T/research/experiments/C05/session04/pool_append_only.py
echo "== forward 13062db -> 1087174 (record's script)"
python3 -I -B "$SCRIPT" "$S/pool_13062db.json" "$S/pool_1087174.json"; echo "exit=$?"
echo "== reversed 1087174 -> 13062db (record's script)"
python3 -I -B "$SCRIPT" "$S/pool_1087174.json" "$S/pool_13062db.json"; echo "exit=$?"
for m in "$S"/mutants/*.json; do
  n=$(basename "$m" .json)
  echo "== $n: append-only 1087174 -> mutant"
  python3 -I -B "$SCRIPT" "$S/pool_1087174.json" "$m"; echo "exit=$?"
  echo "== $n: append-only 13062db -> mutant"
  python3 -I -B "$SCRIPT" "$S/pool_13062db.json" "$m"; echo "exit=$?"
  echo "== $n: research.pool check --pool mutant (clone at 1087174)"
  (cd "$S/clone" && python3 -B -m research.pool check --pool "$m"); echo "exit=$?"
done
echo "== research.pool check --pool 13062db file (clone at 1087174)"
(cd "$S/clone" && python3 -B -m research.pool check --pool "$S/pool_13062db.json"); echo "exit=$?"
