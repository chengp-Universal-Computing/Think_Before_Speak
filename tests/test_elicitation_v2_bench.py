import json
import subprocess
import unittest
from pathlib import Path

from research.benchmarks import elicitation_v2_bench as eb

ROOT = Path(__file__).resolve().parent.parent
V1 = ROOT / "research/benchmarks/data/elicitation_v1.jsonl"


def issue(span, kind="vague"):
    return {"kind": kind, "span": span, "question": "?"}


class TestSpanMatching(unittest.TestCase):
    def test_contiguous_token_containment(self):
        self.assertTrue(eb.spans_match("a few", "retry a few times"))
        self.assertTrue(eb.spans_match("Fast,", "fast."))
        self.assertTrue(eb.spans_match("<PROJECT_NAME>", "PROJECT_NAME"))
        self.assertTrue(eb.spans_match("the team", "Send the summary to the team."))
        self.assertFalse(eb.spans_match("it", "items"))
        self.assertFalse(eb.spans_match("a few", "few a"))
        self.assertFalse(eb.spans_match("", "x"))

    def test_symbol_only_spans(self):
        self.assertTrue(eb.spans_match("???", "the value is ???"))
        self.assertFalse(eb.spans_match("???", "the value is set"))

    def test_max_matching_is_one_to_one_and_maximal(self):
        # left 0 can take right 0 or 1; left 1 only right 0: maximum is 2
        edges = {(0, 0), (0, 1), (1, 0)}
        pairs = eb.max_matching(2, 2, lambda i, j: (i, j) in edges)
        self.assertEqual(pairs, [(0, 1), (1, 0)])


class TestGoldAndScoring(unittest.TestCase):
    def setUp(self):
        self.texts = [{"id": "t1", "text": "Make it snappy and ask the vendor."},
                      {"id": "t2", "text": "Paginate at 25 rows."},
                      {"id": "t3", "text": "Retry a handful of times."}]
        self.a = {"t1": [issue("snappy"), issue("the vendor", "dangling_reference")],
                  "t2": [], "t3": [issue("a handful of")]}
        self.b = {"t1": [issue("snappy", "unquantified"), issue("it", "dangling_reference")],
                  "t2": [], "t3": []}
        self.gold = eb.combine(self.texts, self.a, self.b)

    def test_combine_agreed_disputed_and_readiness(self):
        g1, g2, g3 = self.gold
        self.assertEqual([i["spans"] for i in g1["issues"]], [["snappy", "snappy"]])
        self.assertIsNone(g1["issues"][0]["kind"])  # labellers disagreed on the kind
        self.assertEqual(sorted(d["span"] for d in g1["disputed"]), ["it", "the vendor"])
        self.assertEqual((g1["ready"], g2["ready"], g3["ready"]), (False, True, None))
        ag = eb.agreement(self.gold, self.a, self.b)
        self.assertEqual((ag["issues_a"], ag["issues_b"], ag["issues_agreed"]), (3, 2, 1))
        self.assertEqual(ag["issue_f1_b_vs_a"], 0.4)
        self.assertEqual(ag["readiness_agree"], 2)

    def test_combine_requires_every_id(self):
        with self.assertRaises(ValueError):
            eb.combine(self.texts, self.a, {"t1": []})

    def test_disputed_predictions_are_ignored_not_penalised(self):
        s = eb.score_item(self.gold[0], [issue("snappy"), issue("the vendor"), issue("ask")])
        self.assertEqual((s["tp"], s["fp"], s["fn"], s["ignored"]), (1, 1, 0, 1))
        self.assertEqual(s["fp_spans"], ["ask"])

    def test_one_prediction_cannot_match_two_gold_issues(self):
        g = {"id": "x", "ready": False, "disputed": [],
             "issues": [{"spans": ["fast"], "kind": "vague"}, {"spans": ["cheap"], "kind": "vague"}]}
        s = eb.score_item(g, [issue("fast and cheap")])
        self.assertEqual((s["tp"], s["fn"]), (1, 1))

    def test_kind_accuracy_only_on_agreed_kinds(self):
        g = {"id": "x", "ready": False, "disputed": [],
             "issues": [{"spans": ["fast"], "kind": "vague"}, {"spans": ["TBD"], "kind": None}]}
        s = eb.score_item(g, [issue("fast", "unquantified"), issue("TBD", "placeholder")])
        self.assertEqual((s["tp"], s["kind_ok"], s["kind_n"]), (2, 0, 1))

    def test_aggregate_and_readiness(self):
        preds = {"t1": {"issues": [issue("snappy")]}, "t2": {"issues": [issue("rows")]}, "t3": {"issues": []}}
        sm = eb.score(self.gold, preds)["summary"]
        self.assertEqual((sm["tp"], sm["fp"], sm["fn"]), (1, 1, 0))
        self.assertEqual((sm["precision"], sm["recall"]), (0.5, 1.0))
        self.assertEqual(sm["readiness_items"], 2)  # t3 readiness is disputed
        self.assertEqual((sm["readiness_accuracy"], sm["false_not_ready"], sm["false_ready"]), (0.5, 1, 0))

    def test_bootstrap_is_deterministic_and_signed(self):
        base = [{"tp": 0, "fp": 1, "fn": 1}] * 10
        cand = [{"tp": 1, "fp": 0, "fn": 0}] * 10
        r1, r2 = eb.bootstrap_f1_diff(base, cand, n=200), eb.bootstrap_f1_diff(base, cand, n=200)
        self.assertEqual(r1, r2)
        self.assertEqual(r1["f1_diff"], 1.0)
        self.assertEqual(r1["share_le_0"], 0.0)

    def test_sign_test(self):
        self.assertAlmostEqual(eb.sign_test(10, 0), 2 / 1024)
        self.assertEqual(eb.sign_test(0, 0), 1.0)


class TestV1Rescoring(unittest.TestCase):
    def test_v1_converts_and_lenient_matching_is_not_stricter_than_exact(self):
        gold = eb.load_gold(V1)
        self.assertEqual(len(gold), 32)
        res = eb.predict(eb.load_jsonl(V1), "det_v1")
        self.assertEqual(res["meta"]["errors"], 0)
        sm = eb.score(gold, res["predictions"])["summary"]
        # exact (kind, span) matching on this set gives tp=23, fp=1, fn=2 (champion
        # f1 0.9388); lenient span matching can only find at least as many
        self.assertGreaterEqual(sm["tp"], 23)
        self.assertGreaterEqual(sm["f1"], 0.9388)

    def test_model_predict_with_fake_runner_and_failure_cap(self):
        from tbs import model_elicitor as me

        def fake_run(cmd, **kw):
            out = {"result": json.dumps({"issues": [{"kind": "vague", "span": "fast", "question": "?"}]}),
                   "usage": {"input_tokens": 1, "output_tokens": 2}, "total_cost_usd": 0.0,
                   "modelUsage": {"m": {}}}
            return subprocess.CompletedProcess(cmd, 0, json.dumps(out), "")

        def bad_run(cmd, **kw):
            return subprocess.CompletedProcess(cmd, 1, "", "boom")

        texts = [{"id": f"i{k}", "text": "Make it fast."} for k in range(8)]
        ok = eb.predict(texts, "model", jobs=2,
                        model_factory=lambda model: me.ModelElicitor(model=model, runner=fake_run, guideline="G"))
        self.assertEqual(ok["meta"]["errors"], 0)
        self.assertEqual(list(ok["predictions"]), [t["id"] for t in texts])
        self.assertEqual(ok["predictions"]["i0"]["issues"][0]["span"], "fast")
        bad = eb.predict(texts, "model", jobs=1,
                         model_factory=lambda model: me.ModelElicitor(model=model, runner=bad_run,
                                                                      guideline="G", attempts=1))
        errors = [p["error"] for p in bad["predictions"].values()]
        self.assertEqual(sum(e.startswith("exit 1") for e in errors), eb.MAX_FAILURES)
        self.assertEqual(errors.count("aborted"), len(texts) - eb.MAX_FAILURES)


class TestV2Data(unittest.TestCase):
    def test_gold_file_is_consistent_when_present(self):
        if not eb.GOLD.exists():
            self.skipTest("gold not built yet")
        texts = {t["id"]: t["text"] for t in eb.load_jsonl(eb.TEXTS)}
        gold = eb.load_jsonl(eb.GOLD)
        self.assertEqual([g["id"] for g in gold], list(texts))
        rebuilt = eb.combine(eb.load_jsonl(eb.TEXTS),
                             {r["id"]: r.get("issues", []) for r in eb.load_jsonl(eb.LABELS_A)},
                             {r["id"]: r.get("issues", []) for r in eb.load_jsonl(eb.LABELS_B)})
        self.assertEqual(gold, rebuilt)  # gold is derived, never hand-edited


if __name__ == "__main__":
    unittest.main()
