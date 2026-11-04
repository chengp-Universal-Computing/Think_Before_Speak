import unittest

from research.experiments import exp_0009 as ex


def _row(task, flags, error=""):
    return {"task": task, "error": error,
            "per_question": [{"id": f"q{i + 1}", "correct": f} for i, f in enumerate(flags)]}


class Exp0009Tests(unittest.TestCase):
    def test_confirmed_suspect_and_decision(self):
        runs = {
            "opus": [_row("P01-x", [True, False, True]), _row("P01-x", [True, False, True])],
            "sonnet": [_row("P01-x", [True, False, False])],
            "haiku": [_row("P01-x", [True, False, False]), _row("P01-x", [True, True, True])],
        }
        r = ex.analyse(runs)
        self.assertEqual((r["questions"], r["confirmed"], r["suspect"]), (3, 2, ["P01:q2"]))
        h = r["models"]["haiku"]
        self.assertEqual((h["answers"], h["wrong"]), (4, 1))          # q1 and q3 only
        self.assertEqual(h["wrong_by_question"], {"P01:q3": 1})
        self.assertEqual(r["decision"], "go")                          # 25% >= 5%
        kept = ex.analyse(runs, {"P01:q2"})
        self.assertEqual(kept["models"]["haiku"]["answers"], 6)
        self.assertEqual(kept["suspect_kept"], ["P01:q2"])

    def test_no_go_when_haiku_is_perfect(self):
        runs = {"opus": [_row("P02-y", [True] * 20)], "haiku": [_row("P02-y", [True] * 20)] * 3}
        r = ex.analyse(runs)
        self.assertEqual((r["models"]["haiku"]["error_rate"], r["decision"]), (0.0, "no-go"))


if __name__ == "__main__":
    unittest.main()
