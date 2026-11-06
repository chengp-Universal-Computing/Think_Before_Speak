"""C2: deep nesting inside one concept attribute value, digests recomputed. Where does it fail:
in packet02.load (inside parse_packet's try) or after it (outside)? Writes nothing to disk."""
import copy
import json
import sys
import traceback

ROOT = "/tmp/claude-501/s10rev-code/scratch/work"
sys.path.insert(0, ROOT)
from research.benchmarks import selected_fact_set as S  # noqa: E402
from tbs import packet02  # noqa: E402
from tbs.canonical import concept_digest  # noqa: E402
import tests.test_selected_fact_set as T  # noqa: E402

sfs = T.example()
prose, pj, md = T.arms(sfs)
base = json.loads(pj)


def where(e):
    return [f"{f.filename.replace(ROOT + '/', '')}:{f.lineno}" for f in traceback.extract_tb(e.__traceback__)][:3]


for depth in (3000, 20000, 100000):
    d = copy.deepcopy(base)
    try:
        d["concepts"][0]["attributes"]["deep"] = json.loads("[" * depth + "]" * depth)
        d["concepts"][0]["hash"] = concept_digest(d["concepts"][0])
        d["hash"] = packet02.packet_digest(d)
        text = packet02.to_json(d)
    except BaseException as e:  # noqa: BLE001
        print(f"depth {depth}: could not build: {type(e).__name__}: {str(e)[:80]}")
        continue
    for fn, args in (("load", (text,)), ("parse_packet", (text, md)), ("identity", (sfs, prose, text, md))):
        f = {"load": packet02.load, "parse_packet": S.parse_packet, "identity": S.identity}[fn]
        try:
            r = f(*args)
            if fn == "parse_packet":
                r = r[2][:2]
            elif fn == "identity":
                r = (r["outcome"], [p for p in r["problems"] if p.startswith("arm D:")][:2])
            else:
                r = "returned"
            print(f"depth {depth}: {fn}: {r}")
        except BaseException as e:  # noqa: BLE001
            print(f"depth {depth}: {fn} RAISED {type(e).__name__}: {str(e)[:70]} at {where(e)}")
print("DEEP_DONE")
