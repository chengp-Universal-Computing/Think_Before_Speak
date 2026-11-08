import subprocess, sys
T='/tmp/claude-501/s10rev-rec10/tree/'
files=['reports/CYCLE_05_STABILIZATION.md','reports/INDEPENDENT_REVIEW_C05.md','research/candidates/AUDIT-0002-values-0.2.md','research/experiments/C05/session09/README.md','research/proposals/BENCHMARK_VNEXT_PREREGISTRATION.md','research/proposals/runner_patches/README.md','research/benchmarks/selected_fact_set.py','tests/test_selected_fact_set.py']
for f in files:
    base=subprocess.run(['git','-C','/Users/user/Think_Before_Speak','show','ba8c39c:'+f],capture_output=True).stdout
    new=open(T+f,'rb').read()
    pre=new.startswith(base)
    bl=base.count(b'\n'); nl=new.count(b'\n')
    # first differing line
    bL=base.split(b'\n'); nL=new.split(b'\n'); d=None
    for i,(a,b) in enumerate(zip(bL,nL)):
        if a!=b: d=i+1;break
    print(f, 'prefix=',pre,'base_lines=',bl,'new_lines=',nl,'first_diff_line=',d, 'base_ends_nl=',base.endswith(b'\n'))
