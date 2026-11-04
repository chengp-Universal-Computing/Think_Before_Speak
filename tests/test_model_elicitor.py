import hashlib
import json
import os
import subprocess
import unittest
from pathlib import Path

from tbs import model_elicitor as me
from tbs.elicitation import ElicitationResult

ROOT = Path(__file__).resolve().parent.parent


def cli_out(result_text, is_error=False):
    return json.dumps({"result": result_text, "is_error": is_error,
                       "usage": {"input_tokens": 3, "cache_creation_input_tokens": 4,
                                 "cache_read_input_tokens": 5, "output_tokens": 6},
                       "total_cost_usd": 0.002, "modelUsage": {"claude-haiku-5-5": {}}})


class NoKey:
    def __enter__(self):
        self.saved = os.environ.pop("ANTHROPIC_API_KEY", None)

    def __exit__(self, *exc):
        if self.saved is not None:
            os.environ["ANTHROPIC_API_KEY"] = self.saved


class TestModelElicitor(unittest.TestCase):
    def fake(self, replies):
        calls = []
        it = iter(replies)

        def run(cmd, **kw):
            calls.append((cmd, kw))
            return subprocess.CompletedProcess(cmd, 0, next(it), "")
        return run, calls

    def test_product_prompt_is_the_frozen_guideline(self):
        # The model elicitor must send exactly the benchmark's guideline; diverging
        # is a new candidate and needs a new benchmark record, not a silent edit.
        bench = ROOT / "research/benchmarks/elicitation_v2/GUIDELINE.md"
        sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
        self.assertEqual(sha(me.GUIDELINE_PATH), sha(bench))

    def test_parses_issues_and_wraps_result(self):
        reply = 'Here you go: {"issues": [{"kind": "Vague", "span": "snappy", "question": "How fast?"},' \
                ' {"kind": "vague", "span": "snappy", "question": "dup"},' \
                ' {"kind": "dangling reference", "span": "the vendor", "question": "Which vendor?"},' \
                ' {"kind": "vague", "span": "not in text"}, {"kind": "vague", "span": ""}]}'
        run, calls = self.fake([cli_out(reply)])
        with NoKey():
            el = me.ModelElicitor(model="haiku", runner=run, guideline="GUIDE")
            asked = el.ask("Make the page snappy. Ask the vendor.")
        self.assertEqual(asked.error, "")
        self.assertEqual([(i["kind"], i["span"], i["verbatim"]) for i in asked.issues],
                         [("vague", "snappy", True), ("dangling_reference", "the vendor", True),
                          ("vague", "not in text", False)])
        r = asked.replies[0]
        self.assertEqual((r.input_tokens, r.output_tokens, r.model), (12, 6, "claude-haiku-5-5"))
        cmd, kw = calls[0]
        self.assertEqual(cmd[cmd.index("--tools") + 1], "")
        self.assertEqual(cmd[cmd.index("--model") + 1], "haiku")
        self.assertIn("--no-session-persistence", cmd)
        self.assertIn("GUIDE", kw["input"])
        self.assertIn("Make the page snappy. Ask the vendor.", kw["input"])
        self.assertNotIn(str(ROOT), kw["cwd"])

    def test_elicit_returns_elicitation_result(self):
        reply = json.dumps({"issues": [{"kind": "vague", "span": "snappy", "question": "How fast is snappy?"}]})
        run, _ = self.fake([cli_out(reply), cli_out(json.dumps({"issues": []}))])
        with NoKey():
            el = me.ModelElicitor(runner=run, guideline="G")
            res = el.elicit("The settings page must feel snappy.")
            ready = el.elicit("Paginate at 25 rows.")
        self.assertIsInstance(res, ElicitationResult)
        self.assertFalse(res.ready)
        self.assertEqual(res.ambiguities[0].sentence_index, 0)
        self.assertEqual(res.questions, ["How fast is snappy?"])
        self.assertTrue(ready.ready)

    def test_retries_then_reports_error(self):
        run, calls = self.fake([cli_out("no json here"), cli_out("still nothing")])
        with NoKey():
            asked = me.ModelElicitor(runner=run, guideline="G", attempts=2).ask("x")
        self.assertIsNone(asked.issues)
        self.assertEqual(len(calls), 2)
        self.assertIn("issues", asked.error)
        run, _ = self.fake([cli_out("nope")])
        with NoKey():
            with self.assertRaises(me.ModelElicitorError):
                me.ModelElicitor(runner=run, guideline="G", attempts=1).elicit("x")

    def test_retry_recovers_and_cli_errors_are_reported(self):
        run, calls = self.fake([cli_out("limit reached", is_error=True), cli_out('{"issues": []}')])
        with NoKey():
            asked = me.ModelElicitor(runner=run, guideline="G").ask("x")
        self.assertEqual(asked.issues, [])
        self.assertTrue(asked.replies[0].error.startswith("is_error"))
        run, _ = self.fake(["not json", "not json"])
        with NoKey():
            asked = me.ModelElicitor(runner=run, guideline="G").ask("x")
        self.assertTrue(asked.error.startswith("exit 0"))

    def test_refuses_api_key(self):
        saved = os.environ.get("ANTHROPIC_API_KEY")
        os.environ["ANTHROPIC_API_KEY"] = "x"
        try:
            with self.assertRaises(RuntimeError):
                me.ModelElicitor(guideline="G")
        finally:
            if saved is None:
                os.environ.pop("ANTHROPIC_API_KEY")
            else:
                os.environ["ANTHROPIC_API_KEY"] = saved

    def test_prompt_hash_tracks_guideline(self):
        with NoKey():
            a = me.ModelElicitor(guideline="A").prompt_hash
            b = me.ModelElicitor(guideline="B").prompt_hash
        self.assertNotEqual(a, b)
        self.assertTrue(a.startswith("sha256:"))

    def test_defined_terms_reach_the_prompt(self):
        p = me.build_prompt("Ship PXR.", "G", {"PXR"})
        self.assertIn("already knows these defined terms: PXR", p)
        self.assertNotIn("already knows", me.build_prompt("Ship PXR.", "G"))

    def test_cli_model_flag_uses_model_elicitor(self):
        import contextlib
        import io
        import tempfile
        from unittest import mock
        from tbs.cli import main

        seen = {}

        class Fake:
            def __init__(self, model=None, **kw):
                seen["model"] = model

            def elicit(self, text, defined_terms=None):
                seen["text"] = text
                return me.to_result(text, [{"kind": "vague", "span": "snappy", "question": "How fast?"}])

        with tempfile.TemporaryDirectory() as d, mock.patch.object(me, "ModelElicitor", Fake):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = main(["--ws", str(Path(d) / "ws.json"), "elicit", "--model", "haiku", "Make it snappy."])
        self.assertEqual(rc, 2)
        self.assertEqual(seen, {"model": "haiku", "text": "Make it snappy."})
        self.assertIn("How fast?", buf.getvalue())

    def test_first_json_with_skips_unrelated_objects(self):
        text = 'note {"a": 1} then {"issues": [{"span": "x"}]} trailing }'
        self.assertEqual(me.first_json_with(text, "issues"), {"issues": [{"span": "x"}]})
        self.assertIsNone(me.first_json_with("{broken", "issues"))


if __name__ == "__main__":
    unittest.main()
