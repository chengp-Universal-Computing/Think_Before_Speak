#!/bin/sh
# Reviewer (records-s09): reproduce the AUDIT-0002 correction's mutant claims at ba8c39c, in a scratch clone only.
S=/tmp/claude-501/s10rev-records/scratch
T=/tmp/claude-501/s10rev-records/tree
C=$S/clone
rm -rf "$C" "$S/mutants"
git clone -q /Users/user/Think_Before_Speak "$C"; echo "clone_exit=$?"
echo "clone HEAD $(git -C "$C" rev-parse HEAD)"
git -C "$C" show 13062db:research/candidates/pool.json > "$S/pool_13062db.json"
git -C "$C" show ba8c39c:research/candidates/pool.json > "$S/pool_ba8c39c.json"
shasum -a 256 "$S/pool_13062db.json" "$S/pool_ba8c39c.json" "$C/research/candidates/pool.json"
python3 -I -B "$T/research/review/c05/integrity/pool_mutants.py" "$S/pool_13062db.json" "$S/pool_ba8c39c.json" "$S/mutants" | tail -8
shasum -a 256 "$S"/mutants/*.json
SCRIPT=$T/research/experiments/C05/session04/pool_append_only.py
cp "$C/research/candidates/pool.json" "$S/pool_orig_saved.json"
for m in m1_delete_old_next m2_edit_old_next m3_delete_history m4_status_no_step m5_delete_new_note m6_edit_note_inplace; do
  echo "== $m"
  python3 -I -B "$SCRIPT" "$S/pool_ba8c39c.json" "$S/mutants/$m.json" > /dev/null 2>&1; echo "append_only_vs_ba8c39c_exit=$?"
  python3 -I -B "$SCRIPT" "$S/pool_13062db.json" "$S/mutants/$m.json" > /dev/null 2>&1; echo "append_only_vs_13062db_exit=$?"
  cp "$S/mutants/$m.json" "$C/research/candidates/pool.json"
  (cd "$C" && python3 -B -m research.pool check 2>&1 | tail -1)
  (cd "$C" && python3 -B -m research.pool check > /dev/null 2>&1; echo "pool_check_exit=$?")
  (cd "$C" && python3 -B -m unittest tests.test_pool tests.test_frozen_registry tests.test_exp_0044_driver tests.test_loop_validator_review > "$S/ut_$m.txt" 2>&1; echo "unittest_exit=$?")
  grep -E '^(Ran|OK|FAILED)' "$S/ut_$m.txt"
  cp "$S/pool_orig_saved.json" "$C/research/candidates/pool.json"
done
echo "== restored: $(shasum -a 256 "$C/research/candidates/pool.json" | cut -c1-16)"
(cd "$C" && git status --short | head -5)
echo B6_DONE
