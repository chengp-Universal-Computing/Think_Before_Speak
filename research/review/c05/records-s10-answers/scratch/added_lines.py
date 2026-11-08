import sys, os
rev, tree = sys.argv[1], sys.argv[2]
for f in sys.argv[3:]:
    a = open(os.path.join(rev, f), 'rb').read()
    b = open(os.path.join(tree, f), 'rb').read()
    assert b.startswith(a)
    start = a.count(bytes([10])) + 1
    for i, line in enumerate(b[len(a):].decode('utf-8').splitlines(), start):
        print(f"{f}:{i}: {line}")
