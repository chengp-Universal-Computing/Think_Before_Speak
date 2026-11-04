"""EXP-0024 driver part 1: the receiver prompts match the pre-registration (section 5)."""

from __future__ import annotations

import unittest

from research.experiments import exp_0024 as ex
from tests.test_cross_context import fixture


class Prompts(unittest.TestCase):
    def test_g0_does_not_forbid_guessing(self):
        for arm in ("1", "2"):
            prompt = ex.build_prompt(fixture(), arm, "G0")
            self.assertNotIn("guess", (ex.SYSTEM["G0"] + prompt).lower())
            self.assertIn("UNRESOLVED:", prompt)

    def test_g1_adds_cycle1_instructions(self):
        prompt = ex.build_prompt(fixture(), "1", "G1")
        self.assertIn("Never guess.", ex.SYSTEM["G1"])
        self.assertTrue(ex.SYSTEM["G1"].startswith(ex.SYSTEM["G0"]))
        self.assertIn("instead of guessing", prompt)
        self.assertEqual(prompt.replace(ex.NO_GUESS + "\n", ""), ex.build_prompt(fixture(), "1", "G0"))

    def test_arm1_has_no_material_and_arm2_has_the_context(self):
        t = fixture()
        one, two = ex.build_prompt(t, "1", "G0"), ex.build_prompt(t, "2", "G0")
        self.assertNotIn("MATERIAL", one)
        self.assertNotIn("current decision", one)
        self.assertIn("current decision", two)
        for doc in t["context"]:
            self.assertNotIn(doc["text"], one)
            self.assertIn(doc["text"].strip(), two)
        self.assertIn(t["message"], one)
        self.assertIn(t["work_order"], one)

    def test_no_required_value_in_arm1(self):
        from research.benchmarks.work_order import first_match
        t = fixture()
        one = ex.build_prompt(t, "1", "G0")
        for c in t["checks"]:
            if c["kind"] == "required":
                self.assertIsNone(first_match(c["any_of"], one), c["id"])

    def test_packet_arms_wait_for_part_2(self):
        for arm in ("3", "3L", "4"):
            with self.assertRaises(NotImplementedError):
                ex.build_prompt(fixture(), arm, "G0")
        self.assertIn("MATERIAL START", ex.build_prompt(fixture(), "3", "G0", material_text="packet text"))
        with self.assertRaises(ValueError):
            ex.build_prompt(fixture(), "2", "G0", material_text="  ")
        with self.assertRaises(ValueError):
            ex.build_prompt(fixture(), "5", "G0")


class FreezeAndView(unittest.TestCase):
    def test_freeze_requires_stable_accepted_files(self):
        import json
        import os
        import tempfile
        from pathlib import Path

        from research.benchmarks import cross_context as cc
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "T00.json"
            path.write_text(json.dumps({"schema": cc.SCHEMA, "tasks": [fixture()]}), encoding="utf-8")
            with self.assertRaises(ValueError):                  # just written
                ex.freeze([path], Path(d) / "out.json")
            old = path.stat().st_mtime - 60
            os.utime(path, (old, old))
            with self.assertRaises(ValueError):                  # the fixture fails the size rules
                ex.freeze([path], Path(d) / "out.json")
            wrong = Path(d) / "T01.json"
            wrong.write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
            os.utime(wrong, (old, old))
            with self.assertRaisesRegex(ValueError, "with id 'T01'"):
                ex.freeze([wrong], Path(d) / "out.json")

    def test_labeller_view_hides_everything_else(self):
        view = ex.labeller_view([fixture()])
        self.assertEqual(set(view["tasks"][0]), {"id", "context", "message", "work_order"})
        text = str(view)
        for hidden in ("referents", "workspace", "checks", "reference_artifact", "UNRESOLVED"):
            self.assertNotIn(hidden, text)


class Digest(unittest.TestCase):
    def test_prompt(self):
        p = ex.digest_prompt("notes here\n", 120)
        self.assertIn("about 120 words", p)
        self.assertIn("notes here\n=== NOTES END ===", p)

    def test_acceptance(self):
        prose = " ".join(["The loan period is 21 days, changed from 14 days in May."] * 10)  # 110 words
        self.assertEqual(ex.digest_issues(prose, 110, ["loan-period", "budget"]), [])
        self.assertIn("names concept ids ['loan-period']",
                      ex.digest_issues(prose + " See loan-period.", 110, ["loan-period"]))
        self.assertTrue(any("words, want" in i for i in ex.digest_issues(prose, 200, [])))
        for bad, why in (("# Notes\n" + prose, "heading"), ("- " + prose, "bullet"),
                         ("Loan period: 21 days\n" + prose, "key: value"), (prose + " sha256:abc", "hash")):
            self.assertTrue(any(why in i for i in ex.digest_issues(bad, 110, [])), why)


if __name__ == "__main__":
    unittest.main()
