# EXP-0044 driver review brief (runner session 58, 2026-11-04)

You are a fresh code Reviewer. Review `research/experiments/exp_0044.py` (the EXP-0044 driver) and
its tests `tests/test_exp_0044_driver.py` for defects. The driver is not yet registered; your
findings decide what is fixed before its registration (EXP-0044 plan §7, step 5a). Report
findings only: do not fix anything, and do not edit any tracked file.

## What the driver must do

Read these, in this order:

1. `research/experiments/EXP-0044/analysis_plan.md` (the plan; §3, §4, §7 and §8 matter most).
2. `research/experiments/EXP-0044-cross-context-v3-preregistration.md`, the sections
   "What later sessions do" and "Amendments" (Amendment 2's table P1 to P23 overrides the plan;
   Amendment 4 is the linker v2 addendum). Skip the "Authoring (real)" section.
3. `research/experiments/exp_0034.py`, the frozen EXP-0034 driver that `exp_0044.py` imports and
   reuses. Its own reviews are `research/experiments/EXP-0034/driver_review*.md`, if you want to
   see what was found before.
4. `research/candidates/pool.json`, the entry `linker_v2` (how P12's check reads it).

## Questions

1. **Arms and prompts.** Are the arms, their material, their prompt slots and their order those
   of the plan (§3, §7 step 9), with no arm 1? Does arm 3S2 use the same sender workspace as 3S,
   and arm 3L2 the author's workspace, through `packet02_linker_v2.compile_message`?
2. **Linker v2's gate (P12, P22).** Can any path build linker v2 material, or run a v2 arm, while
   `v2_problems()` is not empty? Does `v2_problems()` hold exactly what P12 says (the expected
   sha256 read from the pool entry with a `preregistered` step citing EXP-0044's record, and
   `batch_passed` reached at it)? Can it pass when it should not?
3. **Registration and order (P4, P5, P14, step 5a).** Can any held-out model call, or any command
   that loads a held-out task, happen before the record states the driver's and the analysis
   code's sha256? Are steps 6, 7, 8 and 9 forced into their order? Is the dev run kept to one run
   after the addendum?
4. **Blindness before the gold verdicts (P8, P17).** Can `validity` or `material` print or save a
   check id, a referent id, or task text? Does any other command do so before the gold run?
5. **The cost cap (USD 10).** Can any phase start calls under another cap (EXP-0034's USD 15 is the
   default in the functions it imports), or count dollars twice or not at all?
6. **Reuse by import.** Does anything imported from `exp_0034` still read an EXP-0034 constant
   (its arms, order, tasks, cap, output folder or pins) where EXP-0044's is needed?
7. **Tests.** Which claims in the driver's docstring do the tests not check?

## Rules (binding)

- **Held-out blindness.** Do not open anything under `research/benchmarks/cross_context_v3/` or
  `orchestrator/state/cc_v3/`, the file `orchestrator/state/s55/author_replies.md`, or
  `research/experiments/exp_0044_briefs.py`. Do not run any command with `--set heldout`, `--phase
  gold` or `--phase heldout`, and do not call `cc.load_tasks` on the v3 file. Hashing it through
  `task_problems("heldout")` is allowed. If you search with Grep, pass no glob, or a file-name
  glob such as `*.py`; never a bare `*`.
- **No model calls,** no `claude` command, no network. Use fake call factories, as the tests do.
- **No edits to tracked files.** Write scratch files only under `orchestrator/state/`, named
  `orchestrator/state/s58_rev_driver_<name>.py`. Run each as
  `python3 orchestrator/state/s58_rev_driver_<name>.py > orchestrator/state/s58_rev_driver_<name>.txt 2>&1`
  and read the `.txt` file with the Read tool. Do not use `$`, heredocs, `cd`, pipes into `ps` or
  `grep`, or `sed -i`. Any output folder your scripts create goes under `orchestrator/state/`
  (a `tempfile.TemporaryDirectory()` is fine).
- You may run `python3 -m unittest tests.test_exp_0044_driver` (about 3 s).
- Do not start subagents.
- Keep running notes in `orchestrator/state/s58_rev_driver.md`. Finish within 25 minutes.

## Report

For each finding: an id (D1, D2, ...), a severity (high: a held-out call, a cap breach, a leak or
a wrong arm is possible; medium: a wrong record or a refusal that should not happen; low:
anything else), the file and line, what goes wrong, and a reproduction (a scratch script and its
output) where one is possible. Then list what you did not check. Your final reply is the report.
