#!/bin/sh
cd /tmp/claude-501/s10rev-code/scratch/c5 || exit 9
S=/tmp/claude-501/s10rev-code/scratch
date -u > $S/c5_times.out
/usr/bin/time -p python3 -B -m unittest tests.test_selected_fact_set tests.test_vnext_harness > $S/c5_unittest.out 2>&1
echo "unittest exit=$?" >> $S/c5_times.out
date -u >> $S/c5_times.out
/usr/bin/time -p python3 -B research/experiments/C05/session09/mutate_check.py > $S/c5_mut09.out 2>&1
echo "mut09 exit=$?" >> $S/c5_times.out
date -u >> $S/c5_times.out
/usr/bin/time -p python3 -B research/experiments/C05/session07/mutate_check.py > $S/c5_mut07.out 2>&1
echo "mut07 exit=$?" >> $S/c5_times.out
date -u >> $S/c5_times.out
/usr/bin/time -p python3 -B research/experiments/C05/session05/mutants/mutate_check.py > $S/c5_mut05.out 2>&1
echo "mut05 exit=$?" >> $S/c5_times.out
date -u >> $S/c5_times.out
find /tmp/claude-501/s10rev-code/scratch/c5 -name '__pycache__' -o -name '*.pyc' > $S/c5_pyc.out
diff -rq /tmp/claude-501/s10rev-code/tree /tmp/claude-501/s10rev-code/scratch/c5 > $S/c5_after_diff.out 2>&1
echo "after diff exit=$?" >> $S/c5_times.out
echo C5_DONE >> $S/c5_times.out
