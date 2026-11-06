import os, subprocess, tempfile, sys
repo = "/Users/user/Think_Before_Speak"
tmp = os.environ.get("TMPDIR", "/tmp/claude")
d = tempfile.mkdtemp(prefix="fc_clean_", dir=tmp)
print("CLEAN_DIR", d)
head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True)
print("HEAD", head.stdout.strip(), head.stderr.strip())
p1 = subprocess.Popen(["git", "archive", "HEAD"], cwd=repo, stdout=subprocess.PIPE)
p2 = subprocess.run(["tar", "-x", "-C", d], stdin=p1.stdout, capture_output=True, text=True)
p1.stdout.close()
p1.wait()
print("archive rc", p1.returncode, "tar rc", p2.returncode, p2.stderr)
print(sorted(os.listdir(d)))
