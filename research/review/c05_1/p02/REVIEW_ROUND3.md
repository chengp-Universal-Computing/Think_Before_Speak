## Round-3 re-check — topic p02, commit 99f5ae1

### Verdict

**FAIL, on one narrow regression; everything else holds.** All six round-2 findings are answered: F-B1, F-B2, F-B3, F-B4 and F-B6 are fixed, and F-B5 remains a documented test-mode residual. All six mutants are now killed by their intended tests. The 46-run matrix and the atomicity probe show no regression. But the new missing-path report that `stage` gained in edc3d38 (part of the F-B1 answer) passes agent-chosen names to `git ls-files` as pathspecs. An agent can commit a file named `:(foo)` in one session and delete it in the next. Git then refuses the pathspec, `stage` raises, and the run stops with `stopped_error`. That breaks the P02 failure-behaviour property: the runner should never raise, and the run should continue to a normal checkpoint. It fails closed (no leak, nothing written outside the repo), and the fix is small.

### Provenance

- `git clone -q --no-hardlinks /Users/user/Think_Before_Speak "$TMPDIR/c051rev-p02-r3/clone"; git -C clone checkout -q 99f5ae12c3abbbac98af34a52f05cb5354f14219`.
- `rev-parse HEAD` = `99f5ae12c3abbbac98af34a52f05cb5354f14219`. `REVIEW_ROUND2.md` is present.
- I read `git diff 3cdbf34 99f5ae1` for `orchestrator/gitops.py`, `orchestrator/runner.py`, `gates/isolation.py` and the frozen-gating tests.
- Temporary repositories only, with a fake secret. Nothing was written to the real repository, and no runner or `claude` was started.

### Checks

| Id | Checked | Observed | Outcome |
|---|---|---|---|
| F-B1 | Unusual names (`changed_files` now parses `status -z`) | All 8 names are committed with exact content: space, non-ASCII, tab, newline, quote, backslash, " -greater-than " and emoji. The tree is clean afterwards and there are no errors. Mutant reverting to the line parser is killed by `test_files_with_unusual_names_are_committed`. (probeB's original odd-name check reads `ls-tree` without `-z`, so it now gives a false "not in commit"; I re-checked with `-z` and `cat-file`. In round 2, `git status` still listed these files as untracked, so that finding was not affected.) | FIXED (but see N1) |
| F-B2 | The gates read the export even when the tree changes first | `B_gate_live_tree` killed by `test_the_gates_read_the_export_even_when_the_tree_changes_first` | FIXED |
| F-B3 | Candidate holds no ledger rows | `B_candidate_drop_reset` killed by `test_a_candidate_branch_holds_no_ledger_rows` | FIXED |
| F-B4 | Swap after the lstat | `B_stage_drop_nofollow` and `B_stage_drop_isreg2` both killed by `test_a_swap_after_the_lstat_is_still_refused` | FIXED |
| F-B5 | Export in shared temp in test mode | Not changed in code. Documented as residual 7 in `reports/C05_1_REMEDIATION.md` §6. Real runs (`config.cycle05.json`) use the trusted directory. | NOT FIXED, documented residual (accepted) |
| F-B6 | Stale exports and sandbox copies | `_clear_stale` sweeps `export-*` and `tbs-*` only inside the trusted directory, and skips symlinks. Mutant dropping the sweep is killed by `test_stale_exports_from_a_crash_are_removed`. The gc note is documented as residual 6. | FIXED |
| T | Topic modules on 99f5ae1 | `test_c05_1_agent_files` plus `test_c05_1_frozen_gating`: `Ran 54 tests, OK` | PASS |
| A | Atomicity probe | Gated `call 1` equals committed `call 1`. A hard link planted during gating is not committed, and no secret is on the remote. | PASS |
| M | 46-run matrix (regression) | All `completed`; no raise, `runner_error`, `stopped_error` or block. Every dangerous kind is refused. The only BAD flags are the two `report` rows that round 1 proved are harness artifacts (no secret on the remote or in objects). | PASS |

### Findings

**N1 (Medium; regression from edc3d38): an agent-chosen file name stops the run.**
- Cause: `Git.stage` (`orchestrator/gitops.py`, the `if missing:` block) runs `git ls-files -z -- *missing`. Git interprets those names as pathspecs, magic included.
- Reproduction (`probes/magic_delete.py`):
  - Session 1 creates `:(foo)`, which is committed. Session 2 deletes it.
  - The runner records `GitError: git ls-files -z -- :(foo) failed: fatal: Invalid pathspec magic 'foo'` three times (`_one_session`, then `_recover_inflight` twice) and returns `stopped_error`.
  - The deletion is never committed.
  - Plain git gives the same result: `git ls-files -z -- ':(foo)'` exits 128.
- Same call site, low likelihood: every missing path goes on one command line. A session deleting 30,000 tracked files (about 2.7 MB of paths) makes `stage` raise `OSError: [Errno 7] Argument list too long` (reproduced at unit level). The real repository has 1,682 tracked files (about 80 KB of paths, against an ARG_MAX of 1 MiB), so an agent would first have to commit far more files.
- Fix: test index membership without pathspecs, for example one `git ls-files -z` (no pathspec, read from stdout) compared in Python, or `--literal-pathspecs` with batching. Catch errors so a step that only reports can never raise.
- A test should delete a committed `:(foo)` and assert that the run continues.

### Commands run, with exit codes

- Clone, checkout and rev-parse at 99f5ae1; diffs; read of `C05_1_REMEDIATION.md` — 0
- Topic modules on 99f5ae1 — 0 (`Ran 54 tests, OK`)
- `git ls-files -z -- ':(foo)'` in a scratch repo — 128 (the reproduction)
- `probes/magic_delete.py` (runner, two sessions) — 0 (printed `stopped_error`)
- Mass-deletion unit probe — 0 (printed `OSError`, Errno 7)
- `scripts/mutate3.py` (`B_gate_live_tree`, `B_candidate_drop_reset`, `B_stage_drop_nofollow`, `B_stage_drop_isreg2`, plus two for the F-B1 and F-B6 fixes) — 0 (all 6 killed)
- probeB atomicity and odd-name probes, and the corrected `-z` odd-name check — 0
- 46-run matrix — 0
