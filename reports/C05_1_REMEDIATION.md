# Cycle 05.1 infrastructure remediation: report

- **Authorization:** the founder's decision of 2026-11-08, recorded verbatim in
  `governance/FOUNDER_DECISION_C05_1_RECEIVED.md`. It authorizes a supervised repair of G08, P02
  (redesigned), G03, G02 and P01. It does not authorize Cycle 06, an unattended run, the
  confirmatory benchmark, a pin, D1 to D8, or a promotion.
- **Where:** branch `dev/tbs-remediation-c05-1`, cut from the Cycle 05 checkpoint `35a144b` (tag
  `tbs-cycle-05`). The final commit and its push are in §9.
- **Who:** one attended Claude Code session as the Developer, and four independent Reviewer contexts:
  `g08`, `p02`, `g03-p01` and `g02`. The Reviewers were Agent-tool subagents of this session that
  worked from clean copies (`git archive` plus a `--no-hardlinks` clone) and edited nothing they
  reviewed. Each review is saved byte for byte from the Reviewer's own hand-back, in
  `research/review/c05_1/<topic>/REVIEW*.md`. The common brief is `research/review/c05_1/BRIEF_COMMON.md`.
- **Status: PENDING the founder.** Nothing here is approved by being implemented, tested or reviewed.

## 1. Summary

All five approved blockers are repaired on the branch, and each defect was reproduced before it was
patched. Independent review ran in rounds until every topic passed: G08 in round 3, G02 in round 3,
P02 in round 5 and G03/P01 in round 4. Every finding is answered; §4 lists them, and §5 gives the
acceptance matrix.

Five points matter most:

1. **The trusted evaluation is isolated from the candidate.** The gate process runs from a
   snapshot of the trusted commit in isolated mode. Agent-written code runs only in a disposable,
   sandboxed copy (no network, no writes outside it, no home-directory reads, no Keychain or other
   system services, no signals to the runner). The benchmark is scored by trusted code from trusted
   data, on predictions the candidate produced. The integrity and benchmark verdicts cannot be forged
   by the candidate. The `unit_tests` verdict can still be forged by deliberate candidate code (§6.1).
2. **What is gated is exactly what is committed.** Changes are staged through safe file
   descriptors, an export of that staged tree is gated, and the commit is that tree. A process an
   agent left behind can no longer change a file, or plant a hard link, between the gates and the
   commit. This was found during the work (§4.3); no Cycle 05 review had named it.
3. **Files an agent controls are handled safely.** Links, hard links, directories, FIFOs, sockets
   and oversized files at any agent-writable path are refused, without a crash, a block, a leak or a
   write through a link. Each refusal is recorded once.
4. **Recovery and time accounting hold under kills.**
   - Paused time is a union disjoint from active time.
   - A runner killed at any point resumes without a lost, repeated or extra session.
   - An agent whose watchdog died is waited for; another run's processes are never touched.
   - A live process group that cannot be tied to the session stops the run instead of getting a
     second agent beside it.
   - Reviewers checked this with 400 and then 360 random kill and outage sequences, and with the real
     SIGKILL exercise (14 of 14 verdicts PASS).
5. **The usage ledger stays fail-closed for every lineage shape the Reviewers built.** That covers
   cycles, undersized cumulative reports, open resumes, id conflicts and empty `modelUsage` after
   API time. The two real committed ledgers total exactly as before.

**Not done**, by the stop boundary:
- no pin (so the integrity gate and the pinned `tests/test_gates.py` fail on this branch until the
  founder re-pins);
- no runner start, no Cycle 06, no confirmatory benchmark, no promotion, no merge.

The live sandbox probe of the preflight (its gates 1 and 8) needs real `claude -p` sessions and was
not run (§6.5).

## 2. What was not done (the boundaries held)

- **No pin.** No session ran `python3 -m gates pin`. `gates/TRUSTED_MANIFEST.json` is the Cycle 05 pin,
  byte for byte (sha256 `111c36fa807db5b94126639e4541299f8d651ef198e2a6efab1f7ee16766ab68`). So the
  integrity gate and `tests/test_gates.py::test_repo_manifest_matches_protected_files` fail on this
  branch until the founder re-pins. The proposal is `governance/PIN_PROPOSAL_C05_1.md`.
- **No runner started on the repository.** No `init`, `run` or supervisor, and no launchd job. Every
  runner exercise ran on temporary repositories with stand-in agents.
- **No `claude` process started.** The only model calls were this session's Reviewer subagents.
- **Nothing else decided.** D1 to D8 were not touched, and no candidate was promoted (Values 0.3
  stays not approved). Nothing was merged into `main`, and no tag was created or moved.
- **History is unchanged.**
  - The tags `tbs-cycle-01` to `-05` peel to `1133bfb`, `d88f5fd`, `353b404`, `dde1634` and `35a144b`,
    as Cycle 05 recorded. `dev/tbs-stabilization-cycle-05` is still `35a144b`, locally and on the
    remote (`research/experiments/C05_1/history/`).
  - Since `35a144b`, the only files modified rather than added are runner, ledger and gate code
    (authorized) and one test, `tests/test_supervisor.py` (the launchd job now runs Python with `-B`).
  - No record, report, experiment output, benchmark data or frozen control was edited. The frozen
    controls (`orchestrator/controls/`, EXP-0038 and EXP-0051's drills) still pass unchanged.
  - The two Cycle 05 commits titled "verified progress" (`da8aa56`, `bf3ad7f`) are corrected by a
    dated note, not rewritten: `research/experiments/C05_1/CORRECTION_da8aa56_bf3ad7f.md`.

## 3. Method

1. **Reproduce before patching.** Each defect got a test of the repaired behaviour.
   `research/experiments/C05_1/reproduce.py` runs the candidate's `tests/test_c05_1_*.py`, unchanged,
   on clean `git archive` copies of the base `35a144b` and of the candidate, and records each test's
   outcome (`reproduce/summary.json`). A defect is reproduced when its test fails on the base, and
   repaired when the same test passes on the candidate. `repro_base/` holds an earlier run with draft
   tests, kept and annotated (its `README.md`).
2. **Patch, then run adversarial negative controls** against the real gates, through the runner's
   own trusted gate process (`research/experiments/C05_1/negative_controls.py`).
3. **Independent review, in rounds until each topic passed.** Round 1 reviewed `7f431a2`, round 2
   `3cdbf34`, round 3 `99f5ae1`; p02 then had rounds 4 and 5 (`354e111`, `bcc9c01`), and g03-p01 round
   4 (`4f007d1`). Every finding was answered in its own commit (the commit titles name the review).
4. **The real crash exercise.** `research.experiments.exp_0051_sigkill` SIGKILLs a real runner
   process, resumes it, and forces a real push failure. It uses stand-in agents and makes no model
   calls.

## 4. The repairs

Each item names the defect and where it was reported; then the repair; then the evidence. "R1" and
"R2" are review rounds.

### 4.1 G08: trusted evaluation isolation

| Defect (source) | Repair | Evidence |
|---|---|---|
| A root-level `json.py` (any stdlib name) forged every gate (sandbox F1) | The gate process runs `python -I -B -X pycache_prefix=<empty dir>` with `cwd` the snapshot and every `PYTHON*` variable removed. Each layer is pinned by its own test | `test_root_level_standard_library_names_cannot_forge_the_verdict`, `TrustedProcessLayers`; controls C1, C2 |
| Gating ran agent-written tests and `tbs/` with the runner's privileges (sandbox F2) | `gates/isolation.py`: a disposable copy under a macOS Seatbelt profile, as described below this table | `AgentTestsAreSandboxed` (credential read, outside write, network, signal, repository write); control C7 |
| A planted `.pyc` replaced pinned code (sandbox F3) | No `.pyc` is copied, the empty cache prefix is used, and the launchd job runs with `-B` and an empty `PYTHONPYCACHEPREFIX`. The agent profile protects `orchestrator/__pycache__`, `gates/__pycache__`, every `orchestrator/` subfolder except `state/`, and the trusted directory | `test_a_planted_pyc_*`, `AgentProfile`; control C3 |
| `unit_tests` passed on exit status alone (sandbox F4) | The verdict comes from counts printed by a trusted driver, tagged with a per-run token read from a pipe before candidate code loads. It needs no failures or errors, at least one test, at least the trusted commit's test count, and exit status 0 | `test_exit_status_alone_does_not_pass`, `test_a_forged_unittest_summary_does_not_pass`, `test_a_result_line_without_this_run_s_token_does_not_pass`, `test_the_token_travels_through_a_pipe_never_argv`; controls C5, C6. **Residual: §6.1, control C11** |
| The runner imported the working tree's `tbs.composer` (sandbox F2) | TBS handoffs are rendered by the snapshot's `tbs` in a separate `-I` process | `test_the_runner_does_not_import_the_working_tree_s_tbs` |
| The benchmark was scored by the candidate's process (found in this work) | The candidate's `tbs` makes predictions in the sandbox; `gates.py` scores them from the snapshot's data with the frozen metric. A strict parser fails closed | `test_the_trusted_score_equals_the_frozen_benchmark` (all fields equal: f1 0.9388), `test_candidate_code_cannot_change_the_reported_score`; control C4 |
| Integrity followed links and could block on a FIFO (R1 F-COV-2) | Protected files are hashed only if they are regular files (`O_NOFOLLOW`, `O_NONBLOCK`, `fstat`) | `IntegrityReadsOnlyRegularFiles`; controls C8, C9 |
| No bounds on the sandbox copy (R1 F-INFO-2) | 64 MiB per file (larger files are left out and listed); 2 GiB and 100,000 files in all (beyond that the gate fails closed) | bound tests (R2: total, count and growth each pinned) |
| The sandbox took its readable git directory from the gated tree's `.git` entry (R2 R2-B) | Only a git directory the caller names, or a real `.git` directory inside the tree, is readable; a `.git` file or link is never followed | `test_a_git_file_in_the_tree_grants_no_reads` |
| Sandboxed code could signal the runner; Mach services (Keychain, launchd) were reachable (found in this work) | `(deny signal)` except within the sandbox; `(deny mach-lookup)` | `test_agent_tests_cannot_signal_processes_outside_the_sandbox` |

The sandbox profile behind these rows:
- writes only inside a private directory: the copy, a private `HOME` and `TMPDIR`;
- no reads under the real home directory, except the private directory and the named git directory;
- no network except local Unix sockets;
- no Mach lookups and no signals outside;
- hard links, FIFOs and `__pycache__` are not copied.

In a real run the private directory and the export are in the runner's trusted directory, which the
agent's sandbox denies.

### 4.2 P02: agent-controlled file handling (redesigned)

`orchestrator/agent_files.py` (new) is used for every path the agent can write and the runner reads
or writes: `orchestrator/state/{commit_message.txt,handoff.md,handoff.json,REQUEST_FINISH}` and the
cycle report.

- **Path walk.** Every directory on the path is opened with `O_NOFOLLOW|O_DIRECTORY`, relative to the
  one before. The final name is opened with `O_NOFOLLOW|O_NONBLOCK`.
- **What is read.** `fstat` on the open descriptor must show a regular file with one link, within a
  byte bound (1 MB; 16 MB for the report), and the read stops at the bound.
- **Writes.** A fresh `O_EXCL|O_NOFOLLOW` temporary file is written beside the target and renamed over
  it by name in the same directory descriptor. A directory in the target's place is refused.
- **Failures.** Every refusal comes back as a problem text, recorded once per session and problem as
  an `agent_file_refused` event. Nothing raises.
- **Commits.** A hard-linked file is never committed (`commit_problems`, then safe staging, §4.3).

Evidence:
- `tests/test_c05_1_agent_files.py` (40 tests).
- The p02 Reviewer's matrix: 5 paths times 10 file kinds, in 46 full runs, each completed with no
  crash, block, leak or write outside, and with a refusal event for every dangerous kind (R1, re-run in
  R2).
- All seven named protections are killed by mutants.
- Round 1 found the original P02 patch's directory crash (F3), the hard-link leak (F4) and the
  unbounded report read (F5), and all are closed. Round 2: every Part A finding FIXED.

### 4.3 Gating exactly what is committed (found while answering p02)

**Defect.** The runner gated the working tree and then ran `git add` on it. A process an agent left
behind could change a file, or plant a hard link, between the two.

**Repair** (`orchestrator/gitops.py`, `orchestrator/runner.py`):
- `Git.stage` reads each file through one descriptor (no link followed, one link, regular). The bytes
  it read are what it writes to the index.
- The tree id is saved in the integration record.
- An export of that tree, in the trusted directory, is gated.
- A passing session commits exactly that tree (`commit_tree_as_head`).
- Checkpoint, champion-promotion and runner-records commits stage only the files the runner wrote.
- Paths come from `git status -z`, so names with non-ASCII letters, tabs, newlines, quotes, backslashes
  or ` -> ` are committed (R2 found they were silently dropped). A path found nowhere is reported.
- An archive member the tar filter refuses, such as a link pointing outside, is skipped instead of
  failing the gating.
- Exports a crash left behind are removed.

**Evidence:**
- `tests/test_c05_1_frozen_gating.py`.
- p02 R2, Part B "PASS with findings": the committed tree equalled the frozen tree under live-tree
  rewrites and hard links planted during gating and just before the commit. All findings are answered.
- g03-p01 R2: in 360 random sequences, with 320 kills inside the new steps, every committed tree was
  one that passed its gates.

### 4.4 G03: recovery and elapsed-time accounting

| Defect (source) | Repair | Evidence |
|---|---|---|
| Paused time counted twice when an outage overlapped a backoff (runner F5, high) | Paused time is the union of pauses, minus active time; an outage records only uncovered time | `PausedTime`, `test_pause_records_never_overlap_after_a_stop_in_a_backoff`; R1 fuzzer, 400 sequences, smallest margin 0.0 |
| A backoff pause was recorded over gating time (runner F4) | The backoff is noted, then started after the integration; it survives a crash | `test_a_failure_backoff_pause_starts_after_the_gates`, `test_a_backoff_noted_before_a_crash_*` |
| R4's reattach and R2's tag retry had no tests (runner F6, F7) | Tests with real process groups, and a tag-retry test checked on the remote | `Reattach`, `TagRetry` |
| An unsaved pid left a live agent unwaited (runner F8) | The watchdog's own status file names it | `test_an_unsaved_pid_is_found_in_the_watchdog_status` |
| An agent whose watchdog died was not waited for, and a second agent started beside it (R1 F1) | The group is tied to the session through its members' process group and session id (the watchdog's `setsid`). The runner then waits the agent out: SIGINT at the deadline, the end after the grace. A finished session's leftovers are ended (R2 N1). A live group that cannot be tied to the session stops the run (`stopped_agent_unidentified`) | `test_an_orphaned_agent_*`, `test_processes_a_finished_session_left_behind_*`, `test_a_group_that_cannot_be_tied_*`, `test_an_orphan_gets_sigint_*` |
| Corrupt or missing status, another run's watchdog, or an unreadable command line (R1 F2 to F4; R2 N7) | Defensive status reads. A watchdog counts only with this session's status file in its command line. An unreadable command stops the run. With nothing saved, the process list is searched | `test_a_corrupt_status_file_is_no_status`, `test_another_runs_watchdog_*`, `test_an_unreadable_command_line_*`, `test_a_watchdog_is_found_*` |
| A kill between collection and counting lost the backoff (R1 F5) | The outcome is saved with the collected stage and replayed once | `test_a_kill_between_collection_*`, `test_a_kill_during_the_gates_does_not_count_a_failure_twice` |
| Heartbeat gaps around gating and pushes (R1 F6) | Heartbeats before and after the gates and after pushes and checkpoints | `test_heartbeats_are_saved_around_the_gates_and_pushes`; partial, §6.4 |
| Same-process zombie wait, stale budget clock, unguarded first recovery (R1 F11; R2 N4, N5) | Reaping with `waitpid`; a fresh clock before sizing a session; the first recovery guarded | `test_a_finished_watchdog_*`, `test_a_session_never_gets_a_budget_past_the_window_end`, `test_an_error_in_the_first_recovery_*` |
| `run` switched branch before checking the configuration (found in this work) | The branch is checked out only after the configuration and state are accepted | `test_a_refused_run_leaves_the_branch_alone`, `test_run_itself_checks_out_the_configured_branch` |

The real SIGKILL exercise gave 14 of 14 verdicts PASS on `7f431a2` (the Developer's run, in
`research/experiments/C05_1/sigkill/`). The g03-p01 Reviewer's own runs on `7f431a2` and on
`3cdbf34` also gave 14 of 14. The final run is in §5.

### 4.5 G02: lineage-span usage accounting and missing events

| Defect (source) | Repair | Evidence |
|---|---|---|
| A lineage-span report hid open and later resumes (ledger F4, high) | A cumulative report covers only the runs before it in an acyclic `resume_of` line. A cycle, an unordered lineage, a report below what its covered runs account for (field by field, in its scope), or a `self` report over runs counted with children is a conflict; nothing is then covered, so the known figure over-counts | `Lineage`, `LineageReview` (the g02 Reviewer's cases A10, A11, A12, A16, A18, B11, B12, P4) |
| One event id with two contents was dropped silently (ledger F3) | A conflict, resolvable by a superseding event of the same invocation; independent of order | `test_one_event_id_*`, `test_an_id_conflict_is_resolved_*`, `test_p3b_*`, `test_an_id_first_seen_*` |
| An empty `modelUsage` after API time counted as zero (ledger F1) | Zero only if API time is 0 and the legacy usage, the cost and every earlier result's usage and cost are zero. A non-numeric value never counts as zero, and never raises | `EmptyModelUsage`, `EmptyModelUsageReview` |
| The runner's `started` event and its no-result path had no test (ledger F5); a prompt counted its own session (F2) | Runner-level tests. The prompt is built before `started`, which is still on disk before the agent runs | `RunnerOpenItems` |

Both committed ledgers total exactly as before, complete with no conflicts:
`usage-run-28617b6b.jsonl` 545,531,900 tokens, and the EXP-0050 reconstruction 2,743,426,123. The g02
Reviewer found the real Cycle 05 results unchanged (12 of 12). Mutants: 24 of 26 killed in R2, and
the two survivors got tests.

### 4.6 P01 and runner F3: failed-session reporting

- **No work, no commit.** A failed session whose only changes are the runner's ledgers is neither
  gated nor committed (`failed_no_work`); its rows go with the next commit, or at a stop with a
  "runner records ... no session work" commit.
- **Titles.**
  - A failed session's title names its outcome: failed (exit N), timed out, stopped at a usage limit,
    ended without a result, ended with an error result, or interrupted by a runner restart.
  - An agent's own title keeps a `[session ...]` tag within 100 characters.
  - A leftover title from an earlier session is removed before the next session; one that cannot be
    removed names no session.
- **Report line.** It reads `Sessions: N (M committed after passing gates, W of them by working
  sessions; F failed or interrupted)`. M keeps its old meaning, which EXP-0051's drill parses.
- **Agent commits.** An agent's own commits are gated. If they fail, the branch push is held until a
  person runs `python3 -m orchestrator release-hold --reason ...`.
- **Records.** History is unchanged; see the dated correction note for `da8aa56` and `bf3ad7f`.
- **Evidence:** `tests/test_c05_1_failed_sessions.py`, and the g03-p01 fuzzer (no failed session
  titled as progress).

## 5. Acceptance matrix

All rows refer to the code at `4f007d1`. Later commits add only records: this report, the evidence
and the review files. "Reviews" gives each topic's verdict per round (R1 to R5); the final verdict
covers the final code. After each topic's final review, the only changes to its files were reviewed
in another topic's later round (see the notes under the table).

**The five approved repairs**

| # | Requirement (founder decision, "Approved for implementation") | Evidence | Reviews | Outcome |
|---|---|---|---|---|
| 1 | G08: trusted evaluation isolation, including module and cache shadowing and agent-written tests run with runner privileges | §4.1; controls C0 to C10 PASS; trusted score equal to the frozen benchmark | g08: R1 FAIL, R2 FAIL (the record only), R3 **PASS** | **PASS**, with one documented residual: `unit_tests` is not a security boundary (§6.1, control C11) |
| 2 | P02 redesigned: symlinks, hard links, directories, FIFOs, bounded reads, filesystem races, failure behaviour | §4.2, §4.3; the 46-run matrix (5 paths times 10 kinds); safe staging; frozen gating | p02: R1 PASS, R2 PASS with findings (Part B), R3 FAIL (a regression), R4 FAIL (a NUL in the title), R5 **PASS** | **PASS** |
| 3 | G03: recovery and elapsed-time accounting, including overlapping pauses and untested recovery paths | §4.4; Reviewer fuzzers (400, 360, 100 and 50 random kill and outage sequences); real SIGKILL 14 of 14 (four runs, the last on `4f007d1`); EXP-0051 and EXP-0038 drills pass | g03-p01: R1 FAIL, R2 FAIL, R3 PASS, R4 **PASS** | **PASS**; F6 imprecision documented (§6.4) |
| 4 | G02: lineage-span accounting and missing-event handling, fail-closed | §4.5; 47 adversarial ledgers; both committed ledgers total unchanged; 12 of 12 real Cycle 05 results unchanged | g02: R1 FAIL, R2 PASS, R3 **PASS** | **PASS**; N7 is a founder decision (§7) |
| 5 | P01: correct misleading failed-session reporting; preserve history | §4.6; the dated correction note for `da8aa56` and `bf3ad7f` | g03-p01: R1 to R4; **PASS** at R4 | **PASS** |

**Required verification**

| # | Requirement | Evidence | Outcome |
|---|---|---|---|
| 6 | Preserve the Cycle 05 historical checkpoint | Tags `tbs-cycle-01` to `-05` and `dev/tbs-stabilization-cycle-05` unchanged, locally and on the remote; no historical file edited (§2; `history/`) | **PASS** |
| 7 | Clean, isolated development and review environments | A dedicated branch from the checkpoint. Reviewers worked on `git archive` copies plus `--no-hardlinks` clones and never wrote to the repository. Probes used temporary repositories with fake secrets only | **PASS** |
| 8 | Reproduce each defect before patching | `final/reproduce/summary.json`: 152 tests fail (95) or error (57) on `35a144b` and pass on `4f007d1` (recovery 34, agent files 38, gate isolation 30, ledger 25, frozen gating 16, failed sessions 9); 23 controls pass on both; 0 fail on the candidate | **PASS** |
| 9 | Adversarial negative controls after patching | `final/negative_controls.json`: C0 to C10 PASS; C11 RESIDUAL by design (it demonstrates §6.1). Mutant runs by the Reviewers: every protection mutant in place now is killed, except documented near-equivalents | **PASS** (one documented residual) |
| 10 | A trusted evaluator independent of the candidate's code and execution environment | The gates run from the trusted snapshot (`-I`, `cwd` the snapshot, no `PYTHON*`, empty cache prefix). Candidate code runs only in the sandboxed copy. The benchmark is scored by snapshot code from snapshot data | **PASS** for `evaluator_integrity`, `benchmark_non_regression`, `no_secrets` and `file_size`. `unit_tests`: residual (§6.1) |
| 11 | Re-run real crash and recovery exercises | `final/sigkill.json`: 14 of 14 on `4f007d1` (runner SIGKILLed with the agent alive, resumed, push failure, delivery) | **PASS** |
| 12 | Verify GitHub delivery and SHA | §9 | see §9 |
| 13 | A complete acceptance matrix with reproducible evidence | This table; §8 | **PASS** |
| 14 | Commit and push validated changes to a dedicated remediation branch | `dev/tbs-remediation-c05-1` (§9) | see §9 |
| 15 | The full suite | `final/full_plain_tail.txt`: 1765 tests, only `test_repo_manifest_matches_protected_files` fails (the pin). `final/full_sandboxed_tail.txt`: the same inside the gate sandbox (26 skipped: probes that need their own sandbox) | **PASS** (the pin failure is expected and PENDING) |

**Governance and the stop boundary**

| # | Requirement | Evidence | Outcome |
|---|---|---|---|
| 16 | No `gates pin`. Prepare the final protected set, hashes, provenance and registry rules | `governance/PIN_PROPOSAL_C05_1.md`: 8 files; manifest sha256 `c64bf11d6b72d7f1c92b4f50262b46bbed4fc324dd9d416830734e7b27dd7145`; P2 provenance; P3 registry | **DONE as a proposal; the pin is PENDING** |
| 17 | D1 to D8 not approved; Values 0.3 not promoted; research direction kept; preregistration pending | Untouched | **HELD** |
| 18 | No Cycle 06, no unattended long run, no confirmatory benchmark | None started; no runner started on the repository | **HELD** |
| 19 | Before any future run: the preflight's live sandbox probe (gates 1 and 8) | Not run; it needs real `claude -p` sessions | **UNKNOWN** (§6.5) |

Notes on review coverage:
- `gates/gates.py` and `gates/isolation.py` are unchanged since g08's R3 (`99f5ae1`). The one later gate change, `gates/__main__.py` in `354e111`, was checked in p02's R4 and R5 (its mutants were killed; the `pin` guard was read, not run).
- The ledger files are unchanged since g02's R3.
- `orchestrator/agent_files.py` and `orchestrator/gitops.py` are unchanged since p02's R5 (`bcc9c01`).
- The last runner change, `6d63047`, was checked in g03-p01's R4.

## 6. Residual limits (open, documented)

1. **`unit_tests` is not a security boundary.**
   - **What it now stops.** The token-tagged driver stops a printed fake summary and an early exit
     (controls C5, C6).
   - **What it cannot stop.** Candidate code shares the driver's process. Code that deliberately walks
     the stack to read the token, or patches `unittest`, can still forge a pass. Control C11 shows it
     working.
   - **Which verdicts hold.** Those a candidate cannot forge are `evaluator_integrity` and
     `benchmark_non_regression`; promotion reads only the benchmark.
   - **Optional hardening.** The g08 Reviewer proposed running the pinned `tests/test_gates.py` in its
     own sandboxed process, which would make that one file's verdict unforgeable. It was not done; its
     value is small, because integrity already proves those bytes.
2. **The benchmark data is readable by the candidate.** A session could hard-code answers to
   `elicitation_v1`. This predates Cycle 05.1. The held-out set and the Reviewers are the control.
3. **A usage-limit refusal that reports API time now stops the run** (`usage_unknown`) instead of
   backing off (g02 N7). This is fail-closed. Whether real refusals report API time is UNKNOWN: no
   usage-limit result is in the repository. A founder decision (§7).
4. **Accounting precision.** After a kill during gating, the gating time up to the kill is counted as
   paused, and so is a checkpoint run inside a backoff or usage pause (g03 F6, partial). This is
   imprecision, not double counting: active plus paused stays within the wall.
5. **Not re-run: the preflight's live sandbox probe** (gates 1 and 8: real `claude -p` sessions under
   the agent profile). This session could not start `claude`, so the agent-side Keychain helpers
   (sandbox F7) also remain UNKNOWN. This must run, supervised, before any future unattended run.
6. **A frozen tree is an unreferenced object until its commit.** A `git gc --prune` during a long
   outage could remove it; the resume would then fail closed (`stopped_error`).
7. **Large files.** A large file is committed if the gates pass, but the `file_size` gate already
   bounds changed files at 1 MB. In test mode (`trusted_snapshot` false) the gate export is in the
   shared temporary directory; real runs put it in the trusted directory.
8. **The sandbox depends on `sandbox-exec` (Seatbelt)**, which Apple marks deprecated but which works
   on macOS 15.8.1 here. On any other system the gates fail closed.
9. **A process that escapes its session** (with `setsid`) can still run during gating. It can no
   longer change what is committed (§4.3), but it can change the next session's working tree.

## 7. Decisions for the founder (all PENDING)

1. **The re-pin and its provenance:** `governance/PIN_PROPOSAL_C05_1.md`. P1 is the 8-file pin and
   its hashes; P2 is signed pin commits checked against an allowed-signers file outside the
   repository; P3 is an append-only, hash-chained pin registry.
2. **The usage-limit policy** of §6.3: either stop and need a person, as now, or accept a usage-limited
   result with an empty `modelUsage` as a complete zero.
3. **Whether to accept the `unit_tests` limit (§6.1)** as documented, or ask for the optional pinned-test
   process.
4. **A supervised preflight probe** (§6.5) before any future run, and the launchd login question
   from Cycle 05.
5. **Merging** `dev/tbs-remediation-c05-1`, and any next cycle (D-07). Still unapproved and untouched:
   D1 to D8, the Cycle 05 proposals' items, and any promotion (Values 0.3).

## 8. How to reproduce

From a clean checkout of the final commit, in a shell that is not a runner session:

```
env -u TBS_RUNNER_CHILD python3 -B -m unittest discover -s tests -t .          # all tests; only the pin test fails
env -u TBS_RUNNER_CHILD python3 -B research/experiments/C05_1/reproduce.py --candidate HEAD --out <dir>
env -u TBS_RUNNER_CHILD python3 -B research/experiments/C05_1/negative_controls.py --commit HEAD --json <file>
env -u TBS_RUNNER_CHILD python3 -B -m research.experiments.exp_0051_sigkill --json <file>
python3 -B research/experiments/C05_1/pin_values.py                             # what a pin would write; writes nothing
python3 -B -m orchestrator.usage_ledger totals orchestrator/token_ledger/usage-run-28617b6b.jsonl
```

The final runs, all on `4f007d1`, are in `research/experiments/C05_1/final/` (see its `README.md`).
Earlier runs are kept beside it as the record of each stage: `repro_base/` (drafts), `reproduce/`
(`126483a`), `negative_controls*.json` (`7f431a2`, `3cdbf34`) and `sigkill/` (`7f431a2`).

## 9. Delivery

Delivery happens in two steps, so that each push can be read back and recorded:

1. The commit that holds this report is pushed to `origin` as `dev/tbs-remediation-c05-1` (a new
   branch; no force, no other ref touched). The remote ref is then read back with
   `git ls-remote origin refs/heads/dev/tbs-remediation-c05-1` and compared with the local commit.
2. The read-back is recorded in `research/experiments/C05_1/delivery.md` and committed on top. That
   commit is pushed and read back the same way; its SHA is the branch's final SHA, and the session's
   closing message gives it.

To check either step yourself: `git ls-remote origin refs/heads/dev/tbs-remediation-c05-1` and
`git rev-parse dev/tbs-remediation-c05-1` must print the same SHA. Nothing was merged into `main`, and
no tag was created or moved.

## 10. Usage

- **This session's own token usage is UNKNOWN.** It was not measured, and no runner ledger covers an
  attended session.
- The harness's completion notices gave these Reviewer token figures:
  - round 1: g08 163,653 (an interim notice), g02 283,516, p02 203,266, g03-p01 445,414;
  - round 2: g08 262,407, p02 317,590, g02 403,155, g03-p01 646,526;
  - round 3: g02 425,706, g08 293,664, p02 406,720, g03-p01 704,547;
  - later rounds: p02 435,783 (R4) and 444,029 (R5), g03-p01 722,315 (R4).

  Whether a resumed agent's figure includes its earlier rounds is not known, so they are not added
  up.
- No paid API credentials were used.
