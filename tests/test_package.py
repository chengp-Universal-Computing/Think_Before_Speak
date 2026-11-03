"""Portable packages (spec section 8): bytes, verification, tamper detection, imports, cycles."""

from __future__ import annotations

import json
import random
import unittest

from tbs import package as pk
from tbs.canonical import concept_digest
from tbs.references import parse_target
from tbs.resolver import Unit, resolve, resolve_target

CONCEPTS = [
    {"id": "retention-rule", "name": "Retention rule", "kind": "constraint",
     "definition": "Logs are kept 90 days.", "aliases": ["log retention"],
     "relations": [{"type": "depends_on", "target": "storage-tier"}]},
    {"id": "storage-tier", "name": "Storage tier", "definition": "Cold storage after 30 days.",
     "attributes": {"tier": "cold"}},
    {"id": "owner", "name": "Owner", "scope": ["billing"], "definition": "The billing team."},
]


def make(**kw):
    args = {"name": "std", "version": "1.2.0", "concepts": CONCEPTS,
            "exports": ["retention-rule", "billing/owner"]}
    args.update(kw)
    return pk.build(**args)


class Bytes(unittest.TestCase):
    def test_round_trip_and_determinism(self):
        text = pk.to_json(make())
        self.assertTrue(text.endswith("}\n"))
        self.assertEqual(pk.to_json(pk.load(text)), text)
        shuffled = list(CONCEPTS)
        random.Random(1).shuffle(shuffled)
        self.assertEqual(pk.to_json(make(concepts=shuffled, exports=["billing/owner", "retention-rule"])), text)
        doc = json.loads(text)
        self.assertEqual(list(doc), list(pk.FIELDS))
        self.assertEqual([c["id"] for c in doc["concepts"]], ["owner", "retention-rule", "storage-tier"])
        self.assertTrue(all(c["hash"] == concept_digest(c) for c in doc["concepts"]))

    def test_digest_covers_meaning_exports_and_imports(self):
        base = make()["hash"]
        changed = []
        for field, value in (("definition", "Logs are kept 91 days."), ("name", "Retention"),
                             ("kind", "decision"), ("aliases", ["retention"]), ("scope", ["ops"]),
                             ("constraints", ["x"]), ("examples", ["y"]), ("counterexamples", ["z"]),
                             ("open_questions", ["q?"]), ("attributes", {"a": "b"}),
                             ("relations", [{"type": "part_of", "target": "storage-tier"}])):
            cs = [dict(CONCEPTS[0], **{field: value})] + CONCEPTS[1:]
            exports = ["billing/owner"] if field == "scope" else ["retention-rule", "billing/owner"]
            changed.append(make(concepts=cs, exports=exports)["hash"])
        changed.append(make(exports=["retention-rule"])["hash"])
        changed.append(make(version="1.2.1")["hash"])
        changed.append(make(imports=[{"name": "base", "version": "1.0.0", "hash": "sha256:" + "0" * 64}])["hash"])
        self.assertEqual(len(set(changed + [base])), len(changed) + 1)
        same = [dict(CONCEPTS[0], confidence=0.9, source="x", version=3)] + CONCEPTS[1:]
        self.assertEqual(make(concepts=same)["hash"], base)    # outside the 0.1 and 0.2 digests


class Verification(unittest.TestCase):
    def _fails(self, mutate, text_part: str) -> None:
        doc = json.loads(pk.to_json(make()))
        mutate(doc)
        with self.assertRaises(pk.PackageError) as ctx:
            pk.load(json.dumps(doc))
        self.assertIn(text_part, str(ctx.exception))

    def test_tampering_is_detected(self):
        def meaning(d):
            d["concepts"][1]["definition"] = "Logs are kept 9 days."
        def meaning_and_hash(d):
            meaning(d)
            d["concepts"][1]["hash"] = concept_digest(d["concepts"][1])
        def export(d):
            d["exports"] = ["retention-rule"]
        def import_(d):
            d["imports"] = [{"name": "base", "version": "1.0.0", "hash": "sha256:" + "1" * 64}]
        self._fails(meaning, "is not its digest")
        self._fails(meaning_and_hash, "package hash")
        self._fails(export, "package hash")
        self._fails(import_, "package hash")

    def test_malformed_documents(self):
        self._fails(lambda d: d.update(extra=1), "fields must be exactly")
        self._fails(lambda d: d.pop("imports"), "fields must be exactly")
        self._fails(lambda d: d.update(schema="tbs.package/0.2"), "unsupported package schema")
        self._fails(lambda d: d["concepts"][0].update(schema="tbs.concept/0.1"), "tbs.concept/0.2")
        self._fails(lambda d: d.update(exports=["missing"]), "names no concept")
        self._fails(lambda d: d.update(exports=["retention-rule", "billing/owner"]), "sorted")
        with self.assertRaises(pk.PackageError):
            pk.load("[1]")
        with self.assertRaises(pk.PackageError):
            make(version="1.2")
        with self.assertRaises(pk.PackageError):
            make(name="Std")
        with self.assertRaises(pk.PackageError):
            make(imports=[{"name": "std", "version": "1.0.0", "hash": "sha256:" + "0" * 64}])


class Imports(unittest.TestCase):
    def test_import_resolution_and_pins(self):
        std = pk.load(pk.to_json(make()))
        app = pk.build("app", "0.1.0", [{"id": "job", "name": "Job",
                                          "definition": "Apply [[std:retention-rule]] nightly."}],
                       ["job"], [{"name": "std", "version": "1.2.0", "hash": std["hash"]}])
        units = pk.resolve_imports(app, [std])
        unit = pk.as_unit(app, units)
        self.assertEqual([e.cls for e in resolve(unit).entries], ["resolved"])
        rule = next(c for c in std["concepts"] if c["id"] == "retention-rule")
        good = parse_target("std:retention-rule@" + rule["hash"])
        bad = parse_target("std:retention-rule@sha256:" + "0" * 64)
        self.assertEqual(resolve_target(unit, good).cls, "resolved")
        self.assertEqual(resolve_target(unit, bad).cls, "hash_mismatch")
        self.assertEqual(resolve_target(unit, parse_target("std:storage-tier")).reason, "not_exported")
        stale = dict(app, imports=[{"name": "std", "version": "1.2.0", "hash": "sha256:" + "2" * 64}])
        with self.assertRaises(pk.PackageError):
            pk.resolve_imports(stale, [std])
        with self.assertRaises(pk.PackageError):
            pk.resolve_imports(app, [])

    def test_import_cycles(self):
        h = "sha256:" + "0" * 64
        a = pk.build("a", "1.0.0", [{"id": "x", "name": "x"}], ["x"], [{"name": "b", "version": "1.0.0", "hash": h}])
        b = pk.build("b", "1.0.0", [{"id": "y", "name": "y"}], ["y"], [{"name": "a", "version": "1.0.0", "hash": h}])
        c = pk.build("c", "1.0.0", [{"id": "z", "name": "z"}], ["z"], [{"name": "a", "version": "1.0.0", "hash": h}])
        self.assertEqual(pk.import_cycles([a, b, c]), [["a", "b"]])
        self.assertEqual(pk.import_cycles([a, c]), [])
        self.assertIsInstance(Unit(a["concepts"]), Unit)


if __name__ == "__main__":
    unittest.main()
