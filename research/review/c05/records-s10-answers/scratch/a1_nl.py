import sys, os
rev, tree = sys.argv[1], sys.argv[2]
for f in sys.argv[3:]:
    a = open(os.path.join(rev, f), 'rb').read()
    b = open(os.path.join(tree, f), 'rb').read()
    print(f, "rev_ends_newline=", a.endswith(bytes([10])), "tree_ends_newline=", b.endswith(bytes([10])), "added_lines=", b[len(a):].count(bytes([10])))
