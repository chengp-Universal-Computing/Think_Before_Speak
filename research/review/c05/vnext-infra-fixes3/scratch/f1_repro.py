"""F1 reproduction: a packet JSON that tbs.packet02.load accepts makes parse_packet and identity
raise (render_markdown at selected_fact_set.py:583, outside the try). Writes one crafted packet
file under the scratch directory and runs the product CLI's render on it there."""
import copy
import json
import subprocess
import sys

ROOT = "/tmp/claude-501/s10rev-code/scratch/work"
sys.path.insert(0, ROOT)
from research.benchmarks import selected_fact_set as S  # noqa: E402
from tbs import packet02  # noqa: E402
from tbs.canonical import concept_digest  # noqa: E402
import tests.test_selected_fact_set as T  # noqa: E402

sfs = T.example()
prose, pj, md = T.arms(sfs)
doc = copy.deepcopy(json.loads(pj))
doc["concepts"][0]["attributes"] = []
doc["concepts"][0]["hash"] = concept_digest(doc["concepts"][0])
doc["hash"] = packet02.packet_digest(doc)
bad = packet02.to_json(doc)
packet02.load(bad)
print("packet02.load: accepted")
for label, fn in (("parse_packet", lambda: S.parse_packet(bad, md)),
                  ("identity", lambda: S.identity(sfs, prose, bad, md))):
    try:
        fn()
        print(label, ": returned")
    except Exception as e:  # noqa: BLE001
        print(label, ": RAISED", type(e).__name__, e)
path = "/tmp/claude-501/s10rev-code/scratch/f1_packet.json"
open(path, "w", encoding="utf-8").write(bad)
for cmd in ("verify", "render"):
    p = subprocess.run([sys.executable, "-B", "-m", "tbs", cmd, path], cwd=ROOT, capture_output=True, text=True)
    tail = (p.stderr.strip().splitlines() or [""])[-1]
    print(f"python3 -m tbs {cmd}: exit {p.returncode}; stdout {p.stdout.strip()[:60]!r}; last stderr line {tail[:90]!r}")
