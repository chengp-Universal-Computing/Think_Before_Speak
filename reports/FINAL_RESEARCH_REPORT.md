# Final research report: Think Before Speak (TBS)

**Status: complete.** Runner session 56 (Cycle 4 research_planning, 2026-11-04) wrote the Cycles 1
to 3 part, and session 60 updated its harness paragraph. Sessions 62 to 65 wrote the last section,
"Cycle 4", and Cycle 4's rows in Costs; session 65's commit holds the full draft, before the
05:10:58Z due time on 2026-11-05 (ADR-0006 §8). Session 66 brought this status up to date,
answered two fresh fact-checks, and added two marked notes (in Costs and in Owner decisions item
2). Session 67, the run's last, had a fresh checker read the whole report once, answered 10 of
its 12 findings with edits and recorded the other 2, and had two more fresh checkers read its
answers in turn (`reports/CYCLE_04.md`, session 67, lists each answer).
- **Scope.** Cycles 1 to 3 (2026-11-03T06:51:46Z to 2026-11-04T18:51:46Z, run `run-976d7098`) are
  final. Cycle 4 runs to 06:51:46Z on 2026-11-05, and this report gives its results through
  session 65, with the checks of sessions 66 and 67.
- **Checks.**
  - The Cycles 1 to 3 part: session 56 had a fresh fact-checker read it once, and applied its
    findings. ADR-0006 §8's own fact-check of it was run by session 61, with a second fresh
    fact-checker, whose 6 findings were applied (`reports/CYCLE_04.md`, sessions 56 and 61).
    Neither read Costs: its Cycles 1 to 3 figures are checked by `final_report_numbers` (below),
    and session 65's second checker read its "Sessions." paragraph.
  - The "Cycle 4" section, Cycle 4's Costs text and the two Limitations sentences on Cycle 4:
    fresh fact-checkers in sessions 63, 64, 65 (two) and 66 (two). The section's opening lists
    what each covered.
  - The whole report, once, front to back: session 67's fresh checker, for contradictions and
    stale statements, with 12 spot checks against the records, all of which held. A second
    fresh checker read session 67's answers to it (6 problems, all low), and a third read the
    answers to those and the last bullets of session 67's section (5 problems, all low); neither
    found a wrong number, verdict or state. Session 67's answers to the third were read by no
    checker.
- **What is new evidence.** In the Cycles 1 to 3 part, only these:
  - session 55's and session 56's start checks;
  - session 56's rebuilt usage audit;
  - the harness paragraph's Cycle 4 results from sessions 59 and 60: R4's fix, the links, the
    freeze, the fifth review and the 64-mutant run;
  - the Cycle 4 sentences later sessions added to it: Limitations' two (the ledger's whole rows
    in Cycle 4, from EXP-0048; the cost checker's defect, session 65), Costs' second audit
    rebuild and its Cycle 4 tables (session 65), Owner decisions item 2's REV-0009 (session 58),
    session 66's two marked notes (Costs, on session 65's row; Owner decisions item 2, on
    EXP-0044), and session 67's answers to its whole-report check: the harness's count at the
    run's end ("What was verified"), Cycle 4's bullet in "Negative and null results", EXP-0044 in
    Limitations' "Pilots", the two ledger sentences' scope (Limitations, Costs), and two wording
    clarifications (the harness's R4; Q5's and Q6's numbers).

  These are in `reports/CYCLE_04.md`, sessions 55, 56, 58, 59, 60, 63, 65, 66 and 67, in
  EXP-0048 and in `research/candidates/pool.json`.
  Each other statement comes from a cycle report's summary (`reports/CYCLE_01.md`, `CYCLE_02.md`,
  `CYCLE_03.md`) or from the record it cites. Each summary was fact-checked: Cycle 1's by sessions
  14 to 24, Cycle 2's by session 39, with a whole-report read in session 40, and Cycle 3's by
  session 53, with a further read in session 54. The "Cycle 4" section's statements come from
  `reports/CYCLE_04.md` and the records its sessions cite. The Cycles 1 to 3 figures in "Costs"
  were recomputed from the records by `python3 -m research.experiments.final_report_numbers`,
  which also checks them (`tests/test_final_report_numbers.py`); Cycle 4's rows there are that
  script's printout, which nothing checks (Limitations). ADR-0004, ADR-0005 and ADR-0006, the
  plans of Cycles 2 to 4, are all still **proposed**: the owner has not reviewed any of them.

## The question

TBS's premise is to communicate concepts, not just words. Before a message is sent, the meaning
it carries is elicited, pinned down as explicit concepts, and composed into a Concept Packet that
the receiver can verify. The run asked whether that helps: **does a receiver given a TBS packet
act on a message better, or as well at lower cost, than one given natural language?**

- **Cycle 1** tested seven hypotheses (`research/hypotheses/H-0001-tbs-handoffs.md`). Six were
  tested on handoffs, where the receiver also has the thread or a condensed handoff, and H-0005 on
  elicitation. The central one, H-0001, is that a packet handoff is more accurate than prose of
  similar length.
- **Cycle 2** tested the case Cycle 1 left open (ADR-0004): a message that names context the
  receiver has never seen (EXP-0024).
- **Cycle 3** asked whether that result holds on fresh tasks, and whether it survives when a
  model, not the task's author, builds the sender's workspace (EXP-0034).

## What TBS is, as built

- **Version 0.1** (Cycle 1, `tbs/`): concepts with relations and 64-bit content hashes; a
  deterministic elicitor (`det_v1`, the gate's champion) and a model-backed one (opt-in);
  versioned workspaces; a Composer with a one-hop closure that reports what it leaves out;
  markdown and JSON packets, and an opt-in compact rendering. The CLI is `python3 -m tbs`
  (`elicit`, `add`, `answer`, `list`, `compose`, `verify`, `render`).
- **The 0.2 protocol** (Cycle 2; `docs/protocol/tbs-0.2.md`, draft 7): `[[id]]` references, a
  resolver with lexical scope, a budgeted closure, recursive inlining, portable packages, and the
  `tbs.packet/0.2` packet. A receiver's `load` replays the closure, so minimality, breadth-first
  order and budgets are checked on the receiving side. For messages in prose, the mention linker
  v1 (spec §3.4) proposes the concepts the message names. CLI: `compile`, `resolve`, `pack` and
  the 0.2 `verify`. Decisions D1 to D8 and the spec's closure and packet choices run on draft
  defaults that the owner has not reviewed.
- **Renderings:** the 0.2 markdown rendering is the default. Values 0.2, a smaller rendering that
  drops packet metadata by design (ADR-0006 §5), is a named candidate, proposed for promotion and
  waiting for the owner.
- **A Chrome MV3 extension** (`extension/`; `activeTab` and `scripting` only): an "ask the
  assistant to clarify first" action, and the offline checker `det_v2p`. No JavaScript has been
  parsed or run by any session.
- **Research infrastructure:**
  - the 48-hour runner (`orchestrator/`);
  - 5 Trusted Evaluation Gates;
  - the reproduction harness (`python3 -m research.reproduce`);
  - the frozen registry (`research/frozen.json`) and the candidate pool;
  - Reviewer records (`research/review/`);
  - an in-process recovery drill (EXP-0038).

## What was verified

**The yardstick.** ADR-0005 §1 (proposed by session 38, for Cycle 3's results) set three
conditions, and ADR-0006 §1 (session 53) added the harness case to the first. A result counts as
verified only when three things hold:
1. a committed command reproduces it from committed files, and the harness has a case for it;
2. every evaluator it uses was frozen, by recorded sha256, before the data it scores was read;
3. a Reviewer who was not given the Developer's conclusions reproduced it or found no problem.

So a result can meet it only where the harness has a case for it. The harness has cases for
every record from EXP-0023 to EXP-0043 except EXP-0037 (the harness itself) and EXP-0038 (the
drill), and for no Cycle 1 experiment. At Cycle 4's start (session 55's start check, and
session 56's at 19:35:44Z to 19:36:58Z on 2026-11-04, both with `--require-committed`,
`uncommitted inputs: 0`), it ran 41 cases: 33 match, 6 need this machine's local transcripts,
and 2 are not reproducible. (Added by session 67: sessions 63 and 65 then
added the cases EXP-0044/heldout and EXP-0048/c4-last, so at the run's end it runs 43 cases: 35
match, 6 need local transcripts, and 2 are not reproducible, EXP-0031/results and
EXP-0043/results, by session 67's start check. The "Cycle 4" section gives both cases; Cycle
4's other records, EXP-0045 to EXP-0047, have none, so by this yardstick their results are
recorded, not verified.)

Not every row below meets all three conditions. The last column gives what the records say about
the evaluators and the reviews, gaps included.

### Results with a reproduction case

| Result | Records | Harness cases | Evaluators and review |
|---|---|---|---|
| **A closure of the referenced concepts matched full context at less than half the input tokens, on the authors' workspaces** (Q1 yes). With haiku receivers at G0, arm 3 passed 108 of 110 required checks against the full context's 106 of 110 (arm 2), at 0.482 of arm 2's mean input tokens (limit 0.5). **Q2, no form effect:** a prose digest of the same content at arm 3's length did as well (+0.009). The saving comes from what is selected, not from the packet form. **Q3:** no fabrication headroom; no arm fabricated a gap value. 8 held-out tasks. | EXP-0024 (Cycle 2) | EXP-0024/heldout, EXP-0024/dev | Pre-registered. Linker v1 was frozen before any task existed, and the analysis assembly was written before any held-out call (session 33). Its code review found 4 defects and 3 readings. A failure review of all 52 failed checks, which no harness case reproduces, found no wrong value: 21 are checker misses. |
| **On 12 fresh held-out tasks, the author's closure kept full-context success at 0.531 of the input tokens:** Q1 is not replicated, on tokens only. Success was 0.976 against arm 2's 0.963, with no task worse. Net of the prompt overhead the ratio is 0.42. Q1s (sonnet): 0.982 against 0.982, ratio 0.529. **Q5 no, Q6 not matched:** a blind sender's workspace compiled by linker v1 (arm 3S) succeeded 0.378, against 0.982 for a natural-language digest (arm 5). Arm 3S's packets carry 31 of the 82 counted values, and the receivers pass what the packets carry (haiku 62 of the 62 carried results). | EXP-0034 (Cycle 3) | EXP-0034/heldout, EXP-0034/extra, EXP-0034/dev | Pre-registered. The analysis plan, prompts, analysis code and driver part 1 were fixed before any held-out reading. Before that reading, fresh Reviewers found 25 plan issues (6 high), 12 code findings (3 high) and 18 driver findings, and the assembly and reported-apart reviews found 12 (4 high). Afterwards, a fact-checker found 8 problems in the results text. Calls: USD 8.91 of a USD 15 cap. |
| **Linker v1 finds the concepts a message names, but not at the registered precision.** On the authors' workspaces: recall 0.855 and precision 0.890 (EXP-0024 Q4), then recall 0.892 and precision 0.857 (EXP-0034 Q4). It clears the model bar both times, but misses the 0.950 precision bar that the surface rules set. By EXP-0024's failure review, which no harness case reproduces, 28 of arm 3L's 30 omitted values over G0 and G1 trace to linker v1: 20 to missed mentions and 8 to one mislink. On H12 (EXP-0034) it linked none of the message's mentions over the sender's workspace. | EXP-0024, EXP-0034 | EXP-0024/heldout (EXP-0024 Q4), EXP-0034/extra (EXP-0034 Q4) | As the two rows above |
| **Values 0.2 showed no loss at about 22% fewer input tokens** (16% for sender-built packets; Q7, Q7s, Q8 and Q8s yes). Receivers read x0.7773 (haiku) and x0.7756 (sonnet) of the author-packet control's input tokens, and x0.8374 and x0.8360 for the sender-built packets, with no task worse. This reads as no loss at fewer tokens, not as a gain. | EXP-0042 (Cycle 3) | EXP-0042/analysis, EXP-0042/detail | Pre-registered. The driver's code review found 8 findings in version 1, and the same Reviewer's two checks of the fixes found 3 more (F9 to F11, all low). Version 4's fix of F11, about 10 lines, had no Reviewer check; only its two regression tests cover it. Calls: USD 1.74 of a USD 5 cap. |
| **Values 0.2 passed its committed held-back batch** (REV-0007): 0 misses of 149 keep texts, 0 leaks of 141 drop texts, 0 faults. | EXP-0041 | EXP-0041/rev7 | A fresh Reviewer wrote the batch, and the runner committed it before the candidate's first run on it. Caveat: batch scorer version 3 was written after the batch existed, because version 2 stopped on 2 of its 46 items. That diff has had no independent review. REV-0006's 10 findings on values 0.2 are unfixed (F1 high: a line separator inside a marked key or a JSON value forges a line). None occurs on EXP-0039's 62 packets, the ones EXP-0040 measured; EXP-0042's own packets are checked against EXP-0040's stored hashes (EXP-0042 §6). The REV-0007 batch covered U+2028 in keys and values only where its writer knew the expected text (EXP-0041). |
| **Rendering sizes, deterministic.** Of the existing renderings, the 0.2 markdown is the smallest: inlining is a no-op on EXP-0024's tasks, and canonical JSON is x2.03. On the 62 packets of both frozen task sets, values-only is x0.676 and compact x0.927 of the characters, and both keep every required value; values 0.2 is x0.684. | EXP-0036, EXP-0039, EXP-0040 | EXP-0036/sizes, EXP-0036/h02-k6, EXP-0039/sizes, EXP-0040/sizes | Deterministic measures. Values-only 0.1 and compact 0.1 had code reviews (REV-0003 and REV-0004: 8 and 12 findings, all reproduced). |
| **The 0.2 protocol, verified deterministically on draft defaults.** Seeded generators against brute-force oracles, receiver parity, planted faults and hand-written shared cases found real defects that the first tests missed: the intent's references were never read (session 30), a budget defect misread a second reference (session 31), and a pinned-reference gap in spec §4.3 (sessions 31 and 32). Each is fixed or refused by `build`, and each fix has a test. Shared cases for a port: references 46, digests 10 plus 6 rejects, resolver 10 units, linker 27, packets 17 cases with 54 rejects and 2 accepts. | EXP-0023, EXP-0025, EXP-0027 to EXP-0029 | EXP-0023, EXP-0025, EXP-0027/conformance, /mutations, /fingerprint, EXP-0028/mutations, /defect-rate, /cases, EXP-0029/mutations, /sweep, /cases | Independent code reviews found 5 problems in session 31, all fixed, and 5 findings in session 32. Among session 32's, an older intent case is now refused by `build`, and spurious `cycle` flags are left for the owner. The defaults themselves are unreviewed. |
| **The offline checker `det_v2p` equals `det_v2` in Python on 10,220 texts.** Its JavaScript is a line-by-line transcription that has never run. | EXP-0026 | EXP-0026 | The session 29 review found no transcription bug and 2 discrepancies, both fixed. |
### The harness and the drill, which have no case of their own

- **The reproduction harness** (EXP-0037) reruns the deterministic part of each record from
  committed files and compares the output with a committed one. Each run also records the tree
  files its Python processes open, and checks that they are all committed. Its evidence is its own
  tests and its mutation check. That check caught 50 of 50 mutants on session 53's code, and 64
  of 64 on session 60's final code. Four fresh Reviewers found 16, 15, 9 and 7 issues. Their R4
  (the harness's, not the runner's R4 in Owner decisions item 7) was fixed in session 59. Session 60 worked on the loose links of W1 to W3 and W11's last one, and froze
  the last 9 captures, so all 20 are frozen. A fifth Reviewer then found 9 issues in those two sessions' changes, and judged
  W3 and W11's last probe fixed but W1 and W2 only partly. Five were fixed the same session (two of F1's probes still
  pass); four were recorded. Still open: Q2, Q4 and Q7, which are stated limits,
  and parts of the captures that stay unlinked. Among those are the reject reasons' texts, and
  two of them differ from their record.
- **The in-process recovery drill** (EXP-0038) runs the real runner in a temporary repository with
  a fake clock and a stand-in agent, kills it at five points, and resumes it. Every point resumes
  to completion. Its evidence is its own 15 tests and 5 mutants, which are caught. It found runner
  defects that only the owner can fix (Owner decisions).

### Recorded, but not reproduced by the harness (Cycle 1)

Cycle 1's experiments (EXP-0001 to EXP-0022) have committed records, and those that made model
calls (16 of EXP-0003 to EXP-0021; not EXP-0006, EXP-0012 or EXP-0014) have committed per-call rows. None has a harness case, so none
meets the yardstick's first condition. Their results:
- **Elicitation** (EXP-0001, 0005, 0007): `det_v1` beat the frozen v0 control on v1 (dev F1 0.824
  to 0.939, holdout 0.815 to 0.963), on data the same agent wrote. **Model elicitors beat
  `det_v1` on two independent, blind-labelled sets** (H-0005 supported): F1 0.709 and 0.789 on
  v2, and 0.648 and 0.657 on v3 (haiku, opus), against 0.286 and 0.140. The labels are model
  labels.
- **Handoff form, receiver side** (EXP-0003, 0004, 0006, 0008 to 0013): where forms were compared
  (EXP-0003, 0004 and 0008, and EXP-0006's re-score), quiz accuracy is at the ceiling in every
  arm. No prose-only pilot (EXP-0009 to 0011, 0013) found a design that leaves the ceiling.
- **Handoff form, sender side** (EXP-0014 to 0016, 0018, 0019): senders lose values only under
  tight budgets. At natural length every valid handoff carried 37 of 37 scored values (EXP-0018).
- **Cost of the packet form** (EXP-0008, EXP-0015 to EXP-0018, EXP-0022): against a prose digest
  of the same facts, the packet's handoff text is 1.75x the tokens (exploratory, EXP-0008).
- **Elicitation before sending** (EXP-0020, 0021): no better than a plain revision pass, which
  alone adds 1.17 values at the same length (p = 0.0005, replicated).

## Negative and null results

Each is stated in its record and in its cycle's summary.
- **Form had no effect at matched length.** H-0001 is not supported on any stage measured
  (Cycle 1). At 150 words the packet's lead over a note is its rendered length; it does not beat a
  length-matched note (p = 0.72, EXP-0019; H-0007 not supported). In EXP-0024, a prose digest at
  arm 3's length did as well as the packet (Q2, +0.009).
- **The other Cycle 1 hypotheses:** H-0002 (fewer clarifications) is not supported; on blind gold
  every arm asks every required question (EXP-0006, EXP-0008). H-0003's first half holds (the
  packet costs more tokens, EXP-0008); its second half, fewer tokens per verified unit of work,
  has no support and its controlled version was not run. H-0004 (elicitation before composing
  reduces rework) and H-0006 (receivers fail mainly on uncued combination) are not supported
  (EXP-0020, EXP-0021, EXP-0011).
- **EXP-0034's main questions failed.** Q1 missed its token condition (0.531 against 0.5). The
  automated sender path did not carry the values (Q5 no: 0.378 against 0.963; Q6 not matched:
  0.378 against 0.982).
- **Rejected or not adopted candidates:**
  - checker v2 0.2 failed its held-back batch REV-0002 (32 false readings of 36 false items) and
    is `rejected` (EXP-0035);
  - the forbidden-use rule 0.1 read 31 of 94 held-back uses as mentions, all in prose or
    markdown, and was not adopted (EXP-0032);
  - values-only 0.1 failed its held-back batch REV-0005 on one leak (B38) and is `rejected`
    (EXP-0040);
  - the standing package had 9 to 18% headroom and is not supported (EXP-0031).
- **Compact is not the smallest rendering.** Values-only (x0.676) and values 0.2 (x0.684) are
  smaller than compact (x0.927) on the same 62 packets. In Cycle 1, compact cut input by 7.2%, but
  input plus output was flat (+0.6%) and dollars rose ($0.080 against $0.073 for 72 calls,
  EXP-0017).
- **No measured improvement in the sessions' own handoffs** (directive rule 5; EXP-0022,
  EXP-0031, EXP-0043). No session outcome was flagged in any cycle, and no process change was
  adopted. Only handoff size was ever flagged (Cycle 3, C1 and C2). Where one sender wrote both
  forms, the TBS packet grew relative to that sender's prose: a median 1.07 times in Cycle 1 (four
  senders, EXP-0022), 1.75 times in Cycle 2 (six, EXP-0031), and 3.39 times in Cycle 3 (two
  senders, 4.97 and 1.82, EXP-0043's C3). Across Cycle 3's 9 delivered pairs, which set one
  sender's packet against its neighbour's prose, every packet was longer, and the medians were
  21,283 against 7,642 characters (2.8 times, EXP-0043).
- **Two main results are not reproducible:** EXP-0031's and EXP-0043's. Their registered runs read
  handoff files that later sessions overwrote, and EXP-0043's sources also hash the run state.
  EXP-0043/c3-last reproduces the last sender's pair from committed copies.
- **The gate's champion does not transfer.** `det_v1` scores F1 0.9388 on its own v1 set (the
  research champion since Cycle 1), and 0.29 and 0.14 on the two independent sets.
- **Cycle 4's** (added by session 67, from the "Cycle 4" section below). In EXP-0044, linker v2 is
  not better (Q9: success 0.597 against 0.287, but 1.534 times the characters, above the 1.25
  bound, and 26 forbidden matches against 14); Q1r is no, on tokens only; Q5r and Q5v2 are no, and
  Q6r and Q6v2 not matched. EXP-0048 measured no improvement in the sessions' own handoffs, for
  the fourth cycle running, and again flagged only size (C1 and C2). Values 0.3 was not built.

## Limitations

- **Every author, labeller, sender, receiver and Reviewer was a Claude model.** There are no
  human labels, and Reviewer independence is partial: the Developer and the Reviewers share a
  model family.
- **Pilots:** EXP-0024 has 8 held-out tasks and EXP-0034 has 12. Q1's token condition in EXP-0024
  passed by 0.018, and EXP-0034 missed it by 0.031. (Added by session 67: EXP-0044 has 8, and
  haiku's comparisons with arms 2 and 3S rest on 7; its Q1r missed the same condition by 0.071, at
  0.571.)
- **Draft protocol defaults.** D1 to D8 and the spec's closure and packet choices are the
  Developer's draft defaults, unreviewed by the owner.
- **No JavaScript has run.** Sessions have no `node`, and `jsc` needs an approval. The extension's
  behaviour, its owner checklist (`extension/INSTALL.md`) and the JavaScript parity runner wait
  for the owner, so browser compatibility is unverified.
- **The handoff comparisons are observational.** The runner alternates handoff modes by session
  parity rather than at random, the tasks differ between sessions, and there is no size cap on
  TBS handoffs.
- **The ledger misses 49.2% of the tokens of sessions 1 to 54** (Costs): 13.3% of Cycle 1's,
  58.3% of Cycle 2's and 54.1% of Cycle 3's. It keeps only the last result of a session that
  emitted several, as a session that a background notification re-invoked does, and it never
  counts subagents. Its dollars are complete. In Cycle 4 every row of sessions 55 to 64 was whole
  (EXP-0048), and the ledger missed 11.1% of their tokens, the subagents' share (scoped by session
  67: the rows of sessions 65 and later came after EXP-0048, and no check covers them).
- **The cost checker's tests cannot take Cycle 4 rows** (found by session 65, after the freeze).
  ADR-0006 §2 allows no code change for it, and ADR-0006's risk list (line 372) says a defect
  found after the freeze is recorded, not fixed. `final_report_numbers` checks the two cost tables
  for Cycles 1 to 3 only, so Cycle 4's cost rows are its printout, given in tables of their own
  (Costs), and no check covers them.
- **The owner has not reviewed anything.** No file in the repository records an owner decision
  (the "Plan and owner input" sections of `reports/CYCLE_02.md` to `CYCLE_04.md`; Cycle 1's report
  has no such section). The frozen registry is checked by a unit test,
  which a change could edit too, so it is not pinned.

## Costs

**Sessions.** Each session's complete count is its cost state: its main transcript plus its
subagent transcripts (`python3 -m research.experiments.session_usage`, rebuilt by session 56 with
sessions 53 to 55, and by session 65 with sessions 56 to 64; each rebuild left the earlier
entries unchanged). The dollars are the cost state's, which equal each session's ledger row in
every session counted here. The ledger column is what the runner's ledger
(`orchestrator/token_ledger/ledger.jsonl`) holds for the same sessions.

| Cycles | Sessions | Complete count (tokens) | Ledger (tokens) | Missed by the ledger | Dollars |
|---|---|---|---|---|---|
| 1 | 1 to 24 | 319,487,693 | 277,018,043 | 13.3% | $215.50 |
| 2 | 25 to 40 | 647,732,580 | 269,916,810 | 58.3% | $321.38 |
| 3 | 41 to 54 | 1,137,499,442 | 521,599,441 | 54.1% | $455.69 |
| 1 to 3 | 1 to 54 | 2,104,719,715 | 1,068,534,294 | 49.2% | $992.57 |

The ledger alone holds 1,068,534,294 tokens for sessions 1 to 54, 17.8% of the ceiling. That is
the runner's "tokens used so far" at the start of session 55, and the figure its ceiling check
reads.

**Experiment calls** run as separate `claude -p` processes, so they are in neither count. They are
summed from the committed per-call rows (`python3 -m research.experiments.call_costs`). Input
tokens include cache reads and writes, as the drivers recorded them.

| Cycles | Records | Experiments with calls | Calls | Errors | Input tokens | Output tokens | Dollars |
|---|---|---|---|---|---|---|---|
| 1 | EXP-0001 to EXP-0022 | EXP-0003 to EXP-0021 | 1,506 | 0 | 7,538,317 | 4,844,505 | $16.55 |
| 2 | EXP-0023 to EXP-0032 | EXP-0024 | 225 | 0 | 622,785 | 505,264 | $2.07 |
| 3 | EXP-0033 to EXP-0043 | EXP-0034 and EXP-0042 | 585 | 0 | 1,637,173 | 1,102,077 | $10.64 |
| 1 to 3 | EXP-0001 to EXP-0043 | EXP-0003 to EXP-0042 | 2,316 | 0 | 9,798,275 | 6,451,846 | $29.26 |

Smoke runs in EXP-0001 to EXP-0043 add 7 calls and $0.09; they are left out of the totals.

**Total recorded use, sessions 1 to 54 and the calls of EXP-0001 to EXP-0043:** 2,120,969,836 tokens
(35.3% of the 6B soft ceiling) and $1021.84. That is the sessions' complete count plus the
experiment calls' input and output tokens, smoke runs excluded.

**Cycle 4, in tables of its own** (session 65). The two checked tables above stop at Cycle 3,
because the checker's tests cannot take Cycle 4 rows there, a defect found after the freeze:
- `test_the_last_cycle_may_be_given_in_part` inserts a Cycle 4 session row of its own, so a
  committed Cycle 4 row doubles it;
- `REQUIRED` in `final_report_numbers.py` lists cycles 1 to 3 only, so a changed cycle cell in a
  Cycle 4 experiment row would go unnoticed (`test_every_stated_figure_is_checked` fails on it).

Fixing either is a code change, which ADR-0006 §2 does not allow after the freeze, so the defect is
recorded here and in Limitations, not fixed. Each row below is the checker's own printout,
`python3 -m research.experiments.final_report_numbers --sessions 4 "1 to 4" --records "EXP-0044 to
EXP-0048" "EXP-0001 to EXP-0048"`, run at about 04:05Z on the audit rebuilt at about 04:01Z with
sessions 56 to 64. Only the experiment rows' cycle cells were filled in, and the wide row's list
of 20 experiments is written as a range, as the 1-to-3 row's is. The plain check still prints
`consistent` for the tables above. The figures below are not checked by it.

| Cycle 4 | Sessions | Complete count (tokens) | Ledger (tokens) | Missed by the ledger | Dollars |
|---|---|---|---|---|---|
| 4 | 55 to 64 | 511,527,025 | 454,933,016 | 11.1% | $227.10 |
| 1 to 4 | 1 to 64 | 2,616,246,740 | 1,523,467,310 | 41.8% | $1219.68 |

| Cycle 4 | Records | Experiments with calls | Calls | Errors | Input tokens | Output tokens | Dollars |
|---|---|---|---|---|---|---|---|
| 4 | EXP-0044 to EXP-0048 | EXP-0044 | 289 | 5 | 927,713 | 629,432 | $6.52 |
| 1 to 4 | EXP-0001 to EXP-0048 | EXP-0003 to EXP-0044 | 2,605 | 5 | 10,725,988 | 7,081,278 | $35.78 |

- **The ledger in Cycle 4.** Every ledger row of sessions 55 to 64 equals its session's main
  transcript (EXP-0048), so the 11.1% the ledger misses there is the subagents' transcripts
  (scoped by session 67: EXP-0048 covers sessions 55 to 64 only). With Cycle 4 the
  ledger holds 1,523,467,310 tokens for sessions 1 to 64 (25.4% of the ceiling), the runner's
  "tokens used so far" at the start of session 65. Session 65 has no row yet. (Note by session
  66: session 65's row came at its end, 46,990,091 tokens and USD 21.08, and no audit holds it;
  `reports/CYCLE_04.md`, "Cycle 4 summary".)
- **EXP-0044's calls.** `call_costs` counts one call per committed row, so EXP-0044's 289 are its
  rows. 296 calls were made; its 7 receiver retries are inside their rows (EXP-0044's record). Its
  5 errors are the haiku rows on H38 that the API's usage policy refused. EXP-0044 had no smoke
  runs.
- **With Cycle 4,** sessions 1 to 64 and the calls of EXP-0001 to EXP-0048 come to 2,634,054,006
  tokens (43.9% of the 6B soft ceiling) and $1255.46, smoke runs excluded.

- The 6B-token budget is a soft ceiling, not a target (CLAUDE.md, rule 7). The committed code
  has two paths that start a `claude -p` model call besides the runner's own:
  `research/benchmarks/paired_handoff.py` and `tbs/model_elicitor.py`. Both refuse to run with
  `ANTHROPIC_API_KEY` set, so an experiment call could not spend paid API credits.
- The subagent totals quoted in session sections are the Agent tool's reported figures, a smaller
  measure than their transcripts' sums.

## Owner decisions

Sessions must not make these. Each cycle report lists its own (`reports/CYCLE_01.md`: items 1 to
7; `CYCLE_02.md`: items 1 to 9; `CYCLE_03.md`: items 1 to 9), and ADR-0006 adds Cycle 4's. In
short:
1. **The plans:** approve or adjust ADR-0004, ADR-0005 and ADR-0006 (all proposed), and review
   ADR-0003's addenda 2 to 5.
2. **Promotions:** values 0.2 as the rendering receivers get (EXP-0042), or a values 0.3 later;
   linker v2 (built and frozen, EXP-0045; it passed its held-back batch, REV-0009, in session 58), if it
   passes its remaining steps. A `promoted` pool step needs your approval
   reference. (Note by session 66: EXP-0044's held-out test, linker v2's last registered step, found
   it not better by the registered rule, its size and forbidden conditions failing, session 63.
   Its pool entry is still at `preregistered`:
   no session took the `scored` step that its `next` names for after Q9.)
3. **The release:** merging the release candidate into `main`, and any release tag (ADR-0006 §2).
4. **The final push:** after the run, check that the last push reached the remote (runner defect
   E9: a push that fails at the end of the run is never retried).
5. **The ledger fix** (Cycle 1 item 7): the ledger keeps only a session's last result and no
   subagents, and the runner's ceiling check reads it.
6. **Handoff measurement:** seeded random handoff modes instead of alternation, and a size cap on
   TBS handoffs.
7. **Runner defects from the drill** (EXP-0038): R1, R2, R4, R5, E6, E7, E9 and what remains of R3,
   and a SIGKILL drill run outside any session (`docs/INSTALL.md`). Other runner changes: a guard
   that marks a handoff not rewritten since the previous session as stale, whether sessions get
   `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0`, and whether the runner takes a standing package,
   inlining or `tbs.packet/0.2` handoffs (Cycle 1 item 5, Cycle 2 item 9).
8. **The gates and data:** pin the frozen registry, adopt or reject the evaluator rule (ADR-0005
   §3), decide what the elicitation gate protects, and pin the unpinned Cycle 1 and Cycle 2 data.
9. **JavaScript:** allow a local engine for `tests/js/det_v2p_parity.js`, or run the extension
   checklist. Site adapters and publication stay yours.
10. **The spec:** settle D1 to D8 and draft 7's choices, or confirm the draft defaults, including
    the two refused protocol cases (a faithful form for an intent pin to a cut primary, and the
    spurious `cycle` flags).
11. **Smaller items carried from Cycles 2 and 3:** checker v2 0.3's batch rule (EXP-0035), the
    pool's missing step for a second score, whether checker v2 and the forbidden-use rule may be
    second scorers, and `packet02.load` accepting a non-object `attributes` value (`tbs/packet02.py`
    is pinned by EXP-0034).

## How to reproduce

From a clone, with Python 3.11 or later and no installs (`docs/INSTALL.md`):

```console
python3 -m unittest discover -s tests -t .        # the suite
python3 -m gates check                             # the 5 gates on the working tree
python3 -m research.reproduce --require-committed  # every harness case, from committed files
python3 -m research.reproduce --only EXP-0034/heldout
python3 -m research.experiments.final_report_numbers reports/FINAL_RESEARCH_REPORT.md
python3 -m research.install_check --ref HEAD       # the guide's commands in a git archive export
```

- The 6 cases that need local transcripts reproduce only on the machine that ran the sessions
  (`--local`).
- The model-call runs are not repeated by the harness: it rescores their committed rows. Rerunning
  a driver makes new calls, costs dollars, and gives different text.

## Cycle 4

**A draft of the results already settled, by runner session 62 (2026-11-05, before EXP-0044's
held-out run), with EXP-0044's results added by session 63, the release checks by session 64,
and EXP-0048 and Cycle 4's costs by session 65.** Each statement comes from `reports/CYCLE_04.md`,
from the session it names, and from the record that session cites.
- **Fact-checks.** Nine fresh fact-checkers, each read-only:
  - session 63's covered the opening as it then stood, EXP-0044's paragraph and its table row;
  - session 64's covered the rest of the section as it stood at `d550233`: 8 problems, 1 medium
    (F4, the EXP-0046 review's tests) and 7 low, all fixed;
  - session 65's first covered session 65's text: the EXP-0048 paragraph, its table row and the
    sentence before the table, the Costs block on Cycle 4, the two Limitations sentences, the
    opening's "Not yet fact-checked" and "Added in self_improvement" bullets as they then stood,
    the release notes' three new bullets, EXP-0048's record from its Runs on, and
    `reports/CYCLE_04.md`'s session 65 section. 13 problems (F1 high: the record gave the Agent
    tool's subagent figure, 3.59M, as Cycle 4's subagent tokens, which the audit counts at
    56.6M), all answered;
  - session 65's second covered what was still unchecked: the opening as it then stood (session
    64's text and session 65's additions) and the release-candidate paragraph below, the Costs
    "Sessions." paragraph, and the first check's 13 fixes. 5 problems (1 medium, 4 low; no wrong number), all answered;
  - session 66's first covered the second check's fixes (G1 and G2 added the rerun's report, the
    second check's bullet and its cost; G3 to G5 are wording), this bullet list as session 65
    left it, this report's status header, and `reports/CYCLE_04.md`'s summary, then read this
    whole section once more. 19 problems (1 high, 8 medium, 10 low), none a wrong figure in this
    report; the high one, F3, corrected `reports/CYCLE_04.md`'s count of the second check's
    confirmed fixes (11 of 13, not 13). All answered;
  - session 66's second covered those 19 answers, the notes session 66 added with them (in
    Costs, on session 65's ledger row; in Owner decisions item 2, on EXP-0044's verdict and
    linker v2's pool entry) and `reports/CYCLE_04.md`'s session 66 section. 9 problems (1 medium,
    8 low), none a wrong number, verdict or state, all answered;
  - session 67's read the whole report once, front to back, for contradictions and stale
    statements, and spot-checked 12 groups of figures and verdicts against their records, all of
    which held. 12 problems: 3 medium (the harness's case count, 41, and two sentences that gave
    EXP-0048's whole ledger rows as all of Cycle 4's, were stale at the run's end; "Negative and
    null results" had no Cycle 4 result) and 9 low. Ten were answered with edits and two
    recorded (`reports/CYCLE_04.md`, session 67);
  - session 67's second covered those answers, every changed line, and `reports/CYCLE_04.md`'s
    session 67 section. 6 problems, all low, none a wrong number, verdict or state; five
    answered with edits and one recorded;
  - session 67's third covered the answers to the second check, the Scope line's later edit and
    the last bullets of `reports/CYCLE_04.md`'s session 67 section (its files, its cost, the
    final checks and the records manifest). 5 problems, all low, none a wrong number, verdict or
    state; all answered.
- **Not yet fact-checked:** session 67's answers to its third check (`reports/CYCLE_04.md`,
  session 67, lists them). Session 66's answers to its second check were read against their
  sources by session 67, which found no clear error.

Added in self_improvement by session 65 (ADR-0006 §8, §9 and §11): EXP-0048's run, the
comparison table's Cycle 4 rerun row, and Cycle 4's rows in Costs, in tables of their own (Costs
says why).

**The release candidate and the final verified candidate** (ADR-0006 §2; session 64).
- **The release candidate is `d550233`** (`d5502334d0e4c61acd128228e1b58a7f1655948a`), runner
  session 63's commit, which was HEAD at the code freeze, 03:30:10Z. Merging it into `main`, and
  any release tag, are the owner's.
- **Its release checks** ran on it from 03:30:10Z to 03:39:29Z. HEAD was the same before and after
  them, and `git status --short` printed nothing either time. All passed:
  - `research.reproduce --require-committed`, exit 0: 42 cases, 34 match, 6 needs local
    transcripts and 2 not reproducible (EXP-0031/results and EXP-0043/results), and uncommitted
    inputs 0. This reran every harness case on the release candidate (ADR-0006 §4, step 1).
  - `gates check`, exit 0: all 5 gates, with `unit_tests` 1,380 tests OK (skipped=1), and the champion benchmark at
    F1 0.9388.
  - `research.frozen check` (239 entries), `research.pool check` (8 candidates) and
    `research.review check --git` (9 records): each exit 0, with 0 problems.
  - The installation check on `git archive HEAD`, exit 0: 10 of 10 commands match, and the export's suite ran 1,380 tests, OK, with 3 skips, each named.
  - The recovery drill (EXP-0038 version 3), exit 0: all 5 kill points resume, and the known runner defects show as the drill pins them: R1, the rest of R3 and E7, and at the checkpoint_tag point R2 and E6, as in session 62's rehearsal.
- **The final verified candidate** is the release's content, component by component (ADR-0006
  §2):
  - **the protocol** (`tbs.packet/0.2`, the closure, the receiver's replay): verified
    deterministically, on draft defaults (D1 to D8 unreviewed);
  - **the rendering:** the 0.2 markdown rendering is the default. Values 0.2 ships as a named
    candidate, and its promotion (EXP-0042) is the owner's. Values 0.3 was not built;
  - **the linker:** linker v1. Linker v2 ships as a named candidate, which EXP-0044 found not
    better;
  - **the research champion** is still `elicitation_v1` (`det_v1`, F1 0.9388), as
    `orchestrator/checkpoints/champion.json` records it (promoted 2026-11-03T07:09:10Z, at
    `8cf7ffe`). The release checks' benchmark gate measured the same F1.

**Draft of the final comparison table** (ADR-0006 §4, step 2), from committed results only. Its
numbers, except the EXP-0044 row's (from EXP-0044's record, session 63) and the EXP-0048 row's
(from EXP-0048's record, session 65), are copied from the fact-checked Cycles 1 to 3 part of this
report. Q5's pairing (arm 3S
against arm 2: 0.3780 against 0.9634) is from EXP-0034's table of registered questions. A row
without a matching harness case is marked unverified. Every harness case the table names, except
EXP-0048/c4-last (added after the freeze), was rerun on the release candidate by its release
checks (ADR-0006 §4, step 1; the paragraph above). The EXP-0048 row was added by session 65.

| Line | TBS arm | Comparison arm | Numbers | Registered verdict | Harness case |
|---|---|---|---|---|---|
| EXP-0024 Q1 (8 held-out tasks; haiku, G0) | Arm 3: the closure of the referenced concepts, on the authors' workspaces | Arm 2: the full context | 108 of 110 required checks, against 106 of 110; 0.482 of arm 2's mean input tokens (limit 0.5) | Q1 yes | EXP-0024/heldout |
| EXP-0024 Q2 | Arm 3's packet | A prose digest of the same content, at arm 3's length | The digest did as well (+0.009) | No form effect | EXP-0024/heldout |
| EXP-0034 Q1 (12 held-out tasks; haiku) | Arm 3: the author's closure | Arm 2: the full context | Success 0.976 against 0.963, no task worse; 0.531 of the input tokens (0.42 net of the prompt overhead). Sonnet (Q1s): 0.982 against 0.982, ratio 0.529 | Not replicated, on tokens only | EXP-0034/heldout |
| EXP-0034 Q5 | Arm 3S: a blind sender's workspace, compiled by linker v1 | Arm 2: the full context | 0.378 against 0.963 | No | EXP-0034/heldout |
| EXP-0034 Q6 | Arm 3S | Arm 5: a natural-language digest | 0.378 against 0.982 | Not matched | EXP-0034/heldout |
| EXP-0042 Q7, Q7s, Q8, Q8s | The values 0.2 rendering | The same packets in the default markdown rendering: arm 3 (the author's packet) for Q7 and Q7s, arm 3S (the sender-built packet) for Q8 and Q8s (no natural-language arm) | Input tokens x0.7773 (haiku) and x0.7756 (sonnet) of the control's on the author packets, x0.8374 and x0.8360 on the sender-built packets; no task worse | Yes: no loss at fewer tokens | EXP-0042/analysis, EXP-0042/detail |
| EXP-0022 (Cycle 1, four senders) | Each session's TBS handoff packet | The same sender's prose handoff | The packet a median 1.07 times the prose | No outcome flagged | None: unverified |
| EXP-0031 (Cycle 2, six senders) | As above | As above | 1.75 times | No outcome flagged | EXP-0031/results: not reproducible |
| EXP-0043 (Cycle 3, two senders) | As above | As above | 3.39 times (4.97 and 1.82). Over the 9 delivered pairs, which set one sender's packet against its neighbour's prose, medians 21,283 against 7,642 characters (2.8 times) | Only size flagged (C1, C2); no process change | EXP-0043/results: not reproducible. EXP-0043/c3-last reproduces the last sender's pair |
| EXP-0048 (Cycle 4's rerun, ADR-0006 §9; session 65) | As above | As above | 2.07 times for the last sender (64), the registered pair; 1.94 for sender 63, descriptive. Over the 9 delivered pairs, medians 19,300 against 9,977 characters (1.93 times) | Only size flagged (C1, C2); no process change | EXP-0048/c4-last reproduces both pairs; added after the freeze, so the release checks did not run it. The instrument's outputs have no case |
| EXP-0044 (`cross_context_v3`, 8 held-out tasks; haiku; session 63's draft row) | Arm 3: the author's closure. Arm 3S2 (linker v2) against arm 3S (linker v1), on the same sender workspaces | Arm 2: the full context. Arm 5: a natural-language digest | Q1r: 1.000 against 1.000 on 7 tasks, at 0.571 of the input tokens. Q9: 0.597 against 0.287, but 1.534 times the characters (bound 1.25), and 26 forbidden matches in the packets against 14. Q5r and Q5v2: 0.287 and 0.597 against 1.000. Q6r and Q6v2: against arm 5's 0.992 | Q1r: no, on tokens only. Q9: not better (size and forbidden conditions). Q5r and Q5v2: no. Q6r and Q6v2: not matched | EXP-0044/heldout |

**The handoff comparison on Cycle 4's sessions** (directive rule 5; ADR-0006 §9; EXP-0048,
registered by session 64, run by session 65 at 03:49:16Z to 03:49:38Z). EXP-0031's instrument,
unchanged, on sessions 55 to 64 (5 tbs-received, 5 nl-received; 9 pairs). Observational: modes
alternate, tasks differ, n = 10.
- **The registered rule flags only C1 and C2,** the handoff's size: the delivered packet was
  longer than the delivered prose in all 9 pairs (medians 19,300 against 9,977 characters). The
  same sender's packet was 2.07 times its note (sender 64, registered; 1.94 for sender 63,
  descriptive). No session outcome is flagged, and no process change is adopted.
- **Descriptively:** tbs-received sessions reached their first edit sooner in 6 of 9 pairs, with
  fewer tool calls and tokens before it in 7 of 9, the reverse of Cycle 3. They used more tokens
  in 7 of 9 pairs and more dollars in 6 of 9; the tasks confound both. All 10 sessions passed every gate and were committed.
- **Accuracy:** no recorded error in the 10 received handoffs. One estimate miss (receiver 62)
  and one defective instruction (receiver 64, a background timeout that would have stopped the
  release chain) were both in prose-delivered handoffs and in the sender's packet too. Six of the
  ten start checks make no statement about the handoff.
- **The ledger was whole** for all 10 sessions (in Cycle 3, 7 of 10 rows were partial). All 5
  packets were fresh: the stale check's code could not read the intents the senders' helpers
  passed, and the registered resolution cleared each one.
- **Answer to objective 6, for the fourth cycle running: no improvement is measured.** A test
  needs the owner options: seeded random modes and a TBS size cap equal to the prose cap.

**Linker v2, the demonstrated bottleneck** (ADR-0006 §3; EXP-0045, REV-0008 and REV-0009;
sessions 57 and 58).
- **Built on development data only:** EXP-0024's 10 tasks and EXP-0034's 14. Its size bound was
  fixed and hashed before any v2 code: pooled rendered characters at most 1.25 times linker v1's.
  It was frozen at 20:23:31Z.
- **Development numbers, not a test:**
  - carried values rose from 44 to 65 over the 14 blind senders' workspaces, at 1.243 times
    v1's characters;
  - over the authors' workspaces, they rose from 55 to 58 (EXP-0024) and from 57 to 65 (EXP-0034);
  - on the 24 labelled tasks, correct links rose from 87 to 96 and wrong links fell from 23 to 9.
- **The code review (REV-0008)** found 11 issues. None is fixed in the frozen file. Two are high:
  a possessive cut (F1), and heads that take in verbs, so a second concept named in the tail is
  never linked (F2).
- **The held-back batch (REV-0009) passed on its first run.**
  - 38 of 38 items were valid.
  - On the 22 spec items there were no misses, leaks or faults.
  - On the 16 meaning items, correct links were 27 against linker v1's 16, and wrong links 5
    against 24.
  - The batch's writer disclosed a tilt that favours any linker that covers descriptions.
- **Status:** the pool entry took the step `batch_passed`, then `preregistered` for EXP-0044
  (Amendment 4). Promotion is the owner's (ADR-0006 §2). EXP-0044 then found it not better
  (session 63, below), and no pool step records that result.

**`cross_context_v3`, linker v2's held-out test** (ADR-0006 §3; EXP-0044; session 63). This is
session 63's draft. A fresh fact-checker found no problem in it or in its table row: its 5
findings were in the record and in `reports/CYCLE_04.md`, and were fixed there.
- **The run.** The registered chain ran from 01:27:46Z to 01:41:22Z: 264 held-out calls, USD
  5.70, or USD 6.52 with the dev run (cap USD 10).
- **The gold check.** All 62 required checks were confirmed, and none was suspect.
- **Q9: linker v2 is not better** by the registered rule.
  - Arm 3S2's success was 0.597 against arm 3S's 0.287, with no task worse.
  - But its packets were 1.534 times arm 3S's characters, above the 1.25 bound fixed before its
    first measurement.
  - And they matched 26 forbidden checks' patterns against 14, which P18 had expected.
  - Linker v1 stays.
- **EXP-0034's results replicate:**
  - arm 3 matched full context (1.000 against 1.000) at 0.571 of the tokens, so Q1r is no on
    tokens only;
  - the sender-built packets lost to full context and to arm 5's digest (Q5r, Q5v2 no; Q6r and
    Q6v2 not matched).
- **The receivers pass what the packet carries;** the loss is in what it carries. Linker v2
  carries 35 of the 62 values, against v1's 19.
- **Refusals.** The API's usage policy refused 5 of haiku's rows on H38 (details `[bio]`; a seed
  bank's germination tests). They are left out by EXP-0034's rule, so haiku's comparisons with
  arms 2 and 3S rest on 7 tasks, the registered minimum.

**The fidelity properties of the 0.2 renderings** (ADR-0006 §5, step 2; EXP-0046; session 61).
- **The method.** Deterministic, with no model calls. Each rendering's kept fields were hashed
  before any property code existed. The packets were 810 seeded 0.2 packets (27 ingredients, 30
  packets each) and REV-0006's 23 inputs.
- **The two properties.** P1: every kept value appears. P2: a strict reader finds no heading or
  field line the packet does not have there, and every label reads as the right concept.
- **Values 0.2:**
  - P1 holds on all 810 packets, and P2 on all 30 plain packets.
  - Its 331 P2 failures all fall in REV-0006's ten known classes, or in its stated limit. **No new
    failure class was found,** but the ingredients are REV-0003's and REV-0006's own inputs, so
    the search could not find a class outside them.
  - On REV-0006's own 23 inputs, 21 fail P2.
- **The controls:**
  - of the 810 packets, the markdown rendering faults on 30 and fails P2 on 410 of the 780 it
    renders;
  - values 0.1 fails P2 on 19 of the 30 plain packets;
  - compact holds P1 on 780 packets, with 30 faults; its P2 was not checked.
- **The review.** A fresh Reviewer found 8 issues in the instrument. Seven were fixed in its v4,
  six of them with a test of their own; F8's fix is covered only by the test that recomputes
  `results.json`. F5 was fixed in the record. Part of F3 remains a stated limit.

**The wrong-value review** (ADR-0006 §5, step 1; EXP-0047; session 61).
- Two blind readers classed all 32 of EXP-0034 arm 3S's wrong values (16 per receiver) as
  **checker misses**, and agreed on 32 of 32.
- In each artifact, the right value is used. The old or rejected value is mentioned under the
  packet's own "previous" or "rejected" framing, and checker v1's forbidden pattern matches the
  mention. One item is borderline: in haiku H16 r0 r1 the artifact gives the old value a role
  before the change date. Both readers flagged it, and both kept it a checker miss.
- EXP-0034's registered results stand. Its "forbidden kept out" counts understate arm 3S.

**Values 0.3 was not built** (ADR-0006 §5). Session 61 judged that it could not be built, frozen,
reviewed and batch-tested before implementation ended at 01:27:46Z (EXP-0046 §6), so it was not
started. Values 0.2 stays a named candidate, and its promotion (EXP-0042) is the owner's.

**Installation and recovery, as rehearsed before the freeze** (ADR-0006 §6; sessions 55, 59 and
62). These were rehearsals on HEAD `2c925c4`, not the release checks, which reran both on
`d550233` (above).
- **The installation check** (`docs/INSTALL.md`, `research/install_check.py`) ran on
  `git archive HEAD`:
  - 10 of 10 commands match;
  - the export's suite ran 1,380 tests, OK, with 3 skips, each named.
- **The in-process recovery drill** (EXP-0038 version 3): all 5 kill points resume. The known
  runner defects show as the drill pins them: R1, the rest of R3 and E7, and at the
  checkpoint_tag point R2 (Cycle 1's tag is local only) and E6 (Cycle 1's `work_commit` names the
  checkpoint commit).
- **Not run by any session:**
  - the extension's install;
  - the guide's runner drill;
  - any JavaScript, so browser compatibility is unverified.

**The release's version** is `tbs.__version__` `0.2.0rc1` (session 59). `RELEASE_NOTES.md` was
drafted in session 57. Cycle 4's harness work by sessions 59 and 60 is in "The harness and the
drill" above. Session 63 added the case `EXP-0044/heldout`, and session 65 the case
`EXP-0048/c4-last`, after which the mutation check caught 64 of 64 mutants again
(`research/experiments/EXP-0037/mutations_s65.txt`).
