"""The durable usage ledger (``orchestrator/usage_ledger.py``) and its sources (Cycle 05, EXP-0050).

One test per case the Cycle 05 taskbook (section 3) lists: new session, resumed session, multiple
subagents, nested and parallel calls, retry after a timeout, duplicate delivery, a crash during a
write, a missing final response, an interrupted benchmark, and cache token reporting.
"""

import json
import os
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

from orchestrator import usage_ledger as ul
from orchestrator import usage_sources as us

ROOT = Path(__file__).resolve().parents[1]


def u(i=0, o=0, cw=0, cr=0):
    return {"input_tokens": i, "output_tokens": o, "cache_creation_input_tokens": cw, "cache_read_input_tokens": cr}


class LedgerCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "usage.jsonl"
        self.led = ul.UsageLedger(self.path)

    def tearDown(self):
        self.tmp.cleanup()


class CasesFromTheTaskbook(LedgerCase):
    def test_new_session_started_then_final(self):
        self.led.record("r/s0001", "started")
        t = self.led.totals()
        self.assertFalse(t.complete)
        self.assertEqual(t.unknown[0]["invocation_id"], "r/s0001")
        self.led.record("r/s0001", "final", usage=u(10, 20, 30, 40), usage_scope="self_and_children",
                        cost_usd_estimate=0.5, source="cli_result.modelUsage")
        t = self.led.totals()
        self.assertTrue(t.complete)
        self.assertEqual(t.total_tokens, 100)
        self.assertEqual(t.usage, u(10, 20, 30, 40))
        self.assertEqual(t.cost_usd_estimate, 0.5)

    def test_resumed_session_reports_its_lineage_once(self):
        # the first run reports its own total; the resume reports the lineage's cumulative total
        self.led.record("r/s0001", "final", usage=u(100, 10), lineage_id="sid-1", usage_span="lineage")
        self.led.record("r/s0002", "final", usage=u(150, 25), lineage_id="sid-1", resume_of="r/s0001",
                        usage_span="lineage")
        t = self.led.totals()
        self.assertTrue(t.complete)
        self.assertEqual(t.total_tokens, 175, "a lineage's cumulative reports are not summed")

    def test_resumed_session_with_per_run_reports_is_summed(self):
        self.led.record("r/s0001", "final", usage=u(100, 10), lineage_id="sid-1")
        self.led.record("r/s0002", "final", usage=u(50, 15), lineage_id="sid-1", resume_of="r/s0001")
        self.assertEqual(self.led.totals().total_tokens, 175)

    def test_a_shrinking_cumulative_lineage_is_a_conflict(self):
        self.led.record("a", "final", usage=u(100), lineage_id="L", usage_span="lineage")
        self.led.record("b", "final", usage=u(90), lineage_id="L", resume_of="a", usage_span="lineage")
        t = self.led.totals()
        self.assertFalse(t.complete)
        self.assertEqual(len(t.conflicts), 1)

    def test_multiple_subagents_inside_the_parent_count_are_not_added_again(self):
        self.led.record("s", "final", usage=u(1000, 100), usage_scope="self_and_children")
        for i in range(3):
            self.led.record(f"s/agent-{i}", "final", kind="subagent", parent_id="s", usage=u(200, 20))
        t = self.led.totals()
        self.assertTrue(t.complete)
        self.assertEqual(t.total_tokens, 1100)

    def test_subagents_are_added_when_the_parent_counts_only_itself(self):
        self.led.record("s", "final", usage=u(1000, 100), usage_scope="self")
        for i in range(3):
            self.led.record(f"s/agent-{i}", "final", kind="subagent", parent_id="s", usage=u(200, 20))
        self.assertEqual(self.led.totals().total_tokens, 1100 + 3 * 220)

    def test_nested_subagents_and_a_separate_benchmark_process(self):
        self.led.record("s", "final", usage=u(1000), usage_scope="self_and_children")
        self.led.record("s/a", "final", kind="subagent", parent_id="s", usage=u(300))
        self.led.record("s/a/b", "final", kind="subagent", parent_id="s/a", usage=u(100))
        # a claude -p call started from the session's shell is a separate process: not in modelUsage
        self.led.record("s/exp/call-1", "final", kind="benchmark_call", parent_id="s", usage=u(40, 4))
        t = self.led.totals()
        self.assertTrue(t.complete)
        self.assertEqual(t.total_tokens, 1044)

    def test_parallel_appends_from_threads_and_processes_lose_nothing(self):
        def worker(k):
            for j in range(25):
                self.led.record(f"exp/call-{k}-{j}", "final", kind="benchmark_call", usage=u(1, 1))
        threads = [threading.Thread(target=worker, args=(k,)) for k in range(4)]
        for th in threads:
            th.start()
        code = ("import sys; from pathlib import Path; from orchestrator.usage_ledger import UsageLedger\n"
                "led = UsageLedger(Path(sys.argv[1]))\n"
                "for j in range(25): led.record(f'proc/call-{sys.argv[2]}-{j}', 'final', kind='benchmark_call', "
                "usage={'input_tokens': 1, 'output_tokens': 1})\n")
        procs = [subprocess.Popen([sys.executable, "-c", code, str(self.path), str(k)], cwd=ROOT) for k in range(3)]
        for th in threads:
            th.join()
        for p in procs:
            self.assertEqual(p.wait(timeout=60), 0)
        t = self.led.totals()
        self.assertTrue(t.complete, t.corrupt)
        self.assertEqual(t.invocations, 4 * 25 + 3 * 25)
        self.assertEqual(t.total_tokens, 2 * (4 * 25 + 3 * 25))

    def test_retry_after_timeout_keeps_the_first_attempt_visible(self):
        self.led.record("exp/call-7", "started", kind="benchmark_call", attempt=1)
        self.led.record("exp/call-7", "unknown", kind="benchmark_call", attempt=1, reason="timed out after 300 s")
        self.led.record("exp/call-7#2", "final", kind="benchmark_call", attempt=2, usage=u(50, 5))
        t = self.led.totals()
        self.assertEqual(t.total_tokens, 55)
        self.assertFalse(t.complete, "the timed-out attempt's usage is unknown, so the total is a lower bound")
        self.assertEqual([x["invocation_id"] for x in t.unknown], ["exp/call-7"])

    def test_duplicate_delivery_does_not_inflate(self):
        ev = ul.make_event("s1", "final", usage=u(10, 10))
        for _ in range(3):
            self.led.append(ev)
        again = ul.make_event("s1", "final", usage=u(10, 10), event_id="a-fresh-id")  # same content, new id
        self.led.append(again)
        t = self.led.totals()
        self.assertEqual(t.total_tokens, 20)
        self.assertEqual(t.duplicates, 3)
        self.assertTrue(t.complete)

    def test_replay_is_idempotent(self):
        self.led.record("a", "final", usage=u(5))
        self.led.record("b", "started")
        first = self.led.totals().to_dict()
        events, corrupt = self.led.read()
        self.assertEqual(ul.reduce(events + events, corrupt).to_dict() | {"duplicates": 0},
                         first | {"duplicates": 0})

    def test_different_final_reports_conflict_until_one_supersedes(self):
        a = self.led.record("s", "final", usage=u(10), source="cli_result.modelUsage")
        self.led.record("s", "final", usage=u(12), source="transcript")
        t = self.led.totals()
        self.assertFalse(t.complete)
        self.assertEqual(t.total_tokens, 12, "the conservative count is used meanwhile")
        self.led.record("s", "final", usage=u(12), source="reconciliation", supersedes=a["event_id"])
        # the 12-token transcript report and the superseding one agree; the 10-token one is replaced
        self.assertTrue(self.led.totals().complete)

    def test_crash_during_a_write_leaves_a_torn_line_that_is_reported(self):
        self.led.record("a", "final", usage=u(5))
        with open(self.path, "ab") as f:
            f.write(b'{"schema": "tbs.usage-event/2", "invocation_id": "b", "pha')  # torn by a crash
        t = self.led.totals()
        self.assertFalse(t.complete)
        self.assertEqual(len(t.corrupt), 1)
        self.assertEqual(t.total_tokens, 5)
        # the next append ends the torn line first, so it is not glued onto it
        self.led.record("c", "final", usage=u(7))
        events, corrupt = self.led.read()
        self.assertEqual([e["invocation_id"] for e in events], ["a", "c"])
        self.assertEqual(len(corrupt), 1)

    def test_a_real_sigkill_mid_stream_leaves_at_most_one_torn_line(self):
        code = ("import sys, os; from pathlib import Path; from orchestrator.usage_ledger import UsageLedger\n"
                "led = UsageLedger(Path(sys.argv[1])); i = 0\n"
                "while True:\n    led.record(f'k/{i}', 'final', usage={'input_tokens': 1}); i += 1\n")
        p = subprocess.Popen([sys.executable, "-c", code, str(self.path)], cwd=ROOT)
        deadline = time.time() + 20
        while time.time() < deadline and (not self.path.exists() or self.path.stat().st_size < 20000):
            time.sleep(0.05)
        os.kill(p.pid, signal.SIGKILL)
        p.wait(timeout=10)
        events, corrupt = self.led.read()
        self.assertGreater(len(events), 10)
        self.assertLessEqual(len(corrupt), 1)
        self.assertEqual(ul.reduce(events, corrupt).total_tokens, len(events))
        ids = [int(e["invocation_id"].split("/")[1]) for e in events]
        self.assertEqual(ids, list(range(len(ids))), "every complete line before the kill is intact")

    def test_a_tampered_line_fails_its_checksum(self):
        self.led.record("a", "final", usage=u(5))
        text = self.path.read_text().replace('"input_tokens":5', '"input_tokens":1')
        self.path.write_text(text)
        t = self.led.totals()
        self.assertEqual(t.corrupt[0]["reason"], "checksum mismatch")
        self.assertFalse(t.complete)

    def test_missing_final_response(self):
        self.led.record("r/s0003", "started")
        self.led.record("r/s0003", "unknown", reason="exited 0 but printed no result")
        t = self.led.totals()
        self.assertFalse(t.complete)
        self.assertEqual(t.unknown[0]["reason"], "exited 0 but printed no result")

    def test_interrupted_benchmark(self):
        for j in range(5):
            self.led.record(f"exp/c{j}", "started", kind="benchmark_call")
        for j in range(3):  # the driver was killed after three calls returned
            self.led.record(f"exp/c{j}", "final", kind="benchmark_call", usage=u(100, 10))
        t = self.led.totals()
        self.assertEqual(t.total_tokens, 330)
        self.assertEqual(sorted(x["invocation_id"] for x in t.unknown), ["exp/c3", "exp/c4"])

    def test_partial_is_a_lower_bound_and_keeps_the_total_open(self):
        self.led.record("s", "partial", usage=u(80, 5), reason="killed; transcripts only")
        t = self.led.totals()
        self.assertEqual(t.total_tokens, 85)
        self.assertEqual(t.partial[0]["lower_bound_tokens"], 85)
        self.assertFalse(t.complete)

    def test_cache_tokens_are_kept_apart_and_added_once(self):
        # Anthropic semantics: input excludes cache reads and writes
        self.led.record("s", "final", usage=u(3, 400, 25_000, 1_200_000))
        self.assertEqual(self.led.totals().total_tokens, 3 + 400 + 25_000 + 1_200_000)
        # a driver row whose input already includes the cache is normalized, not double counted
        row = {"input_tokens": 1_225_003, "output_tokens": 400, "cache_creation_input_tokens": 25_000,
               "cache_read_input_tokens": 1_200_000}
        self.assertEqual(ul.normalize_usage(row, input_includes_cache=True), u(3, 400, 25_000, 1_200_000))
        with self.assertRaises(ul.LedgerError):
            ul.normalize_usage({"input_tokens": 5, "cache_read_input_tokens": 9}, input_includes_cache=True)

    def test_model_usage_is_summed_over_models(self):
        mu = {"claude-opus-5-5": {"inputTokens": 10, "outputTokens": 20, "cacheReadInputTokens": 30,
                                   "cacheCreationInputTokens": 40, "costUSD": 1.0, "webSearchRequests": 0},
              "claude-haiku-5-5": {"inputTokens": 1, "outputTokens": 2, "cacheReadInputTokens": 3,
                                    "cacheCreationInputTokens": 4}}
        self.assertEqual(ul.usage_from_model_usage(mu), u(11, 22, 44, 33))

    def test_bad_events_are_refused(self):
        with self.assertRaises(ul.LedgerError):
            ul.make_event("a", "final")  # no usage
        with self.assertRaises(ul.LedgerError):
            ul.make_event("a", "unknown")  # no reason
        with self.assertRaises(ul.LedgerError):
            ul.make_event("a", "final", usage={"input_tokens": -1})
        with self.assertRaises(ul.LedgerError):
            ul.make_event("a", "final", usage={"input_tokens": 1, "total": 9})
        with self.assertRaises(ul.LedgerError):
            ul.make_event("a", "final", usage=u(1), in_parent_count=True)  # no parent


class BudgetDecision(LedgerCase):
    def test_complete_totals_compare_with_the_budget(self):
        self.led.record("a", "final", usage=u(90))
        self.assertTrue(ul.budget_decision(self.led.totals(), 100)["may_dispatch"])
        self.led.record("b", "final", usage=u(10))
        d = ul.budget_decision(self.led.totals(), 100)
        self.assertFalse(d["may_dispatch"])
        self.assertEqual(d["reason"], "token budget reached")

    def test_unknown_usage_never_claims_budget_remains(self):
        self.led.record("a", "final", usage=u(1))
        self.led.record("b", "started")
        d = ul.budget_decision(self.led.totals(), 10**12)
        self.assertFalse(d["may_dispatch"])
        self.assertIn("reconcile", d["reason"])

    def test_an_explicit_charge_is_the_only_way_to_continue_with_open_items(self):
        self.led.record("a", "final", usage=u(1))
        self.led.record("b", "started")
        self.assertTrue(ul.budget_decision(self.led.totals(), 1000, policy="charge",
                                           charge_per_open_item=500)["may_dispatch"])
        self.assertFalse(ul.budget_decision(self.led.totals(), 400, policy="charge",
                                            charge_per_open_item=500)["may_dispatch"])
        self.assertFalse(ul.budget_decision(self.led.totals(), 1000, policy="charge",
                                            charge_per_open_item=0)["may_dispatch"])


class Sources(unittest.TestCase):
    def test_stream_json_results_and_session_id(self):
        lines = [{"type": "system", "subtype": "init", "session_id": "sid-9"},
                 {"type": "assistant", "message": {"id": "m1"}},
                 {"type": "result", "usage": u(1, 1), "total_cost_usd": 0.1, "result_index": 0,
                  "modelUsage": {"m": {"inputTokens": 5, "outputTokens": 5}}},
                 {"type": "result", "usage": u(2, 2), "total_cost_usd": 0.3, "result_index": 1,
                  "modelUsage": {"m": {"inputTokens": 9, "outputTokens": 9, "cacheReadInputTokens": 100}}}]
        text = "\n".join(json.dumps(x) for x in lines) + '\n{"type": "res'  # a torn last line
        self.assertEqual(us.session_id(text), "sid-9")
        r = us.usage_from_results(us.results(text))
        self.assertTrue(r.complete)
        self.assertEqual(r.scope, "self_and_children")
        self.assertEqual(r.usage, u(9, 9, 0, 100), "the last cumulative modelUsage, not the last segment's usage")
        self.assertEqual(r.cost_usd, 0.3)

    def test_a_result_without_model_usage_is_only_partial(self):
        r = us.usage_from_results(us.results(json.dumps({"type": "result", "usage": u(3, 4), "result": "x"})))
        self.assertFalse(r.complete)
        self.assertEqual(r.usage, u(3, 4))
        self.assertEqual(us.usage_from_results([]).usage, None)

    def test_transcripts_count_each_message_once_and_flag_cut_off_calls(self):
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp)
            sid = "abc"
            main = [{"type": "assistant", "message": {"id": "m1", "usage": u(1, 2, 3, 4), "stop_reason": None}},
                    {"type": "assistant", "message": {"id": "m1", "usage": u(1, 9, 3, 4), "stop_reason": "tool_use"}},
                    {"type": "user", "message": {"content": "x"}},
                    {"type": "assistant", "message": {"id": "m2", "usage": u(1, 1, 0, 50), "stop_reason": "end_turn"}}]
            (proj / f"{sid}.jsonl").write_text("\n".join(json.dumps(x) for x in main) + "\n")
            sub = proj / sid / "subagents"
            sub.mkdir(parents=True)
            (sub / "agent-1.jsonl").write_text(json.dumps(
                {"type": "assistant", "message": {"id": "s1", "usage": u(0, 8, 0, 10), "stop_reason": None}}) + "\n")
            t = us.transcript_usage(proj, sid)
            self.assertEqual(t.usage, u(2, 18, 3, 64))
            self.assertEqual((t.messages, t.interrupted, t.subagent_files), (3, 1, 1))
            self.assertIsNone(us.transcript_usage(proj, "missing"))

    def test_projects_dir_naming(self):
        self.assertEqual(us.projects_dir(Path("/Users/user/Think_Before_Speak"), home=Path("/h")),
                         Path("/h/.claude/projects/-Users-user-Think-Before-Speak"))


class CommandLine(LedgerCase):
    def test_totals_command_exits_1_when_incomplete(self):
        self.led.record("a", "started")
        cp = subprocess.run([sys.executable, "-m", "orchestrator.usage_ledger", "totals", str(self.path)],
                            cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(cp.returncode, 1)
        self.assertFalse(json.loads(cp.stdout)["complete"])


if __name__ == "__main__":
    unittest.main()
