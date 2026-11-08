#!/bin/sh
# Reviewer (records-s08): pool check and the record's 107 tests with each of the six integrity mutants in place.
S=/tmp/claude-501/s09rev-records/scratch
for m in m1_delete_old_next m2_edit_old_next m3_delete_history m4_status_no_step m5_delete_new_note m6_edit_note_inplace; do
  D="$S/clone_$m"; rm -rf "$D"; cp -R "$S/clone" "$D"
  cp "$S/mutants/$m.json" "$D/research/candidates/pool.json"
  echo "== $m"
  (cd "$D" && git status --short)
  (cd "$D" && python3 -B -m research.pool check 2>&1 | tail -1); 
  (cd "$D" && python3 -B -m research.pool check >/dev/null 2>&1; echo "pool_check_exit=$?")
  (cd "$D" && python3 -B -m unittest tests.test_pool tests.test_frozen_registry tests.test_exp_0044_driver tests.test_loop_validator_review > "$S/ut_$m.txt" 2>&1; echo "unittest_exit=$?")
  grep -E '^(Ran|OK|FAILED)' "$S/ut_$m.txt"
  rm -rf "$D"
done
