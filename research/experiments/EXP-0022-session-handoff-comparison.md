# EXP-0022: Cycle 1 self-improvement comparison of runner sessions by the handoff mode they received (observational)

- Date: 2026-11-03, runner session 12 of Cycle 1, in the testing-and-verification phase that runs into
  self-improvement.
- Why: directive v3.0 rule 5 asks every cycle to compare natural-language handoffs with TBS
  handoffs on accuracy, semantic fidelity, tokens, time, clarification overhead, recovery cost and
  verified throughput. The runner alternates the mode each session *receives*: sessions 1, 3, 5, 7,
  9 and 11 got the TBS packet rendered as markdown, and sessions 2, 4, 6, 8 and 10 got the prose note.
  Every sender was asked to write both forms of the same handoff.
- **Status of the evidence: observational.**
  - Tasks differ from session to session.
  - Assignment is by alternation, not at random.
  - n = 11, from one run.
  - Sessions 1 and 2 ran before the owner's commit `f672b33` ("Run research agent on Opus 5.5 with
    max effort", which added `--model claude-opus-5-5 --effort max` to the agent command). Sessions
    3 to 11 ran after it.

  No causal claim is possible, and no process change can follow from this experiment alone.
- Code: `research/experiments/exp_0022.py`, tested in `tests/test_exp_0022.py`.

## Pre-registration (written 2026-11-03T14:56Z, before any EXP-0022 metric was computed)

**Seen before this registration.** The raw ledger rows (tokens, seconds, dollars, turns), the
runner's session list, each session record's `prompt_chars`, the "Handoff received" bullets in
`reports/CYCLE_01.md`, and the experiment files' "written HH:MMZ" lines. Not yet computed: every
derived metric below, every per-mode summary, and every pair comparison.

**Units.** Runner sessions 1 to 11 of run `run-976d7098` (Cycle 1). A session's mode is its ledger
`mode`. Three things must agree, or the session is reported as inconsistent:
- the run state's session `mode`;
- the `(mode: X)` line of the prompt in the session's transcript;
- the ledger `mode`.

**Sources.**
- Committed: `orchestrator/token_ledger/ledger.jsonl` and git history. A session's commit is the one
  whose message carries `TBS runner: cycle 1, session N, handoff=M`.
- Git-ignored: `orchestrator/state/run_state.json` and `orchestrator/state/sessions/session_000N.json`
  and `_gates.json`.
- Local only: the session's Claude Code transcript (main thread only, no subagents), found through
  the record's `session_id`.

Only derived numbers and sha256 hashes of the sources are committed, never transcript text.

**Metrics, per session.**
- A. Cost, from the ledger:
  - A1, total tokens (all four types);
  - A2, output tokens;
  - A3, dollars;
  - A4, seconds;
  - A5, turns.
- B. Outcome:
  - B1, all gates passed;
  - B2, runner `integrated == committed`;
  - B3, tests added: the gate's `unit_tests.ran` minus the previous session's (session 0 = 52, the
    bootstrap count);
  - B4, new `research/experiments/EXP-*.md` files in the session's commit;
  - B5, lines inserted plus deleted in that commit, ledger excluded.
- C. Handoff received, from the transcript's first prompt (the text between the
  `Handoff from the previous session (mode: X):` line and `Rules for this session:`):
  - C1, characters;
  - C2, words;
  - C3, the matched-sender size ratio, defined after this list.
- D. Orientation cost, from the main-thread transcript. The "first artifact edit" is the first
  `Write` or `Edit` tool call on a repository file outside `orchestrator/state/`.
  - D1, seconds from the runner's `started_at` to the first artifact edit;
  - D2, seconds from `started_at` to the first `Write` or `Edit` of a
    `research/experiments/EXP-NNNN*.md` file (the pre-registration proxy), cross-checked against
    that file's recorded "written HH:MMZ" time where one exists;
  - D3, tool calls before the first artifact edit;
  - D4, distinct repository files opened with `Read` before it;
  - D5, tokens processed before it (all four types, each API message counted once by its id);
  - D6, D1 as a share of the session's seconds.
- E. Assessment: the "Handoff received" bullets for sessions 8 to 11 (the only ones recorded),
  quoted and not scored. They give the accuracy verdict, the errors found and what the handoff could
  not say.

**C3, the matched-sender size ratio.** One sender, the same content, both forms: rendered TBS
characters divided by prose characters.
- A sender whose next session received tbs: the rendered packet comes from the receiver's prompt,
  and the undelivered prose note is rebuilt from the sender's transcript. Its last `Write` of
  `orchestrator/state/handoff.md` is taken, with any later `Edit`s applied. If any step fails, the
  pair is unavailable.
- Session 11: both files are on disk. `handoff.json` is rendered with `render_markdown`.

**Comparisons.**
- Per mode, the median and mean of every numeric metric.
- Adjacent pairs, two pairings:
  - P1: (1,2), (3,4), (5,6), (7,8), (9,10);
  - P2: (2,3), (4,5), (6,7), (8,9), (10,11).

  For each, count the pairs where the tbs-received session is lower, higher or tied.

**Rule (flag only; nothing is adopted).** A metric is *flagged* as a candidate for a controlled test
in a later cycle only if both of these hold:
- the tbs-received session is on the same side in all 10 pairs, P1 and P2 together;
- the per-mode medians differ by at least 20% of the nl median.

A tie breaks the "same side" condition.

**What a result means.**
- Under every outcome, **no process change is adopted** from EXP-0022 (directive rule 5).
- A flag only names where a randomised comparison would be worth its cost.
- No flag means the alternating log shows no difference larger than its session-to-session noise.

**Reported, not decisive:**
- each mode's share of Cycle 1 tokens and dollars;
- the handoff's share of a session's input, estimated as C1 / 4 characters per token times the
  session's turns;
- whether any TBS handoff was rejected (`handoff_invalid` events);
- whether any prose handoff was cut at the runner's 12,000-character limit;
- any TBS handoff that was stale (the receiver's packet does not come from the previous session).

## Runs

- Command: `python3 -m research.experiments.exp_0022 --out research/experiments/EXP-0022/results.json`.
  - The committed file comes from the last run, at 15:06:02Z (the file's mtime). No model calls; a
    few seconds per run.
  - It read the ledger (sha256 `6cd9585c...`), HEAD `c4d83cb`, the run state, 11 session records
    with their gate records, and 11 main-thread transcripts. All hashes are in `results.json`.
- Two code changes came after the first run (about 15:00Z). Neither changed any metric:
  - the script now records *why* a prose note cannot be rebuilt; the printed summary table was
    identical on the rerun (15:01:13Z);
  - `--cycle` and `--sessions` make it rerunnable on later cycles. Pairs come from `pairings()`,
    and a test checks that it gives the registered P1 and P2 for sessions 1 to 11. A rerun to a
    scratch file matched the 15:01Z results in every key; the only additions were `cycle` and
    `sessions`.
- Every run came before this session wrote its own handoffs, so session 11's `handoff.md` and
  `handoff.json` were still on disk. A later rerun drops session 11's matched pair, because the
  mtime check excludes it.
- Tests: 13 new tests in `tests/test_exp_0022.py`, on synthetic transcripts and git logs, built
  from the real prompt template.

## Results

**Validity checks: all pass.**
- Mode agrees across the ledger, the run state and the prompt in 11 of 11 sessions.
- Each record's `prompt_chars` equals the length of the prompt in its transcript in 11 of 11.
- There were 0 `handoff_invalid` events.
- No TBS handoff was stale: every sender of a tbs-received session rebuilt `handoff.json`.
- No prose handoff was cut at the 12,000-character limit; the largest delivered was 8,573.
- The prose-note rebuild reproduced the delivered note exactly in 4 of 4 cases it could rebuild
  (senders 1, 5, 7 and 9). Sender 3's note was not rebuilt, because a shell command named the file.
- D2 agrees with the experiment files' "written HH:MMZ" lines to within −0.89 to +1.03 minutes, in
  the 9 sessions that have such a line.

**Registered rule: no metric is flagged.** On no metric is the tbs-received session on the same side
in all 10 adjacent pairs.

| Metric | tbs median (mean) | nl median (mean) | P1 tbs lower/higher/tied | P2 tbs lower/higher/tied | Flagged |
|---|---|---|---|---|---|
| A1_total_tokens | 16,042,416 (15,383,064) | 12,163,008 (14,129,829) | 2/3/0 | 3/2/0 | no |
| A2_output_tokens | 139,050 (121,367) | 122,522 (108,754) | 2/3/0 | 3/2/0 | no |
| A3_cost_usd | 13.3 (14.2) | 14 (13.2) | 2/3/0 | 2/3/0 | no |
| A4_seconds | 2,367 (2,644) | 2,252 (2,477) | 2/3/0 | 2/3/0 | no |
| A5_turns | 136 (122) | 106 (106) | 2/3/0 | 2/2/1 | no |
| B1_gates_passed | 1 (1) | 1 (1) | 0/0/5 | 0/0/5 | no |
| B2_committed | 1 (1) | 1 (1) | 0/0/5 | 0/0/5 | no |
| B3_tests_added | 19.5 (21.7) | 20 (18) | 1/4/0 | 2/3/0 | no |
| B4_exp_records_added | 2 (1.83) | 2 (1.6) | 1/2/2 | 1/3/1 | no |
| B5_lines_changed | 7,724 (11,251) | 12,603 (12,443) | 3/2/0 | 4/1/0 | no |
| C1_handoff_chars | 7,339 (6,074) | 7,157 (6,401) | 2/3/0 | 2/3/0 | no |
| C2_handoff_words | 1,044 (863) | 1,050 (959) | 4/1/0 | 2/3/0 | no |
| D1_s_to_first_edit | 221 (213) | 221 (213) | 3/2/0 | 2/3/0 | no |
| D2_s_to_first_exp_record | 362 (461) | 648 (662) | 4/1/0 | 3/2/0 | no |
| D3_tool_calls_before_edit | 18 (17.2) | 18 (15.2) | 2/2/1 | 2/2/1 | no |
| D4_files_read_before_edit | 8.5 (8) | 7 (5.8) | 1/3/1 | 2/3/0 | no |
| D5_tokens_before_edit | 603,980 (651,072) | 725,769 (638,223) | 3/2/0 | 2/3/0 | no |
| D6_share_before_edit | 0.0998 (0.105) | 0.0683 (0.09) | 2/3/0 | 3/2/0 | no |

Per session, from `results.json`:

| Session | Mode | Total tokens (M) | $ | Minutes | Turns | Tests added | Handoff chars | To first edit (s) | To first EXP record (s) | Tokens before first edit (k) |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | tbs | 3.10 | 2.18 | 16.4 | 50 | 14 | 2,030 | 183 | 860 | 402 |
| 2 | nl | 0.96 | 4.44 | 24.7 | 15 | 8 | 2,095 | 97 | 1371 | 295 |
| 3 | tbs | 26.56 | 19.17 | 47.2 | 188 | 28 | 2,686 | 236 | 611 | 585 |
| 4 | nl | 7.00 | 14.01 | 35.8 | 34 | 25 | 7,157 | 268 | 701 | 861 |
| 5 | tbs | 4.97 | 18.00 | 68.5 | 31 | 16 | 6,642 | 220 | 316 | 530 |
| 6 | nl | 12.16 | 17.44 | 54.4 | 106 | 21 | 6,362 | 159 | 215 | 371 |
| 7 | tbs | 25.59 | 29.69 | 72.7 | 189 | 38 | 8,370 | 168 | 257 | 623 |
| 8 | nl | 18.14 | 17.08 | 53.9 | 164 | 16 | 7,819 | 221 | 376 | 726 |
| 9 | tbs | 17.62 | 8.65 | 27.9 | 164 | 23 | 8,678 | 251 | 408 | 915 |
| 10 | nl | 32.39 | 13.08 | 37.5 | 212 | 20 | 8,573 | 321 | 648 | 938 |
| 11 | tbs | 14.47 | 7.21 | 31.7 | 109 | 11 | 8,036 | 221 | 312 | 852 |

**Descriptive reading.**
- **Orientation is small and the same in both modes.**
  - The first artifact edit came at a median 221 s in both modes (SD 60 s), 7 to 10% of a
    session.
  - Before it: about 18 tool calls, 7 to 9 files read, and a median 5.2% of the session's tokens.
- **Time to the first experiment record** (the pre-registration proxy) has the widest gap: tbs
  median 6.0 minutes, nl 10.8. It is on the same side in only 7 of 10 pairs. Sessions 1 to 4 drive
  it: they took 10 to 23 minutes, because each built new tooling before its first registration. For
  sessions 5 to 11 the times are:
  - tbs: 5.3, 4.3, 6.8 and 5.2 minutes (median 5.2);
  - nl: 3.6, 6.3 and 10.8 minutes (median 6.3).
- **Cost.** No consistent direction: on every cost metric (A1 to A5), the tbs-received session is
  lower in 4 or 5 of the 10 pairs. tbs-received sessions were 6 of 11 (55%), and took 57% of Cycle
  1's tokens and 56% of its dollars.
- **Outcome.** 11 of 11 sessions passed every gate and were committed. Median tests added were 19.5
  (tbs) and 20 (nl).
- **Handoff size.** Received handoffs grew in both modes, from 2,000 to 2,700 characters (sessions
  1 to 3) to 6,300 to 8,700 (sessions 4 to 11).
- **Matched sender** (the same content in both forms): the rendered TBS packet is 0.98, 1.07, 1.06
  and 1.15 times the prose note (senders 2, 8, 10 and 11; median 1.07). Senders 4 and 6 are
  unavailable because a shell command named the note. The ratio is far below EXP-0008's 1.75x
  against a plain prose digest, because the runner's prose notes are themselves structured markdown.
- **The handoff's share of session input**, estimated at 4 characters per token times turns, is
  0.5% to 2.0%. At a 7% size difference, form costs about 0.1% of a session's tokens.

**E: assessments (sessions 8 to 11, the only ones recorded).** All four rated their handoff
"accurate and directly actionable", 2 in nl mode and 2 in tbs. The gaps they named are content gaps,
which the sender wrote into both forms:
- session 8 (nl): a pointer to an author brief that was never stored. It was recovered from a
  transcript in about 2 minutes, and briefs are now stored.
- session 9 (tbs): a success criterion framed on input tokens only.
- session 10 (nl): a code defect the sender could not have known (the hyphen normaliser).
- session 11 (tbs): a result not yet known.

None is a form effect.

**Power** (exploratory, normal approximation, from the SD of the first-record time in sessions 5
to 11, 142 s):
- detecting a 2-minute difference at 80% power needs about 22 sessions per mode;
- a 1-minute difference needs about 88 per mode.

Four cycles at Cycle 1's pace give roughly 25 to 30 per mode.

## Conclusion

- In Cycle 1 the received handoff form shows no difference in orientation, cost or verified
  throughput larger than the variation between sessions. Nothing is flagged, and **no process change
  is adopted.**
- This agrees with the controlled line, EXP-0003 to EXP-0021: form has no effect beyond length.
- The alternating log is still worth keeping as a cheap **integrity monitor**. It checks for
  invalid, stale or truncated handoffs and for mode mismatches, and in Cycle 1 it found none. A rerun
  costs seconds and no model calls.
- Suggested for Cycles 2 to 4:
  - rerun this instrument on each cycle's sessions;
  - spend no more sessions on comparing the form of runner handoffs.
- Owner option: if the log should ever support a causal claim, the runner could assign modes by a
  seeded coin flip instead of alternation. The power estimate above says it would resolve only
  differences of about 2 minutes or more.
- Not concluded: anything about TBS features (references, closure, packages) that a runner handoff
  does not use. Cycle 2's cross-context tests address those.
