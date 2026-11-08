import re, subprocess
T='/tmp/claude-501/s10rev-rec10/tree/'
P=[re.compile(r"sk-ant-[A-Za-z0-9_\-]{20,}"),re.compile(r"\bsk-[A-Za-z0-9]{32,}\b"),re.compile(r"\bAKIA[0-9A-Z]{16}\b"),re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b"),re.compile(r"-----BEGIN (RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"),re.compile(r"\bxox[abprs]-[A-Za-z0-9\-]{10,}")]
FN=re.compile(r"(^|/)(\.env(\..*)?|id_rsa|id_ed25519|credentials\.json|\.netrc)$")
files=[l[len('diff --git a/'):].split(' b/')[0] for l in open('/Users/user/Think_Before_Speak/research/review/c05/records-s10/session10_work.diff',encoding='utf-8') if l.startswith('diff --git ')]
hits=0
for f in files:
    if FN.search(f): print('NAME', f); hits+=1
    t=open(T+f,encoding='utf-8',errors='replace').read()
    for p in P:
        if p.search(t): print('HIT', f, p.pattern[:20]); hits+=1
print('files', len(files), 'hits', hits)
