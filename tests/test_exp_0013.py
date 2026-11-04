import unittest

from research.benchmarks import work_order as wo
from research.experiments import exp_0013 as e
from tests.test_work_order import task

BAD = "workers: 11\ninstance_type: c7g.2xlarge\npeak_rps: 560\n"   # fails k1 and k2


def rows(*artifacts, error=""):
    out = []
    for i, art in enumerate(artifacts):
        r = wo.run([task()], lambda p, t, a=art: wo.Reply(a, error=error))[0]
        r["repeat"] = i
        out.append(r)
    return out


GOOD = task()["reference_artifact"]


class TestExp0013(unittest.TestCase):
    def runs(self, haiku, ref=(GOOD, GOOD)):
        return {"haiku": rows(*haiku), "opus": rows(*ref), "sonnet": rows(*ref)}

    def test_no_go_below_threshold(self):
        res = e.analyse(self.runs([GOOD, GOOD, GOOD]), [task()])
        self.assertEqual((res["checks"], res["confirmed"], res["scored_checks"]), (5, 5, 5))
        self.assertTrue(res["decision"]["decision"].startswith("no-go"))

    def test_review_decides_go_or_checker_repair(self):
        runs = self.runs([BAD, GOOD, GOOD])                      # 2 failures in 15 = 13.3%
        res = e.analyse(runs, [task()])
        self.assertEqual(res["decision"]["decision"], "pending: haiku failures need review")
        self.assertEqual(sorted(res["decision"]["unreviewed"]), ["W1:k1:haiku:0", "W1:k2:haiku:0"])
        go = e.analyse(runs, [task()], review={"W1:k1:haiku:0": "wrong_value", "W1:k2:haiku:0": "wrong_value"})
        self.assertEqual(go["decision"]["decision"], "go: v3 uses work orders")
        self.assertEqual(go["decision"]["haiku_real"], {"failed": 2, "total": 15, "rate": 0.1333})
        rep = e.analyse(runs, [task()], review={"W1:k1:haiku:0": "checker_miss", "W1:k2:haiku:0": "wrong_value"})
        self.assertTrue(rep["decision"]["decision"].startswith("checker repair"))   # 1/15 real
        self.assertEqual(rep["review_counts"]["haiku"], {"wrong_value": 1, "omitted": 0, "checker_miss": 1,
                                                         "unreviewed": 0})

    def test_suspect_checks_need_a_verdict(self):
        ref = "workers: 14\npeak: 560\n"                        # no reference run states the instance type
        runs = self.runs([GOOD, GOOD, GOOD], ref=(ref, ref))
        res = e.analyse(runs, [task()])
        self.assertEqual(res["suspect"], ["W1:k4"])
        self.assertTrue(res["decision"]["decision"].startswith("pending: suspect"))
        dropped = e.analyse(runs, [task()], drop={"W1:k4"})
        self.assertEqual((dropped["scored_checks"], dropped["dropped"]), (4, ["W1:k4"]))
        self.assertEqual(dropped["models"]["haiku"]["by_class"]["all"]["total"], 12)
        kept = e.analyse(self.runs([ref, ref, ref], ref=(ref, ref)), [task()], keep={"W1:k4"})
        self.assertEqual(kept["models"]["haiku"]["by_class"]["all"], {"failed": 3, "total": 15, "rate": 0.2})

    def test_receiver_errors_are_excluded(self):
        runs = self.runs([GOOD, GOOD])
        runs["haiku"] += rows("", error="timeout")
        res = e.analyse(runs, [task()])
        self.assertEqual(res["models"]["haiku"]["receiver_errors"], 1)
        self.assertEqual(res["models"]["haiku"]["by_class"]["all"]["total"], 10)

    def test_bad_review_class_raises(self):
        with self.assertRaises(ValueError):
            e.analyse(self.runs([BAD]), [task()], review={"W1:k1:haiku:0": "typo"})

    def test_thread_diagnostics(self):
        self.assertEqual(e.thread_diagnostics([task()]),
                         {"derived_in_thread": ["W1:k5"], "required_not_in_thread": []})  # 560 is stated
        t = task()
        t["prose"] = t["prose"].replace("c7g.2xlarge", "the big graviton box").replace("560", "five-sixty")
        self.assertEqual(e.thread_diagnostics([t]),
                         {"derived_in_thread": [], "required_not_in_thread": ["W1:k4"]})

    def test_worksheet_lists_failures_with_items(self):
        sheet = e.worksheet({"haiku": rows(BAD)}, [task()])
        self.assertIn("failed=2/5", sheet)
        self.assertIn("item='worker count'", sheet)
        self.assertIn("workers: 11", sheet)


if __name__ == "__main__":
    unittest.main()
