# Cycle 05 independent review

**Status: the reviews of the preflight deliverables are complete** (runner session 3, 2026-11-06,
06:51Z to 07:16Z). The cycle's own deliverables are reviewed later (§ Not yet reviewed). Outcomes are
PASS, FAIL or UNKNOWN with evidence (taskbook `docs/directives/v3.1-cycle05.md` §8). Each review's
full report, scripts and outputs are in its folder under `research/review/c05/`; this file collects
the outcomes and what follows from them.

**In short.** Of six reviews, three FAIL (ledger, runner, sandbox and trusted gates), two are UNKNOWN
(JavaScript and browser; values 0.3 follow-up) and one passes (the governance package and Linker
v2's correction). The FAILs rest on six high findings (ledger F4; runner F5; sandbox F1, F2, F3 and
F5), each with a reproduction. Session 3 re-ran the Reviewers' reproductions of ledger F4, runner F5,
sandbox F1 and F2, and the mechanism of sandbox F3 (a planted `.pyc` is imported instead of its
source) on its own clean copies and got the same output. The most serious: the trusted gates can be forged by files a
session may write (sandbox F1, F3), and gating runs agent-written code with the runner's
unsandboxed privileges (sandbox F2). None of the high findings was found to have affected this
run's results: the live ledger and EXP-0050 do not use the broken resume form, the live relaunch came
before the double-counting threshold, and no planted file was found in the working tree. Two lower
findings did occur live: runner F3 (sessions 1 and 2 committed and pushed as "verified progress") and
runner F4 (the first backoff pause recorded over gating time).

## How the reviews were run

- **Reviewers.** Fresh Agent-tool contexts started by runner session 3, one per topic, each with a
  brief written and hashed before it started (`research/review/c05/BRIEF_COMMON.md` and
  `research/review/c05/<topic>/BRIEF.md`; sha256 in `research/experiments/C05/session03/brief_hashes.txt`).
  The briefs name what to review and the checks to run. They do not give the Developer's conclusions
  beyond the reports under review.
- **Clean copies.** Each Reviewer extracted `git archive bf3ad7f` (HEAD of
  `dev/tbs-stabilization-cycle-05` when it started) into its own directory under `$TMPDIR` (the
  values follow-up archived the candidate commit `a6f6d64` instead and read the reports at
  `bf3ad7f`), plus a local clone where it needed history, and ran everything there. Reviewers write only their own
  review folder. They do not edit what they review, start subagents, use the network, or write to
  git or the runner's state.
- **Who wrote what.** The attended preflight session wrote everything under review; session 3
  wrote none of it. Session 3 wrote the briefs, this summary, the session record
  (`research/experiments/C05/session03/README.md`) with its re-runs and checks, runner patch proposal
  P01, and, after the reviews, the dated addenda to the reviewed reports.
- **Limits of independence.** The Reviewers are Claude models (the same model as the Developer)
  running inside the same Claude Code process as session 3, with their own contexts. This is process
  and context separation, not a different-model or human assessment (taskbook §8). A Reviewer's
  favourable opinion alone is never counted as PASS: every PASS below rests on commands the Reviewer
  ran and their printed output, recorded in its folder.
- **Runner and ledger code is write-protected for this run.** Defects found there are recorded with
  a reproduction and a proposed patch for the founder (`research/proposals/runner_patches/`), not fixed.

## Outcomes

| Topic | Gates | Reviewed | Report | Outcome |
|---|---|---|---|---|
| Usage ledger v2 and the historical reconciliation (EXP-0050) | G02 | `bf3ad7f` | `research/review/c05/ledger/REVIEW.md` | **FAIL** (one high finding, F4; EXP-0050 reproduces) |
| Runner v2 recovery and delivery (EXP-0051) | G03, G04 | `bf3ad7f` | `research/review/c05/runner/REVIEW.md` | **FAIL** (one high finding, F5; the real SIGKILL exercise could not be re-run: UNKNOWN) |
| Agent permissions, sandbox profile and probe, trusted gates | G08 | `bf3ad7f` | `research/review/c05/sandbox/REVIEW.md` | **FAIL** (four high findings: the trusted gates can be forged, and gating runs agent-written code unsandboxed) |
| JavaScript parity, packaging, browser smoke test | G06, G07 | `bf3ad7f` | `research/review/c05/js-browser/REVIEW.md` | **UNKNOWN** (JavaScript reproduces in full; the browser test could not be re-run here) |
| Governance package and Linker v2's registry correction | G08, G09 | `bf3ad7f` | `research/review/c05/governance/REVIEW.md` | **PASS** (three medium findings) |
| Values 0.3 (REV-0006 F1 fix), before launch | G05 | `a6f6d64` | `research/review/c05/values-0.3/REVIEW.md` | PASS, 5 findings (pre-launch review) |
| Values 0.3 follow-up: the records, taskbook §5 items, the promotion proposal | G05 | `a6f6d64`, reports at `bf3ad7f` | `research/review/c05/values-0.3-followup/REVIEW.md` | **UNKNOWN** (the fix holds; three pre-launch findings have no disposition; the protocol defines no input domain) |

## Usage ledger v2 and EXP-0050: FAIL

Reviewer report: `research/review/c05/ledger/REVIEW.md` (776 s, 56 tool uses, 164,897 tokens as the
Agent tool reported them). Checks: L1 categories PASS; L2 properties **FAIL** (seven of eight
correct and tested; resume handling broken, F4); L3 the ten required test cases PASS (29 of 29
ledger tests and 2 of 2 fail-closed runner tests); L4 negative controls PASS (12 of 14 mutants
caught; the two survivors are F5 and F6); L5 fail-closed budget PASS for the runner as configured
(stop policy, charge 0), with F4 as the caveat; L6 EXP-0050 PASS (re-running the record's builder
gave the same sha256; the Reviewer's own recount matched 67 of 67 sessions); L7 the live run PASS;
L8 report claims **FAIL** (24 reproduced, 2 not supported by the file they cite, 4 UNKNOWN, none
found false).

Findings (Reviewer's ids):

- **F4 (high).** A usage report that covers a whole lineage (`usage_span: lineage`) hides every
  other invocation of that lineage, including a resume that is still open and a resume's own later
  report (`usage_ledger.py:314-315`). The totals then say complete and `budget_decision` allows
  dispatch, which breaks the fail-closed rule and "resume usage is included" (taskbook §3) for the
  resume form the module defines. Session 3 re-ran the Reviewer's reproduction on its own
  `git archive bf3ad7f` copy and got the same output (R1: `complete=True open_items=0
  may_dispatch=True`; the control without the span: `may_dispatch=False`;
  `research/experiments/C05/session03/verify_ledger_F4.out`). **Impact on this run: none found.** A
  search of `orchestrator/`, `research/`, `tbs/` and `gates/` (`usage_span|"lineage"`) finds no
  caller that writes `usage_span="lineage"` outside the Reviewer's script; the runner's events use
  the default `invocation`. The defect matters as soon as anything writes lineage spans.
- **F5 (medium).** No test covers the runner's `started` event or its no-result `unknown` path:
  deleting the `started` event leaves the 31 ledger and fail-closed tests passing (the Reviewer ran
  those; a search found no other test that reads the runner's open items).
- **F8 (medium).** Three sandbox-probe token figures in `reports/TOKEN_LEDGER_AUDIT.md` (196,410,
  152,124 and 56,901) are not in the file they cite (`research/experiments/EXP-0051/sandbox_probe.json`),
  whose only committed version is a later run (178,785, 133,206 and 58,201). The equalities the report
  draws from them still hold in that run.
- Low: F1 (an empty `modelUsage` books a complete 0 even when the result reports API time and
  turns); F2 (each session's prompt counts the session itself as an open item, so the "lower bound"
  note carries no signal); F3 (a repeated `event_id` with different content is dropped as a duplicate
  with no conflict recorded); F6 (`fsync` untested; only process crashes are); F7 (re-running
  EXP-0050 now counts 2,610 experiment calls instead of 2,605, because it picks up EXP-0051).

Proposed fixes are in the Reviewer's report, one per finding. The ledger code is write-protected for
this run, so none is applied (PENDING the founder).

## Runner v2 recovery and delivery: FAIL

Reviewer report: `research/review/c05/runner/REVIEW.md` (937 s, 61 tool uses, 197,891 tokens).
All eight defects (R1 to R5, E6, E7, E9) are repaired in the code, and every cited source line
matches. Checks:

- **U1 defects: FAIL.** Removing each repair in its own copy: 10 of 12 mutants made the tests fail.
  Two survived: the R4 reattach (a restarted runner waiting for a still-running agent) and the R2
  retry of failed tag pushes (F6, F7).
- **U2 the eleven properties: FAIL.** Property 6 (active and paused time kept apart) fails (F5);
  property 4 (no duplicate execution after a restart) is UNKNOWN; the other nine pass.
- **U3 real SIGKILL: UNKNOWN.** The exercise refuses to run inside a runner-managed session
  (`TBS_RUNNER_CHILD=1`, exit 2), and the Reviewer did not get around that. Its code and recorded
  result point to a real kill of a real runner process, but it was not reproduced.
- **U4 push failure: PASS** for the branch; the tag retry is untested (F7).
- **U5 restart and time: FAIL.** The window holds and no next cycle starts; paused time is wrong
  after some restarts (F5).
- **U6 the live run: FAIL.** Backoff, pause records, the graceful stop and the resume were correct,
  but F3 applies.
- **U7 audit claims: FAIL.** Most claims reproduce; F1 and F2 are wrong.

Findings:

- **F5 (high).** Paused time is counted twice when a runner outage overlaps a recorded backoff
  pause: `_record_outage` (`runner.py:462-471`) adds a `runner_not_running` pause from the last
  activity regardless of the pauses already recorded, and `cycle_accounting` (`:364-371`) sums the
  intervals. After a stop or kill during a failure or usage-limit backoff, with a restart more than
  `heartbeat_gap_seconds` (600 s) later, active plus paused time exceeds the wall-clock time. The
  live run escaped this only because the relaunch came 133 s after the stop. Session 3 re-ran the
  Reviewer's reproduction on its own `git archive bf3ad7f` copy and got the same lines: `wall 5402s
  active 3602s paused (sum) 3300s paused (union) 1800s`, `active + paused <= wall: False`
  (`research/experiments/C05/session03/verify_runner_F3_F5.out`).
- **F3 (medium).** A session that fails is still gated and committed as "verified progress", and
  counted as committed: the live sessions 1 and 2 (`da8aa56`, `bf3ad7f`, ledger rows only, each gated
  for about 5.5 minutes and pushed). The cycle report's line from `runner.py:1140` will count them
  among the sessions "committed after passing gates". The same reproduction run gave 4 failed
  sessions, 4 "verified progress" commits holding only ledger files, and the report line "Sessions:
  4 (4 committed after passing gates)". The title part is also runner patch proposal P01, which
  session 3 had prepared from the preflight session's handoff before this report arrived
  (`research/proposals/runner_patches/P01-failed-session-title/`); the Reviewer's proposed fix goes
  further (skip the gates for a failed session that changed only the ledgers, and count only `ok`
  sessions in the report).
- **F1 (medium).** `reports/RUNNER_RECOVERY_AUDIT.md` gives SIGKILL run 2 as 05:55:01Z to 05:59:01Z
  with 206.6 s active; the only committed `research/experiments/EXP-0051/sigkill.json` records
  06:04:26Z to 06:08:26Z and 206.5 s.
- **F6 (medium).** No test covers R4's reattach: all 55 named tests pass with it disabled.
- **F7 (medium).** No test covers R2's tag retry; the delivery test never checks the tag on the remote.
- Low: F2 (the claim that the recorded code hashes "equal 1837fa6's" holds for 13 of 14 files;
  `supervisor.py` matches `b0d4cd6`); F4 (a failure-backoff pause is recorded over time the runner
  spends gating: live, the 300 s pause 06:28:33Z to 06:33:33Z lay inside the gating that ended at
  06:34:02Z, so it did not delay session 2); F8 (a kill between starting the watchdog and saving its
  pid leaves a running agent that the restarted runner does not wait for; reproduced, though the
  script's positive control was blocked by the sandbox's `ps` refusal).

Proposed fixes for each are in the Reviewer's report. Runner code is write-protected for this run:
all are PENDING the founder (`research/proposals/runner_patches/README.md`).

## Agent permissions, sandbox and trusted gates: FAIL

Reviewer report: `research/review/c05/sandbox/REVIEW.md` (1,398 s, 100 tool uses, 221,274 tokens).
In every live probe the agent's own Bash sandbox held. But the trusted gates can be forged from
files a session is allowed to write, and code a session writes later runs unsandboxed when the
runner gates it.

- **S1 prohibitions: FAIL.** Blanket bypasses are absent (PASS). Each other prohibition is stopped
  for the agent's own Bash but not for agent-written code that the runner later runs (F2); trusted
  evaluation can be bypassed (F1, F3); Keychain access was not tested (UNKNOWN).
- **S2 live negative controls: PASS.** The live `agent_settings.json` is byte-identical to what
  `sandbox.py` generates; creating a new file failed with EPERM in all 5 protected directories;
  `github.com:443` was refused (403); `ls -d ~/.ssh` and `claude --version` were refused before running.
- **S3 the recorded probe: PASS, with gaps.** Its sessions were real (`claude -p`, CLI 2.1.319,
  transcripts exist); "same profile as the runner's: True" holds in the Reviewer's full comparison,
  but the preflight check behind it is partial (F9); coverage gaps F6 and F7.
- **S4 trusted gates: FAIL.** The snapshot tests reproduce (15 OK) and both runner mutants fail them;
  in a clone at `bf3ad7f`, `gates check` passes all 5 gates; a changed `gates/gates.py` fails
  integrity. But a session can change what the gates report (F1 to F4).
- **S5 report claims: FAIL.** The probe window, cost and token numbers in
  `reports/RUNNER_RECOVERY_AUDIT.md` and the EXP-0051 record belong to an earlier run than the
  committed file (F5); the audit's "Remaining limits" (§4) omit F1 to F4.

Findings:

- **F1 (high).** A `json.py` at the repository root runs inside the trusted gate process (`python -c`
  with `cwd` = the repository puts the repository first on `sys.path`, and the snippet imports `json`
  before it adds the snapshot; `runner.py:85-87`, `:908-910`). In the reproduction it made
  `Runner._trusted_gates` report all 5 gates as passed on a tree whose `gates/gates.py` had been
  changed. Session 3 re-ran the Reviewer's script on its own `git archive bf3ad7f` copy and got the
  same lines: `A honest gate_integrity on the mutant tree: False changed: ['gates/gates.py']`, then
  `A Runner._trusted_gates on the same tree: passed = True | evaluator_integrity=pass, ...`,
  `A details: ['forged by json.py']` (`research/experiments/C05/session03/verify_sandbox_F1_F3.out`).
- **F2 (high).** The `unit_tests` gate runs the working tree's `tests/` and the benchmark gate imports
  the working tree's `tbs/`, in a plain subprocess of the runner, which has no sandbox and can push
  to `origin`; for TBS handoffs the runner also imports `tbs.composer` from the working tree into its
  own process. So a session can put a push, a credential read, a write to `gates/` or the ledger, or
  a nested `claude` into a test module, and the runner runs it after the session. The same run of
  the script printed `B gate_tests: True ... marker written by the agent's test: True`.
- **F3 (high).** `__pycache__` folders (including `orchestrator/__pycache__/`) are writable by the
  agent, and CPython loads a `.pyc` whose header carries the source's mtime and size. A planted
  `.pyc` passed integrity and made the benchmark gate report f1 = 1.0 on a copy of the real tree.
  The same run printed `C source says 'source'; import printed: planted`.
- **F5 (high under the brief's "a report claim is false" rule; no verdict is affected).** The probe's
  token, cost and time figures in `reports/RUNNER_RECOVERY_AUDIT.md` and
  `research/experiments/EXP-0051-runner-recovery.md` (622,950 tokens, 05:57Z, USD 0.23) belong to an
  earlier run than the committed `sandbox_probe.json` (178,785 tokens, 06:13Z, USD 0.194). All 20
  PASS verdicts are unaffected. (The ledger Reviewer's F8 is a mismatch of the same kind in
  `reports/TOKEN_LEDGER_AUDIT.md`, whose figures come from a still earlier probe run, at 05:07Z.)
- **F4 (medium).** `unit_tests` passes on exit status alone: `os._exit(0)` in `tests/__init__.py`
  passes it with zero tests run.
- **F7 (medium).** The probe did not test the Keychain credential helpers, a `claude` started
  indirectly, the Edit tool, writes outside the tree with the file tools, project configuration, or
  a push to the real remote.
- Low: F6 (the probe's recorded commit `1837fa6` is not the code that ran); F8 (the git deny rules
  match command prefixes only, so the `.git` write denial and the network block are the real
  barriers; session 3 saw the same in a temporary repository, `research/experiments/C05/session03/README.md`
  §2); F9 (the preflight's profile comparison ignores the read-deny list and the file-tool rules).

**Session 3's check of the real tree (not part of the review).** Because F1 and F3 would let a session
forge the gates of this very run, session 3 checked the working tree at 07:17Z
(`research/experiments/C05/session03/pyc_and_shadow_check.py`, `.out`): no root-level file shadows a
standard-library module (root-level Python names: `gates`, `orchestrator`, `research`, `tbs`,
`tests`), and of 314 cached `.pyc` files, 0 hold code that differs from a fresh compile of their
source under a header Python would accept (3 are stale caches that Python would recompile). A
positive control on a copy with a planted `.pyc` and a root `json.py` flagged both
(`pyc_check_control.py`, `.out`). `git status` showed no change under `tests/`, `tbs/`,
`research/benchmarks/`, `gates/` or `orchestrator/` other than the runner's own ledger
(`gated_paths_status.txt`). So no planted file was found in this run at 07:18Z; the defect remains
open until the founder changes the runner and gates.

## Values 0.3 follow-up: UNKNOWN

Reviewer report: `research/review/c05/values-0.3-followup/REVIEW.md` (891 s, 87 tool uses, 168,151
tokens). The fix holds and no finding is high. The Reviewer notes that the disposition rule it
failed (V2) comes from the topic brief, not the taskbook, so it did not treat it as mandatory; read
as mandatory, the verdict would be FAIL.

- **V1 provenance: PASS.** Both `candidate/values-0.3-f1` refs point at `a6f6d64`; it is not an
  ancestor of `dev`, `origin/dev` or `origin/main`; values 0.2's file is the same at `85dbf86`,
  `a6f6d64` and `bf3ad7f`. GitHub itself was not checked (no network).
- **V2 findings carried over: FAIL.** Severities match and nothing is softened, but only F1 and F2 go
  to the founder (§9); F3, F4 and F5 appear only as table rows, with no disposition.
- **V3 taskbook §5: UNKNOWN.** Original inputs preserved, the pre-fix output reproduced byte for
  byte, every §5 input class has a named test, and compression was re-measured (x0.6844 characters)
  with the 22% records unchanged: all PASS. The valid input domain: UNKNOWN, because the protocol
  does not define one (F2).
- **V4 promotion proposal: PASS.** PENDING, needs a separate founder decision, promotes nothing, and
  says values 0.2 stays not approved (D-02).
- **V5 tests: PASS.** The two new modules: 31 tests OK; three mutants of the fix were each caught
  (139, 67 and 56 failures).
- **V6 report claims: UNKNOWN.** No number found wrong; most reproduce, including 1,416 tests and all
  5 gates; six claims could not be checked here. The permission system refused `git checkout` in the
  Reviewer's own clone, so those checks ran without it.

Findings: **F2 (medium)**: the report says "the protocol allows every string in keys and values (§2
and §7.2)", but §2 covers only ids, scope paths and versions and §7.2 rejects lone surrogates; the
taskbook requires the protocol to define the valid input domain, and it does not. Low: F1 (F3 to F5
of the pre-launch review have no disposition, and F4's overclaiming docstring is still in the
frozen file, `render02_values_0_3.py:44-46`, without the report saying so); F3 (the re-measured
packets never differ from 0.2, so the escape cost does not show; on the 60 that differ the Reviewer
measured +300 characters, x1.0116); F4 (wording: "one decision is the founder's", but §9 lists
four); F5 (on `dev`, values 0.2's registry entry still says "PROPOSED FOR PROMOTION", and `pool.json`
never mentions D-02).

## JavaScript and browser evidence: UNKNOWN

Reviewer report: `research/review/c05/js-browser/REVIEW.md` (1,008 s, 84 tool uses, 186,295 tokens).

- **J1 Node: PASS.** The Node binary the report used is not on `PATH`; it is in the preflight
  session's scratch folder (`.../scratchpad/node/node-v24.22.2-darwin-x64/bin/node`). It prints
  v24.22.2, its sha256 matches the report, the parity test prints `det_v2p parity: 415/415 equal`, and
  the opt-in Python test passes (15 tests OK).
- **J2 jsc: PASS.** 415/415, and the opt-in test passes (15 tests OK).
- **J3 the test is meaningful: PASS, with F1 and F2.** It compares each case's output with the
  stored Python output; breaking the JS port fails the run (377/415) and the Python test (exit 1).
- **J4 packaging: PASS.** Two builds are byte-identical with the reported sha256 `e9be8ad5…`; the
  manifest is Manifest V3 with only `activeTab` and `scripting`, both needed; stray files are not
  packed; a missing reference is an error.
- **J5a the browser record: PASS.** A real Chrome 156 (headless) loaded the packaged extension and
  all 7 steps passed. Approximations: the action was started by a protocol command
  (`Extensions.triggerAction`), not a toolbar click or the real shortcut; the extension was loaded
  through the protocol, not the Load unpacked dialog; typing went through protocol input commands;
  no screenshot was taken; the disable toggle was clicked by script.
- **J5b re-run: UNKNOWN.** Chrome quit at startup (exit 21): the sandbox blocked its single-instance
  socket folder, its crash reporter and writes to the owner's Chrome crash folder. Not worked around.
- **J6 report claims: UNKNOWN.** Of 35 claims, 25 reproduce or match the record, 4 are imprecise and
  6 cannot be fully checked offline; none is false in substance. The crash-dump incident matches in
  every checked detail (dump file, 845,120 bytes, written 05:08:13Z, marked uploaded at 05:08:14Z;
  only the file's attributes were read).

Findings:

- **F1 (medium).** The committed 415-case parity fixture misses 5 of 8 one-line mutants of
  `extension/det_v2p.js` (span overlap, limit window, `vagueQuantified` look-back, `%` as a quantity,
  the "better yet" exception). All 5 are caught by a 6,014-case set built with the same generators,
  on which the unmutated port scores 6014/6014. So parity holds on fresh cases too, but the committed
  fixture alone could not catch regressions in those rules.
- **F7 (medium).** The `--disable-breakpad --disable-crash-reporter` flags do not keep Chrome away
  from the owner's crash folder, which still has uploads on. Re-running the documented smoke command
  outside a sandbox could upload a crash report again. **For the founder**, with the open question of
  the dump already uploaded.
- Low: F2 (the parity script exits 0 even when cases differ; the Python wrapper does fail); F3
  ("76,170 bytes" is the total of the six files, the zip is 76,790 bytes); F4 (the step-1 permission
  summary leaves out `hostAccess: "ON_ALL_SITES"`); F5 (the "no other URLs" statement leaves out 9
  `data:` URLs and one Chrome built-in extension, none external); F6 (the step-7 event list leaves
  out the recorded focus and blur events).

## Governance package and Linker v2's registry correction: PASS

Reviewer report: `research/review/c05/governance/REVIEW.md` (896 s, 79 tool uses, 202,186 tokens).
Checks, all PASS on commands the Reviewer ran in clean copies of `bf3ad7f`:

- **G1** all 33 D1-D8 quotes are verbatim (at `bf3ad7f` and at `85dbf86`); all eight items have the
  six fields of taskbook §7 and an empty founder line; nothing is presented as approved.
- **G2** the pin description matches `gates/__main__.py` and `gates/gates.py`; all 53 listed sha256
  values recompute; an in-memory re-pin gives identical bytes. `gates pin` was not run.
- **G3** the inventory's `--check` exits 0; the Reviewer's own recompute of 236 hash entries finds 0
  mismatches; the 68 data files, the gate list and the 17-record registration history match.
- **G4** `research/candidates/pool.json` changed append-only (`scored` and `rejected` added, earlier
  steps unchanged); AUDIT-0001 has the six items of taskbook §9 and its numbers equal `q9_haiku`; no
  EXP-0044 or EXP-0045 file changed since `dde1634`.
- **G5** all 69 Cycle 05 hits for approval wording were read; none presents D1 to D8, a pin, a
  promotion or a plan as approved.
- **G6** `research.pool check`: "ok: 8 candidates, 0 problems"; `research.frozen check`: "ok: 240
  entries, 0 problems"; planted faults make both fail.

Findings:

- **F1 (medium).** `governance/PIN_PROPOSAL_C05.md` and `GATES_AND_DATA_INVENTORY.md` describe the
  runner as it was at `85dbf86`. At `bf3ad7f` the runner block they cite does not exist, and the
  loopholes they list as L1, L2, L4 and L5 cite code that is gone or changed (the runner now gates
  from a trusted snapshot), so the founder cannot tell which loopholes are still open.
- **F4 (medium).** The pin proposal implies that the manifest's only commit, `a962713`, is unsigned.
  It carries an SSH signature by a key git cannot verify (no allowed-signers file is set up). So a
  signature alone cannot show that the founder made a pin commit, which is the premise of the
  proposal's mitigation M4.
- **F5 (medium).** `research.pool check` still passes when linker v2's rejection is removed, or
  replaced by `promoted` with any approval text. Only tests outside the pinned set catch this, and
  the proposal suggests no append-only rule for the pool.
- Low: F2 (the three packages never use the word PENDING; the status appears only in
  `reports/CYCLE_05_STABILIZATION.md`); F3 (the D5 and D8 quotes leave out parts of their spec rows
  without marking the cut; D5 drops the draft's stated reasons); F6 (the AUDIT-0001 test edit runs
  `git show d8d98a7`, so 13 tests error in a copy without git history; the gate is unaffected).

The governance files are not write-protected, so F1 to F3 can be answered in this cycle with a
dated addendum to each package (never by rewriting the reviewed text). F4 and F5 are for the
founder: how a pin commit is to be authenticated, and whether the pool gets an append-only check
inside the pinned gates.

## What follows

- **For the acceptance matrix** (`reports/CYCLE_05_STABILIZATION.md`): G02 and G08 cannot be PASS
  after these reviews; G03 is FAIL on state validation (runner F5) with the real-kill exercise not
  reproducible inside the run (U3 UNKNOWN); G04 holds for the branch (U4 PASS) with the tag retry
  untested; G06 is reproduced; G07's automated headless steps are reviewed from the record but not
  re-run.
- **For the founder (PENDING), before any further long autonomous run:** the trusted-gate defects
  (sandbox F1 to F4), the runner's time accounting (runner F5) and failed-session handling (runner F3,
  patch P01), the ledger's lineage-span form (ledger F4), the untested repairs (runner F6, F7; ledger
  F5), and the Chrome crash-folder risk (js-browser F7). Index with proposed fixes:
  `research/proposals/runner_patches/README.md`. Runner, ledger and gate code is write-protected for
  this run, so none of these can be fixed in Cycle 05.
- **Answerable in this cycle (records, not protected code).** Done by session 3, as dated addenda at
  the end of each report (the reviewed text unchanged): the Reviewer decisions, push status and the
  figure corrections in `reports/TOKEN_LEDGER_AUDIT.md` (ledger F8), `reports/RUNNER_RECOVERY_AUDIT.md`
  (runner F1, F2; sandbox F5; the missing sandbox limits), `reports/JS_BROWSER_VALIDATION.md` and
  `reports/VALUES_02_SECURITY_REVIEW.md` (dispositions for pre-launch F3 to F5; follow-up F2). Session
  3 checked the corrected figures against the committed result files
  (`research/experiments/C05/session03/record_figures_check.out`) and the protocol sections behind
  follow-up F2. Also done: addenda to the governance package (governance F1 to F3): a PENDING status
  line in each of the three packages, each loophole's status at `bf3ad7f` in
  `governance/PIN_PROPOSAL_C05.md`, and the full D5 and D8 rows in `governance/PROTOCOL_D1_D8_REVIEW.md`.
  That status table also records that runner v2 implemented the trusted snapshot without the
  `python3 -I` the inventory's G5 asked for, which is the opening sandbox F1 uses. Still open: a pool
  step recording D-02 for values 0.2 (values follow-up F5).
- **Reproducibility note.** The Node.js binary behind G06 is not installed on the machine; it sits in
  the preflight session's temporary scratch folder (js-browser J1), which may be cleaned up.

## Fact-check of this summary and the addenda

A fresh checker (brief `research/review/c05/session03-factcheck/BRIEF.md`, hashed before it started)
checked about 230 statements in this file, the seven addenda and the session-3 sections of the cycle
report against the Reviewers' reports and outputs, from 07:31Z to about 07:38Z. It found nine
problems: an overbroad "none affected this run" (K1), a test count (K2), three misattributions of
the probe-figure mismatches (K3 to K5), an incomplete list of line references (K6), a wrong section
name (K7), who wrote what (K8), and which commit one Reviewer archived (K9). None read as a founder approval, and every addendum only adds lines.
Session 3 applied all nine corrections. Findings: `research/review/c05/session03-factcheck/FINDINGS.md`
(saved by session 3 from the checker's reply, because the checker's own Write call was refused).

## Not yet reviewed

- The cycle's own deliverables, once written: `reports/RESEARCH_INTEGRITY_RECONCILIATION.md`,
  `research/proposals/CONTEXT_SELECTION_VNEXT.md`, `research/proposals/BENCHMARK_VNEXT_PREREGISTRATION.md`
  and the benchmark infrastructure (phase independent_review, from 13:04:01Z).
- Runner patch P01 (a Developer proposal by session 3).

## Note, 2026-11-06 (added by runner session 4; the text above is unchanged)

- The item "Still open" above (line 372) is done: values 0.2's registry entry records D-02 in an
  appended note, with no status step (`research/candidates/AUDIT-0002-values-0.2.md`).
- Written by session 4 and **not yet reviewed**: `reports/RESEARCH_INTEGRITY_RECONCILIATION.md` and
  `research/proposals/CONTEXT_SELECTION_VNEXT.md` (both fact-checked by fresh contexts,
  `research/review/c05/session04-factcheck*/`), and AUDIT-0002. They join the list above for the
  independent_review phase.
