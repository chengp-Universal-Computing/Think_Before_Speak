import hashlib
import json
import unittest

from research.benchmarks import blind_sender as bs
from research.benchmarks import multi_artifact as ma
from research.benchmarks import work_order as wo
from research.experiments import exp_0018 as e18

FROZEN_SHA256 = "f5c642c9d1647561db32728e775a63daf9dcdda5cffd1e8ccbe53bd1d3a3c439"


def pilot():
    return wo.load_tasks(e18.TASKS)[0]


def row(key, arm, form, sender, rep, text, budget=None, error=None):
    return {"key": key, "task": pilot()["id"], "arm": arm, "budget": budget, "form": form, "sender": sender,
            "repeat": rep, "text": text, "error": error, "input_tokens": 100, "output_tokens": 50,
            "cost_usd": 0.01}


class NormalizeTest(unittest.TestCase):
    def test_sentence_final_period_after_digit(self):
        self.assertEqual(e18.normalized_form("max replicas 24. Then 16."), "max replicas 24 Then 16")
        self.assertEqual(e18.normalized_form("version 4.12.2."), "version 4.12.2")
        self.assertEqual(e18.normalized_form("baseline 0.15% and 3.6"), "baseline 0.15% and 3.6")

    def test_list_markers_and_hyphens(self):
        self.assertEqual(e18.normalized_form("12. first step\n  3. next"), "12. first step\n  3. next")
        self.assertEqual(e18.normalized_form("a 12-minute ack, L1-L3"), "a 12 minute ack, L1-L3")

    def test_union_keeps_the_text_as_written(self):
        self.assertEqual(e18.normalize("no change here"), "no change here")
        out = e18.normalize("primary inv-pg12-a1, max 24.")
        self.assertTrue(out.startswith("primary inv-pg12-a1, max 24."))
        self.assertIn("max 24\n", out + "\n")

    def test_bare_number_patterns_now_match(self):
        k13 = next(c for c in pilot()["checks"] if c["id"] == "W01.k13")
        self.assertIsNone(wo.first_match(k13["any_of"], "us-east-1 max is 24."))
        self.assertIsNotNone(wo.first_match(k13["any_of"], e18.normalize("us-east-1 max is 24.")))
        self.assertIsNone(wo.first_match(k13["any_of"], e18.normalize("24. Then the rest")))   # list marker

    def test_reference_artifact_carries_every_scored_value(self):
        t = pilot()
        for norm in (e18.normalize, lambda s: s):
            f = bs.fidelity(t, norm(t["reference_artifact"]), e18.excluded(t))
            self.assertEqual((f["carried"], f["required"]), (37, 37))


class PromptAndJobsTest(unittest.TestCase):
    def test_free_prompt_is_budgeted_prompt_without_budget_line(self):
        t = pilot()
        for form in bs.FORMS:
            free, b150 = e18.sender_prompt(t, form, None), e18.sender_prompt(t, form, 150)
            self.assertNotIn("Keep the handoff to at most", free)
            self.assertIn("at most 150 words", b150)
            self.assertEqual(b150.replace(bs.budget_line(150).strip() + "\n\n", ""), free)
        with self.assertRaises(ValueError):
            e18.sender_prompt(t, "xml", None)

    def test_sender_jobs(self):
        jobs = e18.sender_jobs([pilot()])
        self.assertEqual(len(jobs), 32)
        self.assertEqual(len({j["key"] for j in jobs}), 32)
        self.assertEqual({j["budget"] for j in jobs}, {None, 150})
        self.assertTrue(all("=== THREAD START ===" in j["prompt"] for j in jobs))

    def test_receiver_jobs(self):
        t = pilot()
        h = e18.build_handoff(t, row("free.nl.opus.r0", "free", "nl", "opus", 0, "note"))
        jobs = e18.receiver_jobs(t, [h])
        self.assertEqual(sum(j["arm"] == "free" for j in jobs), 3)
        self.assertEqual(sum(j["arm"] == "thread" for j in jobs), 5)
        self.assertIn("=== ARTIFACT 2 === and so on", jobs[0]["prompt"])


class ScoringTest(unittest.TestCase):
    def test_reference_passes_and_unsegmented_is_format_failure(self):
        t = pilot()
        ok = e18.score_run(t, t["reference_artifact"])
        self.assertTrue(ok["segmented"])
        self.assertTrue(all(c["passed"] for c in ok["checks"]))
        flat = t["reference_artifact"].replace("=== ARTIFACT 3 ===", "")
        bad = e18.score_run(t, flat)
        self.assertFalse(bad["segmented"])
        self.assertEqual(len(bad["checks"]), 49)
        self.assertFalse(any(c["passed"] for c in bad["checks"]))
        whole = e18.score_run(t, flat, whole_text=True)
        self.assertEqual(len(whole["checks"]), 88)

    def test_analyze_arm_on_synthetic_rows(self):
        t = pilot()
        ref = t["reference_artifact"]
        senders = [row(f"free.{f}.{s}.r{r}", "free", f, s, r, ref if f == "nl" else "not json")
                   for f in ("nl", "tbs") for s in ("opus", "haiku") for r in range(4)]
        recv = [{**row(f"free.nl.{s}.r{r}~haiku{k}", "free", "nl", s, r, ref), "handoff": f"free.nl.{s}.r{r}"}
                for s in ("opus", "haiku") for r in range(4) for k in range(3)]
        res = e18.analyze_arm(t, senders, recv)
        self.assertEqual(res["fidelity_scored"], 37)
        self.assertEqual(res["rule1_loss"]["mean_carried_share"], {"nl": 1.0, "tbs": 0.0})
        self.assertTrue(res["rule1_loss"]["loss"])
        self.assertEqual(res["failed_handoffs"], {"nl": 0, "tbs": 8})
        self.assertEqual(res["rule3_receiver_pairs"]["nl_better"], 8)
        self.assertEqual(res["receiver_rates"]["nl"]["required"]["failed"], 0)
        self.assertEqual(res["receiver_rates"]["nl"]["in_plus_out_mean"], 150)
        self.assertEqual(res["fidelity_link"]["nl"]["carried"]["total"], 37 * 24)
        res49 = e18.analyze_arm(t, senders, recv, drop=frozenset())
        self.assertEqual(res49["fidelity_scored"], 49)


class FrozenFileTest(unittest.TestCase):
    def test_frozen_file_is_valid_and_reproducible(self):
        raw = e18.TASKS.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), FROZEN_SHA256)
        self.assertEqual(ma.dumps(ma.build_pilot()).encode("utf-8"), raw)
        t = pilot()
        self.assertEqual(ma.validate_merged(t), [])
        self.assertEqual(t["fidelity_excluded"], ma.fidelity_exclusions(t))
        self.assertEqual(sum(c["kind"] == "required" for c in t["checks"]), 49)
        self.assertEqual(len(t["fidelity_excluded"]), 12)
        files = json.loads(raw)["tasks"][0]["source_files"]
        for path, digest in files.items():
            self.assertEqual(hashlib.sha256((ma.BENCH.parent.parent / path).read_bytes()).hexdigest(), digest)


if __name__ == "__main__":
    unittest.main()
