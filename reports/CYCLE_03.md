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

## Objectives (`orchestrator/cycles.json`, "3")

| Objective | Where | State |
|---|---|---|
| Research Orchestrator with independent Developer and Reviewer roles | ADR-0005 §2; `research/review/` | Built (session 41): brief template, review records and validator; first reviews REV-0001 and REV-0002 |
| Trusted Evaluation Gates (extend; never weaken) | ADR-0005 §3; `research/frozen.json` | Built (session 41): a 42-file registry checked by the `unit_tests` gate; not pinned by the owner |
| Evolutionary research loop with a Candidate Pool | ADR-0005 §4; `research/candidates/pool.json` | Built (session 41): 4 candidates and the validator; no generation run yet |
| Paired NL vs TBS communication benchmarks | ADR-0005 §5; `cross_context_v2` | Task check and draft briefs (session 41); not pre-registered |
| Alternative Concept Representations | ADR-0005 §6 | Not started |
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
