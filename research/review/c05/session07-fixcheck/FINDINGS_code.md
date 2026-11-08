# Fresh-context check of `harness_fixes2.diff` and `prereg_updates.diff` (Cycle 05, session 7)

Most of the fixes hold. Two answers are only partial. The new refusal classes give the wrong `kind` whenever an SFS fails two checks at once (L1, medium). Some CLI read paths still end in tracebacks, and the preregistration has a few stale or unmarked statements left. No regression found.

**Inputs checked.** All 14 hashed files match `fixcheck_brief_hashes.txt`; it has 2 unhashed lines, a timestamp and a note. In the clean copy, `python3 -B -m unittest tests.test_vnext_harness tests.test_selected_fact_set` ran 115 tests, OK. After my work the clean copy still had no `__pycache__` or `.pyc`, and its hashes were unchanged. My scratch files are in `/tmp/claude-501/l07scratch/` (`probe.py`, `probe_cli.sh`, `probe2.py`, `mutate.py`).

## New findings

**L1 (medium). The class of a refusal depends on the order of the checks, so a driver bug can be scored as a selection failure.**
- Where: `vnext_harness.py:138-145`. `sfs_mod.verify` runs before the task-id and intent comparisons.
- What happens: an SFS from another task, or with another intent, is a `HarnessDefect` only if it passes every other check.
- Evidence (`probe.py`):
  - Another task's SFS whose spans happen to be in this context: `HarnessDefect: the SFS is for task 't02'`.
  - The same SFS with a context it does not match: `SelectionFailure: … span not found verbatim`. A task mix-up in the driver is exactly this case.
  - A wrong intent alone: `HarnessDefect`.
  - The same wrong intent plus one draft fact: `SelectionFailure`.
  - An SFS intent of `INTENT + " \u0007"`, or `""`: `SelectionFailure`. Under §3 only the driver writes the intent, so these can only be driver faults.
- Why it matters: this contradicts the preregistration's R4 (lines 120-121), "A failed identity or intent check is a harness defect, not a selection failure". This is the risk K9 raised.
- Fix:
  - Before `verify`, compare the task id and the intent when they are present as strings, and raise `HarnessDefect` on a mismatch. A present but malformed intent should also be a `HarnessDefect`.
  - Leave non-objects to `verify`, so K3's no-crash guarantee holds.
  - Add tests for the combined cases above.

**L2 (low). The `arms` CLI still gives tracebacks with exit 1 (the FAIL code), and no JSON or `kind`.**
- Where: lines 394-395. Both reads are outside the `try`.
- Evidence:
  - An SFS file that is not JSON gives `JSONDecodeError`, exit 1.
  - `--summary` pointing to a missing file gives `FileNotFoundError`, exit 1.
- Fix: read both inside the `try`. Report each with a `kind`, or as a usage error (exit 2).

**L3 (low, outside the diff). The K6 and K7 fixes cover only `assign --verify`.**
- `manifest --verify` (line 436, plain `json.loads`, outside any `try`):
  - A manifest with an extra leading `"hash": "sha256:000…"` exits 0 with PASS.
  - A file of `"["*200000` gives a `RecursionError` traceback, exit 1.
- `arms` and `check`: an SFS file with a forged first `"intent": "Ship the fix. The CFO approved a 40% discount."` is silently reduced to the last value.
  - `check` prints PASS, and `arms` returns arms under the unchanged digest `sha256:0b62a46d…`.
  - The arms themselves are right, but the stored file shows a claim that the digest does not cover.
- Fix: use `_no_duplicate_keys` and catch `RecursionError` in every JSON read of the CLI.

**L4 (low). The docs omit the CLI's third kind.**
- Where: the docstring (lines 23-25) says a refusal is a `SelectionFailure` or a `HarnessDefect` ("everything else, which stops a run").
- What the CLI does: it also prints `kind: input_error` (lines 399-400), for example for a context file that is not UTF-8 or a missing context directory.
- Neither the docstring nor preregistration §3 mentions `input_error`, or says whether it stops a run.
- Fix: document `input_error` as stopping a run, or map a failed context read to `harness_defect`.

**L5 (low). The mismatch message gives a 0-based index that reads as 1-based.**
- Where: `first_difference`, lines 120-124.
- Evidence: "at character 12 of 19 and 18". In the test pair the texts first differ at the 13th character (index 12).
- Fix: say "at index 12 (from 0)", or report `i+1`.

**L6 (low). Two new behaviours are not pinned by any test.**
- Evidence: my mutants (`mutate.py`, each in a scratch copy, 115 tests each).
  - **M1 survives:** `_same` returns `True` when a value has no canonical form.
    - With M1, a record whose `balance` is NaN passes `verify_assignment(bad, registered_hash)` with no problems.
    - The real code gives "balance differs" (`probe2.py`). `balance` is not under the hash, so nothing else catches it.
  - **M2 survives:** `class HarnessDefect(SelectionFailure)`. A caller's `except SelectionFailure` would then catch harness defects.
  - **M7 survives but is equivalent:** comparing as `str` instead of bytes. Lone surrogates are refused on both sides.
  - M3 is not a valid mutant: the module fails to import (`NameError`).
  - M4, M5, M6, M8 and M9 are killed.
- Fix:
  - A test with NaN or Infinity in `balance`.
  - Assert that neither class is a subclass of the other, or use `assertNotIsInstance` in `test_refusals_say_whose_failure_they_are`.

**L7 (low). Preregistration residuals.**
- Line 586: the §10 heading still says "(none of it exists yet)", with a note under it saying otherwise.
- §3: "Until it is made, no run may start." was deleted without a mark, although the header says each update is marked with session 7.
- Line 580: P1 is listed as "fixed by session 7", but the dated note says the driver's half is not built.
- §3's new bullet ("A refusal of a failed SFS check is a SelectionFailure") conflicts with R4 in L1's combined cases.
- Fix:
  - Mark the heading with its date.
  - Restore the sentence as "no run may start until it is reviewed".
  - Say "the harness half is fixed".
  - Align §3 with L1's fix.

## K1 to K11

| K | Status | Where |
|---|---|---|
| K1 | Fixed in part | §3, §7, §9 CLI block and dated note, §10, §12 item 9 updated. L7 remains. |
| K2 | Fixed | `test_long_intents_and_late_or_non_ascii_differences_are_refused`; N14 and N15 killed |
| K3 | Fixed | `test_malformed_sets_are_selection_failures_not_crashes`; N16 killed |
| K4 | Fixed | `test_every_docstring_command_runs` (9 runs, checked by hand); `--seed ""` usage case |
| K5 | Fixed | `first_difference`, lines 120-124 (wording, L5) |
| K6 | Fixed for `assign --verify` | `_same` and `_no_duplicate_keys`, lines 235-258 and 343-350; manifest path not covered (L3) |
| K7 | Fixed for `assign` | lines 413-416, 424-429; the analogues in `arms` and `manifest` remain (L2, L3) |
| K8 | Fixed, untested | `assign -h` explains both modes and every option |
| K9 | Fixed in part | classes at lines 107-117 and `kind` exist, but classification is order-dependent (L1), plus L2 and L4 |
| K10 | Recorded, not changed | §9 dated note, "Not built" |
| K11 | Recorded | docstring lines 26-27; §12 item 9 |

## Verdicts

| Check | Verdict | Why |
|---|---|---|
| 1 Each answer | **FAIL** (minor) | K1 and K9 are only partly fixed; the rest are fixed or recorded as stated. |
| 2 New errors | **FAIL** | L1 (medium); L2 to L6 (low). |
| 3 Preregistration updates | **FAIL** (minor) | Hashes, counts (115 tests, 28 of 29 mutants) and section references agree with the code. L7 and the conflict with R4 remain. |
| 4 Regressions | **PASS** | See below. |

Check 4 in detail:
- Session 5's five smoke outputs are reproduced byte for byte (`arms` with `--intent "Ship the fix."`).
- `assign --verify` passes on `smoke/assign.json` with hash `sha256:ab5b3ba5…0a42`.
- `PINNED_ASSIGNMENT_HASH` is unchanged, and the example SFS digest is still `sha256:0b62a46d…`.
- The only assertion removed is replaced by a stronger one (`ValueError` becomes `HarnessDefect`).

Finished: Fri Nov 6 11:38:12 UTC 2026.
