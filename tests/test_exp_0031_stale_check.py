import json
import tempfile
import unittest
from pathlib import Path

from research.experiments import exp_0031_stale_check as c

TEMPLATE = (Path(__file__).resolve().parents[1] / "orchestrator/session_prompt.md").read_text(encoding="utf-8")


def prompt(mode: str, handoff: str) -> str:
    return TEMPLATE.format(cycle=2, cycles=4, phase="implementation", goals="{}", cycle_remaining_h="3.00",
                           run_remaining_h="27.00", session_minutes="90", tokens_used="0",
                           token_budget="6,000,000,000", handoff_mode=mode, handoff=handoff, champion="{}")


def user(text):
    return {"type": "user", "timestamp": "2026-11-04T00:00:00.000Z", "message": {"role": "user", "content": text}}


def bash(cmd, mid="m1"):
    return {"type": "assistant", "timestamp": "2026-11-04T00:01:00.000Z",
            "message": {"id": mid, "content": [{"type": "tool_use", "name": "Bash", "input": {"command": cmd}}]}}


HELPER = "INTENT = ('Session 29: finish the '\n          'extension')\nIDS = ['a']\n"


class PartsTest(unittest.TestCase):
    def test_helper_intents_read_literal_concatenation(self):
        self.assertEqual(c.helper_intents(HELPER), ["Session 29: finish the extension"])
        self.assertEqual(c.helper_intents("INTENT = make()\n"), [])
        self.assertEqual(c.helper_intents("def (:\n"), [])

    def test_helper_intents_nested_kept_non_strings_dropped(self):
        self.assertEqual(c.helper_intents("def build():\n    INTENT = 'nested'\n"), ["nested"])
        self.assertEqual(c.helper_intents("INTENT = 42\n"), [])
        self.assertEqual(c.helper_intents("INTENT = {[1]: 2}\n"), [])          # unhashable key: no crash

    def test_compose_intents_from_cli_commands(self):
        rows = [bash('python3 -m tbs --ws ws.json compose "Session 31: do X" a b --json > orchestrator/state/handoff.json'),
                bash('grep -n "def cmd_compose" tbs/cli.py')]
        self.assertEqual(c.compose_intents(rows, Path("/nonexistent")), ["Session 31: do X"])

    def test_compose_needs_a_word_boundary_and_bad_quoting_is_skipped(self):
        rows = [bash("grep -n cmd_compose tbs/cli.py"), bash('python3 -m tbs compose "unterminated a b')]
        self.assertEqual(c.compose_intents(rows, Path("/nonexistent")), [])

    def test_helpers_run_by_python_or_python3(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "orchestrator/state").mkdir(parents=True)
            (repo / "orchestrator/state/h.py").write_text("INTENT = 'from helper'\n", encoding="utf-8")
            rows = [bash("python orchestrator/state/h.py"), bash("python3 orchestrator/state/missing.py")]
            self.assertEqual(c.compose_intents(rows, repo), ["from helper"])
            self.assertEqual(c.helpers_run(rows, repo), ["orchestrator/state/h.py"])

    def test_delivered_intent(self):
        self.assertEqual(c.delivered_intent("# TBS Packet: Session 31: do X\n\n- status: **ready**\n"),
                         "Session 31: do X")
        self.assertIsNone(c.delivered_intent("# Handoff from runner session 30\n"))
        self.assertIsNone(c.delivered_intent("intro\n# TBS Packet: Session 31: do X\n"))   # must be the first line
        self.assertIsNone(c.delivered_intent(None))


class CheckTest(unittest.TestCase):
    def test_helper_sender_cleared_compose_sender_cleared_stale_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo, tdir = Path(tmp) / "repo", Path(tmp) / "t"
            (repo / "orchestrator/state/sessions").mkdir(parents=True)
            (repo / "orchestrator/token_ledger").mkdir(parents=True)
            tdir.mkdir()
            (repo / "orchestrator/state/s28_handoff.py").write_text(HELPER, encoding="utf-8")
            sessions = {
                28: ("nl", "prose", [bash("python3 orchestrator/state/s28_handoff.py")]),
                29: ("tbs", "# TBS Packet: Session 29: finish the extension\n", []),
                30: ("nl", "prose", [bash('python3 -m tbs --ws w compose "Session 31: do X" a --json')]),
                31: ("tbs", "# TBS Packet: Session 31: do X\n", []),
                32: ("nl", "prose", []),                                   # never rebuilt the packet
                33: ("tbs", "# TBS Packet: Session 31: do X\n", []),       # so 33 got 31's packet again
            }
            ledger = []
            for n, (mode, text, calls) in sessions.items():
                ledger.append(json.dumps({"cycle": 2, "session": n, "mode": mode}))
                (repo / f"orchestrator/state/sessions/session_{n:04d}.json").write_text(
                    json.dumps({"session_id": f"s{n}"}), encoding="utf-8")
                rows = [user(prompt(mode, text))] + calls
                (tdir / f"s{n}.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
            (repo / "orchestrator/token_ledger/ledger.jsonl").write_text("\n".join(ledger) + "\n", encoding="utf-8")

            got = {r["session"]: r for r in c.check(repo, tdir, 2, [29, 30, 31, 33])}
            self.assertEqual(sorted(got), [29, 31, 33])                 # tbs-received sessions only
            self.assertTrue(got[29]["fresh"])
            self.assertFalse(got[29]["heuristic_saw_rebuild"])          # the heuristic's blind spot
            self.assertTrue(got[31]["fresh"])
            self.assertFalse(got[33]["fresh"])                          # stale: sender 32 composed nothing
            self.assertTrue(got[33]["title_found"])


if __name__ == "__main__":
    unittest.main()
