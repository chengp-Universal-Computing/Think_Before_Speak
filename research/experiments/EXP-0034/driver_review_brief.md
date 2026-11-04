# Review brief: EXP-0034's driver part 2, before any held-out call

You are a Reviewer. A Developer wrote the code below to run a pre-registered experiment. Find
every input on which the code does something other than what the registration requires: a wrong
call, a wrong order, a cost that is lost or counted twice, a row scored or filed wrongly, a
refusal that does not happen. You are not asked to approve it. Report only what you can show
with an input.

## The specification (read these)

- `research/experiments/EXP-0034/analysis_plan.md`, sections 3, 4, 5, 6 and 9.
- `research/experiments/EXP-0034-cross-context-v2-preregistration.md`, the section "Amendments".
  Amendment 2 overrides the plan where they differ. Its items 2, 4, 6, 10, 12, 13, 15, 18 and 21
  govern the driver; Amendment 4 says how receiver dollars count.
- What the next session was asked to build (the handoff), quoted: "jobs mirroring
  exp_0024_runs.receiver_jobs over ARMS and RECEIVERS; sender calls (exp_0034_prompts.sender_prompt,
  parse_sender_reply, one retry); writer calls (writer_prompt with budget(), writer_issues, one
  retry); gold and elicitors; exp_0024_runs.run_jobs and make_cli_call with each job's explicit
  model; score, with missing_material rows scored on an empty artifact; the spend file and the
  USD 15 cap; refuse to run while pin_problems() is non-empty."
- The analysis code that will read the driver's rows: `research/experiments/exp_0034_analysis.py`
  (its docstring states the row form it expects).
- The call-cost audit that reads every committed run file: `research/experiments/call_costs.py`.

## The code under review

- `research/experiments/exp_0034.py`, the part below the line `# ==== part 2`. Part 1 above it
  was reviewed in session 42 and is byte-identical; read it as context.
- Its tests: `tests/test_exp_0034_driver_part2.py`.

You may also read what it imports, for reference: `research/experiments/exp_0024_runs.py`,
`exp_0024.py`, `exp_0024_report.py`, `exp_0034_prompts.py`, `exp_0034_sender.py`,
`research/benchmarks/paired_handoff.py` (the CLI caller), `tbs/model_elicitor.py`.

## Do not open

- anything under `research/benchmarks/cross_context_v2/` (the frozen tasks);
- anything under `research/experiments/EXP-0034/runs/` or `orchestrator/state/cc_v2/`;
- any other task file except the one named below.

Your inputs are synthetic: build tasks, replies and rows yourself, or use
`research/benchmarks/cross_context_v1/dev.json` (EXP-0024's dev tasks), as the tests do.

## No model calls

This code can start real, paid `claude -p` calls. Never call `run_phase`, `run_material`,
`run_chunk`, `attempts` or `run_elicitors` without your own fake `make_call` or `make_elicitor`;
always pass `pins=lambda: []` and `version=lambda: "fake"` to `run_phase`, and an `out` directory
made by `tempfile.TemporaryDirectory()`. Never call `make_cli_call(...)`'s result, never call
`cli_version()` with its default runner, and never run `python3 -m research.experiments.exp_0034`
with any command. The tests show how to build fakes (`Fakes` in the test file).

## How to run code

Write a script `orchestrator/state/s43_dr_<name>.py` that starts with `import sys` and
`sys.path.insert(0, ".")`. Run it with exactly
`python3 orchestrator/state/s43_dr_<name>.py > orchestrator/state/s43_dr_<name>.txt 2>&1`, and
read the `.txt` with the Read tool. Do not use `$`, heredocs, pipes, `cd`, `echo` or `;` chains.
Check the time with `date -u +%H:%M:%SZ`. Do not edit any file except your own scratch files.

## Look especially at

- **Order and refusals:** pins; the frozen task hashes; gold only after the senders and writers;
  the held-out receivers only after every suspect gold check has a verdict; all haiku calls
  before any sonnet call; sonnet's arm order; a written chunk or record never run again.
- **Senders and writers:** the explicit model; one retry on a failure; the rerun of a reply that
  reports another model; which reply is accepted and used; the workspace built once per task and
  the same for every receiver and repeat; what is stored and rebuilt.
- **Rows and costs:** every call's dollars in the spend total and in some row; the cap (no call
  starts once the recorded total reaches USD 15); `missing_material` rows (no call, scored on an
  empty artifact, the form the analysis expects); error rows; cost-cap skips; the files' form for
  the call-cost audit; what the analysis needs from these files (S, S$, W$, the models apart).
- **Concurrency:** shared state across threads (the spend total, the spend file, the record files).

## Report

Write your findings to `orchestrator/state/s43_driverrev.md`, rewriting the whole file each time
you add to it. Each finding has:
- an id (D1, D2, ...);
- a severity: high (a verdict could change, money could be spent outside the rules, or the
  registered order could be broken), medium (a recorded number is wrong), or low;
- the function;
- a minimal input, the call, the output observed, and the output the registration requires.

End your final reply with the same findings as a JSON list of objects with keys `id`,
`severity`, `where`, `input`, `observed`, `required` and `why`.

**Deadline: reply by 09:35Z.** If you are not finished then, reply with what you have.
