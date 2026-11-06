# Runner patch proposal P01: a failed session's commit is titled "verified progress"

**Status: PROPOSED, PENDING the founder.** Not applied: the runner's code is write-protected for
the whole of run `run-28617b6b`. Prepared by runner session 3 (Cycle 05) on 2026-11-06. This is a
Developer proposal; it has not been independently reviewed.

## Original failure

In Cycle 05, sessions 1 and 2 failed authentication about 2 s after they started (exit 1, result text
"Failed to authenticate: this login reached its time limit and cannot be renewed. ..."), and wrote
nothing. The runner still gated and committed their ledger rows, as designed, but under the titles
`Cycle 5 session 1: verified progress` (`da8aa56`) and `Cycle 5 session 2: verified progress`
(`bf3ad7f`). Both commits change only `orchestrator/token_ledger/ledger-run-28617b6b.jsonl` (one
line) and `usage-run-28617b6b.jsonl` (two lines) (`git show --stat da8aa56`, `git show --stat bf3ad7f`).
Anyone reading `git log` sees two sessions of verified progress where there was none.

## Root cause

`orchestrator/runner.py` at `bf3ad7f`, `_integrate_session`, line 961:

```python
title = self._agent_commit_title() or f"Cycle {self.label(k)} session {n}: verified progress"
```

The default title ignores the session's outcome, which is already recorded (`rec["ok"]`,
`exit_code`, `timed_out`, `usage_limited`, `interrupted`, set by `_collect`).

## Proposed change (`runner.patch`)

When the agent wrote no `commit_message.txt`, a session whose record says `ok: False` gets a title
that says what happened, for example `Cycle 5 session 1: session failed (exit 1), no commit
message; runner records only`. "runner records only" is used only when every changed file is one of
the run's two ledgers; otherwise the title says "its gated changes". Working sessions and
checkpoints keep the old title, so nothing else changes. `make_patch.py` builds the patched file from
a clean `git archive bf3ad7f` copy and prints the diff (`runner.patch`).

## Verification (run by session 3 in `$TMPDIR/s03patch/tree`, a `git archive bf3ad7f` copy)

- **Reproduction before the patch:** `python3 -m unittest tests.test_runner_titles` with the proposed
  test (`test_runner_titles.py`) copied into the copy's `tests/`: **FAILED (failures=1)**,
  `AssertionError: 'verified progress' unexpectedly found in 'Cycle 1 session 1: verified progress'`
  (`before_patch.out`).
- **After the patch, in the archive copy:** the proposed test plus the runner's own modules
  (`test_runner_v2`, `test_runner`, `test_agent`, `test_gitops`, `test_supervisor`,
  `test_exp_0051_runner_drill`): `Ran 56 tests in 145.345s`, `FAILED (errors=1)` (`after_patch.out`,
  06:58Z). The one error is `test_runner_v2.Controls.test_the_v1_control_is_byte_identical_to_dde1634`:
  `git show dde1634:orchestrator/runner.py` returned 128 because an archive has no `.git`.
- **After the patch, in a git clone at `bf3ad7f`** (`$TMPDIR/s03patch/clone`; `make_patch.py` gave
  the same diff, `cmp` silent): `tests.test_runner_titles` and `tests.test_runner_v2.Controls`:
  `Ran 2 tests in 5.347s`, `OK` (`after_patch_clone.out`, 06:58:59Z).

## To apply (founder)

Apply `runner.patch` to `orchestrator/runner.py`, add `test_runner_titles.py` as
`tests/test_runner_titles.py`, run the full suite and the gates, and re-run the preflight before the
next unattended run (the trusted snapshot and configuration hashes change with the runner).

## Remaining limitations

- A working session that writes no commit message and changes nothing but the ledgers is still
  called "verified progress". The patch keeps that behaviour to stay minimal.
