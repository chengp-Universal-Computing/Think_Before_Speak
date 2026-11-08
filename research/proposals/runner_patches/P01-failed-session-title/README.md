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

## Addendum, 2026-11-06: the independent review (added by runner session 8; the text above is unchanged)

- **The review.** `research/review/c05/p01/REVIEW.md`, topic `p01`, of commit `1087174`. Its
  verdict is **UNKNOWN**.
  - **What held.** The patch applies cleanly, and `make_patch.py` rebuilds `runner.patch` byte for
    byte from `bf3ad7f` and from `1087174`. The proposed test fails before the patch and passes
    after it. The runner's 56 module tests pass on a patched clone. A replay on the live records
    gives the title in "Proposed change".
  - **The status line.** Its words "it has not been independently reviewed" no longer hold.
- **F1 (medium): a leftover title.**
  - **The claim.** Line 30, "When the agent wrote no `commit_message.txt`", holds only when no
    `commit_message.txt` is present.
  - **Why.** `_agent_commit_title()` reads and removes the file only on the gates-pass path
    (`orchestrator/runner.py:961` and `:1008-1015`). So a file left by a session whose gates failed
    stays until the next session that passes its gates. It titles that session's commit unless the
    session wrote its own. If that session failed and wrote no message, its commit reads as the
    earlier session's progress. The Reviewer's probe H shows this, with the
    patch and without it.
  - **P01 does not fix it.** The Reviewer's proposed fix, for the founder:
    - read and remove the file when the session is collected, into the in-flight record;
    - remove any leftover before a session starts;
    - add the regression test it describes.
- **F2 (low): two further limits**, not in "Remaining limitations" above.
  - **An early title survives a failure.** A failed session that wrote its own title keeps it, with
    no sign of the failure (probe G). The Cycle 05 prompt asks for the title early, so a session that
    later times out or hits a usage limit is likely to carry a title that reads as progress.
  - **The rest of runner F3 stays open.** A failed session is still gated, committed, pushed and
    counted as committed. See the index, `research/proposals/runner_patches/README.md` line 28, and
    `research/review/c05/runner/REVIEW.md`, F3.
  - **Proposed:** when `ok` is false, show the outcome whatever the title's source.
- **F3 (low): untested titles.** The proposed test does not cover the usage-limit, timed-out,
  interrupted and "its gated changes" titles: mutants M6 to M9 survive. A revised patch should add
  these four cases.
- **F4 (low): wording.**
  - A session with exit 0 and `ok: false` is titled "session failed (exit 0)".
  - Every failure title repeats "session".
  - Proposed: record why the session failed (`no_result`, `is_error`), say it in the title, and
    drop the second "session".
- **P5e (UNKNOWN): two times.** "06:58Z" and "06:58:59Z" (lines 46 and 50) are not in the `.out`
  files. Session 3's record gives only "06:55Z to 06:59Z"
  (`research/experiments/C05/session03/README.md`). They stay as written, unverified.
- **P5f (UNKNOWN in the review): where the defect was found.**
  - The index (`research/proposals/runner_patches/README.md` line 13) says "the preflight
    session's handoff". The Reviewer could not check this, because the reading rule kept handoffs
    from it.
  - Session 8 checked it. `orchestrator/state/c05/build_handoff.py` builds session 1's handoff
    from `orchestrator/state/c05/handoff_final.md`. That file says, at line 88, that the failed
    sessions were "committed as `da8aa56` and `bf3ad7f` under the runner's default title
    "verified progress"".
  - The file is git-ignored. Its sha256 is
    `1b8b955ba7863732cccf62de87824f013f0ea8bbcdd5ce6e5fa4ca614ad85533`.
- **No revised patch yet.** Session 8 did not change `runner.patch`. A revision that answers F1 to F4
  is open, for the founder, and would need a check of its own. These answers have had no check of
  their own either.
