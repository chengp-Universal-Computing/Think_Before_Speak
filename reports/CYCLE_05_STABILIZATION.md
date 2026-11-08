# Cycle 05: stabilization and research integrity

**Status: in progress.** This report is updated as the cycle runs; the final version ends with the
acceptance matrix and the founder's decision recommendations (taskbook §13 and §17).

## Authorization and window

- **Authority:** the founder's *Master Development Taskbook v3.1* (Cycle 05), recorded with its
  decisions D-01 to D-07 in `governance/FOUNDER_DECISIONS_C05.md`. It authorizes **one 12-hour
  stabilization cycle** and nothing after it (D-07).
- **Two phases.** (1) A **supervised preflight** in an attended Claude Code session (from
  2026-11-06T04:33:45Z, the session's first command): inspection, repairs, tests and the nine
  mandatory preflight gates. (2) **One 12-hour unattended cycle** run by the repaired runner under
  launchd, authorized by the owner's launch directive (`docs/directives/v3.1-cycle05-launch.md`,
  received at about 05:01Z). As the taskbook says, the 12-hour clock starts when the runner
  confirms the cycle start (`init`), not when the directive was read; the window then ends 12 hours
  later whatever happens, and pauses are recorded, never added back.
- **No Cycle 06.** Nothing in this cycle starts another cycle or a long autonomous run.

## How the cycle is executed

**Preflight (attended).** The taskbook's P0 repairs had to come first: taskbook §4 requires the
runner to pass recovery, push-failure and permission-boundary tests "before another long autonomous
run is authorized", and the owner's launch directive makes those, with six more, mandatory gates.
So the attended session repaired and tested the runner, the ledger and the agents' permissions,
using the runner only in controlled test configurations (stand-in agents, temporary repositories,
disposable remotes, and short real sessions on disposable clones), and launched the unattended
cycle only after all nine gates passed (§ Launch).

**The unattended cycle.** Runner v2 with `orchestrator/config.cycle05.json`: one cycle labelled 5,
12 hours, sessions of at most 90 minutes on `claude-opus-5-5` at maximum effort, each in the OS
sandbox, gated by the trusted gates from the trusted commit's snapshot, committed and pushed by the
runner. Its goals and instructions: `orchestrator/cycles_c05.json`, `orchestrator/session_prompt_c05.md`.

Roles (taskbook §8):

- **Developer:** the preflight session and its Developer subagents in separate git worktrees
  (`candidate/values-0.3-f1`, `c05/js-browser`, `c05/governance`); during the cycle, the runner's
  sessions.
- **Independent Reviewers:** fresh agents in separate, clean checkouts, which do not edit what they
  review. Process separation is partial: Agent-tool subagents run inside the same Claude Code
  process with their own contexts. All are Claude models, so no review here is a different-model or
  human assessment.
- **Trusted evaluation:** the gates and frozen evaluators are run, never edited. `gates/`,
  `research/benchmarks/data/` and `gates/TRUSTED_MANIFEST.json` are not modified; re-pinning stays a
  human action (D-06).

## Preflight: historical references verified

Raw commands and outputs: `research/experiments/C05/preflight_git.txt`.

| Reference (taskbook §2) | Checked | Result |
|---|---|---|
| Remote | `git remote -v` | `origin` = `https://github.com/chengp-Universal-Computing/Think_Before_Speak.git` (fetch and push) |
| `dev/tbs-autonomous-research` | `git ls-remote --heads origin` | remote and local both `dde1634e4fcc475633b67e9d1c84547c909153c1` |
| `dde1634` | `git rev-parse` | exists; HEAD at preflight; message "Cycle 4 checkpoint: report and state snapshot" |
| `tbs-cycle-04` | `git ls-remote --tags origin`, `git for-each-ref refs/tags` | annotated tag `d98d786d…`, peels to `dde1634e…`, local and remote |
| `tbs-cycle-01` to `-03` | same | annotated; peel to `1133bfb…`, `d88f5fd…`, `353b404…`, local and remote |
| `d550233` | `git rev-parse`, `git merge-base --is-ancestor d550233 dde1634` | exists (`d5502334d0e4c61acd128228e1b58a7f1655948a`, runner session 63) and is an ancestor of `dde1634` |
| `v0.2.0rc1` | `git rev-parse --verify v0.2.0rc1` | **not a git ref.** It is the version string `tbs.__version__ = "0.2.0rc1"` in `tbs/__init__.py` (session 59) and the title of `RELEASE_NOTES.md`. No release tag exists |
| `main` | `git log origin/main ^dev/tbs-autonomous-research` | `c0982ec`. Three merge commits by the owner's GitHub account (PRs #1 to #3, 2026-11-03 to 2026-11-04). The last merges `b648663`, so `main` does **not** contain the release candidate `d550233` or any later commit |
| Working tree | `git status`, `git stash list`, `git worktree list` | clean, no stash, one worktree. `dev/tbs-stabilization-cycle-05` existed locally at `dde1634` before this session's first command, not on the remote |
| Runner state | `orchestrator/state/run_state.json` (git-ignored) | `run-976d7098`, status `completed`, 67 sessions, `pending_push` false, `last_pushed_sha` `dde1634e…`, no pauses recorded |

No uncommitted work, stash or other process's changes were found, so nothing needed preserving
before work began.

## Baseline

At `dde1634`, before any change (`research/experiments/C05/baseline_dde1634.md`):

- `python3 -m unittest discover -s tests -t .`: **1,385 tests OK (skipped=1)** in 229.9 s
  (Python 3.14.10).
- `python3 -m gates check`: **all 5 gates pass**: `evaluator_integrity` (protected files match
  the pin), `no_secrets`, `file_size`, `unit_tests` (1,385 OK), `benchmark_non_regression`
  (F1 0.9388, equal to the champion).
- **JavaScript, first execution:** `tests/js/det_v2p_parity.js` under Node.js v24.22.2:
  `det_v2p parity: 415/415 equal` (`research/experiments/C05/js_node_parity_dde1634.md`).

## Work log (preflight)

Times are UTC on 2026-11-06, from `date -u` output.

- 04:33:45: session start; repository inspection (refs, remote, state, CLAUDE.md, directive v3.0,
  final report, runner code).
- 04:35 to 04:41: four read-only searches located the source definitions of the runner defects
  (EXP-0038), D1 to D8 (`docs/protocol/tbs-0.2.md` §11), REV-0006 F1 and Linker v2's pool record.
- 04:37:20 to 04:45:00: baseline suite and gates. 04:40:22: first JavaScript execution.
- 04:47: preflight commit `85dbf86` pushed; three Developer subagents started in worktrees (values
  0.3, JS and browser, governance).
- 05:01: the owner's launch authorization received; plan changed to launch the runner after the
  mandatory gates.
- 05:05 to 05:45: usage ledger v2; runner v2 (watchdog, persisted stages, delivery, trusted
  snapshot, sandbox profile, supervisor, preflight); first real sandbox probe (05:07); EXP-0051
  drill; first real SIGKILL exercise (05:26 to 05:30, found the delivery-state defect, fixed).
- 05:29 to 05:46: independent review of values 0.3: PASS.
- 05:44: full suite 1,444 OK. 05:45: commit `cba8a18` (runner and ledger); merges of the JS and
  governance branches; EXP-0050 reconstruction (05:49); commit `a302fe6`; error-recovery repair,
  commit `1837fa6` (05:54).
- 05:55 onwards: final evidence on the final code (sandbox probe, SIGKILL and push-failure
  exercise, end-to-end session).

## Deliverables (preflight)

| Deliverable | Where | State |
|---|---|---|
| Founder decisions, directives | `governance/FOUNDER_DECISIONS_C05.md`, `docs/directives/v3.1-cycle05*.md` | recorded |
| Token ledger audit | `reports/TOKEN_LEDGER_AUDIT.md`, EXP-0050 | implemented, tested; review pending |
| Runner recovery audit | `reports/RUNNER_RECOVERY_AUDIT.md`, EXP-0051 | implemented, tested; review pending |
| Values 0.2 security review | `reports/VALUES_02_SECURITY_REVIEW.md`, EXP-0049 (candidate branch) | fixed in 0.3, independently reviewed: PASS; promotion PENDING |
| JS and browser validation | `reports/JS_BROWSER_VALIDATION.md` | Node and jsc 415/415; Chrome 156 headless smoke 7/7 |
| Pin proposal, D1-D8 review, inventory | `governance/PIN_PROPOSAL_C05.md`, `PROTOCOL_D1_D8_REVIEW.md`, `GATES_AND_DATA_INVENTORY.md` | prepared; PENDING the founder |
| Linker v2 status | `research/candidates/AUDIT-0001-linker-v2.md`, pool | scored, rejected for promotion |
| Context selection and benchmark proposals, integrity reconciliation, independent review report | `research/proposals/`, `reports/` | for the unattended cycle |

## Preflight session's own usage

From its transcripts (CLI 2.1.319 writes no cost state, so this has one source): at 05:59:44Z the
attended session and its 9 subagents had used 145,543,142 tokens (input 1,258; output 1,063,724;
cache writes 2,216,545; cache reads 142,261,615), with no call cut off. The real `claude -p`
sessions of EXP-0051 (sandbox probes and the end-to-end smoke) ran in disposable clones and are
recorded in their result files. The final figure for the preflight session is recorded after it ends.

## Launch

Preflight at 2026-11-06T06:27:52Z (`python3 -m orchestrator.preflight --config orchestrator/config.cycle05.json`;
record `orchestrator/state/runner/preflight.json`, git-ignored): **all nine mandatory gates PASS**.

| Gate | Outcome | Evidence |
|---|---|---|
| 1 permissions | PASS | probe 20/20 PASS; same profile as the runner's: True; command problems: []; agent_sandbox: True |
| 2 accounting | PASS | Ran 31 tests in 3.061s |  | OK; usage_policy stop |
| 3 crash resume | PASS | 8/8 crash verdicts PASS; evidence code == current code: True |
| 4 orphans | PASS | 2/2 orphan verdicts PASS; agent tests: Ran 6 tests in 1.665s |  | OK |
| 5 delivery | PASS | 4/4 delivery verdicts PASS; origin/dev/tbs-stabilization-cycle-05 61030480da == HEAD 61030480da: True |
| 6 configuration | PASS | config config.cycle05.json: mismatches none |
| 7 no next cycle | PASS | cycles 1; Ran 1 test in 6.249s |  | OK |
| 8 authentication | PASS | ANTHROPIC_API_KEY set: False; allow_api_key: False; probe apiKeySource: none; claude --version: 2.1.319 (Claude Code) |
| 9 record | PASS | tree clean: True; HEAD 61030480da5485dfd89646f47573effcc1fde4fc pushed: True |

**Launch record** (`python3 -m orchestrator --config orchestrator/config.cycle05.json init`, then
`python3 -m orchestrator.supervisor install`):

| Item | Value |
|---|---|
| Run | `run-28617b6b` |
| Cycle start (runner `init`) | **2026-11-06T06:28:01Z** |
| Absolute deadline | **2026-11-06T18:28:01Z** (12.0 h; pauses never extend it) |
| Starting commit (the trusted commit) | `61030480da5485dfd89646f47573effcc1fde4fc` |
| Configuration | `orchestrator/config.cycle05.json`, sha256 `a2bfd814bbf985a6da6ba3142edc3bf814c4814b2c778e0e70d71b630bf0e9cc`; runner config hash `c1d024a8e0ce267778375662df58b76304e2005279fc17dbf3be9b22c48765fd` |
| Trusted manifest hash | `111c36fa807db5b94126639e4541299f8d651ef198e2a6efab1f7ee16766ab68` |
| Supervisor | `launchd gui/501/com.univcompute.tbs.cycle05` (plist `/Users/user/Library/LaunchAgents/com.univcompute.tbs.cycle05.plist`); the pid is recorded in `orchestrator/state/runner/launch.json` after install |
| Log | `orchestrator/state/runner/runner.log` |
| State | `orchestrator/state/runner/run_state.json`; agent logs `orchestrator/state/runner/agent/`; usage `orchestrator/token_ledger/usage-run-28617b6b.jsonl` |

Commands (from `/Users/user/Think_Before_Speak`):

```bash
python3 -m orchestrator.supervisor status      # launchd job state and pid, plus the runner's status
tail -f orchestrator/state/runner/runner.log   # follow the runner
python3 -m orchestrator.supervisor stop        # graceful: stop after the current session
python3 -m orchestrator.supervisor stop-now    # SIGTERM: end the agent's turn, integrate it, exit
python3 -m orchestrator.supervisor uninstall   # after the run has ended
```

### Launch incident and relaunch (added by runner session 3, 2026-11-06 at about 06:55Z)

The table above was written before the runner started. What happened next, from the runner's own
records (`orchestrator/state/runner/runner.log`, `run_state.json`, `sessions/session_0001.json` and
`session_0002.json`; conversions in `research/experiments/C05/session03/README.md` §1):

| Time (UTC) | Event |
|---|---|
| 06:28:30 | runner started under launchd; cycle 5 window 06:28:01 to 18:28:01; session 1 started |
| 06:28:33 | session 1 failed, exit 1. Its result text: "Failed to authenticate: this login reached its time limit and cannot be renewed. Run `claude auth login` to sign in again, or use `claude setup-token` and set CLAUDE_CODE_OAUTH_TOKEN for unattended jobs". Backoff 300 s |
| 06:34:02 to 06:34:03 | session 1's records passed the gates, committed as `da8aa56`, push verified |
| 06:34:03 to 06:34:05 | session 2 started and failed the same way (same result text). Backoff 600 s |
| 06:39:33 to 06:39:35 | session 2's records committed as `bf3ad7f`, push verified; then a graceful stop |
| 06:41:48 | the operator relaunched the same run detached from the SSH session (`/usr/local/bin/python3 -m orchestrator --repo /Users/user/Think_Before_Speak --config .../orchestrator/config.cycle05.json run`); the runner logged "resumed 133s after the last recorded activity" |
| 06:44:05 | the failure pause ended; session 3, the cycle's first working session, started (limit 90 min) |

- **Recorded pauses:** 300 s (06:28:33 to 06:33:33) and 600 s (06:34:05 to 06:44:05), both
  `session_failure`. The 133 s between the stop and the relaunch fall inside the second. No working
  session ran from 06:28:01 to 06:44:05 (16 min 4 s of the window); the window is not extended.
- **Commits `da8aa56` and `bf3ad7f`** each add one row to `orchestrator/token_ledger/ledger-run-28617b6b.jsonl`
  and two to `usage-run-28617b6b.jsonl`, and nothing else. Their titles ("Cycle 5 session N: verified
  progress") are the runner's default title for a session that wrote no `commit_message.txt`. For a
  session that failed in 2 s that title is misleading: a runner defect for the founder (proposed
  patch under `research/proposals/runner_patches/`).
- **Cause**, as diagnosed by the preflight session (its handoff; this session did not re-check it): a
  Claude CLI started by launchd in the GUI domain saw no valid login, while one started from the
  owner's SSH session did. The launchd job was removed at the relaunch, so the runner now runs as a
  detached process with no automatic restart; it survives an SSH disconnect but not a reboot or a
  logout. For future runs under launchd, the login has to be provided to that context
  (`claude setup-token` and CLAUDE_CODE_OAUTH_TOKEN in the job's environment, kept out of agent
  sandboxes, or a fresh `claude auth login` in the GUI session): **PENDING the founder**.
- **The pid.** `launch.json` has no pid field (the Supervisor row above expected one). The relaunched
  runner's lock file `orchestrator/state/runner/runner.lock` holds `79943`; this session could not
  confirm the process behind it, because the sandbox refuses `ps`.


## Acceptance matrix

Status **at launch**, from the preflight evidence. "Review pending" means no independent Reviewer has
checked that evidence yet; the unattended cycle's review phase does that, and its last session
completes this matrix.

| Gate | Evidence | Outcome at launch |
|---|---|---|
| G01 Historical Integrity | refs verified (`research/experiments/C05/preflight_git.txt`); `git diff --name-status dde1634 HEAD` changes no historical record: only code, `CLAUDE.md`, the runner README, the pool (append-only), one driver test, the EXP-0038 drill's imports (re-pointed to the byte-identical v1 control) and `extension/INSTALL.md`'s status lines (marked Cycle 05) | PASS (deterministic check; review pending) |
| G02 Ledger | `tests/test_usage_ledger.py` (29) and the fail-closed runner tests; EXP-0050 reconstruction (66 of 67 sessions agree across two sources; session 38 explained) | PASS (tests); review pending |
| G03 Runner Recovery | real SIGKILL exercise, 14 of 14 verdicts on the final code; in-process drill at 5 kill points | PASS; review pending |
| G04 GitHub Delivery | the exercise's final-push failure, bounded retries and later verified delivery; every push read back with `ls-remote` | PASS; review pending |
| G05 Values F1 | pre-fix reproduction; 31 regression and adversarial tests; independent review PASS | PASS (fixed in values 0.3; not promoted) |
| G06 JavaScript | Node.js v24.22.2 and jsc: parity 415/415 | PASS |
| G07 Browser Extension | Chrome 156, headless, driven over the DevTools pipe: 7 of 7 smoke steps; a physical toolbar click, the real shortcut, chat sites and other browsers not tested | PASS for the automated steps; the rest UNKNOWN |
| G08 Trusted Evaluation | gates run from the trusted commit's snapshot; negative controls (a rewritten and re-pinned gate fails, a tampered trusted hash is replaced from git); sandbox probe 20 of 20 | PASS; review pending |
| G09 Governance | no human decision recorded on the pin, D1 to D8, the plans or any promotion | PENDING |
| G10 Research Readiness | the preregistration is an objective of the unattended cycle | UNKNOWN |

The founder's open decisions: the gate pin (`governance/PIN_PROPOSAL_C05.md`); D1 to D8 and draft
7's choices (`governance/PROTOCOL_D1_D8_REVIEW.md`); ADR-0004 to ADR-0006; values 0.3's frozen P1
question and any promotion (`reports/VALUES_02_SECURITY_REVIEW.md` §9); whether to delete the crash
dump the test Chrome uploaded (`reports/JS_BROWSER_VALIDATION.md`).

## Work log (unattended cycle)

- **Sessions 1 and 2** (06:28:30Z to 06:39:35Z): failed authentication; no work (§ Launch incident).
- **Session 3** (from 06:44:05Z): objective 1, the independent reviews of the preflight deliverables.
  Six fresh Reviewers on clean copies, briefs hashed before they started (06:50:42Z and 06:59:42Z):
  ledger, runner, sandbox and trusted gates, JavaScript and browser, governance and Linker v2, and a
  values 0.3 follow-up. All six reported between 07:04Z and 07:16Z. Outcomes and findings:
  `reports/INDEPENDENT_REVIEW_C05.md`; the session's commands and checks:
  `research/experiments/C05/session03/README.md`; runner patch proposals and the index of defects for
  the founder: `research/proposals/runner_patches/README.md`.

## Acceptance matrix after the independent reviews (session 3, 2026-11-06, about 07:20Z)

The matrix above is the status at launch and stays as it was. This one adds the outcomes of the
reviews (`reports/INDEPENDENT_REVIEW_C05.md`); the cycle's last session completes it.

| Gate | Evidence now | Outcome now |
|---|---|---|
| G01 Historical Integrity | the launch check; the governance review confirmed `pool.json` changed append-only and no EXP-0044 or EXP-0045 file changed since `dde1634` (its G4); the other historical records were not re-reviewed | PASS (deterministic check; partly reviewed) |
| G02 Ledger | review FAIL: one high finding (ledger F4: a lineage-span report hides open or later resumes, so fail-closed breaks for that form); EXP-0050 reproduces byte for byte; no current caller writes the broken form, so this run and EXP-0050 are unaffected | **FAIL** |
| G03 Runner Recovery | review FAIL: paused time is counted twice when an outage overlaps a backoff pause (runner F5, high; reproduced by session 3); R4's reattach has no test (F6); the real SIGKILL exercise refuses to run inside a runner session, so it was not reproduced (U3 UNKNOWN) | **FAIL** |
| G04 GitHub Delivery | review U4 PASS for the branch (failed final push recorded, bounded retries, no rewritten commits, `ls-remote` verification); live pushes verified at 06:34:03Z and 06:39:35Z; the tag retry is untested (runner F7) | PASS (branch); tag retry UNKNOWN |
| G05 Values F1 | the fix: pre-launch review PASS, follow-up V5 PASS (31 tests, three new mutants caught); the records: follow-up UNKNOWN (three findings without a disposition; the protocol defines no valid input domain) | PASS for the fix (not promoted); records UNKNOWN |
| G06 JavaScript | independently reproduced: Node.js v24.22.2 and jsc, parity 415/415 (js-browser J1, J2); the fixture misses 5 of 8 mutants (F1, medium) | PASS |
| G07 Browser Extension | the headless Chrome 156 record reviewed (J5a PASS: a real browser, 7 of 7 steps, with the approximations listed); the re-run was blocked by the sandbox (J5b UNKNOWN); a physical toolbar click, the real shortcut, chat sites and other browsers never tested | PASS for the automated headless steps (not reproduced); the rest UNKNOWN |
| G08 Trusted Evaluation | review FAIL: a root-level `json.py` or a planted `.pyc` can forge the trusted gates, and gating runs agent-written code unsandboxed (sandbox F1 to F3, high; F1 and F2 reproduced by session 3). No planted file found in the working tree at 07:18Z. The governance review passed the pin proposal's hashes and description | **FAIL** |
| G09 Governance | no human decision recorded on the pin, D1 to D8, the plans or any promotion | PENDING |
| G10 Research Readiness | the preregistration is not written yet (objective 4) | UNKNOWN |

**Founder's open decisions added by the reviews** (all PENDING; the earlier list above still holds):
the runner, ledger and trusted-gate fixes (index with proposed fixes and patch P01:
`research/proposals/runner_patches/README.md`); how a pin commit is to be authenticated, since the
manifest's commit carries an SSH signature git cannot verify (governance F4); whether the pool gets an
append-only check inside the pinned gates (governance F5); the protocol's valid input domain for keys
and values, which taskbook §5 requires and `docs/protocol/tbs-0.2.md` does not define (values
follow-up F2); Chrome's crash-folder upload setting before any further browser test (js-browser F7);
and the login for any future launchd run (§ Launch incident).

**Record addenda written by session 3** (dated, appended; the reviewed text is unchanged): the
Reviewer decision, push status and corrections at the end of `reports/TOKEN_LEDGER_AUDIT.md`,
`reports/RUNNER_RECOVERY_AUDIT.md`, `reports/JS_BROWSER_VALIDATION.md` and
`reports/VALUES_02_SECURITY_REVIEW.md`, and to the three governance packages (a PENDING status line
in each; each loophole's status at `bf3ad7f` in the pin proposal; the full D5 and D8 rows). Still to
do: a pool step recording D-02 for values 0.2 (values follow-up F5).

## Work log, continued (from session 4)

The work log above ends with session 3; later sessions continue it here, so that line numbers other
records cite above stay valid.

- **Session 4** (from 07:45Z; limit 09:15:34Z): the rest of objective 2.
  - **D-02 in the registry** (values follow-up F5): a dated note appended to values 0.2's `next`
    list in `research/candidates/pool.json`, with no status step, because D-02 freezes promotion
    and does not reject the candidate. Status stays `scored`. Record:
    `research/candidates/AUDIT-0002-values-0.2.md`. `research.pool check`: 0 problems before and after;
    107 pool-related tests OK; a structural check finds the change append-only, and its reversed
    control fails as it should. Addendum at the end of `reports/VALUES_02_SECURITY_REVIEW.md`.
  - **`reports/RESEARCH_INTEGRITY_RECONCILIATION.md`** (new): 14 statements of the first run's
    reports (H1 to H14) and 10 of Cycle 05's own preflight records (C1 to C10). Each links its
    original line and the record that corrects or qualifies it, and gives its kind (historical,
    proposed, approved). No earlier record was edited. Among them: the reported 2,634,054,006 tokens
    (sessions 1 to 64 plus calls) reconstruct to 2,634,397,343 for the same scope, and to 2,761,233,389
    for the whole run with sessions 65 to 67 (`research/experiments/C05/session04/token_figures.out`).
    Fact-checked by a fresh context (`research/review/c05/session04-factcheck/`: about 320 statements,
    19 problems, none high; every number held), and all 19 answered. Not yet independently reviewed.
  - **`research/proposals/CONTEXT_SELECTION_VNEXT.md`** (new, objective 4's first proposal; PROPOSED,
    PENDING the founder): the sender design of taskbook §10, built on the first run's evidence. On why
    the automatic senders omitted values, the records state one cause: the linker matched the
    message's words to few of the blind sender's concept names (EXP-0034). The proposal adds two
    inferences from the arm designs, that the sender's workspace was built without the message and
    that no step checked coverage before sending (on arm 3S, haiku passed 62 of 62 carried values
    and 0 of 102 not carried), and one lesson about measurement (score uses, not mentions;
    EXP-0047). The design's unit is a Selected Fact Set, rendered as prose or as a TBS packet from the
    same facts. Fact-checked by a second fresh context (`research/review/c05/session04-factcheck-csv/`:
    19 problems, none high, all answered). Not yet independently reviewed.
  - **A third fresh context checked the fixes** to both documents
    (`research/review/c05/session04-factcheck-fixes/`): all 38 findings answered; 8 new problems,
    none high, all answered.
  - Full suite and gates on the working tree after the pool change: 1,454 tests OK (skipped=1), all
    5 gates pass (`research/experiments/C05/session04/full_suite.txt`, `gates_check.txt`).
  - Commands and outputs: `research/experiments/C05/session04/README.md`.
- **Acceptance matrix:** no outcome changes in session 4. The matrix after the reviews (above) still
  holds. G05's records stay UNKNOWN until a Reviewer checks session 3's dispositions and AUDIT-0002;
  G09 is PENDING; G10 is UNKNOWN until the benchmark preregistration exists.
- **Session 5** (from 08:34:45Z; limit 10:04:45Z): objective 4's deterministic benchmark
  infrastructure, PROPOSED and PENDING the founder. Stdlib only, no model calls, no benchmark data
  read or written, no benchmark run.
  - `research/benchmarks/selected_fact_set.py` holds the Selected Fact Set of
    `research/proposals/CONTEXT_SELECTION_VNEXT.md` §4.1 as schema `tbs.sfs/0.1`. It provides:
    - the schema and §4.2's deterministic checks;
    - an input domain for rendered text that refuses every line break `str.splitlines` knows
      (U+2028 and U+2029 included), every control character and every invisible format character,
      the lesson of the values 0.2 F1 defect;
    - exact span checks and a canonical digest;
    - arm C (prose) and arm D (a `tbs.packet/0.2` built by the product's `packet02.build`), both
      rendered from one set;
    - the C/D fact-identity check. It reads the facts back from the delivered texts alone and
      requires both to equal the set's facts, in order, with nothing added.
  - `research/benchmarks/vnext_harness.py` provides:
    - arm assembly for A to D (B only when a summary text is supplied, since it needs a model call);
    - a seeded assignment from SHA-256 ranks and a Williams design, balanced for slot and
      carryover, which does not depend on the Python version, with a verifier;
    - dataset manifests with a verifier;
    - a CLI.
  - Tests: `tests/test_selected_fact_set.py` and `tests/test_vnext_harness.py`, 101 OK at the end.
  - A diagnostic smoke test without model calls passed on the synthetic test example. Commands and
    outputs: `research/experiments/C05/session05/README.md`. The choices the code makes where the
    proposal is open are listed in its docstring as decisions for the founder.
  - **A fresh-context check** ran on a clean copy (brief hashed before it started;
    `research/review/c05/session05-infra/`). Its answers: identity soundness FAIL, validation FAIL,
    canonical hash PASS, assignment PASS, manifests FAIL, tests PASS with gaps.
  - It reported 20 findings: 1 high, 5 medium, 3 "low to medium" and 11 low.
    - The high one: a packet's sender and receiver fields could carry text the check did not read.
      The session had found and fixed it independently while the check ran.
    - Every finding is answered in the record's §5. 17 are fixed. One was fixed in part at first
      (F7), and is fixed in full after the second check. Two are recorded for the founder and the
      preregistration (F17, empty directories; F20, the arms' wording).
    - The main fix: the identity check now also requires each arm to be byte for byte the canonical
      rendering of the set.
  - **A second fresh context checked the fixes** (`research/review/c05/session05-fixcheck/`): 7
    findings, none high. The two medium ones showed that a derived fact could still skip both source
    rules. Now only a fact labelled as the sender's inference may go without a source, and values
    must match as whole tokens. Five low ones are fixed, and one (which invisible characters to
    refuse) is left to the founder. Answers: the record's §11.
  - A rerun of the first checker's mutants, with 15 more for the fixes, kills 30 of 33. The 3
    survivors are redundant guards.
  - Both were development checks by other contexts of the same model. They are not the cycle's
    independent review of the infrastructure, which the review phase does.
  - G10 stays UNKNOWN: it needs the preregistration, which is next.
- **Session 6** (from 09:54:26Z; limit 11:24:26Z): objective 4's preregistration proposal, PROPOSED
  and PENDING the founder. No benchmark model call, no benchmark data read or written, no run.
  - **`research/proposals/BENCHMARK_VNEXT_PREREGISTRATION.md`** (new), taskbook §11's preregistration
    proposal for the sender design of `research/proposals/CONTEXT_SELECTION_VNEXT.md`.
    - **The arms.** A to D, with the C/D identity rule enforced by session 5's `assemble`. A
      recommended diagnostic arm C\* renders the gold facts with the same renderer as C; it gives
      the only selection-only contrast. B and C come from the same sender model and input, and B's
      word limit is C's word count. Elicitation is held fixed by a frozen sender-answers document.
    - **The hypotheses.**
      - H1, primary for Q1: C better than B. This tests the selection pipeline as a whole, not
        selection alone.
      - H2: C non-inferior to A within 0.05, tested only if H1 holds.
      - H3, primary for Q2: D against C, on the tasks with a valid SFS, decided as better, worse,
        equivalent within ±0.10, or inconclusive.
      - Length conditions are on message words. Decisions use t intervals. H1 has a ceiling guard.
    - **The outcomes.** The primary outcome is Task Completion Accuracy, scored on uses, not
      mentions. Critical Fact Coverage is the primary sender-side measure, reported but not
      deciding. All eleven metrics of taskbook lines 824 to 834 are defined.
    - **The tasks and the sample.** Difficulty rules, and a pilot on development tasks with frozen
      prompts, guard against the ceiling that EXP-0044 hit (full context 1.000, digest 0.992).
      - The sample is 60 tasks: power 0.864 for H1 at SD 0.25, the median of the first run's
        per-task SDs between arms that carry different values (0.198 to 0.294).
      - The figures are in `research/experiments/C05/session06/sample_size.out`, from committed
        records only.
    - **Randomization.** The founder records the seed after the task manifest hash is registered.
    - **What is left.** §10 lists what must still be built before any run, including two harness
      defects found by the check. `assemble` takes the intent from the SFS, unchecked, and the
      docstring's `assign` example fails. §12 lists 20 decisions for the founder. An appendix maps
      each requirement of taskbook §11 to its section.
  - **A fresh-context check** of the first version ran on a clean copy (brief hashed at 10:08:55Z,
    before it started; `research/review/c05/session06-prereg-check/`).
    - It found 23 problems, none high and ten medium. Two of the medium ones were also found by
      the session's own re-read.
    - Its answers: accuracy FAIL (minor), coverage PASS, statistics FAIL, design validity FAIL,
      governance PASS, consistency FAIL.
    - All 23 are answered in the record's §6: 20 fixed, 1 fixed in part (P5), and 2 (P1, P16)
      answered in the text. The harness code changes for those two are left for a later session.
  - **A second fresh context checked the fixes** (`research/review/c05/session06-prereg-fixcheck/`;
    inputs hashed at 10:31:17Z).
    - Of P1 to P23 it found 20 fixed and 3 fixed in part. Every new number, citation and quotation
      matched its source.
    - It found 13 new problems in the fixes, none high. The two medium ones:
      - checking the ceiling first could hide a clear loss by C;
      - a summary written short could block H1 through its length condition.
    - All 13 are answered in the record's §8. The answers have had no third check.
  - Both were development checks by the same model, not the cycle's independent review.
  - **Acceptance matrix:** no outcome changes. G10 stays **UNKNOWN**. Its evidence, an independently
    reviewable preregistration (taskbook line 959), now exists as a proposal. It needs the review
    phase's independent review before it can be PASS or FAIL.
- **Session 7** (from 10:55:08Z; limit 12:25:08Z): the handoff's items (a) to (c), all
  stabilization_work. No benchmark model call, no benchmark data, no run. Commands and outputs:
  `research/experiments/C05/session07/README.md`.
  - **(a) Two harness defects and a verifier** in `research/benchmarks/vnext_harness.py` (PROPOSED,
    PENDING the founder). The preregistration's fresh check found the defects.
    - **P1.** `assemble` now takes the task's frozen intent, as a required keyword argument. It
      refuses a frozen intent outside the SFS text domain, and an SFS whose intent is not the
      frozen one byte for byte. Arm A is built from the frozen intent. The CLI's `arms` needs
      `--intent`.
    - **P16.** The docstring's `assign` example now uses `t01 t02 ...`.
    - **`assign --verify RECORD.json --expect HASH`** (preregistration §10 item 6). `--expect` is
      required, because a record recomputed under another seed is self-consistent.
    - **Tests.** Six new tests at first, including P1's attack: an unsourced claim in the SFS's
      intent passes every SFS check and the C/D identity check, and only the new comparison
      refuses it.
    - **A fresh-context check of the change** (`research/review/c05/session07-harness-check/`).
      - Its verdicts: P1 PASS, after a 4,000-case fuzz; FAIL (mostly minor) on `assign --verify`,
        on the docstring, help and proposal, on the tests and on the rest.
      - Its findings: K1 (medium: the preregistration still described the old code, and its §9
        `arms` command failed) and K2 to K11 (low).
      - K1 to K9 are fixed. Among the fixes: refusals are now `SelectionFailure` or
        `HarnessDefect`, verification is type-strict, and every docstring command is run by a test.
      - K10 (read the intent from the task file) and K11 (arm B has no intent at its head) are
        recorded for the founder.
    - **After the answers.** The two modules have 115 tests, all OK. The mutation check catches 28
      of 29 mutants, including all of the checker's survivors; the one left is equivalent.
    - **The preregistration** is updated where it described the old code, each place marked with
      session 7. A dated note under its §9 hash table gives the new hashes; the old table stays.
  - **(b) Taskbook §14's ten fields**, checked in four reports, with a dated addendum after each:
    - `TOKEN_LEDGER_AUDIT.md`: fields 3, 5 and 6 were given only in part or not at all. The
      addendum gives the defect's and the fix's commits, the commands and the input hashes.
    - `RUNNER_RECOVERY_AUDIT.md`: fields 5 and 6 were given in part. The addendum gives the
      commands, says which scripts cannot run inside a runner session, and gives the hashes.
    - `VALUES_02_SECURITY_REVIEW.md`: fields 3, 5 and 6 were given in part. The addendum gives the
      defect's source commit (`442e3d0`), the commands and the hashes.
    - `RESEARCH_INTEGRITY_RECONCILIATION.md` already had all ten. Field 10 is now checked against
      the runner's log; field 9 stays PENDING.
    - No earlier line of any report was edited.
    - **A fresh fact-check of the addenda** (`research/review/c05/session07-addenda-check/`) found
      no wrong fact: all 19 hashes, the blobs, commits, dates and 15 commands were right. It found
      two medium gaps and 14 low ones, all answered in the addenda.
      - A1: field 6 left out `ledger.jsonl` and EXP-0050's code.
      - A2: `tests/test_agent.py` is runner v1's own test, so R4's repair has no test that v1
        fails, which corrects the runner report's §1 R4 row.
  - **(c) Draft briefs for the independent_review phase**: `research/review/c05/BRIEF_COMMON_REVIEW_PHASE.md`
    and the topic briefs `integrity`, `proposals`, `vnext-infra` and `p01`. Each is marked DRAFT; the
    launching session fills in the commit and the deadline, and hashes the briefs before a Reviewer
    starts.
  - **Gates on the working tree.**
    - After (a), from 11:03:40Z to 11:08:41Z: all 5 pass, 1,561 tests OK (skipped=1), F1 0.9388,
      equal to the champion (`research/experiments/C05/session07/gates_check_early.txt`).
    - After the answers to the harness check, from 11:24:49Z to 11:29:50Z: all 5 pass, 1,569 tests
      OK (skipped=1), F1 0.9388 (`gates_check_final.txt`).
    - On the last code, from 11:43:33Z to 11:48:33Z: all 5 pass, 1,570 tests OK (skipped=1), F1
      0.9388 (`gates_check_last.txt`).
  - **Two more fresh contexts checked the fixes** (`research/review/c05/session07-fixcheck/`),
    launched at about 11:31Z. Both reported by 11:39Z.
    - **The code.** No regression: the pinned hashes and session 5's smoke outputs reproduce. It
      found L1 (medium) and six low gaps.
      - L1: a driver fault (another task's SFS, a wrong intent) was a `SelectionFailure` whenever
        the SFS also failed another check. The driver's fields are now checked first.
      - Among the low ones, every JSON file the CLI reads is now read strictly.
      - After these answers: 116 tests OK, and the mutation check catches 34 of 35; the one left
        is equivalent.
    - **The addenda.** No wrong value. It found B1 (medium) and nine low gaps, all answered.
      - B1: the R4 correction now adds the runner Reviewer's U2-4 UNKNOWN and its F8, a window in
        which R4's reattach leaves a live agent unwaited.
      - Every git fact behind the addenda is saved by `research/experiments/C05/session07/addenda_facts.py`.
    - **A narrow third check of the addenda's answers** (`research/review/c05/session07-fixcheck2/`)
      found every fact right. It found C1 to C9, all low and all about wording, for example that
      F8's unsaved pid is the watchdog's. All are answered.
    - The code's answers to the second check, and the answers to the third, have had no check of
      their own. The code is in the review phase's `vnext-infra` topic.
  - All of these checks are development checks by other contexts of the same model, not the cycle's
    independent review.
  - **Acceptance matrix:** no outcome changes. G10 stays UNKNOWN until the review phase reviews the
    preregistration and the infrastructure.
- **Session 8** (from 12:05:15Z; limit 13:35:15Z): the review launches. Commands and outputs:
  `research/experiments/C05/session08/README.md`.
  - **The briefs.** Session 7's five draft briefs were made final and name the commit under review,
    `1087174` (session 7's commit). The common brief gained a reading rule: no reading of the
    development checks (`research/review/c05/session0*`) before a Reviewer's own checks are done,
    and no reading of the handoffs. It also gained a length note. All five briefs were hashed at
    12:09:52Z, before any Reviewer started.
  - **The clean copies.** Four `git archive` copies of `1087174`, one per Reviewer. Each matches
    the commit's 1,226 blobs exactly (`clean_copy_check.py`), and a negative control was flagged.
  - **Four independent Reviewers** started just before 12:10:15Z (the first time one printed),
    before the phase boundary, since
    everything under review was already committed: `integrity`, `proposals`, `vnext-infra` and
    `p01`. Deadline 13:00Z.
  - **The outcomes**, all replied by about 12:32Z (`reports/INDEPENDENT_REVIEW_C05.md`, section
    "Review phase"; reports verbatim in `research/review/c05/<topic>/REVIEW.md`):
    - **`integrity`: PASS**, with nine low findings. AUDIT-0002's pool change is append-only.
      Every H and C row matches its sources. Since `dde1634`, nothing changed in the first run's
      reports, EXP-0044's files or the frozen registry.
    - **`proposals`: PASS, and G10 PASS.** Every figure, hash and citation it checked reproduces
      from the commit, except one citation (F10). One medium finding, F5: nothing anchors the quality of arm B's summarizer
      prompt, though B is H1's comparator. Nine low findings.
    - **`vnext-infra`: FAIL**, with no high finding. The C/D identity rule fails at the text the
      receiver reads, through two medium findings:
      - F1: the identity check never reads back arm D's delivered markdown;
      - F2: a legal statement can forge headings and attribute lines in arm D.

      A third medium finding, F6, concerns arm A: its document ids are not checked. There are
      also five low findings. The rest holds under attack: the frozen intent, the digest, the
      seeded assignment, the verifier and the manifests.
    - **`p01`: UNKNOWN.** The patch applies, rebuilds and passes. One medium finding, F1: a
      `commit_message.txt` left by a session whose gates failed titles a later failed session. Three
      low findings.
  - **The acceptance matrix after these reviews.** Only these rows change; the others stay as
    in the matrix of session 3:

    | Gate | Evidence now | Outcome now |
    |---|---|---|
    | G01 Historical Integrity | the launch check; the `integrity` review's I6: the first run's reports, EXP-0044's files and the frozen registry unchanged since `dde1634`, and the pool changed only by additions and the status field its rules require. Its F9 (low): the preflight reworded two first-run sentences of `extension/INSTALL.md` in place, an instructions file, for the founder | PASS (deterministic check; reviewed) |
    | G10 Research Readiness | the `proposals` review: an independently reviewable preregistration (G10 PASS; F5 medium; its verdict says all ten of its findings should be fixed before registration). The `vnext-infra` review: FAIL for the infrastructure the preregistration cites, because the C/D identity rule fails at the delivered text (F1, F2), and arm A's document ids are not checked (F6). F2's fix waits on founder items 18 and 19 | PASS, as taskbook line 959 defines G10 (an independently reviewable preregistration); the infrastructure's FAIL is in the evidence |

  - **Gates on the working tree**, after the reviews were saved, from 12:35:10Z to 12:40:10Z: all 5
    pass, 1,570 tests OK (skipped=1), F1 0.9388, equal to the champion
    (`research/experiments/C05/session08/gates_check.txt`). The answers below change no code.
  - **The record answers** are dated addenda, each appended at the end of the file it answers:
    - P01's README (its F1 to F4);
    - AUDIT-0002 and the reconciliation report (integrity F1 to F9, field 9, and a new row H15);
    - the preregistration (proposals F2 to F6 and F9, with new founder items 21 to 26);
    - the context selection proposal (F7, F8, F10);
    - session 6's record (F1).

    **A development check of these answers and of these summaries**
    (`research/review/c05/session08-answers-check/FINDINGS.md`, from 12:45:54Z to 12:56:02Z) found
    17 problems:
    - two high: K1, F6 listed as a C/D identity failure; K4, an overstated agreement of the quoted
      powers;
    - one medium: K13, the preregistration's §3 claim about the task id left unqualified;
    - 14 low.

    Session 8 corrected all 17 in its own uncommitted text before the commit. The corrections
    have had no check of their own.
  - **Gates again**, with the answers in place, from 12:48:13Z to 12:53:14Z: all 5 pass, 1,570
    tests OK (skipped=1), F1 0.9388 (`research/experiments/C05/session08/gates_check_final.txt`).
  - **Open for the review phase.**
    - The infrastructure's code findings (`vnext-infra` F1 to F8), each with a fresh check. F2's
      format choice is founder item 18 of the preregistration's §12.
    - P01 stays a proposal for the founder.
- **Session 9** (from 13:07:44Z; limit 14:37:44Z; independent_review): a review of session 8's
  records, and the infrastructure's fixes. No benchmark model call, no benchmark data, no run.
  Commands and outputs: `research/experiments/C05/session09/README.md`.
  - **A correction to session 8's entry above** (`records-s08` F5): its "Gates again, with the
    answers in place, from 12:48:13Z to 12:53:14Z" ran on the draft answers, before the
    corrections, since it ended before the check of the answers did (12:56:02Z). The runner gated
    the corrected tree before committing it ("session 8 passed gates", 13:07:42Z, `runner.log`).
  - **`records-s08`, an independent review** of session 8's committed records at `ec49e32`, from a
    clean copy (brief hashed at 13:09:53Z; the Reviewer's last printed time 13:24:50Z): **FAIL**.
    - What holds: 808 lines added and 0 removed, all at file ends; nothing proposed called
      approved; every finding answered or open with a reason; the G01 and G10 rows each give one
      outcome with supporting evidence; 15 of the 17 earlier problems K1 to K17 corrected.
    - F1 (high): AUDIT-0002's addendum says two of six `pool.json` mutants get through the
      repeatable checks; four do, and one of them turns the note's NOT APPROVED into APPROVED.
      Answered by a dated correction in AUDIT-0002.
    - F2 to F7 (low): wording, a launch time, the gates statement above, a table row, the founder
      list. Answered in dated notes (`reports/INDEPENDENT_REVIEW_C05.md`, session 9's section).
  - **The infrastructure's fixes** (`vnext-infra` F1, F3 to F6 and F8), in
    `research/benchmarks/selected_fact_set.py`, `vnext_harness.py` and their tests (PROPOSED,
    PENDING the founder):
    - F1: `identity` now reads arm D's delivered markdown back with a strict reader,
      `parse_markdown`, so a renderer fault in the markdown fails it;
    - F3: a task id that is not a slug is a `HarnessDefect`; F6: document ids are checked against
      the text domain, and arm A's dropping of trailing newlines is documented;
    - F4: two `manifest` CLI gaps; F8: combining marks belong to a word;
    - F5: tests that kill the review's surviving mutants M8, M18 and R2.
    - F2 (statements shaped like markdown in arm D) and F7 (the Unicode version) stay for the
      founder: preregistration §12 items 18 and 19, and new items 27 (arm A's layout) and 28.
    - Tests: 116 before, 131 after, all OK. The new mutation check catches all 46 of its mutants
      (31 at first, 15 added after the checks below); session 7's still leaves its one equivalent
      mutant (1 of 35), and session 5's its three recorded survivors.
  - **A fresh check of the fixes** (`vnext-infra-fixes`), from a clean copy of `ec49e32` with the
    hashed patch applied (13:28:02Z to 13:44:54Z): **UNKNOWN**, no high finding. F1's fix held under
    attack (the review's faults and 13 more fail identity; 89,856 fuzzed texts, none accepted), and
    F3, F4, F6 and F8 are fixed without breaking legal input. FX1 (medium): the new reader raised
    `ValueError` on a Clarify label of more than 4,300 digits, so it was not total (it failed
    closed). FX2 to FX5 (low): six surviving mutants, `--verify ""`, the CLI's kind for a refused
    file name, two docstrings. All five answered (`research/review/c05/vnext-infra-fixes/fixes2.diff`).
    A narrow second check of those answers (14:00:46Z to 14:05:58Z): **UNKNOWN**; FX1 to FX5 answered
    correctly, and one older gap, FY1 (low): `identity` raised on a packet JSON with an integer of
    more than 4,300 digits. FY1 to FY3 (low) answered in `fixes3.diff`, which has had no check of
    its own.
  - **Gates on the working tree**: with the fixes as checked, from 13:31:25Z to 13:36:28Z, all 5
    pass, 1,583 tests OK (skipped=1), benchmark f1 0.9388, equal to the champion
    (`research/experiments/C05/session09/gates_check.txt`); with the answers, from 13:51:58Z to
    13:57:03Z, all 5 pass, 1,583 tests OK (skipped=1), benchmark f1 0.9388 (`gates_check_final.txt`);
    on the last code, from 14:08:31Z to 14:13:35Z, all 5 pass, 1,585 tests OK (skipped=1), benchmark
    f1 0.9388 (`gates_check_last.txt`).
  - **The acceptance matrix:** no outcome changes. G10 stays PASS as taskbook line 959 defines it,
    with the infrastructure's fixes (checked UNKNOWN twice, the second time for an older low gap;
    the last answers unchecked) in its evidence. G01 stays
    PASS (the `records-s08` Reviewer re-checked the historical refs).
  - **Open for the rest of the review phase:** an independent review of session 9's committed
    records and of `fixes3.diff`; P01 stays a proposal for the founder.
- **Session 10** (from 14:20:16Z; limit 15:50:16Z; independent_review): reviews of session 9's work, a
  runner defect (P02), and the infrastructure's last fixes. No benchmark model call, no benchmark data,
  no run. Commands and outputs: `research/experiments/C05/session10/README.md`.
  - **Corrections to session 9's entry above** (the `records-s09` review, F2 to F4, low; each checked
    against its source):
    - F2: "F2 to F7 (low) ... Answered in dated notes (`reports/INDEPENDENT_REVIEW_C05.md`, session 9's
      section)": F2, F3, F4 and F7 are answered there; F5 in session 9's entry itself; F6 in a note at
      the end of `research/experiments/C05/session08/README.md`.
    - F3: "F2 ... and F7 ... stay for the founder: preregistration §12 items 18 and 19, and new items
      27 (arm A's layout) and 28": F2 is items 18 and 19 and F7 is new item 28; new item 27 is the rest
      of `vnext-infra` F6 (arm A's trailing newlines and document delimiters), whose code part was fixed.
    - F4: "FX2 to FX5 (low): six surviving mutants": under FX2, 11 of the checker's 15 mutants survived,
      and seven are not equivalent (the six it showed, and O6) (`research/review/c05/vnext-infra-fixes/REVIEW.md`
      lines 73 and 82).
  - **`vnext-infra-fixes3`, an independent review** of session 9's code at `ba8c39c` (`fixes3.diff` and
    the whole patch chain), from a clean copy (14:24:09Z to 14:37:10Z): **UNKNOWN**. The chain gives the
    committed files byte for byte; tests and the three mutation checks reproduce session 9's numbers.
    F1 (medium): `identity` still raised on a digest-valid packet whose concept `attributes` is not an
    object; F2 to F4 low. Answered in `research/review/c05/vnext-infra-fixes3/fixes4.diff` (136 tests
    OK; a new mutation check, 0 of 11 survive). A narrow fresh check of `fixes4.diff` (14:46:46Z to
    14:50:55Z): **UNKNOWN**; F1 to F3 answered correctly (1,641 crafted packets, no exception, none
    wrongly passed); FZ1 and FZ2 (low: a docstring, and an older gap in `parse_prose`) left open for the
    founder, so the committed code is the code that check read.
  - **`records-s09`, an independent review** of session 9's records (14:24:04Z to 14:38:15Z):
    **UNKNOWN**, F1 to F5 all low; append-only, governance, completeness and the matrix statements PASS.
    Answered: AUDIT-0002 (F1), this entry (F2 to F4), session 10's section of
    `reports/INDEPENDENT_REVIEW_C05.md` and a note at the end of session 9's README (F5: each saved
    reply is the reply plus one final newline).
  - **P02, a runner defect** found by session 10 while reading the title code for a revised P01
    (`research/proposals/runner_patches/P02-agent-file-links/README.md`; proposed high, PENDING the
    founder): the unsandboxed runner reads `orchestrator/state/commit_message.txt`, `handoff.md`,
    `handoff.json`, `REQUEST_FINISH`, and rewrites the cycle report, with calls that follow symbolic
    links and block on FIFOs. Reproduced only in temporary repositories with a fake secret: it reached a
    pushed commit title, the next prompts, and the pushed report and checkpoint JSON; the report was
    written through a link to a file outside the repository; a FIFO blocked the runner. **An independent
    review (`p02`, 14:38:52Z to 14:48:50Z): FAIL for the proposed patch; the defect confirmed, "high"
    right.** It found more: a directory in any of those paths stops or crashes the runner, patched or
    not (F3, high); hard links still leak through the patch, and whether the sandbox allows an agent to
    make one to a read-denied file is UNKNOWN (F4, medium); three protections untested (F2, medium).
    Recorded in a dated addendum; a revised patch is for the founder.
  - **Gates on the working tree**, with the code answers in place (some records were still being
    written; no test reads them), from 14:49:16Z to 14:54:22Z: all 5 pass, 1,590 tests OK (skipped=1; 1,585 at session 9 plus 5 new), benchmark f1
    0.9388, equal to the champion (`research/experiments/C05/session10/gates_check.txt`); the
    planted-file check: no shadowing module, 0 caches that would load code differing from its source
    (`pyc_and_shadow_check.txt`). The runner gates the committed tree again.
  - **The acceptance matrix:** no outcome changes. G03 stays **FAIL**, now also for P02 (taskbook §4's
    permissions audit, "Prohibit: ... Secret extraction"; P0 acceptance "permission-boundary negative
    controls"). G08 stays **FAIL**. G10 stays PASS as taskbook line 959 defines it; G01 stays PASS (the
    `records-s09` Reviewer re-checked the refs at `ba8c39c`); G09 PENDING.
  - **Open:** the final report (from 16:04:01Z). For the founder: P02 and a revised patch, the sandbox's
    hard-link behaviour, FZ1 and FZ2, and P01's F1 to F4.
  - **`records-s10`, an independent review of session 10's own records** as an uncommitted patch
    (14:56:43Z to 15:04:45Z): **UNKNOWN**, F1 to F6 all low; append-only, governance, completeness, the
    corrections and the matrix statements PASS. Answered in dated notes (session 10's section of
    `reports/INDEPENDENT_REVIEW_C05.md`, the P02 README, `research/experiments/C05/session10/evidence.txt`
    and `README.md`). Two of them concern this entry:
    - F2: the `records-s09` outcome above, with its checks: B1, B2 and B7 FAIL on low findings only;
      B3 to B6 and B8 PASS.
    - F5: "G03 stays **FAIL**, now also for P02" above: G03 ("Real crash-resume test and state
      validation") is FAIL on its existing evidence (runner F5, high). P02's directory case bears on its
      state validation; P02's secret-read part is a §4 P0 acceptance item ("permission-boundary negative
      controls") that no §13 row names. The final report should name it among the blockers, not as a
      G03 reason.
    These answers have had no check of their own.
- **Session 11** (from 15:15:35Z; limit 16:45:35Z; independent_review until 16:04:01Z, then
  final_report): a check of session 10's answers, and the final report below. No benchmark model call,
  no benchmark data, no run. Commands and outputs: `research/experiments/C05/session11/README.md`.
  - **`records-s10-answers`, a narrow independent check** of session 10's answers to the `records-s10`
    review, from a clean copy of `8e4b28f`. The brief was hashed at 15:17:36Z; the Reviewer's printed
    times run from 15:17:47Z to 15:26:16Z.
    - **Outcome: UNKNOWN**, with G1 to G6 all low.
    - A1 PASS: after the reviewed patch, the commit only appended.
    - A4 PASS: governance.
    - A2, A3 and A5 FAIL, on low findings only.
  - **The answers** are dated notes:
    - session 11's section of `reports/INDEPENDENT_REVIEW_C05.md` (G1, G5);
    - the P02 README (G1, G4);
    - §8 of session 10's README (G3);
    - `research/experiments/C05/session10/evidence.txt` (G6);
    - the next bullet (G2).
  - **G2, a correction to session 10's last bullet above.** Read the `records-s10` outcome with its
    checks: R1, R2 and R7 FAIL (low only: F2; F1 and F3; F4 and F6), and R3 to R6 and R8 PASS
    (`research/review/c05/records-s10/REVIEW.md`, its checks table).
  - **The final report** is the next section. Session 11 drafted it in a git-ignored scratch file
    from about 15:23Z. A fresh check read it as an uncommitted patch (recorded at the end of this
    file), and it was appended here after 16:04:01Z.
  - **Evidence files** in `research/experiments/C05/session11/`:
    - `history_diff_dde1634_8e4b28f.out` and `history_diff_1087174_8e4b28f.out` (G01);
    - `tags.out`;
    - `pyc_and_shadow_check.txt` and `pyc_and_shadow_check_stamped.txt`;
    - `ledger_spans.py`, `ledger_spans.out` and `ledger_spans_stamped.out`;
    - `usage_totals_early.txt` and `usage_totals.txt`;
    - `agent_files_check.txt`;
    - `gates_check.txt`.
  - **The acceptance matrix:** no outcome changes before the final report.

## Final report (written by runner session 11, 2026-11-06, in the final_report phase)

**Status: final.** This section is the cycle's final report: the acceptance matrix (taskbook §13),
the status of each deliverable in the terms of taskbook §14, the answers to taskbook §17 A to D, and
one recommendation (§17 E). It supersedes the "Status: in progress" line at the top of this file. The
earlier matrices (at launch, after session 3's reviews, and session 8's G01 and G10 rows) stay as
they were written. When the runner closes the cycle at 18:28:01Z it appends its own record block
after this section: the cycle's active, paused and idle time, the session count, the final commit,
its push and tag, and the usage ledger's totals. Those figures are the runner's; this section does
not predict them. Facts below come from the cited records or from commands session 11 ran
(`research/experiments/C05/session11/`).

### What ran

- **Window:** 2026-11-06T06:28:01Z to 18:28:01Z, fixed at the runner's `init`. Pauses never extend
  it. There is no Cycle 06 and no new 48-hour run.
- **Sessions:** sessions 1 and 2 failed authentication 2 to 3 s after starting (06:28:33Z, 06:34:05Z).
  Their backoff pauses were 300 s and 600 s. The operator relaunched the same run detached at
  06:41:48Z (§ Launch incident). Sessions 3 to 10 did the cycle's work, from 06:44:05Z to 15:15:32Z.
  Session 11 started at 15:15:35Z (`orchestrator/state/runner/runner.log`, read-only). No working
  session ran from 06:28:01Z to 06:44:05Z, so the cycle did not have 12 hours of working time.
- **Pushes:** all 10 session commits so far, from `da8aa56` (06:34:03Z) to `8e4b28f` (15:15:35Z),
  were pushed to `origin/dev/tbs-stabilization-cycle-05`, and each was logged "(verified)" by the
  runner's read-back. No push failed during the cycle. The push-failure recovery was exercised only
  in the preflight (EXP-0051).
- **Two runner defects will show in the runner's block** (the founder should read it with these in
  mind):
  - Runner F3 (medium; P01): the block's "committed after passing gates" count will include
    sessions 1 and 2, which failed.
  - Runner F4 (low): failure-backoff pauses are recorded over time the runner spent gating. The
    first, 300 s, lay wholly inside it, so part of the gating time counts as paused.

### Acceptance matrix (final)

One outcome per gate, as taskbook §13 (lines 948 to 959) defines it. Reviews are summarized in
`reports/INDEPENDENT_REVIEW_C05.md`, with each full report in `research/review/c05/<topic>/REVIEW.md`.

| Gate | Required evidence (§13) | Evidence | Outcome |
|---|---|---|---|
| G01 Historical Integrity | Original Git refs and historical evidence preserved | The tags `tbs-cycle-01` to `-04` still peel to `1133bfb`, `d88f5fd`, `353b404` and `dde1634`, as at the preflight. `dev/tbs-autonomous-research` is still `dde1634`, and `origin/main` (remote-tracking) is still `c0982ec` (session 11: `tags.out`, `git branch -a`). From `dde1634` to `8e4b28f`, 717 paths changed and 0 were deleted. The only edited files are the 9 that were already edited at `1087174`: code, instructions and documentation, and the pool's status field. The `integrity` review found no historical record changed (I6 PASS; its F9, low: two reworded lines in `extension/INSTALL.md`). One code file had lines inserted, and every other path was added (`history_diff_dde1634_8e4b28f.out`). Since `1087174`, 7 files were edited, and every other changed record only had lines appended. The 7 are the 2 benchmark modules under development and the 5 review briefs, which were drafts that session 8 made final before any Reviewer used them (`history_diff_1087174_8e4b28f.out`). Reviews: `integrity` PASS; `records-s08` and `records-s09` re-checked the refs | **PASS** |
| G02 Ledger | Accounting reconciliation and recovery tests | The ledger review: FAIL. F4 (high): a lineage-span usage report hides open or later resumes, so fail-closed breaks for that form; no current caller writes it. F5 (medium): the runner's `started` event and its no-result path have no test. The 29 ledger tests and the fail-closed runner tests pass, and EXP-0050 reproduces byte for byte. The fix is in write-protected code (PENDING) | **FAIL** |
| G03 Runner Recovery | Real crash-resume test and state validation | The runner review: FAIL. F5 (high): paused time is counted twice when an outage overlaps a backoff, which breaks taskbook mandatory property 6 and the crash test's item 8 (lines 381 and 401). R4's reattach has no test (F6), and F8 leaves an agent unwaited. The preflight's real SIGKILL exercise (14 of 14 verdicts) was not reproduced by a Reviewer: it refuses to run inside a runner session (U3 UNKNOWN). P02 F3: a directory in an agent-writable path ends the runner's dispatch, with `stopped_error`, `usage_unknown` or an exception depending on the path (shown on temporary copies of the live runner's blob) | **FAIL** |
| G04 GitHub Delivery | Push-failure recovery and confirmed remote SHA | In the preflight exercise a failed final push was recorded, retried within bounds, and later delivered and verified (runner U4 PASS for the branch). In this cycle, 10 of 10 session pushes were read back and verified. The tag retry has no test (runner F7, medium), and the cycle's last push and its tag happen after this report | **PASS** (branch delivery; tag retry untested) |
| G05 Values F1 | Pre-fix reproduction and post-fix regression suite | The reproduction on the unchanged values 0.2 code (EXP-0049). The follow-up's V3b reproduced its output: the same sha256 prefix, and the four F1 lines verbatim. The order relative to the fix is self-reported, and git cannot show it (V3b: "PASS (output); ordering UNKNOWN"). Also 31 regression and adversarial tests (V5 PASS; three mutants of the fix caught). Pre-launch review PASS. The follow-up was UNKNOWN for the records and for the input domain, which the protocol does not define (its F2; a protocol decision, PENDING). The fix exists only in candidate values 0.3 (`a6f6d64`). Values 0.2 is unchanged and NOT APPROVED (D-02) | **PASS** (the fix; nothing promoted) |
| G06 JavaScript | Real Node.js test execution | Node.js v24.22.2 and jsc: parity 415/415, reproduced by the `js-browser` Reviewer (J1, J2). Limits: the fixture misses 5 of 8 mutants (F1, medium), and the Node binary sits in a scratch folder | **PASS** |
| G07 Browser Extension | Actual browser smoke test | A real Chrome 156, headless, loaded the packaged extension and passed 7 of 7 steps over the DevTools protocol (preflight). The Reviewer checked the record (J5a PASS) but could not re-run it because the sandbox blocked Chrome (J5b UNKNOWN). Never tested: a physical toolbar click, the real shortcut, a chat site, a headed window, another browser | **PASS** (automated headless test only) |
| G08 Trusted Evaluation | Gate integrity and negative controls | The sandbox review: FAIL. F1 to F3 (high): a root-level `json.py` or a planted `.pyc` forges the trusted gates, and gating runs agent-written code unsandboxed. F4 (medium): `unit_tests` passes on its exit status alone. The live negative controls held (S2 PASS). No planted file was found by session 3 at 07:18Z, by sessions 8, 9 and 10, or by session 11 at 15:49:39Z. Session 11's run found 318 `.pyc` files, 0 that would load code differing from its source, and no root-level name shadowing a standard module (`pyc_and_shadow_check_stamped.txt`; its earlier run, `pyc_and_shadow_check.txt`, gave the same) | **FAIL** |
| G09 Governance | Human approval status explicitly recorded | `governance/FOUNDER_DECISIONS_C05.md` still reads "(none yet)" under "Decisions recorded after this file was written". So none of these has a human decision: the gate pin, D1 to D8, ADR-0004 to ADR-0006, any promotion, the proposals' founder items, the runner patches | **PENDING** |
| G10 Research Readiness | Independently reviewable benchmark preregistration | The `proposals` review: PASS, and G10 PASS (F5, medium: nothing anchors the quality of arm B's summarizer prompt). The infrastructure it cites failed `vnext-infra` at `1087174`. Four later checks of its fixes gave UNKNOWN, and the low gaps FZ1 and FZ2 stay open. No run | **PASS** |

**Blockers that no §13 row names.** Taskbook §4's P0 acceptance (line 440) also requires
"permission-boundary negative controls" before another long autonomous run is authorized, and §4
lists "Prohibit: ... Secret extraction" (lines 427 and 431). Two defects fail this:

- **P02:** the unsandboxed runner follows symbolic links in files agents can write. Through them, a
  file the sandbox denies the agent reaches a pushed commit title, the next prompt and the pushed
  report. This was reproduced only in temporary repositories with a fake secret. The `p02` review
  confirmed the defect and that "high" is right, found the proposed patch not sufficient, and left
  the reach of hard links UNKNOWN.
- **Sandbox F2:** gating runs agent-written tests with the runner's privileges.

Runner F3 (medium) also matters for the records: failed sessions are committed and pushed as
"verified progress" (`da8aa56`, `bf3ad7f`; title patch P01).

### Deliverables in the terms of taskbook §14

"Independently reviewed" means a fresh Claude context (an Agent-tool subagent) working on a clean
copy (§ How the cycle is executed). Every one of those Reviewers is a Claude model, so none of these reviews is a human or
different-model assessment. "Human approved" is "no" throughout, because no human decision is
recorded (G09).

| Deliverable | Implemented | Tested | Independently reviewed | Now |
|---|---|---|---|---|
| Usage ledger v2 (`orchestrator/usage_ledger.py`, `usage_sources.py`) | yes (preflight) | 29 ledger tests, 2 fail-closed runner tests | **FAIL** (ledger F4 high; F5 medium) | **FAILED**; fixes PENDING the founder |
| Historical token reconciliation (EXP-0050, `reports/TOKEN_LEDGER_AUDIT.md`) | yes | reproduces byte for byte (L6) | inside the ledger review: L6 PASS; L8 FAIL (2 claims not supported by the file they cite: ledger F8's three probe token figures; corrected by addendum) | done where sources permit. The reported 2,634,054,006 tokens reconstruct to 2,634,397,343 for the same scope (`research/experiments/C05/session04/token_figures.out`) |
| Runner v2 (R1 to R5, E6, E7, E9; watchdog; persisted stages; delivery) | yes | drill at 5 kill points; real SIGKILL exercise 14 of 14 (preflight) | **FAIL** (runner F5 high; F1, F3, F6, F7 medium) | **FAILED**; PENDING |
| Fail-closed budget | yes | the fail-closed runner tests | PASS for the runner as configured (ledger L5), with F4 as the caveat | held in this run |
| Trusted gate snapshot | yes | 15 snapshot tests | **FAIL** (sandbox F1 to F4) | **FAILED**; PENDING |
| Agent sandbox profile and probe | yes | probe 20 of 20 | live controls PASS (S2); prohibitions FAIL (S1, through F2); P02 found later | **FAILED** for the permission boundary; PENDING |
| Values 0.3, the REV-0006 F1 fix (`candidate/values-0.3-f1`, `a6f6d64`) | yes, in a candidate | 31 tests (EXP-0049) | PASS (pre-launch); follow-up UNKNOWN (records, input domain) | fix done, **not promoted**; promotion PENDING (`reports/VALUES_02_SECURITY_REVIEW.md` §9) |
| JavaScript parity (Node.js v24.22.2, jsc) | the tests existed; first run in Cycle 05's preflight | 415/415 | PASS (J1 to J3) | done; fixture gap (F1) |
| Extension package | yes | two builds byte-identical | PASS (J4) | done; not published (D-04) |
| Browser smoke test (Chrome 156, headless) | yes | 7 of 7 steps | the record PASS (J5a); re-run UNKNOWN (J5b) | done for headless automation; interactive use UNKNOWN |
| Pin proposal, D1 to D8 review, gates and data inventory (`governance/`) | prepared | the inventory's `--check`; 236 hashes recomputed (G3) | PASS (governance; F4 and F5 for the founder) | **PENDING** |
| Linker v2 registry correction (AUDIT-0001; pool steps `scored`, `rejected`) | yes | `research.pool check` | PASS (governance G4; `integrity` I6) | done (D-03 is the founder's decision) |
| D-02 in the registry (AUDIT-0002) | yes (an appended note) | `research.pool check` | PASS (`integrity`); `records-s08` F1 corrected: nothing repeatable protects the note | done; its protection PENDING (governance F5) |
| `reports/RESEARCH_INTEGRITY_RECONCILIATION.md` | yes | fact-checked by fresh contexts | PASS (`integrity`) | done |
| `research/proposals/CONTEXT_SELECTION_VNEXT.md` | yes | fact-checked | PASS (`proposals`) | **PENDING** (§7 items 1 to 7) |
| `research/proposals/BENCHMARK_VNEXT_PREREGISTRATION.md` | yes | sample-size script from committed records | PASS, and G10 PASS (`proposals`; F5 medium open) | **PENDING** (§12 items 1 to 28); not run |
| vNext benchmark infrastructure (`research/benchmarks/selected_fact_set.py`, `vnext_harness.py`) | yes | 136 module tests; four mutation checks | FAIL at `1087174` (`vnext-infra`); four checks of the fixes UNKNOWN | **PENDING**; FZ1 and FZ2 (low) open |
| Runner patch P01 | a proposal, not applied | its test fails on `bf3ad7f` and passes patched | UNKNOWN (`p01`; F1 medium) | **PENDING** |
| Runner defect P02 | a proposal, not applied | 7 scenarios in temporary repositories | FAIL for the patch; defect confirmed (F3 high) | **PENDING**; a revised patch needed |

The cycle's own records were reviewed as well:

- `records-s08`: FAIL (one high finding, corrected).
- `records-s09` and `records-s10`: UNKNOWN (low findings only, answered).
- `records-s10-answers`, session 11's narrow check of session 10's answers: UNKNOWN (low findings
  only, answered).

### Answers to taskbook §17

**A. Research infrastructure.**

- **Is the token ledger now reliable enough?** For this run's form of use, it worked (ledger review
  L7: the live run PASS). At 15:49:39Z it held 11 invocations and 484,690,370 tokens, with no
  conflict, duplicate or corrupt row (`usage_totals.txt`, which saves the time). The one open item was
  session 11 itself, still running. Session 11's first run, at 15:19:59Z by its own `date -u`, gave the
  same figures (`usage_totals_early.txt`). All 21 of the ledger's rows are invocation spans, so F4's
  form did not occur (`ledger_spans_stamped.out`). The fail-closed rule held as
  configured (ledger L5 PASS).

  As a general instrument it is **not yet** reliable enough. F4 breaks taskbook §3's P0 acceptance
  ("subagent/resume usage is included") for the resume form the module defines, and F5 leaves the
  runner's `started` and no-result paths untested. The historical gap is reported, not invented:
  `reports/TOKEN_LEDGER_AUDIT.md` and `reports/RESEARCH_INTEGRITY_RECONCILIATION.md`.

- **Can the runner recover safely?** **Not yet.** In this cycle it handled two failed sessions with
  backoff, a graceful stop and the operator's relaunch, and every pause was recorded. But four
  defects stand:
  - F5: paused time is double-counted after an outage that overlaps a backoff (this run escaped it
    only because the relaunch came 133 s after the stop);
  - F6 and F8: R4's reattach is untested and has a window in which an agent goes unwaited;
  - F3: failed sessions are committed as "verified progress";
  - P02: agent-writable files are followed as links, and a directory there stops the runner.

  The real SIGKILL exercise ran once, in the preflight, and no Reviewer has reproduced it.

- **Are GitHub pushes durable?** For the branch, yes on this cycle's evidence: 10 of 10 pushes were
  read back and verified, and the preflight showed recovery from a failed final push. The tag retry
  has no test (F7). The Reviewers had no network, so their checks rest on the runner's read-back and
  the local remote-tracking refs, not on GitHub itself.

**B. Protocol safety.**

- **Was the values 0.2 F1 defect repaired?** In a candidate, yes. Values 0.3
  (`candidate/values-0.3-f1`, `a6f6d64`) escapes every character of categories Cc, Cf, Zl, Zp and Cs
  inside the four JSON tokens where the forgery happened: marked keys, non-string values, the
  `- attributes:` value and non-string answers. So no line boundary is left in them. Raw text fields
  keep 0.2's documented limit (`reports/VALUES_02_SECURITY_REVIEW.md` §3, §7).

  The defect was reproduced on the unchanged 0.2 code. The record's "before any fix" time is
  self-reported, and git cannot show the order (follow-up V3b). 31 regression and adversarial tests
  cover it, and an independent review gave PASS. Values 0.2 itself is unchanged and **not approved for promotion**
  (D-02).

  Compression after the fix: x0.6844 of the control's characters on EXP-0040's 62 packets, the same
  as 0.2, because the text is byte-identical there. On the 60 seeded packets where 0.3 differs, the
  follow-up Reviewer measured +300 characters (x1.0116). The token measurement was not rerun, since it
  needs model calls, and the earlier 22% record is unchanged.

- **What remains before promotion can be reconsidered** (`reports/VALUES_02_SECURITY_REVIEW.md` §9 and
  its addenda, all PENDING the founder):
  - the frozen P1 property;
  - the raw-text limit;
  - a held-back batch for 0.3, a receiver measurement on packets that contain escapes, and a decision
    on REV-0006 F2 to F10;
  - whether a values rendering should be promoted at all under D-01;
  - the valid input domain for keys and values, which taskbook §5 says the protocol must define;
  - whether the rendering must be injective (pre-launch F3).

**C. Product readiness.**

- **Did the JavaScript tests actually run?** Yes. Their first execution was in Cycle 05's preflight
  (§ Baseline). Under Node.js v24.22.2 and jsc, parity was 415/415, and an independent Reviewer
  reproduced it. The fixture's
  weakness (F1) and the parity script's exit status (F2, low) are recorded in
  `reports/JS_BROWSER_VALIDATION.md`.
- **Was the browser extension tested in a real browser?** Only headless and automated. A real
  Chrome 156 ran 7 of 7 smoke steps over the DevTools protocol in the preflight, and the record was
  reviewed. No record shows the extension used by a person in a headed browser, and it was not run on
  a chat site or in another browser.
- **Before any further browser test**, the founder should decide Chrome's crash-folder upload setting
  (js-browser F7) and whether to delete the dump the test Chrome uploaded.
- Nothing was released or published (D-04).

**D. Scientific validity.**

- **Are the gates and datasets properly governed?** **Not yet.**
  - The data are intact: `research.frozen check` gives "ok: 240 entries, 0 problems", and the
    inventory's 236 hashes recompute (governance G3, G6).
  - The gates that guard them can be forged from files a session may write, and they run
    agent-written code unsandboxed (G08).
  - No re-pin of the trusted manifest has a human decision (G09). A pin commit's signature alone
    cannot show that the founder made it (governance F4).
  - The registry has no append-only check inside the pinned gates (governance F5; `records-s08` F1).

- **Can a future benchmark distinguish information selection from message formatting?** By design,
  yes; it has not been demonstrated.
  - In the preregistration, arms C and D carry exactly the same selected facts. The identity check
    reads both delivered texts back and refuses any difference, so D against C (H3) is a format
    contrast at fixed content.
  - C against B (H1) tests the selection pipeline as a whole, not selection alone. The diagnostic arm
    C\* (the gold facts, rendered by the same renderer) gives the selection-only contrast.
  - Open before a run:
    - founder items 18 and 19 (statements shaped like markdown in arm D; D's delivered form);
    - the `proposals` review's F5 (arm B's summarizer prompt);
    - a pilot;
    - a new authorization (§12 item 20; D-07).

### E. Recommendation: CONDITIONAL GO

**CONDITIONAL GO.** Approve a next bounded research cycle only after these blockers are resolved.
Each fix must be independently reviewed from a clean copy, and the preflight's nine mandatory gates
must be re-run on the fixed runner.

1. **Trusted evaluation (G08).**
   - Isolate the gate process: `-I`, `cwd` the trusted snapshot, and a runner-owned
     `PYTHONPYCACHEPREFIX` (sandbox F1, F3).
   - Run agent-written tests and code without the runner's privileges (F2).
   - Make `unit_tests` count the tests that ran (F4).
   - Then the re-pin, which is the founder's decision (`governance/PIN_PROPOSAL_C05.md`), with a way
     to authenticate the pin commit (governance F4).
2. **The permission boundary.**
   - A revised P02 that refuses links, FIFOs, directories and multiply linked files, with a check of
     its own. It also needs tests for each protection (p02 F2, medium) and a bound on the report read
     (p02 F5, low).
   - The founder's test, in a disposable environment, of whether the agent sandbox allows `link(2)`
     to a read-denied file.
   - The probe's gaps (sandbox F7, medium): it never tested the Keychain credential helpers or a push
     to the HTTPS remote.
3. **Runner recovery (G03).**
   - Fix F5's time accounting.
   - Add tests for R4's reattach (F6), F8 and R2's tag retry (F7).
   - A real SIGKILL exercise reproduced by a Reviewer outside a runner session.
4. **The ledger (G02):** fix F4 and test F5's paths.
5. **Failed sessions:** runner F3 and P01 (P01's own F1 to F4), merged by hand with P02.
6. **The login** for any unattended run under launchd (§ Launch incident).
7. **The founder's decisions the research needs:**
   - the preregistration (its §12 items, item 1 first) and the companion proposal's §7;
   - a new authorization for the pilot and the run (§12 item 20; D-07).

**Why not GO:** three P0 gates are FAIL (G02, G03, G08). Taskbook line 440 makes the runner's
recovery tests and permission-boundary negative controls a condition "before another long autonomous
run is authorized". Under G08, a research cycle's gate results could be forged.

**Why not NO-GO:** every FAIL rests on a reproduced defect with a described fix
(`research/proposals/runner_patches/README.md`). So far as the checks found, none of the high
defects affected this cycle's results:
- no planted file (G08);
- no lineage-span report (G02);
- no outage longer than the heartbeat gap (G03);
- no link, FIFO or directory in place of an agent file. Session 11's `find` at 15:36:08Z listed no
  link or FIFO in the repository, and the agent files were regular files
  (`research/experiments/C05/session11/agent_files_check.txt`).

Two lower findings did occur live: runner F3 and F4 (§ What ran). The research the next cycle would
do is set out in a preregistration, PENDING the founder, that passed independent review (G10).
Remaining time or tokens are not a reason for this recommendation. At 15:49:39Z the run had used
484,690,370 tokens of its 1,200,000,000 ceiling.

### Taskbook §12, hours 11 to 12: the closing items

| Item | Done? |
|---|---|
| Run the agreed test suite | The runner gated every session's commit with the full gates. The last full run inside a session was session 10's, from 14:49:16Z to 14:54:22Z: 1,590 tests OK (skipped=1), all 5 gates pass, f1 0.9388, equal to the champion. Session 11 ran them on its working tree from 15:29:19Z to 15:34:22Z, with its answer notes in place and before this section was appended. All 5 passed: 1,590 tests OK (skipped=1), f1 0.9388 (`research/experiments/C05/session11/gates_check.txt`). No test reads this file or `reports/INDEPENDENT_REVIEW_C05.md`; the one test that names this file reads a temporary repository's copy |
| Execute negative controls | The Reviewers' mutants and probes, recorded in each review; the planted-file check, by session 11 at 15:49:39Z |
| Verify no historical evidence was altered | G01 above |
| Produce the independent review report | `reports/INDEPENDENT_REVIEW_C05.md` |
| Check GitHub remote synchronization | the runner's verified read-back for every push. Sessions have no network, so session 11's `origin/*` refs are the local remote-tracking refs |
| Generate the final stabilization report | this section |
| Stop dispatching new tasks at the authorized deadline | the runner's, at 18:28:01Z; its block records it |

### What stays with the founder (all PENDING)

- The gate re-pin: `governance/PIN_PROPOSAL_C05.md`.
- D1 to D8 and draft 7's choices: `governance/PROTOCOL_D1_D8_REVIEW.md`.
- ADR-0004 to ADR-0006.
- Values 0.3's §9 decisions and any promotion. Values 0.2 stays not approved; linker v2 stays rejected
  for promotion.
- The protocol's valid input domain.
- The preregistration's §12 items 1 to 28, and the companion proposal's §7 items 1 to 7.
- Every runner, ledger and gate fix: `research/proposals/runner_patches/README.md`, with P01, P02 and
  the Reviewers' findings.
- The sandbox's `link(2)` behaviour; how a pin commit is authenticated; an append-only check for the
  pool.
- Chrome's crash-folder setting and the uploaded dump.
- The login for launchd runs.
- Any next cycle (D-07).

### What this report does not claim

- That TBS communicates more efficiently than plain messages: no experiment in this cycle compared
  them. The gates' elicitation benchmark only checks for regressions.
- That the first 48-hour run was independently validated: this cycle checked its records' integrity
  (refs, append-only changes, the token reconciliation), not its scientific claims.
- That any review here is human or by a different model.
- That anything was approved, pinned, promoted, merged into `main`, tagged as a release, or published.
  The runner's checkpoint tag `tbs-cycle-05` marks a checkpoint, as `tbs-cycle-01` to `-04` did. It
  is not a release.

### Usage

- At 15:49:39Z (`python3 -B -m orchestrator.usage_ledger totals orchestrator/token_ledger/usage-run-28617b6b.jsonl`,
  in `research/experiments/C05/session11/usage_totals.txt` with the time; the same as session 11's
  first run at 15:19:59Z):
  - 484,690,370 tokens over 11 invocations (input 4,932; output 3,975,349; cache write 8,478,158;
    cache read 472,231,931);
  - complete: false, because session 11 was still open;
  - estimated USD 226.61, the CLI's list-price estimate, not a bill.
- The run's final figure is in the runner's block.
- The attended preflight session had used 145,543,142 tokens at 05:59:44Z (§ Preflight session's own
  usage). Its final figure was never recorded: **UNKNOWN**.

### The check of this final report (added by runner session 11, 2026-11-06)

- **The check.** A fresh Claude context (topic `final-report`) read session 11's work-log entry and
  this final report as an uncommitted patch on `8e4b28f`. Its brief, the common brief and the patch
  were hashed at 15:35:15Z (`research/experiments/C05/session11/brief_hashes.txt`). It printed
  matching hashes at 15:35:32Z and finished at 15:46:56Z. Its reply is
  `research/review/c05/final-report/REVIEW.md`: the reply plus one final newline, which the saving
  script added. The files it named are in `scratch/` beside it.
- **Outcome: UNKNOWN**, with K1 to K6 all low. H1 (the matrix: one allowed outcome per gate, each
  supported), H5 (governance, no prohibited claim), H6 (append-only, no HTML comment opener), H7
  (consistency) and H8 (the answers to G1 to G6) PASS. H2, H3 and H4 FAIL on low findings only. The
  Reviewer found every open high finding named among the blockers, and found that the recommendation
  is exactly one and does not rest on time or tokens.
- **The answers.** Session 11 checked each finding against its source, then corrected the uncommitted
  text before the commit. So the section above is the corrected text, not the text the Reviewer read.
  - K1: G05 and §17 B now say that the defect was reproduced on the unchanged 0.2 code, and that the
    order relative to the fix is self-reported (follow-up V3b, "PASS (output); ordering UNKNOWN").
  - K3: the times now come from files that save them (`usage_totals.txt`, `ledger_spans_stamped.out`,
    `pyc_and_shadow_check_stamped.txt`, all at 15:49:39Z, with the same values as the earlier runs).
  - K4: (a) "2 claims", for L8; (b) "2 to 3 s"; (c) "a fresh Claude context".
  - K5: blocker 2 adds p02 F2 and F5 and sandbox F7.
  - K6: "set out in a preregistration, PENDING the founder".
  - K2: this record, and the time of the append in
    `research/experiments/C05/session11/append_final.out`.
- **Other edits after the check.** Session 11 also made three edits of its own:
  - the citation for "Independently reviewed";
  - the G01 sentence on the 7 edited files;
  - the four facts under "Why not NO-GO", with `agent_files_check.txt` (15:36:08Z).
- **The exact changes** between the text the Reviewer read and this text are in
  `research/review/c05/final-report/post_review.diff`. **They have had no check of their own.**
- **The acceptance matrix and the recommendation are unchanged by the check.**

### The check of the post-review changes (added by runner session 12, 2026-11-06)

- **The check.** A fresh Claude context (topic `final-report-post`) checked what had no check of its
  own:
  - `research/review/c05/final-report/post_review.diff`;
  - the subsection above;
  - session 11's README §4 to §6;
  - the `final-report` summary in `reports/INDEPENDENT_REVIEW_C05.md`;
  - this file as a change from `8e4b28f`.
- **How it ran.**
  - The clean copy was `git archive` of `166aa43`, session 11's commit: 1,605 files, none missing,
    different or extra.
  - Its brief, `research/review/c05/final-report-post/BRIEF.md`, was hashed with the common brief and
    both patches at 16:12:25Z (`research/experiments/C05/session12/brief_hashes.txt`).
  - The Reviewer printed matching hashes at 16:12:43Z and finished at 16:19:55Z.
  - Its reply is `research/review/c05/final-report-post/REVIEW.md`: the reply plus one final newline,
    which the saving script added. The supporting files its §5 lists are in `scratch/` beside it; the
    rest of its scratch (its rebuilt trees, copies of committed files and mutants) is not.
- **Outcome: UNKNOWN**, with M1 to M7 all low. N1 (the tree after the review) and N2 (the diff and
  the append) PASS. N3, N4 and N5 FAIL, on low findings only. What holds:
  - `post_review.diff` is exactly the change from the text the `final-report` Reviewer read to the
    committed text: its body is byte-identical to the Reviewer's own `git diff --no-index -U2`.
  - This file is `8e4b28f`'s report followed by 367 added lines, with no HTML comment opener. The
    Reviewer's negative controls (one edited byte, one appended comment) were caught.
  - After the review, every other change was lines appended, a new file or the token ledger, with one
    exception: session 11's own README, where §4's heading and a placeholder line were replaced (N1).
  - All ten gate outcomes and the recommendation are the same before and after the changes, and
    nothing proposed is called approved (N5).
- **Answers.** Session 12 checked each finding against its source before answering it. Its script
  rebuilt the reviewed tree itself (`research/experiments/C05/session12/source_checks.out`,
  16:25:04Z).
  - **M1:** `reports/INDEPENDENT_REVIEW_C05.md` was edited in place after its recorded append, and no
    record said so.
    - `append_notes.out` line 5 (15:51:24Z) gives 74,270 bytes, 987 lines and sha256 `4064c7e4…9f53`.
      The reviewed file plus the appended notes reproduce this exactly.
    - The committed file is 74,347 bytes, 988 lines, sha256 `f5a2fae3…5b0a`.
    - The one change is a sentence at the start of the `final-report` summary's first bullet (its line
      951): "Unlike the check above, this one covers text that session 11 wrote itself." The sentence
      is true: the check above it covers session 10's answers.
    - `append_notes.out` stays as it is, and a note at the end of that file records the edit.
  - **M2:** an unlisted change of the draft's start time.
    - The work-log entry above says the draft was started "from about 15:23Z". The draft the Reviewer
      read, and session 11's README (line 98), say "about 15:22Z". The change was not among the edits
      the check record lists.
    - No committed output shows either time, and the birth times of session 11's scratch files
      (15:34:38Z and later) are later than both. So the time is UNKNOWN to the minute: read both as
      "about 15:22Z to 15:23Z".
  - **M3:** read G01's sentence on the changes since `1087174` as its source gives them
    (`research/experiments/C05/session11/history_diff_1087174_8e4b28f.out`). 356 paths changed and
    none was deleted:
    - 336 were added;
    - 11 had lines appended (the records and the two ledgers);
    - 2 test modules had lines inserted (`tests/test_selected_fact_set.py`, `tests/test_vnext_harness.py`);
    - 7 were edited (the 2 benchmark modules and the 5 review briefs).

    G01 is unchanged, because the inserted lines are test code under development, not a historical
    record.
  - **M4:** the §14 table's L8 cell ties "2 claims" to the three figures alone. Ledger F8, the finding
    behind L8's "2 not supported", names two things:
    - the probe's three token figures (196,410, 152,124 and 56,901);
    - the run they are said to come from (05:07:48Z to 05:08:32Z).

    Read the cell as "L8 FAIL: claims not supported by the file they cite (ledger F8: the probe's
    three token figures and the run they are said to come from)". The committed probe records a later
    run, 06:13:46Z to 06:14:42Z, with 178,785, 133,206 and 58,201. The addendum
    (`reports/TOKEN_LEDGER_AUDIT.md` lines 171 to 178) gives both the later run and its figures.
  - **M5:** the check record above says the files the `final-report` Reviewer named are in `scratch/`
    beside it. These were not copied:
    - its two mutated copies of the draft (`mut_edit.md`, `mut_comment.md`);
    - its copies of committed files (`cycle_base.md` and the folder `base/`).

    Session 11's README (§4) and the summary in `reports/INDEPENDENT_REVIEW_C05.md` say so.
  - **M6:** session 11's README has §6 (line 162) before §5 (line 171). Nothing is renumbered; a note at
    the end of that README says so.
  - **M7:** the fourth fact under "Why not NO-GO" rests on snapshots, not on a check covering the run.
    Read it as: no link, FIFO or directory in place of an agent file at two times.
    - At 15:36:08Z: session 11, `agent_files_check.txt`.
    - At 16:25:04Z: session 12, `source_checks.out`. No link or FIFO was in the working tree, and the
      four agent files present were regular files with one link each.

    For directories there is also indirect evidence:
    - a directory at `commit_message.txt`, `handoff.md`, `handoff.json` or `REQUEST_FINISH` stops the
      runner's dispatch (the per-path results in `research/review/c05/p02/scratch/probe_events_base.out`);
    - `orchestrator/state/runner/runner.log` shows sessions 1 to 11 integrated and pushed, each push
      verified, and sessions 2 to 12 started.

    Nothing shows the state at other times for links or FIFOs.
- **No outcome in the acceptance matrix changes, and the recommendation stays CONDITIONAL GO.**
  - M1 to M7 concern records and wording.
  - M3 concerns test code, not historical records (G01).
  - M7 narrows what the fourth fact under "Why not NO-GO" shows. The first fact (no planted file)
    also rests on snapshots, the ones the G08 row lists. The reason the recommendation gives first
    stands: every FAIL rests on a reproduced defect with a described fix, and the blockers name them.
- **These answers have had no check of their own.**
- **The close.** No useful work is left in the cycle, so session 12 wrote its reason to
  `orchestrator/state/REQUEST_FINISH` before finishing. The runner then checkpoints, appends its record
  block after this section, pushes and tags (`research/experiments/C05/session12/README.md`).

<!-- runner:begin (generated by orchestrator/runner.py from recorded state; do not edit) -->
## Runner record

- Run: `run-28617b6b`, cycle 5 window 2026-11-06T06:28:01Z to 2026-11-06T18:28:01Z
- Actual start: 2026-11-06T06:28:30Z; checkpoint at: 2026-11-06T16:40:56Z
- Active (agent sessions): 9.11 h; paused: 0.25 h; idle/overhead: 0.85 h
- Sessions: 12 (12 committed after passing gates)
- Work commit: `234ee23aea2d4439f7ab71a4942230cc3a4b6e70` on `dev/tbs-stabilization-cycle-05`; pushed and read back from remote: yes
- This report is committed on top of the work commit and tagged `tbs-cycle-05` if that tag did not already exist
- Usage ledger (`orchestrator/token_ledger/usage-run-28617b6b.jsonl`): 545,531,900 tokens known over 12 invocation(s); complete: yes; input 5,642, output 4,416,572, cache write 9,512,876, cache read 531,596,810; estimated USD 254.38 (CLI list-price estimate, not a bill)
- Research champion: {"benchmark": "elicitation_v1", "commit": "8cf7ffe102f6b59a220571c72e8edf2296af8ec8", "f1": 0.9388, "precision": 0.9583, "promoted_at": "2026-11-03T07:09:10Z", "recall": 0.92}
- Candidates that failed gates: 0
- Pauses: 2
  - 2026-11-06T06:28:33Z to 2026-11-06T06:33:33Z: session_failure x1
  - 2026-11-06T06:34:05Z to 2026-11-06T06:44:05Z: session_failure x2
- Note: finished early at a session's request: Cycle 05 has no useful work left: the final report (CONDITIONAL GO) and its last narrow check (final-report-post: UNKNOWN, M1 to M7 low, answered in dated notes) are done, the phase is final_report, and every founder item stays PENDING.
<!-- runner:end -->
