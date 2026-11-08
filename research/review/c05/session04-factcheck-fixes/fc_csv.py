import os, re, glob

ROOT = '/Users/user/Think_Before_Speak'
TMP = os.environ.get('TMPDIR', '/tmp/claude-501')
H = os.path.join(TMP, 'fc_fix_head')


def lines(path):
    with open(path, encoding='utf-8') as f:
        return f.read().split('\n')


def show(base, rel, ranges, lim=260):
    L = lines(os.path.join(base, rel))
    print('==', rel)
    for a, b in ranges:
        for n in range(a, b + 1):
            if 1 <= n <= len(L):
                s = L[n - 1]
                print('%d: %s' % (n, s[:lim] + ('...' if len(s) > lim else '')))


def grep(base, rel, pat, lim=200):
    L = lines(os.path.join(base, rel))
    for i, s in enumerate(L, 1):
        if re.search(pat, s):
            print('  g%d: %s' % (i, s[:lim]))


show(H, 'reports/FINAL_RESEARCH_REPORT.md', [(127, 130), (520, 521), (524, 526), (581, 588)], 900)
E34 = 'research/experiments/EXP-0034-cross-context-v2-preregistration.md'
show(H, E34, [(1028, 1058), (1105, 1106), (1114, 1124)], 330)
show(H, 'research/experiments/EXP-0034/analysis_plan.md', [(49, 56), (67, 74), (80, 80)], 260)
show(H, 'research/experiments/EXP-0044-cross-context-v3-preregistration.md', [(825, 832)], 700)
for p in glob.glob(os.path.join(H, 'research/experiments/EXP-0024*.md')):
    rel = os.path.relpath(p, H)
    if len(lines(p)) > 1500:
        show(H, rel, [(1529, 1537)], 400)
show(H, 'orchestrator/cycles_c05.json', [(17, 17)], 300)
show(H, 'docs/directives/v3.1-cycle05.md', [(736, 736), (854, 854), (858, 858)], 400)
show(H, 'tbs/model_elicitor.py', [(1, 4)], 200)
print('== candidates', sorted(os.path.basename(p) for p in glob.glob(os.path.join(H, 'tbs/candidates/*.py'))))
for p in glob.glob(os.path.join(H, 'research/**/REV-0008*'), recursive=True):
    rel = os.path.relpath(p, H)
    print('== REV', rel)
    grep(H, rel, r'\bF[12]\b', 260)
