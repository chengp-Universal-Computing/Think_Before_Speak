import json
import subprocess
import unittest

from research.benchmarks import paired_handoff as ph


class TaskSetTests(unittest.TestCase):
    def setUp(self):
        self.tasks = ph.load_tasks()

    def test_at_least_ten_tasks_with_unknown_question(self):
        self.assertGreaterEqual(len(self.tasks), 10)
        ids = [t["id"] for t in self.tasks]
        self.assertEqual(len(ids), len(set(ids)))
        for t in self.tasks:
            self.assertTrue(any(q["gold"] == ph.UNKNOWN for q in t["questions"]), t["id"])

    def test_every_arm_carries_every_gold_fact(self):
        for t in self.tasks:
            gaps = ph.parity_check(t)
            self.assertEqual(gaps, {a: [] for a in ph.ARMS}, t["id"])

    def test_packets_are_ready_and_verify(self):
        for t in self.tasks:
            pkt = ph.build_packet(t)
            self.assertEqual(pkt.status, "ready", t["id"])
            ph.ConceptPacket.from_json(pkt.to_json())  # hash round-trip

    def test_prompt_differs_only_in_handoff(self):
        t = self.tasks[0]
        a, b = ph.build_prompt(t, "prose"), ph.build_prompt(t, "tbs_md")
        strip = lambda p: p.split("=== HANDOFF END ===")[1]
        self.assertEqual(strip(a), strip(b))


class ScoringTests(unittest.TestCase):
    def test_numbers(self):
        q = {"type": "number", "gold": 5000}
        for ok in (5000, 5000.0, "5000", "5,000", "5000 rows"):
            self.assertTrue(ph.score_answer(q, ok), ok)
        for bad in (500, "UNKNOWN", None, True, "five thousand"):
            self.assertFalse(ph.score_answer(q, bad), bad)

    def test_options_and_sets(self):
        self.assertTrue(ph.score_answer({"type": "option", "gold": "api_key"}, " API_KEY."))
        self.assertFalse(ph.score_answer({"type": "option", "gold": "no"}, "yes"))
        q = {"type": "options", "gold": ["tests/", "payments/clock.py"]}
        self.assertTrue(ph.score_answer(q, ["payments/clock.py", "tests/"]))
        self.assertTrue(ph.score_answer(q, "tests/, payments/clock.py"))
        self.assertFalse(ph.score_answer(q, ["tests/"]))

    def test_unknown_gold_penalizes_guesses(self):
        q = {"type": "number", "gold": "UNKNOWN"}
        self.assertTrue(ph.score_answer(q, "unknown"))
        self.assertTrue(ph.score_answer(q, None))
        self.assertFalse(ph.score_answer(q, 20))

    def test_parse_reply_variants(self):
        self.assertIsNotNone(ph.parse_reply('```json\n{"answers": {"q1": 1}}\n```'))
        self.assertIsNotNone(ph.parse_reply('Here: {"answers": {"q1": 1}, "clarifying_questions": []}'))
        self.assertIsNone(ph.parse_reply("no json here"))
        self.assertIsNone(ph.parse_reply('{"q1": 1}'))

    def test_unparseable_reply_scores_zero(self):
        t = ph.load_tasks()[0]
        s = ph.score_reply(t, ph.Reply("sorry"))
        self.assertFalse(s["parsed"])
        self.assertEqual(s["correct"], 0)


class RunTests(unittest.TestCase):
    def test_oracle_perfect_null_floor(self):
        tasks = ph.load_tasks()
        rows = ph.run(tasks, ["prose", "tbs_md"], ph.oracle_receiver)
        s = ph.summarize(rows)
        for arm in ("prose", "tbs_md"):
            self.assertEqual(s["arms"][arm]["accuracy"], 1.0)
            self.assertEqual(s["arms"][arm]["fabrication_rate"], 0.0)
        self.assertEqual(s["paired"]["tbs_md_vs_prose"]["ties"], len(tasks))
        rows = ph.run(tasks, ["prose"], ph.null_receiver)
        s = ph.summarize(rows)["arms"]["prose"]
        self.assertEqual(s["known_accuracy"], 0.0)
        self.assertEqual(s["fabrication_rate"], 0.0)

    def test_arm_order_rotates(self):
        seen = []
        rec = lambda prompt, task: (seen.append(prompt), ph.oracle_receiver(prompt, task))[1]
        tasks = ph.load_tasks()[:2]
        rows = ph.run(tasks, ["prose", "tbs_md"], rec)
        self.assertEqual([r["arm"] for r in rows], ["prose", "tbs_md", "tbs_md", "prose"])

    def test_sign_test(self):
        self.assertEqual(ph.sign_test(0, 0), 1.0)
        self.assertAlmostEqual(ph.sign_test(10, 0), 2 / 1024)
        self.assertAlmostEqual(ph.sign_test(5, 5), 1.0)

    def test_claude_receiver_parses_cli_json(self):
        calls = []

        def fake_run(cmd, **kw):
            calls.append((cmd, kw))
            out = {"result": '{"answers": {"q1": 100}, "clarifying_questions": ["a"]}',
                   "usage": {"input_tokens": 10, "cache_read_input_tokens": 5, "output_tokens": 7},
                   "total_cost_usd": 0.01, "modelUsage": {"m": {}}}
            return subprocess.CompletedProcess(cmd, 0, json.dumps(out), "")

        import os
        saved = os.environ.pop("ANTHROPIC_API_KEY", None)
        try:
            rec = ph.make_claude_receiver(runner=fake_run)
            r = rec("prompt", {})
        finally:
            if saved is not None:
                os.environ["ANTHROPIC_API_KEY"] = saved
        self.assertEqual((r.input_tokens, r.output_tokens, r.model), (15, 7, "m"))
        cmd, kw = calls[0]
        self.assertIn("--tools", cmd)
        self.assertEqual(cmd[cmd.index("--tools") + 1], "")
        self.assertEqual(kw["input"], "prompt")
        self.assertNotIn("Think_Before_Speak", kw["cwd"])

    def test_claude_receiver_refuses_api_key(self):
        import os
        saved = os.environ.get("ANTHROPIC_API_KEY")
        os.environ["ANTHROPIC_API_KEY"] = "x"
        try:
            with self.assertRaises(RuntimeError):
                ph.make_claude_receiver()
        finally:
            if saved is None:
                os.environ.pop("ANTHROPIC_API_KEY")
            else:
                os.environ["ANTHROPIC_API_KEY"] = saved


if __name__ == "__main__":
    unittest.main()
