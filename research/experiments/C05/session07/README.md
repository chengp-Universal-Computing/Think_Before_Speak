# Cycle 05, runner session 7: commands and outputs

Run `run-28617b6b`, session 7, 2026-11-06. First `date -u`: 10:55:15Z; the session's limit is
12:25:08Z. Phase: stabilization_work (until 13:04:01Z). Work: the handoff's open item (a), the two
harness defects that the preregistration proposal's fresh check found (P1, P16) and `assign
--verify`; then item (b), the taskbook §14 fields of four reports. Nothing here is approved, frozen,
registered or run. No model call was made for the benchmark, and no benchmark data was read or
written.

## 1. The harness change (item a)

`research/benchmarks/vnext_harness.py` (PROPOSED infrastructure, PENDING the founder):

- **P1, the frozen intent** (`research/review/c05/session06-prereg-check/FINDINGS.md` line 30).
  - `assemble(task_id, context, sfs, summary=None, *, intent)` now takes the task's frozen intent,
    as a required keyword. A call without it raises `TypeError`.
  - The frozen intent must be in the SFS text domain (`selected_fact_set.text_problem`); otherwise
    "the frozen intent ...".
  - An SFS whose intent is not the frozen intent byte for byte (their UTF-8 encodings compared,
    no normalisation) is refused: "the SFS's intent is not the task's frozen intent".
  - Arm A is built from the frozen intent.
  - The CLI's `arms` takes a required `--intent TEXT`.
- **P16** (FINDINGS.md line 117). The docstring's example is now `assign --seed SEED --arms A B C D
  --tasks t01 t02 ...`.
- **`assign --verify RECORD.json --expect HASH`** (proposal §10 item 6).
  - It recomputes the record with `verify_assignment(record, expected_hash)` and prints
    `{"outcome": "PASS" | "FAIL", "problems": [...]}`, with exit 0 or 1.
  - `--expect` is required with `--verify`, since a record recomputed in full under another seed is
    self-consistent.
  - `--verify` takes no `--seed`, `--arms` or `--tasks`; `--expect` needs `--verify`; making a
    record needs all three. Each misuse is an argparse error, exit 2.
  - An unreadable or invalid record file is a FAIL (exit 1), not a traceback.
- The module docstring has a dated change note and the new command lines.

`tests/test_vnext_harness.py`: every `assemble` call passes the frozen intent, and the CLI test
passes `--intent`. New tests:

| Test | What it pins |
|---|---|
| `test_an_sfs_intent_other_than_the_frozen_one_is_refused` | P1's attack: an unsourced claim in the SFS's intent passes `verify` and the C/D identity check, and only the frozen-intent comparison refuses it; also four near-variants (no full stop, case, double space, fullwidth full stop) |
| `test_the_intent_is_compared_byte_for_byte_and_heads_the_arms` | composed U+00E9 against `e` plus U+0301, both ways (no normalisation); the frozen intent heads arms A and C and appears in D |
| `test_a_frozen_intent_outside_the_text_domain_is_refused` | empty, LF, leading space, U+2028, U+200B, `[[`, `None`, `7`; a call without the keyword raises `TypeError` |
| `test_assign_verify_needs_the_registered_hash_and_finds_tampering` | PASS with the pinned hash; FAIL for a wrong hash, a whole record under another seed, swapped rows, a reordered row, invalid JSON, a JSON list, `null` and a missing file |
| `test_usage_errors_exit_2` | the seven misuses above exit 2 with an argparse error |
| `test_the_docstring_assign_example_runs` | the docstring's `assign` line, with the placeholders filled, runs and exits 0 |

## 2. Commands and outputs

| When (UTC) | Command | Output file | Result |
|---|---|---|---|
| 11:00:14 | `python3 -B -m unittest tests.test_vnext_harness tests.test_selected_fact_set` | `new_tests_first.txt` | `Ran 107 tests`, `OK` (101 before, 6 new) |
| 11:01:30 to 11:01:43 | `python3 -B research/experiments/C05/session07/mutate_check.py` (first run) | (replaced by the next run) | 12 of 13 mutants caught; the usage-error test printed a mutant's stdout, so stdout is now captured there too |
| about 11:02 | the two test modules again, then the mutation check again | `new_tests.txt`, `mutate_check.txt` | `Ran 107 tests`, `OK`; **12 of 13 mutants caught**. The survivor, N5 (arm A built from the SFS's intent), is equivalent: once the byte comparison holds, the two intents are the same text |
| 11:03:16 | `shasum -a 256` of the brief and its inputs; `git archive HEAD` into a new temporary directory, plus the two changed files | `research/review/c05/session07-harness-check/brief_hashes.txt` | the clean copy's four files have the same hashes; its two test modules: `Ran 107 tests`, `OK` |
| 11:03:40 to 11:08:41 | `python3 -m gates check` | `gates_check_early.txt` | all 5 gates pass: `evaluator_integrity` ("protected files match pin"), `no_secrets` ("clean"), `file_size` ("ok"), `unit_tests` (`Ran 1561 tests in 300.064s`, `OK (skipped=1)`), `benchmark_non_regression` (`f1=0.9388 champion=0.9388`); `GATES_EXIT0` |

The mutation check (`mutate_check.py`, after session 5's) execs each mutant into the imported module,
runs both test modules and restores the original; the file on disk is never written.

## 3. Fresh-context check of the change

- **The brief** is `research/review/c05/session07-harness-check/BRIEF.md`, hashed at 11:03:16Z with
  the diff (`harness_fixes.diff`) and the two changed files (`brief_hashes.txt`).
- **The clean copy:** `git archive` of `2fa5041` plus those files, in a new temporary directory.
  The brief was pasted into the checker's first message verbatim.
- **Its instructions:** edit nothing, start no subagents, report by 11:35Z. It was not given the
  mutation check or its results.
- **Launch:** at about 11:04Z, as a general-purpose Agent-tool subagent. It is a development check
  by another context of the same model, not the cycle's independent review.
- **Its report** came at 11:16:29Z: 808,951 ms, 49 tool uses, 179,956 tokens (Agent-tool figures).
  The reply is saved verbatim as `research/review/c05/session07-harness-check/FINDINGS.md`.
- **Its verdicts.** P1: PASS (no path found; a 4,000-case fuzz). `assign --verify`: FAIL (minor).
  Docstring, help and proposal: FAIL. Tests: FAIL (minor; 25 of its 34 mutants killed). Anything
  else: FAIL (minor).
- **Its findings.** K1 (medium) and K2 to K11 (low).

### 3a. The answers (applied from about 11:17Z to 11:30Z)

| Finding | Answer |
|---|---|
| K1 the proposal still describes the old code; its §9 `arms` command fails | **Fixed.** The preregistration's §3, §7, §9 (CLI block, known limits, and a dated note under the hash table with the new hashes), §10 (heading, items 3 and 6) and §12 item 9 are updated, each marked with session 7. §7 now says task ids are slugs or single capital letters |
| K2 the comparison pinned only for short, ASCII-differing intents | **Fixed.** `test_long_intents_and_late_or_non_ascii_differences_are_refused`: a frozen intent of 82 characters with a claim appended, one differing only in its last character, and U+00E9 against U+00E8 |
| K3 the order of the checks not pinned | **Fixed.** `test_malformed_sets_are_selection_failures_not_crashes`: no intent, `intent: 7`, a list, `None` |
| K4 the CLI and docstring changes not pinned; the `arms` line wrapped | **Fixed.** The `arms` line is one line. `test_every_docstring_command_runs` runs every docstring command line with its placeholders filled, each optional part given and left out (9 runs), and pins the five lines' subcommands. `--seed ""` with `--verify` is a usage case |
| K5 the mismatch message shows look-alike texts | **Fixed.** `first_difference` gives the character index, both lengths and the code points: "at character 12 of 19 and 18, U+0065 against U+00E9 (the SFS's first)" |
| K6 non-canonical records pass `assign --verify` | **Fixed.** `verify_assignment` compares every field as canonical JSON (`tbs.canonical.canonical_json`), so 3.0 is not 3 and true is not 1, and refuses a record that is not an object; the CLI refuses a record file that gives a key twice |
| K7 tracebacks and misleading exit codes | **Fixed.** A too-deep record file is a FAIL (exit 1). Invalid values when making a record, and a `--expect` that is not `sha256:` and 64 lowercase hex digits, are usage errors (exit 2) |
| K8 `assign -h` does not explain the two modes | **Fixed, untested.** A description with both modes, and help texts for every option |
| K9 harness defects and selection failures not told apart | **Fixed.** `SelectionFailure` (the SFS fails its own checks) and `HarnessDefect` (an invalid frozen intent, another task's or another intent's SFS, arms that differ), both `ValueError`; the CLI's FAIL output has `kind`: `selection_failure`, `harness_defect` or `input_error`. The task-id rule is listed for the founder (preregistration §12 item 9) |
| K10 the frozen intent is free text on the command line | **Recorded, not changed.** The CLI is a human aid. The sender driver is to read the intent from the frozen task file, whose schema (`tbs.vnext-task/0.1`, preregistration §10 item 1) does not exist yet; an `--intent-file` would need that file's rules. Noted in the preregistration's §9 dated note |
| K11 arm B lacks the frozen intent | **Recorded for the founder.** The harness docstring says so, and the preregistration's §12 item 9 lists whether B should open with the frozen intent |

After the answers:

| When (UTC) | Command | Output file | Result |
|---|---|---|---|
| 11:20:55 | the two test modules (before the new tests) | (terminal) | `Ran 107 tests`, `OK` |
| 11:23:40 | `python3 -B -m unittest tests.test_vnext_harness tests.test_selected_fact_set` | `new_tests_after_check.txt` | `Ran 115 tests`, `OK` |
| 11:24:42 | `python3 -B research/experiments/C05/session07/mutate_check.py` (N1 to N29) | `mutate_check_after_check.txt` | **28 of 29 caught**, with the checker's surviving mutants among them (N14 to N20 are its m08, m11, m16b, m26, m29, m30 and m31). The survivor is N5, equivalent as before |
| 11:24:49 to 11:29:50 | `python3 -m gates check` | `gates_check_final.txt` | all 5 gates pass: `evaluator_integrity`, `no_secrets`, `file_size`, `unit_tests` (`Ran 1569 tests in 299.941s`, `OK (skipped=1)`), `benchmark_non_regression` (`f1=0.9388 champion=0.9388`); `GATES_EXIT0`. Markdown files were edited while it ran; no code |
| 11:28:00 | `shasum -a 256` of the four infrastructure files | (the preregistration's §9 dated note) | `vnext_harness.py` `c725e488...`, `tests/test_vnext_harness.py` `b55e1714...`; `selected_fact_set.py` and its tests unchanged |

The answers have had no check of their own.

## 4. Item (b): taskbook §14's ten fields in four reports

Each report was read against taskbook lines 989 to 998. The four reports' addenda are added after
their existing text; no earlier line was edited.

| Report | Fields given in full before | Completed by session 7's addendum |
|---|---|---|
| `reports/TOKEN_LEDGER_AUDIT.md` | 1, 2, 4, 7, 8, 9, 10 | 3 (the source commit of the defect and of the fix), 5 (the commands), 6 (the hashes) |
| `reports/RUNNER_RECOVERY_AUDIT.md` | 1, 2, 3, 4, 7, 8, 9, 10 | 5 (the commands; which scripts cannot run inside a runner session), 6 (the hashes) |
| `reports/VALUES_02_SECURITY_REVIEW.md` | 1, 2, 4, 7, 8, 9, 10 | 3 (`442e3d0`), 5 (the commands), 6 (the hashes) |
| `reports/RESEARCH_INTEGRITY_RECONCILIATION.md` | all ten (its §5) | field 10 checked against the runner log; field 9 stays PENDING |

Commands behind the addenda (outputs printed in this session):

- `git rev-parse dde1634:orchestrator/agent.py HEAD:orchestrator/controls/runner_c04/agent.py
  dde1634:orchestrator/runner.py HEAD:orchestrator/controls/runner_c04/runner.py`: `c84528c4...`
  twice, then `48334ab4...` twice.
- `git log -1 --format='%h %H %ad %s' --date=iso-strict` for `cba8a18`, `1837fa6` and `b0d4cd6`.
  Then `git merge-base --is-ancestor <commit> origin/dev/tbs-stabilization-cycle-05` for these and
  `dad4d48`: all four ancestors. `git rev-parse origin/dev/tbs-stabilization-cycle-05 HEAD` gives
  `2fa5041...` for both.
- `git log --diff-filter=A ... -- tbs/candidates/render02_values_0_2.py`: `442e3d0`,
  2026-11-04T06:57:51-06:00.
- `git show <commit>:<path> | shasum -a 256` for the files in the addenda's field 6 tables.
- `grep -n "verified\|push" orchestrator/state/runner/runner.log`: the verified pushes of sessions
  1 to 6, including session 4's `dad4d48ce0` at 08:34:45Z and session 6's `2fa5041480` at 10:55:08Z.
- The commands in each field 5 list are quoted from the records with their line numbers (`grep -n`;
  EXP-0049's record read with `git show candidate/values-0.3-f1:...`).

No test reads these four reports (`grep` over `tests/` found no mention of them), so the addenda
cannot change a gate's result.

## 5. Fresh-context fact-check of the addenda

- **The brief:** `research/review/c05/session07-addenda-check/BRIEF.md`. It was hashed at 11:09:22Z,
  with the diff of the four additions (`addenda.diff`) and the four reports
  (`brief_hashes.txt`).
- **The clean copy:** `git archive` of `2fa5041` plus those files. The checker could also run
  read-only git commands in the real repository and read the runner's log.
- **Its instructions:** edit nothing, start no subagents, report by 11:45Z. It was launched at about
  11:10Z.
- **Its report** came at about 11:22Z: 737,950 ms, 42 tool uses, 187,631 tokens (Agent-tool
  figures). The reply is saved as `research/review/c05/session07-addenda-check/FINDINGS.md`. It is
  verbatim except that `&lt;` and `&gt;` are restored to `<` and `>`, as session 6 did.
- **Its verdicts.**
  - Field maps: FAIL. Every cited place was right, but some fields marked as given were incomplete.
  - Facts: **PASS**. All 19 sha256 values, four blobs, the commits, dates, ancestors and the
    log quotation were right.
  - Commands: **PASS**. All 15 were exact.
  - Unsupported claims: FAIL.
- **Its findings:** A1 and A2 (medium), A3 to A16 (low).

The addenda were this session's own uncommitted text, so they were revised in place, from about
11:25Z to 11:28Z. Each change is marked with its finding's id in the report, and every new value was
printed by session 7 itself (`git show <commit>:<path> | shasum -a 256`, `git rev-parse`, `git log`,
`sed -n` of the cited record lines).

| Finding | Answer |
|---|---|
| A1 the ledger's own file and EXP-0050's code are missing from field 6 | **Fixed.** Added `ledger.jsonl` (last changed in `6b8690e`, an ancestor of `dde1634`), `cost_state_audit.json`, `exp_0050_reconcile.py`, `session_usage.py` and `call_costs.py` (changed in `b0d4cd6` at 06:15:54Z, after EXP-0050's 05:49:05Z run). The git-ignored session records are named as not in the repository |
| A2 `tests/test_agent.py` is v1's own test | **Fixed, as a correction to the runner report's §1 R4 row** in its addendum. The blob is `19a7b26c...` at `dde1634` and at `2fa5041`; `85dbf86`'s `agent.py` is v1 (`c84528c4...`). R4 rests on the SIGKILL exercise (U3 UNKNOWN), in line with runner F6 |
| A3 field 10 rows cite pushes stated before they happened | **Fixed.** Each addendum now cites the report's commits (`git log`) and the runner log's verified pushes: line 19 (`13062db`, 07:45:34Z) and line 22 (`dad4d48`, 08:34:45Z) |
| A4 "three in part" against two in part and one missing | **Fixed** |
| A5 field 3: lines 133 and 147 give `cba8a18`; v1's `runner.py` and `ledger.py` | **Fixed.** Added both blobs (`48334ab4...`, `73d50e2a...`), the same at `dde1634` and in the control copy, with the control copy's lines 387 and 214 |
| A6 "the fix" unqualified | **Fixed.** "The repair commit", with its review FAIL and F4 PENDING |
| A7 field 7 omits §1's empirical check | **Fixed** |
| A8 the runner report never names `cba8a18`; `gitops.py` | **Fixed.** Both added (`gitops.py` blob `43545e03...`) |
| A9 EXP-0051 part E; `e2e_smoke.json` and two more results unhashed | **Fixed.** Part E (record lines 155 to 159) is named; hashes of `e2e_smoke.json`, `launch_env.json` and `all_sessions.json` added |
| A10 three EXP-0049 scripts without a command line | **Fixed.** Named, with record lines 19 to 21, 43 and 54 |
| A11 the README cited was not in the checker's copy | **Answered by committing it** with this session |
| A12 `git diff --stat` compares with the index | **Fixed.** The text now names `git diff --stat HEAD -- <paths>`, which was rerun at 11:26:15Z over every hashed file. It printed only the runner's usage ledger, which is not among them |
| A13 the reconciliation's field 6 gives 16-digit prefixes | **Fixed.** The full values added (`c882263a...` at `13062db`, `bfb53c40...` at `dad4d48` and `2fa5041`) |
| A14 a future push stated as fact | **Fixed.** "is to be committed and pushed ... not verified when this was written" |
| A15 no `ls-remote` caveat in the values addendum | **Fixed** |
| A16 "lines 51 to 54" | **Fixed.** Lines 51 to 57 |

The revised addenda have had no check of their own.

## 6. Item (c): draft briefs for the review phase

- **The briefs.** `research/review/c05/BRIEF_COMMON_REVIEW_PHASE.md` and four topic briefs:
  - `integrity` (AUDIT-0002 and the reconciliation report);
  - `proposals` (both proposals, and G10);
  - `vnext-infra` (the infrastructure);
  - `p01` (the runner patch proposal).
- **Status.** Each is marked DRAFT. The launching session fills in the commit, the deadline and the
  clean copy's path, and hashes the briefs before a Reviewer starts.
- **Changed from session 3's common brief.**
  - Reviewers put their whole report in their final reply, since a subagent's Write of a report
    file is refused in this run.
  - They may run read-only git commands in the real repository.
  - Python runs with `-B`.
  - The `p01` topic may apply the patch inside a scratch clone only.
- **What is not in the briefs.** No session's conclusions about the work under review.

## 7. Checks of the fixes

Two more fresh contexts, launched at about 11:31Z with a deadline of 11:52Z, each a development
check by the same model:

- `research/review/c05/session07-fixcheck/BRIEF_code.md`: the fixes to the code and tests
  (`harness_fixes2.diff`, from the first checked version) and the preregistration's updates
  (`prereg_updates.diff`, against `2fa5041`);
- `research/review/c05/session07-fixcheck/BRIEF_addenda.md`: the revised addenda
  (`addenda_fixes.diff`, from the first checked text).

Both briefs and their 13 other inputs were hashed at 11:30:57Z (`fixcheck_brief_hashes.txt`). The
clean copy is `git archive` of `2fa5041` plus those files; in it, `shasum -c` gave 15 OK, and the
two test modules ran OK. The rest of this folder and the first checks' briefs and diffs were copied
in unhashed.

**The code fix-check** reported at 11:38:12Z: 442,627 ms, 22 tool uses, 113,520 tokens. Its reply is
saved as `research/review/c05/session07-fixcheck/FINDINGS_code.md`. It is verbatim except for one
literal backslash sequence. It was written through Python with `chr(92)`, so that the Write tool
would not turn it into a control character.
- **Its verdicts.** Answers FAIL (minor: K1 and K9 in part). New errors FAIL (L1 medium; L2 to L6
  low). Preregistration updates FAIL (minor, L7). Regressions **PASS**: session 5's five smoke
  outputs reproduce byte for byte, and the pinned hashes hold.

| Finding | Answer |
|---|---|
| L1 a driver fault is a selection failure when the SFS also fails another check | **Fixed.** `_driver_problem` checks the task id and the intent (present, a string, byte-equal) before `verify`, for any SFS that is an object. A missing or non-text intent is now a `HarnessDefect`, which changes K3's test: only a set that is not an object stays a `SelectionFailure`. The test adds the combined cases: another task with a missing span, a wrong intent with a draft fact, an intent with U+0007, an empty intent |
| L2 `arms` reads its files outside the `try` | **Fixed.** The SFS and the summary are read inside it, and a failed read is a FAIL with `kind: input_error` |
| L3 duplicate keys and deep nesting in `check`, `arms` and `manifest --verify` | **Fixed.** `_read_json` (strict UTF-8, no key twice, `RecursionError` becomes a `ValueError`) is used for every JSON file the CLI reads, and each read failure is a FAIL. Tested: `test_unreadable_files_fail_without_a_traceback` |
| L4 `input_error` undocumented | **Fixed.** The docstring and the preregistration's §3 say that it stops a run |
| L5 a 0-based index read as 1-based | **Fixed.** "at index 12 (from 0) of lengths 19 and 18" |
| L6 two behaviours unpinned | **Fixed.** A NaN and an infinity in a record's `balance` fail verification. Neither refusal class is a subclass of the other (asserted, and `assertNotIsInstance` per case) |
| L7 preregistration residuals | **Fixed.** §10's heading now reads "(none of it existed when first written)", with a dated note. §3 restores the deleted sentence as "no run may start until it is reviewed", and is aligned with L1. §9 says "the harness half" |

**The addenda fix-check** reported at 11:38:55Z: 491,166 ms, 26 tool uses, 138,382 tokens. Its reply
is saved as `research/review/c05/session07-fixcheck/FINDINGS_addenda.md`, verbatim except that
`&lt;` and `&gt;` are restored.
- **Its verdicts.** Answers FAIL (A11 and A12 in part). New facts **PASS** (every value right). New
  claims FAIL (B1 medium; B2, B3, B7 and B8 low). The README FAIL (B4 to B6, B9).
- **It ran one test.** It ran v1's own `tests/test_agent.py` against v1's `agent.py`: `Ran 6 tests`,
  `OK`.

| Finding | Answer |
|---|---|
| B1 the R4 correction leaves out the Reviewer's U2-4 UNKNOWN and F8 | **Fixed.** Both are added, from `research/review/c05/runner/REVIEW.md` lines 39 and 128 to 134 (read by session 7 with `git show 2fa5041:...`), with why the SIGKILL exercise does not cover F8 |
| B2 the Outcome's "each repair has a test that runner v1 fails" | **Fixed.** The correction now covers lines 3 and 4 too: R4 and R2's tag retry, per the Reviewer's U1-test FAIL (line 35) and U7 (line 51) |
| B3 the runner report's field 3 is in part too | **Fixed.** Marked in part; "Three" |
| B4 the `git diff --stat` command named is not the one run | **Fixed.** `addenda_facts.py` runs `git diff --stat HEAD --` over exactly the hashed paths. It printed nothing; `addenda_facts.txt` holds the output, and both addenda cite it |
| B5 "committing it" stated as done; the README cited without a hash | **Answered in part.** This README is to be committed by the runner with the session (not verified when written). Its final sha256 is in `final_hashes.txt` in this folder, written last. The reports cite the folder |
| B6 §4's table stale; the revision's commands not saved | **Fixed.** `addenda_facts.txt` holds every blob, hash, commit, ancestor and log line behind the four addenda. A note on §4's table is at the end of §8 |
| B7 no hash for the `call_costs.py` that EXP-0050 ran | **Fixed.** Added: at `cba8a18`, `94b3b9ec...` |
| B8 `cost_state_audit.json` is not an input of the reconstruction | **Fixed.** Its row says so (`exp_0050_reconcile.py` never names it; record lines 59 and 60) |
| B9 the id lists in the addenda intros | **Fixed.** Each intro lists its own ids, and A4 is marked |
| B10 the reconciliation heading; line 214 against 292 | **Fixed.** "fields 6, 9 and 10"; both lines cited |

These answers have had no check of their own.

## 8. Final checks

| When (UTC) | Command | Output file | Result |
|---|---|---|---|
| 11:42:18 | `python3 -B -m unittest tests.test_vnext_harness tests.test_selected_fact_set` | `new_tests_after_fixcheck.txt` | `Ran 116 tests`, `OK` |
| 11:43:24 | `python3 -B research/experiments/C05/session07/mutate_check.py` (N1 to N35) | `mutate_check_after_fixcheck.txt` | **34 of 35 caught**, the survivor N5 equivalent |
| 11:43:33 to 11:48:33 | `python3 -m gates check` | `gates_check_last.txt` | all 5 gates pass: `evaluator_integrity` ("protected files match pin"), `no_secrets` ("clean"), `file_size` ("ok"), `unit_tests` (`Ran 1570 tests in 299.595s`, `OK (skipped=1)`), `benchmark_non_regression` (`f1=0.9388 champion=0.9388`); `GATES_EXIT0` |
| 11:43:36 | `shasum -a 256` of the harness and its tests | the preregistration's §9 dated note | `vnext_harness.py` `4e2ba197...`, `tests/test_vnext_harness.py` `22c037e1...` |
| 11:44:32 | `python3 -B research/experiments/C05/session07/addenda_facts.py` | `addenda_facts.txt` | every git fact the addenda cite, as above |
| 11:31:46, again at 11:48:52 | `python3 -B research/experiments/C05/session03/pyc_and_shadow_check.py` | `pyc_and_shadow_check_final.txt` (the 11:48:52 run) | no shadowing name at the root; 0 `.pyc` files that Python would load with code that differs from the source (the same 3 stale caches as in sessions 4 to 6) |
| about 11:33 | `python3 -B -m research.experiments.handoff_fresh` | (terminal) | exit 0, "ok (fresh)" for both forms; it compares with runner v1's session 67, so only its load and length checks apply here |

No code was changed after 11:43:24Z. Markdown records and reports were edited while the last gates ran.

**A note on §4's table** (added after the addenda fix-check, B6). The table is the first assessment,
before the fact-check. The revised addenda mark more fields as given only in part:
- field 10 in all three reports, whose push sentences were written before the push;
- the runner report's field 3, which lacked `cba8a18`;
- the reconciliation report's field 6, which gave only prefixes.

Each addendum's own table is the current one.

## 9. A narrow last check of the addenda's B answers

No later review covers these report addenda, and each fix round so far had found one more medium
finding. So one more fresh context checked only the answers to B1 to B10.
- **Its brief:** `research/review/c05/session07-fixcheck2/BRIEF.md`. It was hashed at 11:49:34Z,
  with the revision's diff (`addenda_fixes2.diff`), the four reports, `addenda_facts.py`
  and `.txt`, and the previous findings (`brief_hashes.txt`; 9 OK in the clean copy).
- **Launch:** at about 11:50Z, with a deadline of 12:05Z.
- **Its report** came at 11:57:12Z: 478,211 ms, 25 tool uses, 134,921 tokens. The reply is saved as
  `research/review/c05/session07-fixcheck2/FINDINGS.md`, verbatim except that `&lt;`, `&gt;` and
  `&gt;=` are restored.
- **Its verdicts.**
  - Answers: FAIL. B5 was not fixed; B4, B6 and B9 were fixed in part.
  - The R4 correction: FAIL, on wording only. Every cited line and quote was right.
  - New facts: **PASS**. `addenda_facts.txt` matched a rerun of its script.
  - New errors: FAIL. C1 to C9, all low.
- **The README** was not in its copy, so it marked the README's parts UNKNOWN.

| Finding | Answer |
|---|---|
| C1 "the agent's pid" is the watchdog's | **Fixed** |
| C2 F8 runs to line 138 | **Fixed** |
| C3 the session 3 addendum names more findings than F5 to F7 | **Fixed.** Its summary and corrections are both named; neither names F4 nor F8 |
| C4 the correction's heading | **Fixed.** It now names the Outcome (lines 3 and 4) too |
| C5 "does not hold" | **Fixed.** Now "is not shown" |
| C6 "exactly these paths" | **Fixed.** Now "the 22 paths of `addenda_facts.py` (both tables and `pool.json`)" |
| C7 `call_costs.py` "as EXP-0050 ran it" is inferred | **Fixed.** Now "as committed when EXP-0050 ran ... the copy that actually ran is not recorded" |
| C8 lists of what each check asked for | **Fixed.** B9's and B10's answers are marked. B5 is answered in each addendum by `final_hashes.txt`, written last, and the VALUES and reconciliation addenda mention the second check |
| C9 "1,385 tests passed" is a commit message | **Fixed.** The text quotes `85dbf86`'s commit message as such. `addenda_facts.py` now prints it, and its rerun at 11:59:00Z wrote `addenda_facts.txt` again |

**B5, about this README's own hash.** The addenda cite this folder, not a hash of this file, since
the file changes until the session ends. `final_hashes.txt`, written last, holds its sha256 and those
of the session's other final files. These answers have had no check of their own.
