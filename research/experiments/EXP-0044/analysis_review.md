# EXP-0044 analysis code review (runner session 58, 2026-11-04)

- **Reviewed:**
  - `research/experiments/exp_0044_analysis.py` version 1, sha256
    `acaeb75016c8da29ece7ce2034f497cd66186fa7c9aac6ce772d51e3e3b04105`;
  - its tests, `tests/test_exp_0044_analysis.py` (20 tests), sha256
    `a269f2867cb5a9fc88583109046af27d37d4d7635a6241b9283b25864b3aff71`;
  - and, more briefly, the driver's version 2 (sha256 `26691773b31762f0…`), for the fixes of D1 to D8.
  - All were hashed at 21:14:53Z, before the launch.
- **Brief:** `research/experiments/EXP-0044/analysis_review_brief.md`, sha256
  `6d1fb42bc605ffb82853d9facb95682090a105e16276ccbc0c260307ab6ac45a`.
- **Reviewer:** a fresh general-purpose subagent, launched just after 21:14:53Z. Its prompt named
  only the brief and a 21:42Z deadline. It reported at about 21:24Z: 481.8 s, 53 tool uses and
  156,266 tokens, by the Agent tool's report. The ledger misses these.
  - It made no model calls, ran no held-out command and did not run the analysis's `main`.
  - It opened nothing under the held-out paths.
  - It edited no tracked file and started no subagents.
  - Its scratch files are `orchestrator/state/s58_rev_analysis*`, git-ignored.
- **Independence:** partial. The Reviewer is the same model family as the Developer, with a
  different prompt and different inputs. No verdict rests on its opinion alone.
- **Its overall reading:**
  - The four Q9 conditions, the P15 parameterisation and the per-question P16 gating are correct
    as written.
  - With arm 3S, Q5 and Q6 give EXP-0034's values, Q6's matched branch included.
  - It confirmed no high finding. A8 would be high if v3's check ids are descriptive, which it
    could not check without breaking blindness.

## Findings and what was done

Version 2 of the analysis code (sha256
`ba0be90213840ec6ca6c806343f1f1c31b1d987515ca05192bd009e49392d46e` at 21:26:25Z) has the fixes.
Its tests grew from 20 to 33 (sha256 `c0e789d137837755548394f6f10733af2ebd3bde01e7a61bc7959b2872bfa99d`).
Nine of the new tests are a seven-task class that repeats the report tests and reaches `decided`.

| Id | Severity | Finding | Done | Regression test |
|---|---|---|---|---|
| A8 | medium (high if v3 check ids are descriptive) | Before any gold run, `report()` returned the gold account, which lists every required check as `task:check`. `main` would print it during steps 6 and 7, against P17's "no check id before the gold verdicts". The driver's D1 had the same cause | `report()` returns only `gold_problems` and the missing chunk names until both gold runs exist with one row per task. The account comes after that, which is step 8, the intended first reading | `test_no_check_id_before_both_gold_runs` |
| A1 | medium | `--no-v2` was not tied to the record. With complete v2 rows it held back Q9, Q5v2 and Q6v2 and labelled Q9 "not run (the dated no-v2 note)" | The flag is removed. `main` takes the arms from `no_v2_noted()`, and also checks the pins | `test_main_takes_the_arms_from_the_record` |
| A2 | medium | `materials()` used the live `v2_problems()`, so a later pool step (retired, rejected, a second `preregistered`) made the whole report raise | The material is rebuilt with a check of linker v2's two file hashes only (`v2_file_problems`) | `test_materials_read_the_files_not_the_pool` |
| A3 | low | A missing sender or writer record made every question raise | The report returns `material_problems` (task ids only) first | in `test_no_check_id_before_both_gold_runs` |
| A4 | low | P13's "differing tasks" kept tasks with neither packet, which diluted the numbers | `packetless_tasks`; `on_differing_tasks` leaves out identical and packetless tasks | `test_tasks_without_both_packets_are_not_differing` |
| A5 | low | Conditions 3 and 4 have no minimum number of tasks with packets. The 7-task rule counts tasks with missing material, as P19 words it | **Not changed; stated.** In the EXP-0044 record, as a limit fixed before any data | none |
| A6 | low | Q1s on the opus-confirmed checks (P20: "stays reported") and the per-task sizes were missing | Added: `q1_sonnet_all_required`, `q1_sonnet_opus_confirmed` and `sizes` | in `SevenTasks` |
| A7 | low | The verdict table carried only Q6's `matched` | "cheaper at M = 10" and "higher success if not matched" are added for Q6r and Q6v2, decided under the same conditions | in `SevenTasks` |
| A9 | low | After a v2 dev run, a later no-v2 note leaves the held-out phase refused for good, because written dev chunks are never re-run | **Not changed; stated.** P23 allows the note only before any v3 model call, and P4 counts the dev calls as v3 model calls, so the refusal matches the rules | none |
| A10 | low | `tbs/__init__.py` loads `tbs/elicitation.py`, `workspace.py` and `composer.py`, which are not pinned | **Not changed; stated.** The arms' code path calls none of them. Pinning `tbs/__init__.py` would also pin the version string, which the release bumps | none |
| A11 | low | `missing_jobs` had 2 repeats written in | The report passes `drv.REPEATS["heldout"]` | none (same value) |
| A12 | low | The packet table's `carried` counted dropped checks too, unlike Q9c's. `skipped_jobs` left out the gold chunks | The key is renamed `carried_all_required`, and the gold chunks are added to `skipped_jobs` | `test_packet_counts` |

**Test gaps it listed, and what was added:**
- A run of 7 tasks where verdicts reach `decided`, with a non-empty drop list (`SevenTasks`).
- `why_not` asserted for missing jobs.
- Q6's matched branch.
- `report(v2=False)`.
- Error rows counting as present.

**Not added:**
- a rescore mismatch making the report not final;
- refusing rows of unknown tasks (the gold check returns first);
- Q9's bootstrap inside `q9`.

## What the Reviewer did not check (its list)

- Whether v3's check ids carry meaning. That decides A8's severity, and finding out would break
  blindness.
- The driver's fixes by fresh reproduction. It checked them by reading and through the passing
  tests, and found all of D1 to D8 fixed, with D5 partial (A10) and D3's side effect (A9).
- `runs.score` and `rescore_mismatches` on missing-material rows.
- The dev-run path.
- The cost cap together with the v2 arms.
- P20's carry-over list, item by item.
