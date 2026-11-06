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
