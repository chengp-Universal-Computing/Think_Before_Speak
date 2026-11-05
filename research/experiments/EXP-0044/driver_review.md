# EXP-0044 driver review (runner session 58, 2026-11-04)

- **Reviewed:** `research/experiments/exp_0044.py` version 1, sha256
  `2a10e64ee2780c5a02c5282e4aa6bb12e59f9b9d91efe656b877fc1c29093243`, and
  `tests/test_exp_0044_driver.py` (24 tests), sha256
  `4b7cd90036dada902f2910d2404423ccb3c7ec44aaba6d6fd91c155067ed76a8`. Both were hashed at 21:02:50Z,
  before the launch.
- **Brief:** `research/experiments/EXP-0044/driver_review_brief.md`, sha256
  `51a9e01abf2592e3c57064c1da9c4ce72c58a2fb704c80ed7642eb328346c689`, hashed at 21:02:50Z.
- **Reviewer:** a fresh general-purpose subagent, launched just after 21:02:50Z with a prompt that
  named only the brief and a 21:30Z deadline. It reported at about 21:11Z: 489.9 s, 44 tool uses
  and 154,291 tokens, by the Agent tool's report. The ledger misses these.
  - It made no model calls and ran no held-out command.
  - It opened nothing under the held-out paths and mocked `cc.load_tasks` wherever `main` would
    load the v3 file.
  - It edited no tracked file and started no subagents.
  - Its scratch files are `orchestrator/state/s58_rev_driver*` (git-ignored).
- **Independence:** partial. The Reviewer is the same model family as the Developer, with a
  different prompt and inputs. No verdict rests on its opinion alone.

## Findings and what was done

All findings are against version 1. Version 2 (sha256
`26691773b31762f0a70c78386d4ac9c04f8cd13fa2c4cd33c2265c0c97bfdcd4` at 21:14:53Z) has the fixes.
The tests grew from 24 to 39 (sha256
`8ab760415a7e8c5e1a9148643323193fe09e515c16bbecd9abfb52965e006f1a`).

| Id | Severity | Finding (reproduced by the Reviewer) | Fix in version 2 | Regression test |
|---|---|---|---|---|
| D1 | high | `worksheet` did not check for the gold runs. With none, every required check is "suspect", so it printed all 16 required checks of the stand-ins with their item, referent and `any_of` patterns. That is a leak before step 8 (P8, P17) | `worksheet` refuses until both gold runs exist with one row per task (`exp_0034_report.gold_problems`) | `test_the_worksheet_waits_for_both_gold_runs` |
| D2 | high (Python API only) | A list mixing dev and held-out tasks counted as dev. Senders, writers and the dev phase then made 32 calls on the held-out stand-ins with no registration, validity or gold check | A list with any held-out id counts as held-out. The dev phase refuses any held-out id, and gold and heldout refuse any dev id | `test_a_mixed_task_list_is_held_out` |
| D3 | medium | `--no-v2` had no gate. A 5-arm dev run opened a 7-arm held-out run. Material counts written without v2 opened the gold run and the v2 receivers | `v2=False` needs the dated no-v2 note in the record (a line starting `## The no-v2 note`), and `v2=True` needs its absence. The held-out receivers need the dev chunks' recorded arms to equal this run's. The gold run needs material counts of these tasks made with this run's arms | `test_the_no_v2_note_decides_the_arms`, `test_held_out_receivers_need_the_dev_run_with_the_same_arms`, `test_gold_needs_the_material_counts_of_these_tasks_and_arms` |
| D4 | medium | `v2_problems()` took the pool entry's current hash and asked only that it appear somewhere in the record. Two cases returned no problem: a changed linker under a new pool hash, and linker v1's bytes under v1's hash, which Amendment 4 states as the control's | `V2_SHA256` is the addendum's hash, and the pool entry must equal it. `batch_passed` must cite a passed batch record of that hash. A second `preregistered` step citing the record is refused (P23) | `test_another_linker_under_a_new_pool_hash`, `test_batch_passed_must_cite_a_passed_batch_of_this_hash`, `test_a_second_addendum_and_the_order`, `test_retired_and_another_file`, `test_a_changed_compile_function` |
| D5 | medium (inherited from EXP-0034's P6 list) | `tbs/closure.py`, `tbs/concept.py`, `tbs/package.py` and `tbs/references.py`, which `packet02` builds the material with, were neither pinned nor in `research/frozen.json` | All four are pinned at their session 58 hashes (`MATERIAL_DEPS`), in the driver only | `test_every_tbs_module_the_material_imports_is_pinned` (walks the imports of `packet02` and `packet02_linker_v2`) |
| D6 | low | The step-6 gate accepted a validity file of `[]`, or one listing other tasks only | The file must list exactly these tasks | `test_the_validity_counts_must_be_these_tasks` |
| D7 | low | `validity` and `material` never checked the pins | Every command except `pins` checks them before it loads a task | `test_commands_check_the_pins` |
| D8 | low | `required_in_message_or_order` counted patterns in arm 1's whole prompt, scaffold included, where the plan's rule names the message and the work order only | It now counts only matches in `message` and `work_order`. Arm 1's whole-prompt count is still reported, as `required_in_arm1_prompt`, but does not decide | `test_the_message_and_work_order_rule_reads_only_those` |
| D9 | low (inherited) | The cap and the one dev run are per `--out` folder. Two processes on one folder each keep their own total | Not changed. The docstring now says to run one process at a time on `OUT`. EXP-0034 has the same limit | none |

## Test gaps the Reviewer listed, and what was added

The following tests were added:
- a held-out phase refusing on a failing `v2_check`, and `material_report` refusing while the v2
  check fails;
- `registration_problems()` on a temporary root, with a missing analysis file, an unstated hash,
  and both hashes stated (`test_registration_reads_the_record`);
- the command line refusing `run --phase heldout` and `run --phase writers --set heldout` before
  registration;
- the validity gate on the writers;
- "counts only" checked against concept ids, item names and message text as well.

**Not added:** a test of what `main` prints before the gold verdicts on a real held-out set. That
would need the v3 tasks.

## What the Reviewer did not check (its list)

- The analysis code, which did not exist when its brief was written.
- The kill and resume paths under EXP-0044. It relied on EXP-0034's reviews for these.
- Whether a traceback from linker v2 or `packet02` could quote task text on held-out input. That
  cannot be checked blind.
- D8 on real tasks.
- The real `make_cli_call` and its timeouts.
- The worksheet's content after the gold run, which is the intended first reading.

A second fresh Reviewer was launched at about 21:15Z (`analysis_review_brief.md`). It reviews the
analysis code and checks these fixes.
