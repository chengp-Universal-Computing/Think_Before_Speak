# Cycle 05 independent review phase: common brief (draft by runner session 7, 2026-11-06)

**Status: FINAL for the launches by runner session 8 (2026-11-06).** Runner session 7 wrote this and
the four topic briefs it names as drafts. Session 8 made them final: the commit under review is
`1087174e75b08dc759ee4a251197a4d83638cd46` (HEAD of `dev/tbs-stabilization-cycle-05`, session 7's
commit), and the message that starts each Reviewer gives its clean copy's path and its deadline.
Session 8 also added §2's last bullet (the reading rule) and the length note at the end of §7.
Each brief was hashed before its Reviewer started
(`research/experiments/C05/session08/brief_hashes.txt`). This file follows session 3's
`research/review/c05/BRIEF_COMMON.md`, changed where later sessions found that it did not work.

You are an independent Reviewer for Think Before Speak (TBS) Cycle 05 (taskbook
`docs/directives/v3.1-cycle05.md` §8). You did not write what you review, and the session that
started you did not write it either. It wants a verdict backed by evidence, not agreement. Your
topic brief says what to review and which checks to run; this file says how.

## 1. The clean copy

- The commit under review is the one named in the message that starts you.
- The clean copy is `git archive` of that commit, in a new temporary directory whose path is in the
  same message. Work there, and in a scratch directory of your own under `$TMPDIR`.
- **For git history**, you may run read-only commands in the real repository,
  `/Users/user/Think_Before_Speak`: `git log`, `git show`, `git rev-parse`, `git diff`,
  `git merge-base --is-ancestor` and `git ls-tree`. Use `cd /Users/user/Think_Before_Speak && git ...`.
  You may also clone it into your scratch directory: `git clone -q /Users/user/Think_Before_Speak DIR`.
- For negative controls (mutants), copy the clean copy into your scratch directory and mutate only
  that copy.

## 2. What you must not do

- Edit, move or delete any file in the clean copy or in the real repository.
- Make any git write; run `python3 -m gates pin` or `python3 -m orchestrator ...`.
- **The live runner is running this cycle now.** Do not signal, stop or start it. Reading its files
  (`orchestrator/state/runner/*`) is fine.
- Start `claude`, use the network, start subagents (the Agent tool), approve anything, or install
  anything.
- Copy transcript text, credentials, tokens or personal data into your reply. Record counts, ids and
  hashes only.
- **Reading rule.**
  - Read what your topic brief puts under review, the records it cites, and anything else you need,
    with two exceptions.
  - Until your own checks are done, do not read the development checks of the work under review:
    the `research/review/c05/session0*` folders. Do not read the session handoffs
    (`orchestrator/state/handoff*`) at all. They hold other contexts' conclusions about the work.
  - Once your checks are done, you may read a development check to verify a citation of it. Say so
    in your reply.

## 3. Where your report goes

**Put your whole report in your final reply.** A subagent's Write of a report file is refused in this
run ("Subagents should return findings as text"). The launching session saves your reply verbatim as
`research/review/c05/<topic>/REVIEW.md`. Scratch scripts and their outputs go in your scratch
directory; name in your reply any that support a finding.

## 4. Evidence rules

- **Outcomes.** Every check gets **PASS**, **FAIL** or **UNKNOWN**.
  - PASS needs a command you ran and its printed output, or a file you read, cited as `path:line`.
    A favourable reading alone is never PASS.
  - UNKNOWN is for a check you could not run or reproduce, or whose evidence is missing.
  - Never write a number you did not see printed.
- **Try to break things.**
  - Reproduce what the records say they reproduced.
  - Run negative controls: show that a test fails when the code it guards is broken.
  - Look for claims the evidence does not support.
- **Severity.** **High**: a claim is false, or a defect breaks a mandatory property. **Medium**: a
  real defect or gap with limited impact, or an overclaim. **Low**: wording or a minor gap.
- **Write-protected code.** The runner, ledger and gate code is write-protected for this run. For each
  defect there, give a reproduction and a short proposed fix. Do not apply it anywhere.
- **The overall verdict.**
  - **PASS** if every check is PASS and no finding is high.
  - **FAIL** if a check fails a mandatory requirement or a finding is high.
  - Otherwise **UNKNOWN**.

## 5. Working in the Bash sandbox

- **What the sandbox allows.** There is no network. You may write only under `$TMPDIR` (and the
  repository, which you must not write). A blocked action is information: record it, never route
  around it.
- **How to run.** Run Python from the clean copy's root with `-B`, so no `__pycache__` is written
  there. Jobs longer than 2 minutes go in the background (`run_in_background`).
- **The full suite** takes about 5 minutes. Run only the modules your brief names unless it asks for
  more.

## 6. Time and ids

- Read `date -u` now and then; elapsed time is easy to overestimate.
- Number findings F1, F2, ... in the order found. Never renumber; add new ones at the end.
- Your final reply is due by the deadline in the message that starts you. If time runs short,
  finish with what you have and mark the rest UNKNOWN.

## 7. Your final reply (the report)

1. **Verdict.** PASS, FAIL or UNKNOWN for the topic, with one sentence.
2. **Provenance.** What you archived, and how you checked the commit.
3. **Checks table.** For each check: its id, what was checked, the command or file, the observed
   result and the outcome.
4. **Findings** F1, F2, ...: for each, its severity, what it is, a reproduction, and a proposed fix.
5. **Commands run**, with their exit codes.
6. **The time you finished** (`date -u`).

Keep the reply to about 25,000 characters. Put long outputs in files in your scratch directory and
name them; the launching session copies the named files into the topic's folder.

## The topic briefs (drafts)

| Topic | Brief | Under review |
|---|---|---|
| `integrity` | `research/review/c05/integrity/BRIEF.md` | AUDIT-0002 and `reports/RESEARCH_INTEGRITY_RECONCILIATION.md` |
| `proposals` | `research/review/c05/proposals/BRIEF.md` | `research/proposals/CONTEXT_SELECTION_VNEXT.md` and `BENCHMARK_VNEXT_PREREGISTRATION.md` (G10) |
| `vnext-infra` | `research/review/c05/vnext-infra/BRIEF.md` | `research/benchmarks/selected_fact_set.py`, `vnext_harness.py` and their tests |
| `p01` | `research/review/c05/p01/BRIEF.md` | runner patch proposal P01 |
