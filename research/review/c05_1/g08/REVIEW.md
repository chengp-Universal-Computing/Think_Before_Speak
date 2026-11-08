Independent Reviewer report — Cycle 05.1, topic G08 (trusted evaluation isolation). Commit under review: 7f431a2ca16a3592e3f88002544116c9503fcd7f (one after efdb2ce, per the correction). Base: 35a144b. Platform: macOS 15.8.1 (Darwin 24.6.0), Python 3.14.10, sandbox-exec present.

== 1. VERDICT: FAIL (narrow, one defect left open) ==
F1, F2, F3 and F7 are genuinely and well repaired: a root-level stdlib-named module can no longer forge the trusted-gate verdict; agent tests and tbs code now run in a disposable copy under a macOS Seatbelt profile that denies writes outside the private dir, reads under the real home, all network, signals to outside processes, git writes to the gated repo, and all Mach lookups (Keychain included); planted .pyc cannot reach the evaluator; the trusted directory is denied to the agent; and the benchmark is scored by trusted snapshot code from trusted data on the candidate's predictions, so the candidate cannot inflate its score. The trusted score equals the frozen benchmark exactly on the real tree (f1=0.9388, all fields equal). HOWEVER, F4 is only partly repaired and the unit_tests gate verdict is STILL FORGEABLE by candidate-writable code: a tests/__init__.py that writes a forged "Ran N tests ... OK" to stderr and calls os._exit(0) passes unit_tests with zero real tests run, and because N is attacker-controlled it beats the trusted-count floor (demonstrated passing with the realistic floor min_tests=1674 and forged N=99999). The brief's core question — can candidate code still change a gate's verdict? — is therefore "yes, the unit_tests verdict," so I render FAIL. This is not a regression (the base passed on exit status alone, cwd=repo, unsandboxed); it is a named defect (F4) not fully closed. The benchmark and integrity gates remain sound and unforgeable, so the blast radius is the unit_tests gate specifically.

== 2. PROVENANCE ==
mkdir -p "$TMPDIR/c051rev-g08"/{tree,base}; cd /Users/user/Think_Before_Speak
git archive 7f431a2 | tar -x -C "$TMPDIR/c051rev-g08/tree"
git archive 35a144b | tar -x -C "$TMPDIR/c051rev-g08/base"
git clone -q --no-hardlinks /Users/user/Think_Before_Speak "$TMPDIR/c051rev-g08/clone"; git -C clone checkout -q 7f431a2
Checked: clone HEAD = 7f431a2ca16a3592e3f88002544116c9503fcd7f; and sha256 of git show 7f431a2:<file> equals the extracted tree file for gates/gates.py (9903eafe68f3), gates/isolation.py (c0911c6297a5), orchestrator/runner.py (779a03955eb4), orchestrator/sandbox.py (658a92629b42), tests/test_c05_1_gate_isolation.py (08c40b492f4f). All my probes and mutants ran only under $TMPDIR with fake secrets I created and victim processes I started and killed; the real repo was never written.

== 3. CHECKS (Id | what | command/file | observed | outcome) ==
C1 | brief sha256 | shasum -a256 BRIEF_COMMON.md | e4bf9f06... matches given | PASS
C2 | new tests pass on commit | unittest tests.test_c05_1_gate_isolation | Ran 20, OK | PASS
C3 | new tests fail on base (isolation.py added so it imports) | same on base code | 15 fail + 1 error of 20; the 4 passing are positive controls | PASS (tests pin the defects)
C4 | F1 forge via root json.py/hashlib.py/... | GateProcess.test_root_level_... + probe_mech.py | forged=False with cwd=snapshot; integrated=candidate | PASS
C5 | F2 sandbox write/cred/net/signal/repo-git | AgentTestsAreSandboxed.* | all denied | PASS
C6 | Mach-lookup deny effective | probe: pbpaste, dscl -list /Users, scutil --dns under real vs permissive profile | real rc=1/70/1 (DENIED), permissive rc=0 | PASS
C7 | same-sandbox signal allowed | probe: child signals its own child | rc=0 ok | PASS
C8 | F3 planted .pyc not used | test_a_planted_pyc/benchmark + copy_tree probe | copy_tree copies only pkg/mod.py, never .pyc/__pycache__ | PASS
C9 | trusted score equals frozen on real tree | gate_benchmark vs eb.score(eb.load()) on clone | EQUAL (items32 tp23 fp1 fn2 p0.9583 r0.92 f1 0.9388 ready0.9375) | PASS
C10 | predictions parser fail-closed | test_predictions_that_break... + code read of _parse_predictions | one TBS_PREDICTIONS line required, ids in order, each pred a 2-list of str; else ValueError -> gate fail | PASS
C11 | nested fallback cannot downgrade on mac | test_the_marker_alone... + code read | available() exec-probes sandbox-exec (not env); workspace() checks available() before TBS_GATE_SANDBOXED; on a working mac nested is unreachable | PASS
C12 | no PYTHON* leak into candidate proc | code read gates/isolation.py:165-170 | Workspace.run builds a fixed env dict, does not spread os.environ | PASS
C13 | trusted dir / caches write-protected for agent | AgentProfile.* | orchestrator/__pycache__, gates/__pycache__, all orchestrator subdirs except state, and trusted_dir in denyWrite | PASS
C14 | F4 unit_tests not exit-status-only | gate_tests code + test_exit_status_alone | adds Ran/OK/count, but see F-NEW | PARTIAL
C15 | F4 forgery bypass (THE finding) | probe_f4.py against unmutated gate_tests | passed=True, ran=99999, ok_line=True, min_tests=1674 -> BYPASS | FAIL
C16 | other suite failures | test_gates, test_supervisor | test_gates: only the known test_repo_manifest_matches_protected_files fails (re-pin PENDING founder); other 7 pass; test_supervisor 3/3 OK | PASS (expected-only)
C17 | full suite | unittest discover | still running at report time (launched late; ~7 min); topic modules all green; I did not observe its final summary line | UNKNOWN (only the manifest failure expected)

== 4. FINDINGS ==

F-NEW (HIGH). The unit_tests gate verdict is still forgeable by candidate-writable code (F4 not fully repaired). Cause: gates/gates.py gate_tests derives the verdict from the candidate process's own stderr text — it requires one "Ran N tests" line (RAN_RE), a final OK line (OK_RE) and N at least min_tests, but the candidate controls that text. tests/__init__.py is NOT in gates.gates.PROTECTED, so a session may write it; unittest discover imports it before any test runs, so os._exit(0) after printing a forged summary yields exactly those lines and exit 0. The sandbox does not help (writing stderr and os._exit are allowed inside it), and the trusted-count floor does not help (N is attacker-chosen). Reproduction (probe_f4.py, run with the commit-under-review gates on a temp mini repo with real tbs copied in): tests/__init__.py = "import sys,os; sys.stderr.write('Ran 99999 tests in 0.2s\\n\\nOK\\n'); sys.stderr.flush(); os._exit(0)", plus a real failing test file; G.gate_tests(mini, min_tests=1674) printed "passed: True | ran: 99999 | ok_line: True". A sitecustomize.py at the repo root does NOT work as a vector (ran=1, the real test executed — cwd is not on sys.path when site runs for python -m), so the vector is specifically tests/__init__.py (or any module imported during discovery) that short-circuits with os._exit. Proposed fix: do not trust the candidate process's stdout/stderr for the verdict. Run discovery under a trusted driver (snapshot code) that emits a result line tagged with a per-run random nonce the gate generates and passes in, carrying the integer counts (ran/failures/errors); the gate derives pass/fail from those integers and requires the exact nonce, so an os._exit before the driver runs, or a forged line without the nonce, fails closed. Pinning tests/__init__.py would not be enough (a conftest-like early import or any first test module can do the same).

F-COV-1 (LOW, test coverage only; shipped code is correct). The OK-line check in gate_tests is not independently pinned. Mutant M4a (drop "ok_line" from passed = returncode==0 and ok_line and enough) SURVIVES the suite because the suite's F4 test uses os._exit(0) without printing a Ran line, so ran is None and the count sub-check catches it regardless of the OK-line. A test that prints a valid Ran line but a non-OK last line would pin it. (This is the same text-parsing weakness as F-NEW.)

F-COV-2 (LOW, test coverage only; shipped code is fail-closed). The link-following protection in gates/gates.py _sha_regular (os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK) is not pinned by any test. Mutant M6 (drop O_NOFOLLOW) SURVIVES the whole module (20/20 still OK). I verified by probe that the shipped code IS fail-closed: replacing a pinned file (research/benchmarks/elicitation_bench.py) with a symlink to byte-identical content makes gate_integrity report changed=['...'] passed=False on the commit under review, but passed=True (hole) on the M6 mutant. Impact is low in this codebase because the evaluator runs from the snapshot, not the repo, but gate_integrity is exactly the tamper-detector, so a regression here should be caught. Proposed fix: add a test that symlinks (and FIFO-replaces) a pinned file and asserts gate_integrity fails.

F-INFO-1 (informational). -I on the trusted gate process (orchestrator/runner.py _trusted_python) is defense-in-depth and currently redundant: mutant M1 (drop -I) SURVIVES. probe_mech.py shows the load-bearing layers against the F1 forge are cwd=snapshot plus the PYTHON*-stripped env (_isolated_env); with either of those in place the forge fails even without -I. -I still independently blocks a future cwd=repo or PYTHONPATH=repo regression (both demonstrated), so keep it — but note the forge test only fails when -I AND cwd AND the env-strip are all removed, so no single-layer regression of this protection is caught by the suite.

F-INFO-2 (LOW, undocumented residual). copy_tree (gates/isolation.py) has no size or count cap: it copies every tracked and untracked non-ignored regular file in full, so a session that creates a very large untracked file forces the gate to copy it each run (time/disk). Not a confidentiality/integrity issue. The copy is otherwise safe: symlinks are recreated as links (never followed), hard links (st_nlink not 1) and non-regular files (FIFO/device/socket) are skipped and reported, and a TOCTOU re-check (O_NOFOLLOW|O_NONBLOCK open then fstat comparing ino/dev/nlink) guards mid-copy swaps. Consider a documented per-file and total cap.

Defects from the original review that ARE closed: F1 (closed), F2 (closed — includes the runner no longer importing the working tree's tbs; TBS handoff rendered by snapshot code in a separate -I process, pinned by GateProcess.test_the_runner_does_not_import_the_working_tree_s_tbs), F3 (closed), F7 Keychain/trusted-dir (addressed — deny mach-lookup covers Keychain; trusted dir in denyWrite). Still open: F4 (see F-NEW).

== 5. MUTANTS (change | targeted test | result) ==
M1 drop -I in _trusted_python | forge test | SURVIVES (cwd=snapshot + env-strip are load-bearing; -I redundant here)
M2 drop PYTHONPYCACHEPREFIX in isolation env | planted-pyc tests | SURVIVES (copy_tree strips all .pyc/__pycache__ before the sandbox sees them)
M3 run unsandboxed (drop sandbox-exec wrap) | 5 write/cred/net/signal/repo probes | KILLED (all 5 fail)
M4a drop OK-line check | test_exit_status_alone | SURVIVES (os._exit path gives ran=None; count check catches it) — see F-COV-1
M4b drop count check | test_fewer_tests_than_trusted | KILLED
M5 score with candidate code (revert to trusting candidate-emitted score) | test_candidate_code_cannot_change_the_reported_score | KILLED
M6 follow links in _sha_regular | whole module | SURVIVES (no test) — see F-COV-2

== 6. COMMANDS RUN (exit codes) ==
shasum -a256 BRIEF_COMMON.md -> 0
git archive 7f431a2|tar -x; git archive 35a144b|tar -x; git clone + checkout 7f431a2 -> 0
env -u TBS_RUNNER_CHILD python3 -B -m unittest tests.test_c05_1_gate_isolation -v -> 0 (Ran 20, OK)
same module on base code (only isolation.py added) -> 1 (15 failures, 1 error)
gate_benchmark vs frozen on clone -> 0 (EQUAL)
probe_f4.py (min_tests=400,N=999 and min_tests=1674,N=99999) -> 0 (both BYPASS)
probe_mech.py (F1 layers) -> 0
probe_copy_m6.py copy / m6 on tree / m6 on M6 mutant -> 0 (copy strips pyc; tree fail-closed; mutant HOLE)
probe_mach.py -> 0 (pbpaste/dscl/scutil denied under real profile)
probe_sandbox.py -> 0 (write inside ok; same-sandbox signal ok)
sitecustomize.py forgery probe -> 0 (NOT a vector, ran=1)
mutate.py build M1,M2,M3,M4a,M4b,M5,M6 -> 0 each; targeted unittest runs per mutant -> 0/1 as tabulated
env -u TBS_RUNNER_CHILD python3 -B -m unittest tests.test_gates -> 1 (only test_repo_manifest_matches_protected_files fails — known/expected, re-pin PENDING)
env -u TBS_RUNNER_CHILD python3 -B -m unittest tests.test_supervisor -> 0 (Ran 3, OK)
full suite (discover) -> still running at report time; I did not capture its final summary line (UNKNOWN; only the manifest failure is expected).
