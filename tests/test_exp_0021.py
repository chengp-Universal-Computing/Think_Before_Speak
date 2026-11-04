import json
import re
import subprocess
import unittest

from research.benchmarks import work_order as wo
from research.experiments import exp_0018 as e18
from research.experiments import exp_0020 as e20
from research.experiments import exp_0021 as e21
from tbs import model_elicitor as me


def task():
    return wo.load_tasks(e18.TASKS)[0]


class Exp0021Test(unittest.TestCase):
    def test_guideline_is_generic(self):
        # No hint drawn from EXP-0019/0020's observed losses (ADR-0003 addendum 4).
        for word in ("429", "dns", "slack", "host", "flag", "queue", "retention", "freeze", "unlock", "status",
                     "channel", "code", "herald", "invoices", "cardauth", "geocoding"):
            self.assertIsNone(re.search(rf"\b{word}", e21.GUIDELINE, re.I), word)
        self.assertIn("missing_information", e21.GUIDELINE)

    def test_candidate_replaces_only_the_guideline(self):
        el = e21.elicitor()
        self.assertEqual(el.model, "haiku")
        self.assertEqual(el.guideline, e21.GUIDELINE)
        self.assertNotEqual(el.prompt_hash, me.ModelElicitor(model="haiku").prompt_hash)
        prompt = me.build_prompt(e20.elicitor_text("the draft note", task()["work_order"]), el.guideline)
        self.assertTrue(prompt.startswith(e21.GUIDELINE.strip()))
        self.assertIn("the draft note", prompt)
        self.assertNotIn(task()["prose"].strip()[:200], prompt)
        self.assertIn(me.PROMPT_TEMPLATE.split("{guideline}")[1].split("{known}")[0], prompt)

    def test_elicit_and_jobs_with_a_fake_cli(self):
        reply = {"issues": [{"kind": "missing_information", "span": "cutover runbook",
                             "question": "Which host is the source primary?"}]}

        def fake_run(cmd, **kw):
            self.assertIn("--system-prompt", cmd)
            self.assertIn(e21.GUIDELINE.strip()[:60], kw["input"])
            out = {"result": json.dumps(reply), "usage": {"input_tokens": 10, "output_tokens": 5},
                   "total_cost_usd": 0.001, "modelUsage": {"claude-haiku-5-5": {}}}
            return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps(out), stderr="")

        drafts = e20.load_drafts()[:2]
        el = me.ModelElicitor(model="haiku", guideline=e21.GUIDELINE, runner=fake_run)
        rows = e20.elicit_all(task(), drafts, el, max_parallel=2)
        self.assertEqual([r["issues"][0]["question"] for r in rows], ["Which host is the source primary?"] * 2)
        jobs = e20.revision_jobs(task(), drafts, rows)
        self.assertEqual(len(jobs), 2 * 2 * e20.REPEATS)
        control = [j for j in jobs if j["arm"] == "control"]
        self.assertTrue(all(j["prompt"] == e20.revision_prompt(task(), d["text"], None)
                            for d in drafts for j in control if j["draft"] == d["key"]))
        guided = [j for j in jobs if j["arm"] == "elicitor"]
        self.assertTrue(all("Which host is the source primary?" in j["prompt"] for j in guided))


if __name__ == "__main__":
    unittest.main()
