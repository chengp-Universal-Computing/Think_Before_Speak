# EXP-0042 driver review brief (runner session 48)

You are an independent code Reviewer for one file: `research/experiments/exp_0042.py`, the driver
of a small receiver experiment. Its docstring is the specification. The Developer wrote it and its
tests (`tests/test_exp_0042.py`); you did not. Your job is to find defects, not to confirm it works.

## What the experiment is for

ADR-0005 section 6 (`research/decisions/ADR-0005-cycle3-plan.md`, lines 270 to 285) allows a
receiver test of a rendering only after it has passed a committed held-back batch. Values 0.2
(`tbs/candidates/render02_values_0_2.py`, frozen; do not edit it) has now passed one. The driver
reruns EXP-0034's arms 3 and 3S (markdown material) as a concurrent control and adds arms 3V and
3SV, the same packets rendered by values 0.2, on cross_context_v2's 12 held-out tasks, with haiku
and sonnet as receivers. The question it will answer: do receivers succeed as well with the values
rendering (pooled difference at least -0.05, every task at least -0.20, by EXP-0034's checker v1
and gold account) while reading at most 0.90 of the control's input tokens?

## Look for, above all

1. Anything that makes the comparison unfair to either arm: a values prompt and its control
   that differ in more than the material; a control prompt that is not byte-identical to
   EXP-0034's for the same task, arm and repeat; jobs ordered so one arm runs at a different
   time; a slot, system prompt or level mix-up.
2. The cost cap (USD 5, its own spend file): a way for calls to start at or over the cap, for
   dollars to be lost or counted twice (also after a kill and a rerun), or for the spend file to
   state a wrong cap.
3. The refusals: a way to make a model call while a pin differs, the task file differs, a sender
   workspace differs, a packet is not one EXP-0039 measured, or a REV-0006 condition occurs.
4. The analysis: wrong rows counted (other experiments' rows, missing-material rows, errored
   rows, rows from interrupted runs), wrong `keep` or dropped checks, the token ratio over the
   wrong rows, NaN handling, the `decides` rule, the drift comparison mixing EXP-0034's rows into
   the decision, or `final` being true when it should not be.
5. Resume and idempotence: a second `run` after a partial or complete one.
6. Anything that differs from the docstring.

Reused code is frozen and was reviewed for EXP-0034 (`research/experiments/exp_0034.py`,
`exp_0034_analysis.py`, `exp_0024_runs.py`, `exp_0024_report.py`); read it to understand how the
driver uses it, but report a defect in it only when it changes this driver's result.

## Rules

- **Do not read** `research/experiments/EXP-0042-values-receivers-preregistration.md` (the
  Developer's record) or anything under `research/experiments/EXP-0041*`. Do not edit any
  tracked file.
- **Never call a model**: no `claude` CLI, no network, no `run` command of the driver without a
  fake call factory. `python3 -m research.experiments.exp_0042 check` and `sizes` make no call.
- Shell shapes that run unattended: write a scratch script as
  `orchestrator/state/s48_rev_<name>.py` and run `python3 orchestrator/state/s48_rev_<name>.py >
  orchestrator/state/s48_rev_<name>.txt 2>&1`, then read the `.txt` with the Read tool. Use the
  Read, Grep and Glob tools to read code. Do not use `$`, heredocs, `sed`, or pipes from `ps`.
  `python3 -m unittest tests.test_exp_0042` runs the tests (about 12 s).
- Keep a scratch findings file, `orchestrator/state/s48_rev_findings.md`, updated as you go. Give
  each finding an id F1, F2, ... and **keep the ids of findings already written** (add new ones
  at the end).
- **Deadline: reply by 13:38Z** (check `date -u`). If you are not done, reply with what you have
  and say so.

## Report

Reply with one list. For each finding: id, severity (high: the result could be wrong or unfair;
medium: a plausible condition breaks a rule; low), the file and line, a concrete failure scenario,
and how you reproduced it (the scratch script's name and its output), or "not reproduced". Then a
one-line verdict: whether the driver can be frozen as it is, with the listed fixes, or not.
