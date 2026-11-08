# Brief: independent review of runner patch proposal P02 (topic `p02`)

**Kind:** an independent review in the review phase of Cycle 05 (taskbook
`docs/directives/v3.1-cycle05.md` §8, and §4's permissions audit), by a fresh context. Written by runner
session 10 (2026-11-06), which found the defect and wrote the proposal; you did not. Hashed before the
Reviewer started (`research/experiments/C05/session10/brief_hashes.txt`).

**How to work:** follow `research/review/c05/BRIEF_COMMON_REVIEW_PHASE.md` §1 to §7 (the message that
starts you gives its sha256; check it first). Changes to that brief:

- **What is under review is not committed.** Your tree is the message's directory: `git archive` of
  `ba8c39c6…` (HEAD of `dev/tbs-stabilization-cycle-05`) with the message's patch applied, which adds
  the folder `research/proposals/runner_patches/P02-agent-file-links/` (check the patch's sha256
  first). This brief is not in your tree; read it in the working tree at the path the message gives.
- **Never create a link, a FIFO or any file in `/Users/user/Think_Before_Speak`**, above all in
  `orchestrator/state/` or `reports/`: the live runner reads those paths. Every reproduction runs in
  your scratch directory, in temporary repositories (`repro.py` and the proposed test already do so).
  Reading `orchestrator/state/runner/*` stays fine.

## What is under review

`research/proposals/runner_patches/P02-agent-file-links/`: `README.md` (the defect, its severity, the
patch, the verification, the limitations), `repro.py` (seven scenarios), `make_patch.py` and
`runner.patch` (the proposed change to `orchestrator/runner.py`), `test_runner_agent_files.py` (the
proposed regression test) and the outputs `repro_base.out`, `repro_patched.out`, `test_base.out`,
`test_patched.out`, `modules_base.out`, `modules_patched.out`.

## Checks

- **Q1 Reproduce.** On an unpatched copy, run `repro.py` and the proposed test (copied into the copy's
  `tests/`). Do the outcomes match the README and the `.out` files? Is the runner tested the live one
  (`git rev-parse 6103048:orchestrator/runner.py` and `ba8c39c`'s)?
- **Q2 Reach.** Can a session in this run's sandbox really prepare these paths? Read
  `orchestrator/sandbox.py`, `orchestrator/config.cycle05.json` and the runner's agent launch path;
  reason from the code, never by trying it in the real repository. Is anything in the README's table
  wrong (paths, lines, where the text goes)?
- **Q3 Severity.** Is "high" right by common brief §4? Is anything overclaimed, or missing (another read
  or write of an agent-writable path in `orchestrator/*.py`, another file type that blocks or crashes the
  runner)?
- **Q4 The patch.** Does `make_patch.py` rebuild `runner.patch` byte for byte from a clean copy? Does the
  patched runner close every path in the table? Does it keep ordinary behaviour (the proposed test's
  ordinary-file cases; the runner's own modules as the README lists them, on a patched copy, with
  `-B`)? Run negative controls on a copy: take out one protection at a time (the link walk,
  `O_NOFOLLOW`, `O_NONBLOCK`, `S_ISREG`, the atomic replace, the folder check) and see whether a test
  fails.
- **Q5 The README.** Does every statement hold against the outputs and the code? Are the limitations
  complete? Is the proposal marked PROPOSED and PENDING the founder, with nothing applied?

## Report

Put the whole report in your final reply (common brief §3, §7); the launching session saves it as
`research/review/c05/p02/REVIEW.md`. Number your findings F1, F2, ... in the order found and never
renumber. For each: severity (common brief §4), file and line, what is wrong, a reproduction and the fix
(write-protected code: propose, never apply). Overall verdict as in common brief §4. Do not start
subagents. About 10,000 characters.
