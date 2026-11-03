import unittest

from research.experiments import exp_0010 as ex


def _tasks():
    return [{"id": "C01-x", "questions": [
        {"id": "q1", "kind": "combine", "type": "number", "evidence": ["a", "b", "c", "d"],
         "trap_evidence": ["t"]},
        {"id": "q2", "kind": "combine", "type": "options", "evidence": ["a", "b", "c"],
         "trap_evidence": []},
        {"id": "q3", "kind": "unknown", "type": "option", "evidence": [], "trap_evidence": []},
        {"id": "q4", "kind": "direct", "type": "option", "evidence": ["a"], "trap_evidence": []},
    ]}]


def _row(answers, correct, error=""):
    unk = {"q3"}
    return {"task": "C01-x", "error": error, "parsed": not error,
            "per_question": [{"id": f"q{i + 1}", "answer": a, "correct": c,
                              "unknown_gold": f"q{i + 1}" in unk}
                             for i, (a, c) in enumerate(zip(answers, correct))]}


class Exp0010Tests(unittest.TestCase):
    def test_classes(self):
        c = ex.question_classes(_tasks())
        self.assertEqual(c["C01:q1"], ["kind:combine", "combine:deep", "combine:trap", "combine:number"])
        self.assertEqual(c["C01:q2"], ["kind:combine", "combine:3fact", "combine:options"])
        self.assertEqual(c["C01:q3"], ["kind:unknown"])

    def test_confirmation_breakdown_and_decision(self):
        runs = {
            # q4's gold is wrong per both references -> suspect, not scored unless kept
            "opus": [_row([6, ["x"], "UNKNOWN", "b"], [True, True, True, False])],
            "sonnet": [_row([6, ["x"], "UNKNOWN", "b"], [True, True, True, False])],
            "haiku": [_row(["UNKNOWN", ["x"], "guess", "b"], [False, True, False, False]),
                      _row([6, ["y"], "UNKNOWN", "a"], [True, False, True, True])],
        }
        r = ex.analyse(runs, _tasks())
        self.assertEqual((r["questions"], r["confirmed"], r["suspect"], r["scored"]),
                         (4, 3, ["C01:q4"], 3))
        h = r["models"]["haiku"]
        self.assertEqual((h["answers"], h["wrong"], h["error_rate"]), (6, 3, 0.5))
        self.assertEqual((h["false_unknowns"], h["fabrications"]), (1, 1))
        self.assertEqual(h["by_class"]["kind:combine"], {"answers": 4, "wrong": 2, "error_rate": 0.5})
        self.assertEqual(h["by_class"]["combine:deep"]["wrong"], 1)
        self.assertEqual(h["wrong_by_question"], {"C01:q1": 1, "C01:q2": 1, "C01:q3": 1})
        self.assertEqual(r["decision"], "go")
        kept = ex.analyse(runs, _tasks(), {"C01:q4"})
        self.assertEqual((kept["scored"], kept["models"]["haiku"]["answers"]), (4, 8))

    def test_no_go_below_ten_percent(self):
        perfect = _row([6, ["x"], "UNKNOWN", "b"], [True] * 4)
        runs = {"opus": [perfect], "haiku": [perfect] * 9 + [_row(["UNKNOWN", ["x"], "UNKNOWN", "b"],
                                                                  [False, True, True, True])]}
        r = ex.analyse(runs, _tasks())
        self.assertEqual(r["models"]["haiku"]["error_rate"], 0.025)
        self.assertEqual(r["decision"], "no-go")
        self.assertEqual(ex.GO_ERROR_RATE, 0.10)


if __name__ == "__main__":
    unittest.main()
