"""EXP-0027: are the shared packet cases' checks vacuous? Reject reasons and planted faults.

Prints why each reject is rejected (the reference's error text), then plants faults one at a
time, three in the hand-written data and four in ``tbs/packet02.py`` (by replacing a function
for the duration of one check), and prints how many hand-written expectations each one breaks.
A fault that breaks none would mean the cases do not test that rule.

    python3 -m research.experiments.exp_0027_mutations

Deterministic; no model calls.
"""

from __future__ import annotations

import copy
import json

from research.experiments import exp_0027_packet_conformance as x
from tbs import packet02


def reject_reasons(data: dict) -> list[str]:
    by_name = {c["name"]: c for c in data["cases"]}
    out = []
    for edit in data["rejects"]:
        case = by_name[edit["base"]]
        doc, pkgs = x.build_case(case)
        ok, why = x.loads(x.apply_patch(doc, edit["patch"]), x.edit_packages(edit, case, pkgs))
        out.append(f"{edit['name']}: loaded={ok}: {why[:110]}")
    return out


def planted(data: dict, label: str, mutate_data=None, patch=None) -> str:
    d = copy.deepcopy(data)
    if mutate_data:
        mutate_data(d)
    saved = {}
    for name, value in (patch or {}).items():
        saved[name] = getattr(packet02, name)
        setattr(packet02, name, value)
    try:
        res = x.check(d)
    except Exception as e:  # noqa: BLE001 - a planted fault may crash the builder
        res = {"mismatches": [f"crash {type(e).__name__}: {e}"]}
    finally:
        for name, value in saved.items():
            setattr(packet02, name, value)
    hand = [m for m in res["mismatches"] if "pinned block" not in m]
    return f"{label}: {len(hand)} mismatches; first: {hand[:2]}"


def main() -> None:
    data = json.loads(x.CASES.read_text(encoding="utf-8"))
    print("== reject reasons")
    print("\n".join(reject_reasons(data)))
    print("== planted faults")
    status, digest, resolution = packet02.status, packet02.packet_digest, packet02.packet_resolution
    faults = [
        ("expect: one resolution class flipped",
         lambda d: d["cases"][1]["expect"]["resolution"][1].update({"class": "resolved"}), None),
        ("expect: one status flipped", lambda d: d["cases"][0]["expect"].update(status="needs_clarification"), None),
        ("canonical: one character changed",
         lambda d: d["cases"][0].update(canonical=d["cases"][0]["canonical"].replace("today", "todau")), None),
        ("code: the intent's references ignored (pre-draft-5 behaviour)", None,
         {"intent_references": lambda unit, intent: []}),
        ("code: status ignores mentions", None,
         {"status": lambda doc, res: status(dict(doc, mentions=[]), res)}),
        ("code: digest leaves out notes", None,
         {"packet_digest": lambda doc: digest({k: v for k, v in doc.items() if k != "notes"})}),
        ("code: left_out override dropped", None,
         {"packet_resolution": lambda unit, left_out, intent: resolution(unit, [], intent)}),
    ]
    for label, mutate, patch in faults:
        print(planted(data, label, mutate, patch))


if __name__ == "__main__":
    main()
