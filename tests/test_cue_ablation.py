import copy
import unittest

from research.benchmarks import cue_ablation as ca
from research.experiments import exp_0011 as ex


def _source():
    return {"tasks": [{"id": "C01-x", "intent": "i", "prose": "p", "concepts": [], "clarifications": [],
                       "questions": [
                           {"id": "q1", "kind": "combine", "type": "number", "gold": 24, "evidence": ["a", "b", "c"],
                            "trap_evidence": [], "text": "Using A and B, how many workers? Answer with a number."},
                           {"id": "q2", "kind": "direct", "type": "option", "gold": "x", "evidence": ["a"],
                            "trap_evidence": [], "text": "Which? One of: x, y."},
                           {"id": "q3", "kind": "unknown", "type": "option", "gold": "UNKNOWN", "evidence": [],
                            "trap_evidence": [], "text": "Who? One of: m, n."}]}]}


class CueAblationCheckTests(unittest.TestCase):
    def test_suffix(self):
        self.assertEqual(ca.suffix("How many? Answer with a number."), "Answer with a number.")
        self.assertEqual(ca.suffix("Which ones? Any of: a, b."), "Any of: a, b.")
        self.assertEqual(ca.suffix("no format"), "")

    def test_a_clean_ablation_passes(self):
        abl = copy.deepcopy(_source())
        abl["tasks"][0]["questions"][0]["text"] = "How many workers? Answer with a number."
        self.assertEqual(ca.compare(_source(), abl), [])

    def test_every_forbidden_change_is_reported(self):
        abl = copy.deepcopy(_source())
        q1, q2 = abl["tasks"][0]["questions"][:2]
        q1["text"] = "How many workers? Answer with a bare number."      # suffix changed
        q1["gold"] = 25
        q2["text"] = "Which one? One of: x, y."                          # non-combine text changed
        abl["tasks"][0]["prose"] = "p2"
        issues = ca.compare(_source(), abl)
        self.assertIn("C01-x: prose changed", issues)
        self.assertIn("C01-x:q1: gold changed", issues)
        self.assertIn("C01-x:q1: answer-format suffix changed or missing", issues)
        self.assertIn("C01-x:q2: non-combine text changed", issues)
        self.assertEqual(ca.compare(_source(), _source()), ["C01-x:q1: combine text not rewritten"])


def _row(flags):
    return {"task": "C01-x", "error": "", "parsed": True,
            "per_question": [{"id": f"q{i + 1}", "answer": "UNKNOWN" if not f else 1, "correct": f,
                              "unknown_gold": i == 2} for i, f in enumerate(flags)]}


class Exp0011Tests(unittest.TestCase):
    def test_cue_comparison_and_decision(self):
        tasks = _source()["tasks"]
        runs = {"opus": [_row([True, True, True])], "sonnet": [_row([True, True, True])],
                "haiku": [_row([False, True, True]), _row([False, True, True]), _row([True, True, True])]}
        cued = [_row([True, True, True])] * 3
        r = ex.analyse(runs, cued, tasks)
        cc = r["cue_comparison"]
        self.assertEqual((cc["combine_questions"], cc["uncued_wrong"], cc["cued_wrong"]), (1, 2, 0))
        self.assertEqual((cc["questions_more_errors_uncued"], cc["questions_fewer_errors_uncued"]), (1, 0))
        self.assertEqual(r["cued_control_all_questions"], {"answers": 9, "wrong": 0})
        self.assertEqual(r["models"]["haiku"]["error_rate"], round(2 / 9, 4))
        self.assertEqual(r["decision"], "go")
        self.assertEqual(r["models"]["haiku"]["false_unknowns"], 2)


if __name__ == "__main__":
    unittest.main()
