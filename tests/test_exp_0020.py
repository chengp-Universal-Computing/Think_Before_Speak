import unittest

from research.benchmarks import blind_sender as bs
from research.benchmarks import work_order as wo
from research.experiments import exp_0018 as e18
from research.experiments import exp_0020 as e20

ISSUES = [{"kind": "dangling_reference", "span": "Slack only", "question": "Which Slack channel?", "verbatim": True},
          {"kind": "missing_information", "span": "freeze", "question": "", "verbatim": True}]


def task():
    return wo.load_tasks(e18.TASKS)[0]


def rev(arm, draft, rep, text):
    return {"key": f"{arm}.{draft}.r{rep}", "task": task()["id"], "arm": arm, "draft": draft, "form": "nl",
            "budget": 150, "sender": "haiku", "repeat": rep, "text": text, "error": None, "input_tokens": 10,
            "output_tokens": 5, "cost_usd": 0.001}


class Exp0020Test(unittest.TestCase):
    def test_drafts_are_exp_0019_notes(self):
        drafts = e20.load_drafts()
        self.assertEqual([d["key"] for d in drafts], [f"nl150.r{i}" for i in range(12)])
        carried = [e18.build_handoff(task(), d)["fidelity"]["carried"] for d in drafts]
        self.assertEqual(sum(carried) / 12, 29.25)   # EXP-0019's recorded nl150 mean

    def test_prompts_differ_only_in_the_questions(self):
        t, draft = task(), "Herald: build 4.12.2. Warnings Slack only."
        control = e20.revision_prompt(t, draft, None)
        guided = e20.revision_prompt(t, draft, ISSUES)
        self.assertTrue(control.startswith(bs.sender_prompt(t, "nl", 150)))
        self.assertIn("at most 150 words", control)
        self.assertIn(draft, control)
        block = e20.QUESTIONS_INTRO + '1. Which Slack channel?\n2. What exactly is meant by "freeze"?'
        self.assertIn(block, guided)
        self.assertEqual(guided.replace(block, ""), control)
        self.assertEqual(e20.revision_prompt(t, draft, []), control)

    def test_elicitor_sees_draft_and_work_order_only(self):
        t = task()
        text = e20.elicitor_text("the draft note", t["work_order"])
        self.assertTrue(text.startswith("the draft note"))
        self.assertIn(t["work_order"].strip(), text)
        self.assertLess(len(text.split()), 200)
        self.assertNotIn(t["prose"].strip()[:200], text)

    def test_signflip(self):
        self.assertEqual(e20.signflip_p([1.0, 1.0, 1.0]), 0.125)
        self.assertEqual(e20.signflip_p([2.0, -1.0]), 0.5)
        self.assertEqual(e20.signflip_p([0.0, 0.0]), 1.0)
        self.assertEqual(e20.signflip_p([-1.0, -1.0]), 1.0)
        self.assertEqual(e20.signflip_p([]), 1.0)
        self.assertLess(e20.signflip_p([1.0] * 12), 0.001)

    def test_jobs_skip_ready_and_failed_drafts(self):
        drafts = e20.load_drafts()[:3]
        el = [{"draft": drafts[0]["key"], "issues": ISSUES}, {"draft": drafts[1]["key"], "issues": []},
              {"draft": drafts[2]["key"], "issues": None}]
        jobs = e20.revision_jobs(task(), drafts, el)
        self.assertEqual(len(jobs), 2 * e20.REPEATS + e20.REPEATS)
        self.assertEqual(len({j["key"] for j in jobs}), len(jobs))
        self.assertEqual({j["draft"] for j in jobs if j["arm"] == "elicitor"}, {drafts[0]["key"]})
        self.assertNotIn(drafts[2]["key"], {j["draft"] for j in jobs})
        self.assertEqual(jobs[0]["arm"], "elicitor")
        self.assertEqual(jobs[1]["arm"], "control")    # arms interleaved
        self.assertIn("Which Slack channel?", jobs[0]["prompt"])
        self.assertNotIn("Which Slack channel?", jobs[1]["prompt"])

    def test_analyze(self):
        t, drafts = task(), e20.load_drafts()
        ref = t["reference_artifact"]
        el = [{"draft": d["key"], "issues": [] if i == 0 else ISSUES,
               "replies": [{"input_tokens": 100, "output_tokens": 50, "cost_usd": 0.002, "seconds": 3.0,
                            "error": ""}]} for i, d in enumerate(drafts)]
        rows = []
        for i, d in enumerate(drafts):
            for rep in range(e20.REPEATS):
                rows.append(rev("control", d["key"], rep, d["text"]))
                if i:
                    rows.append(rev("elicitor", d["key"], rep, ref))
        res = e20.analyze(t, drafts, el, rows)
        self.assertEqual(res["elicitor"]["ready"], [drafts[0]["key"]])
        self.assertEqual(res["arms"]["control"]["carried"]["mean"], 29.25)
        self.assertEqual(res["arms"]["elicitor"]["handoffs"], 1 + 11 * e20.REPEATS)
        self.assertEqual(res["rule1_values"]["wins"], 11)
        self.assertEqual(res["rule1_values"]["ties"], 1)
        self.assertTrue(res["rule1_values"]["pass"])
        self.assertFalse(res["rule2_values_per_word"]["pass"])    # the long artifact is not denser
        self.assertTrue(res["decision"].startswith("more values but not per word"))
        self.assertEqual(res["per_draft"][0]["elicitor"], res["per_draft"][0]["draft"])
        self.assertEqual(res["reported"]["control_vs_draft_values"]["ties"], 12)
        self.assertEqual(res["cost"]["elicitor_calls"]["calls"], 12)


if __name__ == "__main__":
    unittest.main()
