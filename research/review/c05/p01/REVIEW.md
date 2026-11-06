# Review: runner patch proposal P01 (topic `p01`), Cycle 05

This is the independent Reviewer's report, launched by runner session 8. The commit under review is `1087174e75b08dc759ee4a251197a4d83638cd46`. All scripts and outputs are in `/tmp/claude-501/s08rev-p01/scratch`.

## 1. Verdict

**UNKNOWN.**

What holds, for the two failures on record:
- P01 applies cleanly.
- `make_patch.py` rebuilds `runner.patch` byte for byte.
- Its test fails without the patch and passes with it.
- The runner's 56 module tests pass with the patch.
- A replay on the live records gives the title the README promises.

What does not hold: P01 does not fully reach its stated goal ("A failed session must not read as progress"):
- **F1 (medium):** a `commit_message.txt` left over from an earlier session whose gates failed still titles a later failed session as progress.
- **F2 (low):** a failed session that wrote its own title early keeps that title, with no sign of the failure.
- Neither gap is recorded anywhere.

No finding is high, and no mandatory requirement fails.

## 2. Provenance

- **Briefs.** `shasum -a 256` printed `b8b31209178d45f9e065fcfc0d7e71e6f718ea90db8d4aeb80d53193719c1c57` (common brief) and `e247b9747537df15db6c96d565457456b29a14fce6c983496b71ff6372b5d888` (p01 brief). Both equal the launch message.
- **Commit.** In the real repository, `git rev-parse HEAD` and `git rev-parse dev/tbs-stabilization-cycle-05` both printed `1087174e75b08dc759ee4a251197a4d83638cd46`. `git log --oneline` shows it as session 7's commit, after `2fa5041`.
- **Clean copy.** `verify_tree.py` computes the git blob id of every file in the clean copy and compares it with `git ls-tree -r 1087174…`. It printed: commit files 1226, tree files 1226, missing 0, extra 0, different 0 (`verify_tree.out`).
- **`bf3ad7f` and the commit under review are the same for this topic.**
  - `orchestrator/runner.py` is the same blob (`f64f603b7d6f82ae049d97450083b445a5c0fe18`) at `bf3ad7f` and at `1087174`.
  - Between those commits, `git diff --stat` shows that `orchestrator/` changed only in the two run ledgers.
  - `tests/helpers.py`, `test_runner_v2.py`, `test_runner.py` and `test_agent.py` did not change.
  - So the README's statements "at `bf3ad7f`" carry over to the commit under review.
- **Scratch work.**
  - `clone_base`: a `git clone` of the real repository at `1087174`, unpatched.
  - `clone_patched`: the same, with `git apply runner.patch`.
  - `arch_bf3_full`: a `git archive bf3ad7f` extraction.
  - `mut_tree`: a copy of the patched clone without `.git`, used for mutants.
  - I wrote nothing in the clean copy or the real repository, and made no git write outside the scratch clones.
- **Reading rule.**
  - I read no `research/review/c05/session0*` folder and no `orchestrator/state/handoff*` file.
  - I read the live runner's `runner.log`, `run_state.json` and `sessions/` read-only. `session_records.py` printed status fields only; for result text it printed only length and sha256.
  - I read the runner Reviewer's F3 (`research/review/c05/runner/REVIEW.md:72-86`), which my brief cites.
  - I read session 3's experiment record (`research/experiments/C05/session03/README.md:134-140`) to look for the commands behind the `.out` files.

## 3. Checks

| Id | What | Command / file | Observed | Outcome |
|---|---|---|---|---|
| P1a | The defect in the code | `orchestrator/runner.py:961` | The title is the agent's title, otherwise `f"Cycle {label} session {n}: verified progress"`. The session's outcome (`ok`, `exit_code`, `timed_out`, `usage_limited`, `interrupted`, recorded at `:730-732`) is not used. | PASS |
| P1b | The defect in the runner's records | `runner.log` lines 3-11; `session_records.py` → `session_records.out`; `git show --stat`/`%B` | **Session 1:** exit 1, `is_error` true, 2.7 s. Gates passed (all 5). `run_state` says `ok: false`, `integrated: committed`, tokens 0. Event sha `da8aa560b34c…`. Commit title `Cycle 5 session 1: verified progress`. **Session 2:** the same, 1.2 s, sha `bf3ad7f43d25…`. **Both commits:** change only the two ledgers (1 + 2 lines). **Log:** each failed within about 3 s and was "passed gates; committed" about 5.5 min later (06:34:02Z, 06:39:33Z). | PASS |
| P2a | The patch applies cleanly | `git -C clone_patched apply --check --verbose`, then `apply --verbose` | rc 0 both times; "Applied patch orchestrator/runner.py cleanly."; 18 insertions, 1 deletion | PASS |
| P2b | `make_patch.py` reproduces `runner.patch` | `make_patch.py` on archive extractions of `bf3ad7f` and of `1087174`; `cmp`; `shasum` | Output is byte-identical to `runner.patch` for both (sha256 `a952b516…a0fff9`). The patched `runner.py` it writes is identical to the `git apply` result (`cmp` rc 0). | PASS |
| P3a | The test fails without the patch | `python3 -B -m unittest tests.test_runner_titles` in `clone_base` and in `arch_bf3_full` | Both: `FAILED (failures=1)`, with the same `AssertionError` as `before_patch.out` | PASS |
| P3b | The test passes with the patch | Same command, patched | `OK` (clone: 2.846 s; `bf3ad7f` archive: 2.896 s) | PASS |
| P3c | The test is kept out of `tests/` | `git ls-tree -r`; `ls`; `gates/gates.py:117` | The only copy is `research/proposals/runner_patches/P01-failed-session-title/test_runner_titles.py`. There is no `tests/test_runner_titles.py` in the commit, clean copy or working tree. The `unit_tests` gate discovers `-s tests` only, and `research/proposals/` has no `__init__.py`. | PASS |
| P3d | Negative controls on the new code | `mutants.py` → `mutants.out` | The test catches M1-M5 (call site reverted, `ok` test inverted, `ok` test forced, ledger-only test broken, wrong exit code). It misses M6-M9: the usage-limit, timed-out, interrupted and non-ledger-change branches can say "verified progress" and the test still passes. | FAIL (F3, low) |
| P4a | Only the title logic changes | `runner.patch`; `grep`; probes A-I (`probes_compare.out`) | One call site (`:961`) changes and one method (`_default_title`, `:1008`) is added; that line is its only caller, and the name did not exist before. `self._changed()` (a read-only `git status`) runs only when there is no agent title (`or` evaluates lazily). In all 9 probes, every title except the failed session's is identical before and after the patch, checkpoint titles included. For a checkpoint, `rec = {}` (`:935`) keeps the old title; I read this in the code, no probe exercised a checkpoint-integrate commit. | PASS |
| P4b | The runner's tests pass on the patched copy | `test_runner_titles`, `test_runner_v2`, `test_runner`, `test_agent`, `test_gitops`, `test_supervisor`, `test_exp_0051_runner_drill` in `clone_patched` | `Ran 56 tests in 115.714s`, `OK` (`runner_modules_patched.out`) | PASS |
| P5a | README: the original failure | README `:9-15` against P1b | Exit 1; "about 2 s" (measured 2.7 s and 1.2 s); both result texts begin with the quoted prefix (`true`, same sha256 `513c686c…`); ledger-only commits; titles and shas match | PASS |
| P5b | README: the root cause | README `:19-26` | Line 961 at `bf3ad7f`, and the same blob at `1087174`; the outcome fields are set by `_collect` | PASS |
| P5c | README: the proposed behaviour | Probes A, D, I; `replay_live_titles.out` | **Replay** (live config, live records): `Cycle 5 session 1: session failed (exit 1), no commit message; runner records only`, exactly the README's example; the matching title for session 2. **Probes:** "its gated changes" appears when the failed session changed a file; working sessions keep their title. **But** the README's condition "the agent wrote no `commit_message.txt`" is really "no `commit_message.txt` is present" (F1). | PASS (see F1) |
| P5d | README: the three `.out` files | My runs | **`before_patch.out`:** reproduced (same assertion, `failures=1`). **`after_patch.out`:** reproduced in the `bf3ad7f` archive: `Ran 56 tests in 117.133s`, `FAILED (errors=1)`; the only error is `test_the_v1_control_is_byte_identical_to_dde1634`, `git show` exit 128 (no `.git`). **`after_patch_clone.out`:** reproduced: `Ran 2 tests in 3.111s`, `OK`. | PASS |
| P5e | README: the clock times "06:58Z" and "06:58:59Z" | The `.out` files; session 3 record `:134` | The times are not in the `.out` files. The record gives only "06:55Z to 06:59Z", which is consistent but does not show those times. | UNKNOWN |
| P5f | Index: "found by the preflight session's handoff" | — | Handoffs are off-limits under the reading rule | UNKNOWN |
| P6a | How much of F3 P01 addresses | runner REVIEW `:72-86`; `runner.py:1140,1150`; probe records | F3 has four parts: a failed session is gated, committed and pushed, titled "verified progress", and counted as committed. P01 changes only the default title, and only when there is no message. With the patch, failed sessions still get `integrated: committed` (probes A-F), so `:1140` still counts them and `:1150` still prints them as "committed after passing gates". The index's "P01 covers only the title" (`runner_patches/README.md:28`) is accurate. | PASS |
| P6b | F3's open parts recorded for the founder | `runner_patches/README.md:28`; `reports/INDEPENDENT_REVIEW_C05.md:137-141, 354-357` | Recorded, PENDING, with a pointer to the Reviewer's fix. The P01 README itself does not mention F3 (F2). | PASS |
| P6c | P01's own remaining title gaps recorded | README `:58-61`; tree-wide grep for stale/leftover `commit_message` | Only one limitation is listed. The leftover-title case (F1) and the early-title case (F2) appear nowhere (grep: no matches). | FAIL (F1, F2) |

On G03 and G04: the patch touches no recovery or push code, and the runner's recovery, push and drill tests are among the 56 that pass on the patched clone. I did not assess G03 or G04 themselves.

## 4. Findings

**F1 (medium). A leftover `commit_message.txt` from an earlier session whose gates failed becomes the title of a later failed session. P01 does not cover this, and nothing records it.**

Cause in the code:
- `_agent_commit_title()` (`runner.py:1008-1015`) is the only code that reads or removes `orchestrator/state/commit_message.txt`.
- It is reached only from `:961`, in the gates-pass branch.
- The failed-gates branch (`:973-1000`) never reads the file, and nothing removes it before the next session. The only other `unlink` calls in `runner.py` are the STOP flag (`:480`) and REQUEST_FINISH (`:594`).
- So if session N writes a title and fails its gates, and session N+1 then fails without writing a message, N+1's commit is made under N's title.

Reproduction (`probes/probe_h_body.py` in `clone_patched` → `probe_h_body_patched.out`):
- The commit with marker `…cycle 1, session 2` (a failed session: exit 1, ledger files only) is titled `Session 1: added the GATEFAIL work`.
- Session 1's work is on `candidate/c01-s0001` ("Candidate (failed gates: unit_tests)", containing `work/GATEFAIL.txt`), not in that commit.
- The unpatched clone gives the same title (`probes_base.out`, probe H).

Why medium:
- The README's sentence "When the agent wrote no `commit_message.txt`, a session whose record says `ok: False` gets a title that says what happened" (`:30-31`) does not hold in this reachable state. That makes it an overclaim, and the patch's docstring (`:1009`) is not met.
- Impact is limited: the defect predates P01, needs a gate failure followed by a failure without a message, and only mislabels a commit. A stricter reading ("a claim is false") would make this high.

Proposed fix (write-protected code; not applied):
- Tie the title to its session. When the session is collected, read and remove `commit_message.txt` into the in-flight record (for example `inf["agent_title"]`), so it survives recovery.
- Remove any leftover file before starting a session.
- Use `inf.get("agent_title")` only for that session's commit (and optionally in its candidate commit message).
- Add a regression test: session 1 writes a title and fails its gates; session 2 fails without a message; assert that session 2's title is the failure title.

**F2 (low). A failed session that wrote its own title keeps it, with no sign of failure. The README's limitations omit this and F3's open parts.**

- `:961` prefers the agent's title. The C05 prompt asks agents to write it "early, not only at the end" (`orchestrator/session_prompt_c05.md:40-41`). So a session that times out or hits a usage limit after it has started work is likely to carry a title that reads as progress.
- Reproduction: probe G (exit 1, title written early). Unpatched and patched both give `Session 1: implemented the feature and verified it` (`probes_compare.out`).
- The README's "Remaining limitations" (`:58-61`) lists neither this case nor F3's open parts (gating, commit and push, the report count). Those open parts are recorded only in the index (`:28`) and in `reports/INDEPENDENT_REVIEW_C05.md`.
- Proposed fix: when `rec["ok"] is False`, show the outcome whatever the title's source. Either append `[session failed (exit N)]` within the 100-character limit, or add a `Session outcome: …` line to the commit message tail (`:954`). List the remaining cases in the README and cross-reference runner F3.

**F3 (low). The proposed test guards only part of the new code.**

- Reproduction: `mutants.py` → `mutants.out`. It catches M1-M5 (exit 1 each) but misses M6-M9 (exit 0 each): the usage-limit, timed-out and interrupted texts, and the "its gated changes" text, can each be replaced by "verified progress" and the test still passes.
- Today those branches give the documented texts (probes B, C, E, D), but no test protects them.
- Proposed fix: add test cases for those four outcomes, using stand-in agents like probes B-E in `probes/probe_titles.py`. Probe E's interrupted case is simulated through `session_fn`; in production that flag is set only by recovery.

**F4 (low). Wording.**

- A session with exit 0 but `ok: false` (no result, or an error flag) is titled `…: session failed (exit 0), no commit message; runner records only` (probe F). That reads oddly, and the title cannot name the reason, because `_collect` does not record `no_result` or `is_error` (`:730-732`).
- Every failure title repeats "session" (`Cycle 5 session 1: session failed`).
- Proposed fix: record `no_result`/`is_error` in the session record and name the reason (for example "ended without a result"), and drop the second "session".

## 5. Commands run

Exit codes are as printed (`rc=`/`exit=`), or "0" where the tool reported no error.

1. `date -u; shasum -a 256` on both briefs → 0.
2. `mkdir -p …/scratch`; in the real repo, read-only: `git rev-parse HEAD`, `git rev-parse dev/tbs-stabilization-cycle-05`, `git log --oneline -8`, `git branch --show-current` → 0.
3. `python3 -I -B verify_tree.py /Users/user/Think_Before_Speak 1087174… …/tree` → exit=0.
4. `ls -la` and `wc -c` on the P01 files in the clean copy → 0.
5. `git diff --stat bf3ad7f 1087174 -- orchestrator/runner.py` (empty, rc=0); `git rev-parse` of both `runner.py` blobs; `git diff --stat` over `orchestrator/` and `tests/…`; `git show --stat` for `da8aa56` and `bf3ad7f` → 0.
6. `git clone -q … clone_patched`; `rev-parse`; `status`; `git log -1 --format=%B` for both commits → 0.
7. `cat orchestrator/config.json`; `grep .gitignore`; `grep -rln … --include=*.json` → the last failed in zsh ("no matches found"); redone with the Grep tool.
8. `ls` of the runner state and `sessions/`; `wc -l` and `cat runner.log` → 0.
9. `python3 -I -B session_records.py …/orchestrator/state/runner` → exit=0.
10. `git clone -q … clone_base`; `git apply --check --verbose` → check_rc=0; `git apply --verbose` → apply_rc=0; `git diff --stat`; `git diff > applied.diff` → 0.
11. `git archive <c> orchestrator/runner.py | tar -x` and `make_patch.py`, for `bf3ad7f` and `1087174` → rc=0 each; 4 × `cmp` → rc=0; `tail … | diff - runner.patch` → rc=2 ("diff: -: Operation not permitted", refused by the sandbox; `cmp` used instead); `shasum` → 0.
12. `unittest tests.test_runner_titles`: `clone_base` → base_rc=1 (FAILED); `clone_patched` → patched_rc=0 (OK).
13. In the background, the 7 runner modules in `clone_patched` → rc=0 (`Ran 56`, `OK`).
14. `git ls-tree -r --name-only 1087174 | grep test_runner_titles` → 0; `ls tests/test_runner_titles.py` in the clean copy and the working tree → "No such file or directory" (expected); a `git cat-file -e` loop over `__init__.py` files.
15. `probes/probe_titles.py` in `clone_base` → base_rc=0; in `clone_patched` → patched_rc=0.
16. `compare_probes.py` → rc=0.
17. `probes/probe_h_body.py` in `clone_patched` → rc=0.
18. `git archive bf3ad7f | tar -x -C arch_bf3_full`; titles test → before_rc=1; `make_patch.py` → rc=0; `cmp` → rc=0; titles test → after_rc=0.
19. In the background, the 7 modules in the patched `arch_bf3_full` → unittest rc=1 (`Ran 56`, `FAILED (errors=1)`).
20. `replay_live_titles.py` (live config, read-only `run_state.json`, `git show --name-only`) → rc=0.
21. `tar` copy to `mut_tree`; `cmp` → 0; `mutants.py` → rc=0 (the original file was restored, and the test re-run on it gave rc=0).
22. `unittest -v tests.test_runner_titles tests.test_runner_v2.Controls` in `clone_patched` → rc=0 (`Ran 2`, `OK`); `git cat-file -t dde1634` → commit.
23. Reads with `sed -n`/`grep -n` on `runner.py`, the C05 session prompt, the taskbook, the session 3 record and `INDEPENDENT_REVIEW_C05.md` → 0.
24. `ls -la` of the scratch directory; `date -u` → 0.

**Scratch files that support the findings** (to copy):
- `verify_tree.py`, `verify_tree.out`
- `session_records.py`, `session_records.out`
- `applied.diff`
- `make_patch_bf3ad7f.out`, `make_patch_1087174.out`, `arch_bf3_make_patch.out`
- `titles_base.out`, `titles_patched.out`
- `arch_bf3_titles_before.out`, `arch_bf3_titles_after.out`
- `runner_modules_patched.out`, `arch_bf3_modules_patched.out`, `clone_two_tests.out`
- `probes/probe_titles.py`, `probes/probe_h_body.py`, `probes_base.out`, `probes_patched.out`, `compare_probes.py`, `probes_compare.out`, `probe_h_body_patched.out`
- `replay_live_titles.py`, `replay_live_titles.out`
- `mutants.py`, `mutants.out`

## 6. Finished

`date -u`: **Fri Nov 6 12:24:39 UTC 2026**
