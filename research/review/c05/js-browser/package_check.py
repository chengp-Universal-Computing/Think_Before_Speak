"""J4: build the extension package twice from the clean copy, compare, list entries, and run two
negative controls (stray files must not be packed; a missing reference must be an error).
Reviewer script (js-browser, Cycle 05). Writes only under $TMPDIR/c05rev-js-browser/pkgcheck/.
"""
import hashlib
import os
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

TMP = Path(os.environ.get("TMPDIR", "/tmp/claude-501"))
TREE = TMP / "c05rev-js-browser" / "tree"
W = TMP / "c05rev-js-browser" / "pkgcheck"


def build(out, ext=None):
    cmd = [sys.executable, "-m", "tbs.extension_package", str(out)] + (["--ext", str(ext)] if ext else [])
    p = subprocess.run(cmd, cwd=TREE, capture_output=True, text=True)
    return p.returncode, p.stdout.strip().splitlines(), p.stderr.strip().splitlines()[-1:] if p.stderr else []


def main():
    if W.exists():
        shutil.rmtree(W)
    (W / "a").mkdir(parents=True)
    (W / "b").mkdir()
    rc, out, err = build(W / "a")
    print("build a exit", rc, out[-1] if out else "", err)
    print("files listed:", [x.strip() for x in out[:-1]])
    # Change every source file's mtime, then build again.
    ext = TREE / "extension"
    t = time.time() + 3600
    for p in ext.rglob("*"):
        if p.is_file():
            os.utime(p, (t, t))
    rc, out, err = build(W / "b")
    print("build b (sources touched +1 h) exit", rc, out[-1] if out else "", err)
    za, zb = next((W / "a").glob("*.zip")), next((W / "b").glob("*.zip"))
    print("byte-identical:", za.read_bytes() == zb.read_bytes())
    print("sha256", hashlib.sha256(za.read_bytes()).hexdigest(), "zip bytes", za.stat().st_size)
    with zipfile.ZipFile(za) as z:
        infos = z.infolist()
        for i in infos:
            print(f"  {i.filename} {i.file_size} {i.date_time} {oct(i.external_attr >> 16)} stored={i.compress_type == 0}")
        print("entries", len(infos), "sum of entry sizes", sum(i.file_size for i in infos))
        print("each entry equals its source:", all(z.read(i.filename) == (ext / i.filename).read_bytes() for i in infos))
    shipped = {i.filename for i in infos}
    present = {str(p.relative_to(ext)) for p in ext.rglob("*") if p.is_file()}
    print("source files not packed:", sorted(present - shipped))
    # Negative control 1: stray files in a copy are not packed.
    neg = W / "ext_stray"
    shutil.copytree(ext, neg)
    (neg / "__pycache__").mkdir()
    (neg / "__pycache__" / "m.pyc").write_text("x")
    (neg / ".DS_Store").write_text("x")
    (neg / "notes.txt").write_text("x")
    rc, out, err = build(W / "stray.zip", neg)
    print("stray-files copy: exit", rc, out[-1] if out else "", "same entries:",
          {i.filename for i in zipfile.ZipFile(W / "stray.zip").infolist()} == shipped)
    # Negative control 2: a missing reference is an error.
    neg2 = W / "ext_missing"
    shutil.copytree(ext, neg2)
    html = (neg2 / "popup.html").read_text(encoding="utf-8")
    (neg2 / "popup.html").write_text(html.replace('href="popup.css"', 'href="missing.css"'), encoding="utf-8")
    rc, out, err = build(W / "missing.zip", neg2)
    print("missing-reference copy: exit", rc, err)
    return 0


if __name__ == "__main__":
    sys.exit(main())
