import hashlib, re
T='/tmp/claude-501/s10rev-rec10/tree/'
bad=0; n=0
for line in open(T+'research/experiments/C05/session10/evidence.txt'):
    m=re.match(r'^([0-9a-f]{64})  (\S+)$', line.strip())
    if not m: continue
    n+=1
    try: h=hashlib.sha256(open(T+m.group(2),'rb').read()).hexdigest()
    except FileNotFoundError: print('MISSING', m.group(2)); bad+=1; continue
    if h!=m.group(1): print('DIFF', m.group(2), 'recorded', m.group(1)[:12], 'now', h[:12]); bad+=1
print('evidence entries', n, 'not matching', bad)
# P02 README in p02.diff vs tree
d=open(T+'research/review/c05/p02/p02.diff',encoding='utf-8').read()
parts=re.split(r'(?m)^diff --git ', d)
for p in parts:
    if p.startswith('a/research/proposals/runner_patches/P02-agent-file-links/README.md'):
        body=p.split('\n@@',1)[1]
        lines=body.split('\n')[1:]
        added=[l[1:] for l in lines if l.startswith('+')]
        old='\n'.join(added)+'\n'
        new=open(T+'research/proposals/runner_patches/P02-agent-file-links/README.md',encoding='utf-8').read()
        print('p02.diff README lines', len(added), 'tree README lines', new.count('\n'), 'prefix', new.startswith(old))
        print('p02.diff README sha', hashlib.sha256(old.encode()).hexdigest()[:12])
        print('tree README sha', hashlib.sha256(new.encode()).hexdigest()[:12])
