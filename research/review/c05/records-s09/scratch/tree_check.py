import subprocess, os
R = "/Users/user/Think_Before_Speak"
T = "/tmp/claude-501/s10rev-records/tree"
ls = subprocess.run(["git", "-C", R, "ls-tree", "-r", "ba8c39c"], capture_output=True, text=True, check=True).stdout.splitlines()
want = {}
for line in ls:
    meta, path = line.split("\t", 1)
    want[path] = meta.split()[2]
have = []
for root, ds, fs in os.walk(T):
    for f in fs:
        have.append(os.path.relpath(os.path.join(root, f), T))
missing = sorted(set(want) - set(have))
extra = sorted(set(have) - set(want))
common = sorted(set(want) & set(have))
out = subprocess.run(["git", "-C", R, "hash-object", "--stdin-paths"], input="\n".join(os.path.join(T, p) for p in common) + "\n",
                     capture_output=True, text=True, check=True).stdout.split()
different = [p for p, h in zip(common, out) if want[p] != h]
print(f"blobs={len(want)} files={len(have)} missing={len(missing)} extra={len(extra)} different={len(different)}")
for p in (missing + extra + different)[:10]:
    print("  ", p)
