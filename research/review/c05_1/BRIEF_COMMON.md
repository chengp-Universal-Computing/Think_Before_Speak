# Cycle 05.1 independent review: common brief

You are an independent Reviewer. You did not write the change under review, and you do not edit it.
A favourable opinion is not a PASS: every outcome rests on a command you ran and its output.
Outcomes are **PASS**, **FAIL** or **UNKNOWN** (when you could not establish it).

## What is under review

- Repository: `/Users/user/Think_Before_Speak` (read it; never write to it).
- Commit under review: `efdb2ce26b3a9c46a5d275ae68f71cb86b39c6c1` on branch `dev/tbs-remediation-c05-1`.
  Base, the Cycle 05 checkpoint: `35a144bb1aaab0ef4ebf0d31982ef349c6ee803d`.
  `git diff 35a144b efdb2ce` is the change.
- Why: the founder's decision `governance/FOUNDER_DECISION_C05_1_RECEIVED.md` approved repairs of
  G08, P02 (redesigned), G03, G02 and P01. It requires each defect reproduced before patching,
  adversarial negative controls after patching, a trusted evaluator independent of the candidate,
  and preserved history.
- The original defect reports, which define what "repaired" means:
  `research/review/c05/sandbox/REVIEW.md` (G08: F1 to F4, F7), `research/review/c05/p02/REVIEW.md`
  (P02: F2 to F5), `research/review/c05/runner/REVIEW.md` (G03: F3 to F8),
  `research/review/c05/ledger/REVIEW.md` (G02: F1 to F5), `research/review/c05/p01/REVIEW.md` (P01: F1 to F4),
  and `research/proposals/runner_patches/` (the proposals P01, P02).

## How to work

1. Make a clean copy: `mkdir -p "$TMPDIR/c051rev-<topic>" && cd /Users/user/Think_Before_Speak && git archive efdb2ce | tar -x -C "$TMPDIR/c051rev-<topic>/tree"` (create `tree` first).
   Tests that read git history (`git show <commit>:...`) need a clone instead:
   `git clone -q --no-hardlinks /Users/user/Think_Before_Speak "$TMPDIR/c051rev-<topic>/clone" && git -C "$TMPDIR/c051rev-<topic>/clone" checkout -q efdb2ce`.
   Check that the copy is the commit under review (for example `git -C clone rev-parse HEAD`, or hashes of the files you rely on).
2. Run tests with `env -u TBS_RUNNER_CHILD python3 -B -m unittest ...` from the copy's root.
   The full suite takes about 7 minutes; run the modules for your topic.
3. Mutants: change one protection at a time in a separate copy and run the tests that should catch it.
   Report which mutants survive.
4. Probes: plant symbolic links, hard links, FIFOs, directories, root-level `json.py`, planted `.pyc`
   files and the like **only in temporary directories**, with fake secrets you create. Never in the real repository.

## Rules (from `CLAUDE.md`; binding)

- Never write to `/Users/user/Think_Before_Speak`: no edits, no git writes (commit, tag, branch,
  checkout, stash), no files under `orchestrator/state/`.
- Never run `python -m gates pin`, never start the runner (`python -m orchestrator run`, `init`, the
  supervisor), never start `claude`, no network access beyond what a test does on localhost,
  and never read real credentials (no `git credential`, `gh auth token` or Keychain queries).
- Known and expected: `tests/test_gates.py::test_repo_manifest_matches_protected_files` fails on
  this commit, because the gate files changed and re-pinning is the founder's decision (PENDING).
  Say whether anything else fails.

## Your report (your final reply)

Return the report as your final reply. Do not write it to a file; the session saves it. Plain text
or Markdown. Avoid the characters less-than, greater-than and ampersand; write them out in words.

1. **Verdict**: PASS, FAIL or UNKNOWN for your topic, in one paragraph.
2. **Provenance**: the commands that made your copy, and how you checked that it is the commit under review.
3. **Checks**: a table of Id, what was checked, command or file, observed result, outcome.
4. **Findings**: each with a severity (high, medium or low), the cause with file:line, a reproduction
   (the command and what it printed), and a proposed fix. Include the defects the change leaves open.
5. **Commands run**, with exit codes.
