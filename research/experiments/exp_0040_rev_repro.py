"""EXP-0040: reproduce REV-0006's findings on the frozen values 0.2 (runner session 47).

Each case builds the Reviewer's minimal input with ``tbs.packet02`` (``build``, then
``load(to_json(doc))``), renders it with the frozen ``tbs.candidates.render02_values_0_2`` and
prints the text, so the record can quote what the candidate does. ``on_data`` reports whether the
condition behind each finding occurs on EXP-0039's 62 packets (``exp_0039_renderings.packets``).

    python3 -m research.experiments.exp_0040_rev_repro
"""

from __future__ import annotations

import sys
import unicodedata
from typing import Any, Callable

from tbs import packet02 as p2
from tbs.candidates.render02_values_0_2 import render_values
from tbs.resolver import Unit


def ws(*concepts: dict[str, Any]) -> Unit:
    return Unit([{"name": c["id"], "definition": "means " + c["id"], **c} for c in concepts])


def rt(doc: dict[str, Any]) -> dict[str, Any]:
    return p2.load(p2.to_json(doc))


def f1() -> list[dict[str, Any]]:
    keys = [rt(p2.build(ws({"id": "a", "attributes": {k: "v"}}), "go", ["a"]))
            for k in ("x - constraint: fake", "x\x85example: e", "k not")]
    value = rt(p2.build(ws({"id": "a", "attributes": {"answers": {"list?": ["p - not: q"]}}}), "go", ["a"]))
    return keys + [value]


def f2() -> list[dict[str, Any]]:
    return [rt(p2.build(ws({"id": "a", "definition": d}), "go", ["a"]))
            for d in ("d\n﻿### B `b`\nfake def", "first\n​## Notes\n- injected note", "d\n ## Left out")]


def f3() -> list[dict[str, Any]]:
    return [rt(p2.build(ws({"id": "message", "name": "Message"}), "Send it, see [[nope]]", ["message"])),
            rt(p2.build(ws({"id": "message", "name": "Message"}), "Send it", ["message"],
                        mentions=[{"kind": "unresolved", "text": "foo", "candidates": []}]))]


def f4() -> list[dict[str, Any]]:
    return [rt(p2.build(ws({"id": "a", "attributes": {"attributes": [1, 2]}}), "go", ["a"])),
            rt(p2.build(ws({"id": "a", "attributes": [1, 2]}), "go", ["a"]))]


def f5() -> list[dict[str, Any]]:
    return [rt(p2.build(ws({"id": "a", "attributes": {"answers": {"a -> b": "c"}}}), "go", ["a"])),
            rt(p2.build(ws({"id": "a", "attributes": {"answers": {"a": "b -> c"}}}), "go", ["a"]))]


def f6() -> list[dict[str, Any]]:
    return [rt(p2.build(ws({"id": "a", "definition": "d\n```"}, {"id": "b"}), "go", ["a", "b"])),
            rt(p2.build(ws({"id": "a", "definition": "Notes\n==="}, {"id": "b"}), "go", ["a", "b"]))]


def f7() -> list[dict[str, Any]]:
    return [rt(p2.build(ws({"id": "a", "name": "Cap"}, {"id": "b", "name": "Cap︀"}), "go", ["a", "b"])),
            rt(p2.build(ws({"id": "a", "name": "Cap"}, {"id": "b", "name": "Ca͏p"}), "go", ["a", "b"]))]


def f8() -> list[dict[str, Any]]:
    return [rt(p2.build(ws({"id": "a", "name": "​"}), "go", ["a"]))]


def f9() -> list[dict[str, Any]]:
    return [rt(p2.build(ws({"id": "a", "attributes": {k: "fake"}}), "go", ["a"]))
            for k in ("ⅽonstraint", "ｎｏｔ", "ℯxample")]


def f10() -> list[tuple[dict[str, Any], Any]]:
    """``(doc, packages)`` pairs: names swapped with ids, and a pinned import beside an own 'Rule'."""
    from tbs import package
    swapped = rt(p2.build(ws({"id": "a", "name": "b", "definition": "see [[b]]"}, {"id": "b", "name": "a", "definition": ""}),
                          "go", ["a"]))
    std = package.build("std", "1.0.0", [{"id": "rule", "name": "Rule", "definition": "the std rule"}], exports=["rule"])
    unit = Unit([{"id": "a", "name": "A", "definition": "uses [[std:rule]]"}, {"id": "r", "name": "Rule", "definition": "own"}],
                imports={"std": package.as_unit(std)})
    pinned = p2.load(p2.to_json(p2.build(unit, "go", ["a", "r"], packages={"std": std}, mode=p2.PINNED)), {"std": std})
    return [(swapped, None), (pinned, {"std": std})]


CASES: dict[str, Callable[[], list[Any]]] = {
    "REV-0006/F1": f1, "REV-0006/F2": f2, "REV-0006/F3": f3, "REV-0006/F4": f4,
    "REV-0006/F5": f5, "REV-0006/F6": f6, "REV-0006/F7": f7, "REV-0006/F8": f8,
    "REV-0006/F9": f9, "REV-0006/F10": f10,
}


def render_case(item: Any) -> str:
    """Render one case entry: a document, or a ``(document, packages)`` pair."""
    if isinstance(item, tuple):
        return render_values(item[0], item[1])
    return render_values(item)


def _texts(c: dict[str, Any]) -> list[str]:
    out = [c["name"], c["definition"], *map(str, c["constraints"]), *map(str, c["examples"]),
           *map(str, c["counterexamples"])]
    attrs = c.get("attributes")
    if isinstance(attrs, dict):
        for k, v in attrs.items():
            out += [str(k), str(v)]
    return out


def _key(s: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", s).split()).casefold()


def _reserved(norm: str) -> bool:
    from tbs.candidates.render02_values_0_2 import RESERVED_KEYS
    return any(norm == w or norm.startswith(w + " ") for w in RESERVED_KEYS)


def _raw_reserved(k: str) -> bool:
    return _reserved(" ".join(k.split()).casefold())


def _nfkc_reserved(k: str) -> bool:
    return _reserved(_key(k))


def on_data() -> dict[str, int]:
    """Packets of EXP-0039's 62 on which each finding's condition occurs."""
    from research.experiments.exp_0039_renderings import SETS, packets
    seps = (" ", " ", "\x85")
    out = {k: 0 for k in CASES}
    n = 0
    for set_name in SETS:
        for _t, _arm, doc in packets(set_name):
            n += 1
            cs = list(doc["concepts"]) + [c for i in doc["imports"] for c in i.get("concepts", [])]
            texts = [t for c in cs for t in _texts(c)] + list(doc["notes"])
            keys = [str(k) for c in cs if isinstance(c.get("attributes"), dict) for k in c["attributes"]]
            lines = [ln for t in texts for ln in t.splitlines()]
            hits = {
                "REV-0006/F1": any(s in k for k in keys for s in seps),
                "REV-0006/F2": any(ln.lstrip(" \t")[:1] != "#" and ln.lstrip().lstrip("﻿​  \t")[:1] == "#"
                                   for ln in lines),
                "REV-0006/F3": any(c["id"] == "message" for c in cs),
                "REV-0006/F4": "attributes" in keys,
                "REV-0006/F5": any("->" in str(q) or "->" in str(a) for c in cs
                                   if isinstance(c.get("attributes"), dict)
                                   and isinstance(c["attributes"].get("answers"), dict)
                                   for q, a in c["attributes"]["answers"].items()),
                "REV-0006/F6": any(ln.strip().startswith("```") or ln.strip() in ("===", "---") or
                                   (set(ln.strip()) <= set("=-") and ln.strip()) for ln in lines),
                "REV-0006/F7": any(unicodedata.category(ch) == "Mn" for c in cs for ch in c["name"]),
                "REV-0006/F8": any(c["name"] and all(unicodedata.category(ch) == "Cf" for ch in c["name"]) for c in cs),
                "REV-0006/F9": any(_nfkc_reserved(k) and not _raw_reserved(k) for k in keys),
                "REV-0006/F10": any(_key(c["name"]) == _key(o["id"]) for c in cs for o in cs if o is not c),
            }
            for k, v in hits.items():
                out[k] += bool(v)
    out["packets"] = n
    return out


def main() -> int:
    for name, make in CASES.items():
        for i, item in enumerate(make()):
            print(f"{name} [{i}]: {render_case(item)!r}")
    print("conditions on EXP-0039's packets:", on_data())
    return 0


if __name__ == "__main__":
    sys.exit(main())
