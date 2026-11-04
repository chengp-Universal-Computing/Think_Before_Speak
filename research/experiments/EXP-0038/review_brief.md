# EXP-0038 review brief: the in-process recovery drill (Reviewer, runner session 45)

You are a fresh Reviewer (ADR-0005 §2). The Developer built a recovery drill for the TBS runner and
asks you to find what is wrong with it, and to check its claims about the runner independently. Do
not read `research/experiments/EXP-0038-recovery-drill.md` or `reports/CYCLE_03.md` (they hold the
Developer's conclusions), or any `orchestrator/state/s45_*` file other than your own.

**Report by 11:58Z** (check `date -u`). If you are not done, report what you have, marked
unfinished.

## What to review

- `research/experiments/exp_0038_recovery_drill.py` (the drill) and
  `tests/test_exp_0038_recovery_drill.py` (its tests).
- The code it exercises, unchanged: `orchestrator/runner.py`, `orchestrator/gitops.py`,
  `orchestrator/state.py`, `orchestrator/ledger.py`; the existing fakes in `tests/test_runner.py`.
- The plan: `research/decisions/ADR-0005-cycle3-plan.md` §8 (lines 304 to 328) and the Review's
  item 4 (search for "A real subprocess kill needs").

The drill runs the runner in-process in a temporary git repository with a bare remote, a fake clock,
a stand-in agent and stand-in gates. It stops the runner by raising a `BaseException` at one of four
points, restores "what a kill leaves" (the state file as it was on disk at the kill, and a lock file
naming a dead pid), resumes with a new `Runner`, and reports observations.

## Questions (answer each; findings need evidence)

1. **Is the kill faithful?** Does restoring the state file and writing a dead-pid lock leave the
   repository, ledger, session files and state as a real SIGKILL at that line would? What does the
   drill fail to model (a `finally`, an `atexit`, a buffered write, the ledger append)?
2. **Are the kill points where they claim?** Session, gates, between commit and push, and inside the
   cycle checkpoint between creating and pushing the tag.
3. **The runner's behaviour.** Run the drill (`python3 -m research.experiments.exp_0038_recovery_drill`,
   about 30 s; `--point session|gates|push|checkpoint_tag` for one) and read its JSON. From the
   runner's code, explain each observation. Which observations show a runner defect, and which are
   expected for a hard kill? Confirm or refute with your own probe, not with the drill's labels.
4. **Tests.** Would a test pass on a broken drill (for example a drill that never kills, or kills
   at a different point)? Name the change.
5. **Side effects.** Does the drill touch the real repository, the real ledger, the real lock or the
   environment after it returns? Check `git status --short` before and after.
6. **Anything else** that makes the drill's conclusions unsafe for the owner.

## Rules

- Do not edit any file under `research/`, `tests/`, `tbs/`, `docs/`, `gates/` or `orchestrator/`
  except your own scratch files `orchestrator/state/s45_drev_*.py` and `.txt`, and your findings
  file `orchestrator/state/s45_drev_findings.md`. Never change runner code.
- Make no model calls and start no real runner (`python3 -m orchestrator run` is forbidden). Only
  in-process runs in temporary directories, as the drill does.
- Shell shapes that run unattended: write a script to `orchestrator/state/s45_drev_<name>.py`, run
  `python3 orchestrator/state/s45_drev_<name>.py > orchestrator/state/s45_drev_<name>.txt 2>&1`, and
  read the `.txt` with the Read tool. Plain `python3 -m ... > file 2>&1` and `git status --short`
  also run. Avoid `$` in commands, heredocs, pipes from `ps`, and `echo "$?"`.
- To probe a change to the drill, copy it to `orchestrator/state/` and change the copy.

## Report

Write findings to `orchestrator/state/s45_drev_findings.md` as you go. End with a reply listing every
finding: an id (D1, D2, ...), severity (high, medium or low), the file and line, what is wrong, and
the evidence. Say which questions found nothing, and state for each runner observation whether you
reproduced it independently.
