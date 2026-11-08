import os, subprocess, re, glob

ROOT = '/Users/user/Think_Before_Speak'
TMP = os.environ.get('TMPDIR', '/tmp/claude-501')
H = os.path.join(TMP, 'fc_fix_head')


def setup():
    if not os.path.isdir(os.path.join(H, 'reports')):
        os.makedirs(H, exist_ok=True)
        p1 = subprocess.Popen(['git', 'archive', 'HEAD'], cwd=ROOT, stdout=subprocess.PIPE)
        subprocess.run(['tar', '-x', '-f', '-', '-C', H], stdin=p1.stdout, check=True)
        p1.stdout.close()
        p1.wait()


def lines(path):
    with open(path, encoding='utf-8') as f:
        return f.read().split('\n')


def show(base, rel, ranges, lim=260):
    L = lines(os.path.join(base, rel))
    print('==', rel, 'HEAD' if base == H else 'WT')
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


def blame(rel, a, b):
    r = subprocess.run(['git', 'blame', '-s', '-L', '%d,%d' % (a, b), 'HEAD', '--', rel],
                       cwd=ROOT, capture_output=True, text=True)
    hs = sorted(set(x.split()[0] for x in r.stdout.splitlines() if x.strip()))
    print('blame', rel, a, b, hs, r.stderr.strip()[:100])


setup()
TB = 'docs/directives/v3.1-cycle05.md'
print('== TB headings')
grep(H, TB, r'^#{1,3} ', 90)
show(H, TB, [(17, 18), (485, 487), (749, 751)])
grep(H, TB, r'(?i)correction', 160)
show(H, 'reports/TOKEN_LEDGER_AUDIT.md', [(3, 5), (21, 21), (72, 78), (100, 100), (118, 118), (159, 178)], 220)
show(H, 'reports/RUNNER_RECOVERY_AUDIT.md', [(72, 73), (186, 187)], 220)
show(H, 'research/experiments/EXP-0051-runner-recovery.md', [(40, 41)], 220)
show(H, 'governance/GATES_AND_DATA_INVENTORY.md', [(328, 331)], 200)
show(H, 'governance/PIN_PROPOSAL_C05.md', [(399, 402)], 200)
show(H, 'governance/PROTOCOL_D1_D8_REVIEW.md', [(602, 608)], 160)
show(H, 'reports/CYCLE_05_STABILIZATION.md', [(185, 196), (250, 250), (253, 253), (262, 262)], 220)
show(H, 'research/experiments/C05/preflight_git.txt', [(69, 71)], 160)
show(H, 'research/candidates/AUDIT-0001-linker-v2.md', [(75, 81)], 200)
show(H, 'governance/FOUNDER_DECISIONS_C05.md', [(30, 30)], 300)
show(H, 'research/review/c05/session03-factcheck/FINDINGS.md', [(1, 12)], 220)
IR = 'reports/INDEPENDENT_REVIEW_C05.md'
print('== IR greps')
grep(H, IR, r'planted|07:18|re-check|unaffected|13 tests|F2 \(|runner F2|ledger F4|values follow-up|scoped|registered threshold', 230)
show(H, IR, [(330, 372)], 200)
V = 'reports/VALUES_02_SECURITY_REVIEW.md'
show(ROOT, V, [(7, 8), (52, 53), (96, 96), (144, 147), (161, 172), (180, 190)], 220)
VL = lines(os.path.join(ROOT, V))
l147 = VL[146]
i = l147.find(chr(0x2028))
print('L147 U+2028 at', i, repr(l147[max(0, i - 30):i + 30]))
grep(ROOT, V, r'registered threshold', 300)
grep(H, V, r'registered threshold', 300)
print('== session04 dir')
for p in sorted(glob.glob(os.path.join(ROOT, 'research/experiments/C05/session04/*'))):
    print(' ', os.path.basename(p))
for f in ['brief_hashes.txt', 'pool_check_after.txt']:
    p = os.path.join(ROOT, 'research/experiments/C05/session04', f)
    if os.path.exists(p):
        print('--', f)
        print(open(p, encoding='utf-8').read()[:700])
print('== blame')
blame('reports/CYCLE_05_STABILIZATION.md', 185, 189)
blame('reports/CYCLE_05_STABILIZATION.md', 237, 253)
blame('reports/RUNNER_RECOVERY_AUDIT.md', 167, 187)
blame('reports/TOKEN_LEDGER_AUDIT.md', 159, 178)
blame('governance/GATES_AND_DATA_INVENTORY.md', 328, 342)
blame('governance/PIN_PROPOSAL_C05.md', 399, 402)
blame('governance/PROTOCOL_D1_D8_REVIEW.md', 602, 616)
blame('reports/JS_BROWSER_VALIDATION.md', 316, 354)
blame('reports/VALUES_02_SECURITY_REVIEW.md', 144, 171)
r = subprocess.run(['git', 'log', '--format=%h %s', '-5'], cwd=ROOT, capture_output=True, text=True)
print(r.stdout)
