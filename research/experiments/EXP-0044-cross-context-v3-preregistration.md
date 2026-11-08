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
- **Status (session 58, 2026-11-04):**
  - Linker v2 was built and frozen by session 57 (EXP-0045). It reached `batch_passed` at
    20:51:38Z, when REV-0009's committed batch passed on its first run.
  - Amendment 4, the addendum, was written from 20:53:37Z, and the pool step `preregistered`
    follows it.
  - The driver and the analysis code were written, tested on stand-in rows and reviewed (see
    "The driver and the analysis code" at the end). They are not registered yet.
  - **Not yet done:** the dev run, its pipeline review, the registration (step 5a), and every
    model call. No EXP-0044 model call has been made, and no session has read a v3 task's text.
- **Status (session 59, 2026-11-04, from 21:37:30Z):**
  - The dev run (step 5) on D11 and D12 ran from 21:39:51Z to 21:41:57Z: 32 calls, USD 0.814559,
    no error (see "The dev run (step 5; session 59)" at the end).
  - Its pipeline review: see that section.
  - No held-out model call has been made, and no session has read a v3 task's text.
- **Status (session 63, 2026-11-05): run and analysed.**
  - **The run.** The held-out chain ran from 01:27:46Z to 01:41:22Z: 264 calls, USD 5.702681, and
    USD 6.51724 in all of the USD 10 cap.
  - **The gold verdict.** No check was suspect, so amendments closed at 01:30:57Z.
  - **The verdicts.** Q9 is not better: the size bound and the forbidden values in the packets
    fail. Q1r is no, on tokens only. Q5r and Q5v2 are no. Q6r and Q6v2 are not matched. See
    "Results: the registered verdicts" at the end.
  - **The refusals.** 5 haiku rows on H38 were refused by the API's usage policy (`[bio]`), and
    left out as EXP-0034's rule says.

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

4. **The linker v2 addendum: linker v2 joins as arms 3L2 and 3S2** (2026-11-04, written from
   20:53:37Z by runner session 58; the one addendum of §3, P12 and P23). It is recorded before any
   EXP-0044 model call and before the 02:30:00Z cut-off (P14). No task text was read.
   - **Linker v2 has reached `batch_passed`.** The pool entry `linker_v2` took that step at
     20:51:38Z (`research/candidates/pool.json`). It rests on REV-0009's held-back batch, in the
     committed tier:
     - the batch `research/review/batches/REV-0009-linker-v2.json` (sha256 `688d72dedab1…`) was
       added in commit `fa72285eb9daf05d077dcde660d142aa2b5a3c50` (20:49:02Z) and not opened
       before its first run;
     - its first run, at 20:51:02Z with the registered command, **passed** its brief's rule:
       38 of 38 items valid (22 spec, 16 meaning); spec misses 0, leaks 0, faults 0; over the
       meaning items, correct links 27 against linker v1's 16, and wrong links 5 against v1's 24;
     - record `research/review/records/REV-0009.json`, result
       `research/review/batches/REV-0009-result.json`.
   - **The linker, by sha256** (EXP-0045 §2):
     - `tbs/candidates/linker_v2.py`, version `linker-v2`:
       `1b2dfc92bc384a11522b5fdcd31921a7b892fcb77973ab26dd47c1ec2f20851d`;
     - its compile function, `tbs/candidates/packet02_linker_v2.py`:
       `91718f184b4b33b3ff85de448a49579e26d98ce2be398a1979c29e5de022f32d`;
     - the control, linker v1, `tbs/linker.py`: `6a908ca13fc337e4448c5e0b51a0739fad0f68fd6038994aef4fd9e66e4e7f2d`
       (EXP-0034's pin, unchanged).
   - **What the arms compile.** Arm 3S2 is `packet02_linker_v2.compile_message(message,
     Unit(workspace))` over the same sender workspace as arm 3S, which is
     `packet02.compile_message(message, Unit(workspace))` (`exp_0034.packet_3s`). Arm 3L2 is the
     same call over the author's workspace, as arm 3L. Both are rendered by the frozen
     `packet02.render_markdown`, with `packet02.build`'s default options. The driver pins both
     files above, besides P11's list.
   - **The size bound, quoted unchanged from EXP-0045 §1.** It was fixed at 20:14:29Z, before
     linker v2's first measurement. The byte copy is `research/experiments/EXP-0045/record_at_bound.md`,
     sha256 `79f939b2d90ff9e4a4faf79fa9c7ebbbb91eacf320d63f961061b67fc9d4ba01`.

     > `chars(L, W)` is `len(packet02.render_markdown(doc))` for that packet, in code points. For a
     > set of tasks, the pooled size is the sum of `chars` over its tasks. **Linker v2 is within
     > the bound on a set of tasks when its pooled size is at most 1.25 times linker v1's pooled
     > size over the same tasks and the same workspaces:**
     >
     >     sum over tasks of chars(v2, W_t)  <=  1.25 x  sum over tasks of chars(v1, W_t)
     >
     > […two bullets on why the bound is pooled and why the factor is 1.25 are left out here…]
     >
     > **On EXP-0044's packets (for the addendum to restate):** Q9's condition 3 holds when arm
     > 3S2's pooled rendered characters over the 8 held-out tasks are at most 1.25 times arm 3S's,
     > both over the same sender workspaces (one per task); Q9L uses arms 3L2 and 3L over the
     > authors' workspaces. Each packet is rendered once per task (the material is the same for
     > every receiver and repeat), so repeats do not weight the sum.

     This is the pooled form of P3. The addendum quotes the bound and adds nothing to it. A task
     with no accepted sender workspace has no packet for either arm, since 3S and 3S2 share the
     sender. The registered analysis code states how it sums then. That code is fixed before any
     held-out call (step 5a).
   - **Known before any data: REV-0008's findings stand, unfixed.** The code review
     (`research/review/records/REV-0008.json`; EXP-0045 §5) made 11 findings, all reproduced.
     Two are high: F1, a possessive modifier becomes a whole head, and F2, heads take in verbs, so
     a concept named whole in the tail is not linked. F11 has the same cause as F2. These change
     links on ordinary prose, so held-out messages may meet them. The batch tested the docstring
     and 16 realistic requests, and it does not retire them. By P23, a defect found after this
     addendum is reported. The v2 arms then run as frozen, or a dated note drops them before any
     v3 model call. They are never replaced by another version.
   - **The order, stated (P4).** P4 numbers the driver and the analysis code (step 3) before this
     addendum (step 4). This addendum comes first. Linker v2 reached `batch_passed` in this
     session, and nothing in the addendum depends on the driver. P14(c) also says step 3 does not
     wait for linker v2. P4's point still holds: the one dev run comes after this addendum, and
     registration comes after the dev run. No EXP-0044 dev or held-out call has been made.
   - **The pool step `preregistered`** follows and cites this record. P12's driver reads linker
     v2's expected sha256 from it, and refuses the v2 arms unless the file has that hash and the
     history has reached `batch_passed` at it.
   - **Blindness (P6, P7, P21, P22).** The Developer who wrote this addendum (session 58) has read
     no v3 task and no author's reply. It has run nothing on v3 task files, and every search
     skipped the v3 folder. It has read this record's list of the 8 domains, which is not task
     text (P21). P22's limit ends with this addendum. The plan's steps that open v3 task files run
     in their order, and the first is step 6, after the driver is registered (step 5a). Before the
     gold verdicts, no session reads their text (§2 of the plan).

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

## The driver and the analysis code (step 3; session 58, not yet registered)

Written by runner session 58 after Amendment 4 and before any EXP-0044 model call. No v3 task
text was read, and no code ran on a v3 task file. The tests use EXP-0024's dev tasks as
stand-ins. The only v3 file they touch is `heldout.json`, which is hashed, not loaded.

- **The driver,** `research/experiments/exp_0044.py`, with `tests/test_exp_0044_driver.py`.
  It reuses EXP-0034's frozen driver by import.
  - Arms: 2, 3, 3L, 3S, 3L2, 3S2 and 5, in the order 2, 3, 3S2, 3S, 5, 3L2, 3L within each
    receiver, haiku first.
  - The cap is USD 10. Dev runs on D11 and D12; held-out runs on `merged/heldout.json`.
  - Linker v2's arms run only through P12's check, which now also pins the addendum's hash.
    They run with `v2=False` only after a dated no-v2 note.
  - The pins are P11's list, the reused modules, and the four modules `packet02` builds the
    material with.
  - It enforces the order of steps 6 to 9. `validity` and `material` print counts only.
  - Every held-out phase and command refuses until this record states the driver's and the
    analysis code's sha256 (step 5a). **So neither sha256 is written into this record before
    the registration itself.** Review-time hashes are kept in `EXP-0044/driver_review.md`.
- **The driver review** (`EXP-0044/driver_review.md`). A fresh Reviewer worked from
  `EXP-0044/driver_review_brief.md` and reported 9 findings: D1 and D2 high, D3 to D5 medium,
  D6 to D9 low.
  - D1: `worksheet` printed every held-out required check before the gold run.
  - D2: a mixed task list skipped every held-out gate.
  - D1 to D8 are fixed in version 2, each with a regression test (39 tests). D9 (one process
    per output folder, inherited) is stated, not changed.
- **The analysis code,** `research/experiments/exp_0044_analysis.py`, with
  `tests/test_exp_0044_analysis.py` (20 tests). It is one file, the questions and the assembly,
  and it reuses EXP-0034's frozen analysis by import.
  - Q9 and Q9L take the four conditions of P1, P3 and P13, with condition 3 pooled at 1.25 as
    Amendment 4 quotes it.
  - Q1r and Q1s, Q5r and Q5v2, Q6r and Q6v2 follow P15. With arm 3S, the tests check that they
    give EXP-0034's values.
  - P2, P13 and P18 are reported, as is Q9c.
  - MIN_TASKS is 7 and the seed 44 (P19). Each question is decided only when its own rows are
    complete (P16).
  - **How condition 3 sums when a task has no sender workspace:** over the tasks where both arms
    have a packet. 3S and 3S2 share the sender, so that is the same set for both. Amendment 4
    left this to this code.
- **Its review** (`EXP-0044/analysis_review.md`). A second fresh Reviewer worked from
  `EXP-0044/analysis_review_brief.md`, with a 21:42Z deadline, and reported 12 findings: A1, A2
  and A8 medium, the rest low. It found the four Q9 conditions, P15's parameterisation and P16's
  gating correct, and D1 to D8 fixed, with A9 and A10 as side effects.
  - A8: before the gold runs, the report listed every required check as `task:check`.
  - A1: `--no-v2` was not tied to the record.
  - A2: a later pool step made the report raise.
  - A1 to A4, A6 to A8, A11 and A12 are fixed in version 2 (33 tests).
- **Stated now, before any data, and not changed:**
  - **A5.** Q9's conditions 3 and 4 have no minimum number of tasks with packets. They sum over
    the tasks where both arms have one. The 7-task rule (P19) counts tasks with missing
    material, which are scored as every required check failed.
  - **A9.** A no-v2 note after the dev run leaves the held-out phase refused. P23 allows the note
    only before any v3 model call, and P4 counts the dev calls as v3 model calls.
  - **A10.** `tbs/__init__.py` loads `tbs/elicitation.py`, `workspace.py` and `composer.py`,
    which are not pinned. The arms' code path calls none of them.
- **Still to do, in the plan's order:**
  1. the dev run on D11 and D12 (step 5): 4 material calls and 28 receiver calls, or EXP-0034's
     committed dev material reused, with the record saying which;
  2. a pipeline review of that run;
  3. any fix;
  4. registration (step 5a): both sha256 written here, before step 6.

## The dev run (step 5; session 59, 21:39:51Z to 21:41:57Z; dev tasks only)

Runner session 59, Cycle 4 implementation. **Fresh dev material was made:** EXP-0034's committed
dev senders and writers were not reused. The driver was at `26691773b317…` (session 58's version
2, unchanged; the full sha256 is written here only at the registration). `claude --version`
printed `2.1.317 (Claude Code)`. `tbs.__version__` was moved to `0.2.0rc1` before the run (by
21:39:32Z), so the dev run and the held-out run import the same `tbs/__init__.py` (A10).

**Before the run** (21:39:32Z): `python3 -m research.experiments.exp_0044 pins` printed
`"problems": []` and the two registration problems (neither sha256 stated yet), as expected.

**The commands, in this order** (one background chain, each step's output and an exit marker
appended to a log, kept as `research/experiments/EXP-0044/runs/dev_run_log.txt`):

    python3 -u -m research.experiments.exp_0044 run --phase senders --set dev     21:39:51Z, exit 0
    python3 -u -m research.experiments.exp_0044 run --phase writers --set dev     21:40:43Z, exit 0
    python3 -u -m research.experiments.exp_0044 run --phase dev                   21:41:00Z, exit 0
    python3 -u -m research.experiments.exp_0044 material --set dev                21:41:57Z, exit 0
    python3 -u -m research.experiments.exp_0044 validity --set dev                21:41:57Z, exit 0

Then `python3 -m research.experiments.exp_0044_dev > research/experiments/EXP-0044/dev_summary.json`.
That is a new deterministic summary, `research/experiments/exp_0044_dev.py`, tested by
`tests/test_exp_0044_dev.py`, which also pins the numbers below. Like EXP-0034's summary, it
runs the registered analysis functions on the dev rows, with every required check counted and
the ids renamed `H…`. That is the plan's test of the analysis code on the dev run. **Dev is never
pooled, and nothing below decides anything** (2 tasks, fewer than `MIN_TASKS`).

**Calls and costs.** 32 calls, 0 errors, 0 reruns for another model, 0 missing material, 0
skipped. Every call reported the model it was given. `runs/spend.json` has cap USD 10 and 6
entries, totalling USD 0.814559; the rows of the records add up to USD 0.814558 (the entries are
rounded to 6 places). `python3 -m research.experiments.call_costs` reports EXP-0044 as 32 calls, 0
errors, 99,393 input and 63,125 output tokens, USD 0.81, and its audit is clean.

| Call | D11 | D12 |
|---|---|---|
| Sender (opus) | accepted on the first call: 25 objects, 25 concepts, nothing dropped; 52.5 s; 5,051 in, 7,214 out; USD 0.1847 | accepted on the first call: 24 of 24; 47.9 s; 4,821 in, 6,402 out; USD 0.1666 |
| Writer (opus) | accepted: 531 words, B = 520; 14.7 s; USD 0.0718 | accepted: 538 words, B = 485; 16.2 s; USD 0.0715 |
| Arm 3S packet (linker v1) | 5 concepts, 6 mentions, 4,577 characters; carries 4 of 8 required values | 9 concepts, 2 mentions, 6,752 characters; 6 of 6 |
| Arm 3S2 packet (linker v2, same workspace) | 7 concepts, 2 mentions, 5,162 characters; 8 of 8 | 12 concepts, 0 mentions, 8,553 characters; 6 of 6 |
| Arms 3L and 3L2 (author's workspace) | 2,796 and 2,997 characters; 1 and 3 of 8 | 3,483 and 3,619; 4 and 4 of 6 |
| Arm 5 digest | carries 8 of 8 | 6 of 6 |
| Arms 2 and 3 carry | 7 and 7 of 8 | 4 and 4 of 6 |

`validity --set dev`: on both tasks the task check has no issue, the oracle and null scores are
as they must be, no required value is in the message or the work order, arm 2 holds every
required value except the derived ones (D11 1, D12 2) and every derived input, and arm 3 carries
7 of 8 and 4 of 6.

Required checks passed, one run per cell (dev; for the pipeline only):

| Task | Receiver | 2 | 3 | 3S2 | 3S | 5 | 3L2 | 3L |
|---|---|---|---|---|---|---|---|---|
| D11 | haiku | 8/8 | 8/8 | 8/8 | 3/8 | 8/8 | 4/8 | 2/8 |
| D11 | sonnet | 8/8 | 8/8 | 8/8 | 3/8 | 8/8 | 4/8 | 2/8 |
| D12 | haiku | 5/6 | 3/6 | 5/6 | 5/6 | 3/6 | 5/6 | 4/6 |
| D12 | sonnet | 6/6 | 6/6 | 4/6 | 5/6 | 4/6 | 4/6 | 5/6 |

Mean receiver input tokens (haiku): arm 2 4,770.5; arm 3 2,163; arm 3S2 3,539.5; arm 3S 3,061;
arm 5 2,134.5; arm 3L2 2,240; arm 3L 2,161.

**The analysis functions on the dev rows** (`dev_summary.json`, `analysis_check`) ran without
error, with no missing job for any question. On dev only:
- **Q9 (haiku):** 3S2 0.929 against 3S 0.571. Conditions 1 to 3 hold: the size ratio is 13,715
  over 11,329 characters, 1.211, within 1.25. **Condition 4 fails:** 3S2's packets match 11
  forbidden checks' patterns against 3S's 6. P18 stated this before any data: v2 links more
  concepts, whose definitions state history. On haiku's artifacts, 3S2 kept out 11 of 14
  forbidden values and 3S 14 of 14. All 3 of 3S2's forbidden failures are on rows where a
  required check of the same item passed (P18's reported count).
- **Q9L (haiku):** 3L2 0.643 against 3L 0.429; size ratio 1.054; condition 4 fails, 10 against 8.
- Q1 (haiku): arm 3 0.786 against arm 2 0.929, token ratio 0.453. Q5r and Q5v2 fail the token
  condition (with M = 10, arm 3S's cost is 4,235 tokens and arm 3S2's 4,714, against arm 2's
  4,770.5). Q6r is not matched (3S 0.571, arm 5 0.786), and neither is Q6v2 (3S2 0.929).

Sonnet's values are in the summary file.

**The pipeline review** (step 5) is recorded in `research/experiments/EXP-0044/pipeline_review.md`.
- A fresh Reviewer was launched at about 21:42:20Z from `EXP-0044/pipeline_review_brief.md`
  (sha256 `a4ba36f6b503…`, hashed at 21:42:13Z), with a 22:08Z deadline and told to skip this
  section. It reported at about 21:52Z: 575.9 s, 59 tool uses, 193,969 tokens. The ledger misses
  these.
- **It found nothing high:** no wrong material, prompt or arm, no cap breach, no wrong score, and
  no held-out text in the counts files. It rebuilt all 28 prompts (keys and characters match),
  found 0 rescore mismatches, and found that the spend file adds up.
- **Six findings.**
  - **V2 (medium) is fixed.** A call's error string can hold up to 300 characters of a reply
    (`paired_handoff.py:317`), and `exp_0024_runs.py:226` logs it. In the gold run (step 8),
    before the verdicts, the session could then have read held-out text in the log. The fix is
    in driver version 3: held-out phases log the error by its length only (`quiet_errors`). It
    has two regression tests; the driver's tests are now 41.
  - **V1, V3, V5 and V6 (low) are stated, not changed:**
    - V1: the reused analysis counts `H` tasks only, so the dev summary relabels the dev rows.
    - V3: the held-out gate does not check which driver version made the dev chunks. The dev run
      used version 2; version 3 changes only the held-out log.
    - V5: the rows store the prompt's length, not its hash.
    - V6: `attempts` allows up to 4 calls per sender or writer task, where plan §7 counts one
      retry. The Reviewer projects about USD 6.58 for the whole run at dev prices, and about USD
      8.56 with one retry per sender and writer.
  - **V4 (low) is reported under P23.** Linker v2 makes visible mistakes on the dev tasks, which
    raise D11's forbidden matches. It runs as frozen.

## Registration (step 5a; session 59, 2026-11-04, 21:54:31Z)

Registered at 2026-11-04T21:54:31Z by runner session 59, in Cycle 4 implementation. This is after
the one dev run, its pipeline review and the V2 fix, and before step 6 and any held-out call. The
sha256 were printed by `python3 orchestrator/state/hashes.py` at 21:54:31Z.

| File | Version | sha256 |
|---|---|---|
| `research/experiments/exp_0044.py` (the driver) | 3: version 2 and the V2 fix | `90cfb5ab014ed8b9a3e62f9d091c2917c45025fe665d1e371a766a34fd172852` |
| `research/experiments/exp_0044_analysis.py` (the analysis code) | 2, unchanged since session 58 | `ba0be90213840ec6ca6c806343f1f1c31b1d987515ca05192bd009e49392d46e` |

- **Their tests, for reference** (not registered):
  - `tests/test_exp_0044_driver.py`, 41 tests: `ecd3aee8759be3c28b3c64cc746d7b5bc36b7cf3cfe17bafe70e9458424308ad`;
  - `tests/test_exp_0044_analysis.py`, 33 tests: `c0e789d137837755548394f6f10733af2ebd3bde01e7a61bc7959b2872bfa99d`.
- **Both files are listed in `research/frozen.json`** with this record. From now on, neither may
  change, and a change fails the unit_tests gate.
- **The driver's version 3 against version 2,** which made the dev run, differs in two places,
  both about the log:
  - the function `quiet_errors`;
  - two lines in `run_phase` that wrap the log on held-out phases;
  - plus a paragraph in the docstring.

  The dev chunks record version 2's hash (`26691773b317…`), as V3 notes.
- **What this opens.** The driver's held-out commands now pass the registration check. The plan's
  order still holds, and the driver enforces it:
  - step 6, `validity --set heldout`, comes first;
  - by ADR-0006 §11 and the handoffs, the held-out steps run in testing_verification, from
    01:27:46Z on 2026-11-05;
  - all held-out model calls must finish by 03:30:10Z (P14).
- **Blindness.** In session 59 no code loaded a v3 task. The driver's `pins` command, the frozen
  check and the tests hashed `merged/heldout.json` without loading it. Session 59 has read no v3
  task, no author's reply and not `exp_0044_briefs.py`, and its searches skipped the v3 folder.
  The pipeline Reviewer opened nothing on the held-out paths.

## The held-out run, part 1: steps 6 to 8 (session 63, 2026-11-05, 01:27:46Z to 01:30:38Z)

Runner session 63, Cycle 4 testing_verification, which began at 01:27:46Z. The driver is version 3,
the registered file (`90cfb5ab014e…`, as every phase printed it), and `claude --version` printed
`2.1.317 (Claude Code)`. One background chain ran session 62's command
(`orchestrator/state/s62/part1_command.txt`, git-ignored). It was launched at about 01:23Z and
slept until 01:27:46Z (`orchestrator/state/s51_wait.py`). Each step appended its output and an exit
marker to `research/experiments/EXP-0044/runs/heldout_log.txt`:

    python3 -u -m research.experiments.exp_0044 validity --set heldout              01:27:46Z, exit 0
    python3 -u -m research.experiments.exp_0044 run --phase senders --set heldout   01:27:46Z to 01:28:41Z, exit 0
    python3 -u -m research.experiments.exp_0044 run --phase writers --set heldout   01:28:41Z to 01:29:28Z, exit 0
    python3 -u -m research.experiments.exp_0044 material --set heldout              to 01:29:29Z, exit 0
    python3 -u -m research.experiments.exp_0044 run --phase gold                    01:29:29Z to 01:30:38Z, exit 0

**What was read before the worksheet:** only that log, that is, the exit markers, the driver's
printed JSON counts and its per-task lines. The log prints the same rows the driver saved in
`validity_heldout.json` and `material_heldout.json`, and a scratch script summed those two
files and `spend.json`. Nothing under `runs/senders`, `runs/writers` or `runs/gold` was opened.

- **Step 6, validity (counts only): all 8 tasks, H31 to H38, and none fails.**
  - Each task has 0 task check issues. Its oracle and null scores are as they must be.
  - No required value is in the message, the work order or arm 1's prompt.
  - `arm2_missing` and `arm2_inputs_missing` are 0 on every task.
  - The tasks have 62 required checks in all (10, 6, 7, 8, 5, 11, 7 and 8), of which 11 are
    derived.
  - Arm 3 carries 51 of the 62, with no derived input missing.
- **Step 7, senders and writers (opus).**
  - All 8 senders were accepted on their first call: 8 calls, USD 1.299548. Each made 24 to 30
    concepts, with as many objects, and dropped nothing.
  - All 8 writers were accepted: 7 on the first call and H35 on its second, so 9 calls and USD
    0.699515.
  - No task took more than 2 calls, so plan §7's one retry held (pipeline review V6).
- **P5's counts after step 7, as per-task totals** (`material_heldout.json`; carried counts are
  required values matched in the material, so no check id is printed):

  | Task | Required | Arms 2 and 3 carry | 3S: carries, chars, concepts | 3S2: carries, chars, concepts | 3L: carries, chars | 3L2: carries, chars | 5: carries, words |
  |---|---|---|---|---|---|---|---|
  | H31 | 10 | 9 and 9 | 0, 843, 0 | 4, 4,857, 5 | 0, 843 | 3, 2,795 | 10, 797 |
  | H32 | 6 | 4 and 4 | 2, 1,518, 1 | 5, 3,114, 5 | 3, 3,260 | 3, 4,757 | 6, 848 |
  | H33 | 7 | 6 and 6 | 1, 3,197, 4 | 2, 4,441, 6 | 4, 6,000 | 4, 4,929 | 7, 1,022 |
  | H34 | 8 | 7 and 7 | 4, 4,368, 7 | 5, 4,709, 8 | 5, 3,923 | 5, 3,626 | 8, 697 |
  | H35 | 5 | 4 and 4 | 2, 4,654, 5 | 4, 7,008, 10 | 2, 4,496 | 3, 4,274 | 5, 807 |
  | H36 | 11 | 8 and 8 | 3, 2,755, 3 | 3, 4,635, 8 | 8, 5,151 | 8, 4,519 | 9, 742 |
  | H37 | 7 | 6 and 6 | 2, 4,295, 6 | 7, 5,832, 10 | 4, 4,184 | 4, 4,187 | 7, 801 |
  | H38 | 8 | 7 and 7 | 5, 3,805, 4 | 5, 4,432, 5 | 7, 3,481 | 5, 2,678 | 8, 703 |
  | **All** | **62** | **51 and 51** | **19, 25,435, 30** | **35, 39,028, 57** | **33, 31,338** | **35, 31,765** | **60, 6,417** |

  - No 3S2 packet is byte-identical to its 3S packet, and no 3L2 packet to its 3L packet
    (`same_as_3S` and `3L2_same_as_3L` are false on all 8). So P13's "tasks where they differ"
    are all 8.
  - On these counts, arm 3S2's pooled characters are 1.534 times arm 3S's (39,028 over 25,435).
    That is above Amendment 4's bound of 1.25. Arm 3L2's are 1.014 times arm 3L's (31,765 over
    31,338). The registered analysis decides condition 3. These counts are written here before
    it runs, as the plan's P5 asks.
  - H31's 3S packet links no concept. It and H31's 3L packet both have 843 characters and carry
    0 of 10.
- **Step 8, the gold run** (opus and sonnet, the reference prompt). 16 calls in two chunks,
  `gold/opus` and `gold/sonnet`, 8 rows each, 0 errors. USD 1.028826 (opus 0.693232, sonnet
  0.335594). **The run printed: required 62, confirmed 62, suspect 0, pending 0, gold_errors 0.**
- **Spend so far** (`runs/spend.json`): USD 3.842448 of the USD 10 cap. That is the dev run's
  0.814559 plus 1.299548, 0.699515 and 1.028826. The held-out calls so far are 33: 8 senders, 9
  writers and 16 gold.
- **The run files, hashed before any analysis read them** (`python3 orchestrator/state/hashes.py`,
  01:30:54Z):

  | File (`research/experiments/EXP-0044/runs/`) | sha256 |
  |---|---|
  | `senders/H31.json` | `813879657b94fea2dbdf46b7aead90dc5c8b4c4277664af2b629e0ae640dcf03` |
  | `senders/H32.json` | `6574c4a3620237467d8fd1ed77d0c00e81bb1d24fe116f47ca5afc817494840a` |
  | `senders/H33.json` | `ed17566601e8e08dabc57dc16ae806a964e378f34bfc2e175ed52148cc9432d4` |
  | `senders/H34.json` | `da6c14b09d71d4bdb316c1b2706c7fecf722a03124235e164b639a641c5585df` |
  | `senders/H35.json` | `95bcb99e473acd0893f07254bdb0197089482b5df51a720b7c30c156daa0a2fc` |
  | `senders/H36.json` | `2a4d2336916ed06abff7dacaabd19cd9bcc0e2db19f9a03c8a059173861b37ea` |
  | `senders/H37.json` | `1483d0d73f63bf261375415fe1fcc140892ac564958ab8fe560ac37543d833cc` |
  | `senders/H38.json` | `4fec8415b503dd001fda562f130f02b5eb89b5058d80c430b386dc13fea8e74a` |
  | `writers/H31.json` | `9e918bd3f796a0727007fa0472a143102e9fd9cde3d1f0ff32498b682ba6736e` |
  | `writers/H32.json` | `43cff2d6049da9aa9fb3bacfe899dd36f7a740710517e0614fcda563affbeed7` |
  | `writers/H33.json` | `85f008a38dc6ecaf36260d440198b16b2162eea4d7139fa8cb80135b4baa7bbe` |
  | `writers/H34.json` | `4af49d9b1f6401c659fb9cc06477227c116a0fb03f26fe8e77a1c0cc912073ee` |
  | `writers/H35.json` | `dcb850473d30e4f7e03c0757552ddcb60eb6b4fd7d4fd01f088fc18b97877e5d` |
  | `writers/H36.json` | `c3844427363f3efd69d7c850e2e10867580a5efeee356296126853b29fab689a` |
  | `writers/H37.json` | `eea57aecc978468e9bbbf26b67b10c561e318333afe301a9924114d56c6784fc` |
  | `writers/H38.json` | `6d639ed77c46e1c5e78709e79226cf0b5527c549c2aa27066f4040ea5b9ee825` |
  | `gold/opus.json` | `1890650cd1c48b584023437ec735721f36eb6669a24df95d42284bb0b13209be` |
  | `gold/sonnet.json` | `aa6104b4c38fdba9c30af37ba7312cac0467e02e816b0186b678e818a9885d85` |
  | `validity_heldout.json` | `268d2361ca82961e0589662461277c1f5878cb65830fb04a5d2110c45d092bac` |
  | `material_heldout.json` | `0161ddfa921653f8c681338eccdea73d138f4f8cb589bdcfbf7d19416d041476` |

## The gold check's verdict (session 63, 01:30:57Z; the first held-out reading)

`python3 -m research.experiments.exp_0044 worksheet > orchestrator/state/s63/worksheet.json` ran at
01:30:57Z and printed `[]`. **No required check is suspect.** By the rule of EXP-0024 §7 (from
EXP-0013), a check is confirmed when the opus or the sonnet gold run passes it. Every one of the 62
was confirmed.

- No check needed a kept-or-dropped reading, and no check was edited.
- No `gold_verdicts.json` is written. The held-out phase needs one only while a check is suspect.
- All 62 required checks are scored, so no referent leaves the referent outcomes.
- **Amendments closed at 01:30:57Z** (EXP-0034's P1, carried over by P20). From here, only a fix of
  a recorded pipeline bug is allowed, reported as a deviation.
- **P17: the reader saw no per-check carried list.** Before the worksheet it saw only the per-task
  totals above, and the worksheet named no check.
- **Blindness up to here (P6, P7).** Session 63 read no v3 task, no author's reply, not
  `exp_0044_briefs.py` and no author brief. Every search skipped the v3 folder.
- **No receiver call** had been made at the verdict.

## The held-out receivers and the registered analysis (step 9; session 63, 01:32:29Z to 01:41:22Z)

Run with driver version 3 after the verdict above was recorded. One background chain ran session
62's second command (`orchestrator/state/s62/part2_command.txt`) and appended to the same log:

    python3 -u -m research.experiments.exp_0044 run --phase heldout          01:32:29Z to 01:41:17Z, exit 0
    python3 -m research.experiments.exp_0044_analysis > research/experiments/EXP-0044/analysis_heldout.json
                                                                             to 01:41:22Z, exit 0, stderr empty

No receiver reply, artifact or score was read before the analysis had run.

- **Chunks.** All 14 ran in the registered order: haiku's arms 2, 3, 3S2, 3S, 5, 3L2 and 3L, then
  sonnet's.
  - Each chunk has 16 rows, so 224 in all (8 tasks × 2 repeats × 7 arms × 2 receivers).
  - No row is missing material, and none was skipped or interrupted.
- **Calls.** 231 receiver calls: every row once, plus 7 retries, all on haiku's H38 rows. Every
  call reported the model it was given (`models_apart` is empty).
- **Errors: 5 rows, all haiku on H38.** They are arm 2 at both repeats, arm 3 at repeat 1, and arm
  3S at both repeats. Each failed its call and its one retry with `is_error`.
  - **The cause, as far as it is stored.** A row keeps only its last attempt's reply. Each of the
    5 stored replies, read after the analysis, is the API's usage-policy refusal: "API Error:
    Haiku 5.5 can't help with this. Start a new session to continue.", with the details `[bio]`.
    H38 is germination testing at a national seed bank, a benign task, so this looks like a false
    positive of the receiver model's safety classifier.
  - **The two other retries.** The H38 haiku rows of arm 3S2 and arm 3L at repeat 1 failed once
    with `is_error` and passed on the retry. So 12 of haiku's 21 calls on H38 ended with
    `is_error`. The 7 failed first attempts kept no reply, so their cause is not recorded. Sonnet
    had no error.
  - **Nothing was rerun.** The driver's one retry is the plan's (§7), and each refusal is recorded
    as it came.
  - **How they are scored.** EXP-0034's frozen rule (its analysis docstring; its Amendment 2, item
    2) leaves a row with a CLI error after the retry out of success and tokens, and counts it. Its
    dollars count.
  - So haiku's arms 2 and 3S have no scored H38 row, and arm 3 has one.
- **Cost.** USD 2.674792 as the driver printed it. The chunk records give haiku USD 0.230775 and
  sonnet USD 2.444018, which sum to 2.674793: a rounding difference. Tokens were 723,964 input and
  482,527 output.
- **The whole experiment's spend:** USD 6.51724 of the USD 10 cap, as the driver printed it.
  `runs/spend.json`'s `total_usd` is 6.517241.
  - The dev run: USD 0.814559 (32 calls).
  - The held-out run: USD 5.702681 (264 calls). That is senders USD 1.299548 (8 calls), writers
    USD 0.699515 (9), gold USD 1.028826 (16) and receivers USD 2.674792 (231). These are the
    driver's printed figures; `spend.json`'s entries sum to 5.702682 and 2.674793, a rounding
    difference.
  - Pipeline review V6 had projected about USD 6.58 at dev prices.
  - **`python3 -m research.experiments.call_costs`** (02:14:40Z) reports EXP-0044 as 289 calls, 5
    errors, 927,713 input and 629,432 output tokens and USD 6.52, and its audit is clean.
    - It counts one call per row: 32 dev, 8 sender, 9 writer (H35's record has 2 rows), 16 gold
      and 224 receiver rows.
    - A retried receiver row holds both attempts, so the 7 receiver retries are not counted
      apart, and 289 is 7 below the 296 calls made.
    - Its row tokens are the last attempt's: H38's haiku arm 2 row at repeat 0 shows 10,109 input
      tokens, its last call's, while the first call had 10,113.
- **The analysis reproduces.** Run again between 01:44:33Z and 01:44:55Z, `exp_0044_analysis`
  wrote a byte-identical file. A new harness case, `EXP-0044/heldout` (`research/reproduce/__init__.py`, as
  `EXP-0034/heldout`), printed `match` (`python3 -m research.reproduce --only EXP-0044/heldout`,
  5.5 s).
- **The files, hashed after the analysis had read them** (`python3 orchestrator/state/hashes.py`,
  01:44:33Z). The analysis reads these files and does not write them. Session 62's fixed command
  ran it right after the receivers, so there was no point between the two at which to hash.

  | File (`research/experiments/EXP-0044/`) | sha256 |
  |---|---|
  | `runs/heldout/haiku_arm2.json` | `0acbca203f1007ecf6988680940c0d0301dda940b3f637b3e1cd23e64b60f4c2` |
  | `runs/heldout/haiku_arm3.json` | `a8892d28e06e119c3780f2d8980490c7d705f91fb9bdbe8c8dc4eb8ed0f4a5a7` |
  | `runs/heldout/haiku_arm3S2.json` | `0b9a5713c2d45a484c456f5216cf0cbe501ea32d4f6c1b2064cd50c5930a2b9c` |
  | `runs/heldout/haiku_arm3S.json` | `57e0e4293224cda79d276a6b78a16e40979b3fd4cba8bc1e6bc722f2d5a22d41` |
  | `runs/heldout/haiku_arm5.json` | `a06ac030b3af031286ef9139631a0d14f7fccb8d70f132f16c8ccca0248c3e43` |
  | `runs/heldout/haiku_arm3L2.json` | `fd89c80cc6b0e823cb51e8933e0955e8193548ec4308b11a999c19003a2bd6cd` |
  | `runs/heldout/haiku_arm3L.json` | `25035d1b1051ed47a686dc990c5ab4296e11042a34e322dba97f71732f968a98` |
  | `runs/heldout/sonnet_arm2.json` | `cb863398ce25313ee04993b955b09a5b0a375f7449b8e290d30166b3e1ddc2d8` |
  | `runs/heldout/sonnet_arm3.json` | `0116cd6f9d5f2161844a0fc40635296e5c99245075c888ab2df2cb15e2b63763` |
  | `runs/heldout/sonnet_arm3S2.json` | `5a6b1432a3962deb6eef1965ede38db5cb2294da16e5745e6f20e92a2dc49db7` |
  | `runs/heldout/sonnet_arm3S.json` | `480e56b65a1b674c8cc0045214ed307e1041231bb477bdf92e1202447eab2b4a` |
  | `runs/heldout/sonnet_arm5.json` | `2c5f7143a94d9ba59375ae5472fe269a6e2069ac40e260487c0f9b6b29b0c597` |
  | `runs/heldout/sonnet_arm3L2.json` | `ff8e5342be9c325e450abd51e1cb24044739f7ec72eafe7eb1dc62420c78421e` |
  | `runs/heldout/sonnet_arm3L.json` | `8e543def57117a718b748eeef9977de3bdc5f0250a9ab0e0034415692bdfbc55` |
  | `runs/spend.json` (after the last model call) | `2b0ac74245ee27d7c9e1bb0a0b75ecdb6d5d81ff3c75f1414531d2d0bc45be16` |
  | `analysis_heldout.json` | `786c73904bde6761bc97725535ebb83c36441645c57674eaad594cc2810f69cd` |

  The dev run's files (session 59), unchanged by the held-out run, hashed at the same time so that
  they can be frozen with it:

  | File (`research/experiments/EXP-0044/`) | sha256 |
  |---|---|
  | `runs/senders/D11.json` | `cef7abbc19a84b85cb4c786eee7956684948a6bd82a6a77242a97e85b7f7a70a` |
  | `runs/senders/D12.json` | `f68cb9300caba18f44fa7ff6b1d0d6263b0255e0016e980189bb7d57fcc76b2c` |
  | `runs/writers/D11.json` | `57caaa398424f4cd582c897fb5734d3a734be2a07b4b25589fe858a0dc49b843` |
  | `runs/writers/D12.json` | `c5b6c7a9725ad06ecc644df71a84b4dc57218878895209cd3bd94f6c138bfd0b` |
  | `runs/dev/haiku.json` | `fcce4d0f9877825e7cf1de82a75b8681b8afcf9d21946ca177d9ba65e8f4c2b0` |
  | `runs/dev/sonnet.json` | `3b74a279977c6f77592907e22f994e319ed94dd032dd75d384915d3b1cfe57f2` |
  | `runs/validity_dev.json` | `f18d9e1f42e6b179579f9a30b27c69420f37466cb1990d75f9f9ec8b41d4f684` |
  | `runs/material_dev.json` | `77ce3ec471cd1bbf23516037a96006ec5671186baaa479736f0010711afef88b` |
  | `dev_summary.json` | `680ca41f5f3f05826f2ff36b0206de34b830c24bbe334e749bd2c4b379b0e1f3` |

## Results: the registered verdicts (session 63; `analysis_heldout.json`, analysis version 2)

- **The analysis itself.** It printed `final: true` and `pending: []`. It found no missing chunk,
  no skipped job, no rescore mismatch and no model apart.
- **The gold account.** 62 required checks, all confirmed; none suspect, kept or dropped.
- **Every question was decided.** Each one's rows exist (P16), and each compares at least
  `MIN_TASKS` = 7 tasks (P19).
- **Seven tasks, not eight.** The haiku comparisons that use arm 2 or arm 3S compare 7 tasks,
  because those arms have no scored H38 row. Q9L, Q6v2 and the sonnet comparisons compare 8.
- **How pooled success is taken (stated, not changed).** EXP-0034's frozen `compare` takes each
  arm's pooled success over that arm's own scored rows. Its per-task condition compares only the
  tasks both arms have.
  - So in Q9, arm 3S2's 0.597 is over all 8 tasks, and arm 3S's 0.287 over 7.
  - Without H38, arm 3S2 would be 64 of 108 checks, 0.593. That figure is this session's
    arithmetic from the by-task table, not part of the registered analysis.

| Question | Arms (haiku unless named) | Numbers | Verdict |
|---|---|---|---|
| **Q9** (decides) | 3S2 (linker v2) against 3S (linker v1), the same sender workspaces | Success 0.597 against 0.287 (+0.310; bootstrap 95% 0.145 to 0.491), and no task worse (7 compared): conditions 1 and 2 hold. **Condition 3 fails:** 39,028 against 25,435 rendered characters, ratio 1.534, above the 1.25 bound. **Condition 4 fails:** the packets match 26 forbidden checks' patterns, against 14. | **Not better** (conditions 3 and 4 fail) |
| Q9L (reported) | 3L2 against 3L, the authors' workspaces | 0.694 against 0.645 (+0.048; −0.085 to 0.186). H38 is 0.25 below, and H33 0.143. Size ratio 1.014 and forbidden-in-packets 24 against 24 both hold. | Not better (condition 2 fails) |
| **Q1r** (decides) | 3 against 2 | 1.000 against 1.000 on 7 tasks, and no task worse. Mean input tokens are 0.571 of arm 2's, above the 0.5 limit. | **No**, on tokens only |
| Q1s (reported) | sonnet: 3 against 2 | 0.976 against 1.000 (−0.024) on 8 tasks; H38 is −0.1875; tokens 0.563 | No, on tokens only |
| **Q5r** (decides) | 3S against 2 | 0.287 against 1.000 (−0.713), and every task more than 0.20 below. At M = 10, 3,228 input tokens per message against arm 2's 4,867, above half. | **No**: all three conditions fail |
| **Q5v2** (decides) | 3S2 against 2 | 0.597 against 1.000 (−0.403); 3,909 tokens against 4,867. Arm 3S2's receiver input alone, 2,794.5, is above half of arm 2's. | **No**: all three fail |
| **Q6r** (decides) | 3S against 5 | 0.287 against 0.992 (−0.705; −0.846 to −0.556). All 7 tasks are more than 0.20 apart. | **Not matched**; arm 5 has the higher success |
| **Q6v2** (decides) | 3S2 against 5 | 0.597 against 0.992 (−0.395; −0.542 to −0.220). 5 of 8 tasks are more than 0.20 apart. | **Not matched**; arm 5 higher |

**Reported, not deciding:**
- **P18 as stated before any data: condition 4 binds.**
  - On haiku's artifacts, over the 14 (task, repeat) pairs both arms have, arm 3S2 kept out 52 of
    70 forbidden values and arm 3S 56 of 70 (P2).
  - Over each arm's rows, arm 3S2 has 22 forbidden failures and arm 3S 14. Of these, 20 and 13
    are on rows where a required check of the same item passed.
- **P13: no task's 3S2 packet is byte-identical to its 3S packet.** So conditions 1 and 2 on the
  tasks where they differ are the ones above.
- **Q9c, the carried values (haiku).** Of the 62 required values, the arms carry: arm 3 51,
  arm 3S 19, arm 3S2 35, arm 3L 33 and arm 3L2 35.
  - **Carried values:** haiku passed every one in arms 3, 3S2, 3L and 3L2 (95 of 95, 70 of 70,
    66 of 66 and 70 of 70 row-checks), and 27 of 28 in arm 3S.
  - **Values not carried:** it passed 21 of 21 in arm 3, but only 4 of 80 in arm 3S, 4 of 54 in
    arm 3S2, 14 of 58 in arm 3L and 16 of 54 in arm 3L2.
  - **So, as in EXP-0034,** the receivers pass what the packet carries, and the loss is in what
    the packet carries.
- **Required checks passed, per arm, over the scored rows:**

  | Receiver | 2 | 3 | 3S2 | 3S | 5 | 3L2 | 3L |
  |---|---|---|---|---|---|---|---|
  | haiku | 108/108 | 116/116 | 74/124 | 31/108 | 123/124 | 86/124 | 80/124 |
  | sonnet | 124/124 | 121/124 | 74/124 | 41/124 | 123/124 | 86/124 | 80/124 |

- **Mean input tokens (haiku):** arm 2 4,867; arm 3 2,778; arm 3S2 2,794.5; arm 3S 2,114; arm 5 2,620;
  arm 3L2 2,446; arm 3L 2,429. The sender's mean is 11,145 tokens (USD 0.1624), the writer's USD
  0.0874.
- **The predictions stated before any data (plan §6), against the results:**
  - **Q1r:** "replication on success is expected; the token condition may fail again". Both
    happened: success 1.000 against 1.000, tokens 0.571 (EXP-0034: 0.531).
  - **Q5r:** expected to fail, and it did.
  - **Q6r:** arm 5 was expected to have the higher success, and it did.
  - **Q9:** no expected direction. Linker v2 raised success by 0.31, but failed the size bound
    fixed before its first measurement, and the packets' forbidden-value condition, which P18
    expected to bind.

**What this means.**
- **Linker v2 is not better by the registered rule.** Linker v1 stays the release's linker
  (ADR-0006 §2), and linker v2 stays a candidate. Promotion was the owner's in any case.
- **The gains are real but come at a cost.** Linker v2 carries 35 of 62 values against v1's 19, and
  its success is 0.597 against 0.287. But its packets are 1.53 times larger, and they match more
  forbidden values.
- **EXP-0034's results replicate a second time:**
  - the author's closure (arm 3) keeps full-context success, but not at half the tokens;
  - a sender-built packet (3S, and now 3S2) loses to full context and to a prose digest by wide
    margins.

**Limits.**
- **Few tasks.** There are 8 tasks and one sender per task. Haiku's comparisons with arms 2 and 3S
  rest on 7 tasks, `MIN_TASKS` itself, because H38's rows were refused.
- **Checker v1 only.** Its forbidden patterns count mentions as well as uses. EXP-0047 found that
  all 32 of EXP-0034 arm 3S's wrong values were such mentions.
- **The tasks' style.** The authors wrote from EXP-0034's template, which is the style linker v2
  was developed on (stated before any data).
- **No held-out mislink measure** (P18): there was no labeller.
