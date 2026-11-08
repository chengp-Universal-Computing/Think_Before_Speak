"""C2 probes (reviewer vnext-infra-fixes3): is parse_packet, and identity through each argument,
total? Runs against the scratch work copy; writes nothing to disk."""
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

print("module file:", S.__file__)
print("python:", sys.version.split()[0], "recursionlimit:", sys.getrecursionlimit(),
      "int_max_str_digits:", sys.get_int_max_str_digits())

sfs = T.example()
prose, pj, md = T.arms(sfs)
base = json.loads(pj)


def outcome(fn, *a):
    try:
        r = fn(*a)
        return "returned", r
    except BaseException as e:  # noqa: BLE001
        tb = traceback.extract_tb(e.__traceback__)
        where = [f"{f.filename.replace(ROOT + '/', '')}:{f.lineno}" for f in tb][-3:]
        return f"RAISED {type(e).__name__}: {str(e)[:90]}", where


def probe(label, packet_json, packet_markdown=md):
    lo = outcome(packet02.load, packet_json) if isinstance(packet_json, (str, bytes, bytearray)) else ("n/a", None)
    pp = outcome(S.parse_packet, packet_json, packet_markdown)
    idn = outcome(S.identity, sfs, prose, packet_json, packet_markdown)
    lo_s = lo[0] if lo[0] != "returned" else "load returned"
    if pp[0] == "returned":
        pp_s = "parse_packet problems: " + repr([p[:80] for p in pp[1][2]][:2])
    else:
        pp_s = f"parse_packet {pp[0]} at {pp[1]}"
    if idn[0] == "returned":
        id_s = "identity " + idn[1]["outcome"] + " " + repr([p[:70] for p in idn[1]["problems"] if p.startswith("arm D:")][:1])
    else:
        id_s = f"identity {idn[0]} at {idn[1]}"
    print(f"[{label}]\n   {lo_s}\n   {pp_s}\n   {id_s}")


def rehash(doc):
    for c in doc["concepts"]:
        c["hash"] = concept_digest(c)
    doc["hash"] = packet02.packet_digest(doc)
    return doc


def variant(change):
    d = copy.deepcopy(base)
    change(d)
    try:
        rehash(d)
    except BaseException as e:  # noqa: BLE001
        return None, f"rehash raised {type(e).__name__}: {str(e)[:80]}"
    try:
        return packet02.to_json(d), ""
    except BaseException as e:  # noqa: BLE001
        return None, f"to_json raised {type(e).__name__}: {str(e)[:80]}"


print("\n== A. parse_packet / identity through packet_json (str inputs)")
probe("A0 canonical packet (control)", pj)
huge = pj.replace('"schema"', '"x": 1' + "0" * 5000 + ', "schema"', 1)
probe("A1 FY1: a 5001-digit integer at top level", huge)
probe("A1b a 5001-digit integer inside a concept attribute",
      pj.replace('"role": "essential"', '"role": 1' + "0" * 5000, 1))
for n in (1000, 100000, 1000000):
    probe(f"A2 '[' * {n}", "[" * n)
for n in (1000, 100000):
    probe(f"A2b '{{\"a\":' * {n}", '{"a":' * n)

# deep but loadable nesting inside an attribute value, digests recomputed
for depth in (200, 400, 800, 950):
    def ch(d, depth=depth):
        d["concepts"][0]["attributes"]["deep"] = json.loads("[" * depth + "]" * depth)
    txt, why = variant(ch)
    if txt is None:
        print(f"[A3 deep attribute value, depth {depth}] could not build: {why}")
    else:
        probe(f"A3 deep attribute value, depth {depth} (digests recomputed)", txt)

# verified-shape packets whose concept fields have types render_markdown may not handle
for label, change in [
    ("A4 attributes a list of pairs", lambda d: d["concepts"][0].__setitem__("attributes", [["role", "essential"], ["status", "Current"]])),
    ("A5 attributes a string", lambda d: d["concepts"][0].__setitem__("attributes", "role")),
    ("A5b attributes an int", lambda d: d["concepts"][0].__setitem__("attributes", 7)),
    ("A5c attributes null", lambda d: d["concepts"][0].__setitem__("attributes", None)),
    ("A6 definition an int", lambda d: d["concepts"][0].__setitem__("definition", 5)),
    ("A6b definition a list", lambda d: d["concepts"][0].__setitem__("definition", ["x"])),
    ("A6c definition null", lambda d: d["concepts"][0].__setitem__("definition", None)),
    ("A7 kind an int", lambda d: d["concepts"][0].__setitem__("kind", 5)),
    ("A8 status attribute an int", lambda d: d["concepts"][0]["attributes"].__setitem__("status", 5)),
    ("A9 confidence NaN-free string", lambda d: d["concepts"][0].__setitem__("confidence", "high")),
    ("A10 version a string", lambda d: d["concepts"][0].__setitem__("version", "one")),
    ("A11 open_questions with an int", lambda d: d["concepts"][-1].__setitem__("open_questions", [5])),
    ("A12 intent with a newline", lambda d: d.__setitem__("intent", "Ship\nthe fix.")),
    ("A13 name with a newline", lambda d: d["concepts"][0].__setitem__("name", "release\ndate")),
]:
    txt, why = variant(change)
    if txt is None:
        print(f"[{label}] could not build: {why}")
    else:
        probe(label + " (digests recomputed)", txt)

probe("A14 lone surrogate escape in intent", pj.replace('"intent": "Ship the fix."', '"intent": "Ship \\ud800"', 1))
probe("A15 not JSON", "{")
probe("A16 empty string", "")
probe("A17 JSON null", "null")
probe("A18 NaN at top level", pj.replace('"schema"', '"x": NaN, "schema"', 1))

print("\n== B. parse_packet with non-str packet_json (identity guards these)")
for label, v in [("None", None), ("int", 1), ("bytes of the canonical JSON", pj.encode()),
                 ("invalid UTF-8 bytes", b"\xff\xfe\xfd"), ("list", [])]:
    pp = outcome(S.parse_packet, v, md)
    idn = outcome(S.identity, sfs, prose, v, md)
    print(f"[B {label}] parse_packet: {pp[0] if pp[0] != 'returned' else 'problems ' + repr(pp[1][2][:1])}"
          f" | identity: {idn[0] if idn[0] != 'returned' else idn[1]['outcome'] + ' ' + repr(idn[1]['problems'][:1])}")
pm = outcome(S.parse_markdown, None)
print(f"[B parse_markdown(None)] {pm[0] if pm[0] != 'returned' else 'problems ' + repr(pm[1][2])}")

print("\n== C. identity through sfs (Python values outside JSON)")
bad_sfs = {
    "C1 a dict with an int key": {1: "a", "schema": "tbs.sfs/0.1"},
    "C2 a fact with an int key": {**copy.deepcopy(sfs), "facts": [{**sfs["facts"][0], 1: "x"}]},
    "C3 a source with an int key": {**copy.deepcopy(sfs), "facts": [{**sfs["facts"][0], "source": [{"document": "thread.md", "span": "x", 2: 3}]}]},
    "C4 a set as facts": {**copy.deepcopy(sfs), "facts": {"a"}},
    "C5 a str subclass id": None,
}
for label, v in bad_sfs.items():
    if v is None:
        continue
    r = outcome(S.identity, v, prose, pj, md)
    print(f"[{label}] identity: {r[0] if r[0] != 'returned' else r[1]['outcome'] + ' ' + repr(r[1]['problems'][:1])} {r[1] if r[0] != 'returned' else ''}")
print("PROBE_DONE")
