# Runner patch proposals (Cycle 05)

The runner's code (`orchestrator/`) is write-protected for the whole of run `run-28617b6b`, so a
runner or ledger defect found during the cycle is recorded here as a reproduction and a proposed
patch for the founder, never applied. Every proposal is **PENDING the founder**. Applying any of
them changes the runner, so the preflight (`python3 -m orchestrator.preflight`) has to be re-run
before the next unattended run.

## Patches with code

| Id | Defect | Found by | Reproduction | Status |
|---|---|---|---|---|
| P01 | A failed session's commit is titled "verified progress" (`da8aa56`, `bf3ad7f`) | the preflight session's handoff; reproduced by runner session 3; also the runner Reviewer's F3 | `P01-failed-session-title/` (the test fails on `bf3ad7f` and passes with the patch) | PROPOSED, PENDING |

## Defects with a proposed fix in a Reviewer's report (no patch file yet)

Each has a reproduction script in the Reviewer's folder and a proposed fix in its report; summary in
`reports/INDEPENDENT_REVIEW_C05.md`.

| Reviewer finding | Severity | Defect | Where the fix is described |
|---|---|---|---|
| sandbox F1 | high | a root-level `json.py` (or other stdlib name) runs inside the trusted gate process and can forge every gate | `research/review/c05/sandbox/REVIEW.md` F1 (run the gate process with `-I`, `cwd` the snapshot) |
| sandbox F2 | high | gating runs agent-written tests and `tbs/` code unsandboxed with the runner's privileges; the runner imports `tbs.composer` from the working tree | `research/review/c05/sandbox/REVIEW.md` F2 |
| sandbox F3 | high | writable `__pycache__` folders: a planted `.pyc` passes integrity and can change gate results or runner code | `research/review/c05/sandbox/REVIEW.md` F3 (`PYTHONPYCACHEPREFIX` to a runner-owned directory; protect `orchestrator/__pycache__`) |
| sandbox F4 | medium | `unit_tests` passes on exit status alone | `research/review/c05/sandbox/REVIEW.md` F4 (a governance change to the pinned gates) |
| runner F5 | high | paused time counted twice when a runner outage overlaps a recorded backoff pause | `research/review/c05/runner/REVIEW.md` F5 |
| ledger F4 | high | a lineage-span usage report hides open or later resumes of its lineage (fail-closed broken for that form; no current caller writes it) | `research/review/c05/ledger/REVIEW.md` F4 |
| runner F3 | medium | a failed session is gated, committed and counted as committed (P01 covers only the title) | `research/review/c05/runner/REVIEW.md` F3 |
| runner F6 | medium | no test covers R4's reattach | `research/review/c05/runner/REVIEW.md` F6 |
| runner F7 | medium | no test covers R2's tag retry | `research/review/c05/runner/REVIEW.md` F7 |
| ledger F5 | medium | no test covers the runner's `started` event or its no-result `unknown` path | `research/review/c05/ledger/REVIEW.md` F5 |
| runner F4 | low | a failure-backoff pause is recorded over gating time | `research/review/c05/runner/REVIEW.md` F4 |
| runner F8 | low | a kill between starting the watchdog and saving its pid leaves an agent the restarted runner does not wait for | `research/review/c05/runner/REVIEW.md` F8 |
| ledger F1, F2, F3, F6 | low | see the report | `research/review/c05/ledger/REVIEW.md` |

## Added 2026-11-06 by runner session 10 (the text above is unchanged)

| Id | Defect | Found by | Reproduction | Status |
|---|---|---|---|---|
| P02 | The runner follows symbolic links, and opens FIFOs, in files agents can write (`orchestrator/state/commit_message.txt`, `handoff.md`, `handoff.json`, `REQUEST_FINISH`, the cycle report): a session can make it read files the sandbox denies the agent (into a pushed commit title, the next prompt, or the pushed report), write through a link to a file outside the repository, or block | runner session 10, while reading the title code for a revised P01 | `P02-agent-file-links/` (`repro.py`: 7 scenarios in temporary repositories; the proposed test fails 7 of 11 unpatched and passes 11 of 11 patched) | PROPOSED, PENDING; severity proposed high; its independent check is recorded in its README |

P01 and P02 both change `_agent_commit_title`; they need to be merged by hand. Session 10 wrote no
revised P01 (P01's review findings F1 to F4 stay open for the founder).
