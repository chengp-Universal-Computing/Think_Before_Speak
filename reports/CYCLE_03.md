# Cycle 03 report: Autonomous Research & Self-Improvement

**Status: in progress.** Cycle 3 runs from 2026-11-04T06:51:46Z to 18:51:46Z (run `run-976d7098`).
Its plan is `research/decisions/ADR-0005-cycle3-plan.md` (proposed), as amended by that ADR's
"Review" section (runner session 39). Each runner session adds a "Runner session N" section below.
ADR-0005 §10 asks for the summary to be written once, near the end of the cycle, and checked with
a script or a Reviewer. At the cycle boundary the runner appends its measured record between
`runner:begin` and `runner:end` markers.

## Plan and owner input

- **The plan** is ADR-0005. It is still **proposed** (line 3), and ADR-0004 (Cycle 2) is too. No
  file in the repository records an owner decision.
- **Owner-independent work goes ahead**, in ADR-0005 §10's order: §2 to §4 first (roles, the
  candidate pool, the frozen registry), then §5 (`cross_context_v2`).
- **Owner decisions pending:** Cycle 1's items 1 to 7 (`reports/CYCLE_01.md`), Cycle 2's items 1 to
  8 (`reports/CYCLE_02.md`), and ADR-0005's "Owner decisions this plan needs" (items 1 to 7).
- **Added in session 42: an acceptance rule for checker v2 0.3's held-back batch** (EXP-0035).
  Each key-form item would get a prose twin, and a false reading would be v2 reading the key form
  when v1 does not read the twin. This separates a renderer's own defects from the check patterns'
  lack of context, which v1 shares. It is a different acceptance rule, proposed after 0.2 failed
  REV-0002, so the Developer does not adopt it alone (directive rule 6). REV-0002's rule and
  outcome stand.

## Objectives (`orchestrator/cycles.json`, "3")

| Objective | Where | State |
|---|---|---|
| Research Orchestrator with independent Developer and Reviewer roles | ADR-0005 §2; `research/review/` | Built (session 41): brief template, review records and validator; first reviews REV-0001 and REV-0002. First committed-tier batch run (session 42, EXP-0035) |
| Trusted Evaluation Gates (extend; never weaken) | ADR-0005 §3; `research/frozen.json` | Built (session 41); 62 files since session 42, checked by the `unit_tests` gate; not pinned by the owner |
| Evolutionary research loop with a Candidate Pool | ADR-0005 §4; `research/candidates/pool.json` | Built (session 41). First full step (session 42): checker v2 0.2 failed its held-back batch and is `rejected`; its failures seed 0.3 |
| Paired NL vs TBS communication benchmarks | ADR-0005 §5; `cross_context_v2` | Pre-registered (session 42, EXP-0034): 14 tasks authored blind and frozen; the analysis plan, prompts, analysis code and driver part 1 were fixed before any held-out reading; 25 review findings amended. No model call yet |
| Alternative Concept Representations | ADR-0005 §6 | Deterministic step on the four existing renderings (session 42, EXP-0036): inlining is a no-op on EXP-0024's tasks, and canonical JSON is ×2.03 with no loss. Compact and values-only are new code, not built |
| Does TBS improve its own development communication? | ADR-0005 §7 | Not started |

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
read the run files into them. That assembly was written after the data existed. This time:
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
  8 problems:
  - 3 wrong: two "both receivers" claims that held for haiku only, and a cost ratio;
  - 4 misleading: "flag rather than invent" (0.13 of arm 3S's outcomes are wrong values); a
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
