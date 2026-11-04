# EXP-0044 analysis code review brief (runner session 58, 2026-11-04)

You are a fresh code Reviewer. Review `research/experiments/exp_0044_analysis.py` (EXP-0044's
analysis code: the questions and the report assembly) and its tests
`tests/test_exp_0044_analysis.py` for defects. Then check, more briefly, that the driver's
version 2 (`research/experiments/exp_0044.py`) fixes the first driver review's findings D1 to D8
(`orchestrator/state/s58_rev_driver.md` holds that Reviewer's notes; its findings are summarised
below). Nothing here is registered yet; your findings decide what is fixed before registration
(EXP-0044 plan §7, step 5a). Report findings only: do not fix anything, and do not edit any
tracked file.

## What the analysis must do

Read, in this order:
1. `research/experiments/EXP-0044/analysis_plan.md`, §6 (the questions) and §7.
2. `research/experiments/EXP-0044-cross-context-v3-preregistration.md`, the sections "What later
   sessions do" and "Amendments". Amendment 2's table (P1 to P23) overrides the plan; P1, P2, P3,
   P13, P15, P16, P17, P18 and P19 are about the analysis. Amendment 4 quotes the size bound.
   Skip the "Authoring (real)" section.
3. `research/experiments/exp_0034_analysis.py` and `research/experiments/exp_0034_report.py`
   (frozen; EXP-0034's analysis and its assembly, which the new code reuses by import).

## Questions

1. **Q9 and Q9L.** Are the four conditions computed exactly as P1, P3 and P13 and Amendment 4
   state them (condition 1 strictly greater by more than EPS; condition 2 per task at -0.20;
   condition 3 pooled characters at most 1.25 times; condition 4 forbidden checks matched in the
   packets, pooled)? What happens with a missing sender workspace, an error row, a task with no
   counted check, or identical packets?
2. **Q5r, Q5v2, Q6r and Q6v2 (P15).** Do the parameterised versions give EXP-0034's formulas
   exactly? Is anything still fixed to arm 3S?
3. **Deciding (P16, P19).** Is a question decided only when its rows are complete, the gold
   verdicts exist, and it has at least 7 tasks? Can a question be decided on incomplete rows, or
   withheld when its rows are complete?
4. **The assembly.** Does `report()` read the right chunks, rescore without the dropped checks,
   and keep a missing chunk or a capped job from deciding only the questions that need it? Does
   anything read an EXP-0034 constant (its arm list, chunk names, MIN_TASKS 10, seed 34) where
   EXP-0044's is needed?
5. **The reported measures (P2, P13, P18, Q9c).** Are they computed as stated?
6. **The driver's fixes.** For each of D1 (worksheet before the gold run), D2 (mixed task lists),
   D3 (the no-v2 note and the arms of the dev run and material counts), D4 (linker v2's hash
   pinned), D5 (packet02's dependencies pinned), D6 (the validity file's tasks), D7 (pins in the
   validity and material commands) and D8 (the message and work-order rule): is it fixed, and
   did the fix break anything?
7. **Tests.** Which claims in the analysis docstring do the tests not check?

## Rules (binding)

- **Held-out blindness.** Do not open anything under `research/benchmarks/cross_context_v3/` or
  `orchestrator/state/cc_v3/`, the file `orchestrator/state/s55/author_replies.md`, or
  `research/experiments/exp_0044_briefs.py`. Do not run any command with `--set heldout`, `--phase
  gold` or `--phase heldout`, do not run `python3 -m research.experiments.exp_0044_analysis`
  itself, and do not call `cc.load_tasks` on the v3 file. If you search with Grep, pass no glob,
  or a file-name glob such as `*.py`; never a bare `*`.
- **No model calls,** no `claude` command, no network. Use fakes and synthetic rows, as the tests do.
- **No edits to tracked files.** Write scratch files only under `orchestrator/state/`, named
  `orchestrator/state/s58_rev_analysis_<name>.py`. Run each as
  `python3 orchestrator/state/s58_rev_analysis_<name>.py > orchestrator/state/s58_rev_analysis_<name>.txt 2>&1`
  and read the `.txt` file with the Read tool. Do not use `$`, heredocs, `cd`, pipes into `ps` or
  `grep`, or `sed -i`. Output folders go under `orchestrator/state/` or a
  `tempfile.TemporaryDirectory()`.
- You may run `python3 -m unittest tests.test_exp_0044_analysis tests.test_exp_0044_driver`
  (about 10 s).
- Do not start subagents. Keep the ids of findings already written in your notes (add new ones at
  the end).
- Keep running notes in `orchestrator/state/s58_rev_analysis.md`. Finish by 21:42Z.

## Report

For each finding: an id (A1, A2, ...), a severity (high: a verdict can come out wrong, be decided
on incomplete rows, or leak held-out text before the gold verdicts; medium: a wrong reported
number or a refusal that should not happen; low: anything else), the file and line, what goes
wrong, and a reproduction (a scratch script and its output) where one is possible. Then list
what you did not check. Your final reply is the report.
