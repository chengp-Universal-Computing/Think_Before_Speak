# Review brief: runner patch proposal P01 (topic `p01`)

**Status: FINAL for the launch by runner session 8** (drafted by runner session 7, 2026-11-06).
Commit under review: `1087174e75b08dc759ee4a251197a4d83638cd46`. The message that starts you gives
the clean copy's path and your deadline. This brief was hashed before you started.

Read `research/review/c05/BRIEF_COMMON_REVIEW_PHASE.md` first; it is binding. Acceptance gates G03
and G04 (taskbook `docs/directives/v3.1-cycle05.md` §4). The runner's code is write-protected for
this run: P01 is a proposal for the founder, PENDING, and nothing may apply it to the real tree.

## Under review (at the commit named in your first message)

- `research/proposals/runner_patches/P01-failed-session-title/`: its `README.md`, `runner.patch`,
  `make_patch.py`, `test_runner_titles.py`, `before_patch.out`, `after_patch.out` and
  `after_patch_clone.out`.
- The index `research/proposals/runner_patches/README.md`, its P01 row.
- `orchestrator/runner.py` at the commit, the file the patch changes. Read it; do not edit it.

**A git exception for this topic.** You may apply the patch inside a clone in your scratch
directory (`git clone -q /Users/user/Think_Before_Speak DIR`, then `git apply` there). Make no git
write anywhere else.

## Checks

- **P1 The defect.** Show from the code, and from the runner's own records
  (`orchestrator/state/runner/runner.log`, `orchestrator/state/runner/sessions/`), that a failed
  session's commit is titled "verified progress". The live commits `da8aa56` and `bf3ad7f` are the
  cases on record.
- **P2 The patch applies.** Does it apply cleanly to the commit's `orchestrator/runner.py` in your
  scratch clone? Does `make_patch.py` reproduce `runner.patch`?
- **P3 Its test.** Does `test_runner_titles.py` fail without the patch and pass with it, in your
  scratch copy? Is the test kept out of the real tree's `tests/`, as its README says?
- **P4 Side effects.** Does the patch change only the commit-title logic? Do the runner's own tests
  (`tests/test_runner_v2.py`, `tests/test_runner.py`, `tests/test_agent.py`) still pass on the
  patched scratch copy?
- **P5 The README's claims.** Do they match the three `.out` files and your own runs?
- **P6 Scope.** The runner Reviewer's finding F3 says a failed session is gated, committed and counted
  as committed (`research/review/c05/runner/REVIEW.md`). How much of F3 does P01 address, and is what
  it leaves open recorded for the founder?
