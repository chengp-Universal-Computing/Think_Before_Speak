Reviewer re-check, round 3 (narrow): Cycle 05.1, topic G08. Commit under review: 99f5ae12c3abbbac98af34a52f05cb5354f14219. The answer is 5b58bf1. Work dir: $TMPDIR/c051rev-g08-r3/.

== 1. VERDICT for G08 as a whole: PASS ==
The trusted evaluation is now isolated from the candidate, and the record describes it accurately.
- The trusted gate process loads only the snapshot. Each layer is pinned on its own: -I, -B, an empty cache prefix, cwd set to the snapshot, and a stripped environment.
- Agent tests and tbs code run in a disposable copy under a Seatbelt profile: no network, writes only to the private directory, and no Mach lookups or signals to outside processes. Under HOME it may read only the private directory and the git directory the caller names; a .git file or link in the tree is no longer followed.
- Integrity reads only regular files.
- The benchmark is scored by trusted code from trusted data. On an export of this commit the score still equals the frozen benchmark exactly.
- unit_tests is now honestly described, in the committed report and both docstrings, as a check on an honest candidate's own tests rather than a security boundary.

Every round-1 and round-2 finding is fixed, and every protection mutant I tried is killed except M2, which removes a redundant layer and is harmless. The only expected failure remains the pin test. The re-pin is the founder's decision and stays PENDING.

== 2. PROVENANCE ==
git archive 99f5ae1 | tar -x -C $TMPDIR/c051rev-g08-r3/tree
git clone -q --no-hardlinks /Users/user/Think_Before_Speak $TMPDIR/c051rev-g08-r3/clone, then checkout 99f5ae1
rev-parse 99f5ae1 and the clone HEAD are both 99f5ae12c3abbbac98af34a52f05cb5354f14219. The mutants are fresh archives of 99f5ae1 with one edit each, asserted to match exactly once. Probes ran only in temporary directories, with a fake HOME and fake secrets.

== 3. STATUS OF THE ROUND-2 FINDINGS ==
- R2-A (residual limit not documented; stale docstrings): FIXED.
  - reports/C05_1_REMEDIATION.md is tracked at 99f5ae1. Section 6.1 says what the driver stops (a printed summary, an early exit) and what it cannot stop (a stack walk to read the token, or a patched unittest). It names the verdicts that hold (evaluator_integrity and benchmark_non_regression; promotion reads only the benchmark) and the optional hardening that was not done.
  - Control C11 is committed (research/experiments/C05_1/negative_controls_3cdbf34.stdout: "RESIDUAL C11 ... forges a pass").
  - Both docstrings now state the limit (gates/gates.py:15-21) and describe the bounds and git directory (gates/isolation.py:7-20).
  - My probe on 99f5ae1 matches section 6.1: the text forgeries A and B are refused ("no result line with this run's token"); the in-process patch C passes with ran=99999.
  - Note: C11 was recorded at 3cdbf34. The driver is unchanged since then (gates.py changed only in docstrings and the gitdir pass-through), so the record still applies.
- R2-B (the tree's .git chooses what the sandbox may read): FIXED.
  - probe_000e7a4_r3.py (c), a .git file naming another repository under HOME: the profile grants it False; the sandboxed read is denied; only x.py is copied.
  - probe_gitlink.py, a .git symlink to another repository: denied (round 2 printed FAKE-SECRET-via-symlink).
  - Runner path, gitdir named as runner.py:1363 does: every denial holds (HOME/.ssh, the snapshot's neighbour, the working tree, listing or writing HOME, writing the export); git log works; git tag is denied and the tag is absent afterwards.
  - Score on an export is EQUAL to the frozen benchmark (f1 0.9388).
  - New mutant M10 restores the round-2 .git following and is KILLED by test_a_git_file_in_the_tree_grants_no_reads (both cases).
- R2-C (test pinning): FIXED.
  - M8 (token in argv): KILLED by test_the_token_travels_through_a_pipe_never_argv.
  - M6b (blocking FIFO open): KILLED by test_a_fifo_fails_without_blocking. It no longer hangs.
- F-INFO-2 (copy bounds): FIXED; all bounds are now pinned.
  - M9b (no total bound): KILLED by test_the_total_bound_refuses_a_tree_that_would_otherwise_pass, which checks the specific message.
  - M9c (no MAX_FILES): KILLED by test_the_file_count_bound_refuses.
  - M9d (no growth check): KILLED by test_a_file_that_grows_while_copied_is_refused.
  - M9a was already killed in round 2.

== 4. NO REGRESSION ==
- tests.test_c05_1_gate_isolation: Ran 33, OK.
- tests.test_gates: Ran 8; the only failure is test_repo_manifest_matches_protected_files (changed: gates/gates.py, gates/isolation.py), the expected pin failure.
- Gate-adjacent changes:
  - Git.changed_files (git status -z): a temp-repo check listed names with a space, a newline, a quote, a non-ASCII letter and a tab exactly, plus both sides of a rename. The no_secrets and file_size gates therefore get exact paths.
  - runner _clear_stale (runner.py:1327-1335): removes only real, non-link folders named export- or tbs- inside the runner-owned trusted directory, which agents cannot write.
- Unchanged and accepted: M2 (dropping the isolation cache prefix) still survives, harmlessly, because the copy never includes .pyc files. Section 6.2 (benchmark data is readable by the candidate) predates Cycle 05.1 and is outside G08.

== 5. COMMANDS RUN (exit codes) ==
- git rev-parse; git archive 99f5ae1 | tar; git clone --no-hardlinks; git checkout 99f5ae1; git log; git diff 3cdbf34 99f5ae1 (topic files): 0
- env -u TBS_RUNNER_CHILD python3 -B -m unittest tests.test_c05_1_gate_isolation: 0
- env -u TBS_RUNNER_CHILD python3 -B -m unittest tests.test_gates: 1 (the pin test only)
- python3 -I mutate3.py, 6 mutants (M8, M6b, M9b, M9c, M9d, M10): 0 each
- mutant batch (whole module per mutant, 300-second timeout each, process-group kill): 0; all 6 KILLED, none timed out; pgrep found no leftover process
- python3 -I probe_000e7a4_r3.py: 0
- python3 -I probe_gitlink.py: 0
- python3 -I probe_f4_r2.py: 0
- changed_files sanity check (temp repo): 0
- git ls-files --error-unmatch reports/C05_1_REMEDIATION.md (clone): 0; sed and grep of section 6 and of the C11 records: 0
