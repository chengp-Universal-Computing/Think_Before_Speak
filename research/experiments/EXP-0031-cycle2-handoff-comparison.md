# EXP-0031: Cycle 2 self-improvement comparison of runner sessions by handoff mode, and the standing-package measure (observational)

- Date: 2026-11-04, runner session 36 (Cycle 2). Registered in testing_verification; run from
  self_improvement, which starts at 03:30:10Z.
- Why:
  - Directive v3.0 rule 5 asks every cycle to compare natural-language handoffs with TBS handoffs.
  - ADR-0004 §6 asks for two things:
    - a rerun of EXP-0022's instrument on Cycle 2's sessions, as a new record;
    - a deterministic measure of the standing-package candidate.
- **Status of the evidence: observational**, with every EXP-0022 caveat:
  - tasks differ from session to session;
  - modes are assigned by alternation, not at random;
  - n = 11 sessions, from one run.

  No causal claim is possible, and no process change follows from this record alone.
- Code:
  - `research/experiments/exp_0022.py`, unchanged (sha256 `63795a0f…`, last changed in `b449e54`);
  - `research/experiments/exp_0031_standing.py` for the standing measure (new, tested in
    `tests/test_exp_0031_standing.py`).

## Pre-registration (written 2026-11-04T03:00Z, before any EXP-0031 metric was computed)

**Seen before this registration**, in this session (02:54Z to 03:00Z):
- The run state's modes, and its start and end times for sessions 32 to 35.
- The ledger's `(cycle, session)` pairs and field names. No usage values were printed.
- A validity probe (`orchestrator/state/s36_probe.py`, git-ignored) over sessions 24 to 35. It
  printed, per session:
  - whether the transcript was found, its row count, and its sidechain rows (0 in every session);
  - **the delivered handoff's characters (C1)**: 4,904, 5,000, 8,247, 8,839, 12,447, 4,952,
    11,735, 9,315, 17,391, 11,143 and 11,331 for sessions 25 to 35;
  - whether `prompt_chars` matches the transcript;
  - the stale heuristic `wrote_tbs_handoff` and the prose-note rebuild status;
  - the shapes of handoff-building commands.
- Session reports in `reports/CYCLE_02.md`, which give some sessions' subagent tokens and times in
  prose.

**Not yet computed:**
- every other metric (A1 to A5, B1 to B5, C2, C3, D1 to D6);
- every per-mode summary and every pair comparison;
- the standing measure.

**Units.** Every Cycle 2 ledger session at run time: sessions 25 to 35 of run `run-976d7098`
(`cycle_sessions(REPO, 2)`). Session 36, this one, has no ledger row until it ends, so it is
excluded. Modes received:
- tbs: sessions 25, 27, 29, 31, 33 and 35;
- nl: sessions 26, 28, 30, 32 and 34.

**Primary analysis: EXP-0022's registered instrument, unchanged.**
- Command: `python3 -m research.experiments.exp_0022 --cycle 2 --out research/experiments/EXP-0031/results.json`.
  It runs before this session writes its own handoffs, so session 35's `handoff.md` and
  `handoff.json` are still on disk for C3.
- Metrics and sources are exactly EXP-0022's: A1 to A5, B1 to B5, C1 to C3 and D1 to D6. B3 for
  session 25 is measured from session 24's gate count.
- Pairs come from `pairings()`:
  - P1: (25,26), (27,28), (29,30), (31,32), (33,34);
  - P2: (26,27), (28,29), (30,31), (32,33), (34,35).
- **Rule (flag only; nothing is adopted).** A metric is flagged only if two things hold:
  - the tbs-received session is on the same side in all 10 pairs (a tie breaks this);
  - the per-mode medians differ by at least 20% of the nl median.

  A flag names a candidate for a randomised test in a later cycle, nothing more.

**Validity checks**, as in EXP-0022:
- mode agreement;
- `prompt_chars`;
- `handoff_invalid` events;
- prose cut at 12,000 characters;
- stale TBS handoffs;
- the exactness of the prose-note rebuild;
- D2 against the "written HH:MMZ" lines.

**Known instrument limits, and how each is handled.** All are fixed here, before the run, and the
instrument's code is not changed.
1. **The stale check misses helpers named `sNN_handoff.py`.** The heuristic counts a sender as
   having rebuilt `handoff.json` only if one of two things happened:
   - a shell command names `handoff.json` together with `compose` or `build_handoff`;
   - a `Write` targets `handoff.json`.

   Sessions 25 and 28 rebuilt it with `python3 orchestrator/state/s25_handoff.py` and
   `s28_handoff.py`, which compose `handoff.json` through the CLI. So session 29, whose sender is
   28, is expected to be listed as a suspect.

   Resolution rule: a suspect is cleared if two conditions hold, and confirmed stale otherwise:
   - the receiver's delivered handoff begins with `# TBS Packet: <intent>`;
   - `<intent>` equals the intent the sender passed to `compose` (in its helper or its command).

   At 03:03Z, before any run, this rule's wording was corrected. The draft said `# <intent>`, but
   `render_markdown` writes the title line as `# TBS Packet: <intent>` (`tbs/composer.py` line 108).
   The check is `research/experiments/exp_0031_stale_check.py`. It runs on every tbs-received
   session as well as the suspects, so the sessions the heuristic already clears serve as a control
   for the check itself.
2. **`handoff_invalid_events` counts the whole run state, not one cycle.** It is reported as is.
3. **The ledger understates cost** for sessions that used subagents (A1 to A3). It records each
   session's own usage, and the subagent tokens that `reports/CYCLE_02.md` lists are missing from
   it.
   - The rule uses the ledger, as registered.
   - The subagent totals the reports give are listed descriptively, never used by the rule.
4. **The runner cuts prose handoffs at 12,000 characters and never cuts the TBS rendering**
   (`orchestrator/runner.py` lines 343 to 346). C1 and C2 measure what was delivered, and the
   asymmetry is reported with them.

**Secondary analysis: the standing-package measure (ADR-0004 §6).** The candidate is that TBS
handoffs repeat standing concepts every session, and that a committed standing package would carry
only the deltas and stop the rules drifting.
- **Command:** `python3 -m research.experiments.exp_0031_standing --cycle 2 --out research/experiments/EXP-0031/standing.json`.
  It is deterministic and writes derived numbers and sha256 hashes only, never handoff text.
- **Units.** Consecutive delivered handoffs of the same mode:
  - tbs: (25,27), (27,29), (29,31), (31,33), (33,35);
  - nl: (26,28), (28,30), (30,32), (32,34).

  The earlier handoff of a pair is the previous one the runner delivered in that form.
- **Line measure** (both modes). Lines are stripped, internal whitespace is collapsed, and blank
  lines are dropped. Each line of the later handoff is classed in this order:
  - *verbatim*: the same line occurs in the earlier handoff;
  - *near*, the drift indicator: the line has at least 40 characters, and some earlier line of at
    least 40 characters has a `difflib.SequenceMatcher` ratio of 0.8 or more (`autojunk=False`);
  - *new*: everything else.

  Each class is reported as a share of the later handoff's line characters.
- **Section measure** (both modes; the TBS concept level is the one the candidate targets).
  - A section is a markdown heading line plus the lines up to the next heading.
  - Its key is the first backticked token in the heading (the concept id in a rendered packet), or
    else the heading text.
  - Each section of the later handoff is classed by the earlier handoff's section with the same
    key:
    - *unchanged*: the normalized text is identical;
    - *changed*: the key exists, but the text differs;
    - *new*: no section has that key.

  The share of section characters in each class is reported.
- **Reading, fixed now:**
  - The verbatim and unchanged shares bound what a pinned standing package could take out of the
    handoff text.
  - The near and changed shares count text that moved between sessions. Whether that movement is
    harmful drift or legitimate change is not decided by these numbers.
  - Token context: carried share × the handoff's share of session input (EXP-0022 extras) bounds
    the receiver-side token saving if the runner did *not* inline the package. If the runner
    inlined it, which ADR-0004 §6 says it would need to, the receiver reads the same text and the
    saving is on the sender's side.
  - No threshold adopts anything. Any adoption needs a runner change, which is an owner decision.

## Runs

### Before the registered run (testing_verification, 03:00Z to 03:30Z)

None of these steps computes a Cycle 2 metric.

1. **The instrument still reproduces EXP-0022** (03:01Z).
   - Command: `python3 -m research.experiments.exp_0022 --out <scratch file>`, the registered
     Cycle 1 defaults, on today's tree.
   - Its `analysis` and all 11 `rows` equal the committed `research/experiments/EXP-0022/results.json`
     key for key. Six keys differ, all expected:
     - session 11's matched-sender pair is gone, because its handoff files were overwritten long
       ago and the mtime check now excludes them (EXP-0022's record predicted this). The C3 median
       therefore moves from 1.068 to 1.062;
     - the sources `head`, `ledger` and `run_state` hashes changed.
   - Every Cycle 1 transcript and session record hashed the same as before.
2. **The first tests are not vacuous** (superseded by step 6). `python3 -m research.experiments.exp_0031_mutations`
   (03:02Z, first version) makes 11 one-place mutations of `exp_0031_standing.py`, covering:
   - the near ratio and the near minimum length;
   - fence handling and section keys;
   - the class rules and the section flush;
   - the mode source and pair availability;
   - pair building and line normalization.

   The 11 tests pass on the original module and kill all 11 mutants.
3. **The stale check, applied to every tbs-received session** (03:03Z).
   - Command: `python3 -m research.experiments.exp_0031_stale_check --cycle 2`, which has 4 tests
     on synthetic runs: a helper sender, a compose sender and a stale receiver.
   - All 6 tbs-received sessions (25, 27, 29, 31, 33 and 35) are fresh:
     - each delivered packet's title intent equals an intent its sender passed to `compose`;
     - the 5 sessions the heuristic already clears agree with the check;
     - session 29 is fresh too: its sender's helper `s28_handoff.py` ran 5 times and composed it.
   - So the expected suspect, session 29, is cleared by the registered rule. Its result is saved
     with the run (below).
4. **A dry run of the standing measure on Cycle 1** (03:06Z, exploratory, not registered).
   - Command: `python3 -m research.experiments.exp_0031_standing --cycle 1 --sessions 1-11`, to a
     scratch file. Its purpose was to test the tool on real handoffs before the registered run.
   - It parsed every handoff, and the concept ids came out as section keys.
   - Its numbers are in "Results" as a Cycle 1 comparison, labelled exploratory.
5. **The full suite:** `python3 -m unittest discover -s tests -t .` ran 631 tests, OK, with 1
   skipped (03:05Z). That is 616 before this session, plus 11 standing tests and 4 stale-check tests.
   `python3 -m gates check` passed all 5 gates at 03:06:04Z, with F1 0.9388.
6. **An independent code review** (03:07Z to 03:21Z). One subagent was given the two scripts,
   their tests and this registration, but not this session's conclusions; it used 149,590 tokens,
   which the ledger misses. It was told not to run anything on real data, and it did not.

   It found four defects that could change a registered number, and weak tests: 18 of 20 extra
   standing mutants survived. Every change below was made before any Cycle 2 standing metric
   existed.

   **Changes to `exp_0031_standing.py`:**
   - **The preamble.** Text before the first heading had become a `(preamble)` section, but the
     registered definition ("a heading line plus the lines up to the next heading") has no such
     section. It now belongs to no section. Its characters are reported as `outside_chars`.
   - **Fences and headings now follow CommonMark.** The first version had three problems:
     - it read an inline span such as `` ```python3 -m gates check``` passes. `` as a fence opener,
       which hid every later heading;
     - it ignored `~~~` fences;
     - it accepted a heading at any indentation.

     Now a backtick fence's info string may not contain a backtick, and a fence closes only on the
     same character with at least the same length. A heading has at most 3 spaces of indentation,
     1 to 6 `#`, and then a space, a tab or the end of the line.
   - **"Heading text"** is now read as the text without the `#` marks or a closing `#` sequence.
     The first version kept the marks, so a level change counted as a new section, not a changed
     one.
   - `table()` no longer fails when a later handoff has no non-blank line.
   - The output records the code's own hash.

   **Unchanged:**
   - the line measure;
   - the parameters;
   - the first-backticked-token key rule. Its edge case, a backtick in a concept name, is counted
     per handoff (`later_multi_ticked_headings`) rather than changed;
   - the ratio's argument order, `SequenceMatcher(None, earlier_line, later_line, autojunk=False)`.
     That order was already in the first version's docstring, and the registration now states it.

   **Changes to `exp_0031_stale_check.py`:**
   - every `literal_eval` error is caught;
   - the output records sources: HEAD, the code's hash, the ledger, every session record and
     transcript involved, and each helper's hash.
   - The verdict logic is unchanged.

   **The stale check's remaining limits**, from the review, are recorded rather than fixed. They
   all make a fresh packet look stale, never the reverse:
   - an intent after a line continuation or after an option (`compose --json "…"`);
   - an intent inside Python code (`Composer(...).compose("…")`) or in a shell variable;
   - a helper started by an absolute path or by `cd … &&`;
   - a non-literal `INTENT`;
   - a helper edited after it ran.

   The one false-fresh path the review names, `echo python3 orchestrator/state/x.py`, does not
   apply to session 29: its sender ran `s28_handoff.py` 5 times, as commands. So the six "fresh"
   verdicts stand.

   **Tests:**
   - The standing tests went from 11 to 24, and the stale-check tests from 4 to 7. Together they
     pin each rule a surviving mutant broke, for example:
     - the 0.8 boundary (a pair at exactly 0.8);
     - both 40-character limits at 39 and 40;
     - autojunk, with a 301-character pair whose first characters differ (difflib extends a match
       from position 0 even over "popular" characters, so the first test pair could not catch
       it);
     - the argument order, with a pair at 0.813 one way and 0.791 the other;
     - the fence and heading rules, duplicate keys, the title on the first line, and nested or
       non-string `INTENT`.
   - `python3 -m research.experiments.exp_0031_mutations` now runs 36 standing and 10 stale-check
     mutants, which include the reviewer's 20 and 9 adapted to the revised code. It kills all 46
     (03:28Z), and none of them by a load error. One of the reviewer's mutants was first written
     with a broken regex; its string was corrected so that it is killed by a test.

### The registered run (self_improvement, 03:30:25Z to 03:30:29Z)

```
python3 -m research.experiments.exp_0022 --cycle 2 --out research/experiments/EXP-0031/results.json
python3 -m research.experiments.exp_0031_stale_check --cycle 2 --out research/experiments/EXP-0031/stale_check.json
python3 -m research.experiments.exp_0031_standing --cycle 2 --out research/experiments/EXP-0031/standing.json
```

- The run read sessions 25 to 35 at HEAD `eb89356`, ledger sha256 `ff06a50f…`. Every source hash is
  in the JSON files.
- It ran before this session wrote its handoffs, so session 35's matched pair came from both files
  on disk.
- No model calls; a few seconds in all.

### Final checks

- On the final code (03:34Z), `python3 -m unittest discover -s tests -t .` ran 647 tests, OK, with
  1 skipped.
- `python3 -m gates check` passed all 5 gates at 03:36:20Z, with F1 0.9388. On the final tree, the
  647 tests passed again at 03:38:22Z, and all 5 gates passed at 03:39:30Z.

### After the run: a ledger coverage check (descriptive, not registered)

The rows looked wrong. Sessions 29, 32, 33 and 35 have 1 or 2 turns and 0.3M to 0.8M tokens, yet
normal dollars and durations. In each of them, the transcript's tokens *before the first edit*
(D5) exceed the ledger's total for the whole session. So a direct check was added:
`python3 -m research.experiments.exp_0031_ledger_check --cycle 2 --out research/experiments/EXP-0031/ledger_check.json`
(03:31Z).

- It compares each ledger row with the session's main-thread transcript, counting each API message
  once, the same counting as D5.
- It also counts the session's re-invocations, the user rows that carry a background-task
  notification.
- Run on Cycle 1's sessions 1 to 11 and 12 to 24 as well, to scratch files.

## Results

**Validity checks.**

| Check | Result |
|---|---|
| Mode agreement (ledger, run state, prompt) | 11 of 11 |
| `prompt_chars` equals the transcript's prompt | 11 of 11 |
| `handoff_invalid` events (whole run state) | 0 |
| Prose cut at 12,000 characters | none; the largest prose delivered was 11,143. TBS renderings, which the runner never cuts, reached 17,391 |
| Stale TBS handoffs | The heuristic lists session 29. The registered rule clears it: all 6 tbs-received packets are fresh (`stale_check.json`) |
| Prose-note rebuild, where delivered | exact in 2 of 2 rebuildable (senders 25 and 27). Senders 29 and 33: a shell command names the file; sender 31: an Edit does not apply |
| D2 against "written HH:MMZ" lines | not checkable: no Cycle 2 experiment record has such a line. Session 25 wrote no record, so D2 has n = 10 |
| **Ledger coverage (new)** | **fails for 5 of 11 sessions**, below |

**The ledger keeps only the last segment of a re-invoked session.**

| Session | Mode | Re-invocations | Ledger tokens (M) | Transcript tokens (M) | Ledger share | Ledger turns | API messages |
|---|---|---|---|---|---|---|---|
| 29 | tbs | 2 | 0.32 | 27.98 | 0.011 | 1 | 121 |
| 32 | nl | 4 | 0.42 | 52.54 | 0.008 | 1 | 189 |
| 33 | tbs | 7 | 0.81 | 41.72 | 0.019 | 2 | 158 |
| 34 | nl | 7 | 2.50 | 34.18 | 0.073 | 10 | 170 |
| 35 | tbs | 9 | 0.34 | 32.78 | 0.010 | 1 | 155 |

- **Which sessions.** The 6 sessions never re-invoked (25 to 28, 30 and 31) match their transcripts
  exactly (share 1.000).
- **Cycle 1 shows the same pattern.** Sessions 2, 4 and 5 were re-invoked 3, 1 and 6 times, and
  have shares of 0.310, 0.335 and 0.260, the "kept only their last result" defect the handoff's
  `ledger-gap` note records. Sessions 12 to 24 were never re-invoked, and all match.
- **Dollars are not affected.** They look complete: the `ledger-gap` note says they match in 23 of
  23 sessions checked, and session 35's $17.34 for 53.5 minutes is in line with the others.
- **What is wrong for these 5 sessions:**
  - A1 total tokens, A2 output tokens and A5 turns;
  - the "handoff share of input" extra, which divides by the ledger's input tokens and turns.
- **The scale.** For sessions 25 to 35 the ledger records 243,691,551 tokens; the transcripts hold
  428,496,119, so 184,804,568 are missing. Subagents are counted in neither. The runner's
  "tokens used so far", 520,709,594 at this session's start, comes from the ledger. So it is low by
  at least these 184.8M plus Cycle 1's known 42.5M. That still puts the run far below the 6B soft
  ceiling.
- **This session.** Session 36 was re-invoked by background notifications too, so its own ledger
  row will be short in the same way.

**The registered rule: no metric is flagged.** On no metric is the tbs-received session on the same
side in all 10 pairs.

| Metric | tbs median (mean) | nl median (mean) | P1 tbs lower/higher/tied | P2 tbs lower/higher/tied | Flagged |
|---|---|---|---|---|---|
| A1_total_tokens † | 3,495,780 (20,299,363) | 9,437,508 (24,379,075) | 4/1/0 | 2/3/0 | no |
| A2_output_tokens † | 52,738 (118,209) | 124,684 (108,153) | 3/2/0 | 2/3/0 | no |
| A3_cost_usd | 18.2 (18.8) | 14.3 (24.4) | 3/2/0 | 2/3/0 | no |
| A4_seconds | 2,943 (2,893) | 2,423 (2,156) | 1/4/0 | 1/4/0 | no |
| A5_turns † | 34 (114) | 98 (144) | 4/1/0 | 2/3/0 | no |
| B1_gates_passed | 1 (1) | 1 (1) | 0/0/5 | 0/0/5 | no |
| B2_committed | 1 (1) | 1 (1) | 0/0/5 | 0/0/5 | no |
| B3_tests_added | 20 (29.8) | 14 (19.8) | 1/4/0 | 1/4/0 | no |
| B4_exp_records_added | 1 (0.833) | 1 (0.6) | 1/1/3 | 1/3/1 | no |
| B5_lines_changed | 3,854 (4,251) | 4,105 (10,838) | 3/2/0 | 4/1/0 | no |
| C1_handoff_chars | 11,533 (11,009) | 8,839 (7,850) | 2/3/0 | 0/5/0 | no |
| C2_handoff_words | 1,706 (1,606) | 1,310 (1,144) | 2/3/0 | 0/5/0 | no |
| D1_s_to_first_edit | 466 (457) | 395 (384) | 1/4/0 | 2/3/0 | no |
| D2_s_to_first_exp_record | 894 (966) | 971 (917) | 1/3/0 | 2/3/0 | no |
| D3_tool_calls_before_edit | 23 (27.2) | 39 (37.2) | 3/2/0 | 3/2/0 | no |
| D4_files_read_before_edit | 9 (9.67) | 11 (11.6) | 3/2/0 | 3/2/0 | no |
| D5_tokens_before_edit | 1,185,594 (1,599,969) | 2,351,486 (2,399,387) | 3/2/0 | 3/2/0 | no |
| D6_share_before_edit | 0.132 (0.184) | 0.17 (0.195) | 3/2/0 | 4/1/0 | no |

† The ledger covers only the last segment for sessions 29, 32, 33, 34 and 35.

**The same rule applied to transcript tokens** (unregistered, `ledger_check.json`):

| Measure | tbs median | nl median | P1 | P2 | Flagged |
|---|---|---|---|---|---|
| total tokens | 37.2M | 34.2M | 3/2/0 | 3/2/0 | no |
| output tokens | 216,661 | 170,324 | 1/4/0 | 2/3/0 | no |
| API messages | 156.5 | 170 | 4/1/0 | 3/2/0 | no |

Nothing is flagged here either.

Per session, from `results.json` and `ledger_check.json`:

| Session | Mode | Transcript tokens (M) | USD | Minutes | Tests added | Handoff chars | To first edit (s) | To first EXP record (s) | Tokens before first edit (k) |
|---|---|---|---|---|---|---|---|---|---|
| 25 | tbs | 6.18 | 4.68 | 21.1 | 17 | 4,904 | 471 | - | 860 |
| 26 | nl | 9.44 | 6.11 | 26.4 | 34 | 5,000 | 267 | 1,270 | 640 |
| 27 | tbs | 66.11 | 35.91 | 68.6 | 71 | 8,247 | 583 | 583 | 1,826 |
| 28 | nl | 88.81 | 70.25 | 51.6 | 42 | 8,839 | 525 | 1,111 | 2,653 |
| 29 | tbs | 27.98 | 14.54 | 39.1 | 17 | 12,447 | 569 | 1,465 | 888 |
| 30 | nl | 20.73 | 8.83 | 19.3 | 14 | 4,952 | 395 | 966 | 4,624 |
| 31 | tbs | 48.03 | 20.99 | 44.6 | 18 | 11,735 | 323 | 1,170 | 1,455 |
| 32 | nl | 52.54 | 22.68 | 42.0 | 9 | 9,315 | 466 | 971 | 1,728 |
| 33 | tbs | 41.72 | 19.13 | 62.4 | 22 | 17,391 | 460 | 719 | 3,654 |
| 34 | nl | 34.18 | 14.31 | 40.4 | 0 | 11,143 | 268 | 268 | 2,351 |
| 35 | tbs | 32.78 | 17.34 | 53.5 | 34 | 11,331 | 335 | 894 | 916 |

**Descriptive reading.**
- **Outcome.** All 11 sessions passed every gate and were committed. Median tests added: 20 (tbs)
  and 14 (nl). The tbs-received session added more in 8 of 10 pairs, which falls short of the
  registered all-10 condition.
- **Time.** tbs-received sessions ran a median 2,943 s, against 2,423 s for nl (21% longer). They
  were longer in 8 of 10 pairs, again short of all 10. Tasks differ between sessions: for example,
  session 33 waited for a phase boundary, and session 30 was short.
- **Cost.** Dollars: medians $18.2 (tbs) and $14.3 (nl), means $18.8 and $24.4 (session 28's $70.25
  lifts the nl mean), and pairs split 3/2 and 2/3. Transcript tokens show no consistent direction.
  Ledger dollars for sessions 25 to 35 total $234.77; subagents and experiment calls are counted
  separately.
- **Orientation took longer than in Cycle 1.** The first artifact edit came at a median 466 s (tbs)
  and 395 s (nl), against 221 s in both modes in Cycle 1. That is 13 to 17% of a session, against
  7 to 10%. Before the first edit sessions made 23 and 39 tool calls and used 1.19M and 2.35M
  tokens, with the pairs split 3/2. Cycle 2's handoffs are larger and so is its codebase; nothing
  here separates the two causes.
- **Handoff size: TBS handoffs outgrew the prose.**
  - Delivered: TBS median 11,533 characters against prose 8,839. The TBS one is larger in 8 of 10
    pairs (3 of P1's 5 and all 5 of P2).
  - **C3, the same sender writing both forms:** the rendered packet is 1.15, 1.43, 2.06, 2.28,
    1.44 and 2.61 times the prose note (senders 26, 28, 30, 32, 34 and 35; median 1.75). In
    Cycle 1 it was 0.98 to 1.15 (median 1.07).
  - The runner caps prose at 12,000 characters and does not cap TBS.
  - For the 6 sessions whose ledger rows are complete, the handoff is 0.9% to 1.7% of session
    input (C1 / 4 × turns / input tokens). So even a 1.75× form costs about 1% of a session's
    tokens.
- **E (assessments)** were not collected for Cycle 2.

**Secondary: the standing-package measure** (`standing.json`). Consecutive delivered handoffs of
the same mode:

| Pair | Mode | Later chars | Lines verbatim / near / new | Sections unchanged / changed / new |
|---|---|---|---|---|
| 25 to 27 | tbs | 8,247 | 0.133 / 0.021 / 0.846 | 0.061 / 0.445 / 0.494 |
| 27 to 29 | tbs | 12,447 | 0.055 / 0.026 / 0.920 | 0.001 / 0.406 / 0.593 |
| 29 to 31 | tbs | 11,735 | 0.365 / 0.113 / 0.522 | 0.132 / 0.613 / 0.254 |
| 31 to 33 | tbs | 17,391 | 0.154 / 0.205 / 0.641 | 0.089 / 0.328 / 0.583 |
| 33 to 35 | tbs | 11,331 | 0.201 / 0.127 / 0.672 | 0.137 / 0.444 / 0.419 |
| 26 to 28 | nl | 8,839 | 0.045 / 0.027 / 0.928 | 0.000 / 0.000 / 1.000 |
| 28 to 30 | nl | 4,952 | 0.000 / 0.018 / 0.982 | 0.000 / 0.000 / 1.000 |
| 30 to 32 | nl | 9,315 | 0.022 / 0.037 / 0.941 | 0.000 / 0.000 / 1.000 |
| 32 to 34 | nl | 11,143 | 0.016 / 0.058 / 0.926 | 0.000 / 0.000 / 1.000 |

- **TBS.**
  - Lines verbatim: median 0.154 (pooled 0.180). Near: 0.113 (0.112). New: 0.672 (0.708).
  - Sections unchanged: median 0.089 (pooled 0.084). That is 1 or 2 sections per pair, one of them
    the 11-character `## Concepts` heading. Changed: 0.444 (0.436), concepts kept by id and
    rewritten. New: 0.494 (0.480).
  - No heading has two backticked tokens, and no text lies outside a section.
- **Prose.** Lines verbatim: median 0.019 (pooled 0.023). No section title recurs between
  consecutive notes, so every section is new. Each prose note is written afresh.
- **Cycle 1, exploratory** (`standing_cycle1_exploratory.json`, sessions 1 to 11, same code):
  - TBS: verbatim lines median 0.021, unchanged sections 0.002, changed 0.165;
  - prose: verbatim lines 0.

  Carry-over grew in Cycle 2, with the persistent handoff workspace.
- **Reading, by the rules fixed before the run.**
  - **What a pinned standing package could take out:** at most about 9% (unchanged concept
    sections) to 18% (verbatim lines, pooled) of the delivered TBS text. At about 1% of session
    input, that is about 0.2% of a session's tokens if the runner did not inline the package, and
    nothing on the receiver's side if it did.
  - **The changed share (44%)** is concepts kept by id and rewritten. The workspace's version
    counts at 03:05Z suggest most of it is state meant to change, not drifting rules:
    - `next-step` v32, `cycle2-kickoff` v23 and `ledger-gap` v22;
    - against `eval-rules` v2 and `owner-items` v2.

    The standing rules already persist unchanged in the sender's workspace. That workspace does
    the sender-side job a standing package would do.
  - These numbers give no support for the candidate. Adopting it would still be a runner change
    and the owner's decision.

## Conclusion

- **The registered rule flags nothing in Cycle 2,** whether tokens come from the ledger or the
  transcripts. As in Cycle 1, the received handoff form shows no difference larger than the
  variation between sessions, and **no process change is adopted.**
- **The integrity monitor found a real defect.** For any session that background notifications
  re-invoked, the ledger keeps only the last segment's tokens and turns:
  - 5 of 11 sessions in Cycle 2, and 3 of the 11 in EXP-0022's set;
  - 184.8M main-thread tokens missing for sessions 25 to 35.

  The runner's token total, and every ledger-based token comparison, undercounts by that much.
  Dollars are unaffected. Fixing it is a runner change, owner item 7 ("the ledger fix"). A fix
  would sum usage over all of a session's result messages, or read the transcript.
- **TBS handoffs became the larger form.** The same sender's packet is a median 1.75× its prose
  note, against 1.07× in Cycle 1, and prose is capped where TBS is not. At about 1% of session
  input the cost is small. It is still a cost with no measured benefit (EXP-0003 to EXP-0021,
  EXP-0022, this record).
- **Standing package:** small headroom (9 to 18% of the packet text). The standing rules already
  sit unchanged in the persistent workspace. Low priority.
- **Limits:**
  - observational, n = 11, alternation, one run;
  - 5 of 11 ledger rows are partial;
  - the stale check can call a fresh packet stale in the shapes listed above (it did not here);
  - the standing measure is surface text, and it cannot tell harmful drift from intended change.
