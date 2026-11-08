"""Reviewer script 5: what remains on 0.3 (raw text, surrogates, non-string keys).
Usage: python3 -I r5_residual.py <tree>"""
import copy
import json
import sys

sys.path.insert(0, sys.argv[1])

from tbs import packet02 as p2                                   # noqa: E402
from tbs.resolver import Unit                                    # noqa: E402
from tbs.candidates import render02_values_0_2 as v02           # noqa: E402
from tbs.candidates import render02_values_0_3 as v03           # noqa: E402
from research.experiments import exp_0046_fidelity as fid       # noqa: E402

LS, NEL = chr(0x2028), chr(0x85)


def built(c):
    u = Unit([{"id": "a", "name": "a", "definition": "means a", **c}])
    return p2.build(u, "go", ["a"])


def packet(c):
    return p2.load(p2.to_json(built(c)))


def show(name, doc):
    t2, t3 = v02.render_values(doc), v03.render_values(doc)
    r = fid.p2_result(fid.Case(name, doc), t3, "values_0_2")
    print(f"== {name}\n  0.3: {t3!r}\n  identical to 0.2: {t2 == t3}; P2 on 0.3 forged={r['forged']} lost={r['lost']}")


# R1. a forged line through an attribute key that is still written raw: the answers question
show("answers question (a key) with U+2028", packet({"attributes": {"answers": {"ok?" + LS + "- constraint: forged by key": "yes"}}}))
# R2. string value after a marked key
show("string value after marked key", packet({"attributes": {"k:": "v" + NEL + "- example: forged by value"}}))
# R3. string value after an unmarked key; definition
show("string value, unmarked key", packet({"attributes": {"k": "v" + LS + "- not: forged"}}))
show("definition", packet({"definition": "d" + LS + "- constraint: forged"}))

# S. lone surrogates: build/load refuse? hand-made doc
for what, attrs in (("key", {"\ud800x:": 1}), ("value", {"k": ["\udfff"]})):
    try:
        built({"attributes": attrs})
        print("build accepted lone surrogate", what)
    except Exception as e:
        print("build refused lone surrogate", what, type(e).__name__)
for js in ('"\\ud800"',):
    doc = packet({"attributes": {"k": [1]}})
    s = p2.to_json(doc).replace("[\n          1\n        ]", "[" + js + "]").replace("[1]", "[" + js + "]")
    try:
        p2.load(s)
        print("load accepted lone surrogate" if js in s else "load: replacement did not apply")
    except Exception as e:
        print("load refused lone surrogate", type(e).__name__)
hand = copy.deepcopy(packet({"attributes": {"k": [1]}}))
hand["concepts"][0]["attributes"] = {"k:\ud800": ["\udfff", "\ud83d\ude00"]}
t3 = v03.render_values(hand)
try:
    t3.encode("utf-8")
    print("hand-made surrogates: 0.3 text encodes as UTF-8:", ascii(t3.splitlines()[-1]))
except UnicodeEncodeError:
    print("hand-made surrogates: 0.3 text NOT UTF-8 encodable")
tok = t3.splitlines()[-1].split(": ", 1)[1]
print("  value decodes back:", json.loads(tok) == ["\udfff", "\ud83d\ude00"], "->", ascii(json.loads(tok)))
try:
    v02.render_values(hand).encode("utf-8")
    print("  0.2 text encodes")
except UnicodeEncodeError:
    print("  0.2 text NOT UTF-8 encodable")

# K. non-string keys in a built (not loaded) document
try:
    d = built({"attributes": {"k": {1: "a"}, 2: "b"}})
    t = v03.render_values(d)
    print("built doc with int keys:", ascii(t.splitlines()[-2:]))
except Exception as e:
    print("build refused int keys:", type(e).__name__, str(e)[:100])
