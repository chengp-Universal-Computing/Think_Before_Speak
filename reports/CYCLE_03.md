# Cycle 03 report: Autonomous Research & Self-Improvement

**Status: summary written; the runner's record follows at the boundary.** Cycle 3 runs from
2026-11-04T06:51:46Z to 18:51:46Z (run `run-976d7098`). Its plan is
`research/decisions/ADR-0005-cycle3-plan.md` (proposed), as amended by that ADR's "Review" section
(runner session 39). Each runner session adds a "Runner session N" section below. ADR-0005 §10
asks for the summary to be written once, near the end of the cycle, and checked with a script or a
Reviewer. Runner session 53 wrote the **Cycle 3 summary** from those sections and the records,
through session 52's ledger row, and had it checked (session 53's section). The Cycle 4 plan is
`research/decisions/ADR-0006-cycle4-plan.md` (proposed). Runner session 54, the cycle's last, read
the whole report with two fresh checkers and corrected 9 conflicts with marked notes, none of them
a figure (session 54's section). At the cycle boundary the runner appends its measured record
between `runner:begin` and `runner:end` markers.

## Plan and owner input

- **The plan** is ADR-0005. It is still **proposed** (line 3), and ADR-0004 (Cycle 2) is too. No
  file in the repository records an owner decision.
- **Owner-independent work goes ahead**, in ADR-0005 §10's order: §2 to §4 first (roles, the
  candidate pool, the frozen registry), then §5 (`cross_context_v2`).
- **Owner decisions pending:** Cycle 1's items 1 to 7 (`reports/CYCLE_01.md`), Cycle 2's items 1 to
  9 (`reports/CYCLE_02.md`; "1 to 8" until session 53 corrected it), and ADR-0005's "Owner
  decisions this plan needs" (items 1 to 7).
- **Added in session 42: an acceptance rule for checker v2 0.3's held-back batch** (EXP-0035).
  Each key-form item would get a prose twin, and a false reading would be v2 reading the key form
  when v1 does not read the twin. This separates a renderer's own defects from the check patterns'
  lack of context, which v1 shares. It is a different acceptance rule, proposed after 0.2 failed
  REV-0002, so the Developer does not adopt it alone (directive rule 6). REV-0002's rule and
  outcome stand.
- **Added in session 45** (the first and third need the owner; the second is for the session that
  reruns the instrument):
  - **Runner defects R1 to R5** (EXP-0038). All are runner changes:
    - a kill during gating reuses a session number in the ledger;
    - a kill between creating and pushing a cycle tag leaves the tag local-only for good, and a
      failed tag push is never retried;
    - a kill inside the candidate-branch commit leaves the runner committing on the candidate
      branch for the rest of the run (R3; corrected by sessions 48 and 49, as noted by session 54:
      this was the drill's own, E8, and what remains of it is the summary's owner item 5);
    - a killed runner leaves its agent running as an orphan;
    - the resume pause starts at a heartbeat a whole session old.
  - **The handoff instrument reads its last pair from the live state folder** (EXP-0037, finding
    6). EXP-0031's main result cannot be reproduced, because session 35's handoff files were later
    overwritten. `exp_0022` reads only the last session's pair from disk; every other pair comes
    from the next session's prompt. A hashed copy of the two handoff files, taken when the
    instrument runs, would fix this for the Cycle 3 rerun (ADR-0005 §7). Sessions can take that
    copy themselves; it changes no runner code. (Noted by session 54: session 51 took the copy,
    and EXP-0043/c3-last reproduces the last pair from it, but EXP-0043's main result is still not
    reproducible, because its sources also hash the run state; the summary's Deliverables table.)
  - **The pool has no step for a second score of a `scored` candidate.** linker_v1 was scored
    again by EXP-0034's Q4 (recall 0.892, precision 0.857), and only an end status could record
    that.

## Objectives (`orchestrator/cycles.json`, "3")

| Objective | Where | State |
|---|---|---|
| Research Orchestrator with independent Developer and Reviewer roles | ADR-0005 §2; `research/review/` | Built (session 41): brief template, review records and validator; first reviews REV-0001 and REV-0002. First committed-tier batch run (session 42, EXP-0035). Session 45: fresh Reviewers of the reproduction harness and the recovery drill found 16 and 9 issues, among them three runner defects the drill had missed. Session 46: code reviews REV-0003 and REV-0004 of the two rendering candidates (8 and 12 findings, all reproduced) and a held-back batch REV-0005, scorer written before the batch existed and frozen before any run on it (corrected by session 54 to the record's wording, from "frozen before the batch existed": EXP-0039 says the frozen version 2 was changed while the batch writer was still working) |
| Trusted Evaluation Gates (extend; never weaken) | ADR-0005 §3; `research/frozen.json` | Built (session 41); 137 files since session 44, checked by the `unit_tests` gate; not pinned by the owner |
| Evolutionary research loop with a Candidate Pool | ADR-0005 §4; `research/candidates/pool.json` | Built (session 41). First full step (session 42): checker v2 0.2 failed its held-back batch and is `rejected`; its failures seed 0.3 |
| Paired NL vs TBS communication benchmarks | ADR-0005 §5; `cross_context_v2` | Pre-registered (session 42, EXP-0034): 14 tasks authored blind and frozen; the analysis plan, prompts, analysis code and driver part 1 were fixed before any held-out reading; 25 review findings amended. Run and analysed (sessions 43 and 44): Q1 not replicated on tokens only (ratio 0.531 > 0.5), Q5 no, Q6 not matched (arm 3S 0.378 against arm 5 0.982) |
| Alternative Concept Representations | ADR-0005 §6 | Deterministic step on the four existing renderings (session 42, EXP-0036): inlining is a no-op on EXP-0024's tasks, and canonical JSON is ×2.03 with no loss. Session 46 (EXP-0039): compact and values-only built as pool candidates and frozen. On both frozen task sets (62 packets), values-only is ×0.676 and compact ×0.927 of the characters, and both keep every required value. Both are `reviewed`; values 0.1 shows ids its headings lack on 54 of the 62 packets (REV-0003 F4), so a receiver test waits for a values 0.2 |
| Does TBS improve its own development communication? | ADR-0005 §7 | Run (session 51, EXP-0043): the EXP-0031 instrument, unchanged, on sessions 41 to 50. Only handoff size is flagged (C1, C2); no session outcome is flagged and no process change is adopted |

**Final state at the end of the cycle** (session 53; the rows above are as the sessions wrote
them): Reviewers ran in every session from 41 to 52 except 49 and 50 (among them REV-0001 to
REV-0007, four reviews of the harness and two of the drill; the Process lessons list more); the
frozen registry has 156 entries (session 48); the pool has 7 candidates, and values 0.2 passed its
committed batch REV-0007 (session 48) and EXP-0042's receiver test (session 49), and is proposed
for promotion, which needs the owner. The "Cycle 3 summary" below has the details.

Deliverables:
- **Reproducible research results** (ADR-0005 §9): the reproduction harness, `python3 -m
  research.reproduce` (session 45, EXP-0037). 27 of 27 committed cases reproduce, the three
  local-transcript measurements reproduce on this machine, and EXP-0031's main result is not
  reproducible. Session 46 added a 32nd case, EXP-0039/sizes. **At the end of the cycle:** 41
  cases, 33 match, 6 need local transcripts and 2 are not reproducible, with every input committed
  (session 53's run; the summary's Deliverables table).
- **Checkpoint and recovery** (ADR-0005 §8): the in-process recovery drill (session 45, EXP-0038).
  All five kill points resume to completion, but with runner defects R1 to R5 for the owner. The
  worst is R3: after a kill on the candidate path, the dev branch stops advancing while every push
  reports "verified". **Corrected by sessions 48 and 49:** R3 is the drill's own (E8). Under the
  real restart, what remains of it is an unrecorded failed-gates verdict, whose session number is
  used again (drilled, session 49). By the second review's reading, candidate work after a kill
  that follows the candidate commit also stays unpushed; that kill is not drilled.
- **`reports/CYCLE_03.md`**: this report.

## Cycle 3 summary

Written by runner session 53 (from 16:55Z) from the session sections below and the committed
records, through session 52's ledger row. A session's ledger row is written only when it ends, so
session 53 is not in the figures. Nothing in it is new evidence. Each figure is cited to the
session or experiment that measured it, and the token figures were recomputed by session 53
("Token use"). A fresh fact-checker then checked it against the records, and session 53 applied
all 18 of its findings. Three of them also corrected earlier sections; session 53's section lists
them all. Session 54 then read the whole report and marked its corrections in place, three of them
in this summary (C1, C6 and C7 in session 54's section).

### Deliverables (directive v3.0, Cycle 3)

| Deliverable | State |
|---|---|
| Reproducible research results | **Built, and reviewed four times** (ADR-0005 §9; EXP-0037). `python3 -m research.reproduce` reruns the deterministic part of each record from committed files and compares the output with a committed one. **41 cases: 33 match, 6 need local transcripts, 2 not reproducible** (session 53, 16:55:41Z to 16:56:54Z, with `--require-committed`: `run-time inputs: 279 tree files opened by 33 runs`, `uncommitted inputs: 0`). With `--local`, the 6 transcript cases matched on this machine (session 51, 15:39:07Z, before session 52's harness changes; session 53's rerun is in its section). The 2 not reproducible are EXP-0031's and EXP-0043's main results: their registered runs read handoff files that later sessions overwrote (EXP-0043's sources also hash the run state, which every session changes). EXP-0043/c3-last reproduces the last sender's pair from committed copies (session 52). Four fresh Reviewers (sessions 45, 48, 51 and 52) found 16, 15, 9 and 7 issues. The harness's mutation check caught 46 of 46 mutants on session 52's final code. Session 53 fixed the fourth review's Q1, Q3, Q5 and Q6, each with a test and a mutant; its mutation check then caught 50 of 50 mutants. **Open:** R4 (from the third review), the loose links of W1, W2 and W3 and W11's last one (EXP-0027/mutations' row), the freeze of the captures not yet frozen (session 50's list), and Q2, Q4 and Q7, which session 53 stated as limits. |
| Checkpoint and recovery | **An in-process recovery drill** (ADR-0005 §8; EXP-0038). It runs the real runner in a temporary repository with a fake clock and a stand-in agent, kills it at five points and resumes it. Every point resumes to completion. Since version 3 (session 49) it restarts as `python -m orchestrator run` does, with `ensure_branch`. That showed version 2's worst defect, R3, to be the drill's own (finding E8). 15 drill tests; its 5 mutants are caught (session 51). **Runner defects, for the owner:** R1 (a kill during gating reuses a session number in the ledger), R2 (a kill between tagging and the tag push leaves the cycle tag local-only, and a failed tag push is never retried), R4 (a killed runner leaves its agent running; from the code), R5 (the resume pause starts at a heartbeat a session old), E6 (after a tag kill, cycle 1's `work_commit` names the checkpoint commit), E7 (after a push kill, the cycle report does not count that session as committed), E9 (a push that fails at the end of the run is never retried), and what remains of R3. The killed session's failed-gates verdict is never recorded, and its session number is used again (drilled). By the second review's reading, candidate work after a kill that follows the candidate commit stays unpushed (not drilled). A SIGKILL drill of the runner process needs the runner started outside any session, so it is the owner's. |
| `reports/CYCLE_03.md` | This report. Sessions 41 to 54 each have a section (54 added by session 54, which read the whole report and corrected the conflicts it found with marked notes). |

The research champion is unchanged: `elicitation_v1` F1 0.9388 (commit `8cf7ffe`). No candidate
was promoted. Every session from 41 to 52 passed its gates and was committed, and each push was
read back as verified. Session 43's first push failed with a remote server error (09:52:39Z), and
the runner's retry pushed it. The runner records this in the git-ignored
`orchestrator/state/run_state.json`.

**Tests and experiments** (directive §5, items 5 and 6). The full suite grew from 857 tests
(session 41's final run) to 1180 (session 52's), and to 1183 with session 53's three. Each
session's final run was OK with 1 skipped, and all 5 gates passed in every session's final
checks. The cycle's experiment records are EXP-0033
to EXP-0043 (11 records), and its model calls are EXP-0034's and EXP-0042's ("Token use").

### What Cycle 3 established

| Line | Records | Result |
|---|---|---|
| Developer and Reviewer roles (objective 1) | ADR-0005 §2; `research/review/`; REV-0001 to REV-0007 | **Built in session 41:** a versioned brief template, `tbs.review/0.1` records and a validator (`python3 -m research.review check --git`). A held-back batch counts only if the runner committed it in an earlier session than the candidate's first run on it (the committed tier). Fresh Reviewers found defects in every code, plan, harness and drill review this cycle. Of the three committed held-back batches, two found their candidate's defects and one (REV-0007) found none (Process lessons). Independence is partial: the Developer and the Reviewers are the same model family. |
| Trusted Evaluation Gates (objective 2) | ADR-0005 §3; `research/frozen.json` | **The frozen registry**: 42 files (session 41), 156 entries since session 48, each with its sha256 and the record that states it. `tests/test_frozen_registry.py` checks them inside the unit_tests gate, so an in-place edit of a frozen file fails a gate. The owner has not pinned it, so a change that also edits the test would still pass. No gate, manifest or protected data file was edited. |
| Candidate pool (objective 3) | ADR-0005 §4; `research/candidates/pool.json`; EXP-0035, EXP-0039 to EXP-0042 | **7 candidates, and three committed-tier batches.** Checker v2 0.2 failed REV-0002 (32 false readings of 36 false items) and is `rejected` (session 42). Values-only 0.1 failed REV-0005 on one leak (B38) and is `rejected` (session 47). **Values 0.2 passed REV-0007** (0 misses of 149 keep texts, 0 leaks of 141 drop texts, 0 faults; session 48), was pre-registered and scored by EXP-0042 (sessions 48 and 49), and is **proposed for promotion, pending the owner**. That pass was scored by batch scorer version 3, written after the batch existed because version 2 stopped on 2 of its 46 items; the diff has had no independent review (EXP-0041). Compact 0.1 is `reviewed`; it is not the smallest rendering, so it gets no receiver test. Linker v2 and forbidden-use 0.2 were not built. |
| Paired NL vs TBS benchmark (objective 4) | EXP-0034 (`cross_context_v2`: 14 tasks authored blind, 12 held out; haiku decides, sonnet second) | **Q1 not replicated, on tokens only.** The author's closure (arm 3) kept full-context success (0.976 against arm 2's 0.963, no task worse) at 0.531 of arm 2's input tokens, against the registered 0.5 (EXP-0024: 0.482). Net of the prompt overhead the ratio is 0.42. Q1s (sonnet): 0.982 against 0.982, ratio 0.529. **Q5 no.** A blind sender's workspace compiled by linker v1 (arm 3S) succeeded 0.378. Its packets carry 31 of the 82 counted values, and the receivers pass what the packets carry (haiku 62 of the 62 carried results, sonnet 61 of 62). **Q6 not matched:** the natural-language digest (arm 5) succeeded 0.982 against arm 3S's 0.378. **Q4**, on the authors' workspaces: linker v1 recall 0.892, precision 0.857. It clears the model bar, but does not beat the surface rules, whose precision bar is 0.95. **The bottleneck is linking the message's descriptions to a blind sender's concept names**; on H12 linker v1 linked none. The digest keeps out fewer superseded or distractor values than the closure (80 against 111 of 144 on haiku; reported only). EXP-0034's calls cost USD 8.91 of its USD 15 cap. |
| Alternative representations (objective 5) | EXP-0036, EXP-0039 to EXP-0042 | **Of the existing renderings, the 0.2 markdown is the smallest:** inlining is a no-op on EXP-0024's tasks, and canonical JSON is x2.03 (EXP-0036). **New candidates, on the 62 packets of both frozen task sets:** values-only x0.676 and compact x0.927 of the characters, both keeping every required value (EXP-0039); values 0.2 x0.684 (EXP-0040). **EXP-0042, pre-registered: values 0.2 sent to receivers answers yes to Q7, Q7s, Q8 and Q8s.** Input tokens were x0.7773 (haiku) and x0.7756 (sonnet) of the author-packet control, and x0.8374 and x0.8360 for the sender-built packets, with no task worse. It reads as no loss at about 22% fewer input tokens (16% for sender-built packets), not as a gain. EXP-0042's calls cost USD 1.74 of its USD 5 cap. REV-0006's 10 findings stand (F1 high); none occurs on these packets. |
| Self-improvement (objective 6) | EXP-0043 (sessions 41 to 50, 9 pairs) | **Only handoff size is flagged (C1, C2); no session outcome is, and no process change is adopted.** The delivered packet was longer than the delivered prose in all 9 pairs (median 21,283 against 7,642 characters). Transcript tokens were lower for tbs-received sessions in 6 of 9 pairs, dollars in 7, and time split 5/4. Orientation was slower for tbs-received sessions in 6 to 8 of 9 pairs (first edit at a median 293 s against 97 s), which the tasks confound. Accuracy: 1 error in the 5 tbs-received handoffs, 0 in the 5 prose ones. A real test needs seeded random modes and a TBS size cap (owner). |

### Process lessons

- **Independent review found defects in every code, plan, harness and drill review this cycle,**
  and the code reviews found them after the session's own tests had passed. Session 41's
  validator review found a path to `promoted` with a made-up commit (15 defects). Session 42's
  plan review found 25 issues (6 high) and its code review 12 (3 high), all before any held-out
  reading. Session 43's three driver reviews found 18 findings, and the
  second pass found a high defect in the first pass's fix. Session 44's assembly and
  reported-apart reviews found 12 (4 high), and a fact-checker 8 problems in the results text. The
  harness reviews found 16, 15, 9 and 7.
- **Committed held-back batches decided where self-tests could not.** Of three committed-tier
  batches, two rejected their candidate and one passed (REV-0002, REV-0005, REV-0007). The frozen
  batch scorer stopped on REV-0007's batch, so its version 3 was written after the batch existed.
  The record says so, and that diff has had no independent review (EXP-0041).
- **Analysis fixed before data held again.** EXP-0034's analysis code, its assembly and its
  reported-apart parts were written, reviewed and frozen before the first held-out reading
  (sessions 42 to 44). EXP-0024's assembly had also been written before its held-out calls
  (EXP-0024 line 680).
- **Ending the turn to wait truncates the ledger row; not ending it keeps the row whole.** Sessions
  41 to 47 ended their turns before their final reply, and their rows keep only their last
  segment: 41 to 44 and 47 to wait, and 45 and 46 once, when their work was done, with background
  timers still running that re-invoked them (corrected by session 54, from "ended their turns to
  wait"; sessions 45's and 46's sections). Sessions 48 to 52 did not, and each row equals its whole
  main transcript; they miss only their subagents (EXP-0043; "Token use").
- **A mutation check needs a control.** In session 51, one failing test would have made every
  mutant count as caught (the third review's R9). Since session 52 the check runs the unmutated
  copy first and stops if it fails.
- **Handoffs listed more work than one session could do** (sessions 50, 51 and 52). The next start
  is given as a bound, since a session starts when the previous one ends.

### Failed, unverified or still open

- **The owner has not reviewed anything this cycle.** ADR-0004 and ADR-0005 are still proposed
  (line 3), and no file records an owner decision.
- **EXP-0034's main questions failed.** Q1 missed its token condition (0.531 against 0.5), and the
  automated sender path (Q5, Q6) did not carry the values. Each verdict rests on 12 held-out tasks
  whose authors, labeller and receivers are all Claude models.
- **Not built:** linker v2 (ADR-0005 §10's last priority), forbidden-use 0.2, checker v2 0.3 and
  values 0.3 (each in its pool entry's `next`).
- **Values 0.2 waits for the owner.** REV-0006's 10 findings are unfixed (F1 high).
- **Not reproducible:** EXP-0031's and EXP-0043's main results.
- **Harness, still open** (EXP-0037/review.md): R4, the loose links of W1, W2 and W3 and W11's
  last one, the freeze of the captures not yet frozen, and Q2, Q4 and Q7 as stated limits. Session
  53 fixed Q1, Q3, Q5 and Q6.
- **Drill:** the runner defects above are runner changes, and the SIGKILL drill is the owner's.
  Also still open in the drill itself (added by session 54; `EXP-0038/review.md`, "Still not
  changed", after session 51): the second review's E4 and E5 (both low), and the kill after the
  candidate commit, which is not drilled.
- **Carried from Cycle 2:** no JavaScript has run, and the extension checklist has not been run.
- **Found in Cycle 3:** `packet02.load` accepts a non-object `attributes` value, and
  `render_markdown` then raises (session 48; moved out of the bullet above by session 54, since
  owner item 9 lists it among the items added in Cycle 3).
- **The ledger misses most of Cycle 3's tokens** (below).

### Token use

Recomputed by session 53: `python3 -m research.experiments.session_usage --out
orchestrator/token_ledger/cost_state_audit.json` (52 sessions, `consistent`; the 37 earlier entries
are unchanged, and sessions 38 to 52 were added), and `python3 -m research.experiments.call_costs`
(`audit: clean`).
- **Ledger, sessions 41 to 52:** 436,773,733 tokens and $401.50.
- **Complete count** (each session's cost state, which equals its main transcript plus its subagent
  transcripts in all 12 sessions): **1,000,860,441 tokens**, of which subagent transcripts hold
  95,536,401. The dollars equal the ledger's, $401.50.
  - **The ledger misses 564,086,708 tokens, 56.4% of those of sessions 41 to 52** (Cycle 2's
    sessions 25 to 40, by the same audit: 58.3%).
  - Sessions 41 to 47 were re-invoked by background notifications. Their rows keep only the last
    1 to 5 of 122 to 308 messages, so 468,550,307 main-transcript tokens are missing: 97.9% of
    those sessions' main transcripts, and 51.8% of the main transcripts of sessions 41 to 52.
  - Sessions 48 to 52 never ended their turn early, so their rows equal their main transcripts.
    Sessions 49 and 50 ran no subagent and are exact.
  - The subagent figures quoted in session sections are the Agent tool's reported totals, a
    smaller measure than their transcripts' sums.
- **Run through session 52:** the ledger says 983,708,586 tokens (16.4% of the 6B soft ceiling;
  the runner's "tokens used so far"). The complete count is 1,968,080,714 (32.8%), and $938.38.
- **Experiment calls** are outside both counts. Cycle 3's are EXP-0034's 393 calls (USD 8.91) and
  EXP-0042's 192 (USD 1.74), 585 calls in all with 0 errors, USD 10.64. All experiments together:
  2,316 calls with 0 errors, 9,798,275 input and 6,451,846 output tokens, USD 29.26 (smoke runs
  apart: 7 calls, USD 0.09).
- **Total recorded use through session 52:** 1,984,330,835 tokens (33.1% of the ceiling) and
  $967.64 (938.381533 + 29.26308305): the sessions' complete count plus the experiment calls,
  excluding smoke runs.

### Owner decisions pending

Sessions must not make these. Cycle 1's items 1 to 7 (`reports/CYCLE_01.md`), Cycle 2's items 1 to
9 (`reports/CYCLE_02.md`) and ADR-0005's "Owner decisions this plan needs" are still open. Added or
sharpened in Cycle 3:
1. **The plans.** Approve or adjust ADR-0004 and ADR-0005 (still proposed) and ADR-0006, the
   Cycle 4 plan (proposed by session 53). ADR-0006 also lists what Cycle 4 adds: the release
   (merging into `main`, a tag), and checking the final push after the run (runner defect E9).
2. **Values 0.2's promotion** (EXP-0042), as the rendering receivers get. A `promoted` pool step
   needs your approval reference. Or wait for values 0.3, which would fix REV-0006's findings.
   Its batch pass was scored by batch scorer version 3, written after the batch existed; that diff
   has had no independent review (EXP-0041).
3. **The ledger fix** (Cycle 1 item 7). EXP-0043 found 468.6M main-thread tokens (60.8%) missing
   for sessions 41 to 50; with subagents the ledger misses 543.6M of their tokens (session 53's
   audit). It misses 56.4% of sessions 41 to 52's tokens.
4. **Handoff measurement:** seeded random handoff modes and a TBS size cap (EXP-0043).
5. **Runner defects from the drill** (EXP-0038): R1, R2, R4, R5, E6, E7, E9 and what remains of
   R3. Also, a SIGKILL drill run outside any session.
6. **The gates:** pin the frozen registry (156 entries) and adopt or reject the evaluator rule
   (ADR-0005 §3).
7. **Checker v2 0.3's batch rule** (session 42, EXP-0035): prose twins would separate a
   renderer's defects from the check patterns' lack of context. That is a different acceptance
   rule, so it is yours (directive rule 6).
8. **The pool has no step for a second score of a `scored` candidate** (session 45).
9. **`packet02.load` accepts a non-object `attributes` value** (session 48). `tbs/packet02.py` is
   pinned by EXP-0034.

### Next-cycle priorities (directive §5, item 10)

Cycle 4's plan is `research/decisions/ADR-0006-cycle4-plan.md` (proposed). A fresh Reviewer
checked it, and its "Review" section lists the 22 findings and how each was applied. Its
priorities, in order:
1. The release checks on a release candidate frozen at 03:30:10Z, and `docs/INSTALL.md` with its
   check from a clean export.
2. `reports/FINAL_RESEARCH_REPORT.md` and `reports/CYCLE_04.md`.
3. The EXP-0031 instrument on Cycle 4, and a final comparison table from committed results.
4. Regressions, the known harness defects, and a manifest of the git-ignored records the results
   rest on.
5. The fidelity search (EXP-0034's wrong values, rendering properties), with values 0.3.
6. Linker v2, measured against the carried-value count with size and mislink terms.
7. `cross_context_v3` (8 blind tasks, only if its authors start by 19:45Z), and a release-pipeline
   batch.

## Runner session 41 (research_planning, from 06:52:07Z)

*Written during the session; the final paragraph lists the checks run before it ended.*

**Start.** The tree was clean at `d88f5fd`, the runner's Cycle 2 checkpoint, tagged
`tbs-cycle-02`; the local remote-tracking ref `origin/dev/tbs-autonomous-research` is at the same
commit, and the runner's record says the work commit was pushed and read back. The runner's
`runner:begin/end` block is in `reports/CYCLE_02.md`. The handoff (session 40's packet) matched
the last work commit, `6166f40`. No owner input.

**Built: ADR-0005 §2 to §4**, deterministic and standard library only. The full account, with
commands and outputs, is `research/experiments/EXP-0033-research-loop-base.md`.
- **Frozen registry (§3).** `research/frozen.json`, 42 files with their sha256 and the records
  that state each hash. `python3 -m research.frozen check` and `tests/test_frozen_registry.py`
  (13 tests) check every hash and every cited record, and the test pins the path list and the
  EXP-0024 packet fingerprint (EXP-0027's six lines). Only EXP-0024's `runs/dev.json` and
  `runs/digests_dev.json` have no record stating a hash; they are listed at today's hash with a
  note.
- **Review records (§2).** `research/review/BRIEF.md` (a versioned brief template), filled briefs
  in `research/review/briefs/`, `tbs.review/0.1` records in `research/review/records/`, and
  `python3 -m research.review check [--git]`. **The held-back batch rule:** only a batch committed
  by the runner in an earlier session than the candidate's first run on it counts toward
  `batch_passed` (the `committed` tier). It is verified against git by `python3 -m research.review
  check --git`, and by `python3 -m research.pool check`, which always runs the git check. A hash
  and time recorded in the same session (EXP-0032's practice) is kept as a record but never counts.
- **Candidate pool (§4).** `research/candidates/pool.json` and `python3 -m research.pool check`.
  Each candidate is admitted with the records it rests on: checker v2 0.1 retired, checker v2 0.2
  frozen (since moved to `reviewed`, below), forbidden-use 0.1 rejected, and linker v1 scored.
- **A batch scorer** for checker v2 (`research/review/batch_score.py`), written before its batch
  existed and tested on synthetic batches only.
- **`cross_context_v2`'s task check** (`research/benchmarks/cross_context_v2.py`): v1's frozen
  validator with v1's realised sizes (1,800 to 2,100 context words, exactly 5 defined referents),
  and a **draft** author brief, `research/experiments/EXP-0034/author_brief_template.md`, which
  differs from EXP-0024's in those two rules and the check command only. Not frozen: session 42
  freezes it with the pre-registration. A committed brief generator
  (`research/experiments/exp_0034_briefs.py`) carries a **draft** plan of 2 dev and 12 held-out
  domains, none from earlier tasks.

**Reviewers on checker v2 0.2** (ADR-0005 §2; the Review's item 2 asks for a code review before §5
is registered). Two fresh subagents were launched at 06:58Z, each given only its filled brief,
the candidate and its spec, not EXP-0030 or any conclusion.
- **REV-0001, a code review** (187,650 tokens, 40 tool uses, 1,035 s), found **14 defects: 10
  false readings (3 high), 1 contract breach, 2 robustness faults and 1 miss.** On each false
  reading 0.2 reads a value the text does not state, and v1 does not read it. Examples: a `unit:
  days` field pairs with an unrelated count when the real value is `TODO`; deleting flag lines
  joins runs, so a flagged gap gets a value; comments and examples are rendered; a level number
  becomes a duration; `gb` the country reads as gigabytes. The Developer reproduced every finding
  with a committed script (`python3 -m research.experiments.exp_0033_rev1_repro`) before recording
  it. None is fixed: 0.2 is frozen, and a fix is a 0.3. The property "views only add matches" held
  (0 regressions in the Reviewer's 90,000 differential check runs). The pool now has checker v2
  0.2 as `reviewed`, with these findings. EXP-0030's in-sample audit could not have found them.
- **REV-0002, a held-back batch** (147,463 tokens, 912.9 s). It has 60 items, 36 of them
  tempting a view into a reading the text does not state. The batch was hashed at 07:13:46Z
  (`e8bed887…`), and the Developer has not read it. It is **not run in this session**. The runner
  commits it at the end of session 41, and a later session runs the committed scorer on it. That
  makes it the first batch in the `committed` tier.
  - The writer found a flaw in the pass rule the Developer wrote: it counts a forbidden check's
    designed firing on a superseded key-form value as a false reading. The batch has one such
    item. The rule stands for this batch, and that item will also be reported apart.

**A code review of the new validators** (a third fresh subagent: 141,972 tokens, 665 s) found
**15 defects, 1 high, 4 medium and 10 low**, after the session's own 48 tests had passed.
- **The high one:** the pool counted a `committed` batch toward `batch_passed`, and so toward
  `promoted`, without checking its commit. A made-up commit reached `promoted`.
- **The medium ones:**
  - a pre-registration could be any file holding the hash, such as the pool itself;
  - a batch outcome was not tied to its result file;
  - a control exception let a false reading pass;
  - the scorer hashed one file and scored another.
- **The Developer reproduced all 15**, by rerunning the Reviewer's probes on the unchanged code,
  and then fixed each one. `tests/test_loop_validator_review.py` holds every case as a regression
  test. The fixes were then given a second-pass review (below).
- **The batch scorer's fixes came after REV-0002's batch was written, but before any run.** They
  do not change the pass rule, and the batch is unread.
- **The lesson holds again:** the session's own planted-fault tests passed, and an independent
  code review still found a promotion path. That is what the review protocol is for.
- **A second-pass review of the fixes** (a fourth fresh subagent: 113,826 tokens, 544 s,
  launched at 07:27:40Z) found that **all 15 fixes hold**. It found **14 residual defects, 4 of
  them medium**, mostly in the batch scorer and in how its result is checked. The most important
  for session 42: `--out` was used only after scoring, so a bad path would have spent the batch's
  one first run with no result. Now `--out` is checked before scoring and is never overwritten.
  - The Developer reproduced all 14 by rerunning its probes on the unchanged code, and fixed 12
    of them. W3 (a bare `except:` could swallow the hard stop) is documented, not fixed: the real
    candidate has no `except` at all. W10's old-file case is documented too: a fix file's newness
    cannot be checked without history.
  - `tests/test_loop_validator_review2.py` holds the cases. All 133 validator tests pass.
  - The pass-rule truth table still matches (16 cases, 0 mismatches).
  - The second-round fixes have not been reviewed again.

**Cost.** Four Reviewer subagents, whose tokens the ledger never holds: 187,650 for REV-0001,
147,463 for REV-0002, 141,972 for the validator review and 113,826 for the second pass, so
590,911 in all. There were no
receiver or experiment model calls. The session kept working while the first three ran. It ended
its turn once, at about 07:31Z, to wait for the second pass, with timers of under 10 minutes
running, so its ledger row may be partial (owner item 7).

**Checks before the session ended.**
- After the first-round fixes, the full suite ran 810 tests, OK (1 skipped), and
  `python3 -m gates check` passed all 5 gates (07:26:36Z to 07:28:49Z).
- **On the final code,** after the second-round fixes, the suite ran 857 tests, OK (1 skipped),
  in 66.3 s. All 5 gates passed: evaluator_integrity, no_secrets, file_size, unit_tests and
  benchmark_non_regression (07:38:51Z to 07:41:05Z).
- No tracked file changed. Every change is a new file, so no frozen file, gate file or protected
  data was touched (`git status --short`, `git diff --stat`).
- `python3 -m research.frozen check`, `python3 -m research.pool check` and
  `python3 -m research.review check --git` each printed `ok`.
- `python3 -m research.experiments.handoff_fresh` printed `ok (fresh)` for both handoff forms.

## Runner session 42 (research_planning, from 07:42:56Z)

*Written during the session; the final paragraph lists the checks run before it ended.*

**Start.** The tree was clean at `7c37c3c`, session 41's commit. The handoff (prose) matched it.
No owner input: ADR-0004 and ADR-0005 line 3 still say "proposed".

**REV-0002's held-back batch: the first `committed`-tier run. Checker v2 0.2 fails.** The full
account is `research/experiments/EXP-0035-rev0002-batch-result.md`.
- **Before the run.** The batch's commit (`7c37c3c`, 07:42:51Z) was named in the record and
  verified with `python3 -m research.review check --git` at 07:43:30Z.
- **The run.** The committed scorer then ran once, scored at 07:43:32Z. The Developer opened the
  batch only after the run.
- **Outcome by the fixed rule: failed.**
  - **32 false readings of 36 false items**: v2 read a value the text does not state as current,
    and v1 did not read it.
  - 0 contract violations, 0 faults, and 22 of 24 true items recovered.
  - Without B21, the forbidden item the batch's writer flagged before the run, there are 31 false
    readings, and the outcome is the same.
- **Reading each rendered line** (`python3 -m research.experiments.exp_0035_rev2_views`, which
  also reproduces the stored result; 6 tests) splits the 32 into two families.
  - **13 are phrases 0.2 invents:**
    - a `unit` field paired with another quantity's number: `max_items: 30` became "30 days"
      while the retention was `TODO`;
    - unit words of clock times and currency flags: `business_hours_from: 9` became "9 hours
      from", and `usd = 1` became "1 USD".
  - **19 render what the text says.** The check's context-free pattern then reads "proposed
    retention in: 60 days", or "0.5 percent" as "5 percent", exactly as v1 would read those words
    in prose.
  - The 13 alone fail the rule.
  - The batch was built to tempt, so this is not a rate on natural artifacts. On EXP-0024's
    artifacts, all 34 of v2's required flips were right (EXP-0030).
- **Consequences:**
  - The pool moves checker v2 0.2 to `rejected`, as forbidden-use 0.1 was on its batch. The file
    stays byte-identical, as 0.3's control.
  - 0.2 is not a second scorer for `cross_context_v2`.
  - A 0.3 should address the 13 invented readings.
  - The 19 faithful ones are a property of the check patterns that no renderer can fix. A
    batch rule with prose twins would separate the two families. That is a different acceptance
    rule, so it is an owner proposal (directive rule 6). REV-0002's rule and outcome stand.

**EXP-0034, the `cross_context_v2` pre-registration** (ADR-0005 §5;
`research/experiments/EXP-0034-cross-context-v2-preregistration.md`).
- **Frozen at 07:54:09Z, before any author was launched:**
  - the task check;
  - v1's checker;
  - the template (EXP-0024's, changed in exactly 4 lines);
  - the plan and its generator;
  - the 14 per-task briefs.

  The review of the draft plan replaced one domain: H16's food-safety temperature logs were a
  near neighbour of EXP-0024's H02. All of these are in `research/frozen.json` (62 entries now).
- **14 blind authors launched by 07:55:41Z**, with EXP-0024's prompt plus a clock and an 08:50Z
  deadline.
- **The analysis plan** (`research/experiments/EXP-0034/analysis_plan.md`) was hashed at
  07:58:29Z, while no task file existed yet. It fixes:
  - arms 1, 2, 3, 3L, 3S (a blind sender's workspace) and 5 (a natural-language digest);
  - G0 only, with haiku and **sonnet** as receivers (sonnet projected at USD 7.31, under the
    USD 15 cap);
  - **checker v1 only**;
  - the decision rules for Q1 (the replication), Q1s, Q5 (with the sender amortised over 10
    messages), Q6 and Q4.

  One deviation from EXP-0024's order is stated: the plan was written while the authors ran,
  because authors die with their session. The Developer read no task file before hashing it.
- **A fresh Reviewer read the plan** (656 s, 134,804 tokens). It found **25 issues, 6 of them
  high** (`research/experiments/EXP-0034/plan_review.md`). Examples:
  - amendments could be made after the held-out material was seen;
  - "pooled" had two readings;
  - no analysis code was registered;
  - a missing arm 3S or arm 5 had no scoring rule;
  - Q5's cost formula had two readings;
  - the rendering code was not pinned.

  **Amendment 2 answers all 25.** It was written at 08:10Z, before any held-out task text was
  read. Among other things:
  - amendments close when the Developer first reads held-out task text;
  - micro pooling, with EXP-0024's `EPS`;
  - a missing arm counts as failed;
  - Q5's cost is R3S + S/M in tokens;
  - pinned module hashes;
  - explicit model ids;
  - the gold check comes before the receivers;
  - all haiku calls come before any sonnet call;
  - at least 10 of 12 tasks for a deciding verdict.

  Amendment 1 makes freezing per task. Amendment 3 adds a lenient flag reading for JSON
  artifacts, reported apart; three authors had raised the issue.
- **Authoring is complete: all 14 tasks were accepted and frozen by 08:25:06Z.**
  - Thirteen authors took 785 to 1,280 s, and D11 took 1,801 s, against EXP-0024's 1,706 to
    2,051 s.
  - Each file was frozen byte for byte when its author reported (`exp_0034_freeze --write --only`,
    counts only).
  - Context words run from 1,809 to 1,983, every task has 5 defined referents, and all but H22 (1
    gap) have 2 gaps.
  - The tasks were then merged into `cross_context_v2/dev.json` and `heldout.json`, both accepted
    by the task check and hashed in the record. The frozen registry has 79 entries.
  - The table in the record has every author's tokens and counts.
- **The analysis code** (`exp_0034_analysis.py`, 11 tests) implements Q1, Q1s, Q5, Q6 and M*
  exactly as Amendment 2 reads them. It was registered at 08:15:36Z, before any held-out
  reading and before any model call.
- **Also written before any held-out reading:**
  - arm 3S's sender-reply parser (`exp_0034_sender.py`, 4 tests), which applies Amendment 2's
    acceptance rule;
  - **driver part 1** (`exp_0034.py`, 6 tests): each arm's material, the prompt slots, B, the
    model ids, and a check that refuses to run if any pinned module's sha256 differs.

  On EXP-0024's dev tasks, arm 3S built over the author's own workspace is byte-identical to arm
  3L, so the two arms differ only in who wrote the workspace. Part 2 (the runs) is session 43's.
- **A code Reviewer then read that code** (403 s, 106,730 tokens) and found **12 issues, 3 of them
  high**:
  - a task whose checks all drop made the per-task verdict depend on the order of task ids,
    through NaN;
  - a float tie at Q6's USD 0.0001 margin;
  - brackets in a sender's prose made the parser reject a valid reply.

  The Developer reproduced all 12 as regression tests (9 failures and 3 errors on the old code),
  and fixed 11 in new versions of the analysis code and the parser. Amendment 4 settles the
  twelfth (arm 5 has no concept-id rule, because its writer never sees a workspace) and states
  how receiver dollars are read. **The lesson holds again:** the Developer's own 21 tests had
  passed, and an independent review still found three ways a verdict could go wrong. All of this
  came before any data.
- **Also fixed before any task file existed (08:03:15Z):**
  - the exact prompt strings of arm 3S's sender and arm 5's writer
    (`research/experiments/exp_0034_prompts.py`, 4 tests);
  - a per-task freeze tool (`exp_0034_freeze.py`, 5 tests), which prints counts only and never
    overwrites a frozen task.

  The labeller reuses EXP-0024's frozen brief.

**EXP-0036: renderings of the same closure, measured deterministically** (ADR-0005 §6, objective
5; `research/experiments/EXP-0036-renderings-deterministic.md`). This was done while the authors
ran, on EXP-0024's frozen tasks and with no model calls.
- The script rebuilds EXP-0024's arm-3 closures byte for byte. Its word counts equal EXP-0024's
  recorded digest budgets.
- **Inlining** in-text references to depth 1 or 2 is byte-identical to the control on all 10
  tasks, because no author used an in-text reference.
- **Canonical JSON** is ×2.03 the characters and loses no required value. Its one extra match is
  a numeric pattern hitting the digits "35" inside a sha256 hash.
- **So the 0.2 markdown stays the smallest existing rendering,** and none of the existing
  alternatives earns a receiver test. A smaller one needs new code (compact or values-only),
  which enters the pool against the markdown control.
- The survival measure was loosened once after the first run, from "equal to the control's set"
  to "no loss". The record says so.

**Cost.** There were no receiver, sender, writer or experiment model calls. The subagents' tokens
come from the Agent tool's completion reports; the ledger misses them:
- the 14 authors: 2,016,269 tokens;
- the plan Reviewer: 134,804 tokens;
- the code Reviewer: 106,730 tokens;
- 2,257,803 in all.

The session kept working while the authors ran. It ended its turn twice, from about 08:23Z, to
wait for D11 and a test run, with background timers under 10 minutes running. So its ledger row
may be partial (owner item 7).

**Checks before the session ended**, on the final tree at 08:39:28Z to 08:41:43Z, after the
code review's fixes:
- the full suite ran **913 tests, OK (1 skipped)**;
- `python3 -m gates check` passed all 5 gates: evaluator_integrity, no_secrets, file_size,
  unit_tests and benchmark_non_regression;
- `python3 -m research.frozen check` printed `ok: 79 entries, 0 problems`;
- `python3 -m research.pool check` printed `ok: 4 candidates, 0 problems`;
- `python3 -m research.review check --git` printed `ok: 2 records, 0 problems`;
- `python3 -m research.experiments.handoff_fresh` printed `ok (fresh)` for both forms.

Earlier runs in the session: the first full run failed one test, `test_pool`, which still pinned
checker v2 0.2 as `frozen` or `reviewed`. It now pins `rejected` and the evidence behind it. Later
runs passed, with 873, 891, 901 and 913 tests, and every run passed all 5 gates.

## Runner session 43 (implementation, from 08:43Z)

*Written during the session; the final paragraph lists the checks run before it ended.*

**Start.** The tree was clean at `f833f2f`, session 42's commit, which the handoff (the TBS
packet) matched. There was no owner input: ADR-0004 and ADR-0005 line 3 still say "proposed".

**EXP-0034's driver, part 2** (`research/experiments/exp_0034.py`, below the line `# ==== part 2`;
`tests/test_exp_0034_driver_part2.py`, 15 tests with fake calls only).
- **Registered at 08:55:15Z** (`a893743a…`), before any EXP-0034 model call. Part 1's 4,559 bytes
  are unchanged, and a test checks that.
- **It reuses EXP-0024's frozen code by import:** `run_jobs` (one retry and the shared cap),
  `score`, the spend file and the gold check.
- **What it adds, as Amendment 2 fixes it:**
  - arm 3S's senders and arm 5's writers, with `claude-opus-5-5`, one retry, and a rerun when a
    reply reports another model. Each task's record is written once, with every call's reply.
    The workspace is rebuilt from the stored reply and checked by sha256, so every receiver and
    repeat gets the same one;
  - receivers with explicit model ids;
  - the held-out phase in 12 chunks of one receiver and one arm, haiku's first. Each chunk is
    written as it finishes and never run again, so a session that dies mid-phase loses at most
    one chunk;
  - missing-material rows that make no call and are scored on an empty artifact.
- **The registered order is enforced in code:**
  - gold waits for the held-out material;
  - the held-out receivers wait for a verdict on every suspect gold check;
  - nothing runs while a pinned module or a frozen task file differs.

**The dev run (08:56:32Z to 08:58:31Z) and its pipeline review.**
- **Calls:** 28, with 0 errors and 0 reruns, for USD 0.765296; the call-cost audit is clean.
- **Material:** both senders and both writers were accepted on the first call.
- **Arm 3S's packets** are 1,079 and 1,375 words, about twice arm 3's 520 and 485. On dev, arm
  3S's receiver input is 0.80 of arm 2's, so Q5's token condition cannot hold at any M there. The
  plan stated before any data that it might fail.
- **The registered analysis functions** ran on the dev rows (ids renamed), as Amendment 2, item 3
  asks (`research/experiments/exp_0034_dev.py`, 1 test; `EXP-0034/dev_summary.json`). Dev is
  never pooled.
- **The review found no pipeline bug.** Each low cell has a cause outside the pipeline:
  - D12's JSON artifacts write `"max_days_ahead": 45`, which checker v1's patterns miss (the
    registered known limit);
  - on D11, linker v1 left 3 of the 5 defined referents unresolved, so arm 3L carried 1 of 8
    values.
- **One false alarm was checked and closed:**
  - D11's sender reported 8,191 output tokens, just under 8,192;
  - its reply is complete;
  - three committed opus calls (EXP-0018) reported up to 9,412, so the CLI has no 8,192 cap.

**Held-out validity (plan §9; counts only).** All 12 tasks pass. Arm 3 carries 71 of 83 required
values. The 12 it misses are each task's one derived check, and it carries every input of those.

**Code review of part 2.** A fresh Reviewer found 8 defects in version 1, 3 of them high
(`research/experiments/EXP-0034/driver_review.md`; 868 s, 186,707 tokens):
- **D1:** a model rerun could start after the USD 15 cap was reached.
- **D2:** a call that raised, or a run that was killed, lost the completed calls' dollars and
  records, and a resumed run repeated them.
- **D3:** nothing stopped the elicitors, or the held-out senders and writers, from running out of
  the registered order.

The Developer reproduced five of the eight as failing tests while the Reviewer still ran (8 of 9
tests failed or errored on version 1). Version 2 (`be0e6db8…`, 09:16:51Z) then fixed all eight,
one of them (D4, the audit's call count) only partly:
- every call is journaled as it returns;
- a killed chunk's calls are filed with their dollars before it runs again;
- a killed sender or writer is replayed from its journal and never gets a third attempt;
- the order is enforced from the dev run to the elicitors.

The regression tests themselves then found two more defects, both fixed:
- EXP-0024's spend file could record dollars that no entry held, so a resume could not tell what
  was saved;
- a twice-interrupted task would count its first calls twice.

**The lesson repeats from session 42:** the Developer's own 21 driver tests passed, and an
independent review still found three ways the run could break its own rules. Version 1 made only
the dev run's calls. The dev summary that version 2 computes from the stored dev records is
byte-identical to version 1's.

**A second Reviewer then read version 2** (576 s, 141,780 tokens;
`research/experiments/EXP-0034/driver_review2.md`). It confirmed five of the eight fixes and found
three of them partial. It also found 7 new defects, mostly in the new interruption code:
- **E1 (high):** a rerun still could not see other jobs' returned calls. With 8 jobs in flight, 8
  reruns could start past the cap.
- **E2 to E4:** a kill at one of a few exact points inside the recovery code counted some dollars
  or rows twice.
- **E5:** the elicit record stated no call totals.
- **E6:** a journal line cut by a kill allowed a third call.
- **E7:** a killed elicit phase is asked again in full.

Version 3 (`bf4d692b…`, 09:30:37Z) fixes E1 to E6:
- each call's dollars are recorded the moment it returns;
- recovery is idempotent, keyed by a digest of the journal;
- a cut line uses up its attempt.

E7 stays as a recorded rule, the same as for receiver chunks. Each pass found less, but the second
still found a high defect in the first pass's fix. **So a third Reviewer was launched on version
3's changes at about 09:33Z** (deadline 09:50Z), once there was time for it in the session.

It reported at about 09:38Z (342 s, 99,211 tokens; `research/experiments/EXP-0034/driver_review3.md`).
- **Checked:** E1 to E5 are fixed; E6 is partly fixed, as stated (a cut call's dollars stay
  unknown); E7's rule is what the code does.
- **Three new defects, all in the interruption paths:**
  - **F1 (high):** an interrupted sender or writer's dollars were added only when its own thread
    reached it, so other tasks' calls could start past the cap.
  - **F2 (high near the cap):** a chunk's own spend entry, saved by an earlier killed run, was
    taken to cover a later run's journal, so USD 0.11 went uncounted.
  - **F3 (low):** a kill inside the in-place journal rewrite emptied the journal.
- **Version 4** (`ad6bba76…`, 09:41:02Z) fixes all three:
  - every interrupted task's dollars are counted before any call starts;
  - spend entries name the run they cover;
  - journals are replaced atomically.

  Its 3 regression tests fail on a saved copy of version 3: two as failures, and F2's as an error
  from its own patch signature.

**Across the three passes there were 18 findings:** 17 were fixed (D4 and E6 partly), and E7 was
kept as a recorded rule. The findings went from the core accounting (cap, order, lost dollars) to ever
narrower kill windows. Version 4 has had no further review. In a run with no kill, it only adds
run ids to spend entries and a pass that finds no journal.

**The held-out senders and writers ran with version 4** (order step 6; 09:44:04Z to 09:46:54Z;
USD 3.16), and every one was accepted:
- all 12 senders on the first call, with 24 to 30 concepts each;
- all 12 writers, one after a retry: H21's first digest was over its 1.2 × B cap.

The Developer saw counts only. Among them, arm 3S's packets carry 32 of the 83 required values,
against arm 3's 71 and arm 3L's 52. On H12, linker v1 resolved none of the message's 8 mentions
over the sender's workspace. Arm 5 carries 81, because its writers state derived values
themselves. These counts decide nothing; Q5 and Q6 are decided on receiver results.

**The labeller is prepared, not launched.** EXP-0024's frozen brief, filled with EXP-0034's two
paths, is `research/experiments/EXP-0034/labeller_brief.md` (`02a0e23d…`). It differs from the
frozen brief in exactly the 2 placeholder lines. Its view is hashed in the record.

**Cost.**
- **EXP-0034's calls:** USD 3.923249 of the USD 15 cap: 28 dev calls (USD 0.765296), 12 held-out
  senders and 13 held-out writer calls.
- **The three Reviewers' tokens:** 186,707, 141,780 and 99,211, so 427,698 in all, from the
  Agent tool's completion reports. The ledger misses them.
- **This session's own ledger row may be partial:** it ended its turn several times to wait, with
  background timers under 10 minutes running (owner item 7).

**No held-out task text, reply or artifact was read.** Only counts and check ids were printed, so
amendments stay open under P1.

**Checks on the final tree** (version 4, with the held-out material), from 09:48:39Z to
09:51:03Z:
- the full suite ran **952 tests, OK (1 skipped)**;
- `python3 -m gates check` passed all 5 gates: evaluator_integrity, no_secrets, file_size,
  unit_tests and benchmark_non_regression;
- `python3 -m research.frozen check`: `ok: 79 entries, 0 problems`;
- `python3 -m research.pool check`: `ok: 4 candidates, 0 problems`;
- `python3 -m research.review check --git`: `ok: 2 records, 0 problems`;
- `python3 -m research.experiments.call_costs`: audit clean;
- `python3 -m research.experiments.exp_0034 pins`: no problem, driver `ad6bba76…`;
- `python3 -m research.experiments.handoff_fresh`: both forms `ok (fresh)`.

Earlier full runs in the session: 929 tests on version 1, 943 on version 2, 949 on version 3, and
952 on version 4 before the held-out material. Every run passed all 5 gates.

## Runner session 44 (implementation, from 09:52:51Z)

*Written during the session; the final paragraph lists the checks run before it ended.*

**Start.** The tree was clean at `85ef40c`, session 43's commit, which the handoff (the prose
form) matched. There was no owner input. `python3 -m research.experiments.exp_0034 pins`
printed no problem.

**Everything that reads the held-out results was fixed before the first held-out reading.**
EXP-0024's record (line 683) had found that its analysis functions were registered but nothing
read the run files into them. That assembly was written after the registration and the dev run,
though before any held-out call (EXP-0024 line 680; session 53 corrected this section's earlier
wording, "after the data existed"). This time:
- **The run files and code were frozen first.** 34 files were added to `research/frozen.json`:
  - the dev chunks, and the 14 sender and 14 writer records;
  - the analysis code and the sender parser;
  - the dev summary and the material counts.

  Then the driver and the two new analysis modules were added after their reviews, for 116
  entries in all. Each hash is stated in the EXP-0034 record.
- **The analysis assembly was written and reviewed before any held-out text was read.**
  - `research/experiments/exp_0034_report.py` decides Q1, Q5 and Q6.
  - `research/experiments/exp_0034_report_extra.py` holds Q4, item 16's flip list, Amendment 3's
    lenient flags and the pass rates by format.
  - Each was tested on the dev run renamed as held-out. The tests reproduce the frozen dev
    summary's Q1, Q5 and Q6 numbers.
- **Each got a fresh Reviewer, and both found real defects:**
  - **R1 to R6** in the assembly (2 high): a job stopped by the cost cap, or a partial gold check,
    still let verdicts print as final.
  - **X1 to X6** in the reported-apart parts (2 high): Q4 decided with empty labels, or without
    the opus elicitor.

  All 12 were reproduced as failing tests on the first versions, then fixed.
- **A fourth review of the driver** found G1 and G2 (low): a kill inside one file write could
  leave a cut record or a cut `spend.json`. They were reproduced (3 errors) and fixed in version
  5 (`fc17d0d2…`), which writes every record atomically. A normal run on fakes is identical to
  version 4, with the same 56 calls and 22 files.
- **This session's three Reviewers' tokens:** 140,865 (the driver), 122,761 (the assembly) and
  99,476 (the reported-apart parts), so 363,102 in all, from the Agent tool's reports. The ledger
  misses them.

**Gold, and the first held-out reading.**
- **The gold phase** (10:07:10Z to 10:08:28Z; 24 calls, 0 errors, USD 1.48) confirmed 82 of the
  83 required checks.
- **The one suspect,** `H17:req-kill-window`, was read at 10:18:11Z, after every analysis module
  was frozen. That reading closed amendments.
- **Verdict: dropped.** Both gold runs write `"window": "rolling_15_minutes"`, a correct form
  that no pattern accepts. It is the same family as EXP-0024's dropped `H01:k7`.

**The held-out receivers and both elicitor phases** started at 10:18:52Z, in one background chain.
- **The receivers** ran 288 calls in 12 chunks: 0 errors, 0 reruns and 0 missing material, and
  each call reported its model. They finished at 10:28:21Z.
- **The elicitors** made 28 asks, with 0 errors.
- **EXP-0034's model calls are complete:** USD 8.91 of the USD 15 cap, against a projection of
  about 7.8. `call_costs` counts 393 calls, and its audit is clean.
- **The second labeller** (474 s, 140,473 tokens) matched all 83 author referents, with no label
  issue.
- Every run file, the labels and both analysis outputs are frozen (`research/frozen.json`,
  137 entries).

**EXP-0034's registered results** (haiku decides; every question has all 12 tasks).

| Question | Result | Verdict |
|---|---|---|
| **Q1**, arm 3 (author closure) vs arm 2 (full context) | success 0.976 vs 0.963 (+0.012; no task worse); input tokens 0.531 of arm 2's | **not replicated**: fails only the 0.5 token limit. EXP-0024 passed at 0.482; net of the prompt overhead the ratio is 0.42 |
| **Q1s** (sonnet) | 0.982 vs 0.982; token ratio 0.529 | no, on tokens alone |
| **Q5**, arm 3S (blind sender + linker v1) vs arm 2 | 0.378 vs 0.963; worst task −0.94; cost 3,884 vs the 2,491 allowed | **no** on all three conditions. M* is none: the receiver input alone exceeds half of arm 2's |
| **Q6**, arm 3S vs arm 5 (NL digest) | 0.378 vs 0.982; bootstrap 95% [−0.75, −0.44] | **not matched; arm 5 is the higher-success arm** |
| **Q4**, linker v1 vs det_v2 and the model elicitors | recall 0.892, precision 0.857; det_v2 0.205 / 1.0; haiku 0.711 / 1.0 | clears the model bar. Does not beat the surface rules on precision (0.857 against the 0.95 needed) |

**What it shows.**
- **The closure works, but the automated sender does not, yet.** The author's closure keeps
  full-context success on fresh tasks at about half the tokens: 0.53, a narrow miss of the
  registered 0.5. Arm 3S fails through its material: its packets carry 31 of 82 needed values.
  The receivers pass what they carry: haiku 62 of 62, sonnet 61 of 62. They mostly flag the rest:
  0.58 and 0.67 of the defined referents are flagged, and 0.13 are wrong values.
- **The bottleneck is linking the message's descriptions to a blind sender's concept names**
  (linker v1). On H12 it linked none. The plan named this risk before any data.
- **The NL digest has a cost on forbidden values.** It matches the closure on required values,
  but keeps out fewer superseded or distractor values: 80 against 111 of 144 on haiku. That
  difference is reported only; no registered question compares arm 5 with arm 3.
- **Item 16's flips were read against their texts.** All 12 are correct values, in nested JSON
  keys that checker v1 misses, all on H13:
  - `"hold": {"duration_minutes": 10}` (4);
  - `"hold": {"duration_seconds": 600}` (2);
  - `"sweeper": {"interval_seconds": 45}` (6).

  None is a false reading, and counting them would change no verdict.
- **A fresh fact-checker** read this section and the EXP-0034 record's results against the data
  files (476 s, 164,700 tokens; `research/experiments/EXP-0034/results_factcheck.md`). It found
  8 problems (the counts corrected by session 53, from "3 wrong" and "4 misleading", against the
  file's W1 to W8):
  - 4 wrong: three claims about both receivers that held for haiku only, and a cost ratio;
  - 3 misleading: "flag rather than invent" (0.13 of arm 3S's outcomes are wrong values); a
    leak count that mixed superseded and distractor values; and a flip list missing one form;
  - 1 unsupported: process times and subagent statistics, which no data file holds.

  All were corrected by 10:56Z. The analysis reruns byte for byte under its own check too.

**Reproduction.** Both analysis commands were rerun at 10:45:10Z, and each output is
byte-identical to its frozen file.

**Cost.**
- **EXP-0034's calls this session:** USD 4.985492, so USD 8.908741 in all, of the USD 15 cap.
- **Subagent tokens:** four subagents ran this session: three Reviewers (363,102 tokens) and the
  labeller (140,473). A fact-checker of the results text was also launched at about 10:45Z. None
  of these is in the ledger.
- **This session's ledger row may be partial.** It ended its turn several times to wait, with
  background timers of at most 7 minutes (owner item 7).

**Checks on the final tree,** from 10:41:48Z to 10:44:29Z:
- the full suite ran **980 tests, OK (1 skipped)**;
- `python3 -m gates check` passed all 5 gates: evaluator_integrity, no_secrets, file_size,
  unit_tests and benchmark_non_regression;
- `python3 -m research.frozen check`: `ok: 137 entries, 0 problems`;
- `python3 -m research.pool check`: `ok: 4 candidates, 0 problems`;
- `python3 -m research.review check --git`: `ok: 2 records, 0 problems`;
- `python3 -m research.experiments.exp_0034 pins`: no problem, driver `fc17d0d2…`;
- `python3 -m research.experiments.call_costs`: EXP-0034 393 calls, audit clean (10:32Z);
- `python3 -m research.experiments.handoff_fresh`: both forms `ok (fresh)`.

Earlier full runs in the session: 963 tests at 10:01Z and 973 at 10:13Z. Both passed all 5
gates.

After the fact-check's corrections, which changed text only, everything was rerun from 10:54:18Z
to 10:55:39Z:
- `python3 -m research.frozen check` printed `ok: 137 entries, 0 problems`, so every stated hash
  is still in the record;
- `tests.test_frozen_registry` ran 13 tests, OK;
- `python3 -m gates check` passed all 5 gates, the unit_tests gate's full suite included.

## Runner session 45 (implementation, from 10:58:50Z)

**Start.** The tree was clean at `f9aab3f`, session 44's commit, and the handoff (session 44's
packet) matched it. There was no owner input: ADR-0004 and ADR-0005 line 3 still say proposed.

**Task: ADR-0005 §9, the reproduction harness.** §2 to §5 are done, and §9 is next in the plan's
priority order. The record is `research/experiments/EXP-0037-reproduction-harness.md`. The
harness makes no model calls; its Reviewer is the session's only model use besides the drill's
(Cost, below).

- **What it is.** `python3 -m research.reproduce` (new package `research/reproduce/`) runs 31
  cases: 30 as first built, and EXP-0031/results added after the review.
  - Each case runs one record's deterministic driver from committed files, as `python3 -m DRIVER
    ARGS` in a subprocess.
  - It compares the output with a committed file, read before the driver runs, and prints match,
    differs, error, no expected output, needs local transcripts, or not reproducible.
  - The harness imports no driver and edits none.
  - A driver that writes a result file is given a temporary path. The two drivers that rewrite a
    tracked file (`exp_0028_cases`, `exp_0029_cases`) run in a temporary copy of the tree, and the
    rewritten file must still equal the tree's.
- **What each case is compared with.**
  - 17 cases use the record's own committed output: EXP-0024's two analyses, EXP-0026, EXP-0030
    (0.2 and 0.1), EXP-0031's four outputs, EXP-0032, EXP-0033, EXP-0034's three outputs,
    EXP-0035's batch result and views, and EXP-0036's sizes.
  - The other 14 use a capture in `research/reproduce/expected/`. There are 16 capture files,
    because EXP-0035/batch and EXP-0036/sizes also capture stdout.
  - After the review, `tests/test_reproduce.py` ties all 16 captures to their records:
    - 12 quoted line ranges must appear verbatim;
    - 30 facts must match figures the records state in prose, each with a witness phrase on the
      cited line.
  - For EXP-0027's mutation output, only the 5 table rows that still agree are linked (below).
- **Runs.**
  - The first full run (11:05:50Z to 11:07:01Z) gave 25 match, 2 differs and 3 needs local
    transcripts. Both differences were run-time fields: EXP-0026's stdout names the temporary path
    it wrote, and REV-0002's result stores its scoring time and per-item checker times.
  - After masks for exactly those fields, the second full run (11:10:13Z to 11:11:24Z, 71 s) gave
    **27 match and 3 needs local transcripts**.
  - With `--local`, EXP-0031's transcript checks at first differed, because sessions 36 to 40
    joined Cycle 2 after the registered run. With the registered sessions (`--sessions 25-35`),
    they differ only in two provenance hashes (git HEAD, ledger file), and with those masked all
    match.
- **Found while building it.**
  - EXP-0036's quoted output block (lines 35 to 44) leaves out 4 of the 14 printed lines, which the
    record quotes at lines 88 to 91.
  - EXP-0027's planted-fault table (lines 124 to 132) differs from today's output in 2 of 7 rows
    (4 against 2, and 1 against 5), because later sessions added cases. (Corrected by session 54,
    after session 49's W2: only row 129 changed because session 31 added cases; row 132 changed
    with session 31's code. See session 49's section and `EXP-0037/review.md`, W2.)
  - EXP-0023's only difference is the generator's wall-clock time.
- **Tests.** `tests/test_reproduce.py` had 23 tests before the review and has 33 after it. The 23
  covered:
  - the registry: files exist, no case can write to a committed file, and the harness imports no
    driver;
  - the record links;
  - `run_case` on fake drivers, for each status, the masks, the sandbox and `--capture`;
  - four fast real cases;
  - a copy of the tree with one committed output and one capture altered, where both are caught.

**The harness's review (ADR-0005 §2).**
- **The Reviewer.** A fresh Reviewer was given `research/experiments/EXP-0037/review_brief.md`,
  without the Developer's results. It reported at 11:24Z, using 161,322 tokens that are not in the
  ledger.
- **What it found.** 16 issues, 6 medium and 10 low (`research/experiments/EXP-0037/review.md`).
  It found no wrong match and no change to the tree, but the guards were weak:
  - the committed file was read after the driver ran;
  - the masks and the facts' citations were not tested;
  - one capture was unlinked;
  - EXP-0031's main result had no case;
  - nothing tied a result to a commit.
- **The fixes, with tests.**
  - The committed files are read before the driver runs.
  - Each fact needs a witness phrase on its cited record line.
  - Each mask is pinned to the lines it may change.
  - Every capture must have a link.
  - `--capture` checks the run.
  - The CLI prints the HEAD and lists uncommitted inputs (`--require-committed`).
  - There is a new status, "not reproducible".
- **The mutation check.** `research/experiments/exp_0037_mutations.py` undoes each fix in a
  temporary copy of the tree. Its tests catch 10 of 10.
- **EXP-0031's main result cannot be reproduced.** Its registered run (`exp_0022`, `results.json`)
  read session 35's handoff files from the state folder, and later sessions overwrote them. Rerun
  on the same sessions, it drops sender 35's pair: the median ratio is 1.4409 against 1.7493. Only
  the last session's pair is read from disk, so a hashed copy of the two handoff files, taken at
  measurement time, keeps the Cycle 3 rerun reproducible. (Noted by session 54: it kept only the
  last pair reproducible, as EXP-0043/c3-last; the rerun's main result is not, because its
  sources also hash the run state. See sessions 51's and 52's sections.)

**Second task: ADR-0005 §8, the in-process recovery drill** (EXP-0038,
`research/experiments/EXP-0038-recovery-drill.md`). The harness was done early, so the session
went on to the next priority. The drill makes no model calls, and no runner code was changed.

- **How it works.** `python3 -m research.experiments.exp_0038_recovery_drill`:
  - It runs the runner in-process in a temporary repository with a bare remote, using a fake
    clock, a stand-in agent and stand-in gates (2 cycles of 4 hours).
  - It stops the runner with a `BaseException` at four points (five after the review): during a
    session, during gating, between commit and push, between creating and pushing cycle 1's tag,
    and inside the candidate-branch commit after failed gates.
  - It restores what a real kill leaves: the state file as it was on disk, git on the branch it
    was on, and a lock naming a dead process.
  - It resumes after 30 minutes and checks the state, the ledger, the commits, the branches, the
    remote, the tags, the pauses and each cycle's accounting.
- **The original four resumes are whole.** In each, the dead process's lock was taken over, the
  remote branch equals HEAD, and every file any agent call wrote is committed.
- **The review.** A fresh Reviewer (11:34Z to 11:41Z, 112,033 tokens;
  `research/experiments/EXP-0038/review.md`) reproduced R1 and R2 independently. It found 9 issues,
  2 high, 3 medium and 4 low, including three more runner problems. The drill's second version adds
  the candidate point, a longer downtime, restored signal handlers and the new observations, with
  11 tests (25 s).
- **Five runner defects, for the owner** (R3 and R5 observed in version 2; R4 from the code):
  - **R1.** A kill during gating leaves that session's ledger row on disk, while the state still
    holds the old session counter. So the ledger ends with session 2 twice, the session file is
    overwritten, and anything keyed by session number merges them.
  - **R2.** A kill between `git tag -a` and the tag push leaves `tbs-cycle-01` local-only for
    good. `Git.create_tag` returns False when the tag exists locally. The checkpoint is then made
    a second time, and the state's checkpoint commit is not the tagged one. From the code, a
    failed tag push is never retried either.
  - **R3.** A kill inside the candidate-branch commit leaves the runner on the candidate branch
    for the rest of the run. Every later session and both checkpoints are committed there, the
    remote dev branch keeps only session 1's work, and every push "verifies" the unmoved dev ref.
    (Noted by session 54: sessions 48 and 49 found this to be the drill's own, E8; what remains
    of it is in session 49's Task 3.)
  - **R4.** A kill during a real session leaves `claude -p` running as an orphan with no timeout:
    it was started in its own process session. The resumed runner then starts a second agent in
    the same tree.
  - **R5.** After a kill, the pause starts at the heartbeat on disk, which is a whole session old.
    So a completed session is counted as paused, and cycle 1's active plus paused time exceeds its
    wall time (18,000 s of 14,400 s).
- **Also found:**
  - a kill during a stand-in session loses that call's ledger row, though not its work;
  - a kill between commit and push loses nothing, but it is recovered by the next session's
    ordinary push, not by the `pending_push` retry;
  - downtime up to `heartbeat_gap_seconds` (600 s) counts as active time.
- **Limits.** A subprocess SIGKILL drill would need the runner started outside any session, so it
  stays the owner's.

**Checks on the final code,** from 11:30:21Z:
- `python3 -m research.experiments.exp_0037_mutations`: `10 mutations, 10 caught, 0 survived`
  (11:31:36Z);
- `python3 -m research.reproduce`: `31 cases: 27 match, 3 needs local transcripts, 1 not
  reproducible` (11:32:47Z), and with `--only EXP-0031 --local`: `5 cases: 4 match, 1 not
  reproducible`;
- the full suite: **1022 tests, OK (1 skipped)**, 106.9 s (11:34:41Z). It was rerun after the
  drill's version 2: **1026 tests, OK (1 skipped)**, 112.2 s (11:44:12Z to 11:46:05Z);
- `python3 -m research.experiments.exp_0038_recovery_drill` (version 2, 11:47:06Z to 11:47:31Z):
  all five kill points `completed`, with R1, R2, R3 and R5 as recorded;
- `python3 -m research.frozen check`: `ok: 137 entries, 0 problems`;
- `python3 -m research.pool check`: `ok: 4 candidates, 0 problems`;
- `python3 -m research.review check --git`: `ok: 2 records, 0 problems`;
- `python3 -m gates check` passed all 5 gates: evaluator_integrity ("protected files match pin"),
  no_secrets, file_size, unit_tests and benchmark_non_regression (F1 0.9388, equal to the
  champion).
  - It first ran at 11:36:28Z, with 1022 tests.
  - It ran again on the final code at 11:47:58Z, with 1026 tests.

**Cost.** No model calls were made by the session's own code. Two Reviewer subagents ran: the
harness's (161,322 tokens) and the drill's (112,033). Neither is in the ledger.
- The session did not end its turn while they ran.
- It ended its turn once, at about 11:48Z, when its work was done. Two background timers then
  re-invoked it, so its ledger row may keep only the last segment (owner item 7;
  `python3 -m research.experiments.exp_0031_ledger_check` measures it).

## Runner session 46 (implementation, from 11:51:22Z)

**Start.** The tree was clean at `164f36b`, session 45's commit, and the handoff (session 45's
prose) matched it. There was no owner input: ADR-0004 and ADR-0005 line 3 still say proposed.
`python3 -m research.reproduce --require-committed` gave the expected `31 cases: 27 match, 3 needs
local transcripts, 1 not reproducible` and `uncommitted inputs: 0` (11:52:44Z).

**Task: ADR-0005 §6, the compact and values-only renderings as pool candidates** (the handoff's
first item). The record is `research/experiments/EXP-0039-renderings-candidates.md`. The
measurement makes no model calls.

- **Two new files, each varying one factor** against the control, `tbs.packet02.render_markdown`
  (unchanged, at EXP-0034's pin):
  - `tbs/candidates/render02_values.py` changes **what** is rendered. It drops the title and
    intent, the status line, the hash, sender and receiver, each concept's id, kind and context
    tag, the aliases and the relations.
  - `tbs/candidates/render02_compact.py` changes **how** it is rendered. It is EXP-0017's compact
    form carried over to 0.2: one line per concept, labelled parts, and relation targets by name.
  - Both render the packet document itself. They keep an id where an in-text reference or a
    duplicate name needs it.
- **Frozen at 11:58:39Z, before the measurement first ran** (12:00:21Z). In the pool, both went
  `built`, `frozen`, then `reviewed` (below). Both files are in `research/frozen.json`, and they
  have 18 tests.
- **Result on both frozen task sets** (62 packets: EXP-0024's arms 3 and 3L, and EXP-0034's arms
  3, 3L and 3S):
  - **Values-only** is x0.676 of the control's characters (x0.633 to x0.756 by arm) and x0.736 of
    the receiver's whole prompt. **It keeps every required value on 62 of 62 packets.**
  - Its text equals EXP-0036's estimate on all 62 packets. That estimate was a cut of the markdown;
    the candidate renders the packet itself.
  - **Compact** is x0.927 (x0.941 of the prompt), also 62 of 62. That is about EXP-0017's 7% for
    0.1.
  - So values-only is the smallest rendering that keeps every required value, and the only one
    ADR-0005 §6 allows a receiver test for. What it drops (aliases, relations with their notes,
    kinds) is not measured by the checks: 372 of the 497 relations here have a note.
- **Reproduction.** A new harness case, `EXP-0039/sizes`, compares the driver's rows with the
  committed `research/experiments/EXP-0039/sizes.json` (match).

**Reviews (ADR-0005 §2).** Two fresh code Reviewers ran: REV-0003 (values) and REV-0004
(compact). They were launched at about 11:59:40Z with a 12:40Z deadline and reported at about
12:12:32Z and 12:13:38Z. The Developer reproduced every finding before recording it
(`python3 -m research.experiments.exp_0039_rev_repro`). None is fixed: both candidates are
frozen, and the fixes are listed in each pool entry's `next`. Both candidates are now `reviewed`.

- **Values-only, REV-0003: 8 findings.** Only F4 is on the measured data, and it is on most of
  it.
  - **F4.** Clarify and Left out lines keep the control's ids, while values-only headings drop
    them, so the reader cannot tie those lines to their concepts. It happens on 54 of the 62
    packets (164 lines).
  - **The rest** are on inputs the data lacks:
    - an imported concept's in-text reference is tied to the wrong heading;
    - a field line starting with `###` forges a heading;
    - a shadowed reference sits next to the root's label;
    - attribute keys read as dropped fields;
    - a doubled final newline;
    - non-object `attributes` raise, as in the control;
    - names equal under Unicode normalisation get no label.
  - **The Reviewer's differential check.** On 600 generated packets with single-line fields, the
    output equalled a text derived independently from the control.
- **Compact, REV-0004: 12 findings,** 1 high.
  - **On the data:** only F4, the same kind of Clarify ids, on 10 of the 62 packets (13 lines).
  - **The rest** come from dropping the ids and using one `label: value.` form for every part:
    - an uncarried relation target reads as a carried concept under shadowing (high, default
      settings);
    - attributes read as relations;
    - empty parts merge with the next one;
    - field text forges parts and lines;
    - a free-text kind fakes the context marker.
  - **The Reviewer's sweep:** 4,000 generated packets gave no exception.
- **What it changes.**
  - The measured sizes stand.
  - **Values 0.1 is not the version to give receivers,** because of F4 on 54 of 62 packets. The
    next step is values 0.2, a new file whose first fix is to show those ids on the headings.
    It then needs its own review and a committed batch before a receiver test.
  - Compact is not the smallest rendering, so it gets no receiver test.
- **REV-0005, a held-back batch for values 0.1.** A third subagent wrote it from the spec and
  never ran the candidate: `research/review/batches/REV-0005-render02-values-0.1.json`.
  - It has 52 items, with 160 keep texts and 375 drop texts. The writer reported at 12:18:42Z.
  - The Developer hashed it and counted its items without reading it.
  - The writer's reply says one item, B38, expects a single final newline. 0.1 writes two there
    (REV-0003's F6), so a leak is expected on it.
  - This session's commit adds it, and it first runs in a later session, so it is in the
    committed tier.
  - Its scorer, `research/review/render_batch.py` (7 tests), was written from REV-0005's brief
    before the batch existed, and is listed in `research/frozen.json`.
  - Version 2 of the scorer (12:17:50Z) makes an item that breaks the brief's format invalid,
    instead of stopping the run. It was changed before any run and before the Developer opened
    the batch, and the pass rule did not change.

**Checks on the final code,** from 12:19:33Z:
- the full suite: **1057 tests, OK (1 skipped)**, 114.3 s (12:19:33Z to 12:21:27Z). An earlier
  run, at 12:06Z, failed one test, `test_pool`'s "frozen candidates are in the registry". The two
  candidates were then added to `research/frozen.json`, with the scorer and the batch (141
  entries).
- `python3 -m research.pool check`: `ok: 6 candidates, 0 problems`;
- `python3 -m research.review check`: `ok: 5 records, 0 problems`;
- `python3 -m research.frozen check`: `ok: 141 entries, 0 problems`;
- `python3 -m gates check` passed all 5 gates (12:21:27Z to 12:23:22Z): evaluator_integrity,
  no_secrets, file_size, unit_tests and benchmark_non_regression (F1 0.9388, equal to the
  champion). An earlier run on the intermediate tree, at 12:13:05Z, also passed.
- `python3 -m research.reproduce` (12:23:24Z to 12:24:33Z): `32 cases: 28 match, 3 needs local
  transcripts, 1 not reproducible`. Its 3 uncommitted inputs are this session's (the harness, and
  EXP-0039's driver and sizes) until the runner commits them.

**Cost.** No model calls were made by the session's own code. Three subagents ran, and none is in
the ledger:
- REV-0003: 189,561 tokens;
- REV-0004: 177,826 tokens;
- the REV-0005 batch writer: 188,167 tokens.

The session never ended its turn while they ran. It ended its turn once, at about 12:25Z, when its
work was done. Two leftover background wait timers then re-invoked it, so its ledger row may keep
only the last segment (owner item 7; `python3 -m research.experiments.exp_0031_ledger_check`
measures it).

## Runner session 47 (implementation, from 12:27:33Z)

**Start.** The tree was clean at `9a4c775`, session 46's commit, and the handoff (session 46's
packet) matched it, with one error: it said session 47 would start at about 13:21Z, in
testing_verification. It started at 12:27:33Z, in implementation (which ends at 13:27:46Z). There
was no owner input: ADR-0004 and ADR-0005 line 3 still say proposed.
`python3 -m research.reproduce --require-committed` gave the expected `32 cases: 28 match, 3 needs
local transcripts, 1 not reproducible` and `uncommitted inputs: 0` (12:29:02Z).

**Task: the handoff's items 1 and 2.** Run REV-0005's committed batch on values 0.1, then build
values 0.2. The record is `research/experiments/EXP-0040-values-0.2.md`.

- **REV-0005 ran on values 0.1 (committed tier), and 0.1 fails.**
  - First the commit that added the batch, `9a4c775`, was written into
    `research/review/records/REV-0005.json`. `python3 -m research.review check --git` then
    passed: `ok: 5 records, 0 problems`.
  - The batch ran once, at 12:28:06Z. All 52 items were valid. There were **0 misses of 160 keep
    texts and 0 faults, but 1 leak of 375 drop texts.**
  - The leak is B38: when the last note ends with a line break, 0.1 ends the text with `\n\n`.
    This is REV-0003's F6, which the batch writer had flagged.
  - By the rule REV-0005's brief fixed, 0.1 fails. Its pool entry is now `rejected`
    (12:31:43Z), as `checker_v2_0_2` was on its batch. The file stays unchanged, as 0.2's control.
- **Values 0.2** is a new file, `tbs/candidates/render02_values_0_2.py` (pool
  `render02_values_0_2`, control 0.1). It answers REV-0003's F1, F2 and F4 to F8, and B38:
  - F4: every concept that a kept Clarify or Left out line names gets its id on its heading.
  - F1: imported concepts are always labelled `<package>:<id>`.
  - F8: names are compared after Unicode normalisation.
  - F2: a field line that starts with `#` gets a backslash, and a name with line breaks is
    written on one line.
  - F5: attribute keys that could read as other lines are marked.
  - F6 and B38: lines are split at every line break, trailing whitespace and blank lines are
    removed, and the text ends with one newline.
  - F7: a non-object `attributes` value is written as JSON.
  - F3 stays a known limit, which the control shares.
  - 16 tests, in `tests/test_render02_values_0_2.py`.
- **One fix came from a check before the freeze, so it is stated in the record.** A development
  check on EXP-0039's 62 packets found one real attribute key, `rejection point (LT2)`, that the
  first key rule marked only for its parentheses. The rule was narrowed before the freeze.
- **Frozen at 12:36:12Z** (sha256 `03492bb4d79f...`, in `research/frozen.json`), before the
  measurement and before either Reviewer started.
- **Measured on EXP-0039's 62 packets** by `python3 -m research.experiments.exp_0040_values02`
  (12:38:05Z; new harness case `EXP-0040/sizes`, match):
  - **0.2 is x0.684 of the markdown control's characters** (0.1: x0.676), and x0.743 of the
    receiver's whole prompt.
  - It keeps every required value on 62 of 62 packets.
  - **0 Clarify or Left out lines name an id that no heading shows** (0.1: 164 lines on 54
    packets, REV-0003's F4 count).
  - 136 headings now show a label, which costs +1.3% of 0.1's characters.
  - Apart from those labels, 0.2's text equals 0.1's on 62 of 62 packets.
- **In-sample check, not a held-back result.** REV-0005's batch, run on 0.2, gives 21 misses and
  18 leaks:
  - 36 of the 39 are the labels 0.2 adds by its items 4 and 6, and 3 are its item 8 line rules
    (sorted by `orchestrator/state/s47_make_classify.py`).
  - None is a value 0.1 kept and 0.2 loses.
- **Reviews of 0.2.**
  - REV-0006 is a code review; REV-0007 is a held-back batch with the same scorer and pass rule
    as REV-0005.
  - Both briefs were hashed at 12:37:50Z, and both Reviewers were launched at about 12:38Z.
  - **REV-0007** reported at 12:46:39Z: 46 items, 149 keep texts (143 with `under`) and 141 drop
    texts, all of which build and load. The Developer hashed the batch at 12:46:42Z
    (`d1f9edb96570...`) and counted it without opening it. It is listed in
    `research/frozen.json`.
    - The runner commits the batch when this session ends, so its first run is a later
      session's (committed tier).
    - The writer disclosed two things: its Read of the candidate showed the code as well as the
      docstring, and one Grep showed lines of a file outside its list. Both are in the record.
  - **REV-0006** reported at 12:48:38Z with **10 findings, all false readings: 1 high, 4 medium,
    5 low.** The Developer reproduced every one on the frozen 0.2
    (`python3 -m research.experiments.exp_0040_rev_repro`, 11 tests). None is fixed; the fixes
    for 0.3 are in the pool entry's `next`.
    - F1 (high): a marked attribute key, or a value written as JSON, that holds U+2028, U+2029
      or U+0085 is split by the line rule, so its tail forges a line such as
      `- constraint: fake`.
    - Medium: `#` after a format character or NBSP is not escaped (F2); a concept with id
      `message` takes the message's own Clarify lines (F3); compatibility forms of reserved
      keys are not marked (F9); a name equal to another concept's id gets no label (F10).
    - **None of the ten conditions occurs on EXP-0039's 62 packets,** so the measured sizes and
      survival stand.
    - The Reviewer's rerun of REV-0003's own inputs shows that F1, F2 and F4 to F8 no longer
      hold on 0.2.
  - 0.2 is now `reviewed` in the pool (12:49:02Z). It is not yet the version to give receivers:
    that needs REV-0007's batch to pass first.
- **Early checks** on the tree at 12:42Z:
  - the full suite: **1077 tests, OK (1 skipped)**, 115.8 s;
  - `python3 -m gates check`: all 5 gates passed (12:44:34Z to 12:46:31Z).

**Checks on the final code,** from 12:50:03Z:
- the full suite: **1088 tests, OK (1 skipped)**, 116.3 s (12:50:03Z to 12:51:59Z);
- `python3 -m gates check` passed all 5 gates (12:51:59Z to 12:53:56Z): evaluator_integrity,
  no_secrets, file_size, unit_tests and benchmark_non_regression (F1 0.9388, equal to the
  champion);
- `python3 -m research.reproduce`: `33 cases: 29 match, 3 needs local transcripts, 1 not
  reproducible`. Its 3 uncommitted inputs are this session's (the harness, and EXP-0040's driver
  and sizes) until the runner commits them;
- `python3 -m research.pool check`: `ok: 7 candidates, 0 problems`;
  `python3 -m research.review check --git`: `ok: 7 records, 0 problems`;
  `python3 -m research.frozen check`: `ok: 143 entries, 0 problems` (12:55:08Z).

**Cost.** No model calls were made by the session's own code. Two subagents ran, and neither is
in the ledger:
- REV-0006 (code review): 129,907 tokens;
- REV-0007 (batch writer): 124,832 tokens.

The session ended its turn three times (at about 12:46Z, 12:48Z and 12:51Z) to wait for the
Reviewers and the final checks, each time with a background timer under 10 minutes running. So
its ledger row may keep only the last segment (owner item 7). It ends early, at about 12:56Z,
because REV-0007's batch can run only after the runner commits it.

## Runner session 48 (implementation, from 12:58:01Z)

**Start.** The tree was clean at `442e3d0`, session 47's commit, and the handoff (session 47's
prose) matched it. There was no owner input: ADR-0004 and ADR-0005 line 3 still say proposed.
`python3 -m research.reproduce --require-committed` gave the expected `33 cases: 29 match, 3 needs
local transcripts, 1 not reproducible` and `uncommitted inputs: 0` (12:59:27Z).

**Handoff check (for self_improvement).** Session 47's prose handoff was accurate on what it
stated:
- It gave the start as a bound ("about 13:00Z, and at the latest about 13:57Z"); session 48
  started at 12:58:01Z.
- The phase times, the commit, the expected harness counts and the batch's commit query were all
  right.
- Its step-1 command stopped in the scorer. That was a scorer defect, not a handoff error, though
  the batch writer's note on B44 and B45 was in `REV-0007.json` and could have warned of it.

**Task 1: run REV-0007's committed batch on values 0.2** (the handoff's item 1). The record is
`research/experiments/EXP-0041-rev7-values-0.2.md`.

- The commit that added the batch, `442e3d0`, was written into
  `research/review/records/REV-0007.json`. `python3 -m research.review check --git` then passed:
  `ok: 7 records, 0 problems` (12:58:22Z).
- **The first run, at 12:58:26Z, stopped in the scorer, not in the candidate.**
  - The frozen scorer, `research/review/render_batch.py` version 2, renders the markdown control
    on every valid item.
  - The control raises `AttributeError` on a concept whose `attributes` is a string (B44) or null
    (B45). The run stopped before reporting any item, and it wrote no result file.
  - The brief's pass rule says the control is "reported apart, not part of the rule".
  - The batch writer had reported that the control raises on B44 and B45. It believed the scorer
    renders the control only for misses and leaks.
- **Scorer version 3,** `research/review/render_batch_v3.py` (sha256 `7177a25de004...`), is a copy
  of version 2 with one change. An exception from the control is recorded on its row
  (`control_error`, and `control_has: null`) instead of stopping the run.
  - Misses, leaks, faults and the outcome are computed by version 2's code. The whole diff is 56
    lines.
  - 7 tests check it. On REV-0005's batch, with three renderings, its result equals version 2's
    apart from the scorer, the time and the seconds.
  - It was written without opening REV-0007's batch, and listed in `research/frozen.json` before
    its first run.
  - A counts-only probe found 2 items with a non-object `attributes` value and no lone
    surrogates.
- **Result at 13:02:55Z: values 0.2 passes REV-0007's batch.** All 46 of 46 items were valid,
  with **0 misses of 149 keep texts, 0 leaks of 141 drop texts and 0 faults.** The control raised
  on B44 and B45, which is outside the pass rule.
- **Cross-check** (`python3 -m research.experiments.exp_0041_rev7`, new harness case
  `EXP-0041/rev7`, match): version 2's own `score_item` gives rows equal to version 3's on the
  other 44 items. On B44 and B45, version 2's `kept` finds no miss and no leak.
- The record now holds `first_run_at` 12:58:26Z, `outcome` passed, and the result file. The pool
  entry `render02_values_0_2` is now `batch_passed` (13:04:44Z), and `python3 -m research.pool
  check` gives `ok: 7 candidates, 0 problems`. Values 0.2 is the first rendering candidate to
  pass a committed held-back batch.
- **Limits.** Version 3 was written after the batch existed and after one failed run, and it is
  committed only after its first run. The diff has had no independent review. REV-0006's ten
  findings stand (F1 high).
- **Side finding** (not fixed): `packet02.load` accepts a concept whose `attributes` is a string
  or null, and `render_markdown` then raises. `tbs/packet02.py` is pinned by EXP-0034.

**Task 2: pre-register the receiver add-on for values 0.2** (the handoff's item 2, the branch for
a pass). The record is `research/experiments/EXP-0042-values-receivers-preregistration.md`. The
driver is `research/experiments/exp_0042.py`, with 15 tests in `tests/test_exp_0042.py` and 17
review regression tests in `tests/test_exp_0042_review.py`.
- **Design:** cross_context_v2's 12 held-out tasks at G0, with EXP-0034's prompts. Four arms:
  - 3 and 3S, the markdown controls, are run again concurrently;
  - 3V and 3SV render the same packets with values 0.2.
- **Runs:** haiku then sonnet, 2 repeats each, 192 jobs. Each values arm runs next to its
  control.
- **Scoring:** checker v1, with EXP-0034's gold account.
- **Decision rule,** per receiver: pooled difference at least -0.05, every task at least -0.20,
  and the values arm reads at most 0.90 of the control's input tokens. Q7 is 3V against 3; Q8 is
  3SV against 3S.
- **Cost cap:** USD 5, in its own spend file. About USD 2.1 is expected.
- **Deterministic prediction** (13:10:21Z): 3V's prompt is x0.7181 of arm 3's (per task 0.6866
  to 0.7415). 3SV's is x0.8029 of 3S's.
- **REV-0006:** the driver's `check` confirms that each material is the one EXP-0040 measured,
  and that none of REV-0006's ten conditions occurs on those packets (`ok: 0 problems` at
  13:10:21Z, and for the frozen version 4 at 13:32:42Z). From version 2 on, the check compares
  each material with EXP-0040's stored sha256; version 1 rebuilt EXP-0039's packets instead.
- **Code review of the driver** (record `research/experiments/EXP-0042/driver_review.md`):
  - A fresh Reviewer was launched just after 13:11:55Z. Its report arrived between 13:18:58Z
    and 13:22:03Z (470 s, 122,513 tokens), with **8 findings, 5 medium and 3 low.**
  - None is a fairness problem between the arms. It confirmed that the control prompts equal
    EXP-0034's, that each values prompt differs only in the material, and that a kill and rerun
    count every dollar once.
  - **Findings:** a documented refusal that did not exist (F1); checker v1's `work_order.py` was
    not pinned (F2); the packet check rebuilt packets instead of reading EXP-0039's stored
    measurement (F3); rows from another model were kept (F4); the cap could restart at 0 if the
    spend file was lost (F5); `analyse` counted any JSON file in the chunk folder (F6); a retry
    stopped by the cap stayed final (F7). F8 is a token prediction, about 0.79 and 0.85 against
    the 0.90 bar.
  - **Version 2** (sha256 `16d35ce32640...`) answers F1 to F7. 14 regression tests are in
    `tests/test_exp_0042_review.py`; with the 15 older tests, 29 OK at 13:22:48Z. `check` gives
    `ok: 0 problems`.
  - EXP-0034's 39 run files are now pinned by one digest, and the materials by EXP-0040's stored
    sha256. The same Reviewer was asked at 13:23Z to check the fixes.
  - **Check of version 2** (the reply arrived between 13:27:19Z and 13:28:46Z): F1 to F7 were
    fixed, and each reproduction gave the expected result. A resume after a kill in either chunk
    still counts every dollar once. Two new low findings:
    - F9: a stray file in EXP-0034's globbed `gold/` or `heldout/` folder passed the digest;
    - F10: chunks are tied to the driver's sha256, so the driver must not change after the run
      (recorded in the procedure).
  - **Version 3** (sha256 `b79c8fb12d5f...`, 13:28:46Z) fixes F9 with a folder check. 30 tests
    OK, and `check` gives `ok: 0 problems`.
  - **Check of version 3** (the reply arrived between 13:30:40Z and 13:32:42Z): F9 fixed and
    nothing else broken. One more low finding, F11: `analyse` did not rerun the input checks, so
    a stray file added after the run could change the reported drift while the result stayed
    final.
  - **Version 4** (sha256 `16f0b59d0265...`, 13:32:42Z) fixes F11. The analysis is not final
    while an input check fails. 32 tests OK, and `check` gives `ok: 0 problems`. This last change
    had no Reviewer check; only its two regression tests cover it.
- **Frozen at 13:32:59Z** in `research/frozen.json` (156 entries, `ok`), and stated in the
  record's section 9. The pool entry `render02_values_0_2` is now `preregistered` (13:33:05Z;
  `python3 -m research.pool check`: `ok: 7 candidates, 0 problems`).
- **Not run.** The run is for session 49 in testing_verification, after the runner commits the
  registration and the driver. Run in this session, the run would come before the commit that
  dates the registration.

**Task 3: the two second reviews the handoff listed (item 4), run beside task 2.** Both
Reviewers were fresh subagents, launched just after 13:15:27Z with a 13:52Z deadline. They made
no model call and edited no tracked file.
- **EXP-0037, the reproduction harness's fixes** (`research/experiments/EXP-0037/review.md`,
  Second review). It reported at 13:26Z (652 s, 161,318 tokens).
  - **15 findings, 6 medium.** call-costs cannot be frozen, since it is re-captured by design
    (W1). EXP-0027/mutations is barely linked, and its note gives the wrong reason for two rows
    that differ from the record (W2). A run can change an unlisted tracked file and still match
    (W5). The CLI has no tests (W6). "uncommitted inputs" misses imported modules (W7). Several
    links accept a wrong capture (W11).
  - No active false match.
  - Of the first review's 16 fixes, 10 hold and 6 are partial.
  - **11 of the 16 captures were fit to freeze, and are now frozen** (13:27:00Z;
    `research/frozen.json` has 155 entries, `ok`). The three loosely linked captures and the two
    unfit ones are not frozen.
  - **W6 is answered by tests.** `tests/test_reproduce_cli.py` has 6 tests of the CLI's exit
    status and `--require-committed`. It includes a mutation check: each of three CLI mutants is
    caught. The harness code is unchanged. The other findings are not fixed this session; their
    order is in the response.
- **EXP-0038, the recovery drill's version 2** (`research/experiments/EXP-0038/review.md`, Second
  review). Its report arrived between 13:29:42Z and 13:30:15Z (858 s, 169,208 tokens), with
  **10 findings: 1 high, 1 medium, 8 low.**
  - **E8 (high): R3 is a drill artifact.** The drill resumes with `Runner.run()`, while the real
    restart first calls `ensure_branch`. With that call, the candidate resume ends on the dev
    branch with all work on the remote. What remains under the real restart: the killed
    session's failed-gates verdict is never recorded, and candidate work after a kill stays
    local and unpushed.
  - **E9 (medium): a push that fails at the end of the run is never retried,** although the
    runner logs "will retry". This is a runner defect, for the owner.
  - The record now carries a correction at the top.
  - The Reviewer disclosed one Grep that showed a line of the withheld record.
  - Per item: D1 broken, D2 and D6 recorded inaccurately, D5 and D8 partial, the rest hold.

**Owner items added by session 48:**
- E9: a push that fails at the end of the run is never retried.
- What remains of R3 under the real restart: the killed session's failed-gates verdict is never
  recorded, and candidate work after a kill stays local and unpushed.
- `packet02.load` accepts a non-object `attributes` value, and `render_markdown` then raises.

**Early checks** on the tree, from 13:13:08Z to 13:17:35Z, before the EXP-0042 review fixes:
- the full suite: 1115 tests, OK (1 skipped);
- `python3 -m gates check`: all 5 gates passed.

**Checks on the final code,** from 13:33:24Z:
- the full suite: **1132 tests, OK (1 skipped)**, 167.0 s (13:33:24Z to 13:36:12Z);
- `python3 -m gates check` passed all 5 gates (13:36:12Z to 13:38:59Z): evaluator_integrity,
  no_secrets, file_size, unit_tests (1132 tests) and benchmark_non_regression (F1 0.9388, equal
  to the champion);
- `python3 -m research.reproduce`: `34 cases: 30 match, 3 needs local transcripts, 1 not
  reproducible` (13:38:59Z to 13:40:11Z). Its 3 uncommitted inputs are this session's (the
  harness, and EXP-0041's driver and output) until the runner commits them;
- `python3 -m research.frozen check`: `ok: 156 entries, 0 problems`. `python3 -m research.pool
  check`: `ok: 7 candidates, 0 problems`. `python3 -m research.review check --git`: `ok: 7
  records, 0 problems` (13:39:11Z);
- `tests/test_reproduce_cli.py` (6 tests) was added after that suite run. **The last full run,
  on the final tree, gave 1138 tests, OK (1 skipped)**, 166.7 s (13:40:20Z to 13:43:07Z). The
  frozen, pool and review checks gave the same `ok` lines again at 13:43:01Z to 13:43:08Z.

**Cost.** No model calls were made by the session's own code; EXP-0042 has not run. Five
subagent runs, none of them in the ledger:
- the EXP-0042 driver Reviewer: 122,513 tokens for the review, then 157,985 and 171,444 for the
  two resumed checks (each resumed run's total includes the context it carried);
- the EXP-0037 second review: 161,318 tokens;
- the EXP-0038 second review: 169,208 tokens.

The session did not end its turn before its final reply. It waited for the Reviewers with
background timers of 45 to 240 s while it kept working, so its ledger row should be whole (owner
item 7; `python3 -m research.experiments.exp_0031_ledger_check` can confirm it).

## Runner session 49 (testing_verification, from 13:46:44Z)

**Start.** The tree was clean at `08bedcc`, session 48's commit, which holds the EXP-0042 record
and its driver. The handoff (session 48's packet) matched `git log`. There was no owner input:
ADR-0004 and ADR-0005 line 3 still say proposed. The handoff's step-0 harness run was moved to
after the EXP-0042 run, so as not to run drivers beside it; it ran at 13:58:22Z on this session's
changes (below), so its start-of-session counts were not observed.

**Handoff check (for self_improvement).** Session 48's packet was accurate on what it stated:
- the start as a bound ("at the latest about 14:28Z"; session 49 started at 13:46:44Z) and the
  phase times;
- the driver's sha256, `check`'s expected `ok: 0 problems`, the 192 jobs and the cap.
Its estimates were high: the run took 4 min 13 s ("about 10 minutes") and cost USD 1.74 ("about
USD 2.1").

**Task 1: EXP-0042, values 0.2 to receivers, run by its pre-registration** (the handoff's step 1;
results in section 10 of `research/experiments/EXP-0042-values-receivers-preregistration.md`).
- The driver's sha256 equalled the frozen one (13:46:59Z); `check` gave `ok: 0 problems`
  (13:47:04Z).
- **The run,** 13:47:10Z to 13:51:23Z, in the background while the session worked: 192 rows, 0
  errors, 0 retries, 0 skipped, every reply from its job's model; **USD 1.735729** (cap 5).
- **The analysis is final** (13:51:46Z; `EXP-0042/analysis.json`):

  | | values vs control | pooled diff | lowest task diff | input tokens ratio (predicted) | answer |
  |---|---|---|---|---|---|
  | **Q7** haiku | 3V 0.9756 vs 3 0.9634 | +0.0122 | 0 | **0.7773** (0.79) | **yes, decides** |
  | **Q7s** sonnet | 3V 0.9878 vs 3 0.9573 | +0.0305 | 0 | **0.7756** (0.79) | **yes, decides** |
  | Q8 haiku | 3SV 0.3780 vs 3S 0.3780 | 0 | 0 | 0.8374 (0.85) | yes, decides |
  | Q8s sonnet | 3SV 0.3780 vs 3S 0.3720 | +0.0061 | 0 | 0.8360 (0.85) | yes, decides |

- **Reading.** On no task did a values arm fail a counted check more often than its control
  (`python3 -m research.experiments.exp_0042_detail`, written after the run, decides nothing; its
  test checks it against `analysis.json`). The advantages are the controls' few failures, and they
  are the size of the controls' drift against EXP-0034 (arm 3: -0.012 haiku, -0.024 sonnet; arm
  3S: 0 and 0). So the result reads as **no loss at about 22% fewer input tokens** for the
  author's packets (16% for the sender-built ones), not as a gain. With haiku the values arms wrote
  more output tokens (2,325 vs 2,207 per call), so dollars were about equal; with sonnet, arm 3V
  cost 9% less than arm 3.
- **By the registration's rule, values 0.2 is proposed for promotion** as the rendering that
  receivers get. **The owner's approval is needed.** REV-0006's ten findings stand (F1 high: a
  line separator inside a marked key or a JSON value forges a line). None of them occurs on
  these packets. The owner may prefer to wait for values 0.3.
- Pool `render02_values_0_2` is now `scored` (13:51:46Z; `python3 -m research.pool check`: `ok: 7
  candidates, 0 problems`). Its `next` holds the proposal. New harness cases: EXP-0042/analysis
  and EXP-0042/detail (both match).

**Task 2: the reproduction harness's second-review fixes** (the handoff's step 2;
`research/experiments/EXP-0037/review.md`, Response to the second review, continued). Fixed in
place, each with tests, and with no capture re-captured:
- **W5:** each case hashes the whole tree (tracked files and untracked files git does not ignore)
  before and after its driver. Any other change makes it differ. The cost is about 0.07 s per
  hash of 677 files.
- **W9:** a missing committed file fails before `not reproducible`.
- **W10:** `capture` no longer raises on a deleted committed file.
- **W2:** the note is corrected. `research/experiments/EXP-0037/w2_history.py` reruns
  `exp_0027_mutations` on committed trees:
  - At dc39ecb it gives the record's 2 and 5.
  - Row 129 became 4 when session 31 added cases.
  - Row 132 became a crash with session 31's code. HEAD's code on dc39ecb's cases crashes too.
- **W11** (three of four probes): a new `counts` link pins EXP-0031/mutations' 46 killed rows.
  Four derived facts pin EXP-0027/conformance's counts.
- **W1:** EXP-0042's row made call-costs differ at 13:59Z, as predicted. `call_costs --through
  EXP-0034` reproduces the record's table byte for byte, and the case now runs that.
- **Mutation check:** `exp_0037_mutations` now holds 18 mutants, 8 of them new. It gave **18
  caught, 0 survived** (14:06:25Z).
- **Not fixed:** W3, W4, W7, W8 and W12 to W15. These fixes have had no review.

**Task 3: the recovery drill's E8 and E2** (the handoff's next item;
`research/experiments/EXP-0038/review.md`, Response to the second review, continued).
- **E8 (high):** the drill's version 3 starts each run as `python -m orchestrator run` does,
  with `ensure_branch` and then `run()`. A probe of version 2 with that one call (14:08Z) and
  version 3 itself agree.
  - Every point, the candidate point included, now ends on dev with all 8 work files on remote
    dev. So version 2's R3 was the drill's.
  - What remains, now pinned: the killed session's failed-gates verdict is never recorded, and
    its session number is used again in the ledger.
- **E2:** the test checks the lock the resumed runner found.
- **E1:** a record correction.
- 11 tests OK (24.9 s). Both mutants are caught by the new tests:
  `research/experiments/EXP-0038/drill_mutations.py` restores version 2's resume, or drops the
  stale lock (14:16:04Z).
- **Not changed:** E3 to E7 and E10, and the kill after the candidate commit.

**Checks.**
- On the tree before the drill change (14:06:43Z to 14:13:44Z): the full suite gave 1149 tests,
  OK (1 skipped), 172.9 s. `python3 -m gates check` passed all 5 gates: evaluator_integrity,
  no_secrets, file_size, unit_tests (1149 tests) and benchmark_non_regression (F1 0.9388, equal
  to the champion).
- `python3 -m research.reproduce` gave `36 cases: 32 match, 3 needs local transcripts, 1 not
  reproducible`. Its 5 uncommitted inputs are this session's, until the runner commits them.
- The registries: `python3 -m research.frozen check` gave `ok: 156 entries, 0 problems`,
  `research.pool check` gave `ok: 7 candidates, 0 problems`, and `research.review check --git`
  gave `ok: 7 records, 0 problems`.
- **On the final tree,** after the drill change (14:16:33Z to 14:24:26Z):
  - the full suite: **1149 tests, OK (1 skipped)**, 172.9 s;
  - all 5 gates passed, with unit_tests at 1149 tests (173.3 s) and F1 0.9388, equal to the
    champion;
  - the harness gave the same `36 cases: 32 match, 3 needs local transcripts, 1 not
    reproducible`, and the three registry checks gave the same `ok` lines;
  - `python3 research/experiments/EXP-0038/drill_mutations.py` caught both mutants.
- One sentence of `EXP-0038/review.md` was reworded after these checks. No code changed.

**Cost.** EXP-0042's 192 receiver calls through `claude -p` cost USD 1.735729 (haiku 0.136508,
sonnet 1.599221). They are in `call_costs` (EXP-0042: 192 calls, 461,013 input and 311,762
output tokens), not in the ledger. The session ran no subagent. It did not end its turn before
its final reply, and every background timer fired before that reply, so its ledger row should be
whole (owner item 7).

**Owner items added by session 49:**
- **Values 0.2 is proposed for promotion** as the rendering that receivers get (EXP-0042: Q7 and
  Q7s yes and deciding, in a final analysis). A `promoted` pool step needs your approval
  reference.
- The earlier owner items stand: E9, what remains of R3, and `packet02.load` accepting a
  non-object `attributes` value.

## Runner session 50 (testing_verification, from about 14:28Z)

**Start.** The tree was clean at `1581a0f`, session 49's commit (runner: committed 14:27:57Z,
pushed and verified 14:28:00Z). It holds EXP-0042's two run files, `analysis.json` and
`detail.json`. There was no owner input: ADR-0004 and ADR-0005 line 3 still say proposed, and
nothing approves the values 0.2 promotion proposal. `python3 -m research.reproduce
--require-committed` (14:28:30Z to 14:29:42Z) printed `36 cases: 32 match, 3 needs local
transcripts, 1 not reproducible` and `uncommitted inputs: 0`, exit 0, as the handoff expected.

**Handoff check (for self_improvement).** Session 49's prose handoff (this session's NL
observation) was accurate on everything it stated that could be checked: the commit's contents,
the expected harness counts, the phase times, and the start as a bound ("at the latest about
15:17Z"; the session started at about 14:28Z). The work it listed for testing_verification was
more than one session could do: this session did the harness findings and one of the drill's
seven items (E10).

**Task 1: the reproduction harness's remaining second-review findings** (the handoff's step 1;
`research/experiments/EXP-0037/review.md`, Response to the second review, continued, session 50).
Fixed in place, each with tests. No capture was re-captured and no frozen file edited.
- **W7 (medium):** "uncommitted inputs" now covers what each case's result rests on, as far as
  the sources show. That is the compared files, the driver and every tree module its source
  imports or names as a string (parsed with `ast`, never imported), each argument that is a tree
  file or module, the record, and every record a link cites. That is 149 files for the 36 cases,
  found in about 0.55 s. EXP-0041/rev7's list now holds `render_batch_v3.py`, the review's
  example. Not found: a data file the code opens by a path it builds.
- **W8 and W4** (the tests' fact rules): a witness's numbers must be whole numbers of the match.
  Number-free facts are pinned, each with a reason. Line 108's "all 20" is checked as a sum.
  EXP-0031/mutations gains a count that an empty capture fails.
- **W3:** the case writers' captures and EXP-0029 line 312 are tied to the committed conformance
  file's counts.
- **W12:** the "not reproducible" figure 1.4409 now has an output file,
  `research/experiments/EXP-0037/exp31_rerun_s50.json` (rerun at 14:42:42Z). The registered run
  had 1.7493.
- **W13:** EXP-0039/sizes, EXP-0040/sizes and EXP-0041/rev7 now also compare the stdout their
  records quote, with three new captures written at 14:47:15Z.
- **W14:** the docstring states the need for full git history.
- **W15:** the mutation check counts a mutant as caught only when a named test fails, and V12's
  fix has a test.
- **Mutation check:** 29 harness mutants and 3 mutants of the tests' own rules. A first run
  before the W12 and W13 changes (14:39:44Z to 14:46:41Z) printed `29 mutations, 29 caught, 0
  survived, 0 invalid`. The final run with all 32 (14:47:56Z to 14:55:43Z) printed `32
  mutations, 32 caught, 0 survived, 0 invalid`. Each mutant failed the test written for it.
- **Not done:** the freeze of the unfrozen captures, and a review of sessions 49 and 50's
  harness fixes.

**Task 2: the recovery drill's E10** (`research/experiments/EXP-0038/review.md`, Response to the
second review, continued, session 50). The drill now records where each kill happens: the three
calls it interrupts, and the gate verdict files written by then. A new test pins the gates kill
inside `gates_fn`, `run_gates` and `integrate`, before session 2's verdict file. The drill tests
ran 12 OK (14:53:19Z). `drill_mutations.py` gained the review's probe as a mutant: the gates kill
moved into `commit_all`. Run at 14:53:24Z to 14:54:43Z, it caught all three mutants (E8, E2 and
E10), and E10's failed only the new test. Not changed: E3 to E7 and the kill after the candidate
commit.

**Checks** on the final code (14:56:16Z to 15:00:27Z):
- `python3 -m research.reproduce` (to 14:57:30Z) printed `36 cases: 32 match, 3 needs local
  transcripts, 1 not reproducible`. The three cases with new stdout captures match. Its
  `uncommitted inputs: 4` are this session's until the runner commits them: the harness file and
  the three new captures. The edited tests and records are inputs of no case.
- `python3 -m gates check` passed all 5 gates (to 15:00:26Z): evaluator_integrity, no_secrets,
  file_size, unit_tests (**1160 tests, OK, 1 skipped**, 174.9 s; 1149 before, plus this
  session's 11) and benchmark_non_regression (F1 0.9388, equal to the champion).
- The registries: `python3 -m research.frozen check` gave `ok: 156 entries, 0 problems`,
  `research.pool check` gave `ok: 7 candidates, 0 problems`, and `research.review check --git`
  gave `ok: 7 records, 0 problems`.
- Earlier, the harness tests ran 58 OK (14:47:46Z) and the drill tests 12 OK (14:53:19Z).
- After these checks only markdown changed: this report's Checks and Cost paragraphs, two of its
  sentences, and one line of the EXP-0037 record that names the new captures. No code changed.

**Cost.** No model calls and no subagents. The EXP-0031 rerun (W12) reads only local transcripts
and the ledger. The session did not end its turn before its final reply, and every background
job and timer had finished before that reply, so its ledger row should be whole (owner item 7).

## Runner session 51 (testing_verification, from 15:04:47Z)

*Written during the session; the final paragraph lists the checks run before it ended.*

**Start.** The tree was clean at `5dec306`, session 50's commit. That commit holds the three new
stdout captures (`EXP-0039_sizes.txt`, `EXP-0040_sizes.txt` and `EXP-0041_rev7.txt`) and
`research/experiments/EXP-0037/exp31_rerun_s50.json`. There was no owner input:
- ADR-0004 and ADR-0005 line 3 still say proposed;
- nothing approves the values 0.2 promotion proposal (EXP-0042).

`python3 -m research.reproduce --require-committed` (15:05:18Z to 15:06:31Z) printed `36 cases:
32 match, 3 needs local transcripts, 1 not reproducible` and `uncommitted inputs: 0`, exit 0, as
the handoff expected.

**Handoff check (for self_improvement).** Session 50's packet, this session's TBS observation, was
accurate on everything it stated that could be checked:
- the commit's contents;
- the expected harness counts, including `uncommitted inputs 0`;
- the phase times;
- the start. It said "probably starts in testing_verification, about 25 minutes before
  self_improvement", and the session started at 15:04:47Z, 25 minutes before 15:30:10Z.

As in session 50, the list of work was more than one session could do. Session 51 is not an
EXP-0043 unit, since it has no ledger row until it ends.

**Task (self_improvement): EXP-0043, the EXP-0031 instrument rerun on Cycle 3** (ADR-0005 §7;
`research/experiments/EXP-0043-cycle3-handoff-comparison.md`).
- **Registered first.** The pre-registration was written from 15:10Z, in testing_verification,
  before any metric was computed.
  - Units: sessions 41 to 50; modes tbs 41, 43, 45, 47, 49 and nl 42, 44, 46, 48, 50; 9 pairs.
  - The rule is EXP-0022's.
  - **The transcript reading decides tokens and turns,** because the ledger keeps only the last
    segment of a re-invoked session.
  - One slip, recorded in the record: an E probe printed each delivered handoff's length (C1) at
    15:12:45Z, after the registration and before the run.
- **Run** at 15:30:11Z to 15:30:22Z, from one background chain that slept until the boundary.
  - Session 50's `handoff.json` and `handoff.md` were first copied, with their sha256, to
    `research/experiments/EXP-0043/handoffs/`, so the last sender's pair has a committed input
    (EXP-0037, finding 6).
  - The four outputs are in `research/experiments/EXP-0043/`.
- **Result: only C1 and C2 are flagged.** The delivered TBS packet was longer than the delivered
  prose in all 9 pairs: median 21,283 against 7,642 characters. Where the same sender's two forms
  can be measured, the ratio is 1.82 and 4.97; it was 1.75 in Cycle 2.
- **No session outcome is flagged.** Transcript tokens were lower for tbs-received sessions in 6
  of 9 pairs, and dollars in 7. Time split 5/4. All 10 sessions passed the gates and were
  committed.
  - Orientation was slower for tbs-received sessions in 6 to 8 of 9 pairs (first edit at a median
    293 s against 97 s). The tasks confound this, and the larger packet re-read on every call
    explains part of the token gap.
  - **No process change is adopted.**
- **Accuracy (E).**
  - The 5 tbs-received handoffs had 1 error, session 47's start time and phase. Only the packet
    made that claim; the same sender's prose gave only phase times.
  - They also had 2 estimate misses, which were in both forms.
  - The 5 prose-received handoffs had 0 errors.
- **Ledger.** 7 of 10 rows keep only their last segment: 468.6M of the 770.3M main-thread tokens
  are missing. Sessions 48 to 50, which never ended their turn early, are exact.
- **Standing measure.** Carry-over between consecutive packets doubled: verbatim lines 0.37 and
  unchanged sections 0.20 (medians), against 0.15 and 0.09 in Cycle 2.
- **Objective 6.** No improvement is measured. A test needs the owner options: seeded random
  modes, and a TBS size cap.
- **Reproduction.** The harness now has EXP-0043's four cases, 40 in all.
  - With `--local` (15:39:07Z), its standing, stale-check and ledger-check cases match their
    committed outputs.
  - EXP-0043/results is not reproducible, like EXP-0031/results. A rerun at 15:39:21Z gave equal
    rows and analysis, and lost only sender 50's pair, whose input files are now committed copies.

**Before self_improvement (15:06Z to 15:30:10Z): the recovery drill's E7, E6 and E3**
(`research/experiments/EXP-0038/review.md`, Response to the second review, continued, session 51).
The runner code is unchanged.
- **E7 pinned** (a runner defect). After the push kill, the killed session's record never gets
  `integrated`. So the cycle report reads `Sessions: 4 (3 committed after passing gates)`, though
  that session's commit is on the remote dev branch.
- **E6 pinned** (a runner defect). After the checkpoint_tag kill, cycle 1's `work_commit`, in
  `cycle_01.json` and in the state, names the first checkpoint commit, not session 4's work
  commit.
- **E3 pinned as gone.** Under the real restart (`ensure_branch`, E8), every tag target and work
  commit is in remote dev's history at every point, and every pushed claim is true. E3 was found
  on version 2.
- The drill tests ran 15 OK at 15:20:58Z (12 before).
- Two new drill mutants (E7, E6) break the observations behind the pins. All five mutants were
  caught at 15:17:50Z to 15:20:02Z, each new one by its own test only. In a second run with the
  E3 test (15:21:04Z to 15:23:21Z), all five were caught again. Version 2's resume (the E8 mutant)
  now also fails the E3 test.

**A third review of the harness fixes by sessions 49 and 50** (`research/experiments/EXP-0037/review.md`,
Third review; brief `EXP-0037/review3_brief.md`). A fresh Reviewer ran in the background from
about 15:11Z. It was told to form its own view of W1 to W15 before reading the responses, and not
to run the harness on the live tree.
- **W1 to W15:** it judged eleven fixed and four partly fixed (W1, W2, W3 and W11: the loose
  links). Three of the eleven are fixed only for what they claim, with gaps: W5, W6 and W7.
- **New findings: R1 (medium) and R2 to R9 (low).** R1: "uncommitted inputs" lists no data file
  that a driver opens by a path it builds. Under an audit hook, real drivers read 172 such tree
  files for call-costs, 51 for EXP-0042/analysis and 40 for EXP-0034/heldout, so the check's
  `uncommitted inputs: 0` covers code and records, not data.
- **Not fixed in this session.** These are session 52's first task, after the reviewed code has a
  stable state.

**Checks.**
- **A first full chain** (15:34:08Z to 15:38:17Z) ran before EXP-0043's harness cases were added:
  - `python3 -m research.reproduce` printed `36 cases: 32 match, 3 needs local transcripts, 1 not
    reproducible`, `uncommitted inputs: 0`;
  - all 5 gates passed (unit_tests 1163 tests OK, 1 skipped; F1 0.9388);
  - the frozen, pool and review checks were ok.
- **A second chain, after the cases were added** (15:41:15Z to 15:45:31Z), **failed one test.**
  - unit_tests failed 1 of 1163: `test_masks_change_only_the_pinned_lines`. That test pins every
    masked case with the number of lines its masks change, and the three new cases were not in
    it. Their counts, 2, 2 and 1, equal EXP-0031's: the head and ledger lines only.
  - They were added to the pin at about 15:46Z, and the harness tests then ran 58 OK
    (15:46:41Z).
  - A harness mutation run started at 15:39:37Z was stopped at about 15:46Z, unused. With that
    test failing in every copy, every mutant would have counted as caught (the third review's R9).
- **The final chain, on the final code** (15:46:54Z to 15:51:11Z):
  - `python3 -m research.reproduce` (to 15:48:09Z) printed `40 cases: 32 match, 6 needs local
    transcripts, 2 not reproducible`. Its `uncommitted inputs: 6` are this session's until the
    runner commits them: the harness file, the EXP-0043 record and its four outputs.
  - `python3 -m gates check` passed all 5 gates: evaluator_integrity, no_secrets, file_size,
    unit_tests (**1163 tests, OK, 1 skipped**, 180.6 s; 1160 before, plus the drill's 3) and
    benchmark_non_regression (F1 0.9388, equal to the champion).
  - The frozen, pool and review checks gave `ok: 156 entries`, `ok: 7 candidates` and `ok: 7
    records`, each with 0 problems.
- **Harness mutation check** (`python3 -m research.experiments.exp_0037_mutations`, 15:46:50Z to
  15:54:38Z) printed `32 mutations, 32 caught, 0 survived, 0 invalid`, on the final code.
  - Each mutant failed the tests written for it.
  - Only V3's broader mask fails the mask pin, which is what the pin is for.
- **Earlier:**
  - with `--local` (15:39:07Z), EXP-0043's and EXP-0031's local cases gave `9 cases: 7 match, 2
    not reproducible`;
  - the drill tests ran 15 OK (15:20:58Z), and the drill mutants 5 of 5 caught (15:21:04Z to
    15:23:21Z).
- **After the final chain** only markdown changed: two sentences and the status line of the
  EXP-0043 record, a few lines of the EXP-0037 record, and this report's Checks and Cost
  paragraphs.

**Cost.**
- No experiment model calls.
- One subagent ran, the harness Reviewer: 264,990 tokens, which the ledger misses.
- The session did not end its turn before its final reply, and every background job and timer had
  finished before that reply. So its ledger row should be whole (owner item 7;
  `python3 -m research.experiments.exp_0031_ledger_check` can confirm it).

## Runner session 52 (self_improvement, from about 15:58Z)

*Written during the session; the final paragraph lists the checks run before it ended.*

**Start.** The tree was clean at `4b59b4c`, session 51's commit. There was no owner input:
- ADR-0004 and ADR-0005 line 3 still say proposed;
- nothing approves the values 0.2 promotion proposal (EXP-0042).

`python3 -m research.reproduce --require-committed` (15:59:07Z to 16:00:20Z) printed `40 cases:
32 match, 6 needs local transcripts, 2 not reproducible` and `uncommitted inputs: 0`, as the
handoff expected.

**Handoff check (for self_improvement).** Session 51's prose note, this session's NL observation,
was accurate on everything checked:
- the commit and its contents;
- the step-0 counts;
- the phase times;
- the start bound ("at the latest at about 16:35Z"; the session started at about 15:58Z);
- the third review's nine findings, and where the Reviewer's probe and its outputs are.

Its work list again held more than one session could do. Session 52 took its step 1, the review
fixes, and its step 2, session 50's C3 pair.

**Task (self_improvement): the third review of the reproduction harness, answered**
(`research/experiments/EXP-0037/review.md`, Response to the third review, continued). Each fix is
made in place with a test and a mutant. No capture was re-captured and no frozen file was edited.
- **R1 (medium).** "Uncommitted inputs" missed every data file a driver opens by a path it builds.
  - Each run now loads an audit hook through `sitecustomize` on `PYTHONPATH`, so every Python
    process the driver starts loads it too. The hook records the tree files the run opens or
    imports, and the committed check covers them as well.
  - On the real tree: 279 files for 33 runs, 196 of them files the sources do not show. The
    largest counts are the ones the Reviewer found (call-costs 172, EXP-0042/analysis 51,
    EXP-0034/heldout 40).
  - **All of them are committed**, so the gap hid nothing today. Run times did not change.
- **R2, R3, R5 to R9 (low), fixed** (R3 only partly, as the fourth review found below):
  - an ignored input is reported (R2), except the local state that the transcript cases read by
    design;
  - a deleted tracked input or module is reported (R3), unless the deletion is staged;
  - `--capture` fails when a capture is refused (R5);
  - a package wins over a module file of the same name, as in Python (R6);
  - the suite's real cases run in a copy of the tree, so an edit made meanwhile no longer fails
    the unit_tests gate (R7);
  - paths are read unquoted (R8);
  - the mutation check runs a control first and stops if it fails, and a fixture error is no
    longer a catch (R9).
- **W11's last four probes now fail.** These are a killed mutant row marked not applied, a failing
  EXP-0031 baseline, and EXP-0027/conformance's `pinned_equal` or `rehashed` changed. Each new
  link follows from a record line together with the driver's code, or from the committed
  conformance file.
- **Not done:** R4 (latent: a sandboxed driver may change other files of its copy) and the loose
  links of W1, W2 and W3.

**A fourth review of these fixes** (`research/experiments/EXP-0037/review.md`, Fourth review;
brief `EXP-0037/review4_brief.md`, hashed before the launch). A fresh Reviewer ran from about
16:38:30Z to 16:47Z, while the Developer edited nothing in the tree.
- **Verdicts.** R2 and R5 to R9 fixed; R1 and R3 partly; R4 not fixed (as stated); W11 partly. It
  found no defect in the C3 driver, which applies the frozen driver's rule exactly.
- **New findings: Q1 to Q7, all low or very low,** each reproduced by a probe except Q7. Examples:
  a deletion staged with `git rm` is missed (Q1); a write-only open counts as an input (Q3);
  `WHOLE_ROW` accepts killed rows with 0 failures and 0 errors, which the driver cannot print (Q5).
- **The record's R1 and R3 rows are corrected.** "Fixed" was too strong.
- **None of Q1 to Q7 is fixed yet.** Each needs a test, a mutant and another 14-minute mutation run,
  which did not fit before the phase ended.

**Session 50's C3 pair, reproduced.** A new driver, `research/experiments/exp_0043_c3_last.py`,
applies the frozen `exp_0022.py`'s rule for the last sender to the committed copies of session
50's handoff files. It printed 13,076 against 7,197 characters, ratio 1.8169, the same pair and
sha256 as `EXP-0043/results.json`. The new harness case `EXP-0043/c3-last` (41 cases in all) links
its capture to the record's C3 table, EXP-0043 line 381.

**Checks.**
- **On the real tree, mid-session.** The harness with the hook (16:10:00Z to 16:11:12Z) printed
  `40 cases: 32 match, ...`, `run-time inputs: 275 tree files opened by 32 runs` and `uncommitted
  inputs: 2`, the two harness files then edited. The per-case probe followed
  (`research/experiments/EXP-0037/r1_opened.py`, 16:12:49Z to 16:15:45Z).
- **The harness tests** ran 75 OK at 16:22:25Z (`tests.test_reproduce`, `test_reproduce_cli`,
  `test_exp_0037_mutations` and `test_exp_0043_c3_last`).
- **A first mutation run** started at 16:12:47Z, before the W11 links, and was stopped unused at
  about 16:21Z. Those links changed the harness and its tests, so only a run on the final code
  counts.
- **The final chain, on the final code** (16:22:53Z to 16:27:12Z):
  - `python3 -m research.reproduce` (to 16:24:08Z) printed `41 cases: 33 match, 6 needs local
    transcripts, 2 not reproducible` and `run-time inputs: 279 tree files opened by 33 runs`. Its
    `uncommitted inputs: 5` are this session's files until the runner commits them: the two
    harness files, the C3 driver, its capture and the EXP-0043 record.
  - `python3 -m gates check` passed all 5 gates: evaluator_integrity, no_secrets, file_size,
    unit_tests (**1180 tests, OK, 1 skipped**, 183.7 s; 1163 before, plus this session's 17) and
    benchmark_non_regression (F1 0.9388, equal to the champion).
  - The frozen, pool and review checks gave `ok: 156 entries`, `ok: 7 candidates` and `ok: 7
    records`, each with 0 problems.
- **Harness mutation check** (`python3 -m research.experiments.exp_0037_mutations`, 16:22:49Z to
  16:36:39Z, on the final code). Its control, the unmutated copy, passed 57 tests first. It then
  printed `46 mutations, 46 caught, 0 survived, 0 invalid`. Each new mutant failed the test written
  for it. The output is `research/experiments/EXP-0037/mutations_s52.txt`.
- **After the final harness run (16:24:08Z),** only markdown changed: the EXP-0037 record and
  review, and this report. Some of those edits were made while the gates ran, but no test reads
  these files (checked with a search of `tests/`). Two files were added: the mutation output at
  about 16:37Z, and the fourth review's brief at 16:38Z.

**Cost.**
- No experiment model calls.
- One subagent ran, the fourth Reviewer: 147,439 tokens, which the ledger misses.
- The session did not end its turn before its final reply, so its ledger row should be whole
  (owner item 7).

## Runner session 53 (self_improvement into git_checkpoint, from 16:55:11Z)

*Written during the session; the final paragraph lists the checks run before it ended.*

*Heading corrected by session 54: it said "into git_checkpoint and report_next_cycle". The
runner's record ends this session at 17:38:57Z (`ended_at` in
`orchestrator/state/sessions/session_0053.json`; the `at` of its `ledger.jsonl` row), 49 s before
report_next_cycle began at 17:39:46Z. The phases in its task labels below are the ones the plan
gives each task, not the clock's.*

**Start.** The tree was clean at `cdebbad`, session 52's commit. It holds the harness fixes, the C3
driver, its capture and test, the R1 probe and its output, and the records the handoff listed.
There was no owner input:
- ADR-0004 and ADR-0005 line 3 still say proposed;
- nothing approves the values 0.2 promotion proposal (EXP-0042).

`python3 -m research.reproduce --require-committed` (16:55:41Z to 16:56:54Z) printed `41 cases: 33
match, 6 needs local transcripts, 2 not reproducible`, `run-time inputs: 279 tree files opened by
33 runs` and `uncommitted inputs: 0`, as the handoff expected. Its exit status was not captured:
the chain's last command was `date`.

**Handoff check (for self_improvement).** Session 52's packet, this session's TBS observation, was
accurate on everything checked:
- the commit's contents;
- the step-0 counts;
- the phase times;
- the start. It said "probably starts in self_improvement with under 20 minutes of it left", and
  the session started at 16:55:11Z, 15.8 minutes before 17:10:58Z;
- the owner items.

**Task 1 (git_checkpoint and report_next_cycle): the Cycle 3 summary** (ADR-0005 §10).
- **The usage audit, rebuilt.** `python3 -m research.experiments.session_usage --out
  orchestrator/token_ledger/cost_state_audit.json` wrote 52 sessions, `consistent`. Its 37
  earlier entries are unchanged (a scratch build compared entry by entry), and sessions 38 to 52
  were added. `tests.test_session_usage` and `tests.test_summary_numbers` ran 36 tests OK.
- **The summary**, the section "Cycle 3 summary" above. Its parts are the deliverables, what Cycle
  3 established, process lessons, what failed or is still open, token use, the owner decisions
  (9 new items) and the next-cycle priorities. The session also updated the Status paragraph, the
  objective 6 row, a final-state paragraph and two sentences of the Deliverables list. It added
  the two directive §5 items the summary lacked: the tests and experiments, and the next-cycle
  priorities.
- **The fact-check.** A fresh general-purpose subagent was launched at about 17:02Z, with a
  17:40Z deadline. It was told to check every claim and figure in those parts against the data
  files, the records and the session sections, and to recompute the token figures from the
  committed audit. It reported at about 17:18Z (936 s, 184 tool uses, 220,344 tokens; the
  ledger misses them). It used two read-only subagents of its own, and confirmed at source each of
  their findings that it kept.
  - **Every token figure recomputed exactly.**
  - **18 findings**: 2 wrong, the others misleading, unsupported at the time, or unclear wording.
    (Noted by session 54: F9, below, is a third wrong count, which fits none of those classes. The
    fact-checker's own file, `orchestrator/state/s53/fc_findings.md`, git-ignored, labels only F16
    "wrong", and F9 and F18 "outside the checked parts".)
    Each was checked against its source before it was applied, and all 18 were applied:
    - **Wrong (F16):** "unlike EXP-0024's assembly". EXP-0024's assembly was also written before
      any held-out call (EXP-0024 line 680). The process lesson and session 44's section, where
      the error started, are corrected.
    - **Wrong, in session 44's section (F18):** its fact-check had 4 wrong and 3 misleading items
      (`EXP-0034/results_factcheck.md`, W1 to W8), not 3 and 4. Corrected there.
    - **In "Plan and owner input" (F9):** Cycle 2 has 9 owner items, not 8. Corrected there.
    - **Misleading, and now reworded:**
      - F1: 51.8% is the share of sessions 41 to 52's main transcripts; for sessions 41 to 47 it
        is 97.9%.
      - F3: EXP-0043's 468.6M is main-thread tokens (60.8%); with subagents, 543.6M.
      - F5: REV-0007's batch found nothing, so "defects in every review" holds only for the code,
        plan, harness and drill reviews.
      - F6: of what remains of R3, the unpushed candidate work is the second review's reading,
        not drilled.
      - F7: EXP-0043's sources also hash the run state.
      - F8: the open harness items include W11's last link and the capture freeze.
      - F10: REV-0007's pass used scorer version 3, whose diff has had no review.
      - F11: Q4 is on the authors' workspaces, and 0.95 is only the surface rules' precision bar.
      - F15: the list of reviews in brackets was partial.
      - F17: the `--local` match predates session 52's harness changes (rerun below).
    - **Wording:** F12 (carried results, not values), F13 (the 62 packets of both frozen task
      sets), F14 (USD 1.74 is EXP-0042's spend).
    - **Unsupported at the time:** F2 (this section did not exist yet) and F4 (the step-0 command
      and its exit status; both are stated above).

**Task 2 (report_next_cycle): the Cycle 4 plan**, `research/decisions/ADR-0006-cycle4-plan.md`
(proposed). Written from the summary and `orchestrator/cycles.json` "4", it has a release
candidate, the final report in two steps, linker v2, the fidelity search, the installation guide
and check, a records manifest and the phase table.
- **Its review.** A fresh Reviewer, launched at about 17:06Z, reported at about 17:19Z (760 s, 95
  tool uses, 187,575 tokens). It found 22 findings: 1 high, 11 medium and 10 low.
- **The high one (A1):** the first draft defined the release candidate as the last commit of
  Cycle 4 whose checks pass. No session can see or check that commit. The plan now freezes the
  code at 03:30:10Z, and the release candidate is HEAD as verified then, with its SHA recorded.
- **The first draft also gave the freeze as 05:10:58Z** (A2), which is when self_improvement ends.
- All 22 were applied. The ADR's "Review" section lists each one with its change.

**Task 3 (the handoff's step 2, as time remained): the fourth harness review's Q1, Q3, Q5 and Q6**
(`research/experiments/EXP-0037/review.md`, Response to the fourth review, continued). Each was
fixed in place with a test and a mutant. No capture was re-captured and no frozen file was edited.
- **Q1:** a deletion staged with `git rm` is now reported, through HEAD's file list.
- **Q3:** an open that only writes is no longer counted as an input.
- **Q5:** `WHOLE_ROW` requires a failure or an error.
- **Q6:** a deleted tracked file the run tried to open is now reported. The CLI's count still
  counts only files.
- **Q2, Q4 and Q7** are stated as limits.
- The four harness test modules ran 78 tests OK (17:12:57Z to 17:13:16Z).
- The five new or rewritten mutants were run alone first, and each was caught by its own test
  (17:13:26Z to 17:15:01Z).
- **The mutation check on the final code** (`python3 -m research.experiments.exp_0037_mutations`,
  17:15:19Z to 17:31:19Z). Its control, the unmutated copy, passed 60 tests first. It then printed
  `50 mutations, 50 caught, 0 survived, 0 invalid`, and each new mutant failed only the test
  written for it. The output is `research/experiments/EXP-0037/mutations_s53.txt`.

**Checks.**
- **The final chain, on the final code** (17:32:05Z to 17:36:29Z), with the exit status of the
  harness runs and the gates captured:
  - `python3 -m research.reproduce` (to 17:33:18Z, exit 0) printed `41 cases: 33 match, 6 needs
    local transcripts, 2 not reproducible`. It also printed `run-time inputs: 279 tree files
    opened by 33 runs`, the same count as at the start. Its `uncommitted inputs: 2` are this
    session's two harness files, until the runner commits them.
  - `python3 -m research.reproduce --only EXP-0031 EXP-0043 --local` (to 17:33:27Z, exit 0)
    printed `10 cases: 8 match, 2 not reproducible`. So all six local-transcript cases match on the
    final harness (the fact-check's F17).
  - `python3 -m gates check` (to 17:36:28Z, exit 0) passed all 5 gates: evaluator_integrity,
    no_secrets, file_size, unit_tests (**1183 tests, OK, 1 skipped**, 180.6 s; 1180 before, plus
    this session's 3) and benchmark_non_regression (F1 0.9388, equal to the champion).
  - The frozen, pool and review checks gave `ok: 156 entries`, `ok: 7 candidates` and `ok: 7
    records`, each with 0 problems.
- **After the final chain**, only markdown changed: this report (its Checks and Cost paragraphs
  and three wordings of the summary), and one Limits bullet in the EXP-0037 record (Q2, Q4 and Q7).
  The git-ignored handoffs changed too. No test reads these files (a search of `tests/`).

**Cost.**
- No experiment model calls.
- Two subagents ran: the summary's fact-checker (220,344 tokens) and the plan's Reviewer (187,575
  tokens), as the Agent tool reported them. Each started read-only subagents of its own (two and
  one), whose share of those totals is not known. The ledger misses all of them.
- The session did not end its turn before its final reply, and every background job had finished
  before that reply. So its ledger row should be whole (owner item 7).

## Runner session 54 (report_next_cycle, from 17:42:13Z): the report read as a whole

*Written during the session; the final paragraph lists the checks run before it ended.*

**Start.** The tree was clean at `c100ff9`, session 53's commit, which holds the files the handoff
(the prose form) listed. There was no owner input: line 3 of ADR-0004, ADR-0005 and ADR-0006 still
says proposed, and nothing approves the values 0.2 promotion proposal (EXP-0042).
`python3 -m research.reproduce --require-committed` (17:42:39Z to 17:43:52Z, exit 0) printed `41
cases: 33 match, 6 needs local transcripts, 2 not reproducible`, `run-time inputs: 279 tree files
opened by 33 runs` and `uncommitted inputs: 0`, as the handoff expected.

**Why this task.** The session started with about 69 minutes of Cycle 3 left. Session 53's handoff
named one task for a session that starts before the boundary. It was to make no code edits, since a
code fix needs a 15-minute mutation run and the gates, and the cycle's last commit should be
stable. Instead, read this report as a whole, as session 40 did for Cycle 2. Fix each
contradiction with a marked correction, without rewriting the summary, and record each change
here.

**How.**
- **A fresh reader.** A general-purpose subagent was given the report's layout, what counts as a
  contradiction, and the records the report cites, but no conclusion. It could use only Read,
  Grep, Glob and Write, and could write only to a git-ignored scratch file. Launched between
  17:42Z and 17:44Z, it reported after 670 s (65 tool uses, 182,260 tokens as the Agent tool
  reported them; the ledger misses them). It found 7 conflicts, C1 to C7, and none of them touches
  a figure.
- **Checking and applying.** Session 54 checked each finding against the section or record it
  cites before changing the text. It made the changes in a git-ignored copy of the report while
  the reader was still reading, so the reader's line numbers stayed valid. It copied the result
  over the report once the reader had reported.
- **A second pass.** A second fresh subagent then checked the session sections against the
  records they cite: the experiment, review, pool and frozen records, and the two review files.
  It worked under the same rules, with its own scratch file, and was told to ignore the summary and
  this section. Launched at about 17:57Z, it reported after 470 s (106 tool uses, 224,977 tokens as
  the Agent tool reported them; the ledger misses them). It found 3 conflicts, K1 to K3. It also
  sampled figures in all 13 sections and found each other one as its record states it.

**What changed.** No figure was refreshed. Each change is marked in place ("corrected by session
54", "noted by session 54" or "added by session 54").

| # | Where | Was | Now | Evidence |
|---|---|---|---|---|
| C1 | Summary, Process lessons (the ledger lesson) | "Sessions 41 to 47 ended their turns to wait" | They "ended their turns before their final reply": 41 to 44 and 47 to wait, and 45 and 46 once, when their work was done, with background timers still running that re-invoked them | Sessions 45's and 46's Cost paragraphs. The audit confirms both rows are cut short: they equal the last 4 of 197 and the last 5 of 308 messages (`orchestrator/token_ledger/cost_state_audit.json`). |
| C2 | Session 53's heading | "self_improvement into git_checkpoint and report_next_cycle" | "self_improvement into git_checkpoint", with a marked note under the heading. The task labels are unchanged; the note says they name the plan's phase for each task | `orchestrator/state/sessions/session_0053.json` and session 53's `ledger.jsonl` row: it ended at 17:38:57Z. report_next_cycle began at 0.90 of the cycle, 17:39:46Z (`orchestrator/runner.py` PHASES). Session 54 found this too, independently, with a script over `orchestrator/state/run_state.json` (below). |
| C3 | Plan and owner input, runner defects R1 to R5; and session 45's R3 bullet | R3 described as a runner defect for the owner | The same text, plus a note that sessions 48 and 49 found R3 to be the drill's own (E8), and where what remains of it is listed (the summary's owner item 5; session 49's Task 3). Session 54 added the note to session 45's bullet as well | The Deliverables list above (already corrected there), session 48's E8, session 49's Task 3, and `EXP-0038/review.md`. |
| C4 | Plan and owner input (EXP-0037's finding 6), and session 45's section | The hashed handoff copy "would fix this for the Cycle 3 rerun"; it "keeps the Cycle 3 rerun reproducible" | Both kept, each with a note. Session 51 took the copy, and EXP-0043/c3-last reproduces the last pair from it. EXP-0043's main result is still not reproducible, because its sources also hash the run state | Sessions 51's and 52's sections, the summary's Deliverables table, and the harness's own reason for `EXP-0043/results` (step 0's output). |
| C5 | Objectives table, objective 1 row | "scorer frozen before the batch existed" | "scorer written before the batch existed and frozen before any run on it", the record's wording | `EXP-0039-renderings-candidates.md`: version 2, the frozen one (12:17:50Z), "was changed while the batch writer was still working". Session 46 listed it in `research/frozen.json` together with the batch. Whether the batch file existed at 12:17:50Z is not recorded, so the stronger claim is unsupported. |
| C6 | Summary, Failed, unverified or still open | `packet02.load`'s defect listed under "Carried from Cycle 2" | Its own bullet, "Found in Cycle 3" | Owner item 9 lists it among the items "added or sharpened in Cycle 3". Session 48 found it, and ADR-0006 calls it "Carried from Cycle 3". |
| C7 | Summary, Failed, unverified or still open (the drill) | Only the runner defects and the SIGKILL drill were left open | Added: the second review's E4 and E5 (both low), and the kill after the candidate commit, which is not drilled | `EXP-0038/review.md`, "Still not changed" after session 51. Sessions 49 and 50 list E3 to E7 as not changed, and session 51 dealt only with E7, E6 and E3. |
| K1 | Session 45, "Found while building it" | EXP-0027's 2 changed rows differ "because later sessions added cases" | The same text, plus a note: only row 129 changed because session 31 added cases, and row 132 changed with session 31's code | Session 49's W2, `EXP-0037/review.md` (the W2 response), and the EXP-0037 record: "added cases (13 then, 17 now) and changed the code". |
| K3 | Session 53, the fact-check's classes | "18 findings: 2 wrong, the others misleading, unsupported at the time, or unclear wording" | The same text, plus a note: F9, listed below it, is a third wrong count, which fits none of those classes | The section's own list (F9: "Cycle 2 has 9 owner items, not 8"). The fact-checker's file (`orchestrator/state/s53/fc_findings.md`, git-ignored) labels only F16 "wrong", and F9 and F18 "outside the checked parts". |

These parts now mention this session: the Status paragraph, the summary's opening, and the
Deliverables table's "This report" row, which said "Sessions 41 to 53 each have a section".

**Left as is:**
- **K2: session 46's report times for REV-0003 and REV-0004** ("about 12:12:32Z and 12:13:38Z").
  They are the launch time plus the Agent tool's durations, as EXP-0039 gives them. The review
  records' `reported_at` values are 12:13:12Z and 12:14:14Z, 40 s and 36 s later. "About" covers
  the gap, and each source is right about what it measures.
- **Session 53's task labels**, "Task 1 (git_checkpoint and report_next_cycle)" and "Task 2
  (report_next_cycle)". They name the phase the plan gives each task. The note under the heading
  says so.
- **A git-ignored scratch script cited as a command**, `orchestrator/state/s47_make_classify.py`
  (session 47, the sort of 39 leaks). A clone cannot rerun it. Session 40 noted four such
  citations in Cycle 2. This is not a contradiction, so the text is unchanged. ADR-0006 §10's
  manifest of git-ignored records is where it belongs.
- **ADR-0006 does not list the drill's E4 and E5.** Its §7 lists the harness's known defects only.
  This is a plan, not a contradiction, so it is unchanged. Cycle 4's sessions can weigh them; both
  are drill changes, not runner changes.
- **Items the reader could not check, which session 54 then checked.** None is a contradiction.
  - **Every Cycle 3 push was read back as verified.** In `orchestrator/state/run_state.json`'s
    events, each of sessions 41 to 53 has an `integrated` event (passed gates, committed) and a
    `pushed` event ending "(verified)". Session 43's first push failed with a remote Internal
    Server Error (09:52:39Z), and the retry was verified.
  - **The all-experiments call totals.** `python3 -m research.experiments.call_costs` printed
    `total 2,316 0 9,798,275 6,451,846 29.26`, `smoke 7 0 14,142 2,660 0.09` and `audit: clean`.
    EXP-0034 has 393 calls and USD 8.91, and EXP-0042 has 192 calls and USD 1.74, as the summary
    says.
  - **The review records.** In `research/review/records/`, REV-0001 has 14 findings (3 high),
    REV-0003 has 8, REV-0004 has 12 (1 high), and REV-0006 has 10 (1 high, 4 medium, 5 low). The
    batch results are `failed` for REV-0002 and REV-0005, and `passed` for REV-0007. All of this
    is as the sections say.
- **Still unchecked:** the subagent token figures the sections quote. They come from the Agent
  tool's reports, which only the git-ignored transcripts hold.

**Checks session 54 made itself.** Each used a git-ignored script in `orchestrator/state/`
(`s54_paths.py`, `s54_commits.py`, `s54_hashes.py`, `s54_times.py`; `s40_tables.py`):
- **Every cited path exists**, except the three Cycle 4 deliverables the next-cycle priorities
  name: `docs/INSTALL.md`, `reports/CYCLE_04.md` and `reports/FINAL_RESEARCH_REPORT.md`.
  - Two cited paths are git-ignored. One is `orchestrator/state/run_state.json`, which the summary
    calls git-ignored. The other is session 47's scratch script (above).
  - Every `python -m` module cited has a committed file. (`DRIVER`, in session 45's section, is a
    placeholder.)
- **The report's 5 tables** (6 with this section's) have every row as wide as its header.
- **Every commit id cited names a commit.** Each section's starting commit is the previous
  session's work commit; for session 41 it is `d88f5fd`, the Cycle 2 checkpoint.
- **Every cited sha256 prefix of a final file matches today's file and `research/frozen.json`.**
  These are:
  - the REV-0002 batch (`e8bed887…`);
  - the EXP-0034 driver (`fc17d0d2…`);
  - values 0.2 (`03492bb4d79f...`);
  - the REV-0007 batch (`d1f9edb96570...`);
  - batch scorer version 3 (`7177a25de004...`);
  - the EXP-0042 driver (`16f0b59d0265...`).

  The labeller brief (`02a0e23d…`) matches today's file. The other prefixes name earlier driver
  versions, as the text says.
- **Session headings.** Each heading's start time is 3 to 17 s after the runner's `started_at`,
  where the heading gives seconds; the gap is the time to the session's first command. Each
  heading names the phase the runner's clock gives at that time. The only heading that names a
  phase its session never reached is session 53's (C2).
- **Copies of the corrected wordings.** Session 54 searched the committed Markdown files for each
  wording changed for C1 to C5. It found no copy outside this report, except session 45's copies of
  C3 and C4, which now carry the same notes.

**Process lessons:**
- **A fact-check of the summary did not reach the frame again**, as session 40 found for Cycle 2.
  Session 53's fact-checker covered the summary and found 18 problems. This read found 3 more in
  the summary (C1, C6, C7) and 4 outside it: in "Plan and owner input" (C3, C4), the objectives
  table (C5) and a session heading (C2). The summary's three are each a conflict with a session
  section or record, not a wrong figure. The second pass found 2 more, in session sections (K1,
  K3).
- **Fixing in a copy while the reader reads** kept its line numbers valid. Session 54 could check
  and apply each finding as it appeared in the reader's running file, without waiting for the
  final reply.
- **A session heading's phase is a checkable claim.** Comparing it with the runner's clock takes
  one script, and it found C2 independently of the reader.

**Handoffs.** Both forms were first written at about 17:46Z, when `handoff_fresh` printed `ok
(fresh)` for both, and were rewritten as the work went on. The TBS packet composes and verifies as
`ready`. Session 55, an odd number, receives the packet. It should start in Cycle 4's
research_planning: this session ends with under 10 minutes of Cycle 3 left, so the runner starts
no other session in Cycle 3.

**Cost.**
- No experiment model calls.
- Two subagents ran: the reader (182,260 tokens) and the second checker (224,977 tokens), as the
  Agent tool reported them. Both briefs said not to start subagents. The ledger misses both.
- The session did not end its turn before its final reply. It waited with foreground waits of
  under 120 s (`orchestrator/state/s53/wait_for.py`), and every background job had finished before
  that reply. So its ledger row should be whole (owner item 7).

**Checks.**
- **A first run, on the edited report** (18:04:43Z to 18:08:57Z, both exit 0), after C1 to C7
  and K1:
  - `python3 -m research.reproduce` printed `41 cases: 33 match, 6 needs local transcripts, 2 not
    reproducible`, `run-time inputs: 279 tree files opened by 33 runs` and `uncommitted inputs:
    0`. With the report edited and not committed, that shows no case reads it.
  - `python3 -m gates check` passed all 5 gates: evaluator_integrity, no_secrets, file_size,
    unit_tests (1183 tests, OK, 1 skipped, 181.0 s) and benchmark_non_regression (F1 0.9388,
    equal to the champion).
- **A second run** (18:10:07Z to 18:14:22Z), after every correction, K3's included:
  - `python3 -m research.reproduce` (to 18:11:20Z, exit 0) printed `41 cases: 33 match, 6 needs
    local transcripts, 2 not reproducible`, `run-time inputs: 279 tree files opened by 33 runs` and
    `uncommitted inputs: 0`.
  - `python3 -m gates check` (to 18:14:21Z, exit 0) passed all 5 gates: evaluator_integrity,
    no_secrets, file_size, unit_tests (**1183 tests, OK, 1 skipped**, 180.9 s) and
    benchmark_non_regression (F1 0.9388, equal to the champion).
  - The frozen, pool and review checks gave `ok: 156 entries`, `ok: 7 candidates` and `ok: 7
    records`, each with 0 problems.
- **The final run** (18:15:28Z to 18:19:43Z), after the frame's mentions of this session, on the
  tree as committed apart from this paragraph:
  - `python3 -m research.reproduce` (to 18:16:41Z, exit 0) printed `41 cases: 33 match, 6 needs
    local transcripts, 2 not reproducible`, `run-time inputs: 279 tree files opened by 33 runs` and
    `uncommitted inputs: 0`.
  - `python3 -m gates check` (to 18:19:42Z, exit 0) passed all 5 gates: evaluator_integrity,
    no_secrets, file_size, unit_tests (**1183 tests, OK, 1 skipped**, 179.9 s) and
    benchmark_non_regression (F1 0.9388, equal to the champion).
  - The frozen, pool and review checks gave `ok: 156 entries`, `ok: 7 candidates` and `ok: 7
    records`, each with 0 problems.
  - `git status --short` showed only ` M reports/CYCLE_03.md`.
- **After the final run**, only this Checks paragraph changed, and the git-ignored handoffs.
  `python3 -m research.experiments.handoff_fresh` printed `ok (fresh)` for both forms. No test
  reads this report. In `tests/`, the only test that reads a real report is
  `test_summary_numbers`, and it reads `reports/CYCLE_01.md`. The recovery drill's and the
  runner's tests read the reports of temporary repositories. The harness's run above, made with
  the report edited, shows that no case reads it either.

<!-- runner:begin (generated by orchestrator/runner.py from recorded state; do not edit) -->
## Runner record

- Run: `run-976d7098`, cycle 3 window 2026-11-04T06:51:46Z to 2026-11-04T18:51:46Z
- Actual start: 2026-11-04T06:51:50Z; checkpoint at: 2026-11-04T18:51:46Z
- Active (agent sessions): 11.36 h; paused: 0.00 h; idle/overhead: 0.64 h
- Sessions: 14 (14 committed after passing gates)
- Work commit: `59df30f9fef8e1c95622eb349d02454f76842d1c` on `dev/tbs-autonomous-research`; pushed and read back from remote: yes
- This report is committed on top of the work commit and tagged `tbs-cycle-03` if that tag did not already exist
- Tokens (all types, from CLI usage reports): 521,599,441 across 14 sessions; input 3,718, output 1,392,538, cache write 2,845,000, cache read 517,358,185
- Research champion: {"benchmark": "elicitation_v1", "commit": "8cf7ffe102f6b59a220571c72e8edf2296af8ec8", "f1": 0.9388, "precision": 0.9583, "promoted_at": "2026-11-03T07:09:10Z", "recall": 0.92}
- Candidates that failed gates: 0
- Pauses: 0
<!-- runner:end -->
