import unittest
from pathlib import Path

from research.benchmarks import blind_sender as bs
from research.benchmarks import work_order as wo
from research.experiments import exp_0016
from research.experiments import exp_0017 as x

TASKS = Path(__file__).resolve().parents[1] / "research" / "benchmarks" / "work_order_pilot2" / "tasks.json"


def row(key, arm, handoff, req_failed=0, forb=0, tokens=1000, error="", budget=150):
    """A scored-looking receiver row for analysis tests (checks fabricated for the fixture)."""
    checks = ([{"id": f"k{i}", "kind": "required", "tags": [], "passed": i >= req_failed, "match": None}
               for i in range(11)]
              + [{"id": f"f{i}", "kind": "forbidden", "tags": [], "passed": i >= forb, "match": "x"}
                 for i in range(4)])
    return {"key": key, "arm": arm, "handoff": handoff, "budget": budget, "error": error,
            "checks": [] if error else checks, "todo": 0, "input_tokens": tokens, "output_tokens": 10,
            "req_total": 0 if error else 11, "req_failed": 0 if error else req_failed,
            "forb_raw": 0 if error else forb}


class SavedPacketsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = {t["id"]: t for t in wo.load_tasks(TASKS)}
        cls.packets = x.load_packets()

    def test_all_24_saved_packets_load_and_render(self):
        self.assertEqual(len(self.packets), 24)
        self.assertEqual(len({p["key"] for p in self.packets}), 24)
        self.assertEqual(sorted({p["budget"] for p in self.packets}), [40, 75, 150])

    def test_md_arm_is_the_text_the_saved_receivers_read(self):
        for p in self.packets:
            r = x.renderings(p["task"], p["packet"])
            self.assertEqual(r["md"], bs.render_tbs_md(p["task"], p["packet"]))
            self.assertLess(len(r["compact"]), len(r["md"]), p["key"])

    def test_compact_loses_no_checked_value(self):
        """Precondition: every required value md carries, compact carries; same forbidden mentions."""
        for p in self.packets:
            t = self.tasks[p["task"]]
            r = x.renderings(p["task"], p["packet"])
            f_md = bs.fidelity(t, exp_0016.normalize(bs.scrub_hashes(r["md"])))
            f_cp = bs.fidelity(t, exp_0016.normalize(r["compact"]))
            self.assertLessEqual(set(f_cp["lost"]), set(f_md["lost"]), p["key"])
            self.assertEqual(f_cp["forbidden_mentioned"], f_md["forbidden_mentioned"], p["key"])

    def test_jobs_are_paired_shuffled_and_deterministic(self):
        jobs = x.receiver_jobs(list(self.tasks.values()), self.packets)
        self.assertEqual(len(jobs), 144)
        self.assertEqual(sum(j["arm"] == "md" for j in jobs), 72)
        self.assertEqual(len({j["key"] for j in jobs}), 144)
        again = x.receiver_jobs(list(self.tasks.values()), self.packets)
        self.assertEqual([j["key"] for j in jobs], [j["key"] for j in again])
        self.assertNotEqual([j["arm"] for j in jobs[:6]], ["md"] * 6)
        j = next(j for j in jobs if j["arm"] == "md")
        p = next(p for p in self.packets if p["key"] == j["handoff"])
        t = self.tasks[p["task"]]
        self.assertEqual(j["prompt"], wo.WORK_PROMPT.format(handoff=bs.render_tbs_md(p["task"], p["packet"]),
                                                            work_order=t["work_order"].strip()))

    def test_saved_control_rows(self):
        rows = x.saved_control_rows()
        self.assertEqual(len(rows), 72)
        self.assertTrue(all(r["arm"] == "saved" for r in rows))


class AnalysisTest(unittest.TestCase):
    def test_boot_upper(self):
        self.assertEqual(x.boot_upper([(0, 33, 0, 33)] * 24, n=500), 0.0)
        ub = x.boot_upper([(3, 33, 0, 33)] + [(0, 33, 0, 33)] * 23, n=2000)
        self.assertGreater(ub, 3 / 792)

    def test_compare_identical_arms_is_non_inferior(self):
        a = {f"h{i}": {"runs": 3, "req_failed": 0, "req_total": 33, "forb_raw": 1, "todo": 0,
                       "input_tokens": 3000, "output_tokens": 30} for i in range(24)}
        c = x.compare(a, a)
        self.assertTrue(c["non_inferior"])
        self.assertEqual(c["token_cut"], 0.0)
        self.assertEqual(c["forbidden_pairs"]["ties"], 24)

    def test_compare_flags_harm(self):
        ctrl = {f"h{i}": {"runs": 3, "req_failed": 0, "req_total": 33, "forb_raw": 0, "todo": 0,
                          "input_tokens": 3000, "output_tokens": 30} for i in range(24)}
        bad = {k: {**v, "req_failed": 2 if i % 2 else 1} for i, (k, v) in enumerate(ctrl.items())}
        c = x.compare(bad, ctrl)
        self.assertFalse(c["non_inferior"])
        self.assertGreater(c["rate_diff"], x.MARGIN)

    def test_analyze_decision_and_error_rule(self):
        hs = [f"h{i}" for i in range(4)]
        rows = [row(f"{h}~{arm}{r}", arm, h, tokens=1000 if arm == "md" else 900)
                for h in hs for arm in x.ARMS for r in range(3)]
        saved = [row(f"{h}~s{r}", "saved", h) for h in hs for r in range(3)]
        orig = x.score
        x.score = lambda tasks, rs: rs   # rows are pre-scored fixtures
        try:
            res = x.analyze([], rows, saved)
            self.assertFalse(res["inconclusive"])
            self.assertTrue(res["rule1_non_inferiority"]["non_inferior"])
            self.assertEqual(res["rule2_tokens"]["token_cut"], 0.1)
            self.assertEqual(res["decision_before_trap_guard"], "adopt if trap guard passes")
            self.assertEqual(res["md_saved_token_mismatches"], [])
            errs = [dict(r, error="timeout") if r["arm"] == "compact" and r["key"].endswith(("0", "1")) else r
                    for r in rows]
            self.assertTrue(x.analyze([], errs, saved)["inconclusive"])
        finally:
            x.score = orig

    def test_trap_guard(self):
        items = [{"rid": "t000", "arm": "md"}, {"rid": "t001", "arm": "compact"}, {"rid": "t002", "arm": "compact"}]
        ok = x.trap_guard(items, {"t000": "checker_miss", "t001": "wrong_value", "t002": "checker_miss"})
        self.assertTrue(ok["passed"])
        bad = x.trap_guard(items, {"t000": "checker_miss", "t001": "wrong_value", "t002": "wrong_value"})
        self.assertFalse(bad["passed"])
        with self.assertRaises(ValueError):
            x.trap_guard(items, {"t000": "checker_miss"})


if __name__ == "__main__":
    unittest.main()
