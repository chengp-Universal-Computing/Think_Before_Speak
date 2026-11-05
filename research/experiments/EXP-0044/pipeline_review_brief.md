# EXP-0044 pipeline review brief: the dev run (runner session 59, 2026-11-04)

You are a fresh Reviewer. EXP-0044's driver made its one dev run (plan §7, step 5) on the two dev
tasks D11 and D12. Review that run's outputs, and the code path that made them, for defects that
would make the held-out run wrong, misleading or leaky. The driver and the analysis code are not
registered yet: your findings decide what is fixed before their registration (step 5a). Report
findings only. Do not fix anything, and do not edit any tracked file.

## What to read

1. `research/experiments/EXP-0044/analysis_plan.md` (§3, §4, §7 and §8 matter most).
2. `research/experiments/EXP-0044-cross-context-v3-preregistration.md`: the sections "What later
   sessions do", "Amendments" (Amendment 2's table P1 to P23 overrides the plan; Amendment 4 is
   the linker v2 addendum) and "The driver and the analysis code". **Skip** "Authoring (real)",
   and skip any section whose heading starts "The dev run": that is the Developer's own account.
3. The driver `research/experiments/exp_0044.py`, the analysis code
   `research/experiments/exp_0044_analysis.py`, and the frozen EXP-0034 driver they import,
   `research/experiments/exp_0034.py` (and what it imports, as you need).
4. The dev tasks, `research/benchmarks/cross_context_v2/dev.json` (D11 and D12). You may read them.
5. The dev run's outputs, all under `research/experiments/EXP-0044/runs/`: `senders/`, `writers/`,
   `dev/` (the receiver chunks), `material_dev.json`, `validity_dev.json` and `spend.json`, and
   the run's log, `research/experiments/EXP-0044/runs/dev_run_log.txt`.

## Questions

1. **Material and prompts.** For each dev task and each of the 7 arms (2, 3, 3S2, 3S, 5, 3L2, 3L),
   rebuild the receiver's material and prompt with the driver's own functions from the stored
   sender and writer records, and check that it is what the run sent, by whatever the rows store
   (the prompt, its hash, or its token counts). In particular: does arm 3S2 use the same sender
   workspace as 3S, and arm 3L2 the author's workspace, through
   `tbs/candidates/packet02_linker_v2.compile_message`? Do 3S2's and 3L2's material sit in arm
   3L's prompt slot, and arm 5's in arm 4's? Do the v2 packets differ from the v1 packets where
   linker v2's rules say they should? Give the rendered characters and carried counts per task and
   arm, and the 3S2/3S and 3L2/3L size ratios.
2. **Rows and scoring.** Is there one row per job (7 arms x 2 tasks x 2 receivers x 1 repeat = 28),
   with no missing or skipped job? Does each stored score recompute from the row's stored text by
   checker v1 (`exp_0024_report.rescore_mismatches` or `exp_0024_runs.score`)? Does each reported
   model equal the requested one? Are there error rows?
3. **Spend (USD 10 cap).** Does `spend.json` have `cap_usd` 10? Does its total equal the sum of its
   entries, and the costs in the sender, writer and chunk records? Is any call counted twice or not
   at all? Scale the dev run's cost per call to the held-out run's calls (plan §7's table): would
   the held-out run fit under the cap?
4. **Records.** Does every record carry the current driver's sha256 and a CLI version? Do the dev
   chunks record the 7 arms in the order the held-out gate checks (`run_phase`, phase `heldout`)?
5. **Counts files.** `material_dev.json` and `validity_dev.json` are written by the same code that
   will write the held-out counts before the gold verdicts. Do they hold only counts and flags,
   with no check id, referent id, item name, concept id or task text? Do their numbers recompute
   (call `material_report` and `validity_counts` from a scratch script)?
6. **The analysis code on real rows.** Without gold runs, `report()` stops early. Run the parts that
   need no gold (`materials`, `packet_table`, `q9`, `q1`, `q5`, `q6`, `carried_split`,
   `missing_jobs`, `artifact_forbidden`, `identical_tasks`, `packetless_tasks`) on the dev rows,
   with `keep=None` and `drv.REPEATS["dev"]` where a repeat count is needed. Does anything raise,
   or give a value that the rows show is wrong?
7. **Anything else** in the dev run that would make the held-out run fail, mislead or leak: a
   timeout, a reply cut short, a sender reply the parser half-reads, a writer over its budget, a
   log line that would print task text or a check id on held-out input.

## Rules (binding)

- **Held-out blindness.** Do not open anything under `research/benchmarks/cross_context_v3/` or
  `orchestrator/state/cc_v3/`, the file `orchestrator/state/s55/author_replies.md`,
  `research/experiments/exp_0044_briefs.py`, or `research/experiments/EXP-0044/author_brief_*.md`.
  Do not run any command with `--set heldout`, `--phase gold` or `--phase heldout`, and do not call
  `cc.load_tasks` on the v3 file. Hashing it through `task_problems("heldout")` is allowed. If you
  search with Grep, pass no glob, or a file-name glob such as `*.py` or `*.json`; never a bare `*`.
- **No model calls,** no `claude` command, no network. Do not run the driver's `run`, `material` or
  `validity` commands (they call models or write files); call its functions from scratch scripts
  instead, with any output folder under `orchestrator/state/`.
- **No edits to tracked files.** Write scratch files only under `orchestrator/state/`, named
  `orchestrator/state/s59_rev_pipe_<name>.py`. Start each with
  `import sys; sys.path.insert(0, "/Users/user/Think_Before_Speak")`. Run each as
  `python3 orchestrator/state/s59_rev_pipe_<name>.py > orchestrator/state/s59_rev_pipe_<name>.txt 2>&1`
  and read the `.txt` file with the Read tool. Do not use `$`, heredocs, `cd`, pipes into `ps` or
  `grep`, or `sed -i`.
- You may run `python3 -m unittest tests.test_exp_0044_driver tests.test_exp_0044_analysis`.
- Do not start subagents.
- Keep running notes in `orchestrator/state/s59_rev_pipe.md`. Keep the ids of findings already
  written there (add new ones at the end). Report within 25 minutes of your start.

## Report

For each finding: an id (V1, V2, ...), a severity (high: the held-out run would send a wrong
material, prompt or arm, breach the cap, score wrongly, or leak held-out text before the gold
verdicts; medium: a wrong record, a count that does not recompute, or a refusal that should not
happen; low: anything else), the file and line, what goes wrong, and a reproduction (a scratch
script and its output) where one is possible. Then give the per-task, per-arm table of question 1,
and list what you did not check. Your final reply is the report.
