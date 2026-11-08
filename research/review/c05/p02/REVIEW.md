# Review of runner patch proposal P02 (topic `p02`)

## 1. Verdict

**FAIL.** The symbolic-link and FIFO defect is real. I reproduced it exactly, and the patch closes those cases. But the patched runner still stops or crashes when an agent makes any of the five paths a **directory**, so the README's "any refusal is None plus an `agent_file_refused` event" is false (F3, high). **Hard links** still leak the secret (F4). Three of the six named protections can each be removed without any proposed test failing (F2).

## 2. Provenance

- **Brief hashes.** `shasum -a 256` at 14:38:52Z matched all three given values:
  - common brief `b8b31209…1c57`
  - topic brief `29294457…473c`
  - `p02.diff` `c7c3b314…faf04`
- **Commits.**
  - `git rev-parse HEAD` gives `ba8c39c60256d14316cce17b75717a7a9c62b83b`.
  - `ba8c39c:orchestrator/runner.py` and `6103048:orchestrator/runner.py` are both blob `f64f603b7d6f82ae049d97450083b445a5c0fe18`. `git hash-object` of the tree's `runner.py` gives the same blob.
  - `p02.diff` holds 11 `diff --git` entries, all under `research/proposals/runner_patches/P02-agent-file-links/`.
- **What is under review.** All 11 files in my tree are sha256-identical to the untracked folder in the real working tree.
- **Copies.** I made `cp -R` copies `scratch/base` and `scratch/patched`. `make_patch.py` was run on `patched` only.
- **Nothing applied.** `git diff --stat HEAD -- orchestrator/ tests/` does not list `runner.py`, and `tests/test_runner_agent_files.py` does not exist in the repository.
- **Reading rule.** After my checks I listed `research/experiments/C05/session10/` and grepped it for the test file's hash, to check a citation (F1). I read no `research/review/c05/session0*` folder and no handoff.

## 3. Checks

| Id | What | Command / file | Observed | Outcome |
|---|---|---|---|---|
| Q1 | Reproduce on unpatched, and is it the live runner | `repro.py` and the proposed test in `base/`; blobs as in §2 | `repro_base.out` is byte-identical to the recorded one (`cmp`); A–D2 and F leak, write or block, E does not. Test: `Ran 11 tests in 59.607s`, `FAILED (failures=7)`, the same 7 tests as `test_base.out`. Runner blob `f64f603b` at both commits. | PASS |
| Q2 | Can a sandboxed session prepare these paths | `orchestrator/sandbox.py` (see below); `runner.py:665-667` (`--settings` from `sandbox.write_settings`); `config.cycle05.json` (`agent_sandbox: true`, `report_file` `reports/CYCLE_{label:02d}_STABILIZATION.md`) | `orchestrator/state/*` (apart from `runner/`) and `reports/` are not denied. All README line citations hold. Inside my own Claude Code sandbox, under `$TMPDIR`, symlinks, FIFOs, directories and hard links could all be created. Wording slip: F6. | PASS |
| Q3 | Severity and completeness | code reading; `probes.py` | "High" is right: it defeats the secret-read denial that the taskbook requires (`v3.1-cycle05.md:427-431`, "Prohibit: … Secret extraction") and writes through the sandbox's write protection. Missing: directories crash the runner (F3), hard links (F4), unbounded report read (F5). No other agent-writable read found in the other `orchestrator/*.py` modules (grep). | FAIL |
| Q4 | The patch | `make_patch.py` on a clean copy; `cmp`; proposed test; module tests; 9 mutants | Rebuild byte-identical to `runner.patch` (sha `7fb1b9b1…e71e`, 145 lines). Patched repro byte-identical to the recorded one. Proposed test `Ran 11 tests in 24.457s`, `OK`. Modules, patched and unpatched: `Ran 91 tests`, `FAILED (errors=1)`, the same `dde1634` test. But directories still crash (F3), hard links still leak (F4), and 3 of 6 protections are untested (F2). | FAIL |
| Q5 | The README | README against the outputs and code | Marked PROPOSED and PENDING, nothing applied. Hashes match for `repro.py`, `make_patch.py`, `runner.patch`, patched `runner.py` (`84a79671…a24f`) and unpatched `runner.py` (`9bf68ef5…3c9c`). The test file's hash does not (F1). The §3 refusal claim is false (F3). §5's limitations leave out F3, F4, F5 and F2. | FAIL |

Q2's `sandbox.py` citations: `PROTECTED_WRITE` at lines 39-50, `SECRET_READ_PATHS` at 54-58, `protected_write_paths` at 66-69.

## 4. Findings

**F1 (Low): README §4 gives the wrong hash for the test file.**
- The README gives `test_runner_agent_files.py` as `94338509…9c03`. The file's actual sha256 is `9433850d9852e8a25544a8bc47e12906f0f38a18c099e6ccf4412cfdb0839fd8`.
- Neither value appears in `research/experiments/C05/session10/`.
- Impact is small: the line numbers in `test_base.out` match the current file, and my reruns of it reproduce both recorded outcomes.
- Reproduce: `shasum -a 256 test_runner_agent_files.py`.
- Fix: record the right hash.

**F2 (Medium): the proposed test does not guard three of the six named protections.**
- Scratch: `mutants.py`, `mutants_all.out`, `mut_M*.out`. Each mutant removes one protection from a copy of the patched runner, then runs the proposed test.
- Survived (all 11 tests pass):
  - M1: the link walk inside `_agent_text`
  - M2: `O_NOFOLLOW`
  - M4: `S_ISREG`
  - M7: the read bound (not one of the six; included to see whether any test covers it)
- Killed:
  - M1b: the link walk everywhere (1 failure, the folder test)
  - M2b: the read-side link walk together with `O_NOFOLLOW` (3 failures)
  - M3: `O_NONBLOCK` (FIFO test)
  - M5: the atomic replace (2 failures)
  - M6: the folder check (1 failure)
- `S_ISREG` survives because an `O_NONBLOCK` FIFO with no writer reads as empty. No test has a linked folder on a read path, or a final-component link with the walk bypassed.
- Fix: add unit tests on `Runner._agent_text`:
  1. a linked intermediate folder;
  2. a final-component link with `_agent_path_problem` patched to return None, to test `O_NOFOLLOW` alone;
  3. a FIFO whose writer end the test holds open;
  4. a directory (after F3's fix);
  5. a file larger than the limit.

**F3 (High): directories still stop or crash the patched runner, and the README's refusal claim is false.**
- Cause: in `_agent_text` (patched `runner.py:1034`), `os.fdopen(fd, "rb")` (line 1047) sits in the `else:` branch, outside the `try`. For a directory fd it raises `IsADirectoryError` before `S_ISREG` runs, and the fd leaks. I checked this directly: `os.fdopen(dirfd)` raises `IsADirectoryError` and the fd stays open.
- Patched runner, one directory per run (`probe_events_patched.out`):
  - `commit_message.txt`: `_recover_inflight: IsADirectoryError` three times, then `stopped_error`; the cycle is not checkpointed.
  - report path: `checkpoint_cycle: IsADirectoryError` three times, then `stopped_error`; no checkpoint commit.
  - `handoff.md` or `handoff.json`: `usage_unknown`; no further sessions.
  - `REQUEST_FINISH`: `run()` itself raised `IsADirectoryError`.
- The unpatched runner fails the same way (`probe_events_base.out`, `probes_base.out`), so this is not a regression. But README §3 ("any refusal is None plus an `agent_file_refused` event") and the docstring ("nothing but a regular file is read") are false.
- Scenario F's harm (no dispatch, cycle never closed, nothing pushed) stays reachable with a single `mkdir`, which the sandbox allows there.
- `os.replace(tmp, dir)` also raises `IsADirectoryError` (checked), so the report write needs its own handling.
- Fix (propose only):
  - call `os.fstat(fd)` on the raw fd and decide before calling `fdopen`; close the fd on refusal (`try/finally`);
  - catch `OSError` while reading;
  - in `write_cycle_report`, refuse with an event when the path is a directory that is not a link;
  - wrap `os.replace` so that a failure removes the temporary file and records an event.

**F4 (Medium; reach UNKNOWN): hard links are not handled.**
- `S_ISREG` accepts a hard link, and neither `O_NOFOLLOW` nor the link walk applies to one.
- I hard-linked a fake secret, kept outside the repository but on the same file system, to each path. The patched runner still leaked it everywhere (`probes_patched.out`):
  - `hardlink_commit_message`: `secret_in_pushed_commit_titles: true`
  - `hardlink_handoff_md`: secret in the prompts of sessions 2 and 3
  - `hardlink_report`: `secret_in_pushed_report: true`
- The atomic replace does stop the report write from going through the link (`outside_file_changed: false`; it is `true` unpatched).
- `/Users/user` and the repository are on the same device (`stat` gives 16777224 for both), so the file system itself would allow such links.
- Whether the agent's Seatbelt profile permits `link(2)` to a path under `denyRead` is UNKNOWN. I did not try it, by rule, and `sandbox.py` only passes `denyRead` on to Claude Code. If it does, this is F3-level severity by another route, and wider than P02: `git add -A` would commit a hard-linked file's content anywhere in the tree.
- §5 does not mention hard links.
- Fix:
  - refuse `st_nlink != 1` in `_agent_text`;
  - have the founder confirm the sandbox's `link(2)` behaviour in a disposable test;
  - consider a check before commit that refuses agent files with `st_nlink > 1`.

**F5 (Low): the report is still read without a bound.**
- `_agent_text(path, None)` reads the whole report, though README §2 names "size" as part of the root cause.
- By inference (not run), a large or sparse report file would be read whole into memory.
- Fix: set a bound and refuse past it with an event, or list this in §5.

**F6 (Low): one README citation is imprecise.**
- README §1 attributes protection of "the runner's code" to `PROTECTED_WRITE`, lines 39-50. The code files are protected by `protected_write_paths` (`sandbox.py:66-69`).
- Fix: cite those lines.

**Note (not a defect).** The patch also stops the runner failing on a non-UTF-8 `handoff.md` or `commit_message.txt`. In my probes the unpatched runner gave `usage_unknown` and `stopped_error`; the patched runner gave `completed` for both. The README does not claim this.

## 5. Commands run, with exit codes

Unless named otherwise, scripts and outputs are in `/tmp/claude-501/s10rev-p02/scratch/`.

| Command | Exit |
|---|---|
| `date -u` and the three `shasum` checks | 0 |
| `git rev-parse` and `git hash-object` (§2); `du`; grep of the diff | 0 |
| `cp -R`; `make_patch.py patched` (output in `make_patch_rebuild.out`); `cmp` (identical); `shasum` | 0 |
| A block of three `cat`s that included `echo ===` (zsh reports `== not found`); rerun with `echo '---'` | 1, rerun 0 |
| `repro.py`, base | 0 |
| proposed test, base | 1 (7 failures) |
| `repro.py`, patched | 0 |
| proposed test, patched | 0 |
| module tests, patched (`modules_patched.out`) | 1 (1 error) |
| module tests, base (`modules_base.out`) | 1 (1 error) |
| `cmp` of both repro outputs with the recorded ones | 0 |
| `mutants.py` × 9: M1, M2, M4, M7 | 0 |
| `mutants.py` × 9: M1b, M2b, M3, M5, M6 | 1 |
| `probes.py`, base and patched | 0 each |
| `probe_events.py`, first run (it inherited `TBS_RUNNER_CHILD`, so every run gave `RunnerError`); rerun with the variable removed, patched then base | 0 each |
| Python check of `os.replace`, `fdopen` and `unlink` on a directory; `stat` of device ids | 0 |
| `git diff --stat`; `ls` (file absent, as expected); hash comparison with the working tree; grep of `session10/` | 0 |

## 6. Finished

`date -u`: Fri Nov 6 14:48:50 UTC 2026.
