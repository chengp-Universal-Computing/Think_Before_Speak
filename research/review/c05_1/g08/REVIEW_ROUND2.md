Independent Reviewer re-check, round 2: Cycle 05.1, topic G08 (trusted evaluation isolation). Commit under review: 3cdbf34f4dab48ce928b96257902cd3ddac5aad5 (dev/tbs-remediation-c05-1). The answer to my round-1 findings is 4071d5a; 000e7a4 changes the gates' inputs. Work dir: $TMPDIR/c051rev-g08-r2/.

== 1. VERDICT: FAIL (narrow: the record is wrong, the code is not) ==
Every code-level G08 repair holds at 3cdbf34, and tests pin it:
- The round-1 forgery fails now. A tests/__init__.py that prints "Ran 99999 tests ... OK" and calls os._exit(0) is refused with "no result line with this run's token (the driver did not finish)".
- Each layer of the trusted gate process (-I, -B, the cache prefix, cwd=snapshot, the stripped environment) is pinned on its own.
- A symlink in place of a pinned file fails integrity.
- 000e7a4's new gate inputs do not weaken the sandbox or the trusted score. Those inputs are an export with a gitdir file, the private root under HOME, and TMPDIR inside the trusted directory. The score still equals the frozen benchmark exactly.

The Developer's framing of unit_tests is honest. I confirmed that patching unittest inside the candidate's own process still passes (ran=99999). No driver can fix that, because the candidate writes both the code and its tests: only tests/test_gates.py is pinned, and the trusted count stops deleted tests but not empty ones. The verdicts that cannot be forged are integrity and the trusted benchmark, and promotion reads only the benchmark (runner.py:1464).

Self-correction: my round-1 fix proposal overstated what a per-run token achieves. The Developer is right that it is not a boundary.

What blocks PASS is the record, not the code:
- The residual limit is stated only in a code comment (gates/gates.py:158-163).
- That comment says the limit is "documented in reports/C05_1_REMEDIATION.md", but that file is not in 3cdbf34. The working repository has an untracked 13-line stub of it that does not mention the limit.
- The gates module docstring (gates/gates.py:15-16) still presents the old "Ran N tests line ... final OK line" rule as the protection.

Committing that paragraph and correcting the two docstrings would make this a PASS. The other open items are low and need not block it.

== 2. PROVENANCE ==
git archive 3cdbf34 | tar -x -C $TMPDIR/c051rev-g08-r2/tree
git clone -q --no-hardlinks /Users/user/Think_Before_Speak $TMPDIR/c051rev-g08-r2/clone, then git -C clone checkout -q 3cdbf34
Checks: rev-parse 3cdbf34 = 3cdbf34f4dab48ce928b96257902cd3ddac5aad5; clone HEAD = the same. The mutants are fresh archives of 3cdbf34, one edit each, applied by an assert-exactly-once script.
Rules: probes ran only in temporary directories, with a fake HOME and fake secrets. Nothing was written to the real repository. I read its untracked reports/C05_1_REMEDIATION.md without modifying it.

== 3. STATUS OF MY ROUND-1 FINDINGS ==
- F-NEW (unit_tests forgeable): FIXED for the reported vector.
  - probe_f4_r2.py on 3cdbf34: A (min_tests 400) and B (min_tests 1674) both give passed=False, ran=None, "no result line with this run's token".
  - Control on 7f431a2: A and B give passed=True, ran=99999.
  - Pinned by test_a_forged_unittest_summary_does_not_pass and test_a_result_line_without_this_run_s_token_does_not_pass. Mutants M4a (decide on exit status only) and M7 (no token check) are KILLED.
  - The residual is real and acknowledged. Case C (tests/__init__.py replaces unittest.TextTestRunner.run) gives passed=True, ran=99999, rc=0.
  - A stronger general fix is not feasible (candidate-authored tests).
  - A cheap partial fix is possible: run the pinned tests/test_gates.py in its own sandboxed -I process, loaded by path without importing the candidate-writable tests package, decided from its own token counts. The file imports only stdlib and gates.gates, so its verdict would become unforgeable. The value is small (integrity already proves the pinned bytes), so this is optional.
- F-COV-1 (OK-line check not pinned): FIXED. Structured counts replace the OK line; M4a is killed by 4 tests.
- F-COV-2 (_sha_regular link-following not pinned): FIXED. M6 (drop O_NOFOLLOW) is KILLED by test_a_symlink_to_identical_content_fails. The FIFO part is pinned only as a hang; see R2-C.
- F-INFO-1 (-I redundant and unpinned): FIXED. TrustedProcessLayers kills M1 (drop -I), M1b (drop the runner's cache prefix), M1c (cwd=repo) and M1d (environment not stripped), each separately.
- F-INFO-2 (no copy bounds): PARTIAL.
  - The code is complete and the bounds work. probe_bounds.py on unmodified code: "the working tree is over 1000 bytes; the gates refuse to copy it".
  - The tests pin only the per-file bound (M9a KILLED). M9b (total bound removed) SURVIVES: on M9b the gate fails for an unrelated reason (big.bin is copied and the inner test fails), and its detail "refused: 1 failures; not successful; exit status 1" satisfies assertIn("refuse", res.detail) at tests/test_c05_1_gate_isolation.py:285.
  - M9c (MAX_FILES removed) and M9d (grow-after-stat check removed) also SURVIVE; no test covers them.
  - Fix: assert the specific message (or CopyRefused) using a tree whose test passes when copied, and add a test with a small patched MAX_FILES.

== 4. NEW FINDINGS ==
R2-A (MEDIUM, documentation). The unit_tests residual limit is not in the committed record.
- Cause: gates/gates.py:163 cites reports/C05_1_REMEDIATION.md, which is absent at 3cdbf34. git ls-files --error-unmatch reports it unknown; git status shows it untracked; the 13-line stub has no line on unit_tests, the token, forging or limits.
- gates/gates.py:15-16 still describes the old rule.
- gates/isolation.py:14 still says nothing under HOME is readable except the git directory. Since 000e7a4 the private root is readable too (isolation.py:222), and the copy bounds are not described.
- Fix: commit the residual-limit paragraph (unit_tests is an honest-candidate check, forgeable in-process; integrity and the trusted benchmark are the boundary verdicts) and update both docstrings.

R2-B (LOW, latent; widened by 000e7a4). workspace() takes sandbox read permissions from the gated tree's own .git entry.
- Cause: isolation.py:224-230. The path in a .git file becomes an allowed read subpath, and so does a .git symlink's target, because of the new realpath at line 228.
- Repro, probe_000e7a4.py (c): a tree whose .git file names another repository's git directory under the fake HOME. The profile grants it, and sandboxed git show HEAD:secret.txt printed 'FAKE-SECRET-other-repo'.
- probe_gitlink.py (.git symlink): 3cdbf34 printed 'FAKE-SECRET-via-symlink'; 7f431a2 printed 'denied'.
- Not exploitable in current flows. The runner gates only an export whose .git it writes itself (gitops.py:186; runner.py:1390). The trusted count gates an archive with no .git. Agents cannot write the real .git.
- Fix: the caller passes the expected git directory to workspace() explicitly, and only that is made readable; any other .git entry is ignored or refused.

R2-C (LOW, test pinning).
- M8 (token passed in argv instead of the pipe) SURVIVES: nothing pins the stated channel. Fix: assert that the driver's argv holds no 32-hex token.
- M6b (drop O_NONBLOCK) makes test_a_fifo_fails_without_blocking hang past my 60-second external timeout instead of failing. Fix: run the call in a thread or subprocess with a timeout.
- M2 (drop the isolation PYTHONPYCACHEPREFIX) still SURVIVES. It is harmless, because copy_tree never copies .pyc or __pycache__ (as in round 1).

== 5. 000e7a4 CHECKS (gates' inputs) ==
probe_000e7a4.py uses a fake HOME and the trusted-directory layout HOME/Library/Caches/tbs-runner/run-x, with tmp, a snapshot sibling, gate-exports, and the repository under HOME. Results:
- Private root under the fake HOME: True.
- Read inside the private copy: "READ hello".
- DENIED (PermissionError): reading HOME/.ssh/id_fake; reading a file beside tmp in the trusted directory (where the snapshot lives); reading the repository's working tree; listing HOME; writing to HOME; writing to the export.
- git log (reading the gitdir): ok. git tag (writing the gitdir): denied. The tag is absent from the repository afterwards.
- (d) gate_benchmark on an export of 3cdbf34 with trusted_root set to the tree: passed, f1=0.9388, scorer trusted; EQUAL to the frozen benchmark (items 32, tp 23, fp 1, fn 2, precision 0.9583, recall 0.92, readiness 0.9375).
- The runner removes each export in a finally block (runner.py:1390-1393).
- The copy bound (64 MiB) sits above the file_size gate's 1,000,000 bytes, so the two are consistent.
Conclusion: no weakening, apart from the latent R2-B.

== 6. MUTANTS (whole isolation module per mutant; KILLED means at least one test fails) ==
- M1 drop -I: KILLED (was SURVIVES in round 1).
- M1b drop the runner's cache prefix: KILLED.
- M1c cwd=repo: KILLED.
- M1d environment not stripped: KILLED.
- M2 drop the isolation cache prefix: SURVIVES (harmless).
- M3 unsandboxed: KILLED (5 tests).
- M4a decide on exit status only: KILLED (4 tests).
- M4b drop the count floor: KILLED.
- M5 score with candidate code: KILLED.
- M6 follow links: KILLED (was SURVIVES).
- M6b blocking FIFO open: test hangs (see R2-C).
- M7 no token check: KILLED.
- M8 token in argv: SURVIVES.
- M9a no per-file bound: KILLED.
- M9b no total bound: SURVIVES (weak assertion).
- M9c no MAX_FILES: SURVIVES.
- M9d no grow check: SURVIVES.

== 7. TESTS ==
- tests.test_c05_1_gate_isolation: Ran 28, OK.
- tests.test_gates: Ran 8; the only failure is test_repo_manifest_matches_protected_files (changed: gates/gates.py, gates/isolation.py), which is expected while the re-pin is PENDING with the founder.
- Full suite: not run in round 2 (optional).
- Round-1 note: the full suite on 7f431a2 finished after my round-1 report: Ran 1674, failures=1 (the known pin), errors=14, skipped=3. All 14 errors are "git show commit:path" exiting 128 on the archive copy, which has no git history (13 in test_exp_0044_driver.V2Gate, 1 in test_runner_v2.Controls). They need a clone, as the brief says; they are not defects.

== 8. COMMANDS RUN (exit codes) ==
- git rev-parse; git archive 3cdbf34 | tar; git clone --no-hardlinks; git checkout 3cdbf34: 0
- git diff 7f431a2 3cdbf34 (gates, tests, runner); git log: 0
- env -u TBS_RUNNER_CHILD python3 -B -m unittest tests.test_c05_1_gate_isolation: 0
- env -u TBS_RUNNER_CHILD python3 -B -m unittest tests.test_gates: 1 (the known pin failure only)
- python3 -I probe_f4_r2.py, on 3cdbf34 and on 7f431a2: 0
- python3 -I probe_000e7a4.py: the first run printed (a) to (c), then crashed in (d) on my own stale tempdir setting (exit 1); after the fix the rerun was 0
- python3 -I probe_gitlink.py, on both trees: 0
- python3 -I probe_bounds.py, on 3cdbf34 and on M9b: 0
- python3 -I mutate2.py for 16 mutants: 0 each
- mutant batch (background driver): 0, results as tabulated
- M6b FIFO test under a 60-second external timeout: hung and was killed. pgrep found no leftover process.
- Read-only on the real repository: git status --porcelain reports/; git ls-files --error-unmatch (1, untracked); grep and wc of the untracked stub: 0
