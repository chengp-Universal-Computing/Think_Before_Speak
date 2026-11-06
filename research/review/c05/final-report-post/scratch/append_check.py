import sys
base = open(sys.argv[1],'rb').read(); new = open(sys.argv[2],'rb').read()
print("base bytes", len(base), "lines", base.count(b'\n'))
print("new bytes", len(new), "lines", new.count(b'\n'))
print("new startswith base:", new.startswith(base))
print("added bytes", len(new)-len(base), "added lines", new[len(base):].count(b'\n') if new.startswith(base) else "n/a")
print("count of '<!--' in whole file:", new.count(b'<!--'))
print("runner:begin count", new.count(b'runner:begin'), "runner:end count", new.count(b'runner:end'))
