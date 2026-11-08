# Cycle 04 report: Intensive Research, Stabilization & Delivery

**Status: summary written; the runner's record follows at the boundary.** Cycle 4, the last cycle
of the 48-hour run, runs from 2026-11-04T18:51:46Z to 2026-11-05T06:51:46Z (run `run-976d7098`).
No session runs past 06:51:46Z. Its plan is `research/decisions/ADR-0006-cycle4-plan.md`
(proposed). Each runner session adds a "Runner session N" section below. ADR-0006 §8 asks for the
summary to be written once, near the end of the cycle, and checked. Runner session 66 wrote the
**Cycle 4 summary** below, and the states in the Objectives and Deliverables tables, with the
states at the end of self_improvement (05:10:58Z), and had them checked by a fresh fact-checker
(session 66's section). At the cycle boundary the runner appends its measured record between
`runner:begin` and `runner:end` markers.

Phase boundaries (`PHASES` in `orchestrator/runner.py`, as fractions of the 12-hour window that
`orchestrator/state/run_state.json` records for Cycle 4, 18:51:46Z to 06:51:46Z):
- research_planning to 20:03:46Z;
- implementation to 01:27:46Z;
- testing_verification to 03:30:10Z;
- self_improvement to 05:10:58Z;
- git_checkpoint to 05:39:46Z;
- report_next_cycle to 06:51:46Z.

## Plan and owner input

- **The plan** is ADR-0006. It is still **proposed** (line 3), and so are ADR-0004 and ADR-0005.
  At 18:52Z on 2026-11-04 no file in the repository recorded an owner decision, and none did at
  session 66's start (about 04:54Z on 2026-11-05). Nothing approves the values 0.2 promotion
  proposal (EXP-0042), so nothing owner-gated moved in Cycle 4.
- **Owner decisions pending:** the lists in `reports/CYCLE_03.md`'s "Owner decisions pending" and
  ADR-0006's "Owner decisions this plan needs" (items 1 to 10). The final report's "Owner
  decisions" gathers them in 11 items.
- **`cross_context_v3`: go** (session 55, about 18:55Z; ADR-0006 §3 gives the decision to the
  research_planning session). Its 8 blind authors were launched by 18:59:00Z, 46 minutes before
  the 19:45Z limit. It is pre-registered as EXP-0044. Session 63 ran it whole; its verdicts are in
  `research/experiments/EXP-0044/analysis_heldout.json` (Runner session 63).

## Objectives (`orchestrator/cycles.json`, "4")

States at the end of self_improvement (05:10:58Z on 2026-11-05), written by runner session 66
from the sections below. Session 64 had brought them to the code freeze, after a fresh reader
found the session 55 and 56 states overtaken; session 66 added what sessions 64 to 66 changed.

| Objective | Where | State |
|---|---|---|
| Independent experiments | ADR-0006 §3; EXP-0044 | `cross_context_v3` pre-registered (session 55), with its analysis plan hashed before any author was launched and a fresh Reviewer's 23 ids (22 findings and one withdrawn) answered as amendments. 8 held-out tasks authored blind and frozen by 19:18:24Z. Dev run in session 59 (32 calls). Held-out chain run whole and analysed in session 63 (264 calls, USD 5.70): Q9, linker v2, not better (its size and forbidden conditions fail); Q1r no, on tokens only; Q5r and Q5v2 no; Q6r and Q6v2 not matched |
| Optimize demonstrated bottlenecks | ADR-0006 §3 (linker v2); EXP-0045 | Linker v2 built on development data and frozen (session 57). Over the blind senders' workspaces it carried 65 values against linker v1's 44, at 1.243 times v1's characters (bound 1.25, fixed first). On the 24 labelled development tasks, wrong links fell from 23 to 9. Code review REV-0008: 11 findings, none fixed. Held-back batch REV-0009 passed on its first run (session 58). Held-out (EXP-0044, session 63): not better, so linker v1 stays the release's linker |
| Search for semantic fidelity failures | ADR-0006 §5 | EXP-0046 (session 61): values 0.2's fidelity failures all fall in REV-0006's ten classes or its stated limit, over ingredients drawn from REV-0003's and REV-0006's own inputs. EXP-0047 (session 61): two blind readers class all 32 of EXP-0034 arm 3S's wrong values as checker misses. Values 0.3 not built |
| Fix regressions | ADR-0006 §7 | The start checks of sessions 55 to 62, 64 and 66 each exited 0 with no case differing (sessions 63 and 65 ran none first; session 65's three harness runs in its checks each exited 0). Harness defect R4 fixed (session 59). W1 to W3 and W11's last links worked on and the last 9 captures frozen (session 60): the fifth review judged W3 and W11's last probe fixed, W1 and W2 only partly. §7's mutation run: 64 of 64 caught (session 60), and 64 of 64 again after the 43rd case was added (session 65). At the freeze: 42 cases, 34 match, uncommitted inputs 0. At session 66's start: 43 cases, 35 match, 6 need local transcripts, 2 not reproducible, uncommitted inputs 0 |
| Browser compatibility | ADR-0006 §6 | Cannot be verified by a session (no JavaScript engine); static checks only |
| Verify installation and recovery | ADR-0006 §6 | `docs/INSTALL.md` and the installation check `research/install_check.py` (session 55); the git-history test skips without `.git` (session 59). Rehearsed on `2c925c4` (session 62), both exit 0. At the freeze both reran on `d550233` as release checks and passed (session 64) |
| Final benchmark comparison | ADR-0006 §4 | The table in the final report's Cycle 4 section, from committed results only: drafted by session 62, with EXP-0044's row (session 63) and the Cycle 4 rerun row, EXP-0048's (session 65). The release checks reran every harness case on the release candidate (session 64); the table's one later case, EXP-0048/c4-last, was added after the freeze (session 65) |
| Document negative results and limitations | ADR-0006 §8 | The final report is complete. Its Cycles 1 to 3 part was written by session 56 and fact-checked by sessions 56 and 61, Costs excepted (its Cycles 1 to 3 figures are checked by `final_report_numbers`, and session 65's second checker read its "Sessions." paragraph). Its Cycle 4 section was drafted by sessions 62 to 65 and fact-checked by sessions 63, 64 and 65 (twice), and session 66's checker read what was still unchecked. Cycle 4's Costs rows stand in tables of their own: the cost checker's tests cannot take Cycle 4 rows, a defect found after the freeze and recorded, not fixed (session 65) |

## Deliverables

| Deliverable | Where | State |
|---|---|---|
| Final verified candidate | ADR-0006 §2 | Named component by component in the final report's Cycle 4 section (session 64): the protocol on draft defaults; the 0.2 markdown rendering (values 0.2 a named candidate); linker v1 (linker v2 a named candidate, not better on EXP-0044's held-out tasks); the research champion `elicitation_v1` (F1 0.9388) |
| `reports/CYCLE_04.md` | this file | Sessions 55 to 66 each have a section. The summary below was written by session 66 and checked by a fresh fact-checker (session 66's section). The runner's record follows at the boundary |
| `reports/FINAL_RESEARCH_REPORT.md` | ADR-0006 §8 | Complete: session 65's commit, pushed at 04:54:26Z, holds the full draft, before the 05:10:58Z due time. Its Cycles 1 to 3 token and cost figures are checked by `research/experiments/final_report_numbers.py`, which the suite runs; Cycle 4's Costs rows are that script's printout, which nothing checks (the defect above) |
| Installation guide | `docs/INSTALL.md`, ADR-0006 §6 | Written and checked (session 55). Sections 5 and 6 (the extension, the guide's runner drill) were not run by any session |
| Release candidate | ADR-0006 §2 | `d550233` (`d5502334d0e4…`, session 63's commit), HEAD at the 03:30:10Z freeze. Its release checks passed, 03:30:10Z to 03:39:29Z (session 64). Since then only the files session 66's section lists changed: records, reports and the release notes, one harness case under ADR-0006 §2's allowance (EXP-0048/c4-last, session 65) with its freeze entry and tests, and data files the runner and the records keep |

## Cycle 4 summary

Written by runner session 66 (from about 04:54Z on 2026-11-05) from the session sections below and the
records they cite. Its only new evidence is session 66's start check and its reading of the
runner's state and ledger. Directive §5's items 1 to 3 (the times, the active and paused time,
and the commits and pushes) are the runner's record at the boundary; this summary gives items 4
to 10 (ADR-0006 §8). The final report (`reports/FINAL_RESEARCH_REPORT.md`) has the details,
fact-checked, in its "Cycle 4", "Negative and null results", "Limitations", "Costs" and "Owner
decisions" sections.

**Built in Cycle 4** (item 4), all before the 03:30:10Z code freeze except two things. One is a
harness case, EXP-0048/c4-last, under ADR-0006 §2's allowance; it came with its driver, its
freeze entry, a new test file and edits to two others, and session 65 listed those four files as
outside §2's paths. The other is the release notes' later edits, which §2 allows:
- `cross_context_v3`'s 8 blind held-out tasks, with EXP-0044's brief generator and freeze tool
  (session 55);
- linker v2 (EXP-0045; session 57), frozen, and kept as a named candidate;
- the installation guide `docs/INSTALL.md` and its check `research/install_check.py` (session 55);
- the final report's cost checker, `research/experiments/final_report_numbers.py` (session 56);
- the records manifest, `research/records_manifest.py` (session 59);
- the fidelity-property instrument of EXP-0046 (session 61);
- harness work: R4 fixed (session 59); W1 to W3 and W11's last links, and the last 9 captures
  frozen (session 60). The harness had 41 cases at the cycle's start and 42 at the freeze, and
  has 43 since EXP-0048/c4-last (session 65, under ADR-0006 §2's allowance);
- the release: `tbs.__version__` `0.2.0rc1` (session 59) and `RELEASE_NOTES.md` (drafted in
  session 57).

**Tests** (item 5).
- The full suite grew from 1,212 tests (session 55's gates) to 1,385 (session 65's). Every
  `unit_tests` run reported here was OK with 1 skipped, the JavaScript parity test.
- All 11 sessions from 55 to 65 passed the runner's gates, were committed to
  `dev/tbs-autonomous-research`, and had their pushes read back as verified (the runner's events
  in `orchestrator/state/run_state.json`, git-ignored, read by session 66).
- The release checks on `d550233` all passed (session 64; Deliverables). §7's mutation run caught
  64 of 64 mutants twice (sessions 60 and 65).
- Session 66's start check, 04:55:09Z to 04:56:22Z, exit 0: 43 cases, 35 match, 6 need local
  transcripts, 2 not reproducible; 324 tree files opened by 35 runs; uncommitted inputs 0.

**Experiments** (item 6): EXP-0044 to EXP-0048.
- EXP-0044, `cross_context_v3` (sessions 55 to 63): pre-registered, with a dev run of 32 calls
  (session 59) and the held-out chain of 264 calls (session 63). Its calls are the cycle's only
  experiment calls (item 9).
- EXP-0045, linker v2 (sessions 57 and 58), with its code review REV-0008 and its held-back batch
  REV-0009.
- EXP-0046, the fidelity properties of the 0.2 renderings, and EXP-0047, the blind review of
  EXP-0034 arm 3S's wrong values (both session 61). EXP-0046 is deterministic; EXP-0047's two
  readers were subagents.
- EXP-0048, the EXP-0031 instrument on sessions 55 to 64 (registered by session 64, run by
  session 65, no model calls).

**Verified improvements** (item 7): **none was promoted.** The research champion is still
`elicitation_v1` (F1 0.9388), and the release's linker and rendering are those Cycle 4 started
with: linker v1 and the 0.2 markdown rendering. What Cycle 4 verified is the release candidate:
its release checks, the harness (34 committed cases matched at the release checks, 35 since
session 65) and the mutation check. Linker v2 gained on its development and batch numbers
(EXP-0045, REV-0009) and in held-out success (0.597 against 0.287), but by the registered rule it
was not better on the held-out tasks, since its size and forbidden conditions failed.

**Failed hypotheses and negative results** (item 8).
- **EXP-0044 Q9: linker v2 is not better.** Its success was 0.597 against linker v1's 0.287, but
  its packets were 1.534 times v1's characters (bound 1.25) and matched 26 forbidden checks'
  patterns against 14.
- **EXP-0044 Q1r: no, on tokens only.** The author's closure matched full context (1.000 against
  1.000) at 0.571 of its input tokens (limit 0.5). Q5r and Q5v2: no. Q6r and Q6v2: not matched
  (arm 5's digest 0.992).
- **EXP-0048: no improvement in the sessions' own handoffs is measured,** for the fourth cycle
  running. Only the handoff's size is flagged (C1, C2); no session outcome is flagged, and no
  process change is adopted.
- **EXP-0046 found no new failure class** in values 0.2, but its search drew on REV-0003's and
  REV-0006's own inputs, so it could not find a class outside them.
- **EXP-0047:** all 32 of arm 3S's wrong values are checker misses, so EXP-0034's "forbidden kept
  out" counts understate arm 3S.
- **Values 0.3 was not built** (session 61).

**Token use** (item 9). The figures for sessions 55 to 64 are the cost checker's printout in the
final report's Costs, which nothing checks (the defect above):
- sessions 55 to 64: 511,527,025 tokens in the complete count and 454,933,016 in the ledger (11.1%
  missed, the subagents' share), USD 227.10. Each of these ledger rows equals its session's main
  transcript (EXP-0048);
- EXP-0044's calls: 289 committed rows (296 calls made), 5 errors (the usage-policy refusals),
  USD 6.52;
- sessions 1 to 64 with the calls of EXP-0001 to EXP-0048: 2,634,054,006 tokens (43.9% of the
  6B soft ceiling) and USD 1,255.46.
- Session 65's ledger row (46,990,091 tokens, USD 21.08) has no audit entry yet. With it, the
  ledger holds 1,570,457,401 tokens for sessions 1 to 65 (26.2% of the ceiling), the runner's
  "tokens used so far" at session 66's start, and 501,923,107 tokens and USD 248.19 for sessions
  55 to 65. The runner's record at the boundary gives the ledger's figure for all of Cycle 4's
  sessions.

**What remains after the run** (item 10; there is no next cycle).
1. **The owner decisions:** the final report's "Owner decisions", items 1 to 11. The most pressing
   are items 3 and 4: the release (merging `d550233` into `main`, and any tag) and the check of the
   final push after the run (runner defect E9).
2. **The cost checker's defect** (session 65). A fix to its tests and to `REQUIRED` would let
   Cycle 4's cost rows join the checked tables. It is a code change, so it waits until after the
   run.
3. **Known defects left in the code:** REV-0008's 11 findings in linker v2, REV-0006's 10 in
   values 0.2 (F1 high), the parts of W1 and W2 the fifth harness review judged still open, that
   review's four recorded findings (F4, F6, F7 and F9; session 60), and `render --compact`'s
   no-op on 0.2 packets (session 55).
4. **Never run by any session:** JavaScript (so browser compatibility is unverified), the
   extension's install (the guide's section 5) and the guide's runner drill (section 6).
5. **Not reproducible:** EXP-0031's and EXP-0043's main results.
6. **A pool entry behind its result:** `linker_v2` is still at `preregistered`. No session took the
   `scored` step that its `next` names for after Q9, and session 66 left
   `research/candidates/pool.json` unchanged after the freeze.

## Runner session 55 (research_planning, from 18:51:55Z)

- **Start.** The tree was clean at `353b404`, the runner's Cycle 3 checkpoint, tagged
  `tbs-cycle-03`, on top of session 54's `59df30f`. The handoff (session 54's packet) matched
  `git log` and the clock: it said session 55 would start in Cycle 4's research_planning, which
  `date -u` confirmed (18:51:55Z).
- **Owner input: none.** Line 3 of ADR-0004, ADR-0005 and ADR-0006 still says proposed, and no
  file records an approval.
- **The start check** (ADR-0006 §7): `python3 -m research.reproduce --require-committed`, from
  18:52:05Z to 18:53:17Z, exit 0. It printed 41 cases: 33 match, 6 needs local transcripts and 2
  not reproducible. Run-time inputs were 279 tree files opened by 33 runs, and uncommitted inputs
  0. No regression.
- **`cross_context_v3`: go, pre-registered as EXP-0044**
  (`research/experiments/EXP-0044-cross-context-v3-preregistration.md`).
  - **Why go:** linker v2 is to be built on tasks that have all been read, so without fresh tasks
    it has no held-out test. The authors cost subagent tokens only, and Q9c (carried values on
    arms 3L and 3L2) needs no model call.
  - **Frozen at 18:58:23Z, before any author was launched:**
    - the brief generator `research/experiments/exp_0044_briefs.py`, with 8 new domains and its
      test;
    - EXP-0034's template and task check, unchanged (same sha256 as `research/frozen.json`);
    - the 8 briefs;
    - the analysis plan `research/experiments/EXP-0044/analysis_plan.md` (sha256 `0caaeea7…`).

    Unlike EXP-0034, whose plan was hashed 3 minutes after its launch, the plan existed before
    any task did. The 10 new frozen files are in `research/frozen.json`: 166 entries then, 179 at
    the session's end.
  - **The authors:** 8 launched in one message, the launch done by 18:59:00Z (corrected by
    session 64, from "done by 18:59:00Z", which read as the authors finishing), with EXP-0034's prompt plus
    one line, "Do not start subagents" (a stated deviation). The record's Authoring table gives
    each author's time, tokens and counts, and each frozen sha256.
    - **All 8 were accepted and frozen by 19:18:24Z,** 19 minutes after the launch. They took
      848.5 to 1,154.0 s, and 1,129,765 tokens in all; the ledger misses them.
    - Seven were accepted on their first checker run. H36's first run failed on the generic
      JSON-array flag issue EXP-0034's Amendment 3 covers.
    - **`heldout.json` was merged at 19:18:24Z** (sha256 `915f30f9…`, 8 tasks, 265,881 bytes). The
      task check accepts it.
    - **Amendment 3 (19:25:43Z) moved it,** byte for byte, to
      `research/benchmarks/cross_context_v3/merged/`. Session 55 checked its own blindness claim
      with count-only searches. A search with the glob `*.json` returned the merged file, because
      the Grep tool's glob overrides `.ignore` for the files it names. It did not enter the
      ignored `tasks/` folder.
      - After the move, `*.json` and `**/*.json` searches return no v3 file.
      - A bare `*` glob still enters the folder. The rule is to exclude it with
        `!**/cross_context_v3/**`, which was checked.
    - The 8 task files and `heldout.json` are in `research/frozen.json`, which now has 179
      entries. Linker v2 may now be frozen, but no code may open the tasks before the addendum.
    - **No session has read a v3 task's text.** The session saw counts, and the authors' replies,
      which are kept git-ignored and not quoted.
  - **A freeze tool for v3,** `research/experiments/exp_0044_freeze.py`, with 9 tests. It reuses
    `exp_0034_freeze`'s `inspect` and `freeze` by import. Each task was frozen with `--only` and
    the ids of the authors that had reported, so a file an author might still edit was never
    frozen.
  - **A fresh plan Reviewer,** launched at about 19:01Z from a brief hashed at 19:00:58Z
    (`research/experiments/EXP-0044/plan_review_brief.md`). It reported at about 19:15Z (757.8 s,
    161,573 tokens) with 23 ids: 7 high, 12 medium, 3 low, and one withdrawn. Its file is
    `research/experiments/EXP-0044/plan_review.md`. Every finding was answered before any task
    text was read:
    - **Amendment 1 (19:12:49Z), before the first freeze,** closed two leak paths:
      - a `.ignore` file holding `*` in `research/benchmarks/cross_context_v3/`, so searches skip
        the committed tasks (P6). A Grep over `research/benchmarks/` then listed v2's task files
        and none of v3's;
      - the freeze tool now prints issue counts, not issue lines, which can quote held-out ids
        (P8);
      - the authors' replies are held-out text, kept only in a git-ignored file (P7).
    - **Amendment 2** answers every finding. Among them:
      - Q9's condition 4 is decided on the packets, as the ADR words it (P1);
      - the size bound is in rendered characters, fixed now (P3);
      - "better" needs a difference above `EPS` (P13);
      - the held-out calls stay inside testing_verification, by 03:30:10Z, with a 02:30Z cut-off
        for the v2 arms (P14);
      - Q5 and Q6 are decided both on 3S (the replication) and, with the addendum, on 3S2 (P15);
      - no code runs on the v3 tasks before the addendum (P22);
      - one addendum only (P23).
    - **P11:** the four product files EXP-0034 pinned but the registry did not list
      (`tbs/packet02.py`, `tbs/resolver.py`, `tbs/canonical.py`,
      `research/benchmarks/paired_handoff.py`) are now in `research/frozen.json`.
- **Implementation, priority 1 (ADR-0006 §11), started while the authors ran:**
  - **`docs/INSTALL.md`,** the installation guide: requirements, getting the code, the
    `python3 -m tbs` walkthrough with real outputs, the tests, the gates and the harness, the
    extension, and a SIGKILL drill runbook for the owner. The runbook and the extension steps are
    marked as not run by any session.
    - The walkthrough ran twice, each time in a new empty folder, and printed the same bytes.
    - **Found on the way:** `render --compact` has no effect on a 0.2 packet. The 0.2 path in
      `tbs/cli.py` does not read the flag. The guide states this; the code is unchanged.
  - **The installation check,** `research/install_check.py`, with 12 tests in
    `tests/test_install_check.py`.
    - It exports a commit with `git archive` (or, with `--worktree`, the files the next commit
      would hold), runs the guide's `console` commands there and compares their output. With
      `--suite` it also runs the unit tests and names the ones that fail.
    - It prints what it cannot check: the `no_secrets` and `file_size` gates, the extension and
      the drill.
    - One of its tests runs the real guide against the current `tbs/` package, so the guide
      cannot drift from the code without failing the suite.
    - **`--worktree --suite`, 19:10:59Z to 19:14:06Z:** 10 of 10 commands match. The suite in the
      export ran 1,212 tests, with 1 failure and 1 skipped. The failure is
      `tests.test_pool.RepositoryPoolTest.test_committed_pool_holds`: `research.pool check` calls
      `review.git_probe`, which needs git history, and an export has none. That is the one test
      ADR-0006 §6 asks the check to name.
  - **The README's status line** ("Cycle 1 prototype") is updated, and links the guide.
- **Final checks, on the final tree** (session 55's files uncommitted until the runner commits
  them). A first full chain, 19:19:45Z to 19:24:02Z, passed. It was rerun because Amendment 3
  then changed `exp_0044_freeze.py` and two tests. The rerun's results:
  - `python3 -m research.reproduce`, 19:27:01Z to 19:28:13Z, exit 0. It printed 41 cases: 33
    match, 6 needs local transcripts and 2 not reproducible. Run-time inputs were 279 tree files
    opened by 33 runs, and uncommitted inputs 0, so no case reads a file this session added or
    changed.
  - `python3 -m gates check`, to 19:31:15Z, exit 0, all 5 gates passed:
    - `evaluator_integrity`: protected files match the pin;
    - `no_secrets`: clean;
    - `file_size`: ok;
    - `unit_tests`: 1,212 tests OK (skipped=1). The skipped test is the JavaScript parity test,
      run only with `TBS_JS_ENGINE`;
    - `benchmark_non_regression`: F1 0.9388, equal to the champion.
  - `python3 -m research.frozen check`: ok, 179 entries. `research.pool check`: ok, 7
    candidates. `research.review check --git`: ok, 7 records.
  - `python3 -m research.install_check --worktree`: 10 of 10 commands match, on 738 files.
  - After these checks, only this report changed. No test reads it, and the harness run above
    shows that no case does either.
- **Cost.** No experiment model calls. Nine subagents, which the ledger misses: the 8 authors
  (1,129,765 tokens) and the plan Reviewer (161,573 tokens). The session did not end its turn
  before its final reply, so its ledger row should be whole.
- **Searches.** Every content search this session ran fits one of three cases:
  - it predates the `.ignore` file, when no v3 task existed in the tree;
  - it skipped `research/benchmarks/cross_context_v3/` (Amendment 1, P6);
  - it was one of the probes that tested the `.ignore` (Amendment 3). Two of those, with the
    globs `*.json` (before the move) and `*`, reached v3 files. They were count-only searches for
    the schema string, and printed file paths and match counts, no content.

## Runner session 56 (research_planning into implementation, from 19:35:34Z)

- **Start.** The tree was clean at `32b33a2`, session 55's commit. `git log --decorate` showed
  the local remote-tracking ref `origin/dev/tbs-autonomous-research` at the same commit. The handoff
  (session 55's prose; the packet says the same) matched `git log` and the clock: `date -u`
  printed 19:35:34Z, in research_planning, which ends at 20:03:46Z.
- **Owner input: none.** Line 3 of ADR-0004, ADR-0005 and ADR-0006 still says proposed, and no
  file records an approval.
- **The start check:** `python3 -m research.reproduce --require-committed`, 19:35:44Z to
  19:36:58Z, exit 0. It printed 41 cases: 33 match, 6 needs local transcripts and 2 not
  reproducible. Run-time inputs were 279 tree files opened by 33 runs, and uncommitted inputs 0.
  No regression.
- **The installation check on HEAD** (handoff step 3.1): `python3 -m research.install_check --ref
  HEAD --suite`, 19:37:25Z to 19:40:30Z, on `git archive` of `32b33a2`. 10 of 10 commands match.
  The suite in the export ran 1,212 tests, with 1 failure and 1 skipped. The failure is again
  `tests.test_pool.RepositoryPoolTest.test_committed_pool_holds`, which needs git history. The
  check exits 1 for that failure. It names the gates and steps it cannot check, as session 55's
  run did. So on a committed export the result equals session 55's working-tree result.
- **The task: the final report's Cycles 1 to 3 part, with a script that checks its figures**
  (ADR-0006 §8; §11 ranks the final report second, after the release checks and the guide). It
  was chosen over linker v2 (ranked sixth). But linker v2's path to the EXP-0044 addendum takes
  several sessions, and the addendum is due by 02:30:00Z. So this session's handoff asks the next
  session to start it.
  - **`reports/FINAL_RESEARCH_REPORT.md`** (new): the question; what TBS is, as built; what was
    verified; negative and null results; limitations; costs; owner decisions; how to reproduce;
    and a Cycle 4 placeholder.
    - Each statement comes from a cycle report's summary or the record it cites.
    - **"What was verified" states ADR-0006 §1's yardstick and splits the evidence in two.** One
      table lists the results with a harness case, each with its case names and its evaluator
      and review history. A list gives Cycle 1's results, which have records but no harness case.
    - No result is called verified that has no reproduction case.
  - **`research/experiments/final_report_numbers.py`** (new), with 18 tests in
    `tests/test_final_report_numbers.py`. It reads only the report's "## Costs" section, and
    checks:
    - each row of the sessions table (cycle, sessions, complete count, ledger tokens, the share
      the ledger misses, dollars);
    - each row of the experiment-calls table (records range, the experiments with calls, calls,
      errors, input and output tokens, dollars);
    - the total-recorded-use, ledger and smoke-run sentences.

    A finished cycle's row must cover all of its sessions; the ledger's last cycle may be given in
    part, so later ledger rows do not break the committed report. Single-cycle record ranges must
    follow each other. The total must name the widest rows' sessions and records.
    - **Its tests pin it to the cycle reports' own figures.** These are the complete counts and
      ledger tokens of sessions 1 to 23, 25 to 37, 41 to 52, 1 to 37 and 1 to 52, and the call
      totals of EXP-0001 to EXP-0022 and EXP-0001 to EXP-0043.
    - **Each of the 75 checked groups, changed by one digit, is caught.**
    - A dropped experiment, a gap between record ranges, and a session whose dollars differ from
      its ledger row are each caught.
    - Later sessions and experiments leave the committed report valid.
  - **The usage audit was rebuilt** with sessions 53 to 55: `python3 -m
    research.experiments.session_usage --out orchestrator/token_ledger/cost_state_audit.json`
    (first to a scratch file). It wrote 55 sessions and printed `consistent`. The 52 earlier
    entries are unchanged, compared entry by entry.
  - **The figures, from `final_report_numbers`** (sessions 1 to 54 are Cycles 1 to 3 in the
    ledger's `cycle` field). The complete count was 319,487,693, 647,732,580 and 1,137,499,442
    tokens for Cycles 1, 2 and 3. The ledger misses 13.3%, 58.3% and 54.1% of them, and 49.2% in
    all. The dollars were $992.57 in all. Experiment calls: 2,316, USD 29.26. Total recorded use:
    2,120,969,836 tokens (35.3% of the 6B soft ceiling), $1021.84.
    `python3 -m research.experiments.final_report_numbers` printed `11 claims checked` and
    `consistent` at 19:44:45Z.
  - **A test defect, found and fixed before the final run.** As first written, one test built its
    Cycle 4 row from every Cycle 4 session in the ledger. When the runner adds session 56's row,
    the audit will still lack that session, so the test would have errored in session 57's gates.
    The test now uses explicit sessions. A new test covers exactly that state: a ledger row the
    audit does not hold yet leaves the committed report valid.
- **A fresh fact-check of everything except Costs** (one general-purpose subagent, launched at
  about 19:49Z and reported at about 19:58Z: 566.5 s, 73 tool uses, 175,824 tokens; the ledger
  misses them).
  - Its brief, `orchestrator/state/s56/fc_brief.md` (git-ignored), gave it the report, the cycle
    reports and the records to compare against. It was not told the Developer's own concerns.
  - It forbade the v3 paths and every glob that matches folder names, and told it to start no
    subagents and make no model calls. It reported that it opened nothing under those paths.
  - It found 14 problems, K1 to K14, none in a figure of Costs, which it did not check. Session 56
    applied all 14. It applied them to a git-ignored copy while the checker was still reading, and
    copied the copy back after its reply. The session had already fixed K1 on its own
    read-through, at about 19:52Z, after the checker had read the first version. It fixed three
    other passages then: values 0.2's row (now "no loss", with the 16% for sender-built packets),
    Cycle 1's ceiling sentence (now scoped to the experiments that compared forms), and a new
    sentence saying that not every row meets all three conditions.

  | Id | Finding | Applied |
  |---|---|---|
  | K1 | "covers EXP-0023 to EXP-0043": EXP-0037 and EXP-0038 have no harness case | Names both exceptions |
  | K2 | "each cycle report's Plan and owner input": Cycle 1's report has no such section | Cites `CYCLE_02.md` to `CYCLE_04.md` |
  | K3 | The yardstick is ADR-0005 §1 (session 38); ADR-0006 §1 added the harness-case clause, so it is not a restatement | Both named, with their sessions |
  | K4 | Cycle 3's "median 2.8 times" is the ratio of two medians over pairs from different senders; the same-sender measure, comparable with 1.07 and 1.75, is 3.39 (n = 2) | Same-sender ratios for all three cycles; the 2.8 described as what it is |
  | K5 | Values-only 0.1's batch failure and rejection are in EXP-0040, not EXP-0039 | Cites EXP-0040 |
  | K6 | EXP-0034's Q4 is reproduced by EXP-0034/extra, not /heldout | Case corrected |
  | K7 | The harness row sat in the table of results with a reproduction case, but the harness has no case | Moved beside the drill, under a heading saying neither has a case |
  | K8 | Not every Cycle 1 experiment has a driver or per-call rows | Per-call rows for EXP-0003 to EXP-0021 only |
  | K9 | "each fact-checked when it was written": Cycle 1's was checked by sessions 14 to 24, Cycle 2's by session 39 | Names who checked each |
  | K10 | H-0005 was tested on elicitation, not handoffs | Six on handoffs, H-0005 on elicitation |
  | K11 | "Nothing here is new evidence" overlooked session 56's start check and audit rebuild | Both named as exceptions |
  | K12 | The status said the fact-check is in testing_verification; this one ran in research_planning | Says this session's check ran, and ADR-0006 §8's is still to come |
  | K13 | "none occurs on the tested packets" read as REV-0007's batch; the source says EXP-0039's 62 packets | Scoped to the 62 packets, with the batch's coverage stated |
  | K14 | "28 of 30 ... mislinks (8)" is the failure review's manual count, not a harness case, and is 8 values from one mislink | Marked as the failure review's; reworded. The EXP-0024 row's failure-review sentence is marked the same way |

  After the copy-back, `final_report_numbers` printed `consistent` again (19:58:48Z), and the
  checker's 18 tests passed.
- **Final checks, on the final tree** (session 56's files uncommitted until the runner commits
  them). An earlier gates run, before the fact-check's edits, passed too (19:53:40Z to 19:56:45Z).
  - `python3 -m research.reproduce`, 19:59:38Z to 20:00:50Z, exit 0. It printed 41 cases: 33
    match, 6 needs local transcripts and 2 not reproducible. Run-time inputs were 279 tree files
    opened by 33 runs, and uncommitted inputs 0. So no case reads a file this session added or
    changed, the rebuilt audit included.
  - `python3 -m gates check`, to 20:03:54Z, exit 0, all 5 gates passed:
    - `evaluator_integrity`: protected files match the pin;
    - `no_secrets`: clean;
    - `file_size`: ok;
    - `unit_tests`: 1,230 tests OK (skipped=1), session 55's 1,212 plus this session's 18;
    - `benchmark_non_regression`: F1 0.9388, equal to the champion.
  - `python3 -m research.frozen check`: ok, 179 entries. `research.pool check`: ok, 7 candidates.
    `research.review check --git`: ok, 7 records.
  - `python3 -m research.install_check --worktree`: 10 of 10 commands match, on 741 files, exit 0.
  - After these checks, only this report changed. No test reads it, and the harness run above
    shows that no case does either.
- **Cost.** No experiment model calls. One subagent, the fact-checker, which reported 175,824
  tokens; the ledger misses them. The session did not end its turn before its final reply, so its
  ledger row should be whole.
- **Searches.** Every content search this session ran skipped
  `research/benchmarks/cross_context_v3/`. Each used Grep with no glob, a glob that names files
  (`*.py`, `*.md`, `EXP-0042-*.md`) or the negated glob `!**/cross_context_v3/**`, and no v3 file
  appeared in any result. No v3 task, and no author's reply, was opened. The fact-checker's brief
  forbade those paths, and it reports opening nothing there.

## Runner session 57 (implementation, from 20:08:44Z)

- **Start.** The tree was clean at `6e2d7b0`, session 56's commit, with the local
  remote-tracking ref at the same commit. Session 56's packet matched `git log` and the clock
  (`date -u` printed 20:08:44Z, in implementation, which ends at 01:27:46Z).
- **Owner input: none.** Line 3 of ADR-0004, ADR-0005 and ADR-0006 still says proposed, and no file
  records an approval.
- **The start check:** `python3 -m research.reproduce --require-committed`, exit 0 by 20:10:15Z.
  It printed 41 cases: 33 match, 6 needs local transcripts and 2 not reproducible. Run-time inputs
  were 279 tree files opened by 33 runs, and uncommitted inputs 0. No regression.
- **The task: linker v2** (ADR-0006 §3; §11 ranks it sixth). It was started now because its path
  to EXP-0044's addendum, due by 02:30:00Z, needs a batch committed in one session and run in a
  later one. Record: `research/experiments/EXP-0045-linker-v2.md`.
  - **The measures and the size bound came first** (§1, hashed at 20:14:29Z, before any v2 code;
    byte copy `research/experiments/EXP-0045/record_at_bound.md`). Only the controls had been
    measured. The bound: pooled rendered characters at most 1.25 times linker v1's, over the same
    tasks and workspaces. For EXP-0044 it reads: arm 3S2's pooled characters over the 8 tasks at
    most 1.25 times arm 3S's.
  - **The candidate,** `tbs/candidates/linker_v2.py`, adds descriptions before v1's rule 6. A
    description's head links the concept whose best label shares at least two of its words. A
    description with an entry is covered whole, so a source named in its tail is never linked.
    Its compile function is a new file, `tbs/candidates/packet02_linker_v2.py`. Linker v1 is the
    control, unchanged.
  - **Three measured versions; the third was frozen at 20:23:31Z.** On development data only
    (EXP-0024's 10 tasks and EXP-0034's 14, with the 14 blind senders' workspaces), by the
    record's rule:

    | Group | Carried, v1 to v2 | Size ratio (bound 1.25) |
    |---|---|---|
    | EXP-0024, authors' workspaces | 55 to 58 | 0.9494 |
    | EXP-0034, authors' workspaces | 57 to 65 | 1.0120 |
    | EXP-0034, senders' workspaces | 44 to 65 | 1.2430 |

    On the 24 labelled tasks, correct links rose from 87 to 96 and wrong links fell from 23 to 9.
    Linker v1's rows reproduce the registered Q4 details. The size margin on the senders'
    workspaces is thin. These are development numbers, not a test.
  - **Frozen:** pool entry `linker_v2` at `frozen` (`research.pool check`: ok, 8 candidates);
    `research/frozen.json` lists linker v2, its compile function and the batch scorer (182
    entries).
  - **Blindness:** no v3 task, author reply or `exp_0044_briefs.py` was opened; every search
    skipped the v3 folder. `heldout.json` (`915f30f9aa0c...`) was merged before the freeze.
- **Its code review and held-back batch** (ADR-0006 §3), both by fresh general-purpose subagents
  launched at about 20:27Z in one message. Their briefs were hashed at 20:26:39Z, and each prompt
  named only its brief. Neither started subagents.
  - **REV-0008, the code review,** reported at 20:38:28Z (692 s, 57 tool uses, 136,829 tokens):
    11 findings. The Developer reproduced all of them on the frozen file
    (`research/experiments/exp_0045_rev_repro.py`, 16 of 16 deterministic cases, pinned by a test;
    F8's timing too). None is fixed. Two are high: F1, an undocumented possessive cut that makes
    "the project's" the whole head, and F2, heads that take in verbs, so a second concept named in
    the tail is never linked. The domain check found no word of the 8 held-out domains in any rule
    or word list. It found two borderline words in docstring examples (F9 and F10). The pool
    entry is at `reviewed`, and its `next` lists the fixes for a v2.1.
  - **REV-0009, the batch,** reported at 20:37:43Z (645 s, 14 tool uses, 130,377 tokens). The
    Developer hashed it at 20:37:44Z without opening it: 38 items (22 spec, 16 meaning), 35
    require and 17 forbid entries, and 67 mentions (51 defined, 16 gaps), sha256 `688d72dedab1...`.
    Tier `committed`; its first run is for session 58 or later. Its scorer,
    `research/review/linker_batch.py`, was written from the brief before the batch existed (10
    tests), and is listed in `research/frozen.json` with the batch (183 entries).
    - The pass rule, fixed by the brief: no fault; no miss or leak on the spec items; and, pooled
      over the meaning items, no more wrong links and no fewer correct links than linker v1.
    - The writer disclosed a tilt that favours any linker that covers descriptions: person
      concepts carry first-name aliases, which v1 links inside descriptions.
    - It also disclosed that it read the candidate file to line 140, past the docstring.
  - **For EXP-0044:** the addendum needs `batch_passed`, and it is due by 02:30:00Z. If the batch
    fails, a dated note drops arms 3L2 and 3S2. A v2.1 would need its own freeze, review and
    committed batch before then.
- **Also drafted:** `RELEASE_NOTES.md` (ADR-0006 §2), stating what is in the release, where the
  evidence is, the draft defaults and the known limits. `tbs.__version__` is still `0.1.0`. Every
  harness case imports `tbs/__init__.py`, so the bump is left for the start of a session, after
  its start check. (Note by session 64: session 59 moved it to `0.2.0rc1`.)
- **An early full suite** (20:33Z to 20:36:25Z): 1,259 tests OK (skipped=1), session 56's 1,230
  plus this session's 29.
- **Final checks, on the final tree** (session 57's files uncommitted until the runner commits
  them):
  - `python3 -m research.reproduce`, 20:40:10Z to 20:41:23Z, exit 0. It printed 41 cases: 33
    match, 6 needs local transcripts and 2 not reproducible. Run-time inputs were 279 tree files
    opened by 33 runs, and uncommitted inputs 0. So no case reads a file this session added or
    changed.
  - `python3 -m gates check`, to 20:44:29Z, exit 0, all 5 gates passed: `evaluator_integrity`,
    `no_secrets`, `file_size`, `unit_tests` (1,259 tests OK, skipped=1) and
    `benchmark_non_regression` (F1 0.9388, equal to the champion).
  - `python3 -m research.frozen check`: ok, 183 entries. `research.pool check`: ok, 8 candidates.
    `research.review check --git`: ok, 9 records.
  - `python3 -m research.install_check --worktree`: 10 of 10 commands match, on 759 files, exit 0.
  - After these checks, only this report changed. No test reads it, and the harness run above
    shows that no case does either.
- **Cost.** No experiment model calls. Two subagents, the Reviewers, reported 136,829 and 130,377
  tokens; the ledger misses them. The session did not end its turn before its final reply, so its
  ledger row should be whole.
- **Searches.** Every content search this session ran skipped
  `research/benchmarks/cross_context_v3/`. Each used Grep with no glob, or on named files, and no v3
  file appeared in any result. Glob lists file names only, and it returned no v3 file. The session
  opened no v3 task, no author reply and not `exp_0044_briefs.py`. The code Reviewer read `PLAN` there, as
  its brief allowed. The batch writer opened nothing on the held-out paths.

## Runner session 58 (implementation, from 20:49:09Z)

- **Start.** Session 57's commit `fa72285` was on top, at the remote-tracking ref, and the tree was
  clean. **Owner input: none.** Line 3 of the three ADRs still says proposed, and there is no
  approval file.
- **The start check:** `python3 -m research.reproduce --require-committed`, 20:49:32Z to 20:50:45Z,
  exit 0. It printed 41 cases: 33 match, 6 needs local transcripts and 2 not reproducible. There
  were 279 run-time inputs and 0 uncommitted inputs.
- **REV-0009, linker v2's held-back batch, passed on its first run** (20:51:02Z, the registered
  command). The batch had been committed in `fa72285eb9da` (20:49:02Z), and that commit was named
  in its record before the run. The batch was not opened before the run.
  - 38 of 38 items were valid: 22 spec and 16 meaning.
  - On the spec items there were no misses, no leaks and no faults.
  - On the meaning items, correct links were 27 against linker v1's 16, and wrong links 5 against
    v1's 24. No meaning item was worse on either count.
  - The writer's disclosed tilt still holds: first-name aliases add to v1's wrong links.
  - REV-0008's F1, F2 and F11 stand unfixed. The batch does not test them.
- **The pool:** `linker_v2` took the step `batch_passed` at 20:51:38Z and `preregistered` at
  20:54:25Z.
- **EXP-0044's one addendum (Amendment 4),** written from 20:53:37Z, before any EXP-0044 model call
  and the 02:30:00Z cut-off.
  - It states linker v2's sha256 (`1b2dfc92bc38...`) and its compile function's
    (`91718f184b4b...`).
  - It quotes EXP-0045 §1's size bound unchanged.
  - It runs v2 as frozen (P23).
  - It came before the driver, against P4's numbering; the record states why. EXP-0045 §6 records
    the run.
- **The EXP-0044 driver** (`research/experiments/exp_0044.py`, reusing `exp_0034.py` by import).
  - It was written and tested on stand-in tasks, with no v3 task loaded.
  - A fresh Reviewer reviewed it (490 s, 44 tool uses, 154,291 tokens; record
    `research/experiments/EXP-0044/driver_review.md`).
  - Its 9 findings included two high ones. D1: `worksheet` printed every held-out required check
    before the gold run. D2: a mixed dev and held-out task list skipped every held-out gate.
  - D1 to D8 were fixed in version 2, each with a regression test (39 tests). D9, one process per
    output folder (inherited), is stated, not changed.
  - The driver refuses every held-out command until the EXP-0044 record states its sha256 and the
    analysis code's (step 5a). Neither is registered yet.
- **The analysis code** (`research/experiments/exp_0044_analysis.py`) holds the questions and the
  report assembly in one file.
  - Q9 and Q9L have the four conditions. Q5r/Q5v2, Q6r/Q6v2 and Q1r/Q1s are covered, with P16's
    per-question completeness, MIN_TASKS 7 and seed 44.
  - A second fresh Reviewer (482 s, 53 tool uses, 156,266 tokens; record
    `research/experiments/EXP-0044/analysis_review.md`) found the Q9 conditions, the P15
    parameterisation and the P16 gating correct, and D1 to D8 fixed.
  - It made 12 findings. Three are medium:
    - A8: before the gold runs, the report listed every required check id.
    - A1: `--no-v2` was not tied to the record.
    - A2: a later pool step made the report raise.
  - A1 to A4, A6 to A8, A11 and A12 are fixed in version 2 (33 tests, including a seven-task run
    whose verdicts decide).
  - A5, A9 and A10 are stated in the EXP-0044 record. The main one: Q9's size and forbidden
    conditions have no minimum number of tasks with packets.
- **Not done, for session 59:** the dev run on D11 and D12, its pipeline review, and the
  registration (step 5a). Neither file's sha256 is in the EXP-0044 record yet, because the
  driver reads that record to open the held-out phases. No EXP-0044 model call has been made.
- **An early full suite** (21:18:00Z to 21:21:16Z): 1,318 tests OK (skipped=1).
- **Final checks, on the final tree** (this session's files uncommitted until the runner commits
  them):
  - `python3 -m research.reproduce`, 21:27:54Z to 21:29:06Z, exit 0. It printed 41 cases: 33
    match, 6 needs local transcripts and 2 not reproducible. There were 279 run-time inputs and
    0 uncommitted inputs.
  - `python3 -m gates check`, 21:29:06Z to 21:32:43Z, exit 0. All 5 gates passed:
    `evaluator_integrity`, `no_secrets`, `file_size`, `unit_tests` (1,331 tests OK, skipped=1)
    and `benchmark_non_regression` (F1 0.9388, equal to the champion).
  - The registry checks were all ok: `research.frozen check` (183 entries), `research.pool check`
    (8 candidates) and `research.review check --git` (9 records).
  - `python3 -m research.install_check --worktree`: 10 of 10 commands match, on 768 files.
  - After these checks only this report changed.
- **Cost.** There were no EXP-0044 model calls and no other experiment calls. Two subagents, the
  Reviewers, reported 154,291 and 156,266 tokens; the ledger misses them. The session never
  ended its turn before its final reply, so its ledger row should be whole.
- **Searches.** Every content search skipped `research/benchmarks/cross_context_v3/`: Grep ran with
  no glob or on named files, and no v3 file appeared in any result. The session opened no v3
  task, no author reply and not `exp_0044_briefs.py`. It did read the EXP-0044 record's list of
  the 8 domains, which is not task text (P21). Both Reviewers opened nothing on the held-out paths.

## Runner session 59 (implementation, from 21:37:30Z)

- **Start.** Session 58's commit `d8d98a7` was on top, at the remote-tracking ref, and the tree was
  clean. **Owner input: none.** Line 3 of ADR-0004, ADR-0005 and ADR-0006 still says proposed,
  and there is no approval file.
- **The start check:** `python3 -m research.reproduce --require-committed`, 21:37:50Z to
  21:39:03Z, exit 0. It printed 41 cases: 33 match, 6 needs local transcripts and 2 not
  reproducible. There were 279 run-time inputs and 0 uncommitted inputs.
- **The version:** `tbs.__version__` is `0.2.0rc1`, by 21:39:32Z (ADR-0006 §2). It moved after the
  start check and before EXP-0044's dev run, so the dev run and the held-out run import the same
  `tbs/__init__.py`. `RELEASE_NOTES.md` was updated: the version, linker v2's passed batch, and the
  installation check's skipped test.
- **EXP-0044's dev run (step 5), 21:39:51Z to 21:41:57Z,** on D11 and D12, with fresh material:
  - 32 calls, USD 0.814559 of the USD 10 cap, with no error, no missing material and no skipped
    job;
  - both senders and both writers were accepted on their first call;
  - 28 receiver rows;
  - `call_costs` reports EXP-0044 as 32 calls, and its audit is clean.
  - A new summary, `research/experiments/exp_0044_dev.py` (4 tests), runs the registered analysis
    functions on the dev rows; nothing on dev decides anything.
  - On dev, haiku's arm 3S2 passed 13 of 14 required checks against arm 3S's 8 of 14. Q9's
    condition 4 fails there: 3S2's packets match 11 forbidden patterns against 3S's 6, as P18
    stated before any data.
  - Record: the EXP-0044 record's section "The dev run (step 5; session 59 …)".
- **The pipeline review** of the dev run (`research/experiments/EXP-0044/pipeline_review.md`):
  - A fresh Reviewer was launched at about 21:42:20Z and reported at about 21:52Z (575.9 s, 59
    tool uses, 193,969 tokens). It found nothing high.
  - **V2 (medium):** a call's error string can hold part of a reply, and the driver logged it. On
    held-out input before the gold verdicts, that would show held-out text. **Fixed in the
    driver's version 3:** held-out phases log the error by its length only. Two regression tests
    were added; the driver's tests are now 41.
  - V1, V3, V5 and V6 (low) are stated, not changed. V4 (low), linker v2's visible mistakes on
    dev, is reported under P23.
- **Registration (step 5a) at 21:54:31Z,** before step 6 and any held-out call:
  - `exp_0044.py` version 3: `90cfb5ab014e…`;
  - `exp_0044_analysis.py` version 2: `ba0be9021384…`;
  - both full sha256 are in the EXP-0044 record's section "Registration (step 5a …)", and both
    files are in `research/frozen.json` (185 entries);
  - `python3 -m research.experiments.exp_0044 pins` then printed `"problems": []` and
    `"registration": []`.
  - The held-out steps (validity, senders and writers, material, gold, worksheet and verdicts,
    receivers, analysis) are for testing_verification, from 01:27:46Z on 2026-11-05. Every
    held-out call must finish by 03:30:10Z.
- **The installation check's git-history test** (ADR-0006 §6):
  - `tests.test_pool.RepositoryPoolTest.test_committed_pool_holds` is now skipped where the tree
    has no `.git`, with that reason.
  - `research.install_check --suite` now runs the suite verbosely and names every skipped test
    with its reason (3 new tests).
  - `python3 -m research.install_check --worktree --suite`, 21:50:10Z to 21:53:53Z, exit 0: 10 of
    10 commands match on 782 files, and the suite in the export ran 1,338 tests, `OK
    (skipped=2)`, both skips named. Before this change, the same command exited 1 with one
    failure.
- **The records manifest** (ADR-0006 §10), `research/records_manifest.py` (6 tests):
  - It lists the git-ignored files the records rest on, by path, size and sha256, with no
    content: the runner's state, log and session records; the handoff files; EXP-0044's authors'
    replies (hashed, never printed); and the Reviewers' and fact-checkers' working files.
  - It refuses any held-out path.
  - The first snapshot, `research/records_manifest.json`, lists 570 files. A test confirms with
    git that every one is ignored and untracked.
  - Live files change every session, so the final session rebuilds it.
- **Harness defect R4 fixed** (ADR-0006 §7; `research/experiments/EXP-0037/review.md`, "R4 fixed").
  - Before the fix, a sandboxed driver could change or delete other files of its copy, and the
    case still matched.
  - `_execute` now hashes the whole copy before and after the driver runs. Any other change
    makes the case `differs`, and `capture` refuses.
  - The fix has a test (`test_a_sandboxed_driver_may_not_change_other_files_of_its_copy`) and a
    mutant (R4: 51 mutants now).
  - Run alone, the mutant was caught by that test. Both sandboxed real cases still match.
  - The full mutation run is for testing_verification (§7).
  - Still open: the loose links of W1 to W3, W11's last one, and the freeze of the captures not
    yet frozen.
  - (Note by session 64: session 60 made §7's one full mutation run, 64 of 64 mutants caught, in
    implementation, and closed or narrowed these items; see session 60. No mutation run was
    pending in testing_verification.)
- **A first final-check chain** ran from 21:59:32Z to 22:04:27Z and passed. The unit_tests gate
  ran 1,346 tests, OK. It was rerun because the R4 fix then changed the harness.
- **Final checks, on the final tree** (this session's files uncommitted until the runner commits
  them), 22:08:40Z to 22:13:35Z:
  - `python3 -m research.reproduce`, to 22:09:52Z, exit 0. It printed 41 cases: 33 match, 6
    needs local transcripts and 2 not reproducible. There were 279 run-time inputs.
    - Uncommitted inputs were 2: `research/reproduce/__init__.py` and `tbs/__init__.py`, both
      changed by this session. They clear when the runner commits.
  - `python3 -m gates check`, to 22:13:32Z, exit 0. All 5 gates passed: `evaluator_integrity`,
    `no_secrets`, `file_size`, `unit_tests` (1,347 tests OK, skipped=1) and
    `benchmark_non_regression` (F1 0.9388, equal to the champion).
  - The registry checks were all ok: `research.frozen check` (185 entries), `research.pool check`
    (8 candidates) and `research.review check --git` (9 records).
  - `python3 -m research.install_check --worktree`: 10 of 10 commands match, on 786 files.
  - `python3 -m research.experiments.exp_0044 pins` printed `"problems": []` and
    `"registration": []`.
  - After these checks, only this report changed. No test reads it.
- **Cost.**
  - EXP-0044's dev run: 32 model calls, USD 0.814559.
  - One subagent, the pipeline Reviewer, reported 193,969 tokens; the ledger misses them.
  - The session never ended its turn before its final reply, so its ledger row should be whole.
- **Searches.** Every content search skipped `research/benchmarks/cross_context_v3/`. Grep ran with
  no glob, on named files, or with the negated glob `!**/cross_context_v3/**`. Glob and `ls`
  listed file names only.
  - The session opened no v3 task, no author reply, not `exp_0044_briefs.py` and no author
    brief.
  - The records manifest hashes `orchestrator/state/s55/author_replies.md` without printing it.
  - The pipeline Reviewer opened nothing on the held-out paths.

## Runner session 60 (implementation, from about 22:18Z)

- **Start.** Session 59's commit `51d1894` was on top, at the remote-tracking ref, and the tree was
  clean. **Owner input: none.** Line 3 of ADR-0004, ADR-0005 and ADR-0006 still says proposed.
- **The start check:** `python3 -m research.reproduce --require-committed`, 22:18:56Z to
  22:20:09Z, exit 0. It printed 41 cases: 33 match, 6 needs local transcripts and 2 not
  reproducible. There were 279 run-time inputs and 0 uncommitted inputs.
- **The last known harness defects of ADR-0006 §7 are closed** (`research/experiments/EXP-0037/review.md`,
  "W1 to W3 and W11 linked; the last captures frozen"). Each has a test and a mutant, no capture
  was re-captured, and no driver changed. (Note by session 64: the fifth review below found W1 and
  W2 only partly fixed, and some links are still missing, as "Still unlinked" says; W3, W11's last
  probe and the freeze are done. Session 61's fact-check, K3, corrected the final report the same
  way.)
  - **W11's last probe and W2's two rows.** EXP-0027/mutations' rows at 4 and 1 are linked to
    session 49's reruns on committed trees, which `EXP-0037/review.md` line 280 records. The row
    at 4 changed to 0, the third review's probe, now fails the links.
  - **W2's 54 reject lines.** A count on EXP-0029 line 312 requires 54 lines that say the reject
    did not load. A test requires their names to be the conformance file's rejects, in order.
  - **W1.** A test ties call-costs' rows and total to EXP-0024 line 1275 (1,731 calls, USD 18.62)
    and EXP-0034's row. The reviews' probes, a row changed from 108 to 999 calls and the total
    changed from USD 27.53 to 99.99, now fail.
  - **W3.** A test shows that the case writers' `"added": []` follows from their code and the
    committed conformance file.
  - **Still unlinked:** each reject line's error text, each early call-cost row's own figures
    (only their sums are linked), the token totals and the smoke row.
  - **The 9 captures not yet frozen are frozen,** by the sha256 the records already stated, each
    equal to its file. All 20 captures are now in `research/frozen.json` (194 entries,
    `ok: 194 entries, 0 problems`). The links of the four captures added in sessions 50 and 52
    have had no review.
  - **Tests and mutants.** The harness's three test modules ran 78 tests OK (3 new). The six new
    or changed mutants, run alone, were each caught by the test written for it.
  - The four affected real cases (`--only EXP-0027/mutations call-costs EXP-0028/cases
    EXP-0029/cases`) still match.
- **The fifth harness review** (`EXP-0037/review.md`, "Fifth review" and its response):
  - A fresh Reviewer checked session 59's R4 fix and the changes above. Its brief,
    `EXP-0037/review5_brief.md`, was hashed at 22:30:51Z before the launch. It reported at about
    22:44Z (828 s, 49 tool uses, 190,682 tokens) and ran nothing on the live tree.
  - **Findings:** 9 (F1 to F9): 3 medium, 5 low and 1 very low. Its verdicts: the freeze is right;
    W3 is fixed; W1 and W2 are only partly fixed. It also found a record disagreement this
    session had missed (F4). EXP-0027's line 112 says the order and depth edits are refused by
    the packet hash, but today's capture refuses them by the closure checks.
  - **Fixed, each with a test and a mutant:**
    - F1: the call-cost rows' names and order, each Cycle 1 row's calls and dollars, the Cycle
      1 token sums (`reports/CYCLE_01.md` lines 143 and 144), every row's errors, the smoke row
      and the header;
    - F2: the planted section's length, against EXP-0027's table;
    - F3: a dangling link in a sandbox copy no longer stops the run, and a new link to a folder,
      or a new empty folder, is seen;
    - F5: a probe that only EXP-0024 line 1275 catches;
    - F8: the reject section's header check.
  - **Recorded, not changed:** F4 (in the case's note), F6, F7 and F9.
  - Before they were copied in, the fixes passed 71 tests in a temporary copy of the tree, and
    each of the 8 new mutants was caught there by its own test. On the live tree, 104 harness and
    registry tests ran OK at 22:51:05Z.
  - The mutation check now holds 64 mutants.
- **The mutation check on the final harness code** (ADR-0006 §7's one run),
  `python3 -m research.experiments.exp_0037_mutations`, 22:51:11Z to 23:13:44Z:
  - the control passed its 66 tests first;
  - then it printed `64 mutations, 64 caught, 0 survived, 0 invalid`, exit 0;
  - its output is committed as `research/experiments/EXP-0037/mutations_s60.txt` (sha256
    `fbdd3234a5d3…`).
  - A first run, started at 22:34:54Z, was stopped after 4 mutants, because the review's fixes then
    changed the tests.
- **Earlier checks:** `python3 -m gates check`, 22:31:03Z to 22:34:43Z, passed all 5 gates
  (unit_tests 1,350 tests OK, skipped=1). That was before the fifth review's fixes.
  `python3 -m research.experiments.final_report_numbers` printed `11 claims checked ...
  consistent`.
- **Final checks, on the final tree** (this session's files uncommitted until the runner commits
  them), 22:55:38Z to 23:00:43Z, while the mutation run went on beside them:
  - `python3 -m research.reproduce`, to 22:56:54Z, exit 0. It printed 41 cases: 33 match, 6
    needs local transcripts and 2 not reproducible. There were 279 run-time inputs.
    - Uncommitted inputs were 2: `research/reproduce/__init__.py` and
      `research/experiments/EXP-0037/review.md`. The second is now an input of
      EXP-0027/mutations, since a fact cites it. Both clear when the runner commits.
  - `python3 -m gates check`, exit 0. All 5 gates passed, with `unit_tests` at 1,352 tests OK
    (skipped=1) and `benchmark_non_regression` at F1 0.9388, equal to the champion.
  - The registry checks were all ok: `research.frozen check` (194 entries), `research.pool check`
    (8 candidates) and `research.review check --git` (9 records).
  - `python3 -m research.install_check --worktree`: 10 of 10 commands match, on 788 files.
  - `python3 -m research.experiments.exp_0044 pins` printed `"problems": []` and
    `"registration": []`.
  - After these checks only records changed, among them `EXP-0037/review.md` (appended to) and
    the final report's harness paragraph. The tests that read them, `tests.test_reproduce`,
    `test_frozen_registry`, `test_final_report_numbers` and `test_exp_0037_mutations`, ran 102
    tests OK at 23:14:58Z.
- **The final report** (`reports/FINAL_RESEARCH_REPORT.md`, the harness paragraph) no longer lists
  R4, these links and the freeze as open. It now gives the fifth review and the 64-mutant run.
- **Values 0.3 (§5) was not started.** It must answer REV-0006's 10 findings (F1 high; F2, F3, F9
  and F10 medium), and be frozen, reviewed and batch-tested before 01:27:46Z. That did not fit in
  this session.
- **Cost.**
  - No model call was made.
  - One subagent, the fifth Reviewer, reported 190,682 tokens; the ledger misses them.
  - The session never ended its turn before its final reply, so its ledger row should be whole.
- **Searches.** Every content search skipped `research/benchmarks/cross_context_v3/`. Grep ran with
  no glob, on named files, or with the negated glob `!**/cross_context_v3/**`. Glob and `ls`
  listed file names only.
  - The session opened no v3 task, no author reply, not `exp_0044_briefs.py` and no author
    brief.
  - The fifth Reviewer's brief forbade the same paths, and it reports that it opened nothing
    under `cross_context_v3`.

## Runner session 61 (implementation, from 23:19:33Z)

- **Start.** Session 60's commit `b648663` was on top, at the remote-tracking ref, and the tree was
  clean. **Owner input: none.** Line 3 of ADR-0004, ADR-0005 and ADR-0006 still says proposed;
  no approval file exists.
- **The start check:** `python3 -m research.reproduce --require-committed`, 23:19:50Z to
  23:21:03Z, exit 0. It printed 41 cases: 33 match, 6 needs local transcripts and 2 not
  reproducible. There were 279 run-time inputs and 0 uncommitted inputs.
- **The fidelity properties (ADR-0006 §5, step 2): EXP-0046**
  (`research/experiments/EXP-0046-fidelity-properties.md`). No model calls.
  - **Before the first run:** each rendering's kept fields were listed in
    `research/experiments/EXP-0046/kept_fields.json` and hashed at 23:26:11Z (sha256
    `22360a316320…`). The module refuses any other listing.
  - **The instrument:** `research/experiments/exp_0046_fidelity.py`. P1 checks that every kept value
    appears. P2 runs a strict reader (rules R1 to R7) and checks that no line reads as a heading
    or field line the packet does not have there, and that labels read as the right concept.
  - **The packets:** 810 seeded 0.2 packets, each with one of 27 ingredients (30 each, `plain`
    among them) taken from REV-0003's and REV-0006's inputs, plus REV-0006's 23 inputs. All 810
    were built and loaded.
  - **Development:** the module changed three times after its first run (23:30:22Z). First, the
    generator put one ingredient in each packet. Then one reader rule (R7) was made stricter.
    Last, v4 answered the instrument review. Each version is recorded with its hash and numbers.
    The listing never changed.
  - **The instrument review:** a fresh Reviewer read v3. Its brief, `EXP-0046/review_brief.md`,
    was hashed at 23:38:38Z, and the Reviewer reported at about 23:50:46Z (721 s, 45 tool uses,
    155,997 tokens). It found **no false failure for values 0.2**, and the record's numbers were
    right for v3. It reported 8 findings: F1 and F2 medium, F3 to F8 low.
    - **F1:** in markdown and values 0.1, `- attributes:` was read as a non-object line.
      Neither rendering writes one, so these were false failures.
    - **F2:** 19 packets lacked their ingredient, through budget cuts and the `message` rename.
    - **F3:** P1 accepted a value found inside a longer word.
    - **F4:** a literal `\#` in a value gave a false P1 failure.
    - **F5:** a cause in the record was misstated.
    - **F6:** some tests would pass with a broken instrument.
    - **F7:** the reader was too lenient on some line starts.
    - **F8:** a printed union was wrong.
    - **Fixed in v4** (sha256 `8eb8e2b4dd81…`): every finding but F5, which was fixed in the
      record. Six of the seven have a test of their own; F8's fix is covered only by the test that
      recomputes `results.json`. (Corrected by
      session 64, from "each with a test", against EXP-0046's response table and
      `tests/test_exp_0046_fidelity.py`.) Part of F3 remains a stated limit: labels that another
      line also shows.
  - **Results (v4, 23:51:18Z; `EXP-0046/results.json` sha256 `46c327faf9e7…`):**
    - **Values 0.2:** P1 holds on all 810 packets. P2 holds on all 30 plain packets, and on every
      ingredient its docstring claims to handle. Its 331 P2 failures all fall in REV-0006's ten
      classes or in its stated known limit (a later line starting `- `). On REV-0006's own 23
      inputs, 21 fail.
    - **The markdown control:** 30 faults (a non-object attributes value) and 410 P2 failures out of
      780 packets. It labels every heading, so F7, F8 and F10 do not arise; F3 does, 30 of 30. Its
      line-separator rows depend on R1: with CommonMark line breaks, separator_line and
      separator_json fall to 0 of 30 each, while values 0.2's stay at 28 and 30 (`sens_commonmark.py`).
    - **Values 0.1:** P2 fails on 19 of 30 plain packets, each a label that no heading shows
      (REV-0003 F4).
    - **Compact:** P1 holds on 780 packets, with 30 faults; its P2 was not checked.
    - P1 never failed.
  - **Tests:** `tests/test_exp_0046_fidelity.py` has 22 tests. One recomputes the results file
    (about 4 s).
- **Values 0.3 was not built.** It could not be built, frozen, reviewed and batch-tested before
  01:27:46Z (EXP-0046 §6). These properties are ready as its pool test.
- **Final checks, on the final tree** (this session's files uncommitted until the runner commits
  them), 23:54:03Z to 23:59:06Z:
  - `python3 -m research.reproduce`, to 23:55:16Z, exit 0. It printed 41 cases: 33 match, 6 needs
    local transcripts and 2 not reproducible. There were 279 run-time inputs and 0 uncommitted
    inputs; no harness case reads this session's files.
  - `python3 -m gates check`, exit 0. All 5 gates passed, with `unit_tests` at 1,374 tests OK
    (skipped=1) and `benchmark_non_regression` at F1 0.9388, equal to the champion.
  - The registry checks were all ok: `research.frozen check` (194 entries), `research.pool check`
    (8 candidates) and `research.review check --git` (9 records).
  - `python3 -m research.install_check --worktree`: 10 of 10 commands match, on 797 files.
  - `python3 -m research.experiments.exp_0044 pins` printed `"problems": []` and
    `"registration": []`.
  - `python3 -m research.experiments.exp_0046_fidelity --check research/experiments/EXP-0046/results.json`
    printed `results match`.
  - `python3 -m research.experiments.final_report_numbers` (23:41:34Z) printed `11 claims checked
    ... consistent`.
  - No harness file and no `tests/test_reproduce.py` changed, so the mutation check was not rerun.
- **Cost.**
  - No model call was made.
  - One subagent, the instrument Reviewer, reported 155,997 tokens; the ledger misses them.
  - The session never ended its turn before its final reply, so its ledger row should be whole.
- **Searches.** Every content search skipped `research/benchmarks/cross_context_v3/`. Grep ran with
  no glob, on named files, or with the negated glob `!**/cross_context_v3/**`. Glob and `ls`
  listed file names only.
  - The session opened no v3 task, no author reply, not `exp_0044_briefs.py` and no author
    brief.
  - The Reviewer's brief forbade the same paths, and it reports opening none of them.
- **The wrong-value review (ADR-0006 §5, step 1): EXP-0047**
  (`research/experiments/EXP-0047-wrong-value-review.md`). No model calls. It ran early, in
  implementation, because the next session's critical path from 01:27:46Z is EXP-0044's held-out
  chain. Its §3 gives the reason. (Note by session 64: session 62 ended before 01:27:46Z, as
  planned, and session 63 ran the chain.)
  - **The worksheet:** `research/experiments/exp_0047_wrong_values.py` (6 tests) lists EXP-0034
    arm 3S's wrong values. There are 16 per receiver, over 7 tasks, as EXP-0034 states. The classes
    were fixed before any item was read.
    - The check verdicts alone show that in all 32 items every required check of the referent
      passes, and a superseded or distractor check fails.
  - **Two blind readers:** brief `EXP-0047/reader_brief.md` (sha256 `ec70e25e87d2…`, hashed at
    00:04:54Z), launched at about 00:05Z, reported in 197 s and 232 s (106,897 and 111,990 tokens).
    Both classed **all 32 as `checker_miss`, with the forbidden value in the packet in each**: 32 of
    32 agreement on the class and on `in_packet`.
    - Each artifact uses the right value. It mentions the old or rejected value under the packet's
      own "previous" or "rejected" framing, and checker v1's forbidden pattern matches the mention.
    - Both flagged haiku H16 r0 r1 as the hardest item, and both kept it a checker miss.
  - **What it changes:** EXP-0034's "16 of 120 wrong values" are mentions beside the right value,
    not uses. Its registered results stand, and its "forbidden kept out" counts understate arm 3S.
- **Final checks, rerun after EXP-0047's code and tests**, 00:05:44Z to 00:10:51Z:
  - `python3 -m research.reproduce`, exit 0: 41 cases (33 match) and 0 uncommitted inputs.
  - `python3 -m gates check`, exit 0: all 5 gates, `unit_tests` 1,380 OK (skipped=1), F1
    0.9388.
  - Frozen 194, pool 8 and review 9 are all ok.
  - `install_check --worktree`: 10 of 10 on 801 files.
  - The `exp_0044 pins` are clean, and `exp_0046 --check` printed `results match`.
  - After it, only records and data copies were added: the EXP-0047 record's results, the
    readers' class files, and `agreement.py` with its output.
- **Cost, updated:** the three subagents reported 155,997, 106,897 and 111,990 tokens; the ledger
  misses them.
- **The final report's fact-check (ADR-0006 §8, its Cycles 1 to 3 part), run early.**
  - A fresh fact-checker worked from `orchestrator/state/s61/fc_brief.md` (git-ignored; sha256
    `1967c28cb177…`). The brief is session 56's, adapted, and it forbids opening session 56's
    working files. The checker was launched at about 00:13:45Z and reported at about 00:21Z
    (426 s, 67 tool uses, 140,269 tokens). It checked every section except Costs.
  - **Findings: 6 (K1 to K6).** Each was verified against its source and applied at 00:21Z, through
    a git-ignored copy that was copied back after the report:
    - **K1:** the 62 packets are the ones EXP-0040 measured; EXP-0042's own packets are checked
      against EXP-0040's hashes.
    - **K2:** the status paragraph's list of new evidence now names session 55's start check and
      sessions 59 and 60's harness results, and it says that session 60 updated the harness
      paragraph.
    - **K3:** session 60 worked on W1 to W3 and W11. The fifth Reviewer judged W3 and W11's last
      probe fixed, but W1 and W2 only partly, and two of F1's probes still pass.
    - **K4:** linker v2 is built, frozen and batch-passed (REV-0009).
    - **K5:** 16 of EXP-0003 to EXP-0021 have per-call rows; EXP-0006, EXP-0012 and EXP-0014
      have none.
    - **K6:** REV-0007's batch covered U+2028 only.
  - **Kept as files:** the findings, `orchestrator/state/s61_fc_findings.md` (sha256
    `85c4c2692129…`), and the report after the fixes (sha256 `a602692b5ace…`).
  - `python3 -m research.experiments.final_report_numbers` printed `consistent`, and
    `tests.test_final_report_numbers` ran 18 tests OK.
- **The last checks, on the final tree**, 00:21:44Z to 00:26:45Z, all passed:
  - `python3 -m research.reproduce`, exit 0: 41 cases, 33 match, 0 uncommitted inputs.
  - `python3 -m gates check`, exit 0: `unit_tests` 1,380 OK (skipped=1), F1 0.9388.
  - `research.frozen check`: 194 entries.
  - `final_report_numbers`: consistent.
  - After them, only this section was added.
- **Cost, final:**
  - No model call was made.
  - Four subagents reported 155,997, 106,897, 111,990 and 140,269 tokens, 515,153 in all; the
    ledger misses them.
  - The session never ended its turn before its final reply, so its ledger row should be whole.

## Runner session 62 (implementation, from about 00:31:30Z)

- **Start.** Session 61's commit `2c925c4` was on top, at the remote-tracking ref, and the tree was
  clean. **Owner input: none.** Line 3 of ADR-0004, ADR-0005 and ADR-0006 still says proposed;
  no approval file exists.
- **The start check:** `python3 -m research.reproduce --require-committed`, 00:33:51Z to
  00:35:04Z, exit 0. It printed 41 cases: 33 match, 6 needs local transcripts and 2 not
  reproducible. There were 279 run-time inputs and 0 uncommitted inputs.
- **EXP-0044's driver, checked without a model call:** `python3 -m research.experiments.exp_0044
  pins` at 00:37:35Z printed `"problems": []`, `"registration": []` and the registered driver
  sha256 (`90cfb5ab014e…`). So the held-out commands pass the registration gate.
  `EXP-0044/runs/` held only the dev run's files.
- **The held-out chain's time, from measured runs.** Session 61 planned 45 to 60 minutes, which
  assumed one call at a time. The driver runs up to 8 calls at once (`exp_0024_runs.MAX_PARALLEL`,
  used by `exp_0034.run_material` and `run_chunk`), and the measured runs agree:
  - EXP-0034: 12 held-out senders and writers from 09:44:04Z to 09:46:54Z; 24 gold calls in
    78 s; 288 held-out receivers from 10:18:52Z to 10:28:21Z.
  - EXP-0044's dev run: 2 senders in 52 s, 2 writers in 17 s, 28 receivers in 57 s.

  So the calls before the gold worksheet should take about 5 minutes, and the 224 receivers about
  8 to 10.
- **Decision: session 63 runs the chain.** This session's limit, about 02:01Z, left too little
  room after 01:27:46Z for the worksheet, the verdicts, the receivers and the records, with 10
  minutes to spare. So it followed session 61's plan: it ends at about 01:20Z, and the runner
  starts session 63 at once.
  - The two commands are written out in both handoff forms and in
    `orchestrator/state/s62/part1_command.txt` and `part2_command.txt` (git-ignored).
  - The same command shape ran unattended at 00:40:35Z, with only the `pins` command in it: the
    wait script, the appended log and the exit markers.
- **Nothing was built.** No model call was made, and no subagent was used. (Note by session 64:
  no code was built; the section below records two rehearsed release checks and two drafts in the
  final report.)
- **Searches.** Every content search skipped `research/benchmarks/cross_context_v3/`. Grep ran on
  named files, on folders without it, or with the negated glob `!**/cross_context_v3/**`.
  - The session opened no v3 task, no author reply, not `exp_0044_briefs.py` and no author brief.
  - It opened no held-out run file; none exists yet.
- **Final checks, on the final tree** (this session's section uncommitted until the runner commits
  it), 00:43:07Z to 00:48:09Z, all passed:
  - `python3 -m research.reproduce`, to 00:44:20Z, exit 0: 41 cases, 33 match, 279 run-time
    inputs, 0 uncommitted inputs.
  - `python3 -m gates check`, to 00:48:08Z, exit 0: all 5 gates, `unit_tests` 1,380 OK
    (skipped=1), F1 0.9388, equal to the champion.
  - `research.frozen check` (194 entries), `research.pool check` (8 candidates) and
    `research.review check --git` (9 records): ok.
  - `final_report_numbers`: 11 claims, consistent. `handoff_fresh`: both forms fresh.
- **Two of the release checks, rehearsed early** (ADR-0006 §2 and §6). HEAD `2c925c4` is not the
  release candidate; the real checks run at the freeze. Both ran in temporary folders, so the
  tree was untouched. Neither had run in Cycle 4, and a failure found now could still be fixed
  before 03:30:10Z. (Corrected by session 64: the drill had not run in Cycle 4, but the
  installation check had, on a HEAD export in session 56, exit 1 for the git-history test, and on
  the working tree in session 55.)
  - **The recovery drill** (EXP-0038 version 3),
    `python3 -m research.experiments.exp_0038_recovery_drill --json orchestrator/state/s62/drill.json`,
    00:49:12Z to 00:49:38Z, exit 0.
    - All 5 kill points (session, gates, push, checkpoint_tag, candidate) were killed and
      resumed. Each ends on the dev branch with 8 agent calls and all 8 work files on the remote
      dev branch.
    - The known runner defects show as EXP-0038 pins them:
      - at the gates and candidate points, session number 2 appears twice in the ledger (R1);
      - the session, gates and candidate points end with 7 state sessions for 8 agent calls;
      - at the push point, Cycle 1's report reads `Sessions: 4 (3 committed after passing
        gates)` (E7).
  - **The installation check on the release form,** `python3 -m research.install_check --suite`
    (source `git archive HEAD`), 00:49:38Z to 00:53:29Z, exit 0.
    - 10 of 10 commands match.
    - The suite in the export ran 1,380 tests, `OK (skipped=3)`, each skip named: the
      JavaScript mirror (no engine), and two tests that need git history
      (`test_committed_pool_holds`, `test_every_listed_file_is_git_ignored`).
    - The check states what it did not check: the no_secrets and file_size gates (an export has
      no `.git`), the extension, and the runner drill of guide section 6.
- **The final report's Cycle 4 section, drafted early** (ADR-0006 §8 puts it in self_improvement,
  whose 100 minutes also hold the release checks, the EXP-0031 rerun and the comparison table).
  - `reports/FINAL_RESEARCH_REPORT.md`'s placeholder now holds a draft of the results already
    settled: linker v2's development numbers, review and batch; EXP-0046; EXP-0047; values 0.3
    not built; the two rehearsals above; and the version.
  - Each figure was taken from this report's session sections (57, 58, 59 and 61, and this one).
    The draft says it is not yet fact-checked, and lists what self_improvement still adds.
  - The status paragraph says so in one sentence. The Costs section, the only part that
    `final_report_numbers` reads, is unchanged.
- **The last checks, on the final tree**, 00:56:59Z to 01:02:00Z, all passed:
  - `python3 -m research.reproduce`, to 00:58:11Z, exit 0: 41 cases, 33 match, 0 uncommitted
    inputs;
  - `python3 -m gates check`, exit 0: `unit_tests` 1,380 OK (skipped=1), F1 0.9388;
  - `research.frozen check` (194 entries), `final_report_numbers` (consistent) and
    `handoff_fresh` (both forms fresh).

  After them, only this bullet, two wording fixes in the final report's Cycle 4 draft (values
  0.3's reason, the pool steps), the draft comparison table below and the two handoff forms
  changed.
- **A draft of ADR-0006 §4's comparison table**, in the same Cycle 4 section, from committed
  results only.
  - It has rows for EXP-0024 Q1 and Q2, EXP-0034 Q1, Q5 and Q6, EXP-0042 Q7 and Q8, and the
    handoff comparisons EXP-0022, EXP-0031 and EXP-0043. Each row gives the arms, the numbers, the
    registered verdict and the harness case, or "unverified" / "not reproducible".
  - Its numbers are copied from the report's fact-checked Cycles 1 to 3 part. Q5's pairing was
    checked against EXP-0034's table of registered questions.
  - The EXP-0044 and Cycle 4 rerun rows, and the harness rerun on the release candidate (§4,
    step 1), are left for self_improvement. (Note by session 64: session 63 added the EXP-0044
    row, and session 64's release checks reran every harness case on the release candidate; the
    Cycle 4 rerun row waits for EXP-0048.)
- **Cost.** No model call was made and no subagent was used. The session never ended its turn
  before its final reply, so its ledger row should be whole.
- **The checks after the table**, on the final tree, 01:05:48Z to 01:10:48Z, all passed:
  - `python3 -m research.reproduce`, to 01:07:00Z, exit 0: 41 cases, 33 match, 0 uncommitted
    inputs;
  - `python3 -m gates check`, exit 0: `unit_tests` 1,380 OK (skipped=1), F1 0.9388;
  - `research.frozen check` (194 entries), `final_report_numbers` (consistent) and
    `handoff_fresh`.

  After them, only this bullet and the two handoff forms changed.

## Runner session 63 (implementation into testing_verification, from about 01:22Z)

- **Start.** The first `date -u` read 01:23:07Z. Session 62's commit `572e1bf` was on top, at the
  remote-tracking ref, and the tree was clean.
- **Owner input: none.** Line 3 of ADR-0004, ADR-0005 and ADR-0006 still says proposed, and no
  approval file exists.
- **The start check was not rerun** (session 62's handoff). `research.reproduce` cannot run beside
  the chain, which writes untracked files under `EXP-0044/runs/`. Session 62 had run it on the
  same commit's tree, and its driver pins were clean.
- **EXP-0044's held-out chain, run whole** (ADR-0006 §3 and §11; the record
  `research/experiments/EXP-0044-cross-context-v3-preregistration.md`, its last four sections). It
  used session 62's two commands unchanged, both in the background, logged to
  `EXP-0044/runs/heldout_log.txt`.
  - **Part 1** was launched at about 01:23Z, slept until 01:27:46Z, and ran to 01:30:38Z. Every
    step exited 0.
    - **Validity:** none of the 8 tasks fails. 62 required checks, 11 of them derived; arm 3
      carries 51.
    - **Senders:** all 8 accepted on the first call.
    - **Writers:** all 8 accepted, H35's on its second call. No task took more than 2 calls, so
      pipeline review V6 did not bind.
    - **Gold:** 16 calls, 0 errors. All 62 required checks confirmed; 0 suspect, 0 pending.
    - Before the worksheet, only the log's counts were read, and a scratch script summed
      `validity_heldout.json`, `material_heldout.json` and `spend.json`. The 20 run files were
      hashed at 01:30:54Z.
  - **The gold check's verdict, the first held-out reading, at 01:30:57Z.** The worksheet printed
    `[]`. No check was kept or dropped, and no `gold_verdicts.json` was needed. **Amendments
    closed then.** The reader saw no per-check carried list (P17).
  - **Part 2**, from 01:32:29Z: 224 receiver rows by 01:41:17Z, then the registered analysis by
    01:41:22Z, both exit 0.
    - There were 231 calls, including 7 retries.
    - **5 haiku rows on H38 failed both calls with `is_error`.** Each one's stored reply, its last
      attempt's, is the API's usage-policy refusal ("Haiku 5.5 can't help with this", details
      `[bio]`). H38 is germination testing at a seed bank, a benign task.
    - By EXP-0034's frozen rule, those 5 rows are left out of success and tokens, and counted.
      Nothing was rerun. Sonnet had no refusal.
  - **Spend:** USD 6.51724 of the USD 10 cap, as the driver printed it (`spend.json`: 6.517241).
    The held-out run cost USD 5.702681 for 264 calls: senders 1.299548, writers 0.699515, gold
    1.028826 and receivers 2.674792. The dev run cost 0.814559.
- **The registered verdicts** (`EXP-0044/analysis_heldout.json`). Every question was decided, each
  on at least `MIN_TASKS` = 7 tasks. Haiku's comparisons with arms 2 and 3S have 7, because of
  H38's refusals.
  - **Q9, linker v2 (decides): not better.** Arm 3S2's success was 0.597 against arm 3S's 0.287
    (+0.310; bootstrap 95% 0.145 to 0.491), with no task worse. But it fails two conditions:
    - condition 3: its packets are 1.534 times arm 3S's rendered characters (39,028 against
      25,435), above the 1.25 bound fixed before linker v2's first measurement;
    - condition 4: its packets match 26 forbidden checks' patterns, against 14, as P18 expected.
  - **Q9L (reported): not better.** 0.694 against 0.645, but H38 is 0.25 below; the size ratio is
    1.014.
  - **Q1r (decides): no, on tokens only.** Arm 3 matched arm 2 at 1.000 against 1.000 on 7 tasks,
    at 0.571 of its input tokens (the limit is 0.5). So EXP-0034's Q1 outcome replicates.
  - **Q1s (sonnet, reported): no, on tokens only:** 0.976 against 1.000, tokens 0.563.
  - **Q5r and Q5v2 (decide): no.** Arm 3S's 0.287 and arm 3S2's 0.597 are both far below arm 2's
    1.000, and both fail the token condition at M = 10.
  - **Q6r and Q6v2 (decide): not matched.** Arm 5's 0.992 is far above both. Arm 5 has the higher
    success.
  - **Reported:** haiku passed every carried value in arms 3, 3S2, 3L and 3L2, and 27 of 28 in arm
    3S. So the loss is in what the packet carries, as in EXP-0034. Linker v2 carries
    35 of 62 values, against v1's 19.
  - **So linker v1 stays the release's linker** (ADR-0006 §2). Linker v2 stays a candidate, with a
    measured gain and two failed conditions.
- **The run's files, frozen and reproducible.** Both changes are made before the 03:30:10Z code
  freeze.
  - **A new harness case**, `EXP-0044/heldout`, is in `research/reproduce/__init__.py`. Like
    `EXP-0034/heldout`, it reruns the frozen analysis on the committed rows. It printed `match`
    (5.5 s), and a direct rerun of the analysis was byte-identical.
  - **No dev case:** `dev_summary.json` holds the spend file's total, which the held-out run
    changed.
  - **45 files were added to `research/frozen.json`** (now 239 entries; `tests/test_frozen_registry.py`
    updated): the held-out and dev run files, the counts files, the spend file and both summaries.
    Their sha256 are in the EXP-0044 record. `research.frozen check` printed `ok: 239 entries, 0
    problems`.
  - **The mutation check was not rerun.** The harness gained one `CASES` entry and one `REC` key,
    and no function changed. All 49 harness mutants still match their target text exactly once,
    and the 15 test mutants target unchanged files. Session 60's run (64 of 64 caught) covers this
    harness logic.
  - `tests.test_frozen_registry`, `test_reproduce` and the three EXP-0044 test modules ran 157
    tests, OK (01:47:47Z).
- **Searches.** Until the gold verdicts at 01:30:57Z, every content search skipped
  `research/benchmarks/cross_context_v3/`. The session read no v3 task, no author reply, not
  `exp_0044_briefs.py` and no author brief. After the verdicts it opened only run files.
- **Cost.** Its model calls are EXP-0044's, above. One subagent: the fact-checker below (180,067
  tokens, which the ledger misses). The session never ended its turn before its final reply, so
  its ledger row should be whole.
- **A fresh fact-check of this session's EXP-0044 text** (ADR-0006 §8).
  - **What it checked:** the record's status bullet and its last four sections, this section, and
    the final report's EXP-0044 paragraph, table row and Cycle 4 opening.
  - **How it ran.** It was a read-only general-purpose subagent working from
    `orchestrator/state/s63/fc_brief.md` (sha256 `48c49615a27f…`, hashed at 01:56:48Z). It was
    told to make no model calls and start no subagents. It was launched at about 01:57Z and
    reported at about 02:05Z (524 s, 80 tool uses).
  - **It found 5 problems, 2 medium and 3 low.** It found no wrong verdict, rate, condition,
    interval, size ratio, carried value or table cell. It recomputed all 45 stated sha256, and
    each matches.
    - **F1 and F2 (medium):** a row keeps only its last attempt's reply. So the usage-policy text
      is stored for the 5 error rows only, and the cause of the other 7 failed attempts is not
      recorded. "Refused twice" and "12 refused" overstated this.
    - **F3:** `spend.json`'s total is 6.517241, while the driver printed 6.51724; the per-chunk
      dollars also round.
    - **F4:** this section left out the scratch script that summed the counts files.
    - **F5:** no concept count exists for H31's 3L packet.
  - **All 5 were fixed** in the record and this section. The findings file is
    `orchestrator/state/s63_fc_findings.md` (git-ignored).
- **Final checks, on the final tree** (this session's files uncommitted until the runner commits
  them), 01:50:28Z to 01:55:32Z, all passed:
  - `python3 -m research.reproduce`, to 01:51:41Z, exit 0. It printed 42 cases: 34 match, 6
    needs local transcripts and 2 not reproducible. There were 318 run-time inputs, opened by 34
    runs.
    - Uncommitted inputs were 35: the EXP-0044 record and the new EXP-0044 files that
      `EXP-0044/heldout` reads. Each is untracked or modified and not ignored, so each clears when
      the runner commits.
  - `python3 -m gates check`, to 01:55:31Z, exit 0. All 5 gates passed: `unit_tests` 1,380 tests
    OK (skipped=1), and F1 0.9388, equal to the champion.
  - `research.frozen check` printed `ok: 239 entries`, `research.pool check` 8 candidates and
    `research.review check --git` 9 records, each with 0 problems.
  - `final_report_numbers`: 11 claims, consistent.
- **The same checks after the fact-check fixes**, on the final tree, 02:07:53Z to 02:12:54Z, all
  passed:
  - `research.reproduce`, to 02:09:05Z, exit 0: 42 cases, 34 match, and the same 35 uncommitted
    inputs;
  - `gates check`, exit 0: `unit_tests` 1,380 OK (skipped=1), F1 0.9388;
  - the frozen (239), pool (8) and review (9) checks, and `final_report_numbers` (consistent).

  Before them, `RELEASE_NOTES.md` was updated with EXP-0044's linker v2 result and two known
  limits. After them, only this bullet, the next one, the Cost bullet's last sentence and the two
  handoff forms changed.
- **For session 64.** `orchestrator/state/s63/release_command.txt` (git-ignored) holds ADR-0006
  §2's release checks as one background command. It sleeps until 03:30:10Z, then logs `git
  rev-parse HEAD` and runs each check with an exit marker. Its shape was dry-run unattended at
  02:08:35Z, with only the frozen check.
- **The call-cost audit.** `python3 -m research.experiments.call_costs` (02:14:40Z) reports
  EXP-0044 as 289 calls, 5 errors and USD 6.52, and its audit is clean. It counts one call per
  row, so the 7 receiver retries are inside their rows; 296 calls were made. This note was then
  added to the EXP-0044 record.
- **The last checks**, 02:15:12Z to 02:16:59Z, all passed:
  - `research.reproduce` exit 0: 42 cases, 34 match;
  - `research.frozen check`: 239 entries;
  - `final_report_numbers`: consistent;
  - `tests.test_frozen_registry` and the three EXP-0044 test modules: 91 tests, OK.

  After them, only this bullet, two sentences of the final report's Cycle 4 section and the two
  handoff forms changed. The two sentences say what the fact-check covered: no problem in
  EXP-0044's paragraph and row, and the rest of the section still unchecked.
  After that edit, `final_report_numbers` printed consistent again, and
  `tests.test_final_report_numbers` ran 18 tests, OK (by 02:18:29Z).

## Runner session 64 (testing_verification into self_improvement, from about 02:29Z)

- **Start.** The first `date -u` read 02:29:18Z. Session 63's commit `d550233` was on top, at the
  remote-tracking ref, and the tree was clean. The runner's last events: session 63 passed the
  gates and its push was verified at about 02:29:04Z.
- **Owner input: none.** Line 3 of ADR-0004, ADR-0005 and ADR-0006 still says proposed, and no
  approval file exists.
- **The start check** (02:31:32Z to 02:32:45Z). `python3 -m research.reproduce --require-committed`
  exited 0: 42 cases, 34 match, 6 needs local transcripts, 2 not reproducible; 318 tree files
  opened by 34 runs; uncommitted inputs 0.
- **Handoff check.** Session 63's prose note (mode nl) matched the tree, the commits and the run's
  times. Its start estimate held: this session started at about 02:29Z (planned about 02:30Z).
  One instruction was defective: it said to launch the release command early with
  `timeout: 1800000`. A background command's timeout runs from its launch, so a 30-minute limit
  set at about 02:30Z would have stopped the chain at about 03:00Z, while it still slept, before
  the 03:30:10Z freeze. This session set 5,400,000 (90 minutes). It also added an exit marker to
  each of the frozen, pool and review checks, and a final `git rev-parse HEAD` and
  `git status --short`, so every check's exit status and the tree's state after the checks are
  logged. The command as launched is in `orchestrator/state/s64/release_command.txt`
  (git-ignored).
- **Session 63's handoff pair, copied first** (ADR-0006 §9 and §10). Before writing anything of
  its own, this session copied `orchestrator/state/handoff.json` and `handoff.md` to
  `orchestrator/state/s64/handoffs/` (the `date -u` after the copy printed 02:31:27Z). sha256
  `af36cab7a0c6…` (json) and `3684a7efe269…` (md), equal before and after the copy.
- **No tracked file changed before the release checks.** Until they ended, this session wrote only
  under `orchestrator/state/`, which git ignores.
- **A fresh fact-check of the rest of the final report's Cycle 4 section** (ADR-0006 §8 and §11).
  - **What it checked:** everything in "## Cycle 4" at `d550233` except the three parts session
    63's checker covered (the opening, EXP-0044's table row and its paragraph). That is the
    comparison table's paragraph and its other rows, linker v2, the fidelity properties, the
    wrong-value review, values 0.3, installation and recovery, and the release's version.
  - **How it ran.** A read-only general-purpose subagent worked from
    `orchestrator/state/s64/fc_brief.md` (git-ignored). It was told to make no model calls, start
    no subagents and run no tests, gates or harness. It ran from 02:32:48Z to 02:42:14Z (592 s,
    78 tool uses, 176,766 tokens).
  - **It found 8 problems, 1 medium and 7 low,** and no wrong number, verdict or harness-case
    status. Each was checked against its source in this session before it was applied.
    - **F4 (medium):** "Seven were fixed in its v4, each with a test" (EXP-0046's review). F8's
      fix has no test of its own: only the test that recomputes `results.json` covers it.
      `reports/CYCLE_04.md` (session 61) made the same claim; it is corrected there with a
      marked note.
    - **F1:** the EXP-0042 row named the author-packet control for all four questions; Q8 and
      Q8s compare with arm 3S, the sender-built packet.
    - **F2:** the EXP-0043 row's 9 delivered pairs set a sender's packet against its neighbour's
      prose, not the same sender's.
    - **F3:** the EXP-0044 row's numbers are from EXP-0044's record, not the Cycles 1 to 3 part.
    - **F5:** "No new failure class was found" left out the record's caveat: the ingredients
      were REV-0003's and REV-0006's own inputs.
    - **F6:** markdown's 30 faults are among 810 packets; its 410 P2 failures among the 780 it
      renders.
    - **F7:** EXP-0047's borderline item, haiku H16 r0 r1, gives the old value a role before the
      change date.
    - **F8:** the drill rehearsal also showed R2 and E6 at the checkpoint_tag point
      (`orchestrator/state/s62/drill.json`, read again in this session).
  - **All 8 were fixed** in the final report, after the release checks. The findings file is
    `orchestrator/state/s64_fc_findings.md` (git-ignored).
- **The release checks on `d550233`, the release candidate** (ADR-0006 §2). The background command
  woke at 03:30:10Z and logged to `orchestrator/state/s64/release_log.txt` (git-ignored). HEAD was
  `d5502334d0e4c61acd128228e1b58a7f1655948a` at 03:30:10Z and again at the end, and
  `git status --short` printed nothing either time. Every check passed:
  - `python3 -m research.reproduce --require-committed`, 03:30:10Z to 03:31:22Z, exit 0: 42 cases,
    34 match, 6 needs local transcripts and 2 not reproducible (EXP-0031/results and
    EXP-0043/results); 318 run-time inputs, opened by 34 runs; uncommitted inputs 0. This reran
    every harness case on the release candidate (ADR-0006 §4, step 1).
  - `python3 -m gates check`, 03:31:22Z to 03:35:10Z, exit 0. All 5 gates passed:
    `evaluator_integrity` (protected files match the pin), `no_secrets`, `file_size`, `unit_tests`
    (1,380 tests in 227.6 s, OK, skipped=1) and `benchmark_non_regression` (F1 0.9388 against the
    champion's 0.9388; precision 0.9583, recall 0.92).
  - `research.frozen check` (`ok: 239 entries, 0 problems`), `research.pool check` (`ok: 8
    candidates, 0 problems`) and `research.review check --git` (`ok: 9 records, 0 problems`), each
    exit 0, by 03:35:11Z.
  - `python3 -m research.install_check --suite --json orchestrator/state/s64/install.json`,
    03:35:11Z to 03:39:03Z, exit 0, on `git archive HEAD`: 10 of 10 commands match, and the
    export's suite ran 1,380 tests, `OK (skipped=3)`. The three skips are named: the JavaScript
    mirror (no engine), and two tests that need git (an export has no `.git`). Not checked, as the
    check says: the no_secrets and file_size gates in the export, the extension (guide section 5)
    and the runner drill (guide section 6).
  - `python3 -m research.experiments.exp_0038_recovery_drill --json orchestrator/state/s64/drill.json`,
    03:39:03Z to 03:39:29Z, exit 0. All 5 kill points (session, gates, push, checkpoint_tag,
    candidate) were killed and resumed. Each ends on the dev branch with 8 agent calls and all 8
    work files on the remote dev branch. The known defects show as EXP-0038 pins them: session 2
    twice in the ledger at the gates and candidate points (R1); 7 state sessions for 8 agent calls
    at the session, gates and candidate points (the rest of R3); `Sessions: 4 (3 committed after
    passing gates)` at the push point (E7); and at the checkpoint_tag point, `tbs-cycle-01` on the
    local side only (R2) and Cycle 1's work commit named as the checkpoint commit (E6). Session
    62's rehearsal showed the same.
  - **So `d550233` is the release candidate.** The final report's Cycle 4 section and
    `RELEASE_NOTES.md` now name it, with the final verified candidate (ADR-0006 §2).
- **What changed after the release checks** (ADR-0006 §2): only records, reports and the release
  notes. `git diff --name-only d550233 HEAD` is empty in this session, since HEAD is the release
  candidate. This session's changes, all inside the allowed paths, are listed under its final
  checks below.
- **EXP-0048, the EXP-0031 instrument on Cycle 4, registered** (ADR-0006 §9;
  `research/experiments/EXP-0048-cycle4-handoff-comparison.md`).
  - **Drafted before the freeze in a git-ignored file** (from about 02:35Z), so that the release
    checks ran with no new file in the tree, and **placed at 03:39:57Z**, after they ended, at the
    start of self_improvement. sha256 at placement: `9ef8620072b4b61a4281940cba044b756e2d562076d859f20896856c27111d0c`. No metric was computed; what the
    session saw first is listed in the record.
  - **Reviewed before it was placed.** A fresh read-only Reviewer (brief
    `orchestrator/state/s64/rv_brief.md`; told to compute no metric) checked the draft from about
    02:44Z to 02:52Z (463 s, 62 tool uses, 111,103 tokens) and found 11 problems.
    - **R1 (high):** the stale check's code sees only helpers directly under
      `orchestrator/state/` (its `HELPER` class has no `/`) and only a literal `INTENT`, while
      Cycle 4's senders composed packets with `orchestrator/state/sNN/build_handoff.py`, which
      reads `intent.txt`. Unanswered, the draft's rule would have called fresh packets stale.
      The record now registers a resolution rule for each `fresh: false`: cleared, unresolved or
      confirmed stale, by the helper intent's sha256. The code is unchanged.
    - **R2 to R4 (medium):** the last-pair case needs a new driver (`exp_0043_c3_last.py` is fixed
      to session 50); sender 63's pair must be checked against its copies' sha256, not
      `results.json`; and a missing `sources.session_<last>_handoffs` needed a registered meaning.
    - **R5 to R11 (low):** wording against the code and against EXP-0043's registration.
    - Session 64 checked R1, R6 and R7 against the code and answered all 11 before placing it.
  - **Session 63's handoff pair is committed** as
    `research/experiments/EXP-0048/handoffs/session_63_handoff.json` and `.md` (step 0 (a)), with
    the sha256 above.
  - **The run is the next session's**, before it writes either handoff file (step 0 (b) copies this
    session's pair first). Drafts of the last-pair driver and its test are in
    `orchestrator/state/s64/` (git-ignored).
- **A fresh read of this file as a whole** (sessions 55 to 63, for the cycle's summary; ADR-0006
  §8). A read-only subagent (brief `orchestrator/state/s64/rd_brief.md`; told to skip every Start,
  Owner input and Handoff check bullet, which EXP-0048 measures) read lines 1 to 1071 at
  `d550233`, from about 02:47Z to 02:59Z (718 s, 86 tool uses, 181,643 tokens).
  - **It found 20 problems and no wrong number:** 26 groups of numbers, checked against their
    records, all match. Ten are stale header entries (D1 to D10; 4 high), five contradictions
    between sections (D11, D12, D16, D17, D20) and five statements later sessions overtook (D13 to
    D15, D18, D19).
  - **All 20 were answered** after the release checks. The Objectives and Deliverables tables and
    the plan bullet now give the states at the freeze (D1 to D10, D12). The other nine got a note
    marked "corrected by session 64" or "note by session 64" in place, each checked against the
    lines the reader cited. The findings file is `orchestrator/state/s64_rd_findings.md`
    (git-ignored).
- **Cost.** No model call. Three read-only subagents, each told to start none of its own: the
  fact-checker (176,766 tokens), the EXP-0048 Reviewer (111,103) and the reader (181,643), 469,512
  in all, which the ledger misses. The session never ended its turn before its final reply, so
  its ledger row should be whole.
- **Final checks, on the final tree** (03:40:05Z to 03:43:54Z), after every file above was
  placed at 03:39:57Z: `final_report_numbers` printed 11 claims, consistent;
  `research.frozen check` printed `ok: 239 entries, 0 problems`; `python3 -m gates check` exited
  0, with all 5 gates passed (`unit_tests` 1,380 tests OK, skipped=1; F1 0.9388). The changed
  files, all inside ADR-0006 §2's allowed paths: `RELEASE_NOTES.md`, `reports/CYCLE_04.md`,
  `reports/FINAL_RESEARCH_REPORT.md`, and the new
  `research/experiments/EXP-0048-cycle4-handoff-comparison.md` and
  `research/experiments/EXP-0048/handoffs/session_63_handoff.json` and `.md`. After the checks,
  only this bullet and the two handoff forms changed.

## Runner session 65 (self_improvement, from about 03:48Z)

- **Start.** The first `date -u` read 03:48:39Z. Session 64's commit `7384297` was on top, at the
  remote-tracking ref, and the tree was clean.
- **Owner input: none.** Line 3 of ADR-0004, ADR-0005 and ADR-0006 still says proposed, and no
  approval file exists.
- **Handoff check.** Session 64's packet (mode tbs) matched the tree and the commits, and its start
  bound held: planned about 03:50Z, at the latest about 04:04Z.
- **The start check was not run first.** The handoff put EXP-0048's step 0 (b) before anything
  else, so the session went straight to it. `research.reproduce` ran in the final checks instead,
  on the same 42 cases and the new one (below).
- **EXP-0048, run** (`research/experiments/EXP-0048-cycle4-handoff-comparison.md`, Runs and
  Results; ADR-0006 §9). No model calls.
  - **Step 0 (b)**, before anything else was written: session 64's two handoff files copied to
    `EXP-0048/handoffs/session_64_handoff.json` and `.md` (the `date -u` after the copy printed
    03:48:56Z), sha256 `930865865308…` and `3f7013927677…`. They equal `results.json`'s
    `sources.session_64_handoffs`, so C3 keeps the last sender's pair.
  - **The four registered commands,** unchanged, 03:49:16Z to 03:49:38Z, each exit 0. Units:
    sessions 55 to 64, as registered.
  - **The registered rule flags C1 and C2 only,** the handoff's size: the delivered packet was
    longer than the delivered prose in all 9 pairs (medians 19,300 against 9,977 characters).
    Nothing else is flagged, and no process change is adopted.
  - **C3:** sender 64's packet was 2.07 times its note (17,546 against 8,460 characters), the
    registered pair; sender 63's was 1.94 (descriptive).
  - **The ledger was whole** for all 10 sessions: no re-invocation, each row equal to its
    transcript (454,933,016 tokens; USD 227.10).
  - **The stale check** printed `fresh: false` for all 5 packets, as the review predicted.
    Session 64's probe (`orchestrator/state/s64/stale_resolve.py`) cleared four. It missed
    session 54's intent file, which its helper names with a path, so the registered rule was
    applied to that file by hand, and it cleared too. All 5 are fresh.
  - **E:** no recorded error in the 10 received handoffs. Receiver 62 had one estimate miss
    (session 61's "45 to 60 minutes" for the held-out chain). Receiver 64 had one defective
    instruction (the release command's 30-minute timeout). Both were in the sender's packet as
    well as its prose. Six start checks (receivers 58 to 63) make no statement about the handoff.
  - **Orientation, descriptive:** tbs-received sessions reached their first edit sooner in 6 of 9
    pairs, with fewer tool calls and tokens before it in 7 of 9, the reverse of Cycle 3. Session
    64's planned wait before the release checks falls in one pair, (63, 64).
- **The harness case `EXP-0048/c4-last`** (ADR-0006 §9 and §2's allowance).
  - Session 64's drafts were placed as `research/experiments/exp_0048_c4_last.py` and
    `tests/test_exp_0048_c4_last.py`, after the run. Only their docstrings changed, and the test's
    two tuples were filled from the run. The driver's first run (03:50:54Z) printed both pairs and
    "results.json: the same pair and the same two sha256" and "step 0 (a): the same two sha256".
  - The `Case` and `REC[48]` are in `research/reproduce/__init__.py`, with four facts pinned to
    the record's C3 table (lines 453 and 454). The number-free fact has its `NUMBER_FREE_FACTS`
    entry in `tests/test_reproduce.py`.
  - The capture `research/reproduce/expected/EXP-0048_c4-last.txt` (03:59:00Z; sha256
    `219d3432fe90…`) is frozen in `research/frozen.json` (240 entries), and
    `tests/test_frozen_registry.py` lists it.
  - Checked at once: `research.reproduce --only EXP-0048/c4-last EXP-0043/c3-last` printed 2
    match (04:00Z); `tests.test_exp_0048_c4_last`, `test_frozen_registry` and `test_reproduce`
    ran 84 tests OK; `research.frozen check` printed `ok: 240 entries, 0 problems`. All 49
    harness mutants still apply exactly once, with the same counts as at HEAD (no function
    changed).
- **The final report** (`reports/FINAL_RESEARCH_REPORT.md`).
  - **Costs.** The usage audit was rebuilt (`python3 -m research.experiments.session_usage --out
    orchestrator/token_ledger/cost_state_audit.json`, about 04:01Z: 64 sessions, consistent). Its
    55 earlier entries are unchanged; only its totals and the 9 new entries changed.
  - **A defect found after the freeze.** The Cycle 4 rows were first added to the two checked
    tables. `final_report_numbers` then printed 15 claims, consistent. But
    `tests.test_final_report_numbers` failed 2 tests: `test_the_last_cycle_may_be_given_in_part`
    inserts a Cycle 4 row of its own, which doubled the committed one, and
    `test_every_stated_figure_is_checked` found that a changed cycle cell in a Cycle 4 experiment
    row went unnoticed, since `REQUIRED` lists cycles 1 to 3 only. A fix is a code change, which
    ADR-0006 §2 does not allow after the freeze, and ADR-0006's risk list (line 372) says a defect
    found after the freeze is recorded, not fixed. So the checked tables were put back as they were. They still print
    `consistent`, and the 35 tests of `test_final_report_numbers` and `test_summary_numbers` pass.
    Cycle 4's rows are given in tables of their own, as the checker's printout (`--sessions 4 "1
    to 4" --records "EXP-0044 to EXP-0048" "EXP-0001 to EXP-0048"`, about 04:05Z), unchecked. The
    defect is recorded in Costs, in Limitations and in `RELEASE_NOTES.md`.
  - **Cycle 4's costs:** sessions 55 to 64, 511,527,025 tokens complete, 454,933,016 in the
    ledger (11.1% missed, the subagents' share), USD 227.10; EXP-0044's 289 calls (296 made),
    USD 6.52. Sessions 1 to 64 and the calls of EXP-0001 to EXP-0048: 2,634,054,006 tokens (43.9%
    of the 6B soft ceiling) and USD 1,255.46.
  - **Cycle 4's section:** the comparison table's EXP-0048 row, an EXP-0048 paragraph, and the
    "still to be added" list replaced by what session 65 added.
- **`RELEASE_NOTES.md`:** three Known limits bullets: EXP-0048's result, the cost checker's
  defect, and the harness's 43rd case added after the freeze.
- **Checks after the files above were first written** (04:08:40Z to 04:13:50Z, beside the
  mutation run below, before the fact-check's fixes; the rerun on the final tree is further down),
  all passed:
  - `python3 -m research.reproduce`, exit 0: 43 cases, 35 match, 6 needs local transcripts, 2 not
    reproducible; 324 tree files opened by 35 runs; uncommitted inputs 7, this session's new or
    changed files, which clear at the commit;
  - `python3 -m gates check`, exit 0: all 5 gates, `unit_tests` 1,385 tests OK (skipped=1), F1
    0.9388;
  - `research.frozen check` 240 entries, `research.pool check` 8 candidates and `research.review
    check --git` 9 records, each with 0 problems; `final_report_numbers` 11 claims, consistent.
- **The mutation run** (ADR-0006 §7: a harness case added after the freeze reruns it),
  `python3 -m research.experiments.exp_0037_mutations`, 04:08:34Z to 04:31:33Z, exit 0. The
  control passed its 66 tests first; then it printed `64 mutations, 64 caught, 0 survived, 0
  invalid`, as session 60's run did. No tracked file changed while it ran. Its output is
  committed as `research/experiments/EXP-0037/mutations_s65.txt` (66 lines; sha256
  `b95fe37aa3be…`).
- **A fresh fact-check of this session's text** (ADR-0006 §8). A read-only general-purpose
  subagent (brief `orchestrator/state/s65/fc_brief.md`, git-ignored; told to start no subagents,
  make no model calls, run no tests, gates, harness or drivers, and edit only its findings file)
  checked EXP-0048's record from its Runs on, the final report's new Cycle 4 text, the release
  notes' three new bullets and this section as it then stood. It ran from about 04:12Z to 04:22Z
  (600 s, 73 tool uses, 173,591 tokens).
  - **It found 13 problems:** F1 high, F2 and F9 medium, the rest low. **F1:** the record gave the
    Agent tool's subagent total (3,594,308) as Cycle 4's subagent tokens, while the cost audit
    counts the subagents' transcripts at 56,594,009, the 11.1% the ledger misses. **F9:** this
    section had no changed-files list yet (below).
  - **All 13 were answered,** through git-ignored copies while the mutation run used the tree:
    F1 by a bullet under the record's subagent table and a corrected Conclusion; F2 and F11 in the
    final report (what is still unchecked; the EXP-0048 row's source); F3 the citation of
    ADR-0006 line 372, the risk list; F4 the stale check's reason (four helpers in a subfolder,
    one intent in a file); F5 and F6 here and in the final report (D1 sooner in 6 of 9 pairs;
    the pair (63, 64)); F7 "reached" for "came near"; F8 the E source; F10 "step 0 (b)'s
    fallback"; F13 the ledger fix as ADR-0006's owner item 5. F12: the applicability check now
    has a kept output (`orchestrator/state/s65/mutant_apply.txt`, 04:24Z: 49 mutations, counts
    unchanged, none applying other than once); the times come from this session's own `date -u`
    output; the first "15 claims, consistent" output was overwritten by the next run of the same
    command and is not kept. Edits above the record's line 455 kept their line counts, so the
    c4-last facts on lines 453 and 454 still hold. The findings file is
    `orchestrator/state/s65_fc_findings.md` (git-ignored).
- **Changed files since the release candidate** (ADR-0006 §2; `git diff --name-only d550233
  HEAD` at 04:07Z, and this session's files from `git status`).
  - **At HEAD,** outside the allowed paths: `orchestrator/token_ledger/ledger.jsonl`, the
    runner's ledger rows.
  - **This session's,** outside the allowed paths: `research/reproduce/__init__.py` and
    `research/reproduce/expected/EXP-0048_c4-last.txt` (§2's allowance: the case and its
    capture); `research/frozen.json`, `tests/test_frozen_registry.py`, `tests/test_reproduce.py`
    and `tests/test_exp_0048_c4_last.py` (the capture's freeze entry and the case's tests); and
    `orchestrator/token_ledger/cost_state_audit.json` (the rebuilt usage audit).
  - Inside them: `RELEASE_NOTES.md`, `reports/CYCLE_04.md`, `reports/FINAL_RESEARCH_REPORT.md`,
    the EXP-0048 record and its new files in `research/experiments/EXP-0048/`,
    `research/experiments/exp_0048_c4_last.py`, and `research/experiments/EXP-0037/mutations_s65.txt`.
- **The same checks after the first fact-check's fixes** were copied back (04:32:02Z),
  04:32:13Z to 04:37:16Z, all passed: `research.reproduce` exit 0 (43 cases, 35
  match, 6 needs local transcripts, 2 not reproducible; 324 run-time inputs; uncommitted inputs 7,
  as before); `gates check` exit 0 (all 5 gates; `unit_tests` 1,385 OK, skipped=1; F1 0.9388);
  `research.frozen check` 240 entries, `research.pool check` 8 candidates, `research.review check
  --git` 9 records, each 0 problems; `final_report_numbers` consistent.
- **A second fresh fact-check** (brief `orchestrator/state/s65/fc2_brief.md`, git-ignored; the
  same rules) was launched at about 04:33Z on what was still unchecked: the final report's Cycle 4
  opening and release-candidate paragraph (session 64's), the Costs "Sessions." paragraph, the
  fixes of the first check's 13 findings, and this section's last bullets. It reported at about
  04:40Z (415 s, 47 tool uses, 130,393 tokens). (Corrected by session 66, from "about 04:36Z" and
  "about 04:42Z": its findings file starts at 04:33:31Z. Also noted by session 66: its brief
  covered the opening as it then stood, session 65's additions included, not only session 64's
  text.)
  - **It found 5 problems and no wrong number, verdict or rule,** and it found 11 of the 13
    earlier fixes true and supported (corrected by session 66, from "all 13": G4 and G5 were in
    the fixes of F8 and F7). **G1 (medium):** the checks bullet above said "after every file
    above was written", but the fixes were copied in at 04:32:02Z, after those checks; the rerun
    on the final tree is now reported (above). G2 to G5 (low): this bullet and the Cost bullet were
    still to come (G2); the final report's opening called its bullets session 64's, but session 65
    wrote some of them (G3); E's same-session source is beyond the registration (G4); "no prose
    note" should be "no delivered prose" (G5).
  - **All 5 were answered** through git-ignored copies and copied back after its report: G1 here,
    G2 here and in the final report's opening, G3 there, G4 and G5 in the EXP-0048 record (G5
    with its line count kept, so the c4-last lines 453 and 454 hold). The findings file is
    `orchestrator/state/s65_fc2_findings.md` (git-ignored).
- **Cost.** No model call. Two subagents, the two fact-checkers (173,591 and 130,393 tokens,
  303,984 in all), which the ledger misses. The session never ended its turn before its final
  reply, so its ledger row should be whole.
- **The last checks, on the final tree** after the second check's fixes were copied back
  (04:42:45Z), 04:42:53Z to 04:47:56Z, all passed: `research.reproduce` exit 0 (43 cases, 35
  match, 6 needs local transcripts, 2 not reproducible; 324 run-time inputs; uncommitted inputs 7,
  the same files); `gates check` exit 0 (all 5 gates; `unit_tests` 1,385 OK, skipped=1; F1
  0.9388); `research.frozen check` 240 entries, `research.pool check` 8 candidates,
  `research.review check --git` 9 records, each 0 problems; `final_report_numbers` consistent.
  After them, only this bullet, the first words of the bullet on the checks after the first
  fact-check's fixes (which had called that tree final), and the two handoff forms changed.

## Runner session 66 (self_improvement into git_checkpoint and report_next_cycle, from about 04:54Z)

- **Start.** The first `date -u` read 04:54:42Z. Session 65's commit `4717049` was on top, at the
  remote-tracking ref, and the tree was clean. The runner's last event was session 65's push,
  read back as verified at 04:54:26Z.
- **Owner input: none.** Line 3 of ADR-0004, ADR-0005 and ADR-0006 still says proposed, and no
  approval file exists.
- **Handoff check.** Session 65's prose note (mode nl) matched the tree, the commits and the run's
  times. It planned this session's start at about 04:59Z, at the latest about 05:22Z; the session
  started at about 04:54Z, inside the bound, since session 65 ended at 04:50:28Z (its ledger row),
  a few minutes before its planned 04:55Z. One statement in it was wrong: that the second checker
  confirmed "all 13 earlier fixes", the same error as F3 below.
- **The start check** (ADR-0006 §7): `python3 -m research.reproduce --require-committed`,
  04:55:09Z to 04:56:22Z, exit 0. It printed 43 cases: 35 match, 6 needs local transcripts and 2
  not reproducible (EXP-0031/results and EXP-0043/results). Run-time inputs were 324 tree files
  opened by 35 runs, and uncommitted inputs 0. No regression.
- **The cycle's summary** (ADR-0006 §8), written once, at the end of self_improvement:
  - the status paragraph, the plan bullet, and the Objectives and Deliverables tables, brought to
    the states at the end of self_improvement;
  - a new "## Cycle 4 summary" with directive §5's items 4 to 10 (ADR-0006 §8: items 1 to 3 are
    the runner's record), from the sections above and the records they cite.

  Its only new evidence is the start check above, and two readings of the runner's files: the
  events in `orchestrator/state/run_state.json` (git-ignored), where each of sessions 55 to 65 is
  `integrated` and `pushed` with "(verified)", and session 65's ledger row (46,990,091 tokens, USD
  21.08).
- **The final report's status header** (its lines 3 to 42) still called the report "the Cycles 1
  to 3 part" and the Cycle 4 draft "not yet fact-checked". It now says the report is complete,
  names who wrote and checked each part, and says that Cycle 4's Costs rows are the cost checker's
  printout, which nothing checks.
- **A fresh fact-check** (ADR-0006 §8). A read-only general-purpose subagent, whose prompt named
  only its brief (`orchestrator/state/s66/fc_brief.md`, git-ignored; told to start no subagents,
  make no model calls, run no tests, gates, harness or drivers, and edit only its findings file),
  checked this file's lines 1 to 160 (the status, the plan bullets, the two tables and the new
  summary) against the sections and the records; the final report's status header; what the
  final report's Cycle 4 section still listed as unchecked (the second check's fixes and the
  opening's bullet list); and then the whole Cycle 4 section once more. It ran from 05:03:53Z (its
  findings file) to about 05:15Z (673 s, 71 tool uses, 176,635 tokens).
  - **It found 19 problems: 1 high, 8 medium and 10 low.** With no finding, it verified the start
    check, every ledger and Costs figure the summary gives, the pushes, the figures of EXP-0044 to
    EXP-0048, the release checks, the phase times and the mapping to directive §5's items.
    - **F3 (high):** session 65's section said its second checker "found all 13 earlier fixes
      true"; its G4 and G5 were against the fixes of F8 and F7, so it was 11 of 13. Corrected
      there with a marked note, as was F4, the same bullet's times (launched at about 04:33Z, not
      04:36Z; reported at about 04:40Z, not 04:42Z).
    - **In this file's summary:** F1 (it cited this section before the section existed), F6
      (linker v2's held-out gain, 0.597 against 0.287, which "only" left out), F9 (the start
      time), F11 (session 56's own check of the Cycles 1 to 3 part; neither check read Costs), F12
      (23 ids, 22 findings), F13 (the release notes' edits and the case's driver and test came
      after the freeze), F14 (the release and the final push are owner items 3 and 4) and F18
      (two more known defects: `render --compact` on 0.2 packets, and the fifth review's recorded
      F4, F6, F7 and F9).
    - **In the final report:** F2 and F5 (the Cycle 4 opening now lists this check, and the second
      check's fixes were not wording only), F7 (the Cycle 4 sentences in the Cycles 1 to 3 part,
      now in the status header's list of new evidence), F8 (session 56 wrote in
      research_planning), F10 and F17 (linker v2's owner item and its status now give EXP-0044's
      verdict), F15 (the scope of session 65's first checker), F16 (the cases sessions 63 and 65
      added, and the second 64-of-64 mutation run) and F19 (the whole-report reads of sessions 40
      and 54).
  - **All 19 were answered,** each checked against its source first, in git-ignored copies
    (`orchestrator/state/s66/CYCLE_04.md` and `FINAL_RESEARCH_REPORT.md`) that were copied back
    after the report. The findings file is `orchestrator/state/s66_fc_findings.md` (git-ignored).
  - **One more, found by this session while answering F7,** is a marked note by session 66 in the
    final report's Costs, which said "Session 65 has no row yet" (its row came at its end,
    46,990,091 tokens and USD 21.08). F17's point, that linker v2's pool entry is still at
    `preregistered` because no session took the `scored` step its `next` names for after Q9, is
    also a marked note in Owner decisions item 2 (with F10's answer) and the summary's item 6. The
    pool file is unchanged after the freeze.
- **A second fresh fact-check, of those answers** (brief `orchestrator/state/s66/fc2_brief.md`,
  git-ignored; the same rules). It checked every changed line of the two reports since the first
  check, from two saved diffs (`orchestrator/state/s66/post_fc_cycle04.diff` and
  `post_fc_final.diff`), and this section, then the final report's status header and Cycle 4
  opening as they stood. It ran from 05:18:37Z (its findings file) to about 05:26Z (424 s, 42
  tool uses, 124,303 tokens).
  - **It found 9 problems, 1 medium and 8 low, none a wrong number, verdict or state,** and it
    found the answers to F3, F4, F6, F8, F9, F11, F12 and F14 to F19 right.
    - **H3 (medium):** F13's answer said the late harness case came "with its driver and test",
      as ADR-0006 §2 allows; but its freeze entry and three test files are outside §2's paths, as
      session 65 listed them. The summary and the Deliverables row now say so.
    - **The other eight (low):** this bullet and the Cost bullet were still to come (H1); this
      section's changed-files list put the allowance under "outside the allowance", and called
      the runner's ledger rows session 65's (H2); the final report's header ran to its line 39,
      not 30 (H4; to line 42 after the answers to H6 and H8); session 65's second checker covered the opening as it then stood, session 65's
      additions included (H5, also noted in session 65's section); the header's source list
      lacked session 63 and `research/candidates/pool.json` (H6); the pool-entry note was F17's
      point, not this session's own find (H7); the header's status left out session 66's edits
      in the Cycle 4 section (H8); and a grammar slip in F16's answer (H9).
  - **All 9 were answered,** each checked against its source first, in git-ignored copies
    (`orchestrator/state/s66/CYCLE_04_v2.md` and `FINAL_v2.md`) copied back after the report. The
    findings file is `orchestrator/state/s66_fc2_findings.md` (git-ignored).
- **Changed files since the release candidate** (ADR-0006 §2; `git diff --name-only d550233 HEAD`
  at about 05:00Z, and this session's files from `git status`).
  - **At HEAD,** outside `reports/`, `research/experiments/`, `research/review/records/` and
    `RELEASE_NOTES.md`:
    - session 65's case under §2's allowance: `research/reproduce/__init__.py` (the `Case` and
      `REC[48]`) and `research/reproduce/expected/EXP-0048_c4-last.txt` (its capture);
    - session 65's freeze entry and tests for that case, outside the allowance:
      `research/frozen.json`, `tests/test_frozen_registry.py`, `tests/test_reproduce.py` and
      `tests/test_exp_0048_c4_last.py`;
    - session 65's rebuilt usage audit, `orchestrator/token_ledger/cost_state_audit.json`;
    - the runner's ledger rows for sessions 64 and 65, `orchestrator/token_ledger/ledger.jsonl`.
  - **This session's:** outside those paths, `research/records_manifest.json` (the rebuilt
    records manifest, below: sizes and sha256 of git-ignored files, no content); inside them,
    `reports/CYCLE_04.md` and `reports/FINAL_RESEARCH_REPORT.md`.
- **The records manifest rebuilt** (ADR-0006 §10):
  `python3 -m research.records_manifest build --session 66`, as its module says the final session
  does. Session 59's snapshot listed 570 files; before the rebuild (about 05:04Z), `check`
  printed 565 same, 5 changed, 0 missing and 72 not listed. The new snapshot lists 645 files (runner 132,
  handoff 15, authoring 1, review 497). It was built after both checkers had reported and both
  handoff forms were written, so a later write to the run state or the handoff pair is not in it.
- **Cost.** No model call. Two subagents, the two fact-checkers (176,635 and 124,303 tokens,
  300,938 in all), which the ledger misses. The session never ended its turn before its final
  reply, so its ledger row should be whole.
- **Final checks, on the final tree** (05:28:26Z to 05:33:28Z), after every file above was
  written, all passed:
  - `python3 -m research.reproduce`, exit 0: 43 cases, 35 match, 6 needs local transcripts and 2
    not reproducible; 324 tree files opened by 35 runs; uncommitted inputs 0, so no case reads a
    file this session changed;
  - `python3 -m gates check`, exit 0: all 5 gates passed (`unit_tests` 1,385 tests OK,
    skipped=1; F1 0.9388, equal to the champion);
  - `research.frozen check` (240 entries), `research.pool check` (8 candidates) and
    `research.review check --git` (9 records), each with 0 problems; `final_report_numbers`, 11
    claims, consistent.

  After them, three wording fixes went into this section (the header's lines 3 to 42, "The other
  eight", the time of the manifest's check), and both handoff forms were edited (the same line
  range, the final checks, an attribution). The records manifest was then rebuilt once more
  (05:34:30Z, 645 files), and these were rerun by 05:34:33Z: `tests.test_records_manifest`,
  `test_final_report_numbers` and `test_summary_numbers` (41 tests OK), `research.frozen check`
  (240 entries, 0 problems), `final_report_numbers` (consistent) and `handoff_fresh` (both forms
  fresh). Only this bullet changed after that.

## Runner session 67 (report_next_cycle, the run's last session, from about 05:44Z)

- **Start.** The first `date -u` read 05:44:18Z. Session 66's commit `5d4032a` was on top, at the
  remote-tracking ref, and the tree was clean. The runner's last events were session 66's gates
  and commit at 05:44:11Z and its push, read back as verified at 05:44:13Z. Session 66 ran from
  04:54:26Z to 05:40:17Z (`orchestrator/state/sessions/session_0066.json`, git-ignored), so it did
  run into report_next_cycle, which began at 05:39:46Z, as its heading says; its second checker
  had left that open.
- **Owner input: none.** Line 3 of ADR-0004, ADR-0005 and ADR-0006 still says proposed.
- **Handoff check.** Session 66's packet (mode tbs) matched the tree, the commits and the run's
  times, and the start-check counts it gave held. It planned this session's start at about
  05:49Z, at the latest about 06:28Z; the session started at about 05:44Z, inside the bound,
  since session 66 ended at 05:40:17Z, before its planned 05:45Z.
- **The start check** (ADR-0006 §7): `python3 -m research.reproduce --require-committed`,
  05:44:45Z to 05:45:58Z, exit 0. It printed 43 cases: 35 match, 6 needs local transcripts and 2
  not reproducible (EXP-0031/results and EXP-0043/results). Run-time inputs were 324 tree files
  opened by 35 runs, and uncommitted inputs 0. No regression.
- **A last read of what session 66 changed after its second checker reported,** which no checker
  read. The copies that checker read (`orchestrator/state/s66/CYCLE_04.md` and
  `FINAL_RESEARCH_REPORT.md`, written at 05:18:02Z and 05:16:59Z, before its 05:18:37Z start) were diffed
  against the two reports with `git diff --no-index -U2` (`orchestrator/state/s67_last_cycle04.diff`,
  130 lines, and `s67_last_final.diff`, 75 lines; git-ignored), and every plus line was read
  against its source:
  - **the answers to H1 to H9** (`orchestrator/state/s66_fc2_findings.md`): each answers its
    finding, and each holds against the finding's source. The two checkers' tokens sum as given
    (176,635 and 124,303, 300,938 in all); the final report's status header runs from its line 3
    to line 42 (H4); the Cycle 4 opening's sixth "Fact-checks." bullet, the header's source list
    (H6) and its status sentence (H8) say what session 66 did; session 65's second brief did cover
    the opening as it then stood (H5; `orchestrator/state/s65/fc2_brief.md` lines 24 to 26); F17 is
    the first checker's (H7; `orchestrator/state/s66_fc_findings.md` line 156);
  - **the changed-files entry** matches `git diff --name-only d550233 HEAD` (below). Its "the
    runner's ledger rows for sessions 64 and 65" was right when written:
    `git diff -U0 d550233 HEAD -- orchestrator/token_ledger/ledger.jsonl` now adds three rows, at
    03:44:39Z, 04:50:28Z and 05:40:17Z, the last one session 66's own, written after it ended;
  - **the manifest bullet:** "565 same, 5 changed, 0 missing and 72 not listed" is line 1 of
    `orchestrator/state/s66/manifest_check_before.txt`, and 645 files (runner 132, handoff 15,
    authoring 1, review 497) is the build's printout;
  - **the final-checks bullet:** each time, exit status and count is in session 66's logs
    (`orchestrator/state/s66/final_log.txt`, `final_reproduce.txt`, `final_gates.txt` and
    `post_log.txt`): 05:28:26Z to 05:33:28Z; reproduce, gates, frozen, pool, review and
    `final_report_numbers` each exit 0; 1,385 tests OK, skipped=1; F1 0.9388; then the rebuild at
    05:34:30Z (645 files), 41 tests OK, and both handoff forms fresh at 05:34:33Z.

  **No clear error, so nothing session 66 wrote was changed.** One omission is left as written:
  the second checker also found the answers to F5 and F7 right (its "Checked and right" list),
  which session 66's list of the answers it found right leaves out.
- **Changed files since the release candidate** (ADR-0006 §2): `git diff --name-only d550233 HEAD`
  (run at about 05:46Z, HEAD `5d4032a`) lists 23 files. Outside `reports/`,
  `research/experiments/`, `research/review/records/`, `RELEASE_NOTES.md` and §2's allowance
  (session 65's `research/reproduce/__init__.py` and `research/reproduce/expected/EXP-0048_c4-last.txt`):
  - session 65's freeze entry and tests for EXP-0048/c4-last: `research/frozen.json`,
    `tests/test_frozen_registry.py`, `tests/test_reproduce.py` and `tests/test_exp_0048_c4_last.py`;
  - session 65's rebuilt usage audit, `orchestrator/token_ledger/cost_state_audit.json`;
  - session 66's rebuilt records manifest, `research/records_manifest.json`;
  - the runner's ledger rows for sessions 64 to 66, `orchestrator/token_ledger/ledger.jsonl`.

  That is session 66's list, plus session 66's own ledger row.
- **A fresh read of the final report as a whole** (the handoff's suggestion for the time left). A
  read-only general-purpose subagent, whose prompt named only its brief
  (`orchestrator/state/s67/fc_brief.md`, git-ignored; told to start no subagents, make no model
  calls, run no tests, gates, harness or drivers, and write only its findings file and scratch
  scripts), read `reports/FINAL_RESEARCH_REPORT.md` front to back, and this file's "Cycle 4
  summary", for contradictions and stale statements, and spot-checked 12 groups of figures and
  verdicts against their records. It ran from 05:47:22Z (its findings file) to about 05:55Z (497
  s, 60 tool uses, 119,080 tokens).
  - **All 12 spot checks held:** the ledger's sums for sessions 1 to 54, 55 to 64, 1 to 64, 65,
    1 to 65 and 55 to 65 (its script, `orchestrator/state/s67_fc_ledger.py`), Cycle 4's cost
    arithmetic, the figures of EXP-0044 to EXP-0048 and the pool, the 64-of-64 mutation run, the
    release candidate's checks, the champion, the status header and the fact-check counts.
  - **It found 12 problems, 3 medium and 9 low:**
    - **K1 (medium):** "What was verified" said, in the present tense, that the harness "runs 41
      cases: 33 match"; it runs 43 (35 match). That line now dates the figure ("At Cycle 4's
      start (...), it ran 41 cases"), and a marked note gives the run's end. The note also names the two cases that are not
      reproducible, and answers K4 (Cycle 4's EXP-0045 to EXP-0047 have no case, so by the
      yardstick their results are recorded, not verified; the consequence was added after the
      second check's L5). K2 is answered by moving the sentence's source to its front (after
      the second check's L3; the first answer, the note alone, left the misreading).
    - **K3 (medium):** this file's summary says the final report has Cycle 4's details in its
      "Negative and null results", which had no Cycle 4 result. Answered with a marked "Cycle
      4's" bullet there, from the report's own "Cycle 4" section: EXP-0044's Q9, Q1r, Q5r, Q5v2,
      Q6r and Q6v2, EXP-0048 (which answers K5: again only size flagged) and values 0.3 not
      built. The summary's sentence now holds, so it is unchanged.
    - **K6 (medium):** Limitations and Costs said every Cycle 4 ledger row was whole
      (EXP-0048), but EXP-0048 covers sessions 55 to 64; the rows of sessions 65 and 66 came
      later, and no check covers them. Both sentences are now scoped to sessions 55 to 64, each
      with a marked note.
    - **Answered with edits (low):** K9 (two different R4s; the harness's is now named as such,
      apart from the runner's R4 in Owner decisions item 7), K10 (EXP-0044 in Limitations'
      "Pilots": 8 tasks, 7 for haiku's comparisons with arms 2 and 3S, and Q1r's miss of the
      token condition by 0.071, at 0.571; EXP-0044's record, Q1r's row), K11 (Q5's 0.378
      against 0.963 given apart from Q6's 0.378 against 0.982, as the report's table has them)
      and K12 (the status header, its checks and its new-evidence list, and the Cycle 4
      opening's "Fact-checks." list now include this check; the opening's "Not yet
      fact-checked" bullet names this session's answers).
    - **Recorded, not changed (low):** K7 ("Session 65 has no row yet", which session 66's note
      right after it already corrects) and K8 (the Cycle 4 section still calls some of its
      parts drafts; the status header says the report is complete, and nothing replaced them).
  - **Each answer was checked against its source first,** in a git-ignored copy
    (`orchestrator/state/s67/FINAL_next.md`; `FINAL_as_checked.md` is the report as the checker
    read it), copied back at about 05:55Z, after the checker had written DONE. Then
    `final_report_numbers` printed consistent (11 claims), and `tests.test_final_report_numbers`
    and `tests.test_summary_numbers` ran 35 tests, OK (05:55:37Z). The findings file is
    `orchestrator/state/s67_fc_findings.md` (git-ignored).
- **A second fresh fact-check, of those answers** (brief `orchestrator/state/s67/fc2_brief.md`,
  git-ignored; the same rules). It checked every `+` line of the final report's diff
  (`orchestrator/state/s67/final_edits.diff`) and this section as it then stood, without its last
  bullets. It ran from 05:56:53Z (its findings file) to about 06:03Z (370 s, 45 tool uses,
  102,094 tokens).
  - **It found 6 problems, all low, none a wrong number, verdict or state.** L1: the header's
    "read by no checker" and the opening's "Not yet fact-checked" would go stale with this check;
    L2: the header said all 12 findings were answered, while two were recorded; L3: K2 was only
    partly answered; L4: the handoff bullet in "Negative and null results" still names Cycle 3
    alone as flagged; L5: K4's answer did not say what follows from no case; L6: the two copies'
    times in this section's last-read bullet.
  - **Five answered with edits** (L1, L2, L3, L5 in the final report; L6 here; the copies' times
    are their file times), and **L4 recorded, not changed:** the new "Cycle 4's" bullet at the end
    of the same section says that EXP-0048 again flagged only size, so nothing contradicts. Its findings file
    is `orchestrator/state/s67_fc2_findings.md` (git-ignored). A third checker read these answers
    (below).
- **This session's files:** `reports/CYCLE_04.md` (this section) and
  `reports/FINAL_RESEARCH_REPORT.md` (the answers above), both inside the allowed paths, and,
  outside them, `research/records_manifest.json`, rebuilt as the final session (below). No code,
  test, record under `research/experiments/` or release-notes line changed.
- **Cost.** No model call. Three subagents, the three fact-checkers (119,080, 102,094 and 65,849
  tokens, 287,023 in all, the Agent tool's figures), which the ledger misses. The session never ended its
  turn before its final reply, so its ledger row should be whole.
- **Final checks, on the tree as it stood at 06:04:22Z** (06:04:22Z to 06:09:24Z): every answer
  above was written, but the records manifest's rebuild and the last wording edits (below) came
  after, so the full suite ran on the rebuilt manifest only in the runner's own gates when it
  integrates this session. All passed:
  - `python3 -m research.reproduce`, exit 0: 43 cases, 35 match, 6 needs local transcripts and 2
    not reproducible; 324 tree files opened by 35 runs; uncommitted inputs 0, so no case reads
    either report;
  - `python3 -m gates check`, exit 0: all 5 gates passed (`unit_tests` 1,385 tests OK,
    skipped=1; F1 0.9388, equal to the champion);
  - `research.frozen check` (240 entries), `research.pool check` (8 candidates) and
    `research.review check --git` (9 records), each with 0 problems; `final_report_numbers`, 11
    claims, consistent.

  Logs: `orchestrator/state/s67/final_log.txt`, `final_reproduce.txt` and `final_gates.txt`
  (git-ignored).
- **After the final checks** only wording changed in the two reports: this bullet, the one
  before, the manifest bullet below, the final report's Scope line, which now says it gives
  Cycle 4's results through session 65 "with the checks of sessions 66 and 67", and its "Not yet
  fact-checked" bullet, which now names that edit too. Both handoff forms were also written
  after the final checks (the packet verifies: `sha256:8b71a185bb6c0279`, status ready).
- **The records manifest rebuilt** (ADR-0006 §10), as its module says the final session does:
  `python3 -m research.records_manifest build --session 67` at 06:10:48Z, after both handoff
  forms were written. It lists 655 files (runner 134, handoff 15, authoring 1, review 505),
  against session 66's 645: the 10 more are session 66's two runner records
  (`sessions/session_0066.json` and `session_0066_gates.json`) and the two checkers' 8 working
  files. Later writes to the run state, the runner's own, are not in it. Then, by 06:10:51Z,
  these passed: `tests.test_records_manifest`, `test_final_report_numbers` and
  `test_summary_numbers` (41 tests OK), `research.frozen check` (240 entries, 0 problems),
  `final_report_numbers` (consistent) and `handoff_fresh` (both forms fresh). Log:
  `orchestrator/state/s67/post_log.txt`. After the last edit of the final report (its "Not yet
  fact-checked" bullet), `final_report_numbers` (consistent), the same 41 tests (OK) and
  `handoff_fresh` (both fresh) passed again, 06:12:01Z to 06:12:04Z
  (`orchestrator/state/s67/last_log.txt`). Only this sentence changed after that, until the
  third check below.
- **A third fresh fact-check, of the lines no checker had read** (brief
  `orchestrator/state/s67/fc3_brief.md`, git-ignored; the same rules): every `+` line of both
  reports since the second checker read them (`orchestrator/state/s67/post_fc2_final.diff` and
  `post_fc2_cycle04.diff`), that is, the answers to L1 to L6, the Scope line's edit and this
  section's last bullets. It ran from 06:14:15Z (its findings file) to 06:18:08Z (259 s, 35 tool
  uses, 65,849 tokens). One of its own Bash calls, `git -C <path> status --short`, was refused,
  and it ran `git status` through a scratch script instead.
  - **It found 5 problems, all low, none a wrong number, verdict or state.** M1: the "read by no
    checker" lines would go stale with this check; M2: the cost bullet counted two subagents; M3:
    the manifest's snapshot missed this checker's three files; M4: a quote of the K1 line was no
    longer exact; M5: "on the final tree" overstated, since the manifest's rebuild and the last
    wording edits came after the final checks.
  - **All 5 answered with edits:** M1 in the final report's status sentence, its checks bullet,
    the opening's list ("Nine") and its "Not yet fact-checked" bullet, and above; M2, M4 and M5
    above; M3 by rebuilding the manifest once more (below). Its findings file is
    `orchestrator/state/s67_fc3_findings.md` (git-ignored). No checker read these answers.
- **After the third check,** both handoff forms were rewritten (the packet now verifies as
  `sha256:fa6877cff9759a8b`, status ready, in place of `sha256:8b71a185bb6c0279` above), and the
  records manifest was rebuilt once more at 06:19:18Z: 658 files (runner 134, handoff 15,
  authoring 1, review 508), the 3 more being the third checker's files; `check` then printed 658
  same, 0 changed. By 06:19:21Z these passed: the same 41 tests (OK), `research.frozen check`
  (240 entries, 0 problems), `final_report_numbers` (consistent) and `handoff_fresh` (both
  fresh) (`orchestrator/state/s67/end_log.txt`). Only this bullet changed after that.

<!-- runner:begin (generated by orchestrator/runner.py from recorded state; do not edit) -->
## Runner record

- Run: `run-976d7098`, cycle 4 window 2026-11-04T18:51:46Z to 2026-11-05T06:51:46Z
- Actual start: 2026-11-04T18:51:51Z; checkpoint at: 2026-11-05T06:51:46Z
- Active (agent sessions): 11.10 h; paused: 0.00 h; idle/overhead: 0.90 h
- Sessions: 13 (13 committed after passing gates)
- Work commit: `6b8690e9609fed05b3ca25dec61f9ea50cfdf3e6` on `dev/tbs-autonomous-research`; pushed and read back from remote: yes
- This report is committed on top of the work commit and tagged `tbs-cycle-04` if that tag did not already exist
- Tokens (all types, from CLI usage reports): 563,353,195 across 13 sessions; input 4,458, output 2,457,512, cache write 4,947,538, cache read 555,943,687
- Research champion: {"benchmark": "elicitation_v1", "commit": "8cf7ffe102f6b59a220571c72e8edf2296af8ec8", "f1": 0.9388, "precision": 0.9583, "promoted_at": "2026-11-03T07:09:10Z", "recall": 0.92}
- Candidates that failed gates: 0
- Pauses: 0
<!-- runner:end -->
