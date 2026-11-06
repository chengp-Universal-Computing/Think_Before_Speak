"""Reviewer script 2: adversarial inputs for values 0.3 (two oracles: my own line/round-trip check,
and EXP-0046's strict reader P2). Usage: python3 -I r2_adversarial.py <tree>"""
import json
import math
import sys
import unicodedata
from collections import Counter

sys.path.insert(0, sys.argv[1])

from tbs import packet02 as p2                                   # noqa: E402
from tbs.resolver import Unit                                    # noqa: E402
from tbs.candidates import render02_values_0_2 as v02           # noqa: E402
from tbs.candidates import render02_values_0_3 as v03           # noqa: E402
from research.experiments import exp_0046_fidelity as fid       # noqa: E402

ESC = {"Cc", "Cf", "Zl", "Zp", "Cs"}
ALL = [chr(i) for i in range(0x110000)]
BOUNDARIES = [ch for ch in ALL if len(("a" + ch + "b").splitlines()) == 2]
CATS = [ch for ch in ALL if unicodedata.category(ch) in ("Cc", "Cf", "Zl", "Zp")]
SURR = [ch for ch in ALL if unicodedata.category(ch) == "Cs"]
print("unidata", unicodedata.unidata_version)
print("splitlines boundaries:", [hex(ord(c)) for c in BOUNDARIES])
print("boundary categories:", Counter(unicodedata.category(c) for c in BOUNDARIES))
print("Cc/Cf/Zl/Zp chars:", len(CATS), Counter(unicodedata.category(c) for c in CATS),
      "above U+FFFF:", sum(ord(c) > 0xFFFF for c in CATS), " Cs:", len(SURR))
assert all(unicodedata.category(c) in ESC for c in BOUNDARIES)


def same(a, b):
    """Deep equality with types (bool is not int, int is not float)."""
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return list(a.keys()) == list(b.keys()) and all(same(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    if isinstance(a, float) and math.isnan(a):
        return math.isnan(b)
    return a == b


def my_token(x):
    """Independent expectation: stdlib ensure_ascii escape for each escaped-category character."""
    return "".join(json.dumps(ch)[1:-1] if unicodedata.category(ch) in ESC else ch
                   for ch in json.dumps(x, ensure_ascii=False))


def packet(attrs):
    u = Unit([{"id": "a", "name": "a", "definition": "means a", "attributes": attrs}])
    return p2.load(p2.to_json(p2.build(u, "go", ["a"])))


DEC = json.JSONDecoder()
stats = Counter()
problems = []


def check_token(tok, x, where):
    stats["tokens"] += 1
    try:
        back = json.loads(tok)
    except ValueError:
        problems.append(("token-undecodable", where, tok[:80]))
        back = object()
    if not same(back, x):
        problems.append(("roundtrip", where, tok[:80]))
    if any(unicodedata.category(ch) in ESC for ch in tok):
        problems.append(("raw-escaped-cat-in-token", where, tok[:80]))
    if tok != my_token(x):
        problems.append(("token!=stdlib-escape", where, tok[:80]))
    if json.dumps(x, ensure_ascii=False) == tok:
        stats["token_identical_to_0.2"] += 1


def expect_value(rest, v, where):
    """rest: the text after 'key: ' (or ' -> '); v: the packet value."""
    if isinstance(v, str):
        if rest != v.rstrip():
            problems.append(("raw-value", where, rest[:60]))
    else:
        check_token(rest, v, where)


def oracle_mine(doc, attrs, name):
    text = v03.render_values(doc)
    lines = text.split("\n")
    if lines[-1] != "" or text.splitlines() != lines[:-1]:
        problems.append(("boundary-in-output", name, ""))
    lines = lines[:-1]
    want = 0
    body = lines[3:]
    if lines[:3] != ["## Concepts", "### a", "means a"]:
        problems.append(("head", name, lines[:3]))
    i = 0
    items = [] if attrs is None else [("attributes", attrs)] if not isinstance(attrs, dict) else list(attrs.items())
    for k, v in items:
        if not isinstance(attrs, dict):
            want += 1
            ln = body[i] if i < len(body) else ""
            i += 1
            if not ln.startswith("- attributes: "):
                problems.append(("attributes-line", name, ln[:60]))
                continue
            check_token(ln[len("- attributes: "):], v, name)
        elif k == "answers" and isinstance(v, dict):
            for q, a in v.items():
                want += 1
                ln = body[i] if i < len(body) else ""
                i += 1
                pre = f"- clarified: {q} -> "
                if not (ln + " ").startswith(pre):
                    problems.append(("clarified-line", name, ln[:60]))
                    continue
                expect_value(ln[len(pre):], a, name)
        else:
            want += 1
            ln = body[i] if i < len(body) else ""
            i += 1
            marked = v02.key_text(k) != k
            if marked != (v03.key_text(k) != k):
                problems.append(("marking-differs", name, k[:40]))
            if marked:
                if not ln.startswith("- attribute "):
                    problems.append(("marked-line", name, ln[:60]))
                    continue
                rest = ln[len("- attribute "):]
                try:
                    _, end = DEC.raw_decode(rest)
                except ValueError:
                    problems.append(("key-token-undecodable", name, rest[:60]))
                    continue
                check_token(rest[:end], k, name)
                if not (rest[end:] + " ").startswith(": "):
                    problems.append(("after-key", name, rest[end:end + 20]))
                    continue
                expect_value(rest[end + 2:], v, name)
            else:
                pre = f"- {k}: "
                if not (ln + " ").startswith(pre):
                    problems.append(("plain-line", name, ln[:60]))
                    continue
                expect_value(ln[len(pre):], v, name)
    if len(lines) != 3 + want:
        problems.append(("line-count", name, f"{len(lines)} != {3 + want}"))
    # simple structural classifier (raw and NFKC): lines that read as fields the packet does not have
    for ln in body:
        for norm in (ln.casefold(), unicodedata.normalize("NFKC", ln).casefold()):
            if norm.startswith(("#", "- constraint:", "- example:", "- not:", "- also called:")):
                problems.append(("forged-structural", name, ln[:60]))
                break
    return text


def oracle_p2(doc, text, name, tally):
    r = fid.p2_result(fid.Case(name, doc), text, "values_0_2")
    ok = not (r["forged"] or r["lost"] or r["labels"])
    tally[ok] += 1
    return r, ok


def run_case(name, attrs, kind, tally02, tally03, diffs):
    try:
        doc = packet(attrs)
    except Exception as e:                       # build or load refused
        stats["refused:" + type(e).__name__] += 1
        return
    stats["cases"] += 1
    stats["cases:" + kind] += 1
    t3 = oracle_mine(doc, attrs, name)
    t2 = v02.render_values(doc)
    r3, ok3 = oracle_p2(doc, t3, name, tally03)
    _, _ = oracle_p2(doc, t2, name, tally02)
    if not ok3:
        problems.append(("P2-on-0.3", name, r3))
    if t2 != t3:
        diffs[kind] += 1
        stats["differ"] += 1
        # every difference must be at an escape: undo 0.3's escapes of escaped-category chars only
        # and compare with 0.2 joined back on the boundaries 0.2 introduced
        stats["differ_explained_by_escapes"] += explain(t2, t3)
        if not explain(t2, t3):
            print("UNEXPLAINED", ascii(name))
        if len(t2.splitlines()) == len(t3.splitlines()):
            stats["differ_same_linecount"] += 1
    else:
        stats["identical"] += 1



import re as _re
_PAT = _re.compile(r"\\\\|\\u(d[89ab][0-9a-f]{2})\\u(d[c-f][0-9a-f]{2})|\\u([0-9a-f]{4})")


def _unescape(line):
    def sub(m):
        if m.group(0) == "\\\\":
            return m.group(0)
        if m.group(1):
            hi, lo = int(m.group(1), 16), int(m.group(2), 16)
            ch = chr(0x10000 + ((hi - 0xD800) << 10) + (lo - 0xDC00))
        else:
            ch = chr(int(m.group(3), 16))
        return ch if unicodedata.category(ch) in ESC and ord(ch) >= 0x20 else m.group(0)   # json.dumps escapes U+0000-U+001F itself
    return _PAT.sub(sub, line)


def explain(t2, t3):
    out = []
    for ln in t3.split("\n")[:-1]:
        u = _unescape(ln)
        out += [ln] if u == ln else v02.text_lines([u])
    return "\n".join(out) + "\n" == t2

tally02, tally03, diffs = Counter(), Counter(), Counter()
# 1. every Cc/Cf/Zl/Zp character (all boundaries are among them) in keys, nested values, attributes, answers
for ch in CATS:
    h = f"U+{ord(ch):04X}"
    run_case(h + " key-forge", {"k" + ch + "- constraint: forged": "v"}, "key", tally02, tally03, diffs)
    run_case(h + " key-alone", {ch: "v"}, "key", tally02, tally03, diffs)
    run_case(h + " key-edges", {ch + ch + "x" + ch: 1}, "key", tally02, tally03, diffs)
    run_case(h + " nested", {"n": ["v" + ch + "- not: forged", {"kk" + ch + "- example: f": [ch, {ch: ch}]}],
                             "m": {"deep": [[[[{"z" + ch: "y" + ch + "### H"}]]]]}}, "value", tally02, tally03, diffs)
    run_case(h + " attributes", ["p" + ch + "### H", {"q" + ch: ch}], "attributes", tally02, tally03, diffs)
    run_case(h + " answers", {"answers": {"q?": ["a" + ch + "- clarified: x -> y"], "r?": {"s" + ch: None},
                                          "t?": "plain"}}, "answer", tally02, tally03, diffs)
# 2. \r\n and mixed boundary runs
for s in ("\r\n", "\n\r", "\r\r\n", "\x1c\x1d\x1e", "  \x85\x0b\x0c"):
    run_case("run " + repr(s), {"x" + s + "- constraint: f" + s: [s, {s: s}]}, "key", tally02, tally03, diffs)
# 3. above U+FFFF: escaped Cf and raw non-escaped (emoji, private use, unassigned, U+10FFFF)
for cp in (0xE0001, 0xE0020, 0xE007F, 0x1D173, 0x13430, 0x1BCA0, 0x110BD, 0x1F600, 0xF0000, 0x10FFFF, 0xE0080):
    ch = chr(cp)
    run_case(f"astral U+{cp:X}", {"a:" + ch: [ch, {ch: ch}], "b": ch + "x"}, "astral", tally02, tally03, diffs)
# 4. keys that mimic reserved lines (raw, case, whitespace; NFKC look-alikes are F9 and checked apart)
reserved = ["constraint", "Constraint", "CONSTRAINT", " constraint", "constraint ", "constraint x", "constraint\tx",
            "constraint x", "constraint　x", "con­straint", "con​straint", "example", "Example x",
            "not", "NOT", "not  x", "clarified", "Clarified q", "attribute", "attribute x", "also called",
            "Also  Called", "also called", "also called", "also called x", "constraint:", "- constraint",
            "#", "## Notes", "### b `b`", "a -> b", "`a`", "", " ", " ", "conſtraint"]
for k in reserved:
    run_case("reserved " + repr(k), {k: "v"}, "reserved", tally02, tally03, diffs)
compat = ["ｃｏｎｓｔｒａｉｎｔ", "ⅽonstraint", "ｎｏｔ",
          "ℯxample", "ａｌｓｏ ｃａｌｌｅｄ"]
f9 = []
for k in compat:
    d = packet({k: "v"})
    t = v03.render_values(d)
    r = fid.p2_result(fid.Case("c", d), t, "values_0_2")
    f9.append((k, v02.key_text(k) != k, t.splitlines()[-1], r["forged"], t == v02.render_values(d)))
# 5. nested, types, empty, long, backslashes and literal escapes
BS = chr(0x5C)
misc = {
    "types": {"i": 0, "f": -0.0, "big": 10 ** 30, "fl": 1e308, "t": True, "fa": False, "n": None, "s": "",
              "l": [], "d": {}, "mix": [1, 1.5, "x", None, True, [], {}]},
    "deep": {"d": json.loads("[" * 200 + "1" + "]" * 200)},
    "deepobj": {"d": json.loads('{"a":' * 150 + "1" + "}" * 150)},
    "empty key": {"": [chr(0x2028)]},
    "bs literal escape": {"k:" + BS + "u2028": [BS + "u2028", BS + chr(0x2028), BS + BS + "u2028", '"' + BS + '"']},
    "bs before sep": {"q:" + BS: [BS + chr(0x2028) + "- not: f", BS + chr(0x85)]},
    "quotes": {'a": "b': ['"]}, "- not: x', {'": ': chr(0x2029)}]},
    "long": {("x" * 997 + chr(0x2028)) * 200 + ":": [("y" * 997 + chr(0x85)) * 200]},
    "answers types": {"answers": {"q1?": 1, "q2?": None, "q3?": [chr(0x2028)], "q4?": {"": ""}}},
    "attributes str": "plain" + chr(0x2028) + "- constraint: f",
    "attributes num": 3.25,
    "attributes list": [chr(0x2029), {"answers": chr(0x85)}],
}
for name, attrs in misc.items():
    run_case("misc " + name, attrs, "misc", tally02, tally03, diffs)

print("stats:", dict(stats))
print("P2 holds on 0.2:", dict(tally02), " on 0.3:", dict(tally03))
print("cases that differ by kind:", dict(diffs))
print("problems:", len(problems))
for p in problems[:40]:
    print("  ", ascii(p)[:300])
print("F9 compat keys (key, marked, last line, P2 forged, identical to 0.2):")
for row in f9:
    print("  ", ascii(row))
