"""Shared ``tbs.packet/0.2`` cases (``docs/protocol/conformance/packets-0.2.json``, EXP-0027).

The sender side builds each case and compares it with the hand-written ``expect`` and the pinned
reference output. The receiver side starts from the pinned packet alone, as a port would: it
must load, re-serialise to the pinned bytes, hash to the hand-written canonical form where one
is given, reject every ``rejects`` edit and accept every ``accepts`` edit. The comparisons are
written out here rather than taken from the pin script's ``check``, so a gap in one is not a gap
in both; only the input mapping and the JSON Patch helper are shared.
"""

from __future__ import annotations

import hashlib
import json
import unittest

from research.experiments.exp_0027_packet_conformance import (CASES, _MISSING, apply_patch, build_case,
                                                              packages_of)
from tbs.packet02 import PINNED, PacketError, load, packet_digest, render_markdown, to_json
from tbs.resolver import qualified


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def keys(concepts: list[dict]) -> list[str]:
    return [qualified((tuple(c["scope"]), c["id"])) for c in concepts]


class SharedPacketCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(CASES.read_text(encoding="utf-8"))
        cls.cases = {c["name"]: c for c in cls.data["cases"]}

    def given(self, case: dict, edit: dict | None = None):
        """The packages a receiver holds: none for a self-contained packet (unless an edit says)."""
        spec = _MISSING if edit is None else edit.get("packages", _MISSING)
        if spec is not _MISSING:
            return None if spec is None else packages_of(spec)
        return packages_of(case.get("packages")) if case["build"].get("mode") == PINNED else None

    def test_shape(self):
        d = self.data
        self.assertEqual(d["schema"], "tbs.conformance.packet/0.2")
        names = [c["name"] for c in d["cases"] + d["rejects"] + d["accepts"]]
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual((len(d["cases"]), len(d["rejects"]), len(d["accepts"])), (17, 54, 2))
        self.assertEqual(sum(bool(r.get("rehash")) for r in d["rejects"]), 32)       # session 32 (EXP-0029)
        statuses = {c["expect"]["status"] for c in d["cases"]}
        classes = {e["class"] for c in d["cases"] for e in c["expect"]["resolution"]}
        reasons = {e.get("reason") for c in d["cases"] for e in c["expect"]["resolution"]}
        left = {x["reason"] for c in d["cases"] for x in c["expect"]["closure"]["left_out"]}
        self.assertEqual(statuses, {"ready", "needs_clarification"})
        self.assertEqual(classes, {"resolved", "unresolved", "ambiguous", "hash_mismatch", "left_out"})
        self.assertLessEqual({"not_defined", "not_visible", "not_exported", "malformed", "not_followed",
                              "depth", "budget", "hash_mismatch"}, reasons)
        self.assertEqual(left, {"not_followed", "depth", "budget", "hash_mismatch"})

    def test_sender_side_matches_the_hand_written_expectations(self):
        for name, case in self.cases.items():
            with self.subTest(name):
                doc, _pkgs = build_case(case)
                want = case["expect"]
                self.assertEqual(doc["primary"], want["primary"])
                self.assertEqual(keys(doc["concepts"]), want["concepts"])
                self.assertEqual([{"name": i["name"], "concepts": keys(i["concepts"]) if "concepts" in i else None}
                                  for i in doc["imports"]], want["imports"])
                for k in ("closure", "resolution", "mentions", "open_questions", "status"):
                    self.assertEqual(doc[k], want[k], k)

    def test_sender_side_matches_the_pinned_reference(self):
        for name, case in self.cases.items():
            with self.subTest(name):
                doc, pkgs = build_case(case)
                pinned = case["pinned"]
                self.assertEqual(doc, pinned["packet"])
                self.assertEqual(doc["hash"], pinned["hash"])
                self.assertEqual(sha(to_json(doc)), pinned["file_sha256"])
                self.assertEqual(render_markdown(doc, pkgs), pinned["markdown"])
                for m in pinned.get("markdown_inlined", []):
                    self.assertEqual(render_markdown(doc, pkgs, m["depth"]), m["markdown"])

    def test_hand_written_canonical_forms(self):
        case = self.cases["one-concept-ready"]
        packet = case["pinned"]["packet"]
        self.assertEqual(["sha256:" + sha(t) for t in case["canonical_concepts"]], [c["hash"] for c in packet["concepts"]])
        self.assertEqual("sha256:" + sha(case["canonical"]), packet["hash"])
        self.assertIn("—", case["canonical"])        # raw, unlike the 0.1 packet hash (spec 7.1)

    def test_receiver_side_from_the_pinned_packet_alone(self):
        for name, case in self.cases.items():
            with self.subTest(name):
                packet = case["pinned"]["packet"]
                text = json.dumps(packet, indent=2, ensure_ascii=False) + "\n"
                self.assertEqual(sha(text), case["pinned"]["file_sha256"])      # spec 7.3
                self.assertEqual(load(text, self.given(case)), packet)
                if case["build"].get("mode") == PINNED:
                    with self.assertRaises(PacketError):
                        load(text)                                               # needs its package

    def test_rejects_and_accepts(self):
        """A rehashed edit (session 31) carries the digest of the edited packet as ``hash_after``,
        so the packet digest verifies and only a recomputed field can reject it."""
        for kind in ("rejects", "accepts"):
            for edit in self.data[kind]:
                case = self.cases[edit["base"]]
                packet = apply_patch(case["pinned"]["packet"], edit["patch"])
                if edit.get("rehash"):
                    packet["hash"] = edit["hash_after"]
                text = json.dumps(packet, indent=2, ensure_ascii=False) + "\n"
                with self.subTest(edit["name"]):
                    if edit.get("rehash"):
                        self.assertEqual(packet_digest(packet), edit["hash_after"])
                    if kind == "rejects":
                        with self.assertRaises(PacketError) as e:
                            load(text, self.given(case, edit))
                        if edit.get("rehash"):
                            self.assertNotIn("is not its digest", str(e.exception))
                    else:
                        load(text, self.given(case, edit))


if __name__ == "__main__":
    unittest.main()
