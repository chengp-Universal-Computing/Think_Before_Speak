# Review brief: values 0.3 follow-up (topic `values-0.3-followup`)

Read `research/review/c05/BRIEF_COMMON.md` first; it is binding, with one change: the commit under
review here is **`a6f6d64`** (branch `candidate/values-0.3-f1`), not bf3ad7f, so archive that commit
(`git archive a6f6d64 | tar -x -C "$TMPDIR/c05rev-values-0.3-followup/tree"`). The reports are
reviewed at bf3ad7f (read them in the real repository or a second archive). Topic name for paths:
`values-0.3-followup`. Taskbook `docs/directives/v3.1-cycle05.md` §5, decision D-02, acceptance gate
G05. **Final reply due by 07:40Z.**

A pre-launch review of this fix passed with five findings (`research/review/c05/values-0.3/REVIEW.md`).
This follow-up checks how the fix and those findings are carried into the records. It is not a
repeat of that review.

## Under review

- `reports/VALUES_02_SECURITY_REVIEW.md` (at bf3ad7f): every factual claim, and its promotion review proposal.
- The candidate at `a6f6d64`: its EXP-0049 record and tests (find them in the archive), and its
  entries in `research/candidates/pool.json` and `research/frozen.json`.
- The pre-launch review's findings F1 to F5, as input (read it; do not redo its whole method).

## Checks

- **V1 Provenance.** In a local clone: the local `candidate/values-0.3-f1` and its remote-tracking
  ref (no network: read the local refs) point at `a6f6d64`; it is not merged into
  `dev/tbs-stabilization-cycle-05` or `main` (`git merge-base --is-ancestor`); values 0.2's file is unchanged.
- **V2 Findings carried over.** Each of F1 to F5 appears in `reports/VALUES_02_SECURITY_REVIEW.md`
  with the same substance and severity (not softened) and a stated disposition (fixed, open, or a
  founder decision).
- **V3 Taskbook §5.** The original failing input is preserved; the pre-fix reproduction exists; each
  input class §5 lists (newlines, CR, CRLF, embedded separators, unusual Unicode line separators,
  escaped JSON strings, malicious property names, nested structures, empty values, long values,
  round trips) is tested somewhere (name the test); the valid input domain is defined; and
  compression was re-measured after the fix ("Remeasure compression after the fix") with the earlier
  22% measurement left unaltered. Say what you found for each, including any that is missing.
- **V4 Promotion proposal.** It exists, is PENDING, asks for a separate human decision, promotes
  nothing, and says values 0.2 stays not approved for promotion (D-02).
- **V5 Tests.** Run the candidate's new test modules in your archive of `a6f6d64`, and one negative
  control of your own (a mutant of the fix in a separate copy that the tests must catch).
- **V6 Report claims.** Each numeric claim in `reports/VALUES_02_SECURITY_REVIEW.md`: reproduced, not
  reproduced, or wrong.
