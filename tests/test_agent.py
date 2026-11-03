import json
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

from orchestrator.agent import detect_usage_limit, parse_output, run_session


def script(body: str) -> list[str]:
    d = tempfile.mkdtemp()
    p = Path(d) / "fake_agent.py"
    p.write_text(textwrap.dedent(body))
    return [sys.executable, str(p)]


class AgentTests(unittest.TestCase):
    def test_success_parses_usage_and_marks_child(self):
        cmd = script("""
            import json, os, sys
            prompt = sys.stdin.read()
            print(json.dumps({"type": "result", "subtype": "success", "is_error": False,
                "result": "did " + prompt[:5] + " child=" + os.environ.get("TBS_RUNNER_CHILD", ""),
                "usage": {"input_tokens": 10, "output_tokens": 5, "cache_read_input_tokens": 100,
                          "cache_creation_input_tokens": 7},
                "total_cost_usd": 0.01, "num_turns": 3, "session_id": "abc"}))
        """)
        r = run_session(cmd, "hello world", tempfile.mkdtemp(), 30)
        self.assertTrue(r.ok)
        self.assertEqual(r.usage["cache_read_input_tokens"], 100)
        self.assertIn("child=1", r.result_text)
        self.assertEqual(r.num_turns, 3)

    def test_usage_limit_detected_with_reset(self):
        cmd = script("""
            import json
            print(json.dumps({"type": "result", "is_error": True,
                "result": "Claude AI usage limit reached|1900000000"}))
            raise SystemExit(1)
        """)
        r = run_session(cmd, "", tempfile.mkdtemp(), 30)
        self.assertTrue(r.usage_limited)
        self.assertEqual(r.reset_at, 1900000000.0)
        self.assertFalse(r.ok)

    def test_success_mentioning_rate_limit_is_not_limited(self):
        cmd = script("""
            import json
            print(json.dumps({"type": "result", "is_error": False,
                "result": "Implemented the rate limit middleware (HTTP 429)."}))
        """)
        r = run_session(cmd, "", tempfile.mkdtemp(), 30)
        self.assertFalse(r.usage_limited)
        self.assertTrue(r.ok)

    def test_timeout_kills_child(self):
        cmd = script("""
            import time
            time.sleep(30)
        """)
        r = run_session(cmd, "", tempfile.mkdtemp(), 1)
        self.assertTrue(r.timed_out)
        self.assertFalse(r.ok)
        self.assertLess(r.ended_at - r.started_at, 15)

    def test_silent_exit_zero_is_not_success(self):
        cmd = script("""
            pass
        """)
        r = run_session(cmd, "", tempfile.mkdtemp(), 30)
        self.assertTrue(r.no_result)
        self.assertFalse(r.ok)

    def test_parse_helpers(self):
        self.assertEqual(parse_output('noise\n{"a": 1}\n'), {"a": 1})
        self.assertEqual(parse_output(json.dumps([{"type": "x"}, {"type": "result", "b": 2}]))["b"], 2)
        self.assertEqual(parse_output(""), {})
        self.assertTrue(detect_usage_limit("You've hit your usage limit · resets 5pm")[0])
        self.assertFalse(detect_usage_limit("all good")[0])


if __name__ == "__main__":
    unittest.main()
