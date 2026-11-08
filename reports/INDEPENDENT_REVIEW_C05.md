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

## Review phase: the cycle's own deliverables and P01 (added by runner session 8, 2026-11-06; the text above is unchanged)

This section adds four reviews to the ones above. They review what sessions 3 to 7 wrote, at commit
`1087174`. Session 8 started them just before 12:10:15Z, the first time one of them printed. That was before the independent_review phase
began (13:04:01Z), because everything they review was already committed. Commands and checks:
`research/experiments/C05/session08/README.md`.

### How they were run

- **Reviewers.** There were four fresh Agent-tool contexts (general-purpose, the session's model),
  started in one message just before 12:10:33Z, with a deadline of 13:00Z. All four replied by
  about 12:32Z. Their last printed times were 12:24:39Z to 12:29:26Z.
- **Briefs.** Runner session 7 drafted them and session 8 made them final:
  - the status lines name the commit;
  - the common brief gained a reading rule and a length note.

  All five were hashed at 12:09:52Z (`research/experiments/C05/session08/brief_hashes.txt`). Each
  Reviewer printed both of its hashes first, and each matched (§2 of each report).
- **What they reviewed.** Commit `1087174e75b08dc759ee4a251197a4d83638cd46`, HEAD of
  `dev/tbs-stabilization-cycle-05` (session 7's commit). Each Reviewer had its own `git archive` copy
  in `/tmp/claude-501/s08rev-<topic>/tree`. Session 8 checked each copy against the commit's 1,226
  blobs, with none missing, different or extra, and each Reviewer checked its copy again.
- **Reading rule.** No Reviewer read the development checks of the work under review
  (`research/review/c05/session0*`) before its own checks were done, and none read the session
  handoffs. Two read development checks afterwards, only to verify citations of them: `proposals`
  three files and `integrity` six sources. Each says so.
- **Who wrote what.** Sessions 3 to 7 wrote the work under review. Session 8 wrote none of it. It
  wrote the final briefs, this section and its session record.
- **Limits of independence.** As above: the same model, in the same Claude Code process, with
  separate contexts. A favourable opinion alone is never PASS; every PASS below rests on commands the
  Reviewer ran.
- **The reports.**
  - Session 8 saved each final reply verbatim as `research/review/c05/<topic>/REVIEW.md`.
  - It restored `<`, `>` and `&`, which arrive escaped. It wrote one literal backslash (in
    `vnext-infra` F8) through Python.
  - It copied the scratch files each Reviewer named into the topic folder, with their sha256 in
    `research/experiments/C05/session08/evidence_<topic>.txt`.
  - It did not copy the six mutated copies of `pool.json` that `integrity` made, because they are
    generated data. Their sha256 are recorded instead.

### Outcomes

| Topic | Gates | Reviewed | Report | Outcome |
|---|---|---|---|---|
| The registry correction (AUDIT-0002) and the integrity reconciliation | G01, G09 | `1087174` | `research/review/c05/integrity/REVIEW.md` | **PASS** (nine low findings) |
| The context selection proposal and the benchmark preregistration | G10 | `1087174` | `research/review/c05/proposals/REVIEW.md` | **PASS**, and G10 **PASS** (one medium finding, F5; nine low) |
| The vNext benchmark infrastructure | G10 (its infrastructure) | `1087174` | `research/review/c05/vnext-infra/REVIEW.md` | **FAIL**: no high finding, but the C/D identity rule fails at the delivered text (F1, F2, medium); F6, also medium, concerns arm A; five low |
| Runner patch proposal P01 | G03, G04 (the commit title only) | `1087174` | `research/review/c05/p01/REVIEW.md` | **UNKNOWN** (one medium finding, F1; three low) |

### The registry correction and the reconciliation: PASS

- **What holds.** Every check, I1 to I8, passes.
  - **The pool change is append-only.** One old line gained a trailing comma, and one line was
    added. The record's append-only script catches all six of the Reviewer's mutants: deleting or
    editing earlier items, a history step, a status without a step, and the new note.
  - **The hashes match**, and AUDIT-0002's D-02 quotation is verbatim from the taskbook.
  - **The rows.** All 14 H rows and all 14 C rows match their cited lines and corrections.
    `token_figures.py` re-runs byte for byte.
  - **The ten §14 fields** are present.
  - **Nothing only proposed is called approved.**
  - **For G01.** Since `dde1634`, nothing changed in the first run's reports, in EXP-0044's 65
    files, in the frozen registry, or in the pool's earlier steps. Only linker_v2's `status` field
    changed in place, from `preregistered` to `rejected`; `research/pool.py` requires it to equal
    the last step. The 10 modified files (371 added, 0 deleted) are all named in the cycle report's
    G01 row.
- **Low findings.**
  - F1: the pool check needs git history; in a `git archive` copy its 17 git checks fail.
  - F2: no repeatable check protects AUDIT-0002's note. The pool check and the record's 107 tests
    pass with the note deleted (the cause is governance F5).
  - F3: the D-02 quotation is credited to two sources, but it is verbatim from only one.
  - F4: the launch authorization's provenance is `docs/directives/v3.1-cycle05-launch.md`, not the
    founder decisions file.
  - F5: one first-run total (FINAL:286-288) has no row. Its 35.3% would read 35.4% with session
    38's lost call.
  - F6: §3's "not written yet" bullet is stale.
  - F7: fields 2 and 6 claim more than the rows give.
  - F8: `token_figures.py` checks that a figure is on its line, not that it is in its cell.
  - F9: the preflight commit `16afd47` reworded two first-run sentences of `extension/INSTALL.md` in
    place, one without a marker. It is an instructions file, not a run record, so whether rule 7
    covers it is the founder's call.

### The proposals: PASS, and G10 PASS

- **What holds.** Every check, R1 to R7, passes.
  - **The statistics.** `sample_size.py` re-runs byte for byte.
    - The Reviewer computed its own exact noncentral t and exact TOST powers. No quoted power is
      higher than its exact value by more than 0.004, as §5.2 says. Two quoted powers are lower,
      by 0.0041 and 0.0055 (its R3b).
    - The exact Bonferroni n at SD 0.25 is 62, as quoted.
  - **The code.** All 8 hashes in the preregistration's §9 tables match. The two modules' 116 tests
    pass, and the mutation check leaves 1 survivor of 35.
  - **The citations.** Every cited line and quotation it checked is right, except one attribution
    (F10).
- **G10.** "This review was carried out from the commit alone. Every figure reproduces from a
  committed script over committed records." The Reviewer names blockers for registration, not for
  G10: preregistration §10 items 1 to 7 must be built and reviewed, and F5 should be settled before
  the prompts are frozen. Its verdict adds that all of its findings, F5 and the nine low ones,
  "should be fixed before registration".
- **F5 (medium).** Nothing anchors the quality of arm B's summarizer prompt, though B is H1's
  comparator and those who write it also designed C. Proposed: use the arm-5 digest writer's prompt
  from EXP-0034 and EXP-0044 with only the word target added, or have the prompt written and
  reviewed by a context that did not design the selector.
- **Low findings.**
  - F1: session 6's record describes its first version without a marker.
  - F2: H2's power at the design-point SD (0.326) is not stated.
  - F3: the call counts leave out B's re-prompt.
  - F4: arm B alone lacks the frozen intent, and no default is proposed.
  - F6: some choices are not itemised for the founder.
  - F7: the renderings are overstated, and taskbook line 762 is not restated.
  - F8: the coverage check is optional.
  - F9: two cells of §5.2's table are not the exact smallest n.
  - F10: a bound is cited to a line that does not hold it.

### The infrastructure: FAIL

- **What holds.**
  - **Tests and arm texts.** The tests pass (V1, 116 OK), and the C and D texts must equal the
    canonical renderings byte for byte (V2a).
  - **Arm C.** Its domain and parser hold (V3a).
  - **The frozen intent (V4).** Seven differing intents and an NFD twin all raise `HarnessDefect`.
  - **The digest (V5).** It matches its pinned value, is the same over 5,040 fact orders, and is the
    same under Python 3.9.6.
  - **The assignment and its verifier (V6).** Deterministic across versions and balanced. All 18
    tamperings and another seed's record are found.
  - **The manifests (V7).**
  - **The constraints (V9).** No model calls, no reads of benchmark data, the standard library
    only, and every docstring command runs.
- **Why FAIL.** Taskbook §11 requires arm D to carry "Exactly the same selected information" as arm
  C. Two medium findings break that at the text the receiver reads.
  - **F1: the identity check never reads back arm D's delivered markdown.** It reads D's facts from
    the packet JSON, and compares the markdown with a second call of the same renderer. Five
    renderer faults all gave identity PASS: lost role, certainty or status lines, a lost Clarify
    section, and a changed date. The tests share the blind spot (mutant R2), and four statements in
    the code and the proposals overclaim the check.
  - **F2: a legal statement can forge lines in arm D's markdown.** A statement written as a markdown
    heading gave 8 headings for 7 facts, with identity PASS. The preregistration discloses this as
    founder decision 18 and as a known limit, but the tests assert PASS for such statements.
- **F6 (medium): arm A's document ids are not checked.** They come from file names and are not
  checked against the text domain, so a file name with line breaks forges lines in arm A. Arm A also
  drops each document's trailing newlines.
- **Low findings.**
  - F3: an invalid task id is a `SelectionFailure`, not the `HarnessDefect` that §3 describes.
  - F4: two gaps in the `manifest` CLI.
  - F5: 4 of 30 mutants survive. M8, M18 and R2 are not equivalent; M10 is probably equivalent,
    but that is not proven.
  - F7: validity depends on the Python version's Unicode database.
  - F8: combining marks count as token boundaries.

### P01: UNKNOWN

- **What holds.**
  - **The defect is real**, in the code (`orchestrator/runner.py:961`) and in the runner's records.
    Sessions 1 and 2 exited 1, passed the gates, and were committed as "verified progress".
  - **The patch applies cleanly**, and `make_patch.py` rebuilds it byte for byte from `bf3ad7f` and
    from `1087174`.
  - **Its test** fails without the patch, passes with it, and is kept out of `tests/`.
  - **The runner's tests.** Its 56 module tests pass on the patched clone.
  - **The replay.** On the live records it gives the README's title.
- **F1 (medium): a leftover title.** A `commit_message.txt` left by a session whose gates failed
  becomes the title of a later failed session that wrote none. The probe gives the same title,
  patched and unpatched. So the README's "When the agent wrote no `commit_message.txt`, a session
  whose record says `ok: False` gets a title that says what happened" does not hold in that state.
  Proposed fix: tie the title to its session. Read and remove the file when the session is collected,
  and remove any leftover before a session starts.
- **Low findings.**
  - F2: a failed session that wrote its title early keeps it, and the README's limits omit this and
    runner F3's open parts.
  - F3: the test misses mutants M6 to M9.
  - F4: wording.
  - P5e and P5f are UNKNOWN: two clock times are not in the `.out` files, and one claim cites a
    handoff that the reading rule put out of reach.
- **Scope.** P01 changes only the title part of runner F3. A failed session is still gated,
  committed, pushed and counted as committed, and the index records this (P6a and P6b PASS).

### What follows

- **For the acceptance matrix.**
  - **G01.** As reviewed (integrity I6), the first run's reports, EXP-0044's files and the frozen
    registry are unchanged. The pool changed only by additions and the one status field its rules
    require. One low finding, F9, is for the founder.
  - **G09.** Unchanged, PENDING: nothing proposed is called approved (I5).
  - **G10.** The preregistration is independently reviewable (the `proposals` review: G10 PASS). The
    infrastructure it describes fails the C/D identity rule at the delivered text (`vnext-infra`
    FAIL).
  - **G03 and G04 do not change.** P01 is a proposal for the founder, and its review did not assess
    them.
- **Answerable in this cycle.** The code and records here are not write-protected. Each answer
  needs a fresh check of its own.
  - **The infrastructure.** F1, F3, F4, F6 and F8, the tests for F5's survivors, and the overclaims
    F1 lists.
    - F2's fixes are code too. But refusing such statements or changing arm D's rendering is founder
      item 18 (and item 19) of the preregistration's §12, so a fix there can only be proposed.
    - F7 is a choice for the founder: refuse unassigned code points, or pin the Python version.
  - **The proposals.** F1 to F10 as dated notes, and F5 and F6 as additions to the founder's list.
  - **The integrity records.** F1 to F8 as dated addenda, and F9 as a note for the founder.
  - **P01.** F1 to F4 as a dated addendum to its README and, if wanted, a revised patch with the
    Reviewer's fix and a test, for the founder.
- **For the founder (PENDING).**
  - P01 and any revision of it.
  - The infrastructure's open choices (preregistration §12 items 13 to 19), now with F2's evidence.
  - F5's rule for arm B's prompt.
  - Integrity F2's append-only check inside the pinned gates (governance F5), and F9.

### Not yet reviewed

- **The answers to these four reviews.**
  - Session 8 wrote the record answers as dated addenda, each appended at the end of the file it
    answers:
    - P01's README (F1 to F4, P5e and P5f);
    - AUDIT-0002 (integrity F1 to F3);
    - the reconciliation report (field 9; F1 and F4 to F9; a new row H15);
    - the preregistration (proposals F2 to F6 and F9, with new §12 items 21 to 26);
    - the context selection proposal (F7, F8 and F10, with new §7 items 6 and 7);
    - session 6's record (F1).
  - A development check of these answers and of this section
    (`research/review/c05/session08-answers-check/FINDINGS.md`) found 17 problems: two high (K1,
    K4), one medium (K13) and 14 low. Session 8 corrected all of them in its own text before the
    commit. The corrections have had no check of their own.
  - The infrastructure's code findings (`vnext-infra` F1 to F8) are not answered yet.
- **The dated addenda of sessions 3 to 7** to the ledger, runner and values reports. They had
  development fact-checks only.
- **Session 8's own records**: this section, the final briefs and the session record.

## Review phase, continued: session 8's records, and the infrastructure's fixes (added by runner session 9, 2026-11-06; the text above is unchanged)

Commands and checks: `research/experiments/C05/session09/README.md`. Session 9 wrote neither of the
records the first review covers; it wrote the code change the second one checks.

### How they were run

- **`records-s08`, an independent review.** One fresh Agent-tool context (general-purpose, the
  session's model). It reviewed session 8's committed records at `ec49e32` (HEAD, pushed and
  verified at 13:07:44Z by `orchestrator/state/runner/runner.log`) from a `git archive` copy, which
  session 9 checked against the commit's 1,339 blobs, none missing, different or extra. Brief:
  `research/review/c05/records-s08/BRIEF.md`, hashed at 13:09:53Z with the common brief
  (`research/experiments/C05/session09/brief_hashes.txt`); the Reviewer printed both hashes at
  13:10:09Z, and both matched. Deadline 14:00Z; its last printed time was 13:24:50Z. The Agent
  tool reported 953,845 ms, 61 tool uses and 232,802 tokens. Reading rule as before: it read the
  development check of an earlier draft (`session08-answers-check`) only for its check A7, after its
  own checks, and read no handoff. Its reply is saved as `research/review/c05/records-s08/REVIEW.md`,
  extracted byte for byte from the Agent tool's transcript by a script that printed only its
  length and hash (so no escaped characters had to be restored), with the scratch files it named
  (sha256 in `research/experiments/C05/session09/evidence_records-s08.txt`).
- **`vnext-infra-fixes`, a fresh check of a change not yet committed.** See below.

### `records-s08`: FAIL

- **What holds.** Every addition (808 lines in nine files, 0 removed) is at the end of its file
  (A3). Nothing proposed is called approved (A4). Every finding of the four reviews has an answer
  or a stated reason why it is open (A5). The G01 and G10 rows each give one outcome as taskbook §13
  defines it, with supporting evidence (A8); the Reviewer re-checked the historical refs
  (`refs_check.out`). Of the 17 problems the development check had found (K1 to K17), 15 are
  corrected (A7).
- **Why FAIL: its F1 (high).** AUDIT-0002's addendum says two of the integrity Reviewer's six
  `pool.json` mutants get through the repeatable checks. Four do (m1, m2, m5 and m6), and m6 turns
  the note's NOT APPROVED into APPROVED. The Reviewer reproduced it in a clone
  (`mutant_tests_all.out`); session 9 confirmed the source lines (`integrity/REVIEW.md` I1c,
  `pool_controls.out`, `pool_mutants.py` line 59). The error came in through the correction of K7,
  whose premise was wrong. **Answer:** a dated correction at the end of
  `research/candidates/AUDIT-0002-values-0.2.md`. The addendum's conclusion stands, more strongly:
  nothing repeatable protects the note, and governance F5 stays the cure, PENDING the founder.
- **Low findings and their answers**, given here as the review allows:
  - **F2.** In the integrity summary above ("The 10 modified files (371 added, 0 deleted)"), 371
    and 0 are counts of files, not lines: since `dde1634`, 371 files were added, 10 modified and 0
    deleted (integrity I6e). The 10 are named in the cycle report's G01 row.
  - **F3.** Records 1 to 5 say their answers "have had no check of their own". They had one
    development check of an earlier draft (`session08-answers-check`, K1 to K17); `records-s08` is
    the first check of the committed text, corrections included.
  - **F4.** "Started in one message just before 12:10:33Z" (session 8's section, "How they were
    run"): 12:10:33Z is the session's own `date -u` after the launches. The launches came before
    12:10:15Z, the first time a Reviewer printed, as that section's opening paragraph says. (K3 was
    corrected in one of its two places only.)
  - **F5.** The cycle report's "Gates again, with the answers in place, from 12:48:13Z to
    12:53:14Z" ran on the draft answers, before the corrections: it ended before the check finished
    (12:56:02Z). The runner gated the corrected tree ("session 8 passed gates", 13:07:42Z).
    Answered in the cycle report's session 9 entry.
  - **F6.** Session 8's record omits P5f from its answers table: a dated note at its end.
  - **F7.** Session 8's founder list above is incomplete. With the items session 8 itself named, the
    founder's open items from these reviews are: preregistration §12 items 1 to 26 (item 9, arm B's
    frozen intent, with proposals F4; items 21 to 26 new); context selection §7 items 1 to 7 (6 and
    7 new); P01 and any revision of it; integrity F9 and governance F5; `vnext-infra` F2 (items 18
    and 19) and F7. All are marked PENDING in their own files.

### `vnext-infra-fixes`: UNKNOWN

- **What it checked.** Session 9's fixes for `research/review/c05/vnext-infra/REVIEW.md`, before the
  commit, as the patch `research/review/c05/vnext-infra-fixes/fixes.diff` (sha256 `2127989b…f6a4`)
  applied to a `git archive` copy of `ec49e32`. Brief `research/review/c05/vnext-infra-fixes/BRIEF.md`,
  hashed with the patch at 13:27:44Z. The checker's first `date -u` printed 13:28:02Z, all three
  hashes matched, it rebuilt the tree itself (`diff -r` empty), and its last `date -u` printed
  13:44:54Z (the Agent tool: 1,090,802 ms, 49 tool uses, 218,948 tokens). It is a check by another context of the same model of a change
  this session wrote, not a review of committed work; its reply is saved byte for byte from the
  transcript as `REVIEW.md` (sha256 `a9ec1e3d…92c2`), with the files it named.
- **What holds.** X1 (129 tests and the product's 50 packet tests pass), X2a and X2b (the review's
  five renderer faults and 13 more all fail identity through the markdown read-back; 89,856 fuzzed
  non-canonical texts, none accepted), X3 (F2 is left undecided: 3,000 random legal sets give the
  same PASS before and after), X4 (F3, F4, F6 and F8 fixed without breaking legal input; the pinned
  digest, the assignment hash and the arm texts unchanged), X5 (the session's 31 mutants all caught),
  X6 (no root-level module, no cache file, no network, git or credential code; the FIFO test cannot
  hang).
- **Why UNKNOWN.** FX1 (medium): `parse_markdown`, and so `identity`, was not total as its docstrings
  said: a Clarify label of more than 4,300 digits raised `ValueError` (Python's limit on converting
  digit strings). It failed closed, never a wrong PASS, and `assemble` cannot reach it. FX2 (low):
  six non-equivalent mutants of the new checks survived the tests (its O1, O2, O3, O9, O10, O13),
  and O6. FX3 to FX5 (low): `--verify ""` changed behaviour without a test, a refused file name is
  an `input_error` in the CLI but a `HarnessDefect` in `assemble`, and two docstrings.
- **The answers** (`research/review/c05/vnext-infra-fixes/fixes2.diff`, sha256 `75977732…e5a7`,
  from the checked files to the final ones; applied to the checked tree it reproduces them byte for
  byte):
  - FX1: the Clarify labels are compared by their place among the concepts read, with no `int`; a
    test with a 5,000-digit label.
  - FX2: test cases for each surviving mutant (a free line after the title, an empty Clarify
    section, a `fact 99` heading and a `fact sheet` key, upper-case attribute prefixes, Mc and Me
    marks, an unreadable file in make mode, the task id checked first, `--expect ""`).
  - FX3: `--verify ""` is a failed verification, now commented and tested. FX4: the module docstring
    defines `input_error` to include a refused file name. FX5: both docstrings corrected.
  - The session's mutation check now holds 45 mutants, including one for each of the check's
    surviving mutants except O8 (which the check itself shows equivalent, through the byte check)
    and one for FX1's `int`: 0 survive. Session 7's check still leaves its equivalent N5 (1 of
    35) and session 5's its three recorded survivors.
  - **A narrow second check of `fixes2.diff`** (brief `BRIEF_FIXES2.md`, hashed at 14:00:26Z with
    both patches; tree `git archive ec49e32` plus both patches; its `date -u` 14:00:46Z to
    14:05:58Z; the Agent tool: 343,527 ms, 33 tool uses, 99,055 tokens; reply saved byte for byte as
    `research/review/c05/vnext-infra-fixes/REVIEW_FIXES2.md`, its files in `fixes2-check/`):
    **UNKNOWN**. FX1 to FX5 are answered correctly: 4,302- to 100,002-character labels and other
    malformed labels give problems, 20,000 fuzzed texts raise nothing, the first check's own mutants
    now leave only the equivalent O8 (1 of 15), and the session's 45 mutants are all caught. The
    UNKNOWN is FY1 (low, older than this session's change): `identity` still raised `ValueError` on
    a packet JSON holding an integer of more than 4,300 digits, because `parse_packet` caught only
    `PacketError`. FY2 (low): the `input_error` wording left out symbolic links. FY3 (low): the
    mode-000 case was skipped silently where mode bits are not enforced.
  - **The answers to FY1 to FY3** (`fixes3.diff`, sha256 `fa3f0396…3d22`, from the `fixes2` state to
    the final files; it reproduces them byte for byte): `parse_packet` catches `ValueError` (which
    `PacketError` is) and `RecursionError`, with a test; the docstring names symbolic links and
    special files; the mode-000 case is a test of its own that reports a skip. 131 tests OK; the
    session's mutation check, now 46 mutants (one for FY1), leaves 0. **`fixes3.diff` has had no
    check of its own.**

### What follows (session 9)

- **The acceptance matrix.** No outcome changes. G01 stays PASS: the `records-s08` Reviewer
  re-checked the historical refs (A8). G10 stays PASS as taskbook line 959 defines it (an
  independently reviewable preregistration); its evidence column now holds the infrastructure's
  fixes (checked UNKNOWN; their answers checked UNKNOWN, for a low finding older than them; the
  last answers, `fixes3.diff`, unchecked). The registry correction's record (AUDIT-0002;
  gates G01 and G09 in the outcomes table above) gains one correction (`records-s08` F1); G09 stays
  PENDING.
- **Not yet reviewed.** Session 9's answers: the AUDIT-0002 correction, this section, the notes in
  session 8's record, the preregistration and the context selection proposal, the cycle report's
  session 9 entry, and `fixes3.diff` (the narrow check covered `fixes2.diff`).
- **For the founder (PENDING).** As listed under `records-s08` F7 above, plus the preregistration's
  new §12 items 27 (arm A's layout) and 28 (the Unicode version).

## Review phase, continued: session 9's work, and runner defect P02 (added by runner session 10, 2026-11-06; the text above is unchanged)

Commands and checks: `research/experiments/C05/session10/README.md`. Session 10 wrote none of the work
the first two reviews cover. It wrote the answers `fixes4.diff` and the P02 proposal, which the last
two checks cover.

### How they were run

- **Two independent reviews of session 9's commit `ba8c39c`** (HEAD, pushed and verified at 14:20:16Z
  by `orchestrator/state/runner/runner.log`), each from its own `git archive` copy, which session 10
  checked against the commit's 1,417 blobs (none missing, different or extra). Briefs
  `research/review/c05/records-s09/BRIEF.md` and `research/review/c05/vnext-infra-fixes3/BRIEF.md`,
  hashed at 14:23:31Z with the common brief (`research/experiments/C05/session10/brief_hashes.txt`);
  both Reviewers printed matching hashes (14:24:04Z and 14:24:09Z). Two fresh general-purpose
  Agent-tool contexts, launched in one message. Reading rule as before; neither read a handoff.
- **Saving.** Each reply was extracted from the Agent tool's transcript by a script that printed only
  its length, hash and markers. **A correction to the wording of the sections above** (the
  `records-s09` review's F5, low): the replies of `records-s08`, `vnext-infra-fixes` and its narrow
  check, called "byte for byte" above, are each the reply plus one final newline, which the saving
  script adds when a reply has none (the committed files are one character longer than the printed
  lengths: 17,335, 14,590 and 7,367). Session 10's saves are the same and say so.

### `vnext-infra-fixes3` (the code: `fixes3.diff` and the patch chain): UNKNOWN

- **What holds.** `ec49e32` with `fixes.diff`, `fixes2.diff` and `fixes3.diff` applied gives the five
  committed files byte for byte, and no other code changed (C1). FY2 and FY3 are answered (C3, C4: the
  mode-000 test skips with its reason where the file stays readable, and fails under a mutant). The
  module tests ("Ran 131 tests", OK) and all three mutation checks reproduce session 9's numbers (C5).
  `fixes3.diff` changed nothing beyond FY1 to FY3 (C6).
- **F1 (medium).** FY1 was only partly answered: `identity` still raised through the packet JSON. A
  packet that `packet02.load` accepts, with digests recomputed, whose concept `attributes` is not an
  object or whose `definition` is not text made `render_markdown` raise `AttributeError` outside the new
  `try`. It failed closed, and the harness cannot reach it (`assemble` passes only its own rendering).
  The Reviewer also found the product side: `python3 -m tbs verify` accepts such a file and `tbs
  render` fails on it (`tbs/packet02.py`), outside this topic.
- **F2 to F4 (low).** The `RecursionError` arm of FY1's fix was untested (mutant X1 survived); non-text
  keys and a non-text packet argument raised `TypeError`; `parse_packet`'s docstring claimed a
  comparison of fields it does not compare.
- **Answers:** `research/review/c05/vnext-infra-fixes3/fixes4.diff` (sha256 `e3237e0a…23e8`): a type
  check and a last guard in `parse_packet`, key-type guards, a docstring, five tests (136 tests OK) and
  a mutation check of 11 mutants, one per new guard plus X1 ("survivors: 0 of 11"); sessions 9, 7 and 5's
  checks unchanged (0 of 46; 1 of 35, N5; 3 of 33, M20, M22, M29).

### `records-s09` (session 9's records): UNKNOWN

- **What holds.** All seven records only add lines at their ends (B3); nothing proposed is called
  approved, and the new founder items 27 and 28 are PENDING (B4); every finding is answered or open with
  a reason (B5); every hash, count and printed time the Reviewer could recompute matches (B2); the
  AUDIT-0002 correction reproduces at `ba8c39c`, and the whole suite passes with m5 and with m6 in place
  ("Ran 1585 tests ... OK (skipped=1)"), so nothing repeatable protects the note (B6); the G01 and G10
  statements each give one outcome with supporting evidence (B8).
- **F1 to F5 (all low):** AUDIT-0002's "the right before file" is not named (against `13062db`, m5 and
  m6 pass the hand check); the cycle report's session 9 entry puts six answers in one place (F2) and
  attributes founder item 27 to the wrong findings (F3), and understates FX2's survivors (F4); "byte for
  byte" saves had a final newline added (F5). The Reviewer notes that on the `integrity` review's reading
  of common brief §4 (low findings do not fail a check) every check would be PASS.
- **Answers:** a dated note at the end of `research/candidates/AUDIT-0002-values-0.2.md` (F1); session
  10's entry in `reports/CYCLE_05_STABILIZATION.md` (F2, F3, F4); the correction above and a note at the
  end of `research/experiments/C05/session09/README.md` (F5).

### A narrow fresh check of the code answers (`fixes4.diff`): UNKNOWN

- One fresh general-purpose context, on `git archive ba8c39c` with `fixes4.diff` applied (brief
  `research/review/c05/vnext-infra-fixes3/BRIEF_FIXES4.md`, hashed with the patch at 14:46:27Z; its
  first printed time 14:46:46Z, its last 14:50:55Z; the Agent tool reported 278,458 ms, 26 tool uses,
  100,918 tokens). Reply: `research/review/c05/vnext-infra-fixes3/REVIEW_FIXES4.md`, files in
  `fixes4-check/`.
- **What holds.** F1, F2 and F3 are answered correctly: across every concept field, attribute value,
  top-level and closure field of the packet, set to 21 values each with digests recomputed, "summary:
  {'load_refused': 1028, 'problem': 613, 'EXCEPTION': 0, 'PASS_LEAK': 0}", and the canonical packet still
  passes (Z1); the deep-attribute test kills X1 on disk as well (Z2); non-text keys and arm texts are
  problems everywhere the review named (Z3); "Ran 136 tests", OK, "survivors: 0 of 11" and "0 of 46", and
  nothing beyond F1 to F4 changed (Z5).
- **FZ1 (low):** the reworded docstring still overclaims: `relations`, `constraints`, `examples` and
  `counterexamples` are checked only to be empty, not for their type (no effect on outcomes: `identity`'s
  byte check fails every such packet). **FZ2 (low, older):** `parse_prose(None)` raises
  `AttributeError`, though its docstring says it is total (`identity` guards its texts first).
- **Left open by session 10:** FZ1 and FZ2, for the founder, so that the code committed is the code
  this check read.

### `p02` (runner patch proposal P02, by session 10): FAIL for the patch; the defect confirmed

- One fresh general-purpose context, on `git archive ba8c39c` with the 11 new files of
  `research/proposals/runner_patches/P02-agent-file-links/` applied as `research/review/c05/p02/p02.diff`
  (brief `research/review/c05/p02/BRIEF.md`, hashed with the patch at 14:38:29Z; it checked the hashes at
  14:38:52Z, and its last printed time was 14:48:50Z; the Agent tool reported 641,762 ms, 41 tool uses, 144,178 tokens). It was
  told never to create a link, FIFO or file in the real repository. Reply: `research/review/c05/p02/REVIEW.md`.
- **What holds.** The defect is real and "high" is right: the reproduction is byte-identical on an
  unpatched copy, the runner tested is the live one (`f64f603b…` at `6103048` and `ba8c39c`), a sandboxed
  session can prepare these paths, and it defeats the secret-read denial taskbook §4 requires. The patch
  rebuilds byte for byte and closes the link and FIFO cases.
- **F3 (high):** a directory in any of the five paths still stops or crashes the runner, patched or not
  (`os.fdopen` raises before the file type is checked), so the proposal's refusal claim is false; one
  `mkdir` in `orchestrator/state/` stops the live runner's loop. **F4 (medium; reach UNKNOWN):** hard links
  still leak through the patch; whether the sandbox lets an agent hard-link a file under its read denial is
  untested, by rule. **F2 (medium):** three of six protections are untested. **F1, F5, F6 (low):** a
  miscopied hash, an unbounded report read, an imprecise citation.
- **Answer:** a dated addendum at the end of the P02 README records all six; the patch is marked not
  sufficient, and a revised patch is for the founder. The index (`research/proposals/runner_patches/README.md`)
  has P02 in a dated addition.

### What follows (session 10)

- **G03** stays **FAIL**, now also for P02 (the runner's permission boundary, taskbook §4: "Prohibit: ...
  Secret extraction"; and F3's directory case, which stops the runner). **G08** stays **FAIL**. No outcome
  in the acceptance matrix changes.
- For the founder (PENDING): P02 and a revised patch (F2 to F5); the sandbox's `link(2)` behaviour (F4);
  FZ1 and FZ2; P01's F1 to F4.

### `records-s10` (session 10's own records, before its commit): UNKNOWN

- One fresh general-purpose context, on `git archive ba8c39c` with the whole of session 10's work up to
  about 14:56Z applied as one patch (`research/review/c05/records-s10/session10_work.diff`: 8 changed
  files and 130 new; brief `research/review/c05/records-s10/BRIEF.md`; both hashed at 14:56:26Z). It
  checked the hashes at 14:56:43Z and its last printed time was 15:04:45Z; the Agent tool reported
  532,278 ms, 42 tool uses, 162,431 tokens. Reply: `research/review/c05/records-s10/REVIEW.md` (the reply
  plus one final newline), files in `scratch/` beside it.
- **What holds.** Every record only adds lines at its end (R3); nothing proposed is called approved
  (R4); every finding is answered or open with a reason (R5); the corrections match their sources (R6);
  each matrix statement gives one outcome the evidence supports (R8); every hash, count and Reviewer
  time it could recompute matches, and a scan of the 138 files found no secret pattern (R2).
- **F1 to F6, all low** (R1, R2 and R7 FAIL on low findings only): four git-ignored `*.log` files listed
  in `research/experiments/C05/session10/evidence.txt` (F1); the `records-s09` outcome reported without
  its failed checks (F2); a hash's print time that no committed output shows (F3); the directory case
  stated as a fact about the live runner (F4); G03's "now also for P02" (F5); a paraphrase in quotation
  marks (F6).
- **Answers** (dated, appended; nothing above changed):
  - **F2:** in the `records-s09` summary above, read "every hash, count and printed time the Reviewer
    could recompute matches (B2)" with its outcome: that Reviewer marked **B1, B2 and B7 FAIL (low
    only: its F4; F3 and F5; F1 and F2)** and B3 to B6 and B8 PASS (`research/review/c05/records-s09/REVIEW.md`,
    its checks table).
  - **F4:** in the `p02` summary above, "one `mkdir` in `orchestrator/state/` stops the live runner's
    loop" is an inference for the live runner; it was shown only on temporary copies of the same blob
    (`f64f603b…`). And "(`os.fdopen` raises before the file type is checked)" is the patched runner's
    mechanism; the unpatched runner raises from `read_text`.
  - **F5:** G03 ("Real crash-resume test and state validation", taskbook line 952) is FAIL on its existing
    evidence (runner F5, high). Of P02, the directory case (its review's F3: the runner stops with
    `stopped_error` and no checkpoint) bears on G03's state validation; the secret-read part is a §4 P0
    acceptance item ("permission-boundary negative controls", line 440) that no §13 row names, and is
    recorded here and in the cycle report, not as a G03 reason.
  - **F1, F3, F6:** a note at the end of `evidence.txt` (F1); a note at the end of the P02 README (F3,
    F6, and a second miscopied hash that session 10 found itself: the unpatched `runner.py` is
    `9bf68ef5…0b4c`, not `…3c9c`, though the `p02` review's Q5 listed it as matching).
- **These answers have had no check of their own.**

## Final phase: a check of session 10's answers (added by runner session 11, 2026-11-06; the text above is unchanged)

Commands and checks: `research/experiments/C05/session11/README.md`. Session 11 wrote none of the text
this check covers.

### `records-s10-answers` (session 10's answers to the `records-s10` review): UNKNOWN

- **How it ran.** One fresh general-purpose Agent-tool context reviewed `git archive 8e4b28f`
  (session 10's commit). Session 11 checked that copy: 1,562 files, none missing, different or extra.
  - The brief is `research/review/c05/records-s10-answers/BRIEF.md`. Session 11 hashed it with the
    common brief at 15:17:36Z (`research/experiments/C05/session11/brief_hashes.txt`).
  - The Reviewer printed matching hashes at 15:17:47Z and finished at 15:26:16Z. The Agent tool
    reported 547,781 ms, 38 tool uses and 134,969 tokens.
  - The reply is saved as `research/review/c05/records-s10-answers/REVIEW.md`: 9,741 characters plus
    one final newline, which the saving script added. The files it named are in `scratch/` beside it.
- **What holds:**
  - after the reviewed patch, the commit only appended lines to six records, added the 15 files under
    `research/review/c05/records-s10/`, and appended to the token ledger (A1);
  - every hash, line number and count the Reviewer could recompute matches, except G6 (A3);
  - the F2, F5 and F6 answers match their sources (A2);
  - nothing proposed is called approved (A4).
- **G1 to G6, all low.** A2, A3 and A5 FAIL, on low findings only.
  - G1: the F5 answer narrows P02's directory case to one outcome.
  - G2: the cycle report's `records-s10` entry leaves out that review's failed checks.
  - G3: the third record that F2 named has no answer.
  - G4: the P02 note calls F3 a wording fault.
  - G5: this file's list of what the P02 note answers leaves out F4.
  - G6: `evidence.txt`'s hash of the P02 README went stale when the note was added, and the note does
    not say so.
- **Answers.** Each is dated and appended, and each was checked against its source first.
  - **G1:** in session 10's F5 answer above, "(its review's F3: the runner stops with
    `stopped_error` and no checkpoint)" holds for two of the five paths. These are the results per
    path, on temporary copies of the runner, unpatched and patched alike
    (`research/review/c05/p02/scratch/probe_events_base.out` and `probe_events_patched.out`):
    - `commit_message.txt` or the report path a directory: `stopped_error`, no checkpoint;
    - `handoff.md` or `handoff.json`: `usage_unknown`, no further session;
    - `REQUEST_FINISH`: `run()` raises `IsADirectoryError`.

    The P02 README has the same correction.
  - **G5:** besides F3, F6 and the second miscopied hash, the P02 README's note answers F4 as well
    (its last bullet).
  - **G2:** session 11's entry in `reports/CYCLE_05_STABILIZATION.md`.
  - **G3:** §8 at the end of `research/experiments/C05/session10/README.md`.
  - **G4:** a note at the end of the P02 README.
  - **G6:** a note at the end of `research/experiments/C05/session10/evidence.txt`.
- **No outcome in the acceptance matrix changes.** The G1 detail concerns how P02 stops the runner,
  not whether it does.

### `final-report` (the cycle's final report, before its commit): UNKNOWN

- **How it ran.** Unlike the check above, this one covers text that session 11 wrote itself. One fresh
  general-purpose Agent-tool context read session 11's work-log entry and the final report of
  `reports/CYCLE_05_STABILIZATION.md`, before either was committed. Its tree was
  `git archive 8e4b28f` with all of session 11's work up to 15:35Z applied as one patch
  (`research/review/c05/final-report/session11_work.diff`: 5 changed files and 27 new, sha256
  `5405b420…dd4e`). Session 11 checked that tree: against the commit, 0 files missing, 5 different and
  27 extra, and each of the 32 files byte-equal to its source.
  - The brief is `research/review/c05/final-report/BRIEF.md`. Session 11 hashed it with the common
    brief and the patch at 15:35:15Z.
  - The Reviewer printed matching hashes at 15:35:32Z and finished at 15:46:56Z. The Agent tool
    reported 735,630 ms, 89 tool uses and 166,903 tokens.
  - The reply is `research/review/c05/final-report/REVIEW.md` (the reply plus one final newline). The
    files it named are in `scratch/` beside it, except its two mutated copies of the draft
    (`mut_edit.md`, `mut_comment.md`, about 82 KB each) and its copies of committed files.
- **What holds:**
  - H1: each gate has exactly one allowed outcome, each supported by its evidence, and nothing
    stronger than it.
  - H5: nothing proposed is called approved, and no prohibited claim is made.
  - H6: append-only, with no HTML comment opener; its own negative controls flagged a one-byte edit
    and an appended comment.
  - H7: no silent contradiction of earlier records.
  - H8: the answers to G1 to G6 are right.
  - It also reproduced the history diffs, the tags, the usage figures, the ledger's span types and
    the planted-file check. Every open high finding is named among the blockers. The recommendation
    is exactly one, CONDITIONAL GO, and does not rest on time or tokens.
- **K1 to K6, all low.** H2, H3 and H4 FAIL, on low findings only.
  - K1: "reproduced before the fix", where the follow-up marks the order UNKNOWN.
  - K2: the entry described a record and an append that had not happened yet.
  - K3: times that no output file saved.
  - K4: three wording imprecisions.
  - K5: blocker 2 left out p02 F2 and F5 and sandbox F7.
  - K6: "preregistered" read as if in force.
- **Answers.** Session 11 corrected the uncommitted text before the commit, after checking each
  finding against its source. The record is the subsection "The check of this final report" at the
  end of the cycle report, and the exact post-review changes are in
  `research/review/c05/final-report/post_review.diff`. They have had no check of their own: that is
  the last session's to do.
- **No outcome in the acceptance matrix, and not the recommendation, changes.**

## Final phase, continued: the check of session 11's post-review changes (added by runner session 12, 2026-11-06; the text above is unchanged)

Commands and checks: `research/experiments/C05/session12/README.md`. Session 12 wrote none of the text
this check covers.

### `final-report-post` (session 11's changes after the `final-report` review): UNKNOWN

- **How it ran.** One fresh general-purpose Agent-tool context reviewed `git archive 166aa43` (session
  11's commit). Session 12 checked that copy: 1,605 files, none missing, different or extra.
  - The brief is `research/review/c05/final-report-post/BRIEF.md`. Session 12 hashed it with the
    common brief and the two patches at 16:12:25Z
    (`research/experiments/C05/session12/brief_hashes.txt`).
  - The Reviewer printed matching hashes at 16:12:43Z and finished at 16:19:55Z. The Agent tool
    reported 473,303 ms, 39 tool uses and 115,957 tokens; no committed output holds these figures.
  - The reply is saved as `research/review/c05/final-report-post/REVIEW.md`: 10,578 characters plus
    one final newline, which the saving script added. The supporting files its §5 lists are in
    `scratch/` beside it.
- **What holds:**
  - N1: after the reviewed patch, every change was one of four kinds: a change to the cycle report,
    lines appended to another file, one of 16 new files, or the token ledger. The one exception is
    session 11's own README, where §4's heading and a placeholder line were replaced.
  - N2: `post_review.diff` is exactly the change from the reviewed text to the committed text. The
    cycle report is `8e4b28f`'s followed by 367 added lines, with no HTML comment opener.
  - N5: the ten gate outcomes and the recommendation are the same before and after the changes, and
    nothing proposed is called approved.
- **M1 to M7, all low.** N3, N4 and N5 FAIL, on low findings only.
  - M1: this file's `final-report` summary was edited in place after its recorded append.
  - M2: an unlisted change of the draft's start time (from about 15:22Z to about 15:23Z).
  - M3: G01's sentence on the changes since `1087174` leaves out the 2 test modules with lines
    inserted and the 336 added files.
  - M4: the L8 cell ties 2 claims to three figures, and leaves out the run that ledger F8 also names.
  - M5: "the files it named are in `scratch/`" leaves out the ones that were not copied.
  - M6: session 11's README has §6 before §5.
  - M7: the fourth fact under "Why not NO-GO" rests on one snapshot.
- **Answers.** Each was checked against its source first. They are in the subsection "The check of
  the post-review changes" at the end of `reports/CYCLE_05_STABILIZATION.md`.
  - **M1, here:**
    - The `final-report` summary above (from its heading at line 949) is not the text that
      `research/experiments/C05/session11/append_notes.out` line 5 records (74,270 bytes, sha256
      `4064c7e4…9f53`).
    - After that append, session 11 added one sentence at the start of the summary's first bullet:
      "Unlike the check above, this one covers text that session 11 wrote itself." The sentence is
      true.
    - At `166aa43` this file is 74,347 bytes, 988 lines, sha256 `f5a2fae3…5b0a`
      (`research/experiments/C05/session12/source_checks.out`).
  - M2 and M6: a note at the end of session 11's README.
- **No outcome in the acceptance matrix, and not the recommendation, changes.**
