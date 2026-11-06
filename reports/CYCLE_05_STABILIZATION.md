# Cycle 05: stabilization and research integrity

**Status: in progress.** This report is updated as the cycle runs; the final version ends with the
acceptance matrix and the founder's decision recommendations (taskbook §13 and §17).

## Authorization and window

- **Authority:** the founder's *Master Development Taskbook v3.1* (Cycle 05), recorded with its
  decisions D-01 to D-07 in `governance/FOUNDER_DECISIONS_C05.md`. It authorizes **one 12-hour
  stabilization cycle** and nothing after it (D-07).
- **Window:** from **2026-11-06T04:33:45Z**, the first command of the session that carries out the
  cycle, to **2026-11-06T16:33:45Z** at the latest. The taskbook starts the clock when execution
  actually starts. Counting the preflight inside the window is the conservative choice: it can
  only end the window earlier. Paused time is recorded as paused and is not made up afterwards.
- **No Cycle 06.** Nothing in this cycle starts another cycle or a long autonomous run.

## How the cycle is executed

The cycle is carried out by an **attended Claude Code session** (CLI 2.1.319, Claude Opus 5.5,
effort max, auto permission mode; session `06973bac-e110-4601-adb4-f38e456658af`), **not by the
48-hour runner** (`orchestrator/`). Reasons:

- The runner's open defects (R1 to R5, E6, E7, E9; EXP-0038) and its ledger are themselves this
  cycle's P0 work. Taskbook §4 requires the runner to pass recovery, push-failure and
  permission-boundary tests "before another long autonomous run is authorized"; using it as the
  vehicle before those tests pass would contradict that.
- The runner is therefore exercised only in controlled test configurations: stand-in agents,
  temporary repositories and disposable remotes, never the real remote.

Roles (taskbook §8):

- **Developer:** this session, and Developer subagents in separate git worktrees on `candidate/*`
  or `c05/*` branches.
- **Independent Reviewers:** fresh agents in separate, clean checkouts, which do not edit what
  they review. Process separation is partial: Agent-tool subagents run inside the same Claude
  Code process with their own contexts. Where a review is meant to be fully separate, it runs as
  its own process in its own clone (stated per review). All are Claude models, so no review here
  is a different-model or human assessment.
- **Trusted evaluation:** the gates and frozen evaluators are run, never edited.
  `gates/`, `research/benchmarks/data/` and `gates/TRUSTED_MANIFEST.json` are not modified in
  this cycle; re-pinning stays a human action (D-06).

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

## Work log

Times are UTC on 2026-11-06, from `date -u` output.

- 04:33:45: session start; repository inspection (refs, remote, state, CLAUDE.md, directive
  v3.0, final report, runner code).
- 04:35 to 04:41: four read-only searches located the source definitions of the runner defects
  (EXP-0038), D1 to D8 (`docs/protocol/tbs-0.2.md` §11), REV-0006 F1 and Linker v2's pool record.
- 04:37:20 to 04:45:00: baseline suite and gates.
- 04:40:22: first JavaScript execution (Node.js parity 415/415).

## Deliverables

Filled in as each is pushed.

## Acceptance matrix

Filled in at the end of the cycle from the evidence; until then every gate is UNKNOWN and G09 is
PENDING.
