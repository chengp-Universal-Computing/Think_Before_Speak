import hashlib, os, subprocess, re
T='/tmp/claude-501/s10rev-rec10/tree/'
def sh(p):
    return hashlib.sha256(open(T+p,'rb').read()).hexdigest()
for p in ['research/review/c05/records-s09/REVIEW.md','research/review/c05/vnext-infra-fixes3/REVIEW.md','research/review/c05/vnext-infra-fixes3/REVIEW_FIXES4.md','research/review/c05/p02/REVIEW.md','research/review/c05/records-s08/REVIEW.md','research/review/c05/vnext-infra-fixes/REVIEW.md','research/review/c05/vnext-infra-fixes/REVIEW_FIXES2.md']:
    b=open(T+p,'rb').read(); s=b.decode('utf-8')
    print(p, 'sha', sh(p)[:8], sh(p)[-4:], 'bytes', len(b), 'chars', len(s), 'chars_wo_final_nl', len(s[:-1]) if s.endswith('\n') else 'NO_FINAL_NL', 'ends_2nl', s.endswith('\n\n'), 'lt',s.count('&lt;'),'gt',s.count('&gt;'),'amp',s.count('&amp;'))
for p in ['research/review/c05/vnext-infra-fixes3/fixes4.diff','research/review/c05/p02/p02.diff','research/proposals/runner_patches/P02-agent-file-links/test_runner_agent_files.py','research/proposals/runner_patches/P02-agent-file-links/runner.patch','research/proposals/runner_patches/P02-agent-file-links/repro.py','research/proposals/runner_patches/P02-agent-file-links/make_patch.py','research/review/c05/records-s09/BRIEF.md','research/review/c05/vnext-infra-fixes3/BRIEF.md','research/review/c05/vnext-infra-fixes3/BRIEF_FIXES4.md','research/review/c05/p02/BRIEF.md','research/review/c05/BRIEF_COMMON_REVIEW_PHASE.md','research/experiments/C05/session10/mutate_check.py']:
    b=open(T+p,'rb').read()
    print(p,'sha',sh(p),'lines',b.count(b'\n'))
