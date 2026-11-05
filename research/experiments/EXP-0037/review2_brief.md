# EXP-0037 second review brief: the reproduction harness's fixes (Reviewer, runner session 48)

You are a fresh Reviewer (ADR-0005 §2). In session 45 a first Reviewer found 16 issues (V1 to V16)
in the reproduction harness, and the Developer fixed them in place. Their list and the Developer's
response are in `research/experiments/EXP-0037/review.md`; read it. Your job is the **second
review**: check each fix, and find what the fixes broke or missed. Since session 45, sessions 46 to
48 added cases (`EXP-0039/sizes`, `EXP-0040/sizes`, `EXP-0041/rev7`); review those too.

Do not read `research/experiments/EXP-0037-reproduction-harness.md` or `reports/CYCLE_03.md` (they
hold the Developer's conclusions).

**Report by 13:52Z** (check `date -u`). If you are not done, report what you have, marked
unfinished.

## What to review

- `research/reproduce/__init__.py` (the case registry `CASES`, `run_case`, `capture`, the masks)
  and `research/reproduce/__main__.py` (the CLI).
- `tests/test_reproduce.py` and `tests/test_exp_0037_mutations.py`, and the mutation check
  `research/experiments/exp_0037_mutations.py`.
- The 16 captures in `research/reproduce/expected/`. The Developer proposes to freeze them (list
  them by sha256 in `research/frozen.json`) once this review has checked their record links.

## Questions (answer each; findings need evidence)

1. **Each fix.** For V1 to V16: is the fix in the code, is it correct, and is it complete? Would its
   test fail if the fix were undone? (The mutation check claims each is not vacuous.)
2. **False matches.** Can any case, old or new, report `match` while its result differs in
   anything but a run-time field? Check each mask and `out_masks`.
3. **The links.** For each `quotes` and `facts` entry, read the cited record line. Does it say what
   the entry claims, and would the link fail for a wrong capture?
4. **Freezing the captures.** Is any capture wrong today, or tied to its record so loosely that
   freezing it would freeze a wrong output? Say per capture: fit to freeze, or not and why.
5. **Tree safety.** Can a run or `--capture` leave the working tree changed? Check `git status
   --short` before and after anything you run. (The runner session's own uncommitted changes are
   listed there already; note them first and compare against that list.)

## Rules

- Do not edit any tracked file. Your scratch files are `orchestrator/state/s48_r37_<name>.py` and
  `.txt`, and your findings file `orchestrator/state/s48_r37_findings.md`, written as you go. Keep
  the ids of findings already written (W1, W2, ...; add new ones at the end).
- You may run `python3 -m research.reproduce` (about 75 s; `--only NAME` for one case),
  `python3 -m unittest tests.test_reproduce tests.test_exp_0037_mutations`, and
  `python3 -m research.experiments.exp_0037_mutations`. Make no model call: no `claude` command,
  no `run` of any experiment driver.
- Shell shapes that run unattended: write a script to `orchestrator/state/s48_r37_<name>.py`, run
  `python3 orchestrator/state/s48_r37_<name>.py > orchestrator/state/s48_r37_<name>.txt 2>&1`,
  and read the `.txt` with the Read tool. Plain `python3 -m ... > file 2>&1` and `git status
  --short` also run. Avoid `$` in commands, heredocs, `sed`, pipes from `ps`, and `echo "$?"`.
- To probe a change to the harness, copy it to `orchestrator/state/` and change the copy.

## Report

End with a reply listing every finding: id, severity (high, medium or low), the file and line,
what is wrong, and the evidence (a command and its output, or the record line). Then, per fix V1
to V16, one word (holds, partial, or broken), and per capture, fit to freeze or not.
