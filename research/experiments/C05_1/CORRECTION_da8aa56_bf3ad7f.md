# Correction note (2026-11-08): two Cycle 05 commits titled "verified progress" were failed sessions

**This note adds to the record; it changes nothing in it.** The two commits stay on
`dev/tbs-stabilization-cycle-05` exactly as pushed (history is immutable), and so do the Cycle 05
reports that cite them.

| Commit | Title as pushed | What happened |
|---|---|---|
| `da8aa560b34c7e057cd7ed05877e590525b466c8` (2026-11-06T06:34:02Z) | `Cycle 5 session 1: verified progress` | Session 1 failed authentication about 2 s after it started (exit 1, `ok: false`, 0 tokens) and wrote nothing. The runner still gated the tree for about 5.5 minutes and committed its own ledger rows. |
| `bf3ad7f43d256820e6b134964c9786dc3f9c591d` (2026-11-06T06:39:33Z) | `Cycle 5 session 2: verified progress` | The same for session 2. |

Each commit changes only `orchestrator/token_ledger/ledger-run-28617b6b.jsonl` (1 line) and
`orchestrator/token_ledger/usage-run-28617b6b.jsonl` (2 lines) (`git show --stat da8aa56 bf3ad7f`,
run on 2026-11-08). Neither holds any session work. The runner record of `reports/CYCLE_05_STABILIZATION.md`
("Sessions: 12 (12 committed after passing gates)") counts them among the committed sessions, so 10
working sessions were committed, not 12.

**Sources:** `research/proposals/runner_patches/P01-failed-session-title/README.md`; the runner review
`research/review/c05/runner/REVIEW.md` F3; the P01 review `research/review/c05/p01/REVIEW.md`; the run
state `orchestrator/state/runner/run_state.json` (sessions 1 and 2: `exit_code` 1, `ok` false,
`tokens` 0, `integrated` "committed").

**What changed in the runner (Cycle 05.1, branch `dev/tbs-remediation-c05-1`):** a failed session
whose only changes are the runner's own ledgers is no longer gated or committed (`failed_no_work`;
its ledger rows go with the next commit). A failed session with work is committed under a title
that names the outcome, for example `Cycle 5 session 1 failed (exit 1): its changes passed the gates`,
or the agent's own title with a `[session failed (exit 1)]` tag. A leftover `commit_message.txt`
from an earlier session is removed before the next session starts. The report line now counts only
working sessions: `Sessions: N (M committed after passing gates by working sessions; F failed or
interrupted)`. Tests: `tests/test_c05_1_failed_sessions.py`.
