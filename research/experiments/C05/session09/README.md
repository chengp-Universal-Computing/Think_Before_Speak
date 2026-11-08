# Cycle 05, runner session 9: a review of session 8's records, and the vnext-infra fixes

**Run** `run-28617b6b`. **Phase:** independent_review (13:04:01Z to 16:04:01Z). **Session:** started
13:07:44Z by the runner, limit 14:37:44Z; the session's first `date -u` printed 13:07:48Z. HEAD at
the start: `ec49e32c0ddff04ab76c3dfb76de094213372d4c` (session 8's commit; `runner.log`:
"13:07:42Z integrated: session 8 passed gates; committed ec49e32c0d", "13:07:44Z pushed: ... =
ec49e32c0d (verified)"). Every time below is one that `date -u` or a tool printed.

What this session did:
1. An **independent review** (topic `records-s08`) of session 8's committed records, including whether
   the 17 problems of the earlier development check (K1 to K17) were corrected.
2. **Fixes of the `vnext-infra` review's findings** (`research/review/c05/vnext-infra/REVIEW.md`):
   F1, F3, F4, F5, F6 and F8 in code and tests; F2 and F7 recorded for the founder.
3. A **fresh check of those fixes** (topic `vnext-infra-fixes`), before the commit, as a patch.
4. **Answers** to the `records-s08` review, as dated, append-only notes.

No benchmark model call, no benchmark data read or written, no run. Nothing approved, pinned or
promoted. No runner, ledger or gate file was written.

## 1. The `records-s08` review

- **Brief:** `research/review/c05/records-s08/BRIEF.md` (written by session 9), following the common
  brief `research/review/c05/BRIEF_COMMON_REVIEW_PHASE.md` §1 to §7. Both hashed at 13:09:53Z
  (`brief_hashes.txt`).
- **Clean copy:** `/tmp/claude-501/s09rev-records/tree`, `git archive ec49e32c0d`;
  `research/experiments/C05/session08/clean_copy_check.py HEAD <dir>` printed "MATCH ...: missing 0,
  different 0, extra 0" for 1,339 files (`clean_copy_records.out`).
- **Launch:** one general-purpose Agent-tool context, started right after 13:09:53Z, deadline 14:00Z.
  It printed its brief hashes at 13:10:09Z (both matched) and finished at 13:24:50Z (its last
  `date -u`). The Agent tool reported 953,845 ms, 61 tool uses, 232,802 tokens.
- **Saving the reply.** `orchestrator/state/c05/s09/extract_reply.py` (git-ignored scratch) read the
  Agent tool's JSONL transcript, wrote the last assistant text to a file and printed only its length
  (17,334 characters), its sha256 and marker checks. The transcript holds the text unescaped (0
  `&lt;`, 0 `&gt;`, 0 `&amp;`; 30 literal `<br>`), so nothing had to be restored, unlike the
  notification text, which showed `&lt;br&gt;`. Saved as `research/review/c05/records-s08/REVIEW.md`
  (sha256 `ce57cd0f…62b5`). The scratch files it named are copied beside it; their sha256 are in
  `evidence_records-s08.txt`. Not copied, as it asked: its repository clone, its draft copy, its
  generated mutants and two copies of committed `pool.json` files.
- **Outcome: FAIL.** One high finding, F1: AUDIT-0002's addendum says two of the integrity
  Reviewer's six `pool.json` mutants get through the repeatable checks; four do (m1, m2, m5, m6).
  Six low findings (F2 to F7). A7: 15 of K1 to K17 corrected; K3 partly (= F4), and K7's correction
  introduced F1.
- **Session 9's own check of F1's source** (before writing the correction):
  `research/review/c05/integrity/REVIEW.md` line 34 (I1c) reads "`research.pool check` still prints
  ok for m1, m2, m5 and m6, and the record's 107 tests pass with m5 or m2 in place";
  `integrity/pool_controls.out` shows `ok: 8 candidates, 0 problems` with `exit=0` for m1, m2, m5
  and m6 and `FAIL: 8 candidates, 1 problems` for m3 and m4; `integrity/pool_mutants.py` line 59
  makes m6 by replacing "NOT APPROVED" with "APPROVED". The Reviewer's `mutant_tests_all.out` gives
  "Ran 107 tests ... OK" for m1, m2, m5 and m6 and `FAILED (failures=1)` for m3 and m4.

## 2. Answers to `records-s08`

All are dated and appended at the end of their files; no earlier line was changed.

| Finding | Answer |
|---|---|
| F1 (high) | `research/candidates/AUDIT-0002-values-0.2.md`: "Correction, 2026-11-06 (added by runner session 9)" |
| F2, F3, F4, F7 (low) | `reports/INDEPENDENT_REVIEW_C05.md`, session 9's section |
| F5 (low) | `reports/CYCLE_05_STABILIZATION.md`, session 9's entry |
| F6 (low) | `research/experiments/C05/session08/README.md`: "Note, 2026-11-06 (added by runner session 9)" |

## 3. The `vnext-infra` fixes

Files: `research/benchmarks/selected_fact_set.py`, `research/benchmarks/vnext_harness.py`,
`tests/test_selected_fact_set.py`, `tests/test_vnext_harness.py` (PROPOSED infrastructure, PENDING
the founder; none of them is a frozen evaluator, a gate or benchmark data).

| Finding | What changed |
|---|---|
| F1 (medium) | New `selected_fact_set.parse_markdown(text, packet_hash=None)`: a strict, total reader of arm D's markdown in the layout `tbs.packet02.render_markdown` writes for `render_packet`'s packets (title and intent; status line, which must fit the Clarify section; hash line, which must show the packet's hash; the Clarify list; one block per concept: heading with `fN` and kind, definition line, attribute lines). `identity` now reads the facts back from the markdown too and compares them with `rendered_facts(sfs)`; its problems are labelled `arm D markdown:`. The module and `identity` docstrings say what is checked, and that the byte checks alone cannot find a renderer fault. |
| F2 (medium) | Not decided (preregistration §12 items 18 and 19). The reader reads each field by position, so a statement shaped like a heading or an attribute line is read back as itself and identity passes, as before. A new test pins this and its evidence: 8 lines starting with `### ` for 7 facts, and 9 starting with `- status: `. |
| F3 (low) | `vnext_harness.assemble` raises `HarnessDefect` first for a task id that is not a slug. |
| F4 (low) | `manifest DIR --expect HASH` without `--verify` is a usage error (exit 2, "--expect needs --verify"); make mode prints a JSON FAIL with exit 1 instead of a traceback. |
| F5 (low) | Tests for the review's survivors: M8 (a missing fact with a source grounds no inference), M18 (a FIFO is refused by `dataset_manifest` and `load_context`; the call runs in a daemon thread with a 10 s join, and a blocked reader is released by opening the FIFO's writing end) and R2 (`packet02.render_markdown` faked with ten faults, R2's dropped certainty among them; each must fail identity through the markdown read-back). |
| F6 (medium) | New `vnext_harness.context_problem(context)`: a context must map document ids to texts, with every id in the SFS text domain. `assemble` raises `HarnessDefect` for a context that fails it; `load_context` raises `ValueError` for such a file name. Arm A's dropping of trailing newlines is documented and pinned by a test, not changed; document delimiters that a document's text cannot forge are not added (both for the founder). |
| F7 (low) | Not changed (for the founder: refuse unassigned code points, or record and pin the Python and Unicode versions). |
| F8 (low) | `occurs` counts letters, combining marks and numbers (Unicode categories L, M, N) as word characters, so `Dana` does not occur in `Dana` followed by U+0301. |

**Tests.** `python3 -B -m unittest tests.test_selected_fact_set tests.test_vnext_harness`: 116 tests
before the change; 129 after it, all OK (13:24:58Z run: "Ran 129 tests in 1.089s", "OK").

**Mutation checks** (in memory; no file written):
- `mutate_check.py` (new, this folder): 31 mutants of the new code and of the review's survivors M8,
  M18 and R2 (R2 by exec'ing a mutated `tbs.packet02._concept_lines` and putting the original
  function back). The first run left 5 survivors (P9, P11, P13, P15, P16; `P16` was equivalent,
  because the block length was checked twice). The code was simplified so the length is checked once,
  five layout cases were added to the tests, and a reader control for session 5's M19 was added.
  Final run: "survivors: 0 of 31" (`mutate_check.txt`).
- Session 7's `research/experiments/C05/session07/mutate_check.py`: "survivors: 1 of 35" (N5, the
  equivalent mutant it recorded before) (`mutate_check_session07.txt`).
- Session 5's `research/experiments/C05/session05/mutants/mutate_check.py`: "survivors: 3 of 33"
  (M20, M22 and M29, as it recorded before), and "M1 trailing-newline check off: SNIPPET NOT FOUND
  EXACTLY ONCE (2)", because `parse_markdown` has the same line; this session's P17 covers M1
  (`mutate_check_session05.txt`). Its M19 survived once, because the markdown read-back now also
  catches a sender line; the new reader test `test_a_sender_or_receiver` keeps the packet reader's
  own check visible, and M19 is caught again.

## 4. The fresh check of the fixes (`vnext-infra-fixes`)

- **Patch:** `research/review/c05/vnext-infra-fixes/fixes.diff` = `git diff ec49e32` of the four files
  plus `git diff --no-index /dev/null` of this folder's `mutate_check.py`; sha256 `2127989b…f6a4`.
- **Tree:** `/tmp/claude-501/s09rev-fixes/tree` = `git archive ec49e32c0d` + `git apply` of the
  patch ("Applied patch ... cleanly" for all 5 files). `clean_copy_check.py` printed "DIFFER ...:
  missing 0, different 4, extra 1", exactly the patch's files, and `fixes_tree_check.out` shows those
  5 files byte for byte equal to the working tree's.
- **Brief:** `research/review/c05/vnext-infra-fixes/BRIEF.md`, hashed with the patch at 13:27:44Z.
- **Launch:** one general-purpose Agent-tool context, right after 13:27:44Z; deadline 14:08Z.
- **Outcome:** §5.

## 5. The fix check's outcome, and the answers

- **Outcome: UNKNOWN**, no high finding (`research/review/c05/vnext-infra-fixes/REVIEW.md`, saved
  byte for byte from the transcript by `extract_reply.py`: 14,589 characters, sha256 `a9ec1e3d…92c2`;
  0 escaped entities). The checker's first `date -u` printed 13:28:02Z, its three hashes all matched, and it
  finished at 13:44:54Z (its last `date -u`); the Agent tool reported 1,090,802 ms, 49 tool uses, 218,948 tokens. The files it named
  are copied beside its reply (its whole trees `base/`, `ref/`, `mutcopy/` and its CLI fixtures are
  not, as it asked).
- **Its findings:** FX1 (medium): `parse_markdown` raised `ValueError` for a Clarify label of more than
  4,300 digits (`int()` of the label), so neither it nor `identity` was total. FX2 (low): 11 of its 15
  own mutants survived; six are shown non-equivalent (O1, O2, O3, O9, O10, O13), and O6 too. FX3 (low):
  `manifest DIR --verify ""` changed from make mode to a FAIL without a test. FX4 (low): a refused
  file name is an `input_error` in the CLI and a `HarnessDefect` in `assemble`. FX5 (low): two
  docstrings ("made first"; `HarnessDefect`'s list).
- **Session 9 saw FX1 early** in the checker's running output (`x2_attack.out`, read just after `date -u` printed 13:36:45Z) and
  prepared the answers in a scratch copy (`/tmp/claude-501/s09next/tree`), copying them into the
  working tree only after the reply (13:51:35Z).
- **The answers** (`research/review/c05/vnext-infra-fixes/fixes2.diff`, written by `difflib` from the
  checked files to the final ones; sha256 `75977732…e5a7`; `git apply` of it on a copy of the checked
  tree reproduces all five final files byte for byte, `cmp` SAME):
  - FX1: labels are compared by their place among the concepts read (`known[label]`), never with `int`;
    a 5,000-digit label is now a problem ("not a concept read here"), with a test case.
  - FX2: new cases in the layout test (a free line after the title, another status-line prefix,
    `- rule:` and `- ROLE:` role prefixes, a `- STATUS:` attribute prefix, a `fact 99` heading for f3,
    a 5,000-digit label), an empty Clarify section under `needs_clarification` for a set with no
    missing fact, a key `fact sheet`, Mc (U+0903) and Me (U+0488) marks and the values `-5` and `5-`
    in `occurs`, the task id checked before a bad intent and context, `--expect ""` without
    `--verify`, and an unreadable file in make mode (skipped where mode bits are not enforced).
  - FX3: a comment and a test (run on a link-free directory, since a first version ran it after the
    symlink was made and so could not tell make mode from a FAIL; mutant F5 found that).
  - FX4: the module docstring's `input_error` now includes a context file name `load_context`
    refuses. FX5: both docstrings corrected.
- **Tests and mutants on the final code:** 129 tests OK. `mutate_check.py` now has 45 mutants (14
  added: P19 to P26, W3, W4, T2, F3 to F5, matching the checker's survivors and FX1's `int`):
  "survivors: 0 of 45" (in a run that ended by 13:54:36Z, into `mutate_check_final.txt`, which §5b's run later
  overwrote; the narrow check's Y4b printed the same line). Session 7's: "survivors: 1 of 35" (N5)
  (`mutate_check_session07_final.txt`). Session 5's: "survivors: 3 of 33" (M20, M22, M29; M1 not
  applied, as in §3) (`mutate_check_session05_final.txt`). (`mutate_check.txt` and the two
  `mutate_check_session0*.txt` files are the first round's outputs, §3.)
- **Final hashes** (printed at 13:54:40Z): `selected_fact_set.py` `2421615b…f77a`, `vnext_harness.py`
  `1abe95ce…9934`, `tests/test_selected_fact_set.py` `8623c630…4548`, `tests/test_vnext_harness.py`
  `de6766ff…48cc`, `mutate_check.py` `659f8eda…85bf` (full values in the preregistration's session 9
  addendum).
- **The answers have had no check of their own.**

## 5b. A narrow check of the answers, and the last answers

- **Check:** brief `research/review/c05/vnext-infra-fixes/BRIEF_FIXES2.md`, hashed with `fixes.diff`,
  `fixes2.diff` and the common brief at 14:00:26Z (`brief_hashes.txt`). Tree
  `/tmp/claude-501/s09rev-fx2/tree` = `git archive ec49e32c0d` + `fixes.diff` + `fixes2.diff`
  (`fixes2_tree_check.out`: the 5 files equal the working tree's). One general-purpose context, right
  after 14:00:26Z, deadline 14:20Z; its `date -u` printed 14:00:46Z first and 14:05:58Z last; the
  Agent tool reported 343,527 ms, 33 tool uses, 99,055 tokens. Reply saved byte for byte by
  `extract_reply.py` (7,366 characters, sha256 `991a4c65…25c7`) as `REVIEW_FIXES2.md`, its files in
  `research/review/c05/vnext-infra-fixes/fixes2-check/` (hashes appended to
  `evidence_vnext-infra-fixes.txt`).
- **Outcome: UNKNOWN.** FX1 to FX5 answered correctly (Y1a, Y1b, Y2, Y3, Y4 PASS: long and malformed
  labels give problems; "fuzz texts 20000, exceptions 0"; the first check's mutants leave only the
  equivalent O8, "survivors: 1 of 15"; "survivors: 0 of 45"; nothing beyond FX1 to FX5 changed). The
  UNKNOWN is Y1c, FY1 (low, older than session 9's change): `identity` raised `ValueError` on a
  packet JSON holding a 5,001-digit integer (`parse_packet` caught only `PacketError`, and
  `json.loads` raises a plain `ValueError`). FY2 (low): the `input_error` definition left out
  symbolic links. FY3 (low): the mode-000 case was skipped without a report where mode bits are not
  enforced.
- **The answers** (`research/review/c05/vnext-infra-fixes/fixes3.diff`, 103 lines, sha256
  `fa3f0396…3d22`, from the `fixes2` state to the final files; `git apply` on a copy of that tree
  reproduces all five byte for byte, `fixes3_tree_check.out`): `parse_packet` catches `ValueError` and
  `RecursionError` (`PacketError` is a `ValueError`), with the test
  `test_a_packet_json_with_a_huge_integer_fails_without_raising`; the module docstring's
  `input_error` names symbolic links and special files; the mode-000 case is its own test,
  `test_manifest_make_mode_reports_an_unreadable_file`, which calls `skipTest` where the file stays
  readable. Mutant P27 (parse_packet catching only `PacketError`) added.
- **Last results** (printed at 14:08:25Z and 14:09:56Z): "Ran 131 tests ... OK"; session 9's
  check "survivors: 0 of 46" (`mutate_check_final.txt`, overwritten by this run); session 7's
  "survivors: 1 of 35" (N5); session 5's "survivors: 3 of 33" (M20, M22, M29; M1 not applied)
  (`mutate_check_session07_last.txt`, `mutate_check_session05_last.txt`).
- **Final hashes** (14:09:56Z): `selected_fact_set.py` `dd1040d5…a2e1`, `vnext_harness.py`
  `c0e6236a…b23f`, `tests/test_selected_fact_set.py` `00564a1e…fd0a`, `tests/test_vnext_harness.py`
  `43110cf6…e687`, `mutate_check.py` `429c6858…f9f872`. §5's hashes are the `fixes2` state.
- **`fixes3.diff` has had no check of its own.**

## 6. Gates and planted-file check on the working tree

- `python3 -B -m gates check`, from 13:31:25Z to 13:36:28Z, with the fixes and the answers of §2 in
  place: all 5 gates pass; `unit_tests` "Ran 1583 tests in 302.921s ... OK (skipped=1)" (1,570 at
  session 8 plus 13 new); `benchmark_non_regression` "f1=0.9388 champion=0.9388"; `GATES_EXIT0`
  (`gates_check.txt`).
- `research/experiments/C05/session03/pyc_and_shadow_check.py` at 13:32:51Z: no root-level module
  shadows a standard-library name; of 318 `.pyc` files, 3 are stale caches Python would recompile
  (the same 3 as in session 8's run) and 0 would load code that differs from its source
  (`pyc_and_shadow_check.txt`).
- `python3 -B -m gates check` again, from 13:51:58Z to 13:57:03Z, on the final code (§5's answers in
  place; records were still being written): all 5 gates pass; `unit_tests` "Ran 1583 tests in
  304.008s ... OK (skipped=1)"; `benchmark_non_regression` "f1=0.9388 champion=0.9388";
  `GATES_EXIT0` (`gates_check_final.txt`).
- `python3 -B -m gates check` a third time, from 14:08:31Z to 14:13:35Z, on the last code (§5b's
  answers in place): all 5 gates pass; `unit_tests` "Ran 1585 tests in 302.840s ... OK (skipped=1)"
  (two new tests); `benchmark_non_regression` "f1=0.9388 champion=0.9388"; `GATES_EXIT0`
  (`gates_check_last.txt`). The runner gates the committed tree again.
- The planted-file check again at the end (`pyc_and_shadow_check_final.txt`): no shadowing module;
  0 caches that would load code differing from its source.

## 7. What this session did not do

- No check of its record answers (§2) or of `fixes3.diff` (§5b). They are the next session's to check.
- No change to F2 (preregistration §12 items 18 and 19) or F7 (new item 28); no new arm A delimiters
  (new item 27). No revised P01 patch.
- No benchmark model call, no benchmark data read or written, no run; nothing approved, pinned,
  promoted, merged or tagged; no runner, ledger or gate file written.

## Note, 2026-11-06 (added by runner session 10; the text above is unchanged)

Sections 1, 5 and 5b say each Reviewer's reply was saved "byte for byte". Each saved file is the
reply plus one final newline: `orchestrator/state/c05/s09/extract_reply.py` writes the text with a
newline added when it has none, and prints the length of the text before that newline. The committed
files are 17,335, 14,590 and 7,367 characters against the printed 17,334, 14,589 and 7,366 (an
independent review of these records, `research/review/c05/records-s09/REVIEW.md` F5, low; checked again
by session 10 with a `python3 -c` count). The recorded sha256 values are of the committed files.
