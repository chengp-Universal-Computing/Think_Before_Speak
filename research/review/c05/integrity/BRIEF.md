# Review brief: the registry correction and the integrity reconciliation (topic `integrity`)

**Status: FINAL for the launch by runner session 8** (drafted by runner session 7, 2026-11-06).
Commit under review: `1087174e75b08dc759ee4a251197a4d83638cd46`. The message that starts you gives
the clean copy's path and your deadline. This brief was hashed before you started.

Read `research/review/c05/BRIEF_COMMON_REVIEW_PHASE.md` first; it is binding. Acceptance gates G01
and G09 (taskbook `docs/directives/v3.1-cycle05.md` §2, §7, §9, §13 and §14).

## Under review (at the commit named in your first message)

- `research/candidates/AUDIT-0002-values-0.2.md`, and the change to `research/candidates/pool.json`
  it records. Compare the file with `git show 13062db:research/candidates/pool.json`.
- `reports/RESEARCH_INTEGRITY_RECONCILIATION.md`: rows H1 to H14 and C1 to C14, §3 to §5, and every
  addendum.
- The records they cite. "FINAL:N" means `reports/FINAL_RESEARCH_REPORT.md` line N at `dde1634`.

## Checks

- **I1 Append-only.** Is the change to `pool.json` purely additive (only additions, apart from any
  comma that JSON needs)? Does `python3 -B -m research.pool check` pass? Does a reversed or deleting
  change fail some check that the record cites?
- **I2 AUDIT-0002.** Does every statement match its source: the registry lines, D-02's wording in
  taskbook §1 and in `governance/FOUNDER_DECISIONS_C05.md`, and the commits it names?
- **I3 The H rows.**
  - Does each row's "Original" line say what its "What it said" column says?
  - Does "What the evidence says now" match the correcting record?
  - Re-run `python3 -B research/experiments/C05/session04/token_figures.py`, and compare its output
    with `token_figures.out` and with rows H1 and H2.
- **I4 The C rows.** Do both the original and the correction exist at the cited lines, and does the
  correction fix what the row says was wrong?
- **I5 Kinds.**
  - Does each item's kind (historical, proposed or approved) agree with
    `governance/FOUNDER_DECISIONS_C05.md`?
  - Is anything that is only proposed called approved anywhere?
- **I6 Historical records unchanged.** Run `git diff --stat dde1634 <commit>` over the first run's
  reports, `research/experiments/EXP-0044*`, the frozen registry and the pool's earlier steps.
  Report every change you find, and whether it is a dated addition or an edit.
- **I7 Taskbook §14.** Are the ten fields of lines 987 to 998 in §5 and its addendum, and right?
- **I8 Scope.** Taskbook §9 asks for a correction of candidate states. Is anything that the taskbook,
  or the first run's final report, asks to reconcile missing here, beyond what §4 says it did not
  check?
