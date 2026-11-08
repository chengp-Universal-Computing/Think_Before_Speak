## Round-4 re-check — topic p02, commit 354e111

### Verdict

**FAIL, narrowly, on one pre-existing defect that earlier rounds missed. N1 itself is FIXED.**

- The missing-path report in `stage` now reads `git ls-files -z` once, with no pathspec, and compares the names in Python.
  - `:(foo)` committed and then deleted no longer stops the run.
  - Deleting 30,000 tracked files stages cleanly.
  - The mutant that restores the pathspec call is killed.
- `gates check` now parses NUL-separated status. The mutant that restores the line parser is killed.
- The pin guard is unchanged (checked by reading only).

The search for other agent-chosen arguments found exactly one: the agent's commit title from `commit_message.txt`, which the runner passes to `git commit -m`.

- A NUL byte in that file survives sanitising.
- Python refuses the argument (`ValueError: embedded null byte`) before git runs.
- The title is saved and reused on recovery, so the run stops with `stopped_error` after one ordinary agent session. The session's work is never committed.

This fails closed (no leak, nothing written outside the repository). It is present since round 1 (7f431a2), but it breaks the P02 failure-behaviour property ("never raises; the run continues to a normal checkpoint"). The fix is one line, and with it and a test I would expect PASS.

### Provenance

- `git clone -q --no-hardlinks /Users/user/Think_Before_Speak "$TMPDIR/c051rev-p02-r4/clone"`, then `git -C clone checkout -q 354e1110fdaad0e86b8a0d7fc3f25eadb30273df`. `rev-parse HEAD` matches, and `REVIEW_ROUND3.md` is present.
- I read `git diff 99f5ae1 354e111` for `orchestrator/gitops.py` and `gates/__main__.py`, and the three new tests.
- I worked in temporary repositories only, with a fake secret.
- I did not run `python -m gates pin` anywhere; none of the tests I ran invokes `pin`.

### Checks

| Id | Checked | Observed | Outcome |
|---|---|---|---|
| C1 | `probes/magic_delete.py`: `:(foo)` committed in session 1, deleted in session 2 | Returns `paused` (the normal iteration cap). No `runner_error`, no `stopped_error`. All 3 sessions committed, and `:(foo)` is gone from HEAD. | PASS (N1 fixed) |
| C2 | Mass deletion of 30,000 tracked files (unit) | `stage` OK, 0 problems, all deletions staged, 0.8 s | PASS |
| C3 | Mutant M1: `stage` pathspec call restored | KILLED by `test_deleting_a_file_named_like_pathspec_magic_does_not_stop_the_run` and `test_reporting_missing_paths_never_raises` | PASS |
| C4 | Mutant M2: `gates check` line parser restored | KILLED by `GatesCheckCli.test_a_secret_in_a_file_with_a_non_ascii_name_is_found`. The test's `mini_repo` copies `gates/` from the tree under test, so the mutant is what runs. | PASS |
| C5 | Pin guard (read only) | `pin` still refuses with exit 3 when `TBS_RUNNER_CHILD` is set. Only `import os` moved to module level, which resolves the same name. A function-local import would have made `os` unbound in `check`'s new `os.fsdecode`. | PASS |
| C6 | Mutant M3: keep the no-pathspec call, drop the `try/except` | SURVIVED. No test makes `git ls-files` itself fail. `subprocess.TimeoutExpired` (the 120 s default of `_git_bytes`) is also not in the caught tuple. | low note |
| C7 | Every git call in `orchestrator/` and `gates/` with a non-constant argument | All are runner-chosen (config branch and remote, runner-built candidate and tag names, shas, constant paths) or carry agent bytes on stdin (`hash-object`, `update-index -z`). `isolation.py`'s `ls-files` takes no agent paths. The exception is the agent title in `commit -m` (session and candidate commits). | see N2 |

### Findings

**N2 (Medium; pre-existing since 7f431a2; not a regression): a NUL byte in `commit_message.txt` stops the run.**

- **Cause.** `orchestrator/runner.py` (in `_collect`, around line 939) builds the title with `re.sub(r"\s+", " ", lines[0]).strip()[:100]`. None of these steps removes `\x00`. The title then reaches `Git.commit_tree_as_head`, which runs `git commit -q -m message`, and the candidate path's `commit -m` the same way.
- **Reproduction** (`probes/title_args.py`, file content `fix the parser \x00 now`):
  - The runner records `ValueError: embedded null byte` three times (`_one_session`, then `_recover_inflight` twice) and returns `stopped_error`.
  - The session's work is not committed; only the runner-records commit is made at the stop.
  - The same probe on 7f431a2 gives the same result.
  - A title starting with dashes (`--amend`) is safe: it becomes the literal commit subject.
- **Fix.** Replace control characters before collapsing whitespace, for example `re.sub(r"[\x00-\x1f\x7f]", " ", lines[0])`. Alternatively, refuse such a title with an `agent_file_refused` event and use the default title. Add a test that a NUL in `commit_message.txt` leaves the run going.

**Low (C6).** The "reporting never raises" guard is defensive and untested, and it does not catch `subprocess.TimeoutExpired`. Consider catching `subprocess.SubprocessError` as well.

### Commands run, with exit codes

- Clone, checkout and rev-parse at 354e111; diffs; reading the tests and `gates/__main__.py` — 0
- `probes/magic_delete.py` — 0 (`paused`, no errors)
- Mass-deletion unit probe — 0 (`stage` OK)
- `scripts/mutate4.py` (M1, M2, M3) — 0 (M1 and M2 killed, M3 survived)
- grep of git invocations — 0
- `probes/title_args.py` on 354e111 — 0 (NUL gives `stopped_error`; dashes are fine)
- The same NUL scenario on 7f431a2 — 0 (`stopped_error`: pre-existing)
