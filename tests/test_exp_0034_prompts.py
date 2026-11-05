"""EXP-0034's sender and writer prompts: what each sees, and arm 5's acceptance rule."""

from __future__ import annotations

import unittest

from research.experiments import exp_0034_prompts as pr

TASK = {"id": "X01", "message": "MSG-MARKER please do it", "work_order": "WO-MARKER write YAML",
        "context": [{"title": "Note", "text": "CTX-MARKER loans last 21 days."}]}


class PromptTest(unittest.TestCase):
    def test_sender_sees_only_the_context(self):
        p = pr.sender_prompt(TASK)
        self.assertIn("CTX-MARKER", p)
        self.assertNotIn("MSG-MARKER", p)
        self.assertNotIn("WO-MARKER", p)
        self.assertNotIn("{context}", p)
        self.assertIn('{"type": ..., "target": ..., "note": ...}', p)  # literal braces kept

    def test_writer_sees_message_and_context_not_work_order(self):
        p = pr.writer_prompt(TASK, 120)
        self.assertIn("MSG-MARKER", p)
        self.assertIn("CTX-MARKER", p)
        self.assertNotIn("WO-MARKER", p)
        self.assertIn("at most 120 words", p)
        for ph in ("{budget}", "{message}", "{context}"):
            self.assertNotIn(ph, p)

    def test_writer_budget_must_be_positive(self):
        with self.assertRaises(ValueError):
            pr.writer_prompt(TASK, 0)

    def test_writer_acceptance(self):
        self.assertEqual(pr.writer_issues("word " * 120, 100), [])
        self.assertTrue(pr.writer_issues("word " * 121, 100))
        self.assertTrue(pr.writer_issues("", 100))
        self.assertTrue(pr.writer_issues("see sha256:abc", 100))


if __name__ == "__main__":
    unittest.main()
