"""EXP-0027: shared conformance cases for ``tbs.packet/0.2`` (``docs/protocol/conformance/packets-0.2.json``).

The cases' ``expect`` fields (and case ``one-concept-ready``'s canonical strings) were written by
hand from ``docs/protocol/tbs-0.2.md``. This script builds every case with the Python reference
(``tbs/packet02.py``) and compares. With ``--pin`` it then writes each case's ``pinned`` block
(the packet document, the sha256 of its file bytes, its digest and its markdown renderings), but
only when every hand-written expectation matches; otherwise it writes nothing.

    python3 -m research.experiments.exp_0027_packet_conformance           # compare, print a summary
    python3 -m research.experiments.exp_0027_packet_conformance --pin     # compare, then pin

Deterministic; no model calls.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

from tbs import package, packet02
from tbs.resolver import Unit, qualified

ROOT = Path(__file__).resolve().parents[2]
CASES = ROOT / "docs" / "protocol" / "conformance" / "packets-0.2.json"
BUILD_OPTIONS = ("follow", "text_refs", "depth", "max_concepts", "max_chars", "mode", "mentions", "notes",
                 "sender", "receiver")
_MISSING = object()


def packages_of(spec: dict[str, Any] | None) -> dict[str, dict[str, Any]]:
    """Package documents from a case's ``packages`` (name to version, concepts and exports)."""
    return {n: package.build(n, p["version"], p["concepts"], p["exports"]) for n, p in (spec or {}).items()}


def build_case(case: dict[str, Any]) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    pkgs = packages_of(case.get("packages"))
    unit = Unit(case["concepts"], imports={n: package.as_unit(p) for n, p in pkgs.items()})
    b = case["build"]
    opts = {k: b[k] for k in BUILD_OPTIONS if k in b}
    if "message" in b:
        doc = packet02.compile_message(b["message"], unit, packages=pkgs, **opts)
    else:
        doc = packet02.build(unit, b["intent"], b["primary"], packages=pkgs, **opts)
    return doc, pkgs


def derived(doc: dict[str, Any]) -> dict[str, Any]:
    """The part of a packet the cases' ``expect`` states by hand."""
    return {
        "primary": doc["primary"],
        "concepts": [qualified((tuple(c["scope"]), c["id"])) for c in doc["concepts"]],
        "imports": [{"name": i["name"],
                     "concepts": [qualified((tuple(c["scope"]), c["id"])) for c in i["concepts"]]
                     if "concepts" in i else None} for i in doc["imports"]],
        "closure": doc["closure"],
        "resolution": doc.get("resolution"),
        "mentions": doc["mentions"],
        "open_questions": doc["open_questions"],
        "status": doc["status"],
    }


def file_text(doc: dict[str, Any]) -> str:
    return packet02.to_json(doc)


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def receiver_packages(case: dict[str, Any], pkgs: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]] | None:
    """What a receiver is given: nothing for a self-contained packet, the packages for a pinned one."""
    return pkgs if case["build"].get("mode") == packet02.PINNED else None


# ---------------------------------------------------------------------------- JSON Patch subset
def _parent(doc: Any, path: str) -> tuple[Any, str]:
    parts = [p.replace("~1", "/").replace("~0", "~") for p in path.split("/")[1:]]
    node = doc
    for p in parts[:-1]:
        node = node[int(p)] if isinstance(node, list) else node[p]
    return node, parts[-1]


def _get(doc: Any, path: str) -> Any:
    node, last = _parent(doc, path)
    return node[int(last)] if isinstance(node, list) else node[last]


def _remove(doc: Any, path: str) -> Any:
    node, last = _parent(doc, path)
    return node.pop(int(last)) if isinstance(node, list) else node.pop(last)


def _add(doc: Any, path: str, value: Any) -> None:
    node, last = _parent(doc, path)
    if isinstance(node, list):
        node.insert(len(node) if last == "-" else int(last), value)
    else:
        node[last] = value


def apply_patch(doc: dict[str, Any], ops: list[dict[str, Any]]) -> dict[str, Any]:
    """RFC 6902 ``add``, ``remove``, ``replace`` and ``move`` on a deep copy of ``doc``."""
    out = copy.deepcopy(doc)
    for op in ops:
        kind, path = op["op"], op["path"]
        if kind == "add":
            _add(out, path, copy.deepcopy(op["value"]))
        elif kind == "remove":
            _remove(out, path)
        elif kind == "replace":
            _get(out, path)                                   # the target must exist
            node, last = _parent(out, path)
            if isinstance(node, list):
                node[int(last)] = copy.deepcopy(op["value"])
            else:
                node[last] = copy.deepcopy(op["value"])
        elif kind == "move":
            _add(out, path, _remove(out, op["from"]))
        else:
            raise ValueError(f"unsupported patch op {kind!r}")
    return out


def edit_packages(edit: dict[str, Any], case: dict[str, Any], pkgs: dict[str, dict[str, Any]]):
    """A reject's or accept's packages: its own (``null`` for none), else the receiver's default."""
    spec = edit.get("packages", _MISSING)
    if spec is _MISSING:
        return receiver_packages(case, pkgs)
    return None if spec is None else packages_of(spec)


def edited(doc: dict[str, Any], edit: dict[str, Any]) -> dict[str, Any]:
    """A reject's or accept's packet: its patch applied to ``doc``. A rehashed edit (``rehash``,
    session 31) then gets the digest of the edited packet as its ``hash`` (spec 9, packet choice
    3), so that only the fields a receiver recomputes can reject it. Its ``hash_after`` is that
    digest, pinned, so a port can apply the edit without computing it."""
    out = apply_patch(doc, edit["patch"])
    if edit.get("rehash"):
        out["hash"] = packet02.packet_digest(out)
    return out


def loads(doc: dict[str, Any], given: dict[str, dict[str, Any]] | None) -> tuple[bool, str]:
    try:
        packet02.load(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", given)
        return True, ""
    except packet02.PacketError as e:
        return False, str(e)


# ---------------------------------------------------------------------------- checking
def check(data: dict[str, Any]) -> dict[str, Any]:
    """Every comparison, with a list of mismatches (empty when all hold)."""
    bad: list[str] = []
    built: dict[str, tuple[dict[str, Any], dict[str, dict[str, Any]]]] = {}
    counts = {"cases": 0, "expect_equal": 0, "pinned_equal": 0, "pinned_missing": 0, "canonical_checked": 0,
              "round_trips": 0, "rejects": 0, "rejected": 0, "accepts": 0, "accepted": 0, "rehashed": 0}
    for case in data["cases"]:
        name = case["name"]
        counts["cases"] += 1
        doc, pkgs = build_case(case)
        built[name] = (doc, pkgs)
        got = derived(doc)
        diff = [k for k in case["expect"] if case["expect"][k] != got[k]]
        if diff or set(case["expect"]) != set(got):
            bad.append(f"{name}: expect differs in {diff or sorted(set(case['expect']) ^ set(got))}")
        else:
            counts["expect_equal"] += 1
        if "canonical" in case:
            counts["canonical_checked"] += 1
            for text, c in zip(case["canonical_concepts"], doc["concepts"]):
                if "sha256:" + sha256_text(text) != c["hash"]:
                    bad.append(f"{name}: concept {c['id']} canonical does not hash to its digest")
            if "sha256:" + sha256_text(case["canonical"]) != doc["hash"]:
                bad.append(f"{name}: the hand-written canonical does not hash to the packet digest")
        text = file_text(doc)
        given = receiver_packages(case, pkgs)
        if packet02.load(text, given) != doc or file_text(packet02.load(text, given)) != text:
            bad.append(f"{name}: the bytes do not round-trip")
        else:
            counts["round_trips"] += 1
        pinned = case.get("pinned")
        if pinned is None:
            counts["pinned_missing"] += 1
        elif pinned != pin_block(case, doc, pkgs):
            bad.append(f"{name}: differs from its pinned block")
        else:
            counts["pinned_equal"] += 1
    by_name = {c["name"]: c for c in data["cases"]}
    for kind, want in (("rejects", False), ("accepts", True)):
        for edit in data.get(kind, []):
            counts[kind] += 1
            case = by_name[edit["base"]]
            doc, pkgs = built[case["name"]]
            try:
                out = edited(doc, edit)
            except (IndexError, KeyError, TypeError, ValueError) as e:
                bad.append(f"{kind[:-1]} {edit['name']}: the patch does not apply: {type(e).__name__}: {e}")
                continue
            if edit.get("rehash") and edit.get("hash_after") != out["hash"]:
                bad.append(f"{kind[:-1]} {edit['name']}: differs from its pinned block (hash_after)")
            ok, why = loads(out, edit_packages(edit, case, pkgs))
            if ok != want:
                bad.append(f"{kind[:-1]} {edit['name']}: loaded={ok} {why}".rstrip())
            elif edit.get("rehash") and "is not its digest" in why:
                bad.append(f"{kind[:-1]} {edit['name']}: rejected by the packet digest, not a recomputed field")
            else:
                counts["rejected" if kind == "rejects" else "accepted"] += 1
                counts["rehashed"] += bool(edit.get("rehash"))
    return {"counts": counts, "mismatches": bad}


def pin_block(case: dict[str, Any], doc: dict[str, Any], pkgs: dict[str, dict[str, Any]]) -> dict[str, Any]:
    block: dict[str, Any] = {
        "hash": doc["hash"],
        "file_sha256": sha256_text(file_text(doc)),
        "markdown": packet02.render_markdown(doc, pkgs),
    }
    if case.get("render_inlined"):
        block["markdown_inlined"] = [{"depth": k, "markdown": packet02.render_markdown(doc, pkgs, k)}
                                     for k in case["render_inlined"]]
    block["packet"] = doc
    return block


def pin(data: dict[str, Any]) -> dict[str, Any]:
    out = copy.deepcopy(data)
    built = {}
    for case in out["cases"]:
        doc, pkgs = build_case(case)
        built[case["name"]] = doc
        case["pinned"] = pin_block(case, doc, pkgs)
    for kind in ("rejects", "accepts"):
        for edit in out.get(kind, []):
            if edit.get("rehash"):
                edit["hash_after"] = edited(built[edit["base"]], edit)["hash"]
    return out


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--cases", default=str(CASES))
    p.add_argument("--pin", action="store_true", help="write the pinned blocks if every expectation matches")
    a = p.parse_args(argv)
    path = Path(a.cases)
    data = json.loads(path.read_text(encoding="utf-8"))
    result = check(data)
    hand = [m for m in result["mismatches"] if "pinned block" not in m]
    if a.pin:
        if hand:
            result["pinned"] = "not written: a hand-written expectation or check failed"
        else:
            path.write_text(json.dumps(pin(data), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            result = check(json.loads(path.read_text(encoding="utf-8")))
            result["pinned"] = str(path.relative_to(ROOT))
    print(json.dumps(result, indent=1, ensure_ascii=False))
    return 0 if not result["mismatches"] else 1


if __name__ == "__main__":
    sys.exit(main())
