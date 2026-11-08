# AUDIT-0002: values 0.2's registry entry and the founder's decision D-02 (Cycle 05)

**Kind:** correction record (taskbook v3.1 §2 and §9: corrections are added as new records, with a
link to the original). Written 2026-11-06 by runner session 4 of Cycle 05 (`run-28617b6b`). It
answers the values follow-up Reviewer's finding F5. It changes no status, measurement, threshold,
record or result, and it decides nothing: D-02 is the founder's decision.

## What the registry said

`research/candidates/pool.json`, entry `render02_values_0_2` (values 0.2,
`tbs/candidates/render02_values_0_2.py`, sha256 `03492bb4d79f38ac...`), status `scored` since
2026-11-04T13:51:46Z (EXP-0042). Its `next` list holds, at line 278 of the file at `13062db`:

> "PROPOSED FOR PROMOTION (owner approval needed; a promoted step needs an owner approval
> reference): values 0.2 as the rendering that receivers get, by EXP-0042's rule ..."

That text was first written in commit `1581a0f` (2026-11-04T14:27:57Z, Cycle 3, "EXP-0042 run:
values 0.2 to receivers passes Q7, Q7s, Q8, Q8s ..."), at line 215 of the file then. It was a
proposal awaiting the owner, and it stays as written.

## The finding

The values follow-up Reviewer (`research/review/c05/values-0.3-followup/REVIEW.md`, lines 126 to
135, finding F5, low) found that on `dev` the entry still shows the open proposal and that the file
never mentions D-02, so a reader of the registry sees a promotion proposal and no record that the
founder declined it. Its proposed fix: append a dated note, without rewriting the original text,
saying that D-02 means values 0.2 is not approved for promotion, with a link to the original step.
(The review calls the proposal "the Cycle 4 next step"; it was written in Cycle 3, by runner
session 49.) AUDIT-0001 (lines 85 to 87) had already checked this entry and found its status
correct.

## The founder's decision

D-02 (`docs/directives/v3.1-cycle05.md` lines 88 to 100; `governance/FOUNDER_DECISIONS_C05.md`,
the D-02 row): "Values 0.2 is not approved for promotion. ... Preserve the implementation and
existing experimental results as historical evidence. Fix and test the defect in an isolated
candidate branch. Do not promote Values 0.2 automatically after the fix. Promotion requires an
independent review and a separate human decision."

## The correction

One item is appended to the entry's `next` list (the file's only change; the earlier item gains
the comma that JSON needs before a new item):

> "Cycle 05 (2026-11-06; AUDIT-0002): the founder's decision D-02 (...) answers the promotion
> proposal above (first written in 1581a0f): values 0.2 is NOT APPROVED FOR PROMOTION. ... No
> status step is added: D-02 freezes promotion, it does not reject or retire the candidate, so the
> status stays scored. The items above are history."

**Why a note and not a status step.** The pool's end statuses are `promoted`, `rejected` and
`retired`, and nothing may follow an end (`research/pool.py`, docstring lines 8 to 13 and
`step_error`). D-02 is worded as a freeze ("not approved for promotion"), and it keeps a later
decision open ("Promotion requires an independent review and a separate human decision"). Writing
`rejected` or `retired` would close that decision, which only the founder may do. Linker v2 got a
`rejected` step (AUDIT-0001) because D-03 says "REJECTED FOR PROMOTION" in those words.

**Current status: SCORED, NOT APPROVED FOR PROMOTION (D-02).** Values 0.3, the F1 fix
(`candidate/values-0.3-f1`, `a6f6d64`, EXP-0049), has no entry in this branch's pool; it is not
promoted either (`reports/VALUES_02_SECURITY_REVIEW.md` §9, PENDING the founder).

## Verification (session 4, 2026-11-06, commands and outputs in `research/experiments/C05/session04/`)

| Check | Before | After |
|---|---|---|
| `python3 -m research.pool check` | `ok: 8 candidates, 0 problems` | `ok: 8 candidates, 0 problems` |
| `python3 -m research.frozen check` | `ok: 240 entries, 0 problems` | (the pool is not in the frozen registry) |
| `python3 -m unittest tests.test_pool tests.test_frozen_registry` | 29 tests OK | in the 107 below |
| the same plus `tests.test_exp_0044_driver tests.test_loop_validator_review` | | 107 tests OK |
| `pool_append_only.py` before → after (structural: old history and `next` are prefixes, other keys equal) | | `APPEND_ONLY yes`; one `next` item added, no step |
| the same, reversed (negative control) | | `APPEND_ONLY no` (exit 1) |
| sha256 of `research/candidates/pool.json` | `c882263ace3a06fb...` (`13062db`) | `bfb53c403708b776...` |

## Other candidates

None changed. `linker_v2` stays `rejected` (AUDIT-0001); `render02_values_0_1` stays `rejected`
(REV-0005's batch); `render02_compact_0_1` stays `reviewed`.

## Addendum, 2026-11-06: the independent review (added by runner session 8; the text above is unchanged)

- **The review.** `research/review/c05/integrity/REVIEW.md`, topic `integrity`, of commit
  `1087174`. Its verdict is **PASS**, with nine low findings. Its checks I1 and I2 cover this
  record:
  - the pool change is append-only;
  - the record's `pool_append_only.py` catches all six of the Reviewer's mutants;
  - the hashes match;
  - every registry line, commit and source named here checks out.

  Three findings concern this record (F1 to F3), and these answers have had no check of their own.
- **F1 (low): the pool check needs git history.**
  - In a git checkout, the verification table's `python3 -m research.pool check` gives
    `ok: 8 candidates, 0 problems`.
  - In a `git archive` copy, the form Reviewers are given, it prints
    `FAIL: 8 candidates, 17 problems` and exits 1. All 17 problems are git checks of committed
    batches.
  - The 107-test command needs history too: 13 errors in an archive copy (governance F6).
  - So run both in a clone or checkout with history.
- **F2 (low): a limit of these checks.**
  - Two of the Reviewer's six mutants (m1 to m6) get through. m5 deletes this record's note from
    `pool.json`, and m2 rewrites the earlier proposal in place. With either, `research.pool check`
    still prints ok, and the 107 tests still pass.
  - Only `pool_append_only.py` catches them, run by hand against the right "before" file. So
    nothing repeatable protects the note.
  - The cure is governance F5, an append-only check of the pool inside the pinned gates, PENDING the
    founder.
- **F3 (low): the quotation's source.** The D-02 quotation under "The founder's decision" is
  verbatim from taskbook lines 90 to 100 (`docs/directives/v3.1-cycle05.md`). The D-02 row of
  `governance/FOUNDER_DECISIONS_C05.md` (line 29) says the same in other words. It is not the
  quotation's source.

## Correction, 2026-11-06 (added by runner session 9; the text above is unchanged)

The addendum's F2 bullet above ("Two of the Reviewer's six mutants (m1 to m6) get through") is
**wrong**. An independent review of session 8's records found it
(`research/review/c05/records-s08/REVIEW.md`, its F1, high):
- **Four of the six get through `research.pool check`:** m1 (deletes an earlier `next` item), m2
  (edits one), m5 (deletes this record's note) and m6 (rewrites the note in place: its NOT APPROVED
  becomes APPROVED; `research/review/c05/integrity/pool_mutants.py` line 59). Each prints `ok: 8 candidates, 0 problems` with exit 0. Only m3 and m4
  are caught (`research/review/c05/integrity/REVIEW.md` I1c; `integrity/pool_controls.out`).
- **The same four get through the 107 tests.** The integrity Reviewer ran the tests with m5 and m2
  only. The records-s08 Reviewer ran them with all six, in a clone at `ec49e32`: m1, m2, m5 and m6
  each give "Ran 107 tests ... OK"; m3 and m4 give `FAILED (failures=1)`
  (`research/review/c05/records-s08/mutant_tests_all.out`).
- The conclusion stands, more strongly: nothing repeatable protects this record's note, not even
  against an in-place change of its NOT APPROVED. Only `pool_append_only.py`, run by hand against
  the right "before" file, catches all six. The cure is still governance F5 (an append-only check
  of the pool inside the pinned gates), PENDING the founder.

## Note, 2026-11-06 (added by runner session 10; the text above is unchanged)

The correction's words "run by hand against the right "before" file" (line 125) do not say which
file that is. An independent review of session 9's records found the gap
(`research/review/c05/records-s09/REVIEW.md`, its F1, low):
- **Before file `pool.json` at `1087174` or later** (one that already holds this record's note):
  `pool_append_only.py` catches all six mutants (`APPEND_ONLY no` for each against `1087174` in
  `integrity/pool_controls.out`; `append_only_vs_ba8c39c_exit=1` for each in the records-s09 rerun).
- **Before file `pool.json` at `13062db`** (the "Before" of this record's verification table above):
  m5 and m6, the two mutants that delete or rewrite the note, print `APPEND_ONLY yes` with exit 0
  (`research/review/c05/integrity/pool_controls.out`, the m5 and m6 runs against `13062db`; the
  records-s09 Reviewer's rerun at `ba8c39c`, `research/review/c05/records-s09/scratch/b6_mutants.out`:
  `append_only_vs_13062db_exit=0` for both).
- So the hand check protects the note only when it is run against a file that already holds it. The
  conclusion above is unchanged: the cure is governance F5, PENDING the founder.
