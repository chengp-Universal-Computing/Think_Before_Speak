"""EXP-0029: add session 32's shared packet cases to ``docs/protocol/conformance/packets-0.2.json``.

Spec draft 7 closes the known gap of draft 6 (spec 4.3) with a draft default: spec 5, closure
choice 9, lists a reference whose pin is not the digest of the workspace concept it finds as
``left_out`` with reason ``hash_mismatch`` when the packet does not carry that concept; spec 9,
packet choice 11, reads such an entry as blocking.

Everything below was written by hand from spec draft 7 before the reference was run on it: one
case (the known gap's example) with its ``expect``, and four rejects marked ``rehash`` (their
packet digest is recomputed after the edit, so only a field a receiver recomputes can reject
them). The pin is the digest of the concept ``{"id": "c", "name": "C", "definition": "C."}`` at
the root, as cases ``local-pins-correct-and-wrong`` and ``closure-reasons-at-depth-1`` already
pin it. The digests (``hash_after``) and the case's ``pinned`` block are written afterwards by
``python3 -m research.experiments.exp_0027_packet_conformance --pin``, only when every
hand-written expectation matches.

    python3 -m research.experiments.exp_0029_cases       # adds what is missing, by name; idempotent

Deterministic; no model calls.
"""

from __future__ import annotations

import json

from research.experiments.exp_0027_packet_conformance import CASES

ZERO = "sha256:" + "0" * 64
PIN_C = "sha256:9ed284fbfd661ded5130e11fc37ed71a7da7e4ace8313aa6a7cd31e438617301"   # the root c "C."
FOLLOW = ["depends_on", "part_of", "refines"]
NAME = "pinned-reference-whose-nearest-target-has-another-digest"

CASE = {
    "name": NAME,
    "about": "Closure choice 9 and packet choice 11 (draft 7, a draft default). From s/a, c@<digest of the "
             "root c> finds s/c first, and s/c's digest is not the pin: hash_mismatch. The packet does not "
             "carry s/c, so the closure lists the reference as left_out with reason hash_mismatch, and the "
             "packet blocks. In drafts 4 and 5 a receiver read it as the root c, which the packet carries, "
             "in a ready packet; draft 6 refused to build the packet.",
    "concepts": [
        {"id": "c", "name": "C", "definition": "C."},
        {"id": "c", "name": "C in s", "definition": "The c of section s.", "scope": ["s"]},
        {"id": "a", "name": "A", "definition": "A.", "scope": ["s"],
         "relations": [{"type": "depends_on", "target": "c@" + PIN_C}]},
    ],
    "build": {"intent": "Go.", "primary": ["s/a", "c"]},
    "expect": {
        "primary": ["s/a", "c"],
        "concepts": ["s/a", "c"],
        "imports": [],
        "closure": {"follow": FOLLOW, "text_refs": True, "depth": None, "max_concepts": None, "max_chars": None,
                    "left_out": [{"from": "s/a", "via": "depends_on", "target": "c@" + PIN_C,
                                  "reason": "hash_mismatch"}]},
        "resolution": [
            {"from": "s/a", "field": "/relations/0/target", "via": "depends_on", "target": "c@" + PIN_C,
             "class": "left_out", "flags": [], "reason": "hash_mismatch"},
        ],
        "mentions": [],
        "open_questions": [],
        "status": "needs_clarification",
    },
}


#: Added after session 32's review: the same workspace with nothing followed. The entry is listed
#: whatever the settings say, so a receiver that accepts it only on a followed reference fails here.
CASE_NOT_FOLLOWED = {
    "name": "pinned-reference-whose-nearest-target-has-another-digest-not-followed",
    "about": "Closure choice 9 and packet choice 11 (draft 7) under follow []: s/a's depends_on is not "
             "followed, and its pin that does not match is still listed as hash_mismatch, and blocks.",
    "concepts": CASE["concepts"],
    "build": {"intent": "Go.", "primary": ["s/a", "c"], "follow": []},
    "expect": {**CASE["expect"],
               "closure": {**CASE["expect"]["closure"], "follow": []}},
}


def rehashed(name: str, base: str, patch: list[dict], why: str) -> dict:
    return {"name": name, "base": base, "rehash": True, "why": why, "patch": patch}


REJECTS = [
    rehashed("pin-mismatch-entry-dropped-rehashed", NAME,
             [{"op": "remove", "path": "/closure/left_out/0"}],
             "the report is recomputed: without the entry, s/a's pin reads as the root c, which the packet "
             "carries (draft 6's known gap)"),
    rehashed("pin-mismatch-entry-given-a-settings-reason-rehashed", NAME,
             [{"op": "replace", "path": "/closure/left_out/0/reason", "value": "not_followed"},
              {"op": "replace", "path": "/resolution/0/reason", "value": "not_followed"},
              {"op": "replace", "path": "/status", "value": "ready"}],
             "depends_on is followed, with no depth limit and no budget, so the settings can leave this "
             "reference out for no reason; only hash_mismatch can"),
    rehashed("pin-mismatch-entry-on-an-unpinned-reference-rehashed", "closure-reasons-at-depth-1",
             [{"op": "replace", "path": "/closure/left_out/0/reason", "value": "hash_mismatch"},
              {"op": "replace", "path": "/resolution/1/reason", "value": "hash_mismatch"},
              {"op": "replace", "path": "/status", "value": "needs_clarification"}],
             "a hash_mismatch entry is on a pinned reference: a's related_to r has no pin"),
    rehashed("pin-mismatch-entry-on-a-carried-target-rehashed", "local-pins-correct-and-wrong",
             [{"op": "add", "path": "/closure/left_out/-",
               "value": {"from": "a", "via": "text", "target": "b@" + ZERO, "reason": "hash_mismatch"}},
              {"op": "replace", "path": "/resolution/1",
               "value": {"from": "a", "field": "/definition", "via": "text", "target": "b@" + ZERO,
                         "class": "left_out", "flags": [], "reason": "hash_mismatch"}}],
             "the packet carries b at a's own scope, so the sender found b there and carried it; the "
             "receiver recomputes the mismatch, and no entry is listed"),
]


def main() -> None:
    data = json.loads(CASES.read_text(encoding="utf-8"))
    names = {c["name"] for c in data["cases"] + data["rejects"] + data["accepts"]}
    added = []
    for case in (CASE, CASE_NOT_FOLLOWED):
        if case["name"] not in names:
            data["cases"].append(case)
            added.append(case["name"])
    for r in REJECTS:
        if r["name"] not in names:
            data["rejects"].append(r)
            added.append(r["name"])
    CASES.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"added": added, "cases": len(data["cases"]), "rejects": len(data["rejects"]),
                      "accepts": len(data["accepts"])}, indent=1))


if __name__ == "__main__":
    main()
