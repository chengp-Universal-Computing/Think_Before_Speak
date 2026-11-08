# Cycle 05, runner session 4: commands and outputs

Run `run-28617b6b`, session 4, 2026-11-06, from about 07:45Z (first `date -u`: 07:45:43Z); its
limit is 09:15:34Z. Phase: stabilization_work. Work: objective 2's remaining items, the registry
note for D-02 and `reports/RESEARCH_INTEGRITY_RECONCILIATION.md`.

## 1. Values 0.2's registry entry records D-02 (values follow-up finding F5)

Before the change (07:47Z):

| Command | Output file | Result |
|---|---|---|
| `python3 -m research.pool check` | `pool_check_before.txt` | `ok: 8 candidates, 0 problems` |
| `python3 -m research.frozen check` | `frozen_check_before.txt` | `ok: 240 entries, 0 problems` |
| `python3 -m unittest tests.test_pool tests.test_frozen_registry` | `pool_tests_before.txt` | `Ran 29 tests`, `OK` |

The change: one string appended to `render02_values_0_2`'s `next` list in
`research/candidates/pool.json` (the item before it gains a comma); no status step. Record:
`research/candidates/AUDIT-0002-values-0.2.md`. The original proposal is line 278 at `13062db`; it
was first written in `1581a0f` (line 215 then; the commit's message says "cycle 3, session 49").

After the change:

| Command | Output file | Result |
|---|---|---|
| `python3 -m research.pool check` | `pool_check_after.txt` | `ok: 8 candidates, 0 problems` |
| `python3 -m unittest tests.test_pool tests.test_frozen_registry tests.test_exp_0044_driver tests.test_loop_validator_review` | `pool_tests_after.txt` | `Ran 107 tests`, `OK` |
| `python3 research/experiments/C05/session04/pool_append_only.py <13062db copy> research/candidates/pool.json` | `pool_append_only.out` | `render02_values_0_2: status scored -> scored; history steps added 0; next items added 1`, `APPEND_ONLY yes`, exit 0 |
| the same with the two files swapped (negative control) | `pool_append_only_control.out` | `PROBLEM render02_values_0_2: next is not an extension of the old next list`, `APPEND_ONLY no`, exit non-zero |
| `python3 orchestrator/state/hashes.py research/candidates/pool.json` | (printed) | `c882263ace3a06fb...` at `13062db` (the copy `git show 13062db:research/candidates/pool.json`); `bfb53c403708b7769db6cf88f29b22dd3ed984465e7178dc02e6954f9eb5d745` after |

The `13062db` copy used as BEFORE is git-ignored scratch (`orchestrator/state/c05/s04/pool_before.json`);
`git show 13062db:research/candidates/pool.json` reproduces it.

## 2. The reconciliation report's figures

`python3 research/experiments/C05/session04/token_figures.py > token_figures.out`: the script holds
17 figures, each with the report line it is printed on, reads each line back (17 of 17 found), then
prints the sums used in the report's rows H1 and H2: the final report's 2,634,054,006 recomputed
(equal), the same scope reconstructed 2,634,397,343, the difference 343,337 (equal to session 38's
cut-off call), sessions 65 to 67 126,836,046 (equal to the audit's figure), the whole run
reconstructed with the calls 2,761,233,389, and the missed shares (49.24% against the final report's
49.23% for sessions 1 to 54; 58.35% against 58.33% for Cycle 2; 40.52% for sessions 1 to 67).

`git diff --stat dde1634 HEAD -- reports/FINAL_RESEARCH_REPORT.md reports/CYCLE_01.md reports/CYCLE_02.md reports/CYCLE_03.md reports/CYCLE_04.md`
printed nothing: the first run's reports are unchanged since the reported final commit.

## 3. Fact-check of the reconciliation report

Brief `research/review/c05/session04-factcheck/BRIEF.md`, hashed before the launch together with the
report version it checks (`brief_hashes.txt`, 07:57:47Z). One fresh general-purpose Agent-tool
context, told not to edit the report or start subagents, working from `git archive HEAD` and
reading this session's uncommitted files read-only.

Outcome: the checker reported at about 08:10Z (37 tool uses, 703,556 ms by the Agent tool's
figures): about 320 statements checked, 19 problems, none high, 6 medium, 13 low; every number and
every FINAL:N reference held. The harness refused the checker's own Write of its findings file, so
session 4 saved the reply as `research/review/c05/session04-factcheck/FINDINGS.md`. Session 4
answered all 19 in the report (K2: the ledger held, not missed, 1,631,887,489; K11, K17: the kinds of
the Cycle 05 records; K12 to K15: four omitted corrections added as C2's runner F2 and rows C11 to
C14, where C14 (b) is a correction first made by this report). The checker also found a raw U+2028
in `reports/VALUES_02_SECURITY_REVIEW.md` line 147 (session 3's addendum), left as committed and
noted in the report.

## 4. The context selection proposal and its fact-check

`research/proposals/CONTEXT_SELECTION_VNEXT.md` was written from about 08:00Z. Before its checker
started, session 4 corrected three of its own line references with `grep -n` on the final report
(FINAL:176-179, 520-521 and 524-526). Brief `research/review/c05/session04-factcheck-csv/BRIEF.md`,
hashed with the proposal version it checks at 08:03:31Z (`brief_hashes.txt`); a second fresh
general-purpose context, under the same rules as the first.

Outcome: the checker finished at 08:12Z by its own account (40 tool uses, 533,671 ms): 19 problems,
none high, 8 medium, 11 low; every number it checked is printed in its source. Saved by session 4 as
`research/review/c05/session04-factcheck-csv/FINDINGS.md` (the harness refused its Write). The main
correction (S9, S12): the records state one cause of the omitted values, the link between the
message's words and the workspace's names (C2); the proposal now labels C1 and C3 as its own
inferences from the arm designs and C4 as a lesson about measurement. All 19 answered.

## 4b. A check of the fixes

Brief `research/review/c05/session04-factcheck-fixes/BRIEF.md`, hashed with both documents' fixed
versions at 08:17:05Z (`brief_hashes.txt`); a third fresh context checks whether each K and S finding
is answered and whether the new text is accurate. The versions it reads are kept as git-ignored
copies in `orchestrator/state/c05/s04/checked_fixes/`.

Outcome: the checker finished at about 08:26Z by its own account (19 tool uses, 450,310 ms): all 38
findings answered; the fixes added 8 problems, none high, 1 medium (R1: the report's list of what
session 4 appended left out its notes in `reports/INDEPENDENT_REVIEW_C05.md` and the cycle report), 7
low. Session 4 answered all 8. For R4, `grep -n` confirmed the checker's line numbers (EXP-0034's
carried-values lines are 1029 to 1032: an earlier `sed -n 1028,1033p` printout began with a blank
line that session 4 had not noticed). Saved as `research/review/c05/session04-factcheck-fixes/FINDINGS.md`.

## 5. Other checks

- `python3 research/experiments/C05/session03/pyc_and_shadow_check.py > pyc_and_shadow_check.out`
  (07:59Z): no root-level shadow module; 314 `.pyc` files checked, 0 that Python would load with code
  differing from the source; 3 stale caches whose header does not match (Python recompiles those).
- Full suite and gates on the working tree (after the pool change, before the fact-check fixes,
  which touched markdown only): `python3 -m unittest discover -s tests -t .` from 08:03:49Z to
  08:08:50Z, `Ran 1454 tests in 300.671s`, `OK (skipped=1)` (`full_suite.txt`); then
  `python3 -m gates check` to 08:13:52Z, all 5 gates `"passed": true` (`gates_check.txt`).
- `python3 -m gates check` again after the fact-check fixes, 08:18:55Z to 08:23:57Z: all 5 gates
  `"passed": true`, unit_tests `Ran 1454 tests in 300.819s`, `OK (skipped=1)` (`gates_check_2.txt`).
