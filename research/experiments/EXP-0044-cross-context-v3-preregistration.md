# EXP-0044 (pre-registration): `cross_context_v3`, 8 fresh held-out tasks for linker v2 and a second replication of EXP-0034

- Date: 2026-11-04, runner session 55, Cycle 4 research_planning. Plan: ADR-0006 §3, which is
  still **proposed**. This record follows it.
- **Go or no-go: go.** ADR-0006 §3 gives that decision to the research_planning session, with the
  authors to be launched by 19:45Z. Session 55 decided go at about 18:55Z, for three reasons:
  1. Linker v2 is to be built on EXP-0024's and EXP-0034's tasks, which have all been read
     (ADR-0006 §3). Without fresh tasks it would have no held-out test of any kind.
  2. The authors cost no experiment dollars, only subagent tokens: EXP-0034's 14 authors reported
     2,016,269. The run had used 1,068,534,294 of the 6B soft ceiling when this session started.
  3. Part of the test needs no model call. Q9c (the carried values of arms 3L and 3L2) gives a
     held-out result even if the model-call run is dropped for time; ADR-0006 §11 ranks
     `cross_context_v3` seventh of seven priorities.

  Go does not decide whether the model-call run happens. That depends on linker v2 reaching its
  batch and on the clock (the analysis plan §3 and §7).
- **Status (end of session 55), in order:**
  - **18:52:05Z to 18:53:17Z.** The start check, `python3 -m research.reproduce
    --require-committed`, exited 0. It printed 41 cases: 33 match, 6 needs local transcripts and 2
    not reproducible. Run-time inputs were 279 tree files opened by 33 runs, and uncommitted
    inputs 0.
  - **18:58:23Z.** The authoring materials and the analysis plan were frozen (hashes below). The
    authors' output folder `orchestrator/state/cc_v3/` was created empty by that command.
  - **18:59:00Z.** All 8 authors had been launched, by 8 calls sent in one message after the
    hashes. `ls orchestrator/state/cc_v3/` printed nothing at 18:59:00Z.
  - **19:00:58Z.** The plan review brief was hashed, and a fresh plan Reviewer was launched at
    about 19:01Z.
  - **19:12:49Z.** Amendment 1 closed two leak paths, before the first freeze.
  - **19:13Z to 19:17Z.** Seven tasks were accepted on their authors' first checker run and
    frozen as each author reported: H31, H32, H33, H34, H35, H37 and H38 (Authoring table).
  - **About 19:15Z.** The plan Reviewer reported 23 findings. Amendment 2 answers each, before
    any task text was read.
  - **Not yet done:** linker v2, the driver, the analysis code, the addendum, and every model
    call. No EXP-0044 model call has been made, and no session has read a v3 task's text.

## What later sessions do (the plan as amended)

1. **The merge is done** (session 55, 19:18:24Z). The file is
   `research/benchmarks/cross_context_v3/merged/heldout.json`, in `research/frozen.json`, so
   linker v2 may be frozen.
   - **Before the addendum, nothing but the freeze tool, the frozen check and the task check opens
     a v3 task file** (Amendment 2, P22).
   - Searches skip `research/benchmarks/cross_context_v3/` and never use a glob that matches its
     folder names, and each handoff says so (P6, Amendment 3).
2. **Linker v2 (ADR-0006 §3)** is built and measured only on EXP-0024's and EXP-0034's tasks.
   - Before its first measurement, its record fixes a size bound **in rendered characters**,
     per packet or on pooled sums (P3).
   - Its code review checks its source for words of the 8 domains (P21).
   - Its freeze record states `heldout.json`'s sha256, that its Developer read no v3 task and
     no author's reply, and that its searches skipped the v3 folder (P6, P7, P9, P22).
3. **The driver and the analysis code** (a new `exp_0044.py` reusing `exp_0034.py` by import)
   have the v2 arms switchable. They are written, tested on synthetic rows, reviewed by a fresh
   Reviewer, and registered by sha256 during implementation (P4, P14).
4. **The addendum** comes once linker v2 has reached `batch_passed`, and only once (P12, P23).
   If it is not recorded by 02:30:00Z on 2026-11-05, a dated note drops the v2 arms (P14).
5. **Then, in order:** one dev run on D11 and D12; the validity checks; the held-out senders and
   writers; the gold check and its verdicts; the receivers; and the analysis. All held-out calls
   finish by 03:30:10Z (P14). Each question is decided only when its rows exist (P16).

## Frozen before any author was launched (18:58:23Z)

Hashes from `python3 orchestrator/state/hashes.py` on the working tree at 18:58:23Z (the brief
generator printed the same brief hashes at 18:56Z):

| File | sha256 |
|---|---|
| `research/benchmarks/cross_context_v2.py` (EXP-0034's task check, unchanged) | `273dfbe64bb071f74dcf9a6310090cd42c6449d78eedfb2ad9f2f66156f3c886` |
| `research/benchmarks/cross_context.py` (v1's checker, called by the check) | `4c84949ca15db7b1e7535ea85fe88c36888cb41209cddac2d6a59e55869fa8c5` |
| `research/experiments/EXP-0034/author_brief_template.md` (EXP-0034's template, unchanged) | `ad23cb3dca7c454a6a0496fcb2405943577f8a464c62930d70c48c26f932bf79` |
| `research/experiments/exp_0044_briefs.py` (the plan, `PLAN`, and the brief generator) | `33f580b2a14eb28ef68d428c093167d83e2302f80f7308e6af86cea2dba3648a` |
| `tests/test_exp_0044_briefs.py` | `d4ca29aebe18fef848bcb082df8fd7fae4873c4c8fe4121cf63d62f8cfe14aa0` |
| `research/experiments/EXP-0044/analysis_plan.md` | `0caaeea7cde6b40dd2e228475d65e2fab1bcb4abffb832b0766b39a53080303e` |
| `research/experiments/EXP-0044/author_brief_H31.md` | `a51327617caac3a1e92256d93873a8fb30e2992925c088a340e8737b18d0e7d6` |
| `author_brief_H32.md` | `c4c7b4994cc45f8e982d49666aadded81696ca9aeba2082e2272e5af4b1f0b9c` |
| `author_brief_H33.md` | `f3b8095d09965768b12bf64113bfef234ca0410a13bd07ef2a8754102bf48417` |
| `author_brief_H34.md` | `42aa6124ffb1c961db960afce6359c10847e6761367383655e6e748c2d74fece` |
| `author_brief_H35.md` | `0ae12f3ec0f83a6a9919e9d888d7d8a7517e82c2bf34f73e2eee3e2f58fdf408` |
| `author_brief_H36.md` | `04a63c58d9a5931587cfe4ce6548c27d926deee99b52357f8db565cb98355e3d` |
| `author_brief_H37.md` | `036bee2d33adf8ed7daf5cab50e571e6d9932efe37a783803587a206751aab90` |
| `author_brief_H38.md` | `4597b839491dfc29d39e350a32f88b7220bb8307572527b3bf93edef7dd7f972` |

- **The template and the task check are EXP-0034's, unchanged** (ADR-0006 §3). Their sha256 equal
  `research/frozen.json`'s entries and EXP-0034's table. `exp_0044_briefs` refuses to write a
  brief if the template's sha256 differs. `tests/test_exp_0044_briefs.py` checks that hash against
  `research/frozen.json`, and checks that the committed briefs regenerate byte for byte. A brief
  differs from an EXP-0034 brief only in the four filled fields: the id, the output path, the
  domain and the artifact.
- **The plan:** 8 held-out domains, drafted in this session.
  - H31 milk-quality payments at a dairy cooperative (YAML);
  - H32 lift-ticket pricing at a ski resort (JSON);
  - H33 corrections and retractions at a regional newspaper (markdown document);
  - H34 noise and working-hour limits at a housing construction site (YAML);
  - H35 pet adoption screening at an animal shelter (markdown checklist);
  - H36 aid stations at a mountain trail race (JSON);
  - H37 call-centre service levels at an electricity supplier (YAML);
  - H38 germination testing at a national seed bank (JSON).

  None repeats a domain of Cycle 1's paired-handoff tasks, all of which are software work
  (billing proration, a mobile release, a data pipeline, SSO, a search reindex, alerting, a
  model rollout, autoscaling, accessibility). None repeats EXP-0024's 10 or EXP-0034's 14 either;
  the test checks ids and domain names against both task sets. Whether two domains are near
  neighbours is the Developer's judgement:
  - "seed bank" (H38) and "food bank" (H16) share a word, not a subject;
  - so do "service levels" (H37) and "subscription service" (H20);
  - H38's seed storage is cold, but its artifact is a germination test schedule, not
    temperature alerts as in EXP-0024's H02.
- **Formats:** 3 YAML, 3 JSON and 2 markdown, as v1's and v2's mix.
- **No dev tasks** are authored. The dev runs reuse EXP-0034's D11 and D12, which are development
  data already.
- **Authors' output:** `orchestrator/state/cc_v3/<ID>.json` (git-ignored). Each accepted file is
  frozen, when its author reports, by `python3 -m research.experiments.exp_0044_freeze --write
  --only <ID>`. That copies the file byte for byte to
  `research/benchmarks/cross_context_v3/tasks/<ID>.json` and prints counts only.
  `exp_0044_freeze` imports `exp_0034_freeze`'s `inspect` and `freeze` unchanged, and its tests
  are `tests/test_exp_0044_freeze.py`. Its sha256 at 19:00:58Z, before any task file existed,
  was `4791a68d6cc080a2336d011506e7e1b0c796aa1e99160f57f69f15fea5f45159`.

## The analysis plan (fixed at 18:58:23Z, before any author was launched)

- **File:** `research/experiments/EXP-0044/analysis_plan.md`, sha256
  `0caaeea7cde6b40dd2e228475d65e2fab1bcb4abffb832b0766b39a53080303e`.
- **No task existed then,** and no author had been launched. This order is EXP-0024's. EXP-0034
  hashed its plan 3 minutes after its launch, and stated that as a deviation.
- **What it fixes:**
  - the arms: 2, 3, 3L and 3S with linker v1, 3L2 and 3S2 with linker v2, and 5;
  - G0 only, with haiku deciding and sonnet as the second receiver;
  - checker v1 only, with no second scorer;
  - the USD 10 cap;
  - Q9, ADR-0006 §3's rule for linker v2 (arm 3S2 against arm 3S), with four conditions;
  - Q1r, Q5r and Q6r, EXP-0034's rules unchanged. Q5r and Q6r are decided on arm 3S2 when the
    v2 arms run, and on arm 3S otherwise;
  - Q9L and Q9c, reported and not deciding;
  - when linker v2 may join (an addendum once it is at `batch_passed`);
  - the time limits.
- **Amendments** are dated, give a reason, and are listed below. They close at the first
  held-out reading, the gold verdicts (EXP-0034's P1).

## Amendments

1. **Two leak paths closed before the first freeze** (2026-11-04, 19:12:49Z, session 55). No task
   had been frozen, and no task text had been read. The source is the plan Reviewer's running
   findings file, `orchestrator/state/s55_planrev.md`, read at about 19:11Z while it was still
   running. Its P6 and P8 could not wait for its final reply.
   - **P6: repository-wide searches would return held-out text.** The frozen task files will be
     committed under `research/benchmarks/cross_context_v3/`, so they will be in every later
     session's tree while linker v2 is built. A Grep over `research/` returns lines of committed
     task files.
     - **Fix:** `research/benchmarks/cross_context_v3/.ignore` holds `*` (sha256
       `cdbcae15105d6b781e620813c79c7e868740d4e9cc53ce6f5fcbbc12387adf4b`). ripgrep, and so the
       Grep tool, skips the folder by default. Git still tracks and commits the files, and the
       per-task hashes are unchanged.
     - **Rule:** every session until the gold verdicts says in its handoff that its searches left
       out that folder, and linker v2's freeze record says so too.
   - **P8: the freeze tool printed the check's issue lines.** Those lines can quote concept ids,
     referent ids and item names, which are held-out text. It ran on every planned task, so an
     unfinished file's issues would be printed too.
     - **Fix:** `exp_0044_freeze` now prints only the number of issues for a task that is not
       accepted. `--show-issues` prints the lines, and the record must say why it was used.
     - New sha256 `b6ddbcc06181ab6b15911365b8e7ff79d9efe93bb8f8952c11c977ba7969b1cd`
       (the 19:00:58Z version was `4791a68d…`). Its test is
       `test_a_task_the_check_rejects_is_not_frozen_and_its_issues_are_counted_not_shown`.
     - **The plan's §2 wording,** "the checker's output and counts", now reads "the checker's
       accepted or rejected state and counts".
   - **P7, adopted as practice from now on:** the authors' replies count as held-out text, since
     they may name checks. They are kept only in a git-ignored file
     (`orchestrator/state/s55/author_replies.md`). The record, the handoffs and the commit
     message give counts and accepted or rejected only. A generic issue may be recorded only as
     EXP-0034's Amendment 3 was, without task text.

2. **The plan Reviewer's findings P1 to P23** (2026-11-04, from 19:16Z, session 55; no task text
   read).
   - **Source.** A fresh general-purpose Reviewer, launched at about 19:01Z from
     `research/experiments/EXP-0044/plan_review_brief.md` (sha256 `a71bce33…`, hashed at 19:00:58Z).
     It reported at about 19:15Z, after 757.8 s, 74 tool uses and 161,573 tokens; the ledger misses
     them. It read nothing under `orchestrator/state/cc_v3/` or `research/benchmarks/cross_context_v3/`
     and no author's reply. It made no model calls, ran no harness or gates, started no subagents
     and edited no tracked file. Its findings file is committed as
     `research/experiments/EXP-0044/plan_review.md`.
   - **The findings:** 23 ids. By the file's headings, 7 are high (P1, P3, P6, P8, P13, P14,
     P22), 12 medium (P2, P4, P5, P7, P9, P11, P12, P15 to P18, P23), 3 low (P19 to P21), and P10
     was withdrawn: the task check does cover the work order (`work_order.py` lines 169 and 170).
     The Reviewer's own tally said 13 medium and 2 low.
   - **What the Developer knew when writing this.** It had read no task text. It had seen the
     authors' counts and, through the Agent tool, the replies of the six authors that had reported
     (Amendment 1, P7). Every point below is generic, about the plan and not about any task.
   - **Precedence.** Where this list and the plan file differ, this list holds.

   | Id | Handling |
   |---|---|
   | P1 (high) | **Adopted: Q9's condition 4 is decided on the packets,** as ADR-0006 §3 words it ("its packets … must keep out no fewer superseded or distractor values"). Per task, count the forbidden checks whose `any_of` patterns match the material the receiver gets after the message: for 3S2, and for 3S over the same sender workspace. It uses the same matching as `exp_0024_runs.carried` does for required checks. The pooled count for 3S2 must be no more than 3S's. Haiku's artifact count is reported beside it (P2) and does not decide. |
   | P2 | **Adopted for the reported artifact count.** It is taken over (task, repeat) pairs where both arms have a called, non-error row. Missing-material rows are left out (3S and 3S2 share the sender), and every forbidden check counts, with no gold filter. The registered analysis code names the function. |
   | P3 (high) | **Adopted: the size measure is fixed now.** It is the rendered characters of the material the receiver gets after the message, per task, for 3S2 against 3S over the same sender workspace. Linker v2's record must state its bound in these units, per packet or on pooled sums, before linker v2's first measurement. Condition 3 holds if that bound holds on every compared task (per-packet form) or on the pooled sums (pooled form). If no bound in these units was fixed before linker v2's first measurement, condition 3 fails. The addendum may only quote the bound. |
   | P4 | **Adopted.** §7's order is now: 3, the driver and the analysis code, written and tested on synthetic rows; 4, the addendum, or a dated note that the v2 arms will not run; 5, one dev run and a pipeline review; 5a, the driver and the analysis code registered by sha256 after any dev fix, before step 6. Without the v2 arms, the dev run has 5 arms and 20 calls. |
   | P5 | **Adopted.** §8 is split. At step 6: the task check, the oracle and null scores, arm 2 holding every required value, and arm 3's carried share. After step 7 and before step 8: arm 3S's and 3S2's acceptance and counts, and arm 5's acceptance and word counts, as per-task totals (P17). |
   | P6 (high) | Applied in Amendment 1 (the `.ignore` file). |
   | P7 | Applied in Amendment 1 (the replies are held-out text). |
   | P8 (high) | Applied in Amendment 1: issue text is never printed by default. **Not applied:** "inspect only the `--only` ids". The tool still inspects every planned task, but prints only counts, plus the issue count for a task that is not accepted; counts are not task text. No issue text has been seen: before the fix, the tool had never run on an author's file. |
   | P9 | **Adopted: the merge time is fixed.** `heldout.json` is merged as soon as all 8 tasks are frozen, or at 22:00Z on 2026-11-04 at the latest, with `--allow-missing`. A task accepted after the merge is left out and recorded. Linker v2 is frozen only after the merge, and its record states the merged sha256 and task count. |
   | P10 | Withdrawn by the Reviewer. The plan's sentence about the work order stands. |
   | P11 | **Adopted.** For EXP-0044, the pinned files are EXP-0034's P6 list without Q4's three (`tbs/model_elicitor.py`, `tbs/elicitation.py`, `tbs/candidates/elicitation_det_v2.py`), plus linker v2 at the addendum's sha256. The four pinned files missing from `research/frozen.json` (`tbs/packet02.py`, `tbs/resolver.py`, `tbs/canonical.py`, `research/benchmarks/paired_handoff.py`) are added to it now, with EXP-0034's record as the record that states their hashes. |
   | P12 | **Adopted.** The driver reads linker v2's expected sha256 from the addendum's committed entry: the pool entry that records `preregistered` and cites this record. It refuses the v2 arms unless linker v2's file has that sha256 and its pool history shows `batch_passed` at it. The plan's "is at `batch_passed`" now reads "has reached `batch_passed`". |
   | P13 (high) | **Adopted.** Condition 1 holds if and only if `not at_least(success_3S, success_3S2)`, that is, 3S2's success minus 3S's is greater than `EPS`. A difference within `EPS` is "not better". Reported, not deciding: the number of tasks whose 3S2 and 3S packets are byte-identical, and conditions 1 and 2 on the tasks where they differ. |
   | P14 (high) | **Adopted.** (a) As ADR-0006 §11 places them, the held-out model calls stay inside testing_verification and must finish by 03:30:10Z on 2026-11-05. The plan's 05:10:58Z is withdrawn. (b) A cut-off: if the addendum is not recorded by 02:30:00Z on 2026-11-05, the dated no-v2 note is written and v3 runs without 3L2 and 3S2. (c) The driver and the analysis code are written, reviewed and registered during implementation, with the v2 arms switchable, so step 3 does not wait for linker v2. |
   | P15 | **Adopted, with one change.** Q5r and Q6r, the replication, are always decided on arm 3S. Q5v2 and Q6v2 are new tests, not replications. They are decided on arm 3S2 if and only if the addendum is recorded. If 3S2's haiku rows are then incomplete, Q5v2 and Q6v2 are not decided, with no fallback to 3S. EXP-0034's P4 (a missing arm is scored as every required check failed) applies to 3S2 as to 3S. **Reason for the change:** ADR-0006 §3 asks both for Q5 and Q6 "with v2 in place of v1" and for "a second replication of EXP-0034's Q1, Q5 and Q6". Deciding both, each on its own arm, keeps both, and no arm is chosen after the data. |
   | P16 | **Adopted: each question names the rows it needs,** and it is decided only when all of them exist, the gold verdicts included. "Phase" in §7 now means these sets. The sets: <br>- Q9: haiku 3S2 and 3S; <br>- Q9L: haiku 3L2 and 3L; <br>- Q1r: haiku 2 and 3; <br>- Q1s: sonnet 2 and 3; <br>- Q5r: haiku 2 and 3S, with the sender records; <br>- Q5v2: haiku 2 and 3S2, with the sender records; <br>- Q6r: haiku 3S and 5, with the sender and writer records; <br>- Q6v2: haiku 3S2 and 5, with the sender and writer records. |
   | P17 | **Adopted.** Before the gold verdicts, the carried counts of arms 3, 3S and 3S2 are recorded only as per-task totals, by a script that prints no check id. The kept-or-dropped reader sees only the check, the two gold artifacts and the reference artifact, and states that it saw no per-check carried list. |
   | P18 | **Adopted.** Added to "Stated before any data": condition 4 is expected to bind if linker v2 links more concepts. The authors' definitions state history ("changed from …"), and v1's forbidden patterns count mentions, not uses (EXP-0032). Reported beside it, not deciding: the artifact count (P2), and the forbidden failures on rows where the same item's required check passed. Added to §10: there is no held-out mislink measure (no labeller). |
   | P19 (low) | **Adopted.** A verdict decides if `compare(...)['tasks'] >= 7` for its two arms. The v3 analysis sets its own constants (`MIN_TASKS` 7, seed 44, its arm order and arm lists), with tests for 7 and for 6 tasks. |
   | P20 (low) | **Adopted.** What carries over from EXP-0034 (that record's numbering): <br>- **Does not carry over:** its P6's Q4 pins (P11 above); its P12 as worded (the opus-only reading of Q1s stays reported); its P14's order (replaced by §7 as amended: no elicitors, no labeller); its P18; its P19's net ratio (no arm 1); its P20 (the prompt strings are EXP-0034's, frozen, and are not changed); its P24's projection; its §8 (the labeller); its Q4. <br>- **Carries over with 3L2 and 3S2 added:** its P4, P9 (seed 44), P10, P16, P17 and P22. <br>- **Carries over unchanged:** its P1, P2, P3, P5, P7, P8, P11, P13, P15, P21 and P23, its P25 (as 7 of 8), and its Amendments 1, 3 and 4. |
   | P21 (low) | **Adopted.** Linker v2's code review checks its source for words specific to the 8 domains. §10 states that the domains were known to the Developer (`exp_0044_briefs.PLAN`). |
   | P22 (high) | **Adopted.** Until the addendum, or the no-v2 note, only `exp_0044_freeze`, `python3 -m research.frozen check` (and the unit tests that run it) and the task check may open v3 task files. No linker, closure, renderer, carried count or driver code runs on them before then. Linker v2's freeze record states this, and the driver refuses to build v2 material before the addendum is recorded. |
   | P23 | **Adopted: one addendum only.** A defect found in linker v2 after the addendum is reported. The v2 arms then run as frozen, or are dropped by a dated note before any v3 model call. They are never replaced by another version. |

3. **The merged file moved into an ignored subfolder** (2026-11-04, 19:25:43Z, session 55; nothing
   committed yet, and no task text read). The session checked its own claim that searches skip
   the v3 folder, using count-only searches, so no content was shown.
   - **The leak.** The Grep tool's `glob` parameter (ripgrep's `-g`) overrides ignore rules for
     the files it names. A search of `research/benchmarks/` with the glob `*.json` returned
     `cross_context_v3/heldout.json`. It did not return the files in `cross_context_v3/tasks/`,
     because ripgrep does not enter an ignored folder for a glob that names only files.
   - **Fix.** The merged file moved, byte for byte, to
     `research/benchmarks/cross_context_v3/merged/heldout.json` (same sha256 `915f30f9…`).
     - `research/frozen.json`'s entry and `tests/test_frozen_registry.py` name the new path.
     - `exp_0044_freeze --merge` now writes there (sha256
       `a2340367aea4c5c6765df636d143c181c44e88b4d0f202d6ab6b9ae39c70598a`; its tests check the
       path).
     - The plan's §2 path `research/benchmarks/cross_context_v3/heldout.json` now reads
       `research/benchmarks/cross_context_v3/merged/heldout.json`.
   - **Checked after the move.** Searches of `research/` with the globs `*.json` and `**/*.json`
     return no v3 file.
   - **What remains.** A glob that also matches folder names, such as `*`, still enters both
     subfolders, so every v3 file is returned.
     - **Rule:** before the gold verdicts, no search over a folder that contains
       `research/benchmarks/cross_context_v3/` uses such a glob.
     - To search everything, use the negated glob `!**/cross_context_v3/**`. Checked: it
       returned v1's and v2's files and no v3 file.
     - Glob, the file-name search, still lists v3 file names. They are ids, not task text.

## Deviations from EXP-0034's authoring, stated now

1. **The launch prompt adds one line, "Do not start subagents."** In Cycle 3, Reviewers started
   read-only subagents of their own (session 53). A nested subagent is not bound by the author's
   rule to open no other file. Otherwise the prompt is EXP-0034's, with the new paths and a
   19:50Z deadline.
2. **No dev tasks** are authored (above).
3. **The plan was hashed before the launch** (above).

## Authoring (real)

- **Launch.** 8 fresh general-purpose subagents (default model), in the background, one per
  brief. The 8 launch calls were sent in one message after the 18:58:23Z hashes, and had returned
  by 18:59:00Z.
- **The exact prompt,** shown for H31; the others differ only in the id:

  > You are a task author for a research benchmark. Your complete instructions are in one file:
  > research/experiments/EXP-0044/author_brief_H31.md (relative to the current working
  > directory). Read it first and follow it exactly.
  >
  > Rules that matter most:
  > - Open no file other than that brief and your own output file,
  >   orchestrator/state/cc_v3/H31.json. Do not read any other repository file, including the
  >   checker's source code.
  > - Your only shell commands are the checker named in the brief, run exactly as the brief
  >   writes it on your own output file, and date -u +%H:%M:%SZ to check the time. Run each as a
  >   single command, with nothing before or after it.
  > - Create the output file with your file-writing tool, then run the checker and fix what it
  >   reports until it exits 0 with "ok": true.
  > - Do not start subagents.
  > - Deadline: reply by 19:50Z. If the checker has not accepted your file by then, reply anyway
  >   and say what it still reports.
  >
  > When the checker accepts your file, reply with a short summary: the counts (documents,
  > context words, concepts, defined referents, gaps, checks), and any check or pattern you are
  > unsure of. Do not paste the task content into your reply.

**Outcomes.** Each row is added when its author reports. "Session check" is
`python3 -m research.experiments.exp_0044_freeze --write --only <ID>`, which prints counts only:
the Developer does not read the task. The tokens, tool uses and seconds come from the Agent
tool's completion report; the ledger misses them.

| Task | Reported | Seconds | Tool uses | Tokens | Author's checker runs | Session check: docs, words, concepts, defined, gaps, checks, message and work-order words | Frozen sha256 |
|---|---|---|---|---|---|---|---|
| H35 | ~19:13Z | 848.5 | 5 | 127,512 | accepted on the first run | 3, 1,930, 24, 5, 1, 9 (5 required, 4 forbidden), 67, 24 | `1d186969e173f6174efed9c32ecfcd653fb05369a9206743884311aa563c8800` |
| H31 | ~19:13Z | 864.6 | 5 | 129,506 | accepted on the first run | 3, 1,902, 24, 5, 2, 15 (10 required, 5 forbidden), 71, 23 | `4765e378b453080606dd3da284c8a6b9b6df513b9c1b103e2623d0efc4ae863b` |
| H37 | ~19:14Z | 890.3 | 4 | 133,592 | accepted on the first run | 4, 1,908, 23, 5, 2, 11 (7 required, 4 forbidden), 69, 17 | `38e10830d59e767503c184ecd619c1d953a21ddaad3f7c869039c6b38d68d75a` |
| H33 | ~19:15Z | 951.2 | 6 | 140,671 | accepted on the first run | 3, 1,913, 29, 5, 2, 12 (7 required, 5 forbidden), 68, 20 | `ea3379a65aa75fd760bcde6c33f3be57cbb5d224709d06a8c91378ebbe7f9ce1` |
| H34 | ~19:15Z | 971.1 | 5 | 142,467 | accepted on the first run | 3, 1,902, 24, 5, 2, 12 (8 required, 4 forbidden), 72, 34 | `e9708627d72d472ac6869ae7dfdab13f6dd337119b55614d4b1d60107263fda6` |
| H32 | ~19:16Z | 1,008.5 | 4 | 144,650 | accepted on the first run | 4, 1,907, 25, 5, 2, 13 (6 required, 7 forbidden), 60, 34 | `c532212549d2bbadb937ee89ac2ab64afb5885cae84859f518e425ac5f1f2869` |
| H38 | ~19:17Z | 1,068.8 | 5 | 154,597 | accepted on the first run | 4, 1,960, 26, 5, 2, 13 (8 required, 5 forbidden), 76, 35 | `76747b763e77ca0eced621707cc6b539c3068c4ba1240949deef48c0c8ab007c` |
| H36 | ~19:18Z | 1,154.0 | 6 | 156,770 | the first run failed (its reference artifact's `UNRESOLVED:` lines were inside a JSON array, so they were not flag lines: EXP-0034's D12 and H13 issue, which its Amendment 3 covers); the second passed | 4, 1,894, 20, 5, 2, 17 (11 required, 6 forbidden), 68, 20 | `6553f44c2f7b0ad9ec490210ae5b12e047b7d40d5c5341ebb8a7d81e3bf5ac7c` |

**All 8 accepted and frozen by 19:18:24Z,** 19 minutes after the launch. The authors' times run
from 848.5 to 1,154.0 s, and their tokens add up to 1,129,765. Seven were accepted on their first
checker run. The session read no task text: only the counts above, and the replies (Amendment 1,
P7), which are not quoted here.

**The merged file** (Amendment 2, P9: merged as soon as all 8 were frozen), built by
`python3 -m research.experiments.exp_0044_freeze --merge` at 19:18:24Z from the frozen per-task
files, in plan order:

| File | Tasks | sha256 |
|---|---|---|
| `research/benchmarks/cross_context_v3/merged/heldout.json` (moved there from `cross_context_v3/` at 19:25:43Z, Amendment 3) | H31 to H38 | `915f30f9aa0cd70d01f38f0385d5e3c3394166166337d98ffa2d08a4f35696d0` |

`python3 -m research.benchmarks.cross_context_v2 --tasks research/benchmarks/cross_context_v3/heldout.json --check`
(run before the move)
prints `"ok": true` with 8 tasks and 0 issues. That was read as counts only, through a
`python3 -c` that printed the task count, `ok` and the number of issues. The file is 265,881
bytes, under the `file_size` gate's 1,000,000. The 8 per-task files and `heldout.json` are in
`research/frozen.json`. **Linker v2 may now be frozen** (ADR-0006 §3; P9), but no code may open
these files before the addendum (P22).
