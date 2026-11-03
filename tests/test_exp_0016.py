import json
import unittest

from research.benchmarks import blind_sender as bs
from research.experiments import exp_0015 as ex
from research.experiments import exp_0016 as sweep
from tests.test_exp_0015 import PACKET, PAD, task


def rows_for(tasks, note, packet):
    out = []
    for j in sweep.sender_jobs(tasks):
        text = note if j["form"] == "nl" else json.dumps(packet)
        out.append({k: v for k, v in j.items() if k != "prompt"} | {"text": text, "error": ""})
    return out


class TestExp0016(unittest.TestCase):
    def test_normalize_unit_hyphens_only(self):
        self.assertEqual(sweep.normalize("12-minute ack, 7-min window"), "12 minute ack, 7 min window")
        for same in ("2026-12-08", "cardauth-primary", "L1-L3", "99.95%"):
            self.assertEqual(sweep.normalize(same), same)
        t = task()
        t["checks"][0]["any_of"] = [r"(?<![\d.])14\s*(?:workers?)\b"]
        h = ex.build_handoff(t, {"key": "k", "task": t["id"], "form": "nl", "sender": "opus", "repeat": 0,
                                 "text": "Run 14-worker pools on c7g.2xlarge. " + PAD})
        self.assertIn("k1", h["fidelity"]["lost"])                       # identity by default (EXP-0015)
        h = ex.build_handoff(t, {"key": "k", "task": t["id"], "form": "nl", "sender": "opus", "repeat": 0,
                                 "text": "Run 14-worker pools on c7g.2xlarge. " + PAD}, normalize=sweep.normalize)
        self.assertNotIn("k1", h["fidelity"]["lost"])
        self.assertIn("14-worker", h["receiver_text"])                   # the receiver sees the original

    def test_jobs_cover_both_budgets(self):
        tasks = [task("W03-a"), task("W04-b")]
        jobs = sweep.sender_jobs(tasks)
        self.assertEqual(len(jobs), 32)
        self.assertEqual(len({j["key"] for j in jobs}), 32)
        for j in jobs:
            self.assertIn(f"at most {j['budget']} words", j["prompt"])
            self.assertTrue(j["key"].startswith(f"b{j['budget']}."))
        handoffs = sweep.handoffs_for(tasks, rows_for(tasks, "Use 14 workers on c7g.2xlarge. " + " ".join(["x"] * 40),
                                                      PACKET))
        rj = sweep.receiver_jobs(tasks, handoffs)
        self.assertEqual(len(rj), 32 * ex.RECEIVER_REPEATS)
        self.assertFalse(any(j["arm"] == "thread" for j in rj))
        over = {h["key"]: h["over_budget"] for h in handoffs if h["form"] == "nl"}
        self.assertTrue(all(v for k, v in over.items() if k.startswith("b40.")))      # 46 words > 40
        self.assertFalse(any(v for k, v in over.items() if k.startswith("b75.")))

    def test_analyze_all_separates_budgets(self):
        tasks = [task("W03-a"), task("W04-b")]
        senders = rows_for(tasks, "Use 14 workers on c7g.2xlarge; each worker handles 40 rps. " + PAD, PACKET)
        handoffs = sweep.handoffs_for(tasks, senders)
        rec = [{k: v for k, v in j.items() if k != "prompt"}
               | {"text": "workers: 14\ninstance_type: c7g.2xlarge\ncapacity_rps: " + ("TODO" if j["arm"] == "tbs" else "560"),
                  "error": "", "input_tokens": 1, "output_tokens": 1, "seconds": 0.1, "cost_usd": 0.0}
               for j in sweep.receiver_jobs(tasks, handoffs)]
        res = sweep.analyze_all(tasks, senders, rec)
        self.assertEqual(sorted(res), ["40", "75"])
        for b, r in res.items():
            m = r["main"]
            self.assertEqual(m["handoffs"], 16)
            self.assertEqual(m["rule1_sender_ceiling"]["mean_carried_share"], {"nl": 1.0, "tbs": 0.6667})
            self.assertEqual(m["rule3_receiver_pairs"]["signal"], "nl")
            # the note (94+ words) is over both budgets by more than 10%: only packets remain
            self.assertEqual(r["without_over_10pct"]["handoffs"], 8)
        self.assertTrue(all(h["over_budget"] for h in res["40"]["main"]["per_handoff"] if ".nl." in h["key"]))
        self.assertEqual(bs.content_words(PACKET), 14)   # intent 4, names 4, definitions 3, counterexample 3


if __name__ == "__main__":
    unittest.main()
