# Think Before Speak 0.2.0rc1: release notes (draft)

**Status: draft.** Runner session 57 wrote it on 2026-11-04, in Cycle 4 implementation, before
the code freeze at 03:30:10Z on 2026-11-05 (ADR-0006 §2, still proposed). The release candidate is
the commit that the first session of self_improvement finds at HEAD. That session runs the release
checks on it and records its SHA in `reports/CYCLE_04.md`. Merging it into `main`, and any release
tag, are the owner's decisions.

**The release candidate is `d5502334d0e4c61acd128228e1b58a7f1655948a`** (`d550233`, runner session
63's commit), HEAD at the 03:30:10Z freeze. Runner session 64 ran the release checks on it from 03:30:10Z to 03:39:29Z, and all passed: the harness (42 cases, 34 match, uncommitted inputs 0), all 5 gates (1,380 tests OK; F1 0.9388), the frozen, pool and review checks, the installation check on `git archive HEAD` (10 of 10 commands; the export's suite OK) and the recovery drill (all 5 kill points resume). The record is `reports/CYCLE_04.md`,
"Runner session 64", and the final report's Cycle 4 section names it. `tbs.__version__` reads `0.2.0rc1` from runner session 59
(2026-11-04, by 21:39:32Z), before EXP-0044's dev run, so the dev run and the held-out run import the
same `tbs/__init__.py`.

The evidence for every claim below is in `reports/FINAL_RESEARCH_REPORT.md` and the records it
cites. These notes only point to it.

## What the release holds

- **TBS 0.1** (`tbs/`, Cycle 1): concepts with relations and content hashes, a deterministic
  elicitor (`det_v1`, the research champion: F1 0.9388 on `elicitation_v1`), versioned
  workspaces, a composer, 0.1 packets in markdown and JSON, and the CLI `python3 -m tbs`.
- **The 0.2 protocol** (`docs/protocol/tbs-0.2.md`, draft 7): `[[id]]` references, a resolver
  with lexical scope, a budgeted closure, portable packages, and the `tbs.packet/0.2` packet,
  whose `load` replays the closure on the receiving side. For messages in prose, mention linker
  v1 proposes the concepts a message names. CLI: `compile`, `resolve`, `pack` and the 0.2
  `verify`.
- **Renderings.** The 0.2 markdown rendering is the default. Values 0.2
  (`tbs/candidates/render02_values_0_2.py`) is a named candidate: it is proposed for promotion
  (EXP-0042), and the owner has not decided.
- **Linker v2** (`tbs/candidates/linker_v2.py`, EXP-0045) is a named candidate. Session 57
  froze it and had it reviewed (REV-0008: 11 findings, none fixed, two high). Its held-back
  batch, REV-0009, passed on its first run in session 58 (38 of 38 items; wrong links 5 against
  linker v1's 24).
  - **EXP-0044's held-out test (session 63) found it not better** by its pre-registered rule.
  - Its packets raised haiku's success from 0.287 to 0.597.
  - But they were 1.534 times linker v1's size, above the 1.25 bound fixed in advance, and they
    matched more superseded or distractor values (26 against 14).
  - Linker v1 stays what `tbs.packet02.compile_message` and the CLI use.
- **A Chrome MV3 extension** (`extension/`, version `0.1.0`; Chrome takes integer versions only):
  unverified (below).
- **The research tooling:** the 48-hour runner, the Trusted Evaluation Gates, the reproduction
  harness, the frozen registry, the candidate pool and the Reviewer records.

## What is verified

"Verified" has one meaning here (ADR-0005 §1 and ADR-0006 §1). A committed command reproduces
the result from committed files, and the harness has a case for it. Every evaluator it uses was
frozen before the data it scores was read. And a Reviewer who was not given the Developer's
conclusions reproduced it or found no problem. The final report's "What was verified" lists each
result with its harness cases, its evaluators and its review history, gaps included. Cycle 1's
results have records but no harness case, so none of them counts as verified.

## What runs on draft defaults

The protocol's decisions D1 to D8, and the spec's closure and packet choices, are draft defaults
that the owner has not reviewed. The protocol is verified deterministically against them, not
against a reviewed standard.

## Known limits

- `python3 -m tbs render --compact` has no effect on a 0.2 packet: the CLI's 0.2 path ignores the
  flag (`docs/INSTALL.md` says so).
- `tbs.packet02.load` accepts a concept whose `attributes` value is not an object. The file is
  pinned by EXP-0034, so the fix is the owner's call (ADR-0006 §7).
- **The extension is unverified.** No session has parsed or run its JavaScript. Its checklist
  (`extension/INSTALL.md`) has not been run in Chrome. Sessions keep only the static checks in
  `tests/test_extension.py`.
- Values 0.2 has 10 unfixed code-review findings (REV-0006; F1 is high: a line separator inside a
  marked key or a JSON value forges a line). None occurs on the 62 packets EXP-0042 measured.
- Linker v1 misses descriptions that do not repeat a concept's name. Over a blind sender's
  workspace, EXP-0034's arm 3S packets carried 31 of 82 counted values, and EXP-0044's 19 of 62.
- In a `git archive` export, one test cannot run: it needs git history.
  - The test is `tests.test_pool.RepositoryPoolTest.test_committed_pool_holds`.
  - Since session 59 it is skipped there, with that reason. The installation check
    (`python3 -m research.install_check --suite`) names it among the skipped tests; before, the
    test failed there.
  - An export also gives the secrets and file-size gates no files to check, and the check says
    so.
- Every author, labeller, sender and receiver in the experiments was a Claude model. The
  held-out tests had 8, 12 and 8 tasks (EXP-0024, EXP-0034 and EXP-0044).
- In EXP-0044 the API's usage policy refused 5 of haiku's rows on a benign task (H38), so some
  of haiku's comparisons there rest on 7 tasks.
- **TBS handoffs have not been shown to improve the run's own development communication.**
  EXP-0048 (session 65, after the freeze) compared Cycle 4's sessions by the handoff they
  received, as Cycles 1 to 3 were compared: only the handoff's size is flagged (the packet about
  twice the prose), and no session outcome. The comparison is observational (modes alternate,
  n = 10), so a test needs seeded random modes and a TBS size cap, both owner options.
- The cost checker (`research.experiments.final_report_numbers`) checks the final report's cost
  tables for Cycles 1 to 3 only. Its tests cannot take Cycle 4 rows, a defect found after the
  freeze, so the report gives Cycle 4's costs as the checker's printout, unchecked.
- After the freeze, one harness case was added under ADR-0006 §2's allowance,
  `EXP-0048/c4-last`, so the harness now has 43 cases. The release checks ran the 42 cases of the
  release candidate.

## Installing

`docs/INSTALL.md`: Python 3.11 or later, standard library only. It covers the CLI walkthrough
with its real outputs, the tests, the gates, the harness, the extension's unpacked install, and
the owner's recovery runbook, which no session has run.
