"""Reviewer script 7: distinct packets that 0.3 renders identically (string vs JSON; invisible non-Cf)."""
import sys
import unicodedata
sys.path.insert(0, sys.argv[1])
from tbs import packet02 as p2                                   # noqa: E402
from tbs.resolver import Unit                                    # noqa: E402
from tbs.candidates import render02_values_0_2 as v02           # noqa: E402
from tbs.candidates import render02_values_0_3 as v03           # noqa: E402


def packet(attrs):
    return p2.load(p2.to_json(p2.build(Unit([{"id": "a", "name": "a", "definition": "means a", "attributes": attrs}]),
                                       "go", ["a"])))


BS, LS = chr(0x5C), chr(0x2028)
pairs = {
    "list with U+2028 vs string with literal escape": ({"k": ["p" + LS + "q"]}, {"k": '["p' + BS + 'u2028q"]'}),
    "plain list vs string (pre-existing)": ({"k": ["x"]}, {"k": '["x"]'}),
}
for name, (a, b) in pairs.items():
    da, db = packet(a), packet(b)
    print(name)
    print("   0.3 same text:", v03.render_values(da) == v03.render_values(db), ascii(v03.render_values(da).splitlines()[-1]))
    print("   0.2 same text:", v02.render_values(da) == v02.render_values(db),
          "| markdown control same:", p2.render_markdown(da) == p2.render_markdown(db))
for cp in (0x034F, 0xFE0F, 0x3164, 0x115F, 0xE0100):
    d = packet({"k:" + chr(cp): 1})
    line = v03.render_values(d).splitlines()[-1]
    print(f"U+{cp:04X} ({unicodedata.category(chr(cp))}) raw in 0.3 token: {chr(cp) in line}")
