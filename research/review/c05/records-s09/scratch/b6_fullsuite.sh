#!/bin/sh
# Reviewer (records-s09): the full unit suite with m5 / m6 in place, each in its own scratch copy of the clone.
S=/tmp/claude-501/s10rev-records/scratch
m=$1
D=$S/full_$m
rm -rf "$D"; cp -R "$S/clone" "$D"
cp "$S/mutants/$m.json" "$D/research/candidates/pool.json"
(cd "$D" && git status --short | head -3)
date -u
(cd "$D" && python3 -B -m unittest discover -s tests -t . > "$S/full_$m.txt" 2>&1; echo "full_suite_exit=$?")
date -u
tail -4 "$S/full_$m.txt"
grep -E '^(FAIL|ERROR):' "$S/full_$m.txt" | head -20
