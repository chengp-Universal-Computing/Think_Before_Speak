## Round-5 re-check — topic p02, commit bcc9c01

### Verdict

**PASS.** N2 is fixed, and so is the C6 guard. Two changes do it:
- `_collect` replaces every control character in the title's first line with a space, collapses whitespace, and falls back to the default title when nothing is left.
- The missing-path report also catches `subprocess.SubprocessError`.

No title I could construct stops the run, on either the session path or the candidate path. Both mutants are killed by their tests.

Across rounds 1 to 5, every finding is fixed or recorded as a documented residual. The residuals are the test-mode export in the shared temporary directory (F-B5) and the unreferenced frozen tree under `git gc` (in real runs, `file_size` bounds large files). In summary, for P02 with the frozen gating:
- Agent-writable files are refused safely.
- Hard links are never committed.
- What is gated is exactly what is committed.
- Unusual names are committed.
- No agent-chosen name or title reaches git in a form that can stop the run.

### Provenance

- `git clone -q --no-hardlinks /Users/user/Think_Before_Speak "$TMPDIR/c051rev-p02-r5/clone"`
- `git -C clone checkout -q bcc9c01ce818deb3b5a0d497f71da76617a4d008`
- `rev-parse HEAD` matches. The diff `354e111..bcc9c01` under `orchestrator/` is exactly the two described changes.
- Temporary repositories only. No `pin` was run, and neither were the runner or `claude`.

### Checks

| Id | Checked | Observed | Outcome |
|---|---|---|---|
| T | Topic modules on bcc9c01 | `frozen_gating` plus `agent_files`: `Ran 57, OK`. `failed_sessions`: `Ran 10, OK` | PASS |
| P | `title_args.py`: NUL, DEL, ESC, CR alone, an all-control line, C1 U+0090, NEL U+0085, U+2028, 500 characters, leading dashes, leading `#`, and NUL on the failed-gates candidate path | Every run returns `paused` (the iteration cap), with 0 `runner_error` and no `stopped_error`. Subjects: NUL gives "fix the parser now". DEL and ESC become spaces. CR, NEL and U+2028 end the line. An all-control line gives the default title. Long titles are capped at 100. `--amend` and `#not a comment` are kept literally. U+0090 is kept, which is harmless in argv. | PASS |
| M1 | Mutant: sanitising removed | KILLED by `test_a_title_with_control_characters_does_not_stop_the_run` | PASS |
| M2 | Mutant: guard narrowed to `(GitError, OSError)` | KILLED by `test_a_failing_index_listing_does_not_raise_from_the_report` | PASS |

### Commands run, with exit codes

- clone, checkout, rev-parse, diff: 0
- topic modules: 0
- `title_args.py` cases: 0
- `scripts/mutate5.py`: 0 (both mutants killed)
