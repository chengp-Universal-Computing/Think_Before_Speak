"""EXP-0047: agreement between the two readers' classes (raw, Cohen's kappa, per receiver), and the
disagreements. Reads the committed copies research/experiments/EXP-0047/reader1_classes.json and
reader2_classes.json, and builds the worksheet in-process. Runner session 61 (2026-11-05).

    python3 research/experiments/EXP-0047/agreement.py
"""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from research.experiments.exp_0047_wrong_values import CLASSES, worksheet  # noqa: E402

ws = worksheet()
items = [i["item"] for i in ws["items"]]
recv = {i["item"]: i["receiver"] for i in ws["items"]}
r = {}
for k in (1, 2):
    p = ROOT / f"research/experiments/EXP-0047/reader{k}_classes.json"
    r[k] = json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}
both = [i for i in items if i in r[1] and i in r[2]]
print("classed: reader1", len([i for i in items if i in r[1]]), "reader2", len([i for i in items if i in r[2]]),
      "both", len(both))
bad = {k: sorted({v.get("class") for v in r[k].values()} - set(CLASSES)) for k in (1, 2)}
print("unknown classes:", bad)
agree = [i for i in both if r[1][i]["class"] == r[2][i]["class"]]
print("class agreement:", len(agree), "of", len(both))
if both:
    n = len(both)
    po = len(agree) / n
    c1 = Counter(r[1][i]["class"] for i in both)
    c2 = Counter(r[2][i]["class"] for i in both)
    pe = sum(c1[c] * c2[c] for c in CLASSES) / (n * n)
    print("cohen kappa:", round((po - pe) / (1 - pe), 3) if pe < 1 else "undefined (one class)")
    ip = [i for i in both if bool(r[1][i].get("in_packet")) == bool(r[2][i].get("in_packet"))]
    print("in_packet agreement:", len(ip), "of", n)
for k in (1, 2):
    for m in ("haiku", "sonnet"):
        print(f"reader{k} {m}", dict(sorted(Counter(r[k][i]["class"] for i in items if i in r[k] and recv[i] == m).items())),
              "in_packet true:", sum(1 for i in items if i in r[k] and recv[i] == m and r[k][i].get("in_packet")))
print("disagreements:")
for i in both:
    if r[1][i]["class"] != r[2][i]["class"] or bool(r[1][i].get("in_packet")) != bool(r[2][i].get("in_packet")):
        print(" ", i, "|", r[1][i]["class"], r[1][i].get("in_packet"), "|", r[2][i]["class"], r[2][i].get("in_packet"))
