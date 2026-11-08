import sys
base, new = open(sys.argv[1], 'rb').read(), open(sys.argv[2], 'rb').read()
print('append_only', new.startswith(base), 'openers', new.count(b'<!--'))
