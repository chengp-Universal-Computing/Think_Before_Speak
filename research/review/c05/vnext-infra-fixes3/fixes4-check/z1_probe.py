"""Z1/Z3 probe: is parse_packet / identity total through the packet JSON (digests recomputed)?
Run from the copy's root: python3 -B /tmp/claude-501/s10rev-fx4/scratch/z1_probe.py"""
import copy, json, os, sys
sys.path.insert(0, os.getcwd())
from research.benchmarks import selected_fact_set as S
from tbs import packet02
from tbs.canonical import concept_digest
import tests.test_selected_fact_set as T

sfs = T.example()
prose, pj, md = T.arms(sfs)
base = json.loads(pj)
print("baseline identity:", S.identity(sfs, prose, pj, md)["outcome"], "parse_packet problems:", S.parse_packet(pj, md)[2])

def deep(n):
    x = []
    for _ in range(n):
        x = [x]
    return x

VALUES = [None, 0, 1, -1, 1.5, True, False, "", "x", [], [1], ["a", "b"], [None], [[]], {}, {"a": 1},
          {"a": "b"}, [{"a": 1}], deep(50), "DEEP900", float("inf")]

def val(v):
    return deep(900) if v == "DEEP900" else copy.deepcopy(v)

summary = {"load_refused": 0, "problem": 0, "EXCEPTION": 0, "PASS_LEAK": 0}
exc_cases = []

def check(label, doc, recompute_concepts=True):
    try:
        if recompute_concepts:
            for c in doc.get("concepts", []) if isinstance(doc.get("concepts"), list) else []:
                if isinstance(c, dict):
                    try:
                        c["hash"] = concept_digest(c)
                    except Exception:
                        pass
        try:
            doc["hash"] = packet02.packet_digest(doc)
        except Exception:
            pass
        text = packet02.to_json(doc)
    except Exception as e:
        text = json.dumps(doc, allow_nan=True)
    try:
        packet02.load(text)
        loaded = True
    except BaseException:
        loaded = False
    try:
        r = S.parse_packet(text, md)
        i = S.identity(sfs, prose, text, md)
    except BaseException as e:
        summary["EXCEPTION"] += 1
        exc_cases.append(f"{label}: {type(e).__name__}: {str(e)[:80]} (load accepted: {loaded})")
        return
    if i["outcome"] == "PASS" and text != pj:
        summary["PASS_LEAK"] += 1
        exc_cases.append(f"{label}: identity PASS for a non-canonical packet")
    if not loaded:
        summary["load_refused"] += 1
    else:
        summary["problem"] += 1
        if not r[2] and text != pj:
            print(f"  note: {label}: load accepts, parse_packet gives NO problem; identity {i['outcome']}")

concept_fields = sorted(base["concepts"][0])
print("concept fields:", concept_fields)
for ci in (0, 1, len(base["concepts"]) - 1):
    for field in concept_fields:
        if field == "hash":
            continue
        for v in VALUES:
            d = copy.deepcopy(base)
            d["concepts"][ci][field] = val(v)
            check(f"concept[{ci}].{field}={str(v)[:20]}", d)
    # attribute values and an extra concept field
    for v in VALUES:
        d = copy.deepcopy(base); d["concepts"][ci]["attributes"]["role"] = val(v)
        check(f"concept[{ci}].attributes.role={str(v)[:20]}", d)
        d = copy.deepcopy(base); d["concepts"][ci]["attributes"]["extra"] = val(v)
        check(f"concept[{ci}].attributes.extra={str(v)[:20]}", d)
        d = copy.deepcopy(base); d["concepts"][ci]["zzz"] = val(v)
        check(f"concept[{ci}].zzz={str(v)[:20]}", d)
    d = copy.deepcopy(base); del d["concepts"][ci]["attributes"]
    check(f"concept[{ci}] without attributes", d)
for field in sorted(base):
    if field == "hash":
        continue
    for v in VALUES:
        d = copy.deepcopy(base)
        d[field] = val(v)
        check(f"top.{field}={str(v)[:20]}", d)
for v in VALUES:
    d = copy.deepcopy(base); d["concepts"].append(val(v))
    check(f"concepts+={str(v)[:20]}", d)
    d = copy.deepcopy(base); d["concepts"] = [val(v)]
    check(f"concepts=[{str(v)[:20]}]", d)
    if isinstance(base.get("closure"), dict):
        for k in sorted(base["closure"]):
            d = copy.deepcopy(base); d["closure"][k] = val(v)
            check(f"closure.{k}={str(v)[:20]}", d)
print("summary:", summary)
print("exceptions / leaks:", len(exc_cases))
for x in exc_cases[:40]:
    print("  ", x)
# F3 cases from the review
for label, f in (("parse_packet(None, md)", lambda: S.parse_packet(None, md)),
                 ("parse_packet(pj, None)", lambda: S.parse_packet(pj, None)),
                 ("parse_packet(b'..', md)", lambda: S.parse_packet(pj.encode(), md)),
                 ("identity int-key SFS", lambda: S.identity({1: "a", "schema": "tbs.sfs/0.1"}, prose, pj, md)["outcome"]),
                 ("problems int-key SFS", lambda: S.problems({1: "a", "schema": "tbs.sfs/0.1"})),
                 ("problems None-key fact", lambda: S.problems({**sfs, "facts": [{**sfs["facts"][0], None: 1}]})),
                 ("problems tuple-key source", lambda: S.problems({**sfs, "facts": [{**sfs["facts"][0], "source": [{"document": "a", "span": "0-1", (1,): 2}]}]})),
                 ("identity None-key fact", lambda: S.identity({**sfs, "facts": [{**sfs["facts"][0], None: 1}]}, prose, pj, md)["outcome"]),
                 ("identity(sfs, None, pj, md)", lambda: S.identity(sfs, None, pj, md)["outcome"]),
                 ("identity(sfs, prose, 7, md)", lambda: S.identity(sfs, prose, 7, md)["outcome"]),
                 ("identity(sfs, prose, pj, b'')", lambda: S.identity(sfs, prose, pj, b"")["outcome"]),
                 ("parse_markdown(None)", lambda: S.parse_markdown(None)[2]),
                 ("parse_prose(None)", lambda: S.parse_prose(None)[2]),
                 ("problems(status=[])", lambda: S.problems({**sfs, "facts": [{**sfs["facts"][0], "status": []}]})[:1]),
                 ):
    try:
        print(f"F3 {label}: {f()}")
    except BaseException as e:
        print(f"F3 {label}: EXCEPTION {type(e).__name__}: {str(e)[:80]}")
print("Z1_DONE")
