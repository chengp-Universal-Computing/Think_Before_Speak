# Review brief: EXP-0034's analysis code and driver part 1, before any held-out reading

You are a Reviewer. A Developer wrote the code below to implement a pre-registered analysis. Find
every input on which the code's output differs from what the registration requires. You are not
asked to approve it. Report only what you can show with an input.

## The specification (read these)

- `research/experiments/EXP-0034/analysis_plan.md`: the analysis plan.
- `research/experiments/EXP-0034-cross-context-v2-preregistration.md`, the section "Amendments".
  Amendment 2 overrides the plan where they differ. Its items 2, 4, 5, 7, 8, 10, 13, 15 and 23
  govern the code.

## The code under review

- `research/experiments/exp_0034_analysis.py`: Q1, Q1s, Q5, Q6, M* and the bootstrap.
- `research/experiments/exp_0034_sender.py`: arm 3S's reply parser.
- `research/experiments/exp_0034.py`: driver part 1 (material, prompt slots, the pin check).
- `research/experiments/exp_0034_prompts.py`: the sender's and writer's prompt strings and arm 5's
  acceptance rule.

You may also read what they import, for reference:
- `research/experiments/exp_0024_analysis.py`, `exp_0024_runs.py` and `exp_0024.py`;
- `tbs/packet02.py`, `tbs/canonical.py` and `tbs/resolver.py`;
- the tests in `tests/test_exp_0034_*.py`.

## Do not open

- anything under `research/benchmarks/cross_context_v2/` (the frozen held-out tasks);
- anything under `orchestrator/state/cc_v2/`;
- any other task file.

Your inputs are synthetic: build rows, replies and tasks yourself, or use
`research/benchmarks/cross_context_v1/dev.json` (EXP-0024's dev tasks).

## How to run code

Write a script `orchestrator/state/s42_cr_<name>.py` that starts with `import sys` and
`sys.path.insert(0, ".")`. Run it with exactly
`python3 orchestrator/state/s42_cr_<name>.py > orchestrator/state/s42_cr_<name>.txt 2>&1`, and
read the `.txt` with the Read tool. Do not use `$`, heredocs, pipes, `cd`, `echo` or `;` chains.
Check the time with `date -u +%H:%M:%SZ`. Do not edit any file except your own scratch files.

## Look especially at

- **Q1 and Q5:** pooling (micro over check results); which rows count for success and which for
  tokens; `missing_material` handling; error rows; the 0.20 per-task condition on tasks present
  in both arms; `EPS` at the margins; receiver filtering.
- **Q5's cost:** R3S + S/M, tokens deciding and dollars reported; M*'s ceiling and its "none"
  case.
- **Q6:** "matched" with `EPS`; the costs at M = 10 and M = 1; the USD 0.0001 tie; M*; the
  bootstrap.
- **The parser:** dropping and counting; duplicates; dangling relations; when a reply is
  rejected.
- **Part 1:** arm 3S's material, the prompt slots, B, the pins.

## Report

Write your findings to `orchestrator/state/s42_coderev.md`, rewriting the whole file each time you
add to it. Each finding has:
- an id (C1, C2, ...);
- a severity: high (a verdict could change), medium (a reported number is wrong), or low;
- the file and the function;
- a minimal input, the call, the output observed, and the output the registration requires.

End your final reply with the same findings as a JSON list of objects with keys `id`,
`severity`, `where`, `input`, `observed`, `required` and `why`.

**Deadline: reply by 08:47Z.** If you are not finished then, reply with what you have.
