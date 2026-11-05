# EXP-0048: Cycle 4 self-improvement comparison of runner sessions by handoff mode (observational; EXP-0031's instrument, unchanged)

- Date: 2026-11-05, runner session 64 (Cycle 4). Drafted in testing_verification, from about
  02:35Z, as a git-ignored file (`orchestrator/state/s64/`), so that the release checks ran on
  HEAD with no new file in the tree. Placed in the tree at the start of self_improvement, after
  the release checks ended, as ADR-0006 §9 asks ("registered at the start of self_improvement,
  before any metric is computed"). The time it was placed is under Runs, and its sha256 at that
  time is in `reports/CYCLE_04.md` (Runner session 64), since a file cannot state its own hash.
- Status: **registered, not run.** The run is made by the next session (planned: session 65), in
  self_improvement (before 05:10:58Z), before that session writes either handoff file. A run that
  starts later, but before the run's end at 06:51:46Z, is still the registered run, and the record
  says when it started. If no session makes it by then, this record stays "registered, not run".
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
- Not yet run.
