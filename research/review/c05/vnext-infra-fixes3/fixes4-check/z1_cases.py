import copy, json, os, sys
sys.path.insert(0, os.getcwd())
from research.benchmarks import selected_fact_set as S
from tbs import packet02
from tbs.canonical import concept_digest
import tests.test_selected_fact_set as T
sfs = T.example(); prose, pj, md = T.arms(sfs); base = json.loads(pj)
def rep(field, value, ci=0):
    d = copy.deepcopy(base); d["concepts"][ci][field] = value
    d["concepts"][ci]["hash"] = concept_digest(d["concepts"][ci]); d["hash"] = packet02.packet_digest(d)
    return packet02.to_json(d)
for field, value in (("attributes", []), ("attributes", "x"), ("attributes", 1), ("attributes", None),
                     ("definition", 1), ("definition", []), ("definition", None), ("kind", None),
                     ("open_questions", "q"), ("relations", {}), ("examples", ""), ("confidence", "high")):
    t = rep(field, value)
    try:
        packet02.load(t); ld = "load accepts"
    except Exception as e:
        ld = "load refuses"
    print(f"{field}={value!r}: {ld}; parse_packet {S.parse_packet(t, md)[2]}; identity {S.identity(sfs, prose, t, md)['outcome']}")
