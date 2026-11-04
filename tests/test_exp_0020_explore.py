import unittest

from research.experiments import exp_0020_explore as x


def h(arm, draft, lost):
    return {"arm": arm, "draft": draft, "fidelity": {"lost": lost}}


class Exp0020ExploreTest(unittest.TestCase):
    HS = [h("draft", "nl150.r0", ["W02.k7", "W03.k7"]), h("draft", "nl150.r1", ["W02.k7"]),
          h("elicitor", "nl150.r0", ["W03.k7"]), h("elicitor", "nl150.r0", ["W03.k7", "W01.k5"]),
          h("control", "nl150.r0", ["W02.k7", "W03.k7"]), h("control", "nl150.r1", []),
          h("elicitor", "nl150.r1", ["W02.k7"])]
    EL = [{"draft": "nl150.r0", "issues": [{"span": "Post-unlock", "question": "What event is unlock?"}]},
          {"draft": "nl150.r1", "issues": [{"span": "x", "question": "Which region?"}]}]

    def test_by_check(self):
        res = x.by_check(self.HS)
        self.assertEqual(res["W02.k7"], {"elicitor": [2, 0], "control": [1, 0]})
        self.assertEqual(res["W01.k5"], {"elicitor": [0, 1], "control": [0, 0]})
        self.assertNotIn("W03.k7", res)

    def test_targeted(self):
        rows = x.targeted(self.HS, self.EL, "W02.k7", x.TARGETS["W02.k7"])
        self.assertEqual(rows, [{"draft": "nl150.r0", "asked": True, "elicitor": 2, "control": 0},
                                {"draft": "nl150.r1", "asked": False, "elicitor": 0, "control": 1}])
        s = x.summarize_targeted(rows)
        self.assertEqual(s["asked"], {"drafts": 1, "elicitor": 2, "control": 0})
        self.assertEqual(s["not_asked"], {"drafts": 1, "elicitor": 0, "control": 1})


if __name__ == "__main__":
    unittest.main()
