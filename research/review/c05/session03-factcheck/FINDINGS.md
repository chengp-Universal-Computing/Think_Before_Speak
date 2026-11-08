# Fact-check of session 3's review summary and addenda: findings

Saved by runner session 3 from the checker's final reply (2026-11-06, about 07:38Z; 373,967 ms, 24
tool uses, 159,328 tokens as the Agent tool reported them). The checker could not write this file
itself: its Write call was refused ("Subagents should return findings as text") and it did not try
another way. The text below is its reply's findings, copied without change of substance.

**Scope.** About 230 statements checked (numbers, times, `path:line` references, quotes, outcomes,
severities) across `reports/INDEPENDENT_REVIEW_C05.md`, the seven addenda and the three cycle-report
sections. None reads as a founder approval; every addendum only adds lines (git diff shows 0 lines
deleted). **Not checked:** source code at the cited `runner.py` and `usage_ledger.py` lines (except
`runner.py:906-910`), the contents of P01 and `runner_patches/README.md`, the governance G2-G6 figures
beyond the Reviewer's rows, values V1 in detail, and the 06:51Z to 07:16Z review window (only from
file times).

**K1.** `reports/INDEPENDENT_REVIEW_C05.md:16-18`: "None of the defects was found to have affected
this run's results". Source: runner F3 happened live (sessions 1 and 2 committed and pushed as
"verified progress", `research/review/c05/runner/REVIEW.md:11-12`, `:50` U6 FAIL, `:72-77`), and runner
F4 too (the first pause was recorded over gating time, `:88-92`). Correction: "None of the high
findings was found to have affected this run's results ...; runner F3 and F4 did occur live."

**K2.** `INDEPENDENT_REVIEW_C05.md:79-80`: deleting the `started` event "leaves every test passing".
Source: `research/review/c05/ledger/mutants.out:33` "SURVIVED M13 ... Ran 31 tests ... OK"; ledger
`REVIEW.md:129-132`: only the ledger tests and FailClosedUsage were run, the rest rests on a grep.
Correction: "leaves the 31 ledger and fail-closed tests passing; no other test reads the runner's
open items (grep)".

**K3.** `INDEPENDENT_REVIEW_C05.md:193-195`: places sandbox F5's figures (622,950 tokens, 05:57Z, USD
0.23) in `reports/TOKEN_LEDGER_AUDIT.md`. Source: `sandbox/REVIEW.md:113-118` and `:181` cite
`RUNNER_RECOVERY_AUDIT.md:103-104` and `EXP-0051-runner-recovery.md:84,92-93`; a grep of
`TOKEN_LEDGER_AUDIT.md` finds none of these figures. Correction: replace `reports/TOKEN_LEDGER_AUDIT.md`
with `research/experiments/EXP-0051-runner-recovery.md`.

**K4.** `INDEPENDENT_REVIEW_C05.md:197`: ledger F8 is "the same mismatch". Source: ledger F8's
figures come from the 05:07:48Z run (`ledger/REVIEW.md:152-156`); sandbox F5's from the 05:57Z run
(`sandbox/REVIEW.md:119-123`). Correction: "a mismatch of the same kind; its figures come from the
05:07Z probe run".

**K5.** `reports/TOKEN_LEDGER_AUDIT.md:171`: "the sandbox Reviewer's F5 says the same". Source:
sandbox F5 does not cover this report's lines 29-31 (citations as K3). Correction: delete the clause,
or "a similar mismatch in RUNNER_RECOVERY_AUDIT.md".

**K6.** `reports/RUNNER_RECOVERY_AUDIT.md:180-182`: the earlier-run figures are in EXP-0051 at "lines
40, 73, 84 and 92". Source: runner F1 also cites line 67, "At 05:58:41Z" (`runner/REVIEW.md:56-59`);
the file records `remote_made_unwritable_at` 06:08:06Z (`record_figures_check.out`). Correction: add
"line 67: 05:58:41Z (file: 06:08:06Z)".

**K7.** `reports/RUNNER_RECOVERY_AUDIT.md:167`: "§6 'Remaining limitations' is incomplete". Source: the
sandbox finding concerns §4's "Remaining limits", lines 113-116, which say "the gates ... are the
control" (`sandbox/REVIEW.md:184`). Correction: "§4's 'Remaining limits' (lines 113-116) is incomplete".

**K8.** `INDEPENDENT_REVIEW_C05.md:32-33`: "Session 3 wrote only the briefs, this summary and the
session record". Source: session 3 also wrote P01 (06:55Z to 06:59Z, `research/experiments/C05/session03/README.md`
§5), the re-run outputs and the addenda; the same file says so at lines 132-133 and 373. Correction:
"Session 3 wrote none of the reviewed material; it wrote the briefs, this summary, the session
record, P01 and the addenda."

**K9.** `INDEPENDENT_REVIEW_C05.md:27-28`: "Each Reviewer extracted `git archive bf3ad7f`". Source:
`values-0.3-followup/REVIEW.md:14` shows it archived `a6f6d64`. Correction: "(the values follow-up:
`a6f6d64`, with the report read at `bf3ad7f`)".
