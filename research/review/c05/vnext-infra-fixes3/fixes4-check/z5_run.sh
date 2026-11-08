#!/bin/zsh
cd /tmp/claude-501/s10rev-fx4/scratch/c5 || exit 9
S=/tmp/claude-501/s10rev-fx4/scratch
( t0=$(date +%s); python3 -B -m unittest tests.test_selected_fact_set tests.test_vnext_harness > $S/z5_unittest.out 2>&1; echo "unittest exit $? secs $(( $(date +%s) - t0 ))" >> $S/z5_times.out ) &
( t0=$(date +%s); python3 -B research/experiments/C05/session10/mutate_check.py > $S/z5_mut10.out 2>&1; echo "mut10 exit $? secs $(( $(date +%s) - t0 ))" >> $S/z5_times.out ) &
( t0=$(date +%s); python3 -B research/experiments/C05/session09/mutate_check.py > $S/z5_mut09.out 2>&1; echo "mut09 exit $? secs $(( $(date +%s) - t0 ))" >> $S/z5_times.out ) &
wait
diff -rq /tmp/claude-501/s10rev-fx4/tree /tmp/claude-501/s10rev-fx4/scratch/c5 > $S/z5_diff.out 2>&1; echo "diff exit $?" >> $S/z5_times.out
echo Z5_DONE >> $S/z5_times.out
