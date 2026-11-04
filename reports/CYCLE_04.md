# Cycle 04 report: Intensive Research, Stabilization & Delivery

**Status: in progress.** Cycle 4, the last cycle of the 48-hour run, runs from
2026-11-04T18:51:46Z to 2026-11-05T06:51:46Z (run `run-976d7098`). No session runs past
06:51:46Z. Its plan is `research/decisions/ADR-0006-cycle4-plan.md` (proposed). Each runner
session adds a "Runner session N" section below. ADR-0006 §8 asks for the summary to be written
once, near the end of the cycle, and checked. At the cycle boundary the runner appends its
measured record between `runner:begin` and `runner:end` markers.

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
  At 18:52Z on 2026-11-04 no file in the repository recorded an owner decision. Nothing approves
  the values 0.2 promotion proposal (EXP-0042), so nothing owner-gated moves.
- **Owner decisions pending:** the lists in `reports/CYCLE_03.md`'s "Owner decisions pending" and
  ADR-0006's "Owner decisions this plan needs" (items 1 to 10).
- **`cross_context_v3`: go** (session 55, about 18:55Z; ADR-0006 §3 gives the decision to the
  research_planning session). Its 8 blind authors were launched by 18:59:00Z, 46 minutes before
  the 19:45Z limit. It is pre-registered as EXP-0044.

## Objectives (`orchestrator/cycles.json`, "4")

| Objective | Where | State |
|---|---|---|
| Independent experiments | ADR-0006 §3; EXP-0044 | `cross_context_v3` pre-registered (session 55). Its analysis plan was hashed before any author was launched, and a fresh Reviewer's 23 findings are answered as amendments. 8 held-out tasks were authored blind, frozen and merged by 19:18:24Z, and none has been read. Not run: linker v2, the driver and every model call |
| Optimize demonstrated bottlenecks | ADR-0006 §3 (linker v2) | Not started |
| Search for semantic fidelity failures | ADR-0006 §5 | Not started |
| Fix regressions | ADR-0006 §7 | Start check (session 55): 41 cases, 33 match, 6 needs local transcripts, 2 not reproducible, uncommitted inputs 0; no regression |
| Browser compatibility | ADR-0006 §6 | Cannot be verified by a session (no JavaScript engine); static checks only |
| Verify installation and recovery | ADR-0006 §6 | `docs/INSTALL.md` and the installation check `research/install_check.py` (session 55). On a working-tree export, 10 of 10 commands match. The suite in the export fails only the git-history test. The recovery drill's rerun and the release checks come at the freeze |
| Final benchmark comparison | ADR-0006 §4 | Not started |
| Document negative results and limitations | ADR-0006 §8 | Not started |

## Deliverables

| Deliverable | Where | State |
|---|---|---|
| Final verified candidate | ADR-0006 §2 | Not started |
| `reports/CYCLE_04.md` | this file | In progress |
| `reports/FINAL_RESEARCH_REPORT.md` | ADR-0006 §8 | Not started; full draft due 05:10:58Z |
| Installation guide | `docs/INSTALL.md`, ADR-0006 §6 | Written and checked (session 55). Sections 5 and 6 (the extension, the drill) were not run by any session |
| Release candidate | ADR-0006 §2 | HEAD at the code freeze (03:30:10Z), recorded with its SHA |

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
  - **The authors:** 8 launched in one message, done by 18:59:00Z, with EXP-0034's prompt plus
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
