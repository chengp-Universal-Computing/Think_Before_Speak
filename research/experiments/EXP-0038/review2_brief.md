# EXP-0038 second review brief: the recovery drill, version 2 (Reviewer, runner session 48)

You are a fresh Reviewer (ADR-0005 §2). In session 45 a first Reviewer found issues D1 to D9 in the
in-process recovery drill. The Developer answered D1, D3 to D5, D8 and D9 in code and tests
(version 2) and recorded D2, D6 and D7 without a code change. The findings and the Developer's
response are in `research/experiments/EXP-0038/review.md`; read it. Your job is the **second
review**: check each answer, and find what version 2 broke or missed.

Do not read `research/experiments/EXP-0038-recovery-drill.md` or `reports/CYCLE_03.md` (they hold
the Developer's conclusions).

**Report by 13:52Z** (check `date -u`). If you are not done, report what you have, marked
unfinished.

## What to review

- `research/experiments/exp_0038_recovery_drill.py` (version 2) and
  `tests/test_exp_0038_recovery_drill.py`.
- The code it exercises, unchanged: `orchestrator/runner.py`, `orchestrator/gitops.py`,
  `orchestrator/state.py`, `orchestrator/ledger.py`; the fakes in `tests/test_runner.py`.
- The plan: `research/decisions/ADR-0005-cycle3-plan.md` §8 (lines 304 to 328).

## Questions (answer each; findings need evidence)

1. **Each answer.** For D1, D3 to D5, D8 and D9: is the change correct and complete, and would its
   test fail on version 1's behaviour? For D2, D6 and D7: is recording them without a change
   justified, and is what was recorded accurate?
2. **Faithfulness.** Does each kill point stop the runner where the drill says, and does the
   restored state equal what a real SIGKILL at that line would leave?
3. **The observations.** Run the drill (`python3 -m research.experiments.exp_0038_recovery_drill
   --json orchestrator/state/s48_r38_drill.json`, about 30 s) and explain each observation from
   the runner's code. Which show a runner defect, and which are expected for a hard kill? Confirm
   with your own probe, not with the drill's labels.
4. **Tests.** Would a test pass on a broken drill (one that never kills, or kills at another point)?
5. **Side effects.** Does the drill touch the real repository, ledger, lock or environment? Check
   `git status --short` before and after. (The runner session's own uncommitted changes are listed
   there already; note them first and compare against that list.)

## Rules

- Do not edit any tracked file, and never change runner code. Your scratch files are
  `orchestrator/state/s48_r38_<name>.py` and `.txt`, and your findings file
  `orchestrator/state/s48_r38_findings.md`, written as you go. Keep the ids of findings already
  written (E1, E2, ...; add new ones at the end).
- Make no model call and start no real runner (`python3 -m orchestrator run` is forbidden). Only
  in-process runs in temporary directories, as the drill does.
- Shell shapes that run unattended: write a script to `orchestrator/state/s48_r38_<name>.py`, run
  `python3 orchestrator/state/s48_r38_<name>.py > orchestrator/state/s48_r38_<name>.txt 2>&1`,
  and read the `.txt` with the Read tool. Plain `python3 -m ... > file 2>&1` and `git status
  --short` also run. Avoid `$` in commands, heredocs, `sed`, pipes from `ps`, and `echo "$?"`.
- To probe a change to the drill, copy it to `orchestrator/state/` and change the copy.

## Report

End with a reply listing every finding: id, severity (high, medium or low), the file and line,
what is wrong, and the evidence. Then, per first-review item D1 to D9, one word (holds, partial,
broken, or recorded-accurately / recorded-inaccurately), and for each runner observation whether
you reproduced it independently.
