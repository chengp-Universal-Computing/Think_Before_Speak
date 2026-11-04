"""EXP-0028: add session 31's shared packet cases to ``docs/protocol/conformance/packets-0.2.json``.

Everything below was written by hand from spec draft 6 before the reference was run on it: one
case (closure choice 8, a concept the budget cuts that two carried concepts refer to) with its
``expect``, and rejects marked ``rehash``. A rehashed reject's packet gets the digest of the
edited packet as its ``hash``, so a receiver that checks only the digest accepts it; only the
fields a receiver recomputes (spec 9, packet choices 1, 9 and 10) can reject it. The digests
(``hash_after``) and the case's ``pinned`` block are written afterwards by
``python3 -m research.experiments.exp_0027_packet_conformance --pin``, only when every hand-written
expectation matches.

    python3 -m research.experiments.exp_0028_cases       # adds what is missing, by name; idempotent

Deterministic; no model calls.
"""

from __future__ import annotations

import json

from research.experiments.exp_0027_packet_conformance import CASES

ZERO = "sha256:" + "0" * 64
#: The concept document of case one-concept-ready, as pinned in session 30 (its canonical JSON is
#: hand-written there).
X_DOC = {"schema": "tbs.concept/0.2", "id": "x", "name": "X", "kind": "term", "definition": "An x.",
         "attributes": {}, "constraints": [], "examples": [], "counterexamples": [], "relations": [],
         "open_questions": [], "confidence": 0.5, "source": "", "version": 1, "scope": [], "aliases": [],
         "hash": "sha256:3518cece320cc699d883eec9e1f8e35fe9419c3e156d4dfe80316da464689792"}
FOLLOW = ["depends_on", "part_of", "refines"]

CASE = {
    "name": "budget-cuts-a-concept-two-carried-concepts-refer-to",
    "about": "Closure choice 8 (draft 6). From s/a and s/b, c is s/c, which the concept budget cuts; "
             "the packet carries the root c, which x refers to. Both references to s/c are left out. "
             "Until draft 6 only the first was, so the packet read s/b's c as the root c.",
    "concepts": [
        {"id": "x", "name": "X", "definition": "X.", "relations": [{"type": "depends_on", "target": "c"}]},
        {"id": "a", "name": "A", "definition": "A.", "scope": ["s"],
         "relations": [{"type": "depends_on", "target": "c"}]},
        {"id": "b", "name": "B", "definition": "B.", "scope": ["s"],
         "relations": [{"type": "depends_on", "target": "c"}]},
        {"id": "c", "name": "C", "definition": "The root c."},
        {"id": "c", "name": "C in s", "definition": "The c of section s.", "scope": ["s"]},
    ],
    "build": {"intent": "Go.", "primary": ["x", "s/a", "s/b"], "max_concepts": 4},
    "expect": {
        "primary": ["x", "s/a", "s/b"],
        "concepts": ["x", "s/a", "s/b", "c"],
        "imports": [],
        "closure": {"follow": FOLLOW, "text_refs": True, "depth": None, "max_concepts": 4, "max_chars": None,
                    "left_out": [{"from": "s/a", "via": "depends_on", "target": "c", "reason": "budget"},
                                 {"from": "s/b", "via": "depends_on", "target": "c", "reason": "budget"}]},
        "resolution": [
            {"from": "s/a", "field": "/relations/0/target", "via": "depends_on", "target": "c",
             "class": "left_out", "flags": [], "reason": "budget"},
            {"from": "s/b", "field": "/relations/0/target", "via": "depends_on", "target": "c",
             "class": "left_out", "flags": [], "reason": "budget"},
            {"from": "x", "field": "/relations/0/target", "via": "depends_on", "target": "c",
             "class": "resolved", "flags": [], "resolved_to": "c"},
        ],
        "mentions": [],
        "open_questions": [],
        "status": "ready",
    },
}


CASE_INTENT = {
    "name": "intent-reference-to-a-context-concept",
    "about": "Packet choice 9: [[b]] in the intent makes b a primary, after a, although a's closure "
             "would carry b anyway. Base of the reject that only packet choice 9's intent check catches.",
    "concepts": [
        {"id": "a", "name": "A", "definition": "A.", "relations": [{"type": "depends_on", "target": "b"}]},
        {"id": "b", "name": "B", "definition": "B."},
    ],
    "build": {"intent": "See [[b]].", "primary": ["a"]},
    "expect": {
        "primary": ["a", "b"],
        "concepts": ["a", "b"],
        "imports": [],
        "closure": {"follow": FOLLOW, "text_refs": True, "depth": None, "max_concepts": None, "max_chars": None,
                    "left_out": []},
        "resolution": [
            {"from": "", "field": "/intent", "via": "text", "target": "b", "class": "resolved", "flags": [],
             "resolved_to": "b"},
            {"from": "a", "field": "/relations/0/target", "via": "depends_on", "target": "b",
             "class": "resolved", "flags": [], "resolved_to": "b"},
        ],
        "mentions": [],
        "open_questions": [],
        "status": "ready",
    },
}


def rehashed(name: str, base: str, patch: list[dict], why: str) -> dict:
    return {"name": name, "base": base, "rehash": True, "why": why, "patch": patch}


REJECTS = [
    # Recomputed fields that drafts 4 and 5 already checked, now tested without the digest's help.
    rehashed("status-flipped-rehashed", "one-concept-ready",
             [{"op": "replace", "path": "/status", "value": "needs_clarification"}], "status is derived"),
    rehashed("primary-not-carried-rehashed", "one-concept-ready",
             [{"op": "replace", "path": "/primary", "value": ["x", "nope"]}],
             "a primary is carried or left out"),
    rehashed("open-questions-emptied-rehashed", "blocking-references-questions-and-a-missing-definition",
             [{"op": "replace", "path": "/open_questions", "value": []}], "open_questions are derived"),
    rehashed("intent-entry-removed-from-the-report-rehashed",
             "blocking-references-questions-and-a-missing-definition",
             [{"op": "remove", "path": "/resolution/0"}], "the report is recomputed (choice 9)"),
    rehashed("left-out-entry-read-as-resolved-rehashed",
             "scope-shadowing-and-a-left-out-reference-the-packet-would-misread",
             [{"op": "replace", "path": "/resolution/0",
               "value": {"from": "x/s", "field": "/relations/0/target", "via": "related_to", "target": "t",
                         "class": "resolved", "flags": [], "resolved_to": "t"}}],
             "the report is recomputed (choice 1)"),
    rehashed("hash-mismatch-digest-forged-rehashed", "local-pins-correct-and-wrong",
             [{"op": "replace", "path": "/resolution/1/digest", "value": "sha256:" + "1" * 64}],
             "the report is recomputed"),
    rehashed("left-out-list-emptied-rehashed", "closure-reasons-at-depth-1",
             [{"op": "replace", "path": "/closure/left_out", "value": []}],
             "the report is recomputed: a and b's references now read as undefined"),
    rehashed("mention-repeated-rehashed", "mentions-from-linker-v1",
             [{"op": "add", "path": "/mentions/-",
               "value": {"kind": "ambiguous", "text": "Cap", "candidates": ["eu/cap", "us/cap"]}}],
             "mentions are distinct"),
    rehashed("second-cut-reference-dropped-rehashed", "budget-cuts-a-concept-two-carried-concepts-refer-to",
             [{"op": "remove", "path": "/closure/left_out/1"}],
             "the report is recomputed: s/b's c would read as the root c"),
    # Packet choice 9 (draft 6): the closure replay.
    rehashed("unreachable-concept-carried-rehashed", "closure-reasons-at-depth-1",
             [{"op": "add", "path": "/concepts/-", "value": X_DOC}], "the closure is minimal"),
    rehashed("concepts-out-of-breadth-first-order-rehashed", "closure-reasons-at-depth-1",
             [{"op": "move", "from": "/concepts/0", "path": "/concepts/-"}], "concepts are in breadth-first order"),
    rehashed("closure-depth-changed-rehashed", "closure-reasons-at-depth-1",
             [{"op": "replace", "path": "/closure/depth", "value": 2}],
             "b is below depth 2, so its left-out reference cannot have reason depth"),
    rehashed("left-out-entry-no-reference-makes-rehashed", "closure-reasons-at-depth-1",
             [{"op": "add", "path": "/closure/left_out/-",
               "value": {"from": "c", "via": "depends_on", "target": "zz", "reason": "not_followed"}}],
             "every left_out entry is a reference a carried concept makes"),
    rehashed("over-max-concepts-rehashed", "concept-budget",
             [{"op": "replace", "path": "/closure/max_concepts", "value": 1}], "the carried concepts fit the budget"),
    rehashed("over-max-concepts-with-nothing-cut-rehashed", "closure-reasons-at-depth-1",
             [{"op": "replace", "path": "/closure/max_concepts", "value": 2}],
             "three concepts carried under max_concepts 2, with no budget entry"),
    rehashed("over-max-chars-rehashed", "one-concept-ready",
             [{"op": "replace", "path": "/closure/max_chars", "value": 10}],
             "x's block, '### X `x` · term' and 'An x.', is 22 characters and a newline, over 10"),
    rehashed("budget-cut-without-a-budget-rehashed", "concept-budget",
             [{"op": "replace", "path": "/closure/max_concepts", "value": None}], "a budget entry needs a budget"),
    rehashed("count-cut-leaves-room-rehashed", "concept-budget",
             [{"op": "replace", "path": "/closure/max_concepts", "value": 3}],
             "a concept-count cut leaves exactly max_concepts concepts"),
    rehashed("follow-names-an-unknown-relation-type-rehashed", "one-concept-ready",
             [{"op": "replace", "path": "/closure/follow", "value": ["depends_on", "uses"]}],
             "follow lists relation types"),
    rehashed("text-refs-not-a-boolean-rehashed", "one-concept-ready",
             [{"op": "replace", "path": "/closure/text_refs", "value": 1}], "text_refs is true or false"),
    rehashed("negative-depth-rehashed", "one-concept-ready",
             [{"op": "replace", "path": "/closure/depth", "value": -1}], "depth is null or a non-negative integer"),
    # Added after the independent review (its case 5): entries are listed once per reference, and
    # those that are not budget cuts in discovery order.
    rehashed("left-out-entries-out-of-discovery-order-rehashed", "closure-reasons-at-depth-1",
             [{"op": "move", "from": "/closure/left_out/1", "path": "/closure/left_out/0"}],
             "a's related_to r is found before b's depends_on d"),
    rehashed("left-out-entry-repeated-rehashed", "closure-reasons-at-depth-1",
             [{"op": "add", "path": "/closure/left_out/-",
               "value": {"from": "a", "via": "related_to", "target": "r", "reason": "not_followed"}}],
             "a makes one related_to r reference, so it has one entry"),
    rehashed("left-out-budget-entry-repeated-rehashed", "concept-budget",
             [{"op": "add", "path": "/closure/left_out/-",
               "value": {"from": "a", "via": "depends_on", "target": "c", "reason": "budget"}}],
             "a makes one depends_on c reference, so it has one budget entry"),
    rehashed("count-budget-cut-the-wrong-concept-rehashed", "concept-budget",
             [{"op": "replace", "path": "/concepts/1", "value": "C_DOC"},
              {"op": "replace", "path": "/closure/left_out/0",
               "value": {"from": "a", "via": "depends_on", "target": "b", "reason": "budget"}},
              {"op": "replace", "path": "/resolution/0",
               "value": {"from": "a", "field": "/relations/0/target", "via": "depends_on", "target": "b",
                         "class": "left_out", "flags": [], "reason": "budget"}},
              {"op": "replace", "path": "/resolution/1",
               "value": {"from": "a", "field": "/relations/1/target", "via": "depends_on", "target": "c",
                         "class": "resolved", "flags": [], "resolved_to": "c"}}],
             "with only max_concepts the first concepts queued are admitted: b is queued before c, so "
             "c cannot be carried while b is cut (C_DOC is case closure-reasons-at-depth-1's pinned c, "
             "the same concept)"),
    rehashed("left-out-entry-hides-a-wrong-pin-rehashed", "local-pins-correct-and-wrong",
             [{"op": "replace", "path": "/closure/max_concepts", "value": 3},
              {"op": "add", "path": "/closure/left_out/-",
               "value": {"from": "a", "via": "text", "target": "b@" + ZERO, "reason": "budget"}},
              {"op": "replace", "path": "/resolution/1",
               "value": {"from": "a", "field": "/definition", "via": "text", "target": "b@" + ZERO,
                         "class": "left_out", "flags": [], "reason": "budget"}},
              {"op": "replace", "path": "/status", "value": "ready"}],
             "the packet carries b at a's own scope, so the sender found b there (a wrong pin) and left "
             "nothing out"),
    rehashed("intent-reference-not-a-primary-rehashed", "intent-reference-to-a-context-concept",
             [{"op": "replace", "path": "/primary", "value": ["a"]}],
             "the intent refers to b, which is carried, so b is a primary (choice 9)"),
    rehashed("import-no-reference-uses-rehashed", "one-concept-ready",
             [{"op": "add", "path": "/imports/-",
               "value": {"name": "zz", "version": "1.0.0", "hash": ZERO, "concepts": []}}],
             "every import is used by a reference"),
]


def main() -> None:
    data = json.loads(CASES.read_text(encoding="utf-8"))
    names = {c["name"] for c in data["cases"] + data["rejects"] + data["accepts"]}
    pinned = {c["name"]: c.get("pinned") for c in data["cases"]}
    c_doc = next(c for c in pinned["closure-reasons-at-depth-1"]["packet"]["concepts"] if c["id"] == "c")
    for r in REJECTS:                            # the one value taken from a pinned packet
        for op in r["patch"]:
            if op.get("value") == "C_DOC":
                op["value"] = c_doc
    added = []
    for case in (CASE, CASE_INTENT):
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
