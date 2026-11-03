import json
import tempfile
import unittest
from pathlib import Path

from research.experiments import session_usage as su

REPO = Path(__file__).resolve().parents[1]
RECORD = REPO / "orchestrator/token_ledger/cost_state_audit.json"


def cost_state(cost, **models):
    return {"type": "cost-state", "sessionId": "s", "totalCostUSD": cost,
            "modelUsage": {name: {"inputTokens": u[0], "outputTokens": u[1], "cacheReadInputTokens": u[2],
                                  "cacheCreationInputTokens": u[3], "thinkingTokens": 7, "costUSD": u[4]}
                           for name, u in models.items()}}


def write_jsonl(path: Path, events) -> None:
    path.write_text("".join(json.dumps(e) + "\n" for e in events), encoding="utf-8")


class CostStateTest(unittest.TestCase):
    def test_projects_dir_replaces_non_alphanumerics(self):
        self.assertEqual(su.projects_dir(Path("/Users/user/Think_Before_Speak")).name,
                         "-Users-user-Think-Before-Speak")

    def test_last_cost_state_event_wins_and_other_lines_are_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp) / "t.jsonl"
            write_jsonl(t, [{"type": "user"}, cost_state(1.0, m=(1, 1, 1, 1, 1.0)),
                            {"type": "assistant", "message": {"content": "cost-state"}},
                            cost_state(2.0, m=(2, 2, 2, 2, 2.0))])
            with open(t, "a", encoding="utf-8") as f:
                f.write('{"type": "cost-state", torn line\n')
            self.assertEqual(su.cost_state(t)["totalCostUSD"], 2.0)

    def test_session_audit_counts_every_model_and_finds_the_gap(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp) / "t.jsonl"
            write_jsonl(t, [cost_state(3.5, opus=(1, 10, 100, 20, 3.0), haiku=(2, 5, 50, 10, 0.5))])
            row = {"session": 4, "cycle": 1, "mode": "nl", "cost_usd": 3.5, "num_turns": 3,
                   "usage": {"input_tokens": 1, "output_tokens": 4, "cache_read_input_tokens": 40,
                             "cache_creation_input_tokens": 5}}
            session = {"stdout_tail": 'x\\",\\"result_index\\":2,\\"uuid\\"'}
            e = su.audit_session(row, session, t)
            self.assertEqual(e["ledger_tokens"], 50)
            self.assertEqual(e["cost_state"]["tokens"], 131 + 67)
            self.assertEqual(e["cost_state"]["models"]["haiku"]["thinking_tokens"], 7)
            self.assertEqual(e["missing_from_ledger_tokens"], 198 - 50)
            self.assertTrue(e["cost_matches_ledger"])
            self.assertEqual(e["result_index"], 2)
            self.assertEqual(len(e["cost_state"]["transcript_sha256"]), 64)
            self.assertIsNone(su.audit_session(row, {}, Path(tmp) / "missing.jsonl")["cost_state"])

    def test_messages_are_deduplicated_by_id_and_trailing_sums_found(self):
        def msg(mid, out):
            return {"type": "assistant", "message": {"id": mid, "usage": {
                "input_tokens": 1, "output_tokens": out, "cache_read_input_tokens": 10,
                "cache_creation_input_tokens": 0}}}
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp) / "t.jsonl"
            write_jsonl(t, [msg("a", 1), msg("a", 5), {"type": "user"}, msg("b", 2), msg("c", 3)])
            messages = su.transcript_messages(t)
            self.assertEqual([m["output_tokens"] for m in messages], [5, 2, 3])
            last_two = {"input_tokens": 2, "output_tokens": 5, "cache_read_input_tokens": 20}
            self.assertEqual(su.last_messages_matching(messages, last_two), 2)
            self.assertIsNone(su.last_messages_matching(messages, {"output_tokens": 4}))

    def test_transcripts_are_summed_with_their_subagents(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            usage = {"input_tokens": 1, "output_tokens": 2, "cache_read_input_tokens": 3,
                     "cache_creation_input_tokens": 4}
            write_jsonl(root / "sid.jsonl", [{"type": "assistant", "message": {"id": "m", "usage": usage}},
                                             cost_state(1.0, opus=(1, 2, 3, 4, 0.9), haiku=(0, 1, 1, 0, 0.1))])
            (root / "sid" / "subagents").mkdir(parents=True)
            write_jsonl(root / "sid" / "subagents" / "a.jsonl",
                        [{"type": "assistant", "message": {"id": "s", "usage": {"output_tokens": 1,
                                                                                 "cache_read_input_tokens": 1}}}])
            row = {"session": 1, "cost_usd": 1.0, "usage": usage}
            e = su.audit_session(row, {}, root / "sid.jsonl")
            self.assertEqual((e["transcripts"]["main_tokens"], e["transcripts"]["subagent_tokens"]), (10, 2))
            self.assertEqual(e["transcripts"]["ledger_equals_last_messages"], 1)
            self.assertTrue(e["transcripts_match_cost_state"])
            self.assertEqual(e["missing_from_ledger_tokens"], 2)

    def test_build_and_check_on_a_synthetic_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "sessions").mkdir()
            (root / "projects").mkdir()
            rows = []
            for n, (cost, usage) in enumerate([(1.0, (1, 2, 3, 4)), (2.0, (1, 1, 1, 1))], 1):
                rows.append({"session": n, "cycle": 1, "mode": "tbs", "cost_usd": cost, "num_turns": 1,
                             "usage": dict(zip(su.LEDGER_FIELDS, usage))})
                (root / "sessions" / f"session_{n:04d}.json").write_text(
                    json.dumps({"session_id": f"id{n}", "stdout_tail": '"result_index":0'}), encoding="utf-8")
                write_jsonl(root / "projects" / f"id{n}.jsonl", [cost_state(cost, opus=(1, 2, 3, 4 + n, cost))])
            (root / "ledger.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
            record = su.build(root / "ledger.jsonl", root / "sessions", root / "projects")
            self.assertEqual(su.check(record), [])
            self.assertEqual(record["totals"]["missing_from_ledger_tokens"], (11 - 10) + (12 - 4))
            record["sessions"][1]["cost_matches_ledger"] = False
            record["sessions"][0]["missing_from_ledger_tokens"] = 99
            problems = su.check(record)
            self.assertEqual(len(problems), 3)  # wrong gap, cost mismatch, stale totals


class CommittedRecordTest(unittest.TestCase):
    def setUp(self):
        self.record = json.loads(RECORD.read_text(encoding="utf-8"))

    def test_record_is_consistent(self):
        self.assertEqual(su.check(self.record), [])

    def test_record_agrees_with_the_committed_ledger(self):
        rows = [json.loads(x) for x in (REPO / "orchestrator/token_ledger/ledger.jsonl").read_text().splitlines() if x]
        by_session = {r["session"]: r for r in rows}
        for e in self.record["sessions"]:
            r = by_session[e["session"]]
            self.assertEqual(e["ledger_tokens"], su.ledger_tokens(r["usage"]))
            self.assertAlmostEqual(e["ledger_cost_usd"], r["cost_usd"], places=6)

    def test_cycle1_sessions_1_to_13_are_pinned(self):
        # Later sessions may be appended when the record is rebuilt; sessions 1 to 13 must not change.
        first = [e for e in self.record["sessions"] if e["session"] <= 13]
        t = su.totals(first)
        self.assertEqual((t["sessions"], t["with_cost_state"], t["sessions_cost_matches_ledger"]), (13, 13, 13))
        self.assertEqual(t["ledger_tokens"], 192_379_081)
        self.assertEqual(t["cost_state_tokens"], 234_848_731)
        self.assertEqual(t["missing_from_ledger_tokens"], 42_469_650)
        self.assertEqual(t["sessions_with_more_than_one_result"], [2, 4, 5])
        self.assertEqual((t["subagent_tokens"], t["earlier_segment_tokens"]), (12_310_633, 30_159_017))
        self.assertEqual(t["sessions_transcripts_match_cost_state"], 13)
        exact = [e["session"] for e in first if e["missing_from_ledger_tokens"] == 0]
        self.assertEqual(exact, [1, 9, 10, 11, 12, 13])
        # one result: the ledger row is the whole main transcript; several: only the last segment
        tail = {e["session"]: (e["transcripts"]["ledger_equals_last_messages"], e["transcripts"]["main_messages"])
                for e in first}
        self.assertEqual({s: tail[s] for s in (2, 4, 5)}, {2: (9, 39), 4: (27, 110), 5: (20, 111)})
        self.assertTrue(all(m == n for s, (m, n) in tail.items() if s not in (2, 4, 5)))

    def test_cycle1_sessions_1_to_14_are_pinned(self):
        # Session 15 rebuilt the record with session 14's ledger row; sessions 1 to 14 must not change.
        first = [e for e in self.record["sessions"] if e["session"] <= 14]
        t = su.totals(first)
        self.assertEqual((t["sessions"], t["with_cost_state"], t["sessions_cost_matches_ledger"]), (14, 14, 14))
        self.assertEqual((t["ledger_tokens"], t["cost_state_tokens"]), (210_236_984, 252_706_634))
        self.assertEqual(t["missing_from_ledger_tokens"], 42_469_650)  # session 14 adds nothing
        self.assertAlmostEqual(t["ledger_cost_usd"], 175.624081, places=6)
        self.assertEqual(t["sessions_transcripts_match_cost_state"], 14)
        s14 = next(e for e in first if e["session"] == 14)
        self.assertEqual((s14["result_index"], s14["transcripts"]["subagent_files"]), (0, 0))
        self.assertEqual(s14["transcripts"]["ledger_equals_last_messages"], s14["transcripts"]["main_messages"])

    def test_cycle1_sessions_1_to_15_are_pinned(self):
        # Session 16 rebuilt the record with session 15's ledger row; sessions 1 to 15 must not change.
        first = [e for e in self.record["sessions"] if e["session"] <= 15]
        t = su.totals(first)
        self.assertEqual((t["sessions"], t["with_cost_state"], t["sessions_cost_matches_ledger"]), (15, 15, 15))
        self.assertEqual((t["ledger_tokens"], t["cost_state_tokens"]), (218_376_549, 260_846_199))
        self.assertEqual(t["missing_from_ledger_tokens"], 42_469_650)  # session 15 adds nothing
        self.assertAlmostEqual(t["ledger_cost_usd"], 180.954778, places=6)
        self.assertEqual(t["sessions_transcripts_match_cost_state"], 15)
        s15 = next(e for e in first if e["session"] == 15)
        self.assertEqual((s15["result_index"], s15["transcripts"]["subagent_files"]), (0, 0))
        self.assertEqual((s15["transcripts"]["ledger_equals_last_messages"], s15["transcripts"]["main_messages"]),
                         (62, 62))
        self.assertEqual(s15["cost_state"]["transcript_sha256"],
                         "455b7785a50134a925b3ab2d2d1c76791fe580176e3f3931d6cc273b82b92db3")

    def test_cycle1_sessions_1_to_16_are_pinned(self):
        # Session 17 rebuilt the record with session 16's ledger row; sessions 1 to 16 must not change.
        first = [e for e in self.record["sessions"] if e["session"] <= 16]
        t = su.totals(first)
        self.assertEqual((t["sessions"], t["with_cost_state"], t["sessions_cost_matches_ledger"]), (16, 16, 16))
        self.assertEqual((t["ledger_tokens"], t["cost_state_tokens"]), (231_095_124, 273_564_774))
        self.assertEqual(t["missing_from_ledger_tokens"], 42_469_650)  # session 16 adds nothing
        self.assertAlmostEqual(t["ledger_cost_usd"], 187.607003, places=6)
        self.assertEqual(t["sessions_transcripts_match_cost_state"], 16)
        s16 = next(e for e in first if e["session"] == 16)
        self.assertEqual((s16["result_index"], s16["transcripts"]["subagent_files"]), (0, 0))
        self.assertEqual((s16["transcripts"]["ledger_equals_last_messages"], s16["transcripts"]["main_messages"]),
                         (85, 85))
        self.assertEqual(s16["cost_state"]["transcript_sha256"],
                         "e457b29d771cd15a9e03df0c860a8d44a0efed4c338396459afc023345069f8d")

    def test_cycle1_sessions_1_to_17_are_pinned(self):
        # Session 18 rebuilt the record with session 17's ledger row; sessions 1 to 17 must not change.
        first = [e for e in self.record["sessions"] if e["session"] <= 17]
        t = su.totals(first)
        self.assertEqual((t["sessions"], t["with_cost_state"], t["sessions_cost_matches_ledger"]), (17, 17, 17))
        self.assertEqual((t["ledger_tokens"], t["cost_state_tokens"]), (238_619_005, 281_088_655))
        self.assertEqual(t["missing_from_ledger_tokens"], 42_469_650)  # session 17 adds nothing
        self.assertAlmostEqual(t["ledger_cost_usd"], 192.385251, places=6)
        self.assertEqual(t["sessions_transcripts_match_cost_state"], 17)
        s17 = next(e for e in first if e["session"] == 17)
        self.assertEqual((s17["result_index"], s17["transcripts"]["subagent_files"]), (0, 0))
        self.assertEqual((s17["transcripts"]["ledger_equals_last_messages"], s17["transcripts"]["main_messages"]),
                         (50, 50))
        self.assertEqual(s17["cost_state"]["transcript_sha256"],
                         "b0464e4cefb412a2e2e497e8935e864de7a80c4032d9f790cab21f0ddfc0677f")

    def test_cycle1_sessions_1_to_18_are_pinned(self):
        # Session 19 rebuilt the record with session 18's ledger row; sessions 1 to 18 must not change.
        first = [e for e in self.record["sessions"] if e["session"] <= 18]
        t = su.totals(first)
        self.assertEqual((t["sessions"], t["with_cost_state"], t["sessions_cost_matches_ledger"]), (18, 18, 18))
        self.assertEqual((t["ledger_tokens"], t["cost_state_tokens"]), (247_926_816, 290_396_466))
        self.assertEqual(t["missing_from_ledger_tokens"], 42_469_650)  # session 18 adds nothing
        self.assertAlmostEqual(t["ledger_cost_usd"], 197.107402, places=6)
        self.assertEqual(t["sessions_transcripts_match_cost_state"], 18)
        s18 = next(e for e in first if e["session"] == 18)
        self.assertEqual((s18["result_index"], s18["transcripts"]["subagent_files"]), (0, 0))
        self.assertEqual((s18["transcripts"]["ledger_equals_last_messages"], s18["transcripts"]["main_messages"]),
                         (76, 76))
        self.assertEqual(s18["cost_state"]["transcript_sha256"],
                         "4c78f8e221c0bacc60e703c42013035c19d6e305f5e6d47e02050f980223c4af")

    def test_cycle1_sessions_1_to_19_are_pinned(self):
        # Session 20 rebuilt the record with session 19's ledger row; sessions 1 to 19 must not change.
        first = [e for e in self.record["sessions"] if e["session"] <= 19]
        t = su.totals(first)
        self.assertEqual((t["sessions"], t["with_cost_state"], t["sessions_cost_matches_ledger"]), (19, 19, 19))
        self.assertEqual((t["ledger_tokens"], t["cost_state_tokens"]), (258_618_712, 301_088_362))
        self.assertEqual(t["missing_from_ledger_tokens"], 42_469_650)  # session 19 adds nothing
        self.assertAlmostEqual(t["ledger_cost_usd"], 202.548907, places=6)
        self.assertEqual(t["sessions_transcripts_match_cost_state"], 19)
        s19 = next(e for e in first if e["session"] == 19)
        self.assertEqual((s19["result_index"], s19["transcripts"]["subagent_files"]), (0, 0))
        self.assertEqual((s19["transcripts"]["ledger_equals_last_messages"], s19["transcripts"]["main_messages"]),
                         (83, 83))
        self.assertEqual(s19["cost_state"]["transcript_sha256"],
                         "562e115281c54a804013bd5e03f11e156a39d0cd3de0cc6017073dbf504f9bf0")

    def test_cycle1_sessions_1_to_20_are_pinned(self):
        # Session 21 rebuilt the record with session 20's ledger row; sessions 1 to 20 must not change.
        first = [e for e in self.record["sessions"] if e["session"] <= 20]
        t = su.totals(first)
        self.assertEqual((t["sessions"], t["with_cost_state"], t["sessions_cost_matches_ledger"]), (20, 20, 20))
        self.assertEqual((t["ledger_tokens"], t["cost_state_tokens"]), (265_828_969, 308_298_619))
        self.assertEqual(t["missing_from_ledger_tokens"], 42_469_650)  # session 20 adds nothing
        self.assertAlmostEqual(t["ledger_cost_usd"], 206.761111, places=6)
        self.assertEqual(t["sessions_transcripts_match_cost_state"], 20)
        s20 = next(e for e in first if e["session"] == 20)
        self.assertEqual((s20["result_index"], s20["transcripts"]["subagent_files"]), (0, 0))
        self.assertEqual((s20["transcripts"]["ledger_equals_last_messages"], s20["transcripts"]["main_messages"]),
                         (62, 62))
        self.assertEqual(s20["cost_state"]["transcript_sha256"],
                         "38574bb2666c7a83d810227f8360f557c18aae6eb2757ed00208aa3eb592422d")

    def test_cycle1_sessions_1_to_21_are_pinned(self):
        # Session 22 rebuilt the record with session 21's ledger row; sessions 1 to 21 must not change.
        first = [e for e in self.record["sessions"] if e["session"] <= 21]
        t = su.totals(first)
        self.assertEqual((t["sessions"], t["with_cost_state"], t["sessions_cost_matches_ledger"]), (21, 21, 21))
        self.assertEqual((t["ledger_tokens"], t["cost_state_tokens"]), (270_431_622, 312_901_272))
        self.assertEqual(t["missing_from_ledger_tokens"], 42_469_650)  # session 21 adds nothing
        self.assertAlmostEqual(t["ledger_cost_usd"], 209.778410, places=6)
        self.assertEqual(t["sessions_transcripts_match_cost_state"], 21)
        s21 = next(e for e in first if e["session"] == 21)
        self.assertEqual((s21["result_index"], s21["transcripts"]["subagent_files"]), (0, 0))
        self.assertEqual((s21["transcripts"]["ledger_equals_last_messages"], s21["transcripts"]["main_messages"]),
                         (46, 46))
        self.assertEqual(s21["cost_state"]["transcript_sha256"],
                         "799c608092eff4620c8085713300087c2ce210e9b14403ba04dba3c6ed7008d8")

    def test_cycle1_sessions_1_to_22_are_pinned(self):
        # Session 23 rebuilt the record with session 22's ledger row; sessions 1 to 22 must not change.
        first = [e for e in self.record["sessions"] if e["session"] <= 22]
        t = su.totals(first)
        self.assertEqual((t["sessions"], t["with_cost_state"], t["sessions_cost_matches_ledger"]), (22, 22, 22))
        self.assertEqual((t["ledger_tokens"], t["cost_state_tokens"]), (273_301_451, 315_771_101))
        self.assertEqual(t["missing_from_ledger_tokens"], 42_469_650)  # session 22 adds nothing
        self.assertAlmostEqual(t["ledger_cost_usd"], 212.042244, places=6)
        self.assertEqual(t["sessions_transcripts_match_cost_state"], 22)
        s22 = next(e for e in first if e["session"] == 22)
        self.assertEqual((s22["result_index"], s22["transcripts"]["subagent_files"]), (0, 0))
        self.assertEqual((s22["transcripts"]["ledger_equals_last_messages"], s22["transcripts"]["main_messages"]),
                         (38, 38))
        self.assertEqual(s22["cost_state"]["transcript_sha256"],
                         "0bc9eae954fcb47f49191465dd51192d6e11eabb4a485ae101f76a5138f9b690")

    def test_cycle1_sessions_1_to_23_are_pinned(self):
        # Session 24 rebuilt the record with session 23's ledger row; sessions 1 to 23 must not change.
        first = [e for e in self.record["sessions"] if e["session"] <= 23]
        t = su.totals(first)
        self.assertEqual((t["sessions"], t["with_cost_state"], t["sessions_cost_matches_ledger"]), (23, 23, 23))
        self.assertEqual((t["ledger_tokens"], t["cost_state_tokens"]), (275_455_288, 317_924_938))
        self.assertEqual(t["missing_from_ledger_tokens"], 42_469_650)  # session 23 adds nothing
        self.assertAlmostEqual(t["ledger_cost_usd"], 214.090534, places=6)
        self.assertEqual(t["sessions_transcripts_match_cost_state"], 23)
        s23 = next(e for e in first if e["session"] == 23)
        self.assertEqual((s23["result_index"], s23["transcripts"]["subagent_files"]), (0, 0))
        self.assertEqual((s23["transcripts"]["ledger_equals_last_messages"], s23["transcripts"]["main_messages"]),
                         (30, 30))
        self.assertEqual(s23["cost_state"]["transcript_sha256"],
                         "36dcf25b25dc13584e0581dd9646b19ed29f7b84c9602114e589799cf5cf7f45")


if __name__ == "__main__":
    unittest.main()
