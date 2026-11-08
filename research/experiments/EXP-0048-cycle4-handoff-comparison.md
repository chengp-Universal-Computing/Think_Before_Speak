# EXP-0048: Cycle 4 self-improvement comparison of runner sessions by handoff mode (observational; EXP-0031's instrument, unchanged)

- Date: 2026-11-05, runner session 64 (Cycle 4). Drafted in testing_verification, from about
  02:35Z, as a git-ignored file (`orchestrator/state/s64/`), so that the release checks ran on
  HEAD with no new file in the tree. Placed in the tree at the start of self_improvement, after
  the release checks ended, as ADR-0006 §9 asks ("registered at the start of self_improvement,
  before any metric is computed"). The time it was placed is under Runs, and its sha256 at that
  time is in `reports/CYCLE_04.md` (Runner session 64), since a file cannot state its own hash.
- Status: **run** by runner session 65 on 2026-11-05, 03:49:16Z to 03:49:38Z, in
  self_improvement, before it wrote either handoff file (Runs); results below. As registered: the
  run is made by the next session (planned: session 65), in self_improvement (before 05:10:58Z),
  before that session writes either handoff file. A run that starts later, but before the run's
  end at 06:51:46Z, is still the registered run, and the record says when it started.
- Why:
  - Directive v3.0 rule 5 asks every cycle to compare natural-language handoffs with TBS handoffs:
    accuracy, semantic fidelity, tokens, time, clarification overhead, recovery cost and verified
    throughput.
  - ADR-0006 §9: rerun EXP-0031's instrument, unchanged, on Cycle 4's sessions; copy the last
    sender's two handoff files with their sha256 when it runs (EXP-0043's practice); add a
    c3-last style case so the last pair is reproducible (§2's allowance). ADR-0006 §4 puts the
    result in the final comparison table as "Cycle 4's rerun".
- **Status of the evidence: observational**, with every caveat of EXP-0022, EXP-0031 and EXP-0043:
  - tasks differ from session to session;
  - modes are assigned by alternation, not at random;
  - n = 10 sessions, from one run.

  No causal claim is possible. Without seeded random modes and a TBS size cap (owner options),
  the result stays descriptive, and no process change is adopted on it (ADR-0006 §9). Cycle 4 is
  the run's last cycle, so a flag can only be passed to the owner.
- Code: every instrument module is unchanged since EXP-0031's registered run. Session 64 hashed
  them at about 02:33Z, and each sha256 begins with the prefix EXP-0043 states:
  - `research/experiments/exp_0022.py`: `63795a0fbd1a4d74646125fda1767fe28080a546e71b469db2476f35b9af5c63`;
  - `exp_0031_stale_check.py`: `230825611524ab6c02e9b7c371d88f394640824a83f4d3e6a880d5815d7fbef0`;
  - `exp_0031_standing.py`: `960b38128d1516ded7a1384cfe17609e7ca64bb37ed395cfc31d0f6f950255dc`;
  - `exp_0031_ledger_check.py`: `5945b3bbacaadc3d43f8524672af594a0866fce1dd401dee456e4f4ff3ca429d`.

  A probe at 02:50:59Z (`orchestrator/state/s64/code_probe.py`, git-ignored) found that
  `exp_0022.py`'s sha256 equals its `research/frozen.json` entry, and that the other three equal
  the `code` hash in EXP-0031's `ledger_check.json`, `stale_check.json` and `standing.json`.
  `git log` shows one commit for each file: `b449e54` for `exp_0022.py` and `cf34404` for the
  other three. The registered analysis uses no new code.
- **New code outside the registered analysis** (session 64's review, R2). `exp_0043_c3_last.py`
  is fixed to session 50 and EXP-0043's folder, so the last-pair case (ADR-0006 §9) needs a new
  driver, `research/experiments/exp_0048_c4_last.py`. It is `exp_0043_c3_last.py` with the
  sender, the folder and the file names changed, plus sender 63's pair (below). Session 64
  drafted it, git-ignored (`orchestrator/state/s64/exp_0048_c4_last.py`, with a draft test). The
  running session places it, with its test, only after the registered run, and records its
  sha256. It is §9's c3-last allowance under ADR-0006 §2, and is listed as such. It computes no
  registered metric: the registered C3 pairs are `results.json`'s. The stale check's resolution
  (below) also needs a read-only probe, recorded with the run.

- **Review before registration.** A fresh read-only Reviewer (general-purpose subagent, brief
  `orchestrator/state/s64/rv_brief.md`, git-ignored; told to compute no metric and to read no
  ledger, session record, transcript or handoff file) checked the first draft from about 02:44Z
  to 02:52Z (463 s, 62 tool uses, 111,103 tokens). It found 11 problems: R1 high (the stale
  check's blind spot, below), R2 to R4 medium (the new driver, sender 63's check, a missing
  last-sender key) and R5 to R11 low. Session 64 checked R1, R6 and R7 against the code and
  answered all 11 in this version, before it was placed. Its findings file is
  `orchestrator/state/s64_rv_findings.md` (git-ignored).

## Pre-registration (drafted 2026-11-05 from about 02:35Z, before any EXP-0048 metric was computed)

**Seen before this registration**, in session 64 (from about 02:29Z):
- **A slip, as in EXP-0043:** a first probe at about 02:30Z, made to find this session's own start,
  printed the run state's start and end times of sessions 61, 62 and 63 (23:19:27Z to 00:27:44Z,
  00:31:39Z to 01:19:06Z and 01:23:01Z to 02:25:08Z), and its last four events (sessions 62 and 63
  integrated and pushed). Those times give the three sessions' wall-clock length, which is close
  to A4. A4 itself is the ledger's `seconds`, which was not read. Nothing below depends on them.
- The ledger's `(cycle, session, mode)` triples for Cycle 4, and its field names. No usage values
  were printed (`orchestrator/state/s64/units_probe.py`, git-ignored, 02:34Z). The run state's
  mode, cycle and `integrated` status for sessions 55 to 63: all were committed.
- Session 63's two handoff files:
  - sizes: `handoff.json` 22,364 bytes, `handoff.md` 10,782 bytes;
  - mtimes: about 02:24Z, inside session 63's run, which ended at 02:25:08Z;
  - sha256: `af36cab7…` and `3684a7ef…` (in full under step 0).

  This session received the prose note (mode nl) as part of its prompt and read it in full. The
  note's size is close to C1 for receiver 64.
- The runner prompt's "Tokens used so far: 1,470,527,567", a total over the whole ledger.
- The instrument's code: `exp_0022.py`'s `pairings`, its C3 rule (lines 445 to 469),
  `cycle_sessions` and `main`; `exp_0031_standing.py`'s `same_mode_pairs` and `delivered`;
  `exp_0043_c3_last.py`'s first 60 lines. And EXP-0043's record in full, its results included.
- From `reports/CYCLE_04.md` at `d550233`: its section headings, which give each session's start
  time; its header (lines 1 to 52); session 63's section in full (lines 927 to 1071), which holds
  receiver 63's start check, an E source, and its Cost bullet; and lines 706 to 717 (session 61)
  and 868 to 881 (session 62), read to check two fact-check findings. The final report's Cycle 4
  section (lines 303 to 429).
- From the run's memory notes, qualitative facts about Cycle 4 sessions: which shell shapes were
  refused; which sessions used subagents; that sessions 56 and 58 built `handoff.json` with a
  helper script in their `orchestrator/state/sNN/` folder; and that session 63 never ended its
  turn before its final reply, so its ledger row should be whole. A directory listing at about
  02:40Z (to reuse session 63's helper) showed `build_handoff.py` in `s62/` and `s63/` too.
- From the review of this draft (below): that the stale check's code cannot see those helpers, so
  its `fresh` field will be false for receivers whose sender used one. The Reviewer named the s56,
  s58, s60 and s62 helpers, for receivers 57, 59, 61 and 63. No stale-check output was computed.

**Not yet computed:**
- every metric: A1 to A5, B1 to B5, C1 to C3 and D1 to D6;
- every per-mode summary and every pair comparison;
- the ledger coverage, the stale check and the standing measure;
- sender 63's C3 pair (below) and the E tally.

**Units.** Every Cycle 4 ledger session at run time (`cycle_sessions(REPO, 4)`). The session that
makes the run has no ledger row until it ends, so it is excluded. If session 65 makes the run, as
planned, the units are sessions 55 to 64 of run `run-976d7098`, with modes received:
- tbs: sessions 55, 57, 59, 61 and 63;
- nl: sessions 56, 58, 60, 62 and 64.

If a later session makes the run, the units are every Cycle 4 ledger session at that time, and the
record says so. Session 55 received session 54's handoff, Cycle 3's last.

**Step 0: the copies (EXP-0037, finding 6; ADR-0006 §9 and §10).**
- **(a) Session 63's pair, already copied.** Session 64 copied `orchestrator/state/handoff.json`
  and `handoff.md` to `orchestrator/state/s64/handoffs/` (git-ignored) before writing anything of
  its own; the `date -u` after the copy printed 02:31:27Z. With this registration they are copied
  to `research/experiments/EXP-0048/handoffs/session_63_handoff.json` and `session_63_handoff.md`.
  Their sha256:
  - json: `af36cab7a0c6f1e86260d8e06ea48dfba1d9eda50218d2a19b4bf0fda7db3ecb`;
  - md: `3684a7efe269fcc507315a2bfbf08e3f254fbd0d8f6d3400d6c8144d91d58552`.
- **(b) The last sender's pair, at run time.** Immediately before the primary command, the running
  session copies the last sender's two files (session 64's, if session 65 runs):
  - `orchestrator/state/handoff.json` to `research/experiments/EXP-0048/handoffs/session_<last>_handoff.json`;
  - `orchestrator/state/handoff.md` to `research/experiments/EXP-0048/handoffs/session_<last>_handoff.md`.

  Their sha256 is recorded with the run. It must equal the instrument's own
  `sources.session_<last>_handoffs`.
- The running session writes its own handoffs only after the run. The driver takes the last
  sender's pair only when both files' mtimes lie between the sender's `started_at` and 120 s after
  its `ended_at` (`exp_0022.py` lines 460 to 469), so a handoff written first drops the pair, as
  EXP-0043's rerun at 15:39:21Z showed.
- **If `sources.session_<last>_handoffs` is missing, or differs from the copies' sha256** (session
  64's review, R4), the instrument has no C3 pair for the last sender. The run is not repeated. The
  registered C3 median then has one pair fewer. The last sender's pair is computed from the copies
  by the same rule and reported beside the instrument's, like sender 63's, deciding nothing, and
  the record says why. The c4-last driver then checks the copies against step 0 (b)'s sha256
  instead of `results.json`.

**Primary analysis: EXP-0022's registered instrument, unchanged.**
- Command: `python3 -m research.experiments.exp_0022 --cycle 4 --out research/experiments/EXP-0048/results.json`.
- Metrics and sources are exactly those of EXP-0022, EXP-0031 and EXP-0043: A1 to A5, B1 to B5,
  C1 to C3 and D1 to D6. B3 for session 55 is measured from session 54's gate count.
- Pairs come from `pairings()`. With sessions 55 to 64 there are nine:
  - P1: (55,56), (57,58), (59,60), (61,62), (63,64);
  - P2: (56,57), (58,59), (60,61), (62,63).
- **Rule (flag only; nothing is adopted).** A metric is flagged only if two things hold:
  - the tbs-received session is on the same side in every pair (a tie or a missing value breaks
    this: `exp_0022.py` lines 312 to 331);
  - the per-mode medians differ by at least 20% of the nl median.

  A flag names a candidate for a randomised test, nothing more. This run has no later cycle, so a
  flag goes to the owner.

**Which token reading decides (ADR-0005 §7, as in EXP-0043).**
- **Total tokens (A1), output tokens (A2) and turns (A5): the transcript reading decides.** It is
  `exp_0031_ledger_check`'s T1 total tokens, T2 output tokens and T3 API messages, under the same
  summaries, pairs and rule (its `transcript_rule`).
- The ledger reading (A1, A2 and A5 in `results.json`) is reported beside it. Where the two
  disagree, the ledger reading decides nothing. Where they agree, both are reported.
- **Dollars (A3) and seconds (A4)** come from the ledger only, because a transcript holds neither
  total. EXP-0031 found the ledger's dollars complete.
- Neither reading counts subagent tokens. The subagent totals the reports give are listed
  descriptively and never used by the rule. D5 already reads the transcript.

**Orientation per mode (ADR-0005 §7).** Reported per mode from `results.json`, under the rule
above: D1 seconds to the first artifact edit, D3 tool calls before it, D4 files read before it, D5
tokens before it, D6 the share of the session before it. D2, seconds to the first experiment
record, is reported too.

**Secondary analyses**, all as in EXP-0031 and EXP-0043 with the code unchanged:
- **Ledger coverage:** `python3 -m research.experiments.exp_0031_ledger_check --cycle 4 --out research/experiments/EXP-0048/ledger_check.json`.
  Registered, as in EXP-0043 (it was descriptive in EXP-0031).
- **The stale check:** `python3 -m research.experiments.exp_0031_stale_check --cycle 4 --out research/experiments/EXP-0048/stale_check.json`.
  It runs on every tbs-received session, with EXP-0031's resolution rule: a packet is fresh if the
  receiver's delivered handoff begins with `# TBS Packet: <intent>` and `<intent>` equals an
  intent the sender passed to `compose`.
  - **A gap in the code, resolved here without changing it** (session 64's review, R1, checked by
    session 64 against the code). `HELPER` (`exp_0031_stale_check.py` line 38) matches only
    helpers directly under `orchestrator/state/`: its class `[\w.-]` has no `/`. And
    `helper_intents` (lines 41 to 56) reads only a literal `INTENT` assignment. Several Cycle 4
    senders composed their packets with a helper in a subfolder, `orchestrator/state/sNN/build_handoff.py`,
    which reads the intent from `orchestrator/state/sNN/intent.txt`. For such a sender the code
    prints `fresh: false` without having seen the intent.
  - **So each `fresh: false` is resolved by this rule.** Suppose the sender's transcript has a shell
    command that ran a Python helper under `orchestrator/state/`, at any depth. Then the intent the
    helper passed is read from that helper as it is at run time: a literal in it, or the file it
    reads the intent from, stripped as the helper strips it. If the sha256 of that text equals the
    row's `delivered_intent_sha256`, the packet is **cleared**. If no such helper, literal or file
    exists, or no hash matches, the packet is **unresolved**, and is reported so, not as stale. A
    packet is **confirmed stale** only if its delivered intent's sha256 equals that of an intent
    an earlier session passed to compose, by the same sources. Each resolution is listed with the
    files and sha256 it used.
- **The standing measure:** `python3 -m research.experiments.exp_0031_standing --cycle 4 --out research/experiments/EXP-0048/standing.json`.
  With sessions 55 to 64, its units are tbs (55,57), (57,59), (59,61), (61,63) and nl (56,58),
  (58,60), (60,62), (62,64). Its reading is the one fixed in EXP-0031.
- **Sender 63's C3 pair (new; descriptive).** Session 64 received sender 63's prose, so the
  instrument has no C3 pair for sender 63 (it builds pairs only from a tbs-received prompt, or
  from the last sender's files on disk). The pair is computed from the copies of step 0 (a) by
  the frozen driver's rule for the last sender (`exp_0022.py` lines 464 to 468): the packet's
  length as `tbs.composer.ConceptPacket.from_json(...).render_markdown()` renders it, against the
  note's length, in characters, and the ratio rounded to 4 places, as `exp_0043_c3_last` does. It
  is checked against step 0 (a)'s two sha256, not against `results.json`, which has no pair for
  sender 63 (session 64's review, R3). It is reported beside the instrument's pairs. The
  registered C3 median is the instrument's alone; the median with sender 63 added is reported as
  well, and decides nothing.
- **Reproduction (ADR-0006 §9 and §2's allowance).** After the run, the running session adds one
  harness case, `EXP-0048/c4-last`, which runs `exp_0048_c4_last`. It recomputes the last
  sender's pair from the committed copies and checks it against `results.json`, as
  `EXP-0043/c3-last` does, and it prints sender 63's pair checked against step 0 (a)'s sha256. The
  case pins both pairs as the record states them. It is followed by the harness and the gates.

**Handoff accuracy, clarification and recovery (E; descriptive, decides nothing),** exactly as in
EXP-0043:
- **Source:** each receiving session's start check in `reports/CYCLE_04.md` (its "Start"
  paragraph, plus its "Handoff check" paragraph where it has one), and corrections a later session
  recorded about the same handoff.
- **E1, errors:** a fact the delivered handoff stated that was false when the receiver read it,
  about the tree, the commits, the run's times or phases, or an earlier result, counted per
  received handoff and listed. An estimate that proved high or low is an estimate miss (E2), not
  an error, and so is a plan larger than one session could finish.
- **Content or form.** Each sender wrote both forms, so an error in the content belongs to the
  sender, not to the form. Each E1 error is classed as one of two kinds:
  - *content*: the same claim is also in the form that was not delivered, where that can be
    checked. That form is the prose note rebuilt from the sender's transcript, the packet the next
    session received, or, for senders 63 and the last sender, the copies of step 0;
  - *form*: only the delivered form has the claim, or the form caused it, for example a cut, a
    stale file or a rendering defect.
- **Clarification overhead.** The runner gives the receiver no channel for asking the sender, so
  it is measured only by proxy: D1 and D3 to D5. **Recovery cost:** what the receiver says it did
  about each E1 error, or "not recorded"; where no token or time figure is recorded, none is
  estimated.

**Validity checks**, as registered in EXP-0043: mode agreement (ledger, run state, prompt);
`prompt_chars` against the transcript; `handoff_invalid` events (whole run state); prose cut at
12,000 characters; stale TBS handoffs; the prose-note rebuild, where delivered; D2 against
"written HH:MMZ" lines; ledger coverage. Two more, which EXP-0043's Results table reported but its
registration did not list, are reported too and are descriptive: transcripts found, and one commit
per session with the trailer mode equal to the ledger's (session 64's review, R8).

**Known instrument limits,** each handled as in EXP-0043:
1. The stale heuristic misses helper scripts, and so does the stale check's own helper reading
   for helpers in a subfolder or with a file-borne intent (above). The resolution rule above
   decides each such case: cleared, unresolved or confirmed stale.
2. `handoff_invalid_events` counts the whole run state, not one cycle; reported as is.
3. The ledger understates re-invoked sessions, so the transcript reading decides tokens and turns.
4. The runner cuts prose handoffs at 12,000 characters and never cuts the TBS rendering; C1 and C2
   measure what was delivered, and the asymmetry is reported with them.
5. The last sender's pair is read from the live state folder; step 0 (b) fixes this.
6. New: the run must come before the running session writes either handoff file (step 0).

No model calls. The run should take seconds (EXP-0043: 1 to 2 s per command, 7 s for the standing
measure).

## Runs

- **Registration.** Placed in the tree at 03:39:57Z on 2026-11-05 by runner session 64,
  after the release checks ended (03:39:29Z), with session 63's two handoff files in
  `EXP-0048/handoffs/`. No metric had been computed.

### The registered run (runner session 65, self_improvement, 03:49:16Z to 03:49:38Z)

Runner session 65's first `date -u` printed 03:48:39Z. Session 64's commit `7384297` was on top,
at the remote-tracking ref, and the tree was clean. Before it wrote anything else, the session ran
step 0 (b) and then the four registered commands, unchanged:

```
mkdir -p research/experiments/EXP-0048/handoffs
cp orchestrator/state/handoff.json research/experiments/EXP-0048/handoffs/session_64_handoff.json
cp orchestrator/state/handoff.md research/experiments/EXP-0048/handoffs/session_64_handoff.md
python3 orchestrator/state/hashes.py <the two files, their copies and session 63's copies>
python3 -m research.experiments.exp_0022 --cycle 4 --out research/experiments/EXP-0048/results.json
python3 -m research.experiments.exp_0031_ledger_check --cycle 4 --out research/experiments/EXP-0048/ledger_check.json
python3 -m research.experiments.exp_0031_stale_check --cycle 4 --out research/experiments/EXP-0048/stale_check.json
python3 -m research.experiments.exp_0031_standing --cycle 4 --out research/experiments/EXP-0048/standing.json
```

- **Step 0 (b).** The copies hash `930865865308d128fd0896c4010966e14ddea78b0a6de30797f81d11739494c9`
  (json, 18,951 bytes) and `3f70139276770a2c039326845e3db4b859b4151411fd74cc33d150c1b4559838`
  (md, 8,464 bytes). The `date -u` after the copy printed 03:48:56Z. Both equal the files on disk
  and `results.json`'s `sources.session_64_handoffs`, so step 0 (b)'s fallback did not apply: C3
  keeps the last sender's pair. Session 63's copies (step 0 (a)) hashed `af36cab7a0c6…` and
  `3684a7efe269…` again.
- **Each command exited 0** (exit markers in `orchestrator/state/s65/run_log.txt`, git-ignored).
  The primary command ran from 03:49:16Z to 03:49:17Z, the ledger check and the stale check to
  03:49:18Z, and the standing measure to 03:49:38Z. There were no model calls.
- **What the run read.** Sessions 55 to 64 of run `run-976d7098`, as registered, at HEAD
  `7384297`, with ledger sha256 `6284130c…`. Every source hash is in the JSON files.
- **Outputs,** with their sha256 at 03:52Z:
  - `results.json` (28,478 bytes): `fd9d5d021b14c70e661db25d0f09132bc1946995439685b9248deefdaea97adc`;
  - `ledger_check.json` (6,326): `ee7cd7ab9ddba0f94871aef59ee4fa5255efa5218dbbec246d856f70ecadd3b0`;
  - `stale_check.json` (4,633): `7a8a5df8f667cd96ed909bdbfe577bde7671a2360dfbe5b2c2af35889fe445c8`;
  - `standing.json` (10,605): `28c615c78425ecf6ef9821944980dc86a820e4e9269ee6add86822c0028e6c84`.

  They hold derived numbers and hashes only. The tables below were printed from them by a
  formatting script (`orchestrator/state/s65/tables.py`, git-ignored, sha256 `22c2bdaf74b8…`),
  which computes nothing new.

### After the run: the stale check's resolution (registered rule; read-only)

The stale check printed `fresh: false` for all 5 tbs-received packets, with `sender_intents` 0 in
each row: four helpers in a subfolder, as the review predicted, and one intent file. Session
64's read-only probe then ran as its handoff said: `python3 orchestrator/state/s64/stale_resolve.py
research/experiments/EXP-0048/stale_check.json` (git-ignored, sha256 `f839b3e94f6a…`; printed by
03:49:53Z). It cleared four rows and left session 55's unresolved. The reason: session 54's helper,
`orchestrator/state/s54_make_handoff.py`, reads its intent from
`orchestrator/state/s54_intent.txt`, a name with a path, and the probe's file pattern takes only a
bare name in the helper's folder. So the registered rule was applied to that file by hand, with a
`python3 -c` that hashed the file's stripped text by `exp_0022.sha256_text`, as the helper strips
it (about 03:50Z).

| Receiver | Sender | The helper the sender ran (sha256) | Where its intent is | sha256 of the intent | Resolution |
|---|---|---|---|---|---|
| 55 | 54 | `orchestrator/state/s54_make_handoff.py` (`9abc608eb205…`) | `orchestrator/state/s54_intent.txt` (file `da6ef09ff58a…`), stripped | `29d3c9c4496d…`, equal | **cleared** (by hand, above) |
| 57 | 56 | `orchestrator/state/s56/build_handoff.py` (`cc72204b4352…`) | an `INTENT` literal in it | `81e88ae73330…`, equal | **cleared** |
| 59 | 58 | `orchestrator/state/s58/build_handoff.py` (`d96062505d36…`) | an `INTENT` literal in it | `0fd230623d7f…`, equal | **cleared** |
| 61 | 60 | `orchestrator/state/s60/build_handoff.py` (`334a7b71555b…`) | `orchestrator/state/s60/intent.txt` (file `1ed4bb862b8a…`), stripped | `5f98a4a94b36…`, equal | **cleared** |
| 63 | 62 | `orchestrator/state/s62/build_handoff.py` (`c69f1000a6c2…`) | `orchestrator/state/s62/intent.txt` (file `83db5b7b2e07…`), stripped | `228b286b200f…`, equal | **cleared** |

- Each "equal" compares with the row's `delivered_intent_sha256` in `stale_check.json`. All five
  packets are cleared, so none is unresolved and none is confirmed stale.
- The helpers and intent files are git-ignored and were read as they are at run time, so their
  hashes are given here.
- The heuristic lists no suspect (`extras.stale_tbs_suspects` in `results.json` is empty).

## Results

### Validity checks

| Check | Result |
|---|---|
| Mode agreement (ledger, run state, prompt) | 10 of 10 |
| `prompt_chars` equals the transcript's prompt | 10 of 10 |
| Transcripts found | 10 of 10 |
| `handoff_invalid` events (whole run state) | 0 |
| Prose cut at 12,000 characters | none. The largest prose delivered was 10,851; TBS renderings, which the runner never cuts, reached 23,600 |
| Stale TBS handoffs | The heuristic lists none. The code printed `fresh: false` for all 5, because it cannot read the intents the senders' helpers passed (four helpers in a subfolder; sender 54's intent in a file); the registered resolution clears all 5 (above) |
| Prose-note rebuild, where delivered | exact in 1 of 1 rebuildable (sender 55). Senders 57, 59, 61 and 63: a shell command may write the file |
| D2 against "written HH:MMZ" lines | not checkable: no first experiment record of a Cycle 4 session has such a line |
| One commit per session, trailer mode equal to the ledger's | 10 of 10 |
| **Ledger coverage** | **holds for 10 of 10 sessions**: none was re-invoked, and each row equals its transcript |

### The ledger and the transcripts (`ledger_check.json`)

| Session | Mode | Re-invocations | Ledger tokens (M) | Transcript tokens (M) | Ledger share | Ledger turns | API messages | USD |
|---|---|---|---|---|---|---|---|---|
| 55 | tbs | 0 | 44.31 | 44.31 | 1.000 | 270 | 168 | 45.05 |
| 56 | nl | 0 | 30.13 | 30.13 | 1.000 | 187 | 119 | 14.82 |
| 57 | tbs | 0 | 42.85 | 42.85 | 1.000 | 249 | 166 | 20.58 |
| 58 | nl | 0 | 48.36 | 48.36 | 1.000 | 270 | 187 | 22.26 |
| 59 | tbs | 0 | 50.80 | 50.80 | 1.000 | 263 | 195 | 19.76 |
| 60 | nl | 0 | 43.50 | 43.50 | 1.000 | 254 | 179 | 18.64 |
| 61 | tbs | 0 | 72.82 | 72.82 | 1.000 | 302 | 213 | 31.66 |
| 62 | nl | 0 | 23.88 | 23.88 | 1.000 | 190 | 123 | 9.81 |
| 63 | tbs | 0 | 45.34 | 45.34 | 1.000 | 276 | 193 | 18.57 |
| 64 | nl | 0 | 52.94 | 52.94 | 1.000 | 276 | 209 | 25.93 |

- **The ledger is whole for Cycle 4.** No session was re-invoked, and every row equals its
  transcript. In Cycle 3, 7 of 10 rows kept only their last segment. From session 48 on, sessions
  kept working while they waited instead of ending their turn, and each Cycle 4 session's own
  report said its row should be whole.
- **The scale.** Sessions 55 to 64 used 454,933,016 main-thread tokens by both readings. Subagents
  are counted in neither (below).
- **Dollars:** USD 227.10 for the ten sessions: 135.63 for the tbs-received ones and 91.48 for the
  nl-received ones.

### The registered rule: C1 and C2 are flagged; nothing else is

The deciding readings are the ones registered: transcript tokens for A1, A2 and A5 (T1 to T3), and
`results.json` for the rest. Pairs are nine: P1 has 5, P2 has 4.

| Metric (reading) | tbs median (mean) | nl median (mean) | P1 tbs lower/higher/tied | P2 tbs lower/higher/tied | Flagged |
|---|---|---|---|---|---|
| T1 total tokens (transcript; decides A1) | 45.34M (51.22M) | 43.50M (39.76M) | 2/3/0 | 0/4/0 | no |
| T2 output tokens (transcript; decides A2) | 194,653 (210,345) | 183,996 (181,506) | 3/2/0 | 1/3/0 | no |
| T3 API messages (transcript; decides A5) | 193 (187) | 179 (163) | 2/3/0 | 0/4/0 | no |
| A1 total tokens (ledger; equal to T1 in every session) | 45,339,062 (51,223,491) | 43,501,289 (39,763,112) | 2/3/0 | 0/4/0 | no |
| A2 output tokens (ledger; equal to T2 in every session) | 194,653 (210,345) | 183,996 (181,506) | 3/2/0 | 1/3/0 | no |
| A5 turns (ledger) | 270 (272) | 254 (235) | 1/3/1 | 1/3/0 | no |
| A3 cost (USD) | 20.6 (27.1) | 18.6 (18.3) | 2/3/0 | 1/3/0 | no |
| A4 seconds | 2,432 (2,946) | 2,846 (3,056) | 3/2/0 | 1/3/0 | no |
| B1 gates passed | 1 (1) | 1 (1) | 0/0/5 | 0/0/4 | no |
| B2 committed | 1 (1) | 1 (1) | 0/0/5 | 0/0/4 | no |
| B3 tests added | 28 (20.4) | 5 (19) | 1/3/1 | 1/2/1 | no |
| B4 experiment records added | 1 (0.8) | 0 (0.2) | 1/3/1 | 0/2/2 | no |
| B5 lines changed | 10,517 (15,996) | 838 (1,382) | 1/4/0 | 0/4/0 | no |
| **C1 handoff characters** | **19,300 (19,195)** | **9,977 (9,628)** | **0/5/0** | **0/4/0** | **yes** |
| **C2 handoff words** | **2,836 (2,842)** | **1,463 (1,395)** | **0/5/0** | **0/4/0** | **yes** |
| D1 seconds to first edit | 347 (331) | 412 (1,198) | 4/1/0 | 2/2/0 | no |
| D2 seconds to first experiment record † | 560 (630) | 456 (456) | 1/1/0 | 0/2/0 | no |
| D3 tool calls before first edit | 37 (45.4) | 60 (102) | 4/1/0 | 3/1/0 | no |
| D4 files read before first edit | 9 (10.2) | 18 (18.8) | 4/1/0 | 2/1/1 | no |
| D5 tokens before first edit | 2,103,233 (2,838,755) | 4,420,115 (13,598,043) | 4/1/0 | 3/1/0 | no |
| D6 share of the session before first edit | 0.098 (0.110) | 0.229 (0.317) | 4/1/0 | 2/2/0 | no |

† Sessions 56, 62 and 64 have no D2 (the instrument found no first experiment record for them),
so D2 compares 2 of the 5 P1 pairs and 2 of the 4 P2 pairs. The ledger and the transcripts agree
in every session, so the registered precedence changes nothing.

- **The two flags are the handoff's size, not a session outcome,** as in Cycles 2 and 3. Each
  sender wrote both forms, and the runner delivered one by alternation. The rendered packet
  delivered was longer than the prose delivered in all 9 pairs:
  - medians: 19,300 against 9,977 characters (1.93 times), and 2,836 against 1,463 words;
  - in Cycle 3 the character medians were 21,283 against 7,642 (2.8 times). The prose grew and the
    packets shrank a little. No delivered prose reached the 12,000-character cap (largest 10,851).

  A flag only names a candidate. Here the candidate is the size gap itself, which the owner
  option in ADR-0005 (a TBS size cap equal to the prose cap) would remove. Cycle 4 is the run's
  last cycle, so the flag goes to the owner.

Per session, from `results.json` and `ledger_check.json`:

| Session | Mode | Transcript tokens (M) | USD | Minutes | Tests added | Handoff chars | To first edit (s) | To first EXP record (s) | Tokens before first edit (k) |
|---|---|---|---|---|---|---|---|---|---|
| 55 | tbs | 44.31 | 45.05 | 40.5 | 29 | 19,600 | 229 | 616 | 1,379 |
| 56 | nl | 30.13 | 14.82 | 30.0 | 18 | 7,041 | 412 | none | 4,420 |
| 57 | tbs | 42.85 | 20.58 | 37.2 | 29 | 16,732 | 347 | 347 | 5,102 |
| 58 | nl | 48.36 | 22.26 | 44.6 | 72 | 10,851 | 111 | 295 | 2,165 |
| 59 | tbs | 50.80 | 19.76 | 37.4 | 16 | 19,300 | 118 | 508 | 2,103 |
| 60 | nl | 43.50 | 18.64 | 57.0 | 5 | 9,491 | 294 | 616 | 3,680 |
| 61 | tbs | 72.82 | 31.66 | 68.3 | 28 | 16,744 | 401 | 1,116 | 2,010 |
| 62 | nl | 23.88 | 9.81 | 47.4 | 0 | 9,977 | 671 | none | 5,578 |
| 63 | tbs | 45.34 | 18.57 | 62.1 | 0 | 23,600 | 560 | 560 | 3,599 |
| 64 | nl | 52.94 | 25.93 | 75.6 | 0 | 10,782 | 4,502 | none | 52,148 |

**Descriptive reading** (none of this is flagged):
- **Throughput.** All 10 sessions passed every gate and were committed.
  - Tests added: median 28 (tbs) against 5 (nl). The tbs-received session added fewer in 2
    pairs, more in 5, and as many in 2.
  - Lines changed: 10,517 against 838, more in 8 of 9 pairs. Session 63's 50,014 lines include
    EXP-0044's held-out run files.
- **Cost.** Transcript tokens: median 45.3M (tbs) against 43.5M (nl), higher for the tbs-received
  session in 7 of 9 pairs. Dollars: USD 20.6 against 18.6, higher in 6 of 9. Session 55's USD
  45.05 lifts the tbs mean.
- **Time.** Sessions ran a median 40.5 minutes (tbs) and 47.4 minutes (nl). The tbs-received
  session was shorter in 4 of 9 pairs.
- **Orientation (ADR-0005 §7).** This time the tbs-received sessions reached their first edit
  sooner, the reverse of Cycle 3:
  - the first artifact edit came sooner in 6 of 9 pairs (median 347 s against 412 s);
  - fewer tool calls came before it in 7 of 9 (37 against 60), fewer files were read in 6 of 9
    (9 against 18), and fewer tokens were spent in 7 of 9 (2.10M against 4.42M).

  Cycle 3 (EXP-0043) had the tbs-received sessions later in 6 of 9 pairs (293 s against 97 s).
  The tasks confound both. Session 64 (nl) changed no tracked file until its release checks had
  ended, as planned, so its first edit came at 4,502 s (D6 0.993); it is in one pair, (63, 64).
  Session 62 (nl) first edited `reports/CYCLE_04.md`, at 671 s.
- **The handoff's share of session input** is 1.1% to 3.6%, from EXP-0022's extra, with every
  row whole this cycle. The medians are 2.5% for the tbs-received sessions and 1.4% for the
  nl-received ones.

### Handoff size: the same sender's two forms (C3)

| Sender | Packet, rendered (chars) | Prose note (chars) | Ratio | Source |
|---|---|---|---|---|
| 64 | 17,546 | 8,460 | 2.07 | both files on disk (the copies in `EXP-0048/handoffs/`); `results.json`, registered |
| 63 | 20,969 | 10,782 | 1.94 | the copies of step 0 (a), checked against step 0 (a)'s two sha256; descriptive, decides nothing |

- **The registered C3 median is 2.07 (n = 1),** sender 64's pair. With sender 63's pair added it
  is 2.01 (n = 2), which decides nothing. Cycle 3's was 3.39 (n = 2), Cycle 2's 1.75 (n = 6) and
  Cycle 1's 1.07.
- **Senders 56, 58, 60 and 62 have no exact rebuild,** because a shell command may write the note.
  Their packets as delivered were 16,732, 19,300, 16,744 and 23,600 characters. No approximate
  rebuild was made.
- So in Cycle 4 a sender's packet was about twice its own note: less than Cycle 3's 3.39, more
  than Cycle 2's 1.75.
- **Both rows are reproducible** from the committed copies (Reproduction, at the end).

### The standing-package measure (`standing.json`)

| Pair | Mode | Later chars | Lines verbatim / near / new | Sections unchanged / changed / new |
|---|---|---|---|---|
| 55 to 57 | tbs | 16,732 | 0.002 / 0.005 / 0.993 | 0.001 / 0.328 / 0.671 |
| 57 to 59 | tbs | 19,300 | 0.002 / 0.004 / 0.994 | 0.001 / 0.306 / 0.693 |
| 59 to 61 | tbs | 16,744 | 0.002 / 0.000 / 0.998 | 0.001 / 0.378 / 0.621 |
| 61 to 63 | tbs | 23,600 | 0.002 / 0.000 / 0.998 | 0.001 / 0.451 / 0.548 |
| 56 to 58 | nl | 10,851 | 0.003 / 0.000 / 0.997 | 0.000 / 0.089 / 0.911 |
| 58 to 60 | nl | 9,491 | 0.009 / 0.079 / 0.912 | 0.000 / 0.531 / 0.469 |
| 60 to 62 | nl | 9,977 | 0.048 / 0.080 / 0.872 | 0.000 / 0.603 / 0.398 |
| 62 to 64 | nl | 10,782 | 0.003 / 0.005 / 0.992 | 0.000 / 0.117 / 0.883 |

- **TBS.**
  - Lines verbatim: median 0.002 (pooled 0.002). Near: 0.002 (0.002). New: 0.996 (0.996).
  - Sections unchanged: median 0.001 (pooled 0.001). Changed: 0.353 (0.372). New: 0.646 (0.628).
  - Carry-over all but vanished. Cycle 3's medians were 0.374 (verbatim lines) and 0.203
    (unchanged sections). What remains is concepts kept by id and rewritten: a third of each
    packet.
- **Prose.** Lines verbatim: median 0.006 (pooled 0.015). Sections changed: 0.324 (0.320); new:
  0.676 (0.680). No prose section repeats unchanged.
- **Reading, by EXP-0031's rules.** A pinned standing package could take out at most about 0.06%
  (unchanged sections, pooled) to 0.2% (verbatim lines, pooled) of the delivered TBS text. In
  Cycle 4 there is nothing for it to save.

### Subagent tokens (descriptive; neither reading counts them)

These come from each session's Cost bullet in `reports/CYCLE_04.md`, which quotes the Agent tool's
completion reports.

| Session | Mode received | Subagent tokens | Subagents |
|---|---|---|---|
| 55 | tbs | 1,291,338 | 8 task authors (1,129,765) and a plan Reviewer (161,573) |
| 56 | nl | 175,824 | a fact-checker |
| 57 | tbs | 267,206 | a code Reviewer (136,829) and the held-back batch's writer (130,377) |
| 58 | nl | 310,557 | two Reviewers (154,291 and 156,266) |
| 59 | tbs | 193,969 | a pipeline Reviewer |
| 60 | nl | 190,682 | the fifth harness Reviewer |
| 61 | tbs | 515,153 | an instrument Reviewer (155,997), two blind readers (106,897 and 111,990) and a fact-checker (140,269) |
| 62 | nl | 0 | none |
| 63 | tbs | 180,067 | a fact-checker |
| 64 | nl | 469,512 | a fact-checker (176,766), the EXP-0048 Reviewer (111,103) and a reader (181,643) |

- Totals: 2,447,733 for the tbs-received sessions and 1,146,575 for the nl-received ones,
  3,594,308 in all. Session 55's 8 authors alone are 1,129,765 of the tbs total. The tasks set
  these numbers, not the handoff.
- **These are the Agent tool's figures, a much smaller measure than the subagents' transcripts.**
  The cost audit this session rebuilt (`orchestrator/token_ledger/cost_state_audit.json`,
  `transcripts.subagent_tokens`) counts 56,594,009 subagent tokens for sessions 55 to 64: 29,206,149
  for the tbs-received sessions and 27,387,860 for the nl-received ones, about 16 times the reported
  figures. That is the complete count less the ledger's, 511,527,025 against 454,933,016 (the final
  report's Costs). The audit's subagent file counts per session equal the subagents listed above.
- Experiment model calls are counted in `call_costs` and in neither reading: EXP-0044's dev run in
  session 59 (32 calls, USD 0.81) and its held-out run in session 63 (264 calls, USD 5.70).

### E: handoff accuracy, clarification and recovery (descriptive; decides nothing)

Sources: each receiver's start check in `reports/CYCLE_04.md` (its Start bullet, and its Handoff
check bullet where it has one), and corrections a later session recorded about the same handoff,
as registered (receiver 62's estimate is measured by session 63's run). Receiver 62's own later
bullet, which replans from measured runs, is cited too; that source is beyond the registration
and descriptive. For the
content-or-form class, the other form was read from session 63's committed copies (step 0 (a)) and
from sender 61's transcript, by a git-ignored probe (`orchestrator/state/s65/e_probe.py`, sha256
`53240563692c…`) that printed where the sender wrote the estimate.

| Receiver | Mode received | Sender | E1 errors | E2 estimate misses | What the receiver recorded |
|---|---|---|---|---|---|
| 55 | tbs | 54 | 0 | 0 | the packet "matched `git log` and the clock" (the start in research_planning, at 18:51:55Z) |
| 56 | nl | 55 | 0 | 0 | the prose "matched `git log` and the clock" ("the packet says the same") |
| 57 | tbs | 56 | 0 | 0 | the packet "matched `git log` and the clock" |
| 58 | nl | 57 | 0 | 0 | no statement about the handoff: the Start bullet names session 57's commit and a clean tree |
| 59 | tbs | 58 | 0 | 0 | no statement about the handoff (the same) |
| 60 | nl | 59 | 0 | 0 | no statement about the handoff (the same) |
| 61 | tbs | 60 | 0 | 0 | no statement about the handoff (the same) |
| 62 | nl | 61 | 0 | **1** | no start statement; later, the held-out chain's "45 to 60 minutes" is replaced, from measured runs, by about 5 minutes of calls before the gold worksheet and 8 to 10 for the receivers |
| 63 | tbs | 62 | 0 | 0 | no statement about the handoff; it skipped the start check, as the handoff said |
| 64 | nl | 63 | 0 | 0 | the prose "matched the tree, the commits and the run's times", and its start estimate held; **one instruction was defective**: the release command's `timeout: 1800000` |

- **Totals.**
  - tbs-received: 0 errors and 0 estimate misses in 5 handoffs;
  - nl-received: 0 errors, 1 estimate miss and 1 defective instruction in 5.
- **Receiver 62's estimate miss** proved high. Session 63 ran the chain from 01:27:46Z to
  01:41:22Z, gold worksheet included, about 14 minutes. **Content:** sender 61 wrote "about 45 to
  60 minutes" into both forms (the probe found it in `orchestrator/state/s61/next_def.txt`, which
  session 61's helper reads for the packet's next-step concept, and in an Edit of `handoff.md`).
- **Receiver 64's defective instruction** is neither an E1 fact nor an E2 estimate by the
  registered definitions, so it is listed on its own. Followed as written, it would have stopped
  the release chain at about 03:00Z, still asleep, before the 03:30:10Z freeze: a background
  command's timeout runs from its launch. **Content:** session 63's committed packet has the same
  `timeout 1800000` in its next-step concept, and its note has it at line 36.
- **Session 65 is not a unit,** but its received packet (session 64's) matched the tree and the
  commits (`7384297` on top, at the remote-tracking ref, tree clean), and its start bound held
  (planned about 03:50Z, at the latest about 04:04Z; the first `date -u` printed 03:48:39Z).
- **Recovery cost.** Session 64 set `timeout: 5400000` before launching the chain, so nothing was
  rerun. Session 62 replanned from measured runs and handed the chain to session 63 as session 61
  had planned. No token or time cost is recorded for either.
- **Six of the ten start checks (receivers 58 to 63) make no statement about the handoff.** A zero
  there means no error was recorded, not that the handoff was checked.
- **Clarification overhead** has only its proxy, the orientation metrics (above).

## Conclusion

- **The registered rule flags C1 and C2 only: the delivered TBS packet was longer than the
  delivered prose in all 9 pairs.**
  - The medians are 19,300 against 9,977 characters, 1.93 times. The same sender's packet was
    2.07 times its prose note (sender 64; 1.94 for sender 63, descriptive). In Cycle 3 the two
    ratios were 2.8 and 3.39.
  - This is a property of the two forms, not a session outcome. The runner caps prose at 12,000
    characters and never caps TBS.
- **No session outcome is flagged under the deciding readings.** That covers tokens, dollars,
  time, gates, commits, tests, records, lines and orientation. As in Cycles 1 to 3, the received
  form shows no difference larger than the variation between sessions, and **no process change is
  adopted.** The run has no later cycle, so the flag is passed to the owner.
- **Directive rule 5's dimensions, descriptively:**
  - **Accuracy:** no E1 error in 10 received handoffs. The one estimate miss and the one defective
    instruction were both in prose-delivered handoffs, and both were in the sender's packet too.
  - **Tokens and dollars:** higher for tbs-received sessions in 7 and 6 of 9 pairs.
  - **Time:** the tbs-received session was shorter in 4 of 9 pairs.
  - **Orientation (the clarification proxy):** faster for tbs-received sessions in 6 to 7 of 9
    pairs, depending on the measure, the reverse of Cycle 3. The tasks confound both cycles.
  - **Recovery cost:** none recorded.
  - **Verified throughput:** equal. All 10 sessions passed every gate and were committed.

  n = 10, alternation, one run: none of this separates the form from the task.
- **The ledger was whole for every Cycle 4 session.** Keeping the turn open while waiting (from
  session 48 on) closed EXP-0031's gap for this cycle. Subagents remain outside both readings:
  56.6M transcript tokens in Cycle 4 by the cost audit (3.59M by the Agent tool's reports). Fixing
  the ledger is still a runner change (ADR-0006's owner list, item 5).
- **Standing package:** carry-over fell to 0.2% of lines verbatim and under 0.1% of sections
  unchanged (medians), so a package has nothing to save.
- **Answer to objective 6** ("Does TBS improve its own development communication?"): **no
  improvement is measured,** in the fourth cycle running. Cycle 4's packets cost about 1.9 times
  the prose's characters (2.5% against 1.4% of session input, medians). Their handoffs had no
  recorded error, and neither had the prose's. A test of the question needs the owner options:
  - seeded random assignment of the modes;
  - a TBS size cap equal to the prose cap.
- **Limits:**
  - observational, n = 10, alternation, one run;
  - C3 has n = 1 registered (n = 2 with sender 63's descriptive pair);
  - the E tally comes from the sessions' own start checks, which are not blind, and six of them
    make no statement about the handoff;
  - the stale resolution needed one step by hand (session 55's row), because the drafted probe
    missed a path-qualified intent file;
  - the standing measure is surface text.

## Reproduction (runner session 65; ADR-0006 §9 and §2's allowance)

- **The driver** `research/experiments/exp_0048_c4_last.py` and its test
  `tests/test_exp_0048_c4_last.py` (5 tests) were placed after the run, from session 64's
  git-ignored drafts in `orchestrator/state/s64/`. Only the docstrings changed, and the test's two
  tuples were filled in: (64, 17546, 8460, 2.074) from `results.json`, and (63, 20969, 10782,
  1.9448) from the driver's first run. `python3 -m research.experiments.exp_0048_c4_last`
  printed, at 03:50:54Z:

  ```
  sender 64: packet 17,546 chars, prose 8,460 chars, ratio 2.07 (2.074)
  packet sha256 930865865308d128fd0896c4010966e14ddea78b0a6de30797f81d11739494c9
  prose sha256 3f70139276770a2c039326845e3db4b859b4151411fd74cc33d150c1b4559838
  results.json: the same pair and the same two sha256
  sender 63: packet 20,969 chars, prose 10,782 chars, ratio 1.94 (1.9448) (descriptive; the instrument has no pair for this sender)
  packet sha256 af36cab7a0c6f1e86260d8e06ea48dfba1d9eda50218d2a19b4bf0fda7db3ecb
  prose sha256 3684a7efe269fcc507315a2bfbf08e3f254fbd0d8f6d3400d6c8144d91d58552
  step 0 (a): the same two sha256
  ```

  The placed driver hashes `af1edb832bf3…` and its test `f7e1fcb42ffe…`.
- **The harness case `EXP-0048/c4-last`** (`research/reproduce/__init__.py`, `REC[48]`) runs the
  driver and compares its stdout with a capture, as `EXP-0043/c3-last` does. Four facts link the
  capture to the C3 table: line 453 (sender 64's row and its source) and line 454 (sender 63's
  row and its step 0 (a) check). The "both files on disk" fact has no number, so
  `tests/test_reproduce.py` lists it in `NUMBER_FREE_FACTS`.
- **The capture** `research/reproduce/expected/EXP-0048_c4-last.txt` (598 bytes; written by
  `python3 -m research.reproduce --capture --only EXP-0048/c4-last` at 03:59:00Z, the same eight
  lines as above) has sha256
  `219d3432fe905dbd0335d5a7fce832e8264bd396266b6bfa1ae34ac6190c2303`. It is frozen in
  `research/frozen.json`, and `tests/test_frozen_registry.py` lists it.
- **The harness, the gates and the mutation run** followed, as ADR-0006 §2 and §7 ask
  (`reports/CYCLE_04.md`, Runner session 65). `python3 -m research.reproduce` (04:08:40Z to
  04:09:54Z) printed 43 cases: 35 match, 6 needs local transcripts and 2 not reproducible, with
  `EXP-0048/c4-last` a match. `python3 -m gates check` passed all 5 gates (`unit_tests` 1,385
  tests OK, skipped=1). `python3 -m research.experiments.exp_0037_mutations` (04:08:34Z to
  04:31:33Z) printed `64 mutations, 64 caught, 0 survived, 0 invalid`; its output is
  `research/experiments/EXP-0037/mutations_s65.txt`. After the fact-check's fixes (below), the
  harness, the gates and the registry checks ran once more on the final tree, 04:32:13Z to
  04:37:16Z, with the same results.
- **A fresh fact-check** of this record's Runs and everything after them (session 65's
  read-only checker, 13 findings) was answered in this file: F1, the subagent measure, under the
  subagent table and in the Conclusion; F4, F7 and F10 in place, with the line counts above the
  C3 table kept, so its lines stay 453 and 454; F8 in E's sources; F13 in the Conclusion.
