# EXP-0043: Cycle 3 self-improvement comparison of runner sessions by handoff mode (observational; EXP-0031's instrument, unchanged)

- Date: 2026-11-04, runner session 51 (Cycle 3). Registered in testing_verification (this
  registration was written from 15:10Z, before 15:30:10Z); run from self_improvement, which starts
  at 15:30:10Z.
- Status: **run and final** (15:30:11Z to 15:30:22Z). Only C1 and C2 are flagged (Results,
  Conclusion).
- Why:
  - Directive v3.0 rule 5 asks every cycle to compare natural-language handoffs with TBS handoffs:
    accuracy, semantic fidelity, tokens, time, clarification overhead, recovery cost and verified
    throughput.
  - ADR-0005 §7 asks for three things:
    - a rerun of EXP-0031's instrument on Cycle 3's sessions, unchanged, reading both the ledger
      and the transcript tokens;
    - a registration stating which reading decides if the two disagree;
    - orientation per mode.
- **Status of the evidence: observational**, with every caveat of EXP-0022 and EXP-0031:
  - tasks differ from session to session;
  - modes are assigned by alternation, not at random;
  - n = 10 sessions, from one run.

  No causal claim is possible, and no process change follows from this record alone. ADR-0005 §7
  makes no claim unless the owner enables seeded random assignment.
- Code: every module is unchanged since EXP-0031's registered run. Each sha256 below equals the
  `code` hash in EXP-0031's JSON files; exp_0022.py's also equals its `research/frozen.json`
  entry. The registered analysis uses no new code.
  - `research/experiments/exp_0022.py`: sha256 `63795a0f…`, last changed in `b449e54`;
  - `exp_0031_stale_check.py`: `23082561…`;
  - `exp_0031_standing.py`: `960b3812…`;
  - `exp_0031_ledger_check.py`: `5945b3bb…`. These three were last changed in `cf34404`.

## Pre-registration (written 2026-11-04 from 15:10Z, before any EXP-0043 metric was computed)

**Seen before this registration**, in this session (15:04Z to 15:10Z):
- The ledger's `(cycle, session, mode)` triples for Cycle 3, and its field names. No usage values
  were printed (`orchestrator/state/s51_probe.py`, git-ignored).
- The run state's modes, start and end times, and `integrated` status for sessions 40 to 50. All
  were committed.
- Session 50's two handoff files:
  - sizes: `handoff.json` 14,533 bytes, `handoff.md` 7,198 bytes;
  - mtimes: 15:01:26Z and 15:01:20Z, inside session 50's run, which ended at 15:01:40Z;
  - sha256: `be50d337…` and `0811f652…`.
- The packet this session received (session 50's). It reports two receivers' handoff checks:
  session 49 found session 48's packet accurate with high estimates, and session 50 found session
  49's prose accurate. It asks that session 46's wrong start time and phase for session 47 count
  as a TBS handoff error.
- From `reports/CYCLE_03.md`: the lines that mention handoffs (one grep). These include each
  session's start line and parts of sessions 48 to 50's "Handoff check" paragraphs.
- The instrument's code, and EXP-0031's record.
- From the run's memory notes, qualitative facts about Cycle 3 sessions:
  - which sessions used subagents;
  - session 46 ended its turn with two timers still running, which splits a ledger row
    (EXP-0031's ledger defect).

**Not yet computed:**
- every metric: A1 to A5, B1 to B5, C1 to C3 and D1 to D6;
- every per-mode summary and every pair comparison;
- the ledger coverage, the stale check and the standing measure;
- the E tally below.

**Units.** Every Cycle 3 ledger session at run time: sessions 41 to 50 of run `run-976d7098`
(`cycle_sessions(REPO, 3)`). Session 51, this one, has no ledger row until it ends, so it is
excluded. Modes received:
- tbs: sessions 41, 43, 45, 47 and 49;
- nl: sessions 42, 44, 46, 48 and 50.

**Step 0: the copy (EXP-0037, finding 6).**
- Immediately before the primary command, session 50's two handoff files are copied:
  - `orchestrator/state/handoff.json` to `research/experiments/EXP-0043/handoffs/session_50_handoff.json`;
  - `orchestrator/state/handoff.md` to `research/experiments/EXP-0043/handoffs/session_50_handoff.md`.
- Their sha256 is recorded with the run. It must equal both the hashes above and the instrument's
  own `sources.session_50_handoffs`.
- This session writes its own handoffs only after the run.

**Primary analysis: EXP-0022's registered instrument, unchanged.**
- Command: `python3 -m research.experiments.exp_0022 --cycle 3 --out research/experiments/EXP-0043/results.json`.
- Metrics and sources are exactly those of EXP-0022 and EXP-0031: A1 to A5, B1 to B5, C1 to C3
  and D1 to D6. B3 for session 41 is measured from session 40's gate count.
- Pairs come from `pairings()`, nine in all. EXP-0031 had ten, but Cycle 3 has only 10 ledger
  sessions.
  - P1: (41,42), (43,44), (45,46), (47,48), (49,50);
  - P2: (42,43), (44,45), (46,47), (48,49).
- **Rule (flag only; nothing is adopted).** A metric is flagged only if two things hold:
  - the tbs-received session is on the same side in all 9 pairs (a tie breaks this);
  - the per-mode medians differ by at least 20% of the nl median.

  A flag names a candidate for a randomised test in a later cycle, nothing more.

**Which token reading decides (ADR-0005 §7).** EXP-0031 found that the ledger keeps only the last
segment of a session that background notifications re-invoked.
- **Total tokens (A1), output tokens (A2) and turns (A5): the transcript reading decides.** It is
  `exp_0031_ledger_check`'s T1 total tokens, T2 output tokens and T3 API messages, under the same
  summaries, pairs and rule (its `transcript_rule`).
- The ledger reading (A1, A2 and A5 in `results.json`) is reported beside it. Where the two
  disagree, the ledger reading decides nothing. Where they agree, both are reported.
- **Dollars (A3) and seconds (A4)** come from the ledger only, because a transcript holds neither
  total. EXP-0031 found the ledger's dollars complete.
- Neither reading counts subagent tokens. The subagent totals the reports give are listed
  descriptively and never used by the rule.
- D5 already reads the transcript.

**Orientation per mode (ADR-0005 §7).** These are reported per mode from `results.json`, under the
rule above:
- D1: seconds to the first artifact edit;
- D3: tool calls before it;
- D4: files read before it;
- D5: tokens before it;
- D6: the share of the session before it.

D2, seconds to the first experiment record, is reported too.

**Secondary analyses**, all as in EXP-0031 with the code unchanged:
- **Ledger coverage:** `python3 -m research.experiments.exp_0031_ledger_check --cycle 3 --out research/experiments/EXP-0043/ledger_check.json`.
  It was descriptive in EXP-0031 and is registered here.
- **The stale check:** `python3 -m research.experiments.exp_0031_stale_check --cycle 3 --out research/experiments/EXP-0043/stale_check.json`.
  It runs on every tbs-received session, with EXP-0031's resolution rule. A suspect is cleared if
  two conditions hold, and confirmed stale otherwise:
  - the receiver's delivered handoff begins with `# TBS Packet: <intent>`;
  - `<intent>` equals an intent the sender passed to `compose`.
- **The standing measure:** `python3 -m research.experiments.exp_0031_standing --cycle 3 --out research/experiments/EXP-0043/standing.json`.
  - Units: tbs (41,43), (43,45), (45,47), (47,49); nl (42,44), (44,46), (46,48), (48,50).
  - Its reading is the one fixed in EXP-0031.

**Handoff accuracy, clarification and recovery (E; descriptive, decides nothing).** EXP-0031
collected no E.
- **Source:** each receiving session's start check in `reports/CYCLE_03.md`, that is its "Start"
  paragraph, plus its "Handoff check" paragraph where it has one. Corrections that a later session
  recorded about the same handoff count too.
- **E1, errors.** An error is a fact the delivered handoff stated that was false when the receiver
  read it, about the tree, the commits, the run's times or phases, or an earlier result. Errors are
  counted per received handoff and listed. Two things are not errors:
  - an estimate, such as a duration or a cost, that proved high or low. That is an estimate miss
    (E2);
  - a plan larger than one session could finish.
- **Session 47's packet.** Session 46's handoff to session 47 gave session 47's start as about
  13:21Z, in testing_verification. Session 47 started at 12:27:28Z, in implementation, and
  received the packet. That counts as one E1 error in a tbs-received handoff, as session 50's
  handoff asked.
- **Content or form.** Each sender wrote both forms, so an error in the content belongs to the
  sender, not to the form. Each E1 error is classed as one of two kinds:
  - *content*: the same claim is also in the form that was not delivered, where that can be
    checked. That form is either the prose note rebuilt from the sender's transcript or the packet
    the next session received;
  - *form*: only the delivered form has the claim, or the form caused it, for example a cut, a
    stale file or a rendering defect.
- **Clarification overhead.** The runner gives the receiver no channel for asking the sender. So
  it is measured only by proxy: the orientation metrics D1 and D3 to D5.
- **Recovery cost.** For each E1 error, this records what the receiver says it did about it, for
  example a re-plan or a rerun. If the report names nothing, it says "not recorded". Where no token
  or time figure is recorded, none is estimated.

**Validity checks**, as in EXP-0031:
- mode agreement (ledger, run state, prompt);
- `prompt_chars` against the transcript;
- `handoff_invalid` events (whole run state);
- prose cut at 12,000 characters;
- stale TBS handoffs;
- the prose-note rebuild, where delivered;
- D2 against the "written HH:MMZ" lines;
- ledger coverage.

**Known instrument limits, each handled as in EXP-0031:**
1. **The stale heuristic misses helper scripts.** From session 39 on, sessions built
   `handoff.json` with `python3 -m tbs --ws … compose "<intent>" … --json > orchestrator/state/handoff.json`,
   which the heuristic does see. The resolution rule above clears any suspect it lists.
2. **`handoff_invalid_events` counts the whole run state,** not one cycle. It is reported as is.
3. **The ledger understates re-invoked sessions,** so the transcript reading decides tokens and
   turns (above).
4. **The runner cuts prose handoffs at 12,000 characters and never cuts the TBS rendering.** C1
   and C2 measure what was delivered, and the asymmetry is reported with them.
5. **New: the last sender's pair is read from the live state folder.** Step 0 fixes this.

No model calls. The run should take seconds.

## Runs

### Before the registered run (testing_verification, 15:04Z to 15:30:10Z)

None of these steps changes the registration above, which was complete at about 15:11Z.

1. **The harness on the committed tree** (15:05:18Z to 15:06:31Z).
   `python3 -m research.reproduce --require-committed` printed `36 cases: 32 match, 3 needs local
   transcripts, 1 not reproducible` and `uncommitted inputs: 0`. EXP-0031's three transcript cases
   need local transcripts, and EXP-0031/results is the not reproducible one.
2. **A scratch copy of session 50's handoff files** (15:07:18Z), into `orchestrator/state/s51_handoffs/`.
   The sha256 values equal the ones above.
3. **E collection** (15:12Z to 15:17Z), after the registration and before the run. Two git-ignored
   probes read the Cycle 3 transcripts through the instrument's own functions
   (`orchestrator/state/s51_e_probe.py` and `s51_e_probe2.py`). They look for each sender's
   start-time claim in the delivered handoff and in the sender's prose note.
   - **A slip:** the first probe also printed each delivered handoff's length in characters, which
     is metric C1. C1 was therefore seen at 15:12:45Z, before the run. The registration was already
     fixed, so nothing in it depends on those numbers.
   - The findings are under E, in Results.
4. **An independent review of the harness fixes by sessions 49 and 50** was started at about 15:11Z,
   in the background. It is not part of this experiment; see EXP-0037/review.md.
5. **The recovery drill's E7, E6 and E3** (15:15Z to 15:24Z). This is not part of this experiment
   either; see EXP-0038/review.md.
6. **The registered commands** were started by one background chain that slept until 15:30:12Z
   (`orchestrator/state/s51_wait.py`), so the run began in self_improvement.

### The registered run (self_improvement, 15:30:11Z to 15:30:22Z)

```
cp orchestrator/state/handoff.json research/experiments/EXP-0043/handoffs/session_50_handoff.json
cp orchestrator/state/handoff.md research/experiments/EXP-0043/handoffs/session_50_handoff.md
python3 -m research.experiments.exp_0022 --cycle 3 --out research/experiments/EXP-0043/results.json
python3 -m research.experiments.exp_0031_ledger_check --cycle 3 --out research/experiments/EXP-0043/ledger_check.json
python3 -m research.experiments.exp_0031_stale_check --cycle 3 --out research/experiments/EXP-0043/stale_check.json
python3 -m research.experiments.exp_0031_standing --cycle 3 --out research/experiments/EXP-0043/standing.json
```

- **Step 0.** The copies hash `be50d3379662ceeb90129d3fcccb643eae0df244eab319e955f6bdd108887a6b`
  (json) and `0811f652be1d38f8a9954a53e64c0560ab56147cd06b36b521b5e42ec2221220` (md), at 15:30:11Z.
  These equal the files on disk, the hashes seen at 15:07Z, and `results.json`'s
  `sources.session_50_handoffs`.
- **What the run read.** Sessions 41 to 50 at HEAD `5dec306`, with ledger sha256 `bc977621…`.
  Every source hash is in the JSON files.
- **Outputs,** with their sha256 at 15:33Z:
  - `results.json` (28,563 bytes): `cc98a08b9a7fa2a2d5e8af89266f26b6d51beae0521fe2ede5388a150ae85671`;
  - `ledger_check.json` (6,314): `685cf392520e29f6b86935e768dcfcb4ea5de8d377744f5700865a7d892a308f`;
  - `stale_check.json` (7,446): `b032cf9f666262caf405577a841fd0dddf4272064db9a1ba29d23d961759a397`;
  - `standing.json` (10,601): `ae80b5a3805f2b5d540e89824c51ec1be431895f781115cff5a5b675d4fec6c5`.

  They hold derived numbers and hashes only. The two handoff copies are the session notes
  themselves, which hold no transcript text.
- The instrument took 1 to 2 s per command, and the standing measure 7 s. There were no model
  calls. The tables below were printed from the four JSON files by a formatting script
  (`orchestrator/state/s51_tables.py`, git-ignored), which computes nothing new.

### After the run: reproduction (session 51)

- **The reproduction harness has four EXP-0043 cases** (`research/reproduce/__init__.py`), built
  as EXP-0031's are, with `--sessions 41-50` added.
  - `python3 -m research.reproduce --only EXP-0043 EXP-0031 --local` (15:39:07Z) printed `9
    cases: 7 match, 2 not reproducible`. EXP-0043/standing, /stale-check and /ledger-check match
    their committed outputs, with HEAD and the ledger hash masked.
  - EXP-0043/results is the not reproducible one. Its registered run read session 50's handoff
    files from the state folder, which this session then overwrote. Its sources also hash the run
    state, which changes with every session.
- **A rerun of the primary command** at 15:39:21Z, to a scratch file
  (`orchestrator/state/s51_rerun_cmp.py`, git-ignored), came after this session had rewritten
  `handoff.md`.
  - Its `rows` and `analysis` equal the registered ones.
  - Only two things differ: `matched_sender`, where sender 50's pair is gone (so the median is
    4.9724, not 3.3947), and `sources.session_50_handoffs`.
  - The pair's inputs are the committed copies in `EXP-0043/handoffs/`.

## Results

### Validity checks

| Check | Result |
|---|---|
| Mode agreement (ledger, run state, prompt) | 10 of 10 |
| `prompt_chars` equals the transcript's prompt | 10 of 10 |
| Transcripts found | 10 of 10 |
| `handoff_invalid` events (whole run state) | 0 |
| Prose cut at 12,000 characters | none. The largest prose delivered was 9,612; TBS renderings, which the runner never cuts, reached 26,891 |
| Stale TBS handoffs | The heuristic lists none. The registered rule finds all 5 tbs-received packets fresh: each title intent equals an intent its sender passed to `compose` (`stale_check.json`) |
| Prose-note rebuild, where delivered | exact in 1 of 1 rebuildable (sender 47). Senders 41, 43, 45 and 49: a shell command names the file |
| D2 against "written HH:MMZ" lines | not checkable: no first experiment record of a Cycle 3 session has such a line |
| One commit per session, trailer mode equal to the ledger's | 10 of 10 |
| **Ledger coverage** | **fails for 7 of 10 sessions**, below |

### The ledger and the transcripts (`ledger_check.json`)

| Session | Mode | Re-invocations | Ledger tokens (M) | Transcript tokens (M) | Ledger share | Ledger turns | API messages | USD |
|---|---|---|---|---|---|---|---|---|
| 41 | tbs | 7 | 0.48 | 61.69 | 0.008 | 1 | 215 | 32.85 |
| 42 | nl | 8 | 1.79 | 91.01 | 0.020 | 5 | 250 | 81.56 |
| 43 | tbs | 12 | 1.71 | 80.23 | 0.021 | 5 | 225 | 35.06 |
| 44 | nl | 11 | 0.50 | 64.27 | 0.008 | 1 | 218 | 31.61 |
| 45 | tbs | 2 | 1.99 | 57.76 | 0.034 | 5 | 197 | 25.55 |
| 46 | nl | 2 | 2.25 | 98.32 | 0.023 | 6 | 308 | 38.33 |
| 47 | tbs | 5 | 1.28 | 25.27 | 0.051 | 5 | 122 | 15.17 |
| 48 | nl | 0 | 99.49 | 99.49 | 1.000 | 420 | 324 | 38.54 |
| 49 | tbs | 0 | 125.11 | 125.11 | 1.000 | 478 | 396 | 32.28 |
| 50 | nl | 0 | 67.18 | 67.18 | 1.000 | 342 | 256 | 19.90 |

- **The ledger keeps only the last segment of a re-invoked session, as EXP-0031 found.**
  - Sessions 41 to 47 were re-invoked 2 to 12 times, and their ledger rows hold 0.8% to 5.1% of
    their transcript tokens.
  - Sessions 48 to 50 were never re-invoked, and their rows match the transcripts exactly. They
    are the sessions that, from session 48 on, kept working while they waited instead of ending
    their turn. Each session's own report had predicted its row, partial or whole.
- **The scale.** For sessions 41 to 50 the ledger records 301,777,630 tokens, and the transcripts
  hold 770,327,937. So 468,550,307 (60.8%) are missing, and subagents are counted in neither. The
  runner's "tokens used so far" comes from the ledger, so it is low by at least this much, on top
  of Cycles 1 and 2's known gaps. That still leaves the run far below the 6B soft ceiling.
- **Dollars look complete.** The ledger's dollars for sessions 41 to 50 total USD 350.85.

### The registered rule: C1 and C2 are flagged; nothing else is

The deciding readings are the ones registered: transcript tokens for A1, A2 and A5 (T1 to T3), and
`results.json` for the rest. Pairs are nine: P1 has 5, P2 has 4.

| Metric (reading) | tbs median (mean) | nl median (mean) | P1 tbs lower/higher/tied | P2 tbs lower/higher/tied | Flagged |
|---|---|---|---|---|---|
| T1 total tokens (transcript; decides A1) | 61.69M (70.01M) | 91.01M (84.05M) | 3/2/0 | 3/1/0 | no |
| T2 output tokens (transcript; decides A2) | 266,931 (252,479) | 240,182 (247,105) | 2/3/0 | 2/2/0 | no |
| T3 API messages (transcript; decides A5) | 215 (231) | 256 (271) | 3/2/0 | 3/1/0 | no |
| A1 total tokens (ledger; decides nothing) † | 1,714,693 (26,115,417) | 2,249,003 (34,240,109) | 3/2/0 | 2/2/0 | no |
| A2 output tokens (ledger) † | 2,980 (41,471) | 2,787 (89,144) | 2/3/0 | 2/2/0 | no |
| A5 turns (ledger) † | 5 (98.8) | 6 (155) | 3/2/0 | 1/2/1 | no |
| A3 cost (USD) | 32.3 (28.2) | 38.3 (42.0) | 3/2/0 | 4/0/0 | no |
| A4 seconds | 2,994 (2,824) | 2,756 (2,851) | 2/3/0 | 3/1/0 | no |
| B1 gates passed | 1 (1) | 1 (1) | 0/0/5 | 0/0/4 | no |
| B2 committed | 1 (1) | 1 (1) | 0/0/5 | 0/0/4 | no |
| B3 tests added | 39 (55.2) | 31 (35.2) | 1/3/1 | 2/1/1 | no |
| B4 experiment records added | 1 (0.8) | 1 (1.2) | 2/1/2 | 2/1/1 | no |
| B5 lines changed | 9,221 (12,801) | 12,332 (21,062) | 3/2/0 | 3/1/0 | no |
| **C1 handoff characters** | **21,283 (19,659)** | **7,642 (7,515)** | **0/5/0** | **0/4/0** | **yes** |
| **C2 handoff words** | **3,143 (2,917)** | **1,074 (1,120)** | **0/5/0** | **0/4/0** | **yes** |
| D1 seconds to first edit | 293 (278) | 96.5 (153) | 2/3/0 | 1/3/0 | no |
| D2 seconds to first experiment record | 752 (744) | 471 (556) | 1/4/0 | 0/4/0 | no |
| D3 tool calls before first edit | 36 (33.8) | 27 (29.4) | 1/4/0 | 1/3/0 | no |
| D4 files read before first edit | 10 (8.6) | 7 (6.6) | 2/3/0 | 1/3/0 | no |
| D5 tokens before first edit | 1,608,311 (1,701,959) | 1,148,823 (1,241,330) | 1/4/0 | 1/3/0 | no |
| D6 share of the session before first edit | 0.098 (0.088) | 0.025 (0.069) | 2/3/0 | 1/3/0 | no |

† The ledger covers only the last segment for sessions 41 to 47. On A1, A2 and A5 the two
readings give the same verdict, not flagged, so the registered precedence changes nothing.

- **The two flags are the handoff's size, not a session outcome.** Each sender wrote both forms,
  and the runner delivered one by alternation. So each pair sets a packet one session received
  against a prose note its neighbour received, from two different senders. C3 compares the same
  sender's two forms. The rendered packet was larger in all 9 pairs:
  - medians: 21,283 against 7,642 characters (2.8 times), and 3,143 against 1,074 words;
  - the runner caps prose at 12,000 characters and never caps TBS. No prose note came near the
    cap.

  A flag only names a candidate. Here the candidate is the size gap itself, which the owner
  option in ADR-0005 (a TBS size cap equal to the prose cap) would remove.

Per session, from `results.json` and `ledger_check.json`:

| Session | Mode | Transcript tokens (M) | USD | Minutes | Tests added | Handoff chars | To first edit (s) | To first EXP record (s) | Tokens before first edit (k) |
|---|---|---|---|---|---|---|---|---|---|
| 41 | tbs | 61.69 | 32.85 | 49.9 | 149 | 14,753 | 293 | 966 | 1,340 |
| 42 | nl | 91.01 | 81.56 | 59.3 | 56 | 7,838 | 35 | 471 | 368 |
| 43 | tbs | 80.23 | 35.06 | 68.1 | 39 | 22,552 | 559 | 772 | 3,193 |
| 44 | nl | 64.27 | 31.61 | 64.4 | 28 | 9,612 | 97 | 158 | 1,149 |
| 45 | tbs | 57.76 | 25.55 | 50.7 | 46 | 26,891 | 309 | 752 | 1,608 |
| 46 | nl | 98.32 | 38.33 | 34.3 | 31 | 5,467 | 329 | 633 | 2,785 |
| 47 | tbs | 25.27 | 15.17 | 28.4 | 31 | 21,283 | 33 | 704 | 366 |
| 48 | nl | 99.49 | 38.54 | 45.9 | 50 | 7,016 | 27 | 280 | 297 |
| 49 | tbs | 125.11 | 32.28 | 38.3 | 11 | 12,814 | 193 | 527 | 2,003 |
| 50 | nl | 67.18 | 19.90 | 33.7 | 11 | 7,642 | 279 | 1,240 | 1,608 |

**Descriptive reading** (none of this is flagged):
- **Throughput.** All 10 sessions passed every gate and were committed.
  - Tests added: median 39 (tbs) against 31 (nl), with the pairs split 3/4 and 2 ties.
  - Lines changed: 9,221 against 12,332.
- **Cost.** Transcript tokens: median 61.7M (tbs) against 91.0M (nl), lower in 6 of 9 pairs.
  Dollars: USD 32.3 against 38.3, lower in 7 of 9. Session 42's USD 81.56 lifts the nl mean.
- **Time.** Sessions ran a median 49.9 minutes (tbs) and 45.9 minutes (nl), with the pairs split
  5/4.
- **Orientation (ADR-0005 §7).** The tbs-received sessions were slower to start:
  - the first artifact edit came later in 6 of 9 pairs (median 293 s against 97 s);
  - more tokens were spent before it in 7 of 9 (1.61M against 1.15M);
  - the first experiment record came later in 8 of 9 (752 s against 471 s).

  Cycle 2 (EXP-0031) went the same way for D1, later in 7 of 10 pairs (466 s against 395 s), but
  the other way for D5: there, tbs-received sessions spent fewer tokens before the first edit in
  6 of 10. Two things confound the comparison:
  - **The tasks.** Sessions 42, 47 and 48 (nl, tbs and nl) first edited a review record, at 35 s,
    33 s and 27 s.
  - **The packet's size.** Every API call re-reads the delivered handoff. The median packet's
    13,641 extra characters are about 3,400 tokens. Over the median 36 tool calls before the
    first edit, that is roughly 0.12M of the 0.46M gap in D5.
- **The handoff's share of session input** is 0.7% to 1.2% for the three sessions whose ledger
  rows are whole (48 to 50), from EXP-0022's extra. For sessions 41 to 47 the extra divides by a
  partial ledger row, so it is not reported.

### Handoff size: the same sender's two forms (C3)

| Sender | Packet delivered (chars) | Prose note (chars) | Ratio | Source |
|---|---|---|---|---|
| 44 | 26,891 | 5,408 | 4.97 | session 45's prompt, and the note rebuilt from session 44's transcript |
| 50 | 13,076 | 7,197 | 1.82 | both files on disk (the copies in `EXP-0043/handoffs/`) |

- **The median is 3.39 (n = 2).** It was 1.75 in Cycle 2 (n = 6) and 1.07 in Cycle 1.
- **Senders 42, 46 and 48 have no exact rebuild,** because a later shell command names the note.
  The E probes' approximate rebuild, from the Write and Edits alone, gives 2.98 for sender 46
  (21,283 / 7,151) and 2.14 for sender 48 (12,814 / 5,978). Those two ratios are unregistered.
- So the TBS form grew again. The largest packets went to sessions 43 and 45: 22,552 and 26,891
  characters.
- **Sender 50's row is reproducible** (added by runner session 52). `python3 -m
  research.experiments.exp_0043_c3_last` applies the frozen driver's rule for the last sender to
  the committed copies in `EXP-0043/handoffs/`. It prints 13,076 and 7,197 characters, ratio 1.8169,
  the same pair and sha256 as `results.json`. The harness case `EXP-0043/c3-last` compares that
  output with a capture, linked to this table's row. Sender 44's row rests on local transcripts.

### The standing-package measure (`standing.json`)

| Pair | Mode | Later chars | Lines verbatim / near / new | Sections unchanged / changed / new |
|---|---|---|---|---|
| 41 to 43 | tbs | 22,552 | 0.296 / 0.004 / 0.700 | 0.085 / 0.324 / 0.591 |
| 43 to 45 | tbs | 26,891 | 0.453 / 0.007 / 0.541 | 0.369 / 0.164 / 0.467 |
| 45 to 47 | tbs | 21,283 | 0.498 / 0.010 / 0.492 | 0.321 / 0.317 / 0.362 |
| 47 to 49 | tbs | 12,814 | 0.005 / 0.049 / 0.946 | 0.001 / 0.302 / 0.697 |
| 42 to 44 | nl | 9,612 | 0.000 / 0.015 / 0.985 | 0.000 / 0.000 / 1.000 |
| 44 to 46 | nl | 5,467 | 0.005 / 0.067 / 0.928 | 0.000 / 0.202 / 0.798 |
| 46 to 48 | nl | 7,016 | 0.015 / 0.054 / 0.931 | 0.000 / 0.000 / 1.000 |
| 48 to 50 | nl | 7,642 | 0.015 / 0.032 / 0.954 | 0.000 / 0.071 / 0.929 |

- **TBS.**
  - Lines verbatim: median 0.374 (pooled 0.353). Near: 0.009 (0.013). New: 0.621 (0.634).
  - Sections unchanged: median 0.203 (pooled 0.224). Changed: 0.310 (0.267). New: 0.529 (0.509).
  - Cycle 2's medians were 0.154 (verbatim lines) and 0.089 (unchanged sections). So carry-over
    more than doubled.
  - Pair 47 to 49 is the exception. Almost nothing carried over verbatim (0.005 of lines, 0.001
    of sections). 0.302 of the packet is concepts kept by id and rewritten, and 0.697 is new.
- **Prose.** Lines verbatim: median 0.010 (pooled 0.008). Unlike Cycle 2, some section titles now
  recur: 0.202 of the 44-to-46 note and 0.071 of the 48-to-50 note are changed sections. No prose
  section repeats unchanged.
- **Reading, by EXP-0031's rules.** A pinned standing package could take out at most about 22%
  (unchanged sections, pooled) to 35% (verbatim lines, pooled) of the delivered TBS text. At about
  1% of session input, that is 0.2% to 0.4% of a session's tokens if the runner did not inline
  the package, and nothing on the receiver's side if it did.

### Subagent tokens (descriptive; neither reading counts them)

These come from each session's Cost paragraph in `reports/CYCLE_03.md`, which quotes the Agent
tool's completion reports.

| Session | Mode received | Subagent tokens | Subagents |
|---|---|---|---|
| 41 | tbs | 590,911 | four Reviewers |
| 42 | nl | 2,257,803 | 14 task authors, a plan Reviewer, a code Reviewer |
| 43 | tbs | 427,698 | three Reviewers |
| 44 | nl | 503,575, plus a fact-checker it did not count | three Reviewers, a labeller, a fact-checker |
| 45 | tbs | 273,355 | two Reviewers |
| 46 | nl | 555,554 | two Reviewers, a batch writer |
| 47 | tbs | 254,739 | a Reviewer, a batch writer |
| 48 | nl | 782,468 | a driver Reviewer (a review and two resumed checks), two second reviews |
| 49 | tbs | 0 | none |
| 50 | nl | 0 | none |

- Totals: 1,546,703 for the tbs-received sessions and 4,099,400 for the nl-received ones.
- Session 42's 14 authors alone are 2,016,269 of the nl total. The tasks set these numbers, not
  the handoff.
- Experiment model calls are counted in dollars, in `call_costs`, and in neither reading: EXP-0034
  in sessions 43 (USD 3.92) and 44 (USD 4.99), and EXP-0042 in session 49 (USD 1.74).

### E: handoff accuracy, clarification and recovery (descriptive; decides nothing)

Sources: each receiver's start check in `reports/CYCLE_03.md`, and the E probes (15:12Z to 15:17Z).

| Receiver | Mode received | Sender | E1 errors | E2 estimate misses | What the receiver recorded |
|---|---|---|---|---|---|
| 41 | tbs | 40 | 0 | 0 | the packet "matched the last work commit" |
| 42 | nl | 41 | 0 | 0 | the prose "matched it" |
| 43 | tbs | 42 | 0 | 0 | the packet matched session 42's commit |
| 44 | nl | 43 | 0 | 0 | the prose matched session 43's commit |
| 45 | tbs | 44 | 0 | 0 | the packet matched session 44's commit |
| 46 | nl | 45 | 0 | 0 | the prose matched session 45's commit |
| 47 | tbs | 46 | **1** | 0 | start "about 13:21Z, in testing_verification"; it started at 12:27:28Z, in implementation |
| 48 | nl | 47 | 0 | 0 | accurate; its step-1 command stopped in the scorer, a scorer defect |
| 49 | tbs | 48 | 0 | **2** | the run took 4 min 13 s ("about 10 minutes") and cost USD 1.74 ("about USD 2.1") |
| 50 | nl | 49 | 0 | 0 | accurate; its list was more than one session could do |

- **Totals.**
  - tbs-received: 1 error and 2 estimate misses in 5 handoffs;
  - nl-received: 0 errors and 0 estimate misses in 5.
- Session 51 is not a unit, but its received packet (session 50's) was accurate as well
  (`reports/CYCLE_03.md`, Runner session 51).
- **Content or form.**
  - **Session 47's error: form,** by the registered definition.
    - The packet's next-step concept said "Session 47 starts at about 13:21Z, in Cycle 3
      testing_verification from 13:27:46Z". 13:21Z was session 46's own time limit.
    - Session 46's prose note gives the phase end times and makes no claim about the start; its
      title says "implementation into testing_verification". The note was rebuilt from its Write
      and its Edits, all of which applied.
    - The rebuild is approximate: the instrument's exact rebuild refuses it, because three later
      shell commands name the file. They grep, count and check it, and none of them writes it.
  - **Session 49's two estimate misses: content.** Session 48's prose note, rebuilt the same way
    (one later shell command names it, `handoff_fresh` plus `wc`), has the same "about USD 2.1" and
    "about 10 minutes".
  - **Reading.** The one error is a claim only the packet made. The TBS form carried a more
    specific start for the next session than the prose did, and the claim was wrong. One case
    cannot separate the form from the sender's choice of words.
- **Recovery cost.** Session 47 recorded the error at its start check. The runner's prompt names
  the current phase, so the error showed at once, and the session did the handoff's items 1 and 2
  as listed. No re-plan, rerun or cost is recorded.
- **Clarification overhead** has only its proxy, the orientation metrics (above).

## Conclusion

- **The registered rule flags C1 and C2 only: the delivered TBS packet was longer than the
  delivered prose in all 9 pairs.**
  - The medians are 21,283 against 7,642 characters, 2.8 times. The same sender's packet was 1.82
    and 4.97 times its prose note, where that can be measured. In Cycle 2 the ratio was 1.75, and
    in Cycle 1 1.07.
  - This is a property of the two forms, not a session outcome. The runner caps prose at 12,000
    characters and never caps TBS.
- **No session outcome is flagged under the deciding readings.** That covers tokens (transcript),
  dollars, time, gates, commits, tests, records, lines and orientation. As in Cycles 1 and 2,
  the received form shows no difference larger than the variation between sessions, and **no
  process change is adopted.**
- **Directive rule 5's dimensions, descriptively:**
  - **Accuracy:** tbs-received handoffs had 1 error in 5 (session 47's start time and phase), and
    prose-received ones 0 in 5. The error was in the packet only; the same sender's prose made no
    claim about the start.
  - **Tokens and dollars:** lower for tbs-received sessions in 6 and 7 of 9 pairs.
  - **Time:** split 5/4.
  - **Orientation (the clarification proxy):** slower for tbs-received sessions, in 6 to 8 of 9
    pairs depending on the measure. The tasks confound this, and the larger packet's re-reading
    explains part of the token gap.
  - **Recovery cost:** none recorded for the one error.
  - **Verified throughput:** equal. All 10 sessions passed every gate and were committed.

  n = 10, alternation, one run: none of this separates the form from the task.
- **The integrity monitor found the ledger defect again, larger.** 7 of 10 rows keep only their
  last segment, and 468.6M main-thread tokens (60.8%) are missing for sessions 41 to 50.
  - Sessions 48 to 50 did not end their turn early, and their rows are exact.
  - Fixing the ledger is a runner change, owner item 7. Until then, the transcript reading is the
    one to use, as registered.
- **Standing package:** carry-over doubled, to 37% verbatim lines and 20% unchanged sections
  (medians). A package or a size cap could take out about 22% to 35% of the packet text, which is
  about 0.2% to 0.4% of a session's tokens. Still low priority. Adopting it is a runner change,
  for the owner.
- **Answer to objective 6** ("Does TBS improve its own development communication?"): **no
  improvement is measured.** Cycle 3's packets cost about 2.8 times the prose's characters, about
  1% of session input. Their one error was a more specific claim than the prose made. Nothing in
  these observations favours either form. A test of the question needs the owner options:
  - seeded random assignment of the modes;
  - a TBS size cap equal to the prose cap.
- **Limits:**
  - observational, n = 10, alternation, one run;
  - 7 of 10 ledger rows are partial;
  - C3 has n = 2;
  - the E tally comes from the sessions' own start checks, which are not blind;
  - the standing measure is surface text.
