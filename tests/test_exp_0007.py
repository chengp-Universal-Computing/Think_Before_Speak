"""Tests for the EXP-0007 driver's validation and det_v2 prediction helpers."""

import unittest

from research.experiments import exp_0007 as e


class TestValidation(unittest.TestCase):
    def test_texts(self):
        ok = [{"id": "y01", "text": "Do X.", "author_intent": "clear"},
              {"id": "y02", "text": "Do Y soon.", "author_intent": "unclear"}]
        self.assertEqual(e.validate_texts(ok, ["y01", "y02"]), [])
        bad = [{"id": "y01", "text": " ", "author_intent": "maybe"}]
        problems = e.validate_texts(bad, ["y01", "y02"])
        self.assertEqual(len(problems), 3)  # ids, empty text, bad intent

    def test_labels_order_kind_and_verbatim_spans(self):
        texts = [{"id": "y01", "text": "Make the  page snappy."}, {"id": "y02", "text": "Rename foo to bar."}]
        good = [{"id": "y01", "issues": [{"kind": "vague", "span": "Snappy", "question": "?"}]},
                {"id": "y02", "issues": []}]
        self.assertEqual(e.validate_labels(good, texts), [])
        self.assertTrue(e.validate_labels(list(reversed(good)), texts))
        wrong_kind = [{"id": "y01", "issues": [{"kind": "fuzzy", "span": "snappy"}]}, {"id": "y02", "issues": []}]
        self.assertTrue(e.validate_labels(wrong_kind, texts))
        paraphrase = [{"id": "y01", "issues": [{"kind": "vague", "span": "quick page"}]}, {"id": "y02", "issues": []}]
        self.assertTrue(e.validate_labels(paraphrase, texts))
        whitespace = [{"id": "y01", "issues": [{"kind": "vague", "span": "the page"}]}, {"id": "y02", "issues": []}]
        self.assertEqual(e.validate_labels(whitespace, texts), [])

    def test_det_v2_prediction_shape(self):
        res = e.predict_det_v2([{"id": "y01", "text": "Ship it once the build is stable enough."},
                                {"id": "y02", "text": "Rename `foo` to `bar` in utils.py."}])
        self.assertEqual(list(res["predictions"]), ["y01", "y02"])
        self.assertEqual(res["predictions"]["y02"]["issues"], [])
        self.assertTrue(res["predictions"]["y01"]["issues"])
        self.assertEqual(res["meta"]["elicitor"], "det_v2")
        self.assertEqual(len(res["meta"]["module_sha256"]), 64)


class TestV3Data(unittest.TestCase):
    def test_texts_are_the_frozen_file(self):
        path = e.V3 / "texts.jsonl"
        if not path.exists():
            self.skipTest("v3 texts not prepared")
        self.assertEqual(e.sha(path), "1456a9f504e84aebdc54bd38ae69e73887e768c117abcdabb0716f3ebbcfb1cf")

    def test_gold_is_derived_from_the_two_label_files(self):
        if not (e.V3 / "gold.jsonl").exists():
            self.skipTest("v3 gold not built yet")
        texts = e.eb.load_jsonl(e.V3 / "texts.jsonl")
        gold = e.eb.load_jsonl(e.V3 / "gold.jsonl")
        rebuilt = e.eb.combine(texts, *({r["id"]: r.get("issues", []) for r in e.eb.load_jsonl(e.V3 / f"labels_{w}.jsonl")}
                                        for w in "ab"))
        self.assertEqual(gold, rebuilt)  # gold is derived, never hand-edited


if __name__ == "__main__":
    unittest.main()
