import os, re, subprocess, glob

ROOT = '/Users/user/Think_Before_Speak'
TMP = os.environ.get('TMPDIR', '/tmp/claude-501')
H = os.path.join(TMP, 'fc_fix_head')


def lines(path):
    with open(path, encoding='utf-8', errors='replace') as f:
        return f.read().split('\n')


print('== grep HEAD for registered threshold on P1')
for p in glob.glob(os.path.join(H, '**', '*.md'), recursive=True) + glob.glob(os.path.join(H, '**', '*.json'), recursive=True):
    try:
        L = lines(p)
    except Exception:
        continue
    for i, s in enumerate(L, 1):
        if re.search(r'(?i)registered threshold on P1', s):
            print(os.path.relpath(p, H), i, s[:300])
print('== values follow-up F4 in review files')
for p in glob.glob(os.path.join(H, 'research/review/c05/**/REVIEW.md'), recursive=True):
    L = lines(p)
    for i, s in enumerate(L, 1):
        if re.search(r'\bF4\b', s) and ('values' in p.lower()):
            print(os.path.relpath(p, H), i, s[:300])
r = subprocess.run(['git', 'diff', '--stat', 'HEAD'], cwd=ROOT, capture_output=True, text=True)
print('== diffstat\n' + r.stdout)
r = subprocess.run(['git', 'diff', '-U0', 'HEAD', '--', 'reports/INDEPENDENT_REVIEW_C05.md'], cwd=ROOT, capture_output=True, text=True)
print('== IR diff (first 30 lines)')
print('\n'.join(x[:200] for x in r.stdout.split('\n')[:30]))
L = lines(os.path.join(H, 'reports/CYCLE_05_STABILIZATION.md'))
print('== C05:250', L[249][:600])
L = lines(os.path.join(H, 'reports/INDEPENDENT_REVIEW_C05.md'))
print('== IR 14-19, 214-226')
for n in list(range(14, 20)) + list(range(214, 227)):
    print(n, L[n - 1][:200])
L = lines(os.path.join(H, 'orchestrator/cycles_c05.json'))
print('== cycles 1-20')
for n in range(1, 21):
    if n <= len(L):
        print(n, L[n - 1][:110])
