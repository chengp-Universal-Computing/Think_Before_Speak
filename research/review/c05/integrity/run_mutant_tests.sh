#!/bin/sh
# Reviewer (integrity, session 8): does the record's test command catch a deleting change?
S=/tmp/claude-501/s08rev-integrity/scratch
for m in m5_delete_new_note m2_edit_old_next; do
  D="$S/clone_$m"
  rm -rf "$D"
  cp -R "$S/clone" "$D"
  cp "$S/mutants/$m.json" "$D/research/candidates/pool.json"
  echo "== $m: git status in its copy"
  (cd "$D" && git status --short)
  echo "== $m: research.pool check"
  (cd "$D" && python3 -B -m research.pool check); echo "exit=$?"
  echo "== $m: unittest (the record's 4 modules)"
  (cd "$D" && python3 -B -m unittest tests.test_pool tests.test_frozen_registry tests.test_exp_0044_driver tests.test_loop_validator_review 2>&1 | tail -3); echo "exit(tail)=$?"
done
