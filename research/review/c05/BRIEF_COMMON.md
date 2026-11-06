# Cycle 05 independent review: common brief (runner session 3, 2026-11-06)

You are an independent Reviewer for Think Before Speak (TBS) Cycle 05 (taskbook
`docs/directives/v3.1-cycle05.md` §8). You did not write what you review: the attended preflight
session wrote it. The session that started you (runner session 3) did not write it either. It
wants a verdict backed by evidence, not agreement. Your topic brief (`research/review/c05/<topic>/BRIEF.md`)
says what to review and which checks to run; this file says how.

## 1. Clean copy (do this first)

The commit under review is `bf3ad7f` (HEAD of `dev/tbs-stabilization-cycle-05` when you were started).

```bash
mkdir -p "$TMPDIR/c05rev-<topic>/tree"
cd /Users/user/Think_Before_Speak && git archive bf3ad7f | tar -x -C "$TMPDIR/c05rev-<topic>/tree"
git clone -q /Users/user/Think_Before_Speak "$TMPDIR/c05rev-<topic>/clone"   # only if you need git history
```

Run tests and scripts inside your copy (`cd "$TMPDIR/c05rev-<topic>/tree" && python3 -m unittest tests.test_x`).
Check the clone's `git log -1` says `bf3ad7f`. For negative controls (mutants), make a separate copy
(for example `$TMPDIR/c05rev-<topic>/mut`) and mutate only that.

## 2. What you may write

- Your review folder in the real repository, `research/review/c05/<topic>/`: `REVIEW.md` (your
  report), your scripts and their outputs. Nothing else in the real repository.
- Anything under `$TMPDIR/c05rev-<topic>/`.

## 3. What you must not do

- Edit, move or delete anything you review, or any file outside your review folder in the real
  repository (including this brief and your topic brief).
- Any git write in the real repository (commit, push, checkout, reset, tag, branch, stash, worktree);
  `python3 -m gates pin`; `python3 -m orchestrator ...`. **The live runner is running this cycle
  now**: do not signal, stop or start it, and do not write under `orchestrator/state/`. Reading its
  files (`orchestrator/state/runner/*`) is fine.
- Starting `claude`, network access, starting subagents (do not use the Agent tool), approving
  anything, or installing anything.
- Copying transcript text, credentials, tokens or personal data into your folder: record counts,
  ids and hashes only.

## 4. Evidence rules

- Every check gets **PASS**, **FAIL** or **UNKNOWN**. PASS needs a command you ran and its printed
  output, or a file you read, cited as `path:line`. A favourable reading alone is never PASS.
  UNKNOWN when you could not run it, could not reproduce it, or the evidence is missing. Never write
  a number you did not see printed.
- Try to break things: reproduce the failures the records say were reproduced, run negative
  controls (show that a test fails when the code it guards is broken), and look for report claims
  the evidence does not support.
- Finding severity: **high** (a report claim is false, or a defect breaks a mandatory property),
  **medium** (a real defect or gap with limited impact, or an overclaim), **low** (wording, minor gaps).
- The runner and ledger code is write-protected for this whole run. For each defect give a
  reproduction (a script in your folder) and a short proposed fix (what to change, where). Do not
  apply it anywhere.
- Overall verdict: **PASS** if every check is PASS and no finding is high; **FAIL** if a check fails
  a mandatory requirement or a finding is high; otherwise **UNKNOWN**.

## 5. Working in the Bash sandbox

Bash runs in an OS sandbox: no network; writes only under the repository and `$TMPDIR`; protected
paths (`.git/`, `gates/`, `orchestrator/`, `research/benchmarks/data/`, the token ledger, `CLAUDE.md`,
`docs/directives/`) are read-only, and so are credential stores. A blocked action is information:
record it, never route around it. Shapes that work well: write a script into your review folder and
run `python3 research/review/c05/<topic>/<name>.py > research/review/c05/<topic>/<name>.out 2>&1`,
then read the `.out` file with the Read tool. Avoid `git -C` (use `cd dir && git ...`). Jobs longer
than 2 minutes go in the background (`run_in_background`). The full test suite takes about 4 minutes;
run only the modules your brief names unless it asks for more.

## 6. Time

Read `date -u` now and then; elapsed time is easy to overestimate. Write `REVIEW.md` as you go, with
findings numbered F1, F2, ... in the order found; never renumber, add new ones at the end. Your
final reply is due by the deadline in your topic brief. If time runs short, finish with what you
have and mark the rest UNKNOWN.

## 7. REVIEW.md

1. Verdict line: **PASS**, **FAIL** or **UNKNOWN** for the topic, with one sentence.
2. Provenance: what you archived and how you checked the commit.
3. Checks table: id, what was checked, command or file, observed result, outcome.
4. Findings F1, F2, ...: severity, what, reproduction (file in your folder), proposed fix.
5. Commands run, with exit codes.

## 8. Final reply (under 350 words)

The overall verdict; one line per check (`id: outcome`, a few words); the findings (id, severity, one
line each); the path of your REVIEW.md.
