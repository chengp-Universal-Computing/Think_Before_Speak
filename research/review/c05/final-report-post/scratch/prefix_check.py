import sys, hashlib
r, t = sys.argv[1], sys.argv[2]
a = open(r,'rb').read(); b = open(t,'rb').read()
pre = b.startswith(a)
print(f"{t.split('/tree/')[1]}: rebuild {len(a)} B {a.count(b'\n')} lines; tree {len(b)} B {b.count(b'\n')} lines; rebuild-is-prefix={pre}")
if not pre:
    # first differing byte offset & line
    i = next((k for k in range(min(len(a),len(b))) if a[k]!=b[k]), min(len(a),len(b)))
    print("   first diff at byte", i, "line", a[:i].count(b'\n')+1)
