# EXP-0044 analysis plan (`cross_context_v3`), fixed before any author was launched

Written by runner session 55 on 2026-11-04 (Cycle 4 research_planning), from about 18:58Z,
before any of the 8 blind authors was launched. No task file existed when this file was hashed.
Its sha256 is stated in `research/experiments/EXP-0044-cross-context-v3-preregistration.md`. A
change after that is an amendment: it is dated, gives a reason, and is listed in that record, never
made by editing this file.

**"As EXP-0034"** means EXP-0034's analysis plan (`research/experiments/EXP-0034/analysis_plan.md`,
sha256 `ca1bb3c683b836f1c2a41d20226562f8fb292f8f7a5d30b0bb5d7d32c5671c9d`) together with its
Amendments 1 to 4 in `research/experiments/EXP-0034-cross-context-v2-preregistration.md`. They
apply unchanged, with the substitutions of §11. Where this plan and that text differ, this plan
holds. Items that name an EXP-0034 task (such as H17's dropped check) do not carry over.

## 1. Purpose (ADR-0006 §3)

1. **Linker v2 against linker v1** on fresh tasks that no session has read: ADR-0006 §3's
   decision rule, fixed below (Q9).
2. **A second replication** of EXP-0034's Q1, Q5 and Q6 on 8 new tasks.
3. **A free, deterministic measure:** the carried-value count of arms 3L and 3S under each
   linker, on held-out tasks (reported, not deciding).

## 2. Tasks

- **8 held-out tasks, H31 to H38,** one blind author each, and no dev task of their own. The dev
  runs use EXP-0034's D11 and D12 (`research/benchmarks/cross_context_v2/dev.json`), which are
  development data already.
- **The brief** is EXP-0034's frozen template, unchanged, filled by
  `research/experiments/exp_0044_briefs.py` (8 new domains). Acceptance is by EXP-0034's frozen
  task check, unchanged: `python3 -m research.benchmarks.cross_context_v2 --tasks FILE --check`.
- **Freezing is per task,** as EXP-0034's Amendment 1. Each accepted file is copied byte for byte
  to `research/benchmarks/cross_context_v3/tasks/<ID>.json` when its author reports, and only
  then. The merged `research/benchmarks/cross_context_v3/heldout.json` is built from those files in
  id order. Each file is hashed in the record and added to `research/frozen.json`.
- **The tasks are frozen before linker v2 is frozen** (ADR-0006 §3). Linker v2's freeze record
  states `heldout.json`'s sha256, and that its Developer has read no v3 task.
- **No session reads a v3 task's text before the registered run.** That covers its context,
  workspace, message, work order, referents, checks and reference artifact. Until the gold
  verdicts (the first held-out reading, §7), tasks are seen only through the checker's output and
  counts. **Linker v2 is built and measured only on EXP-0024's and EXP-0034's tasks.** A session
  that reads a v3 task early records it, and Q9 is then reported as not held out.
- **A missing author,** as EXP-0034 §2: relaunched once, by a later session, with the same frozen
  brief, and recorded. A task still without an accepted file is left out; nothing is replaced.
- **Minimum:** the verdicts decide only with at least 7 of the 8 tasks. With fewer, they are
  reported as indicative (EXP-0034's P25 asked for 10 of 12).

## 3. Arms (what the receiver gets with the work order)

| Arm | Material | Source of the selection |
|---|---|---|
| 2 | message + full context | none (upper bound, cost ceiling) |
| 3 | message + compiled closure of the author's workspace, primaries = the author's defined referents' concepts | the author |
| 3L | message + packet compiled by **linker v1** over the author's workspace | linker v1 |
| 3S | message + packet compiled by **linker v1** over a blind sender's workspace | a blind model sender, then linker v1 |
| 3L2 | as 3L, with **linker v2** | linker v2 |
| 3S2 | as 3S, with **linker v2**, over the same sender workspace as 3S | the same sender, then linker v2 |
| 5 | message + a natural-language digest of what the message needs | a model with the full context and the message |

- **As EXP-0034 §3,** with its frozen prompt strings (`research/experiments/exp_0034_prompts.py`)
  and sender-reply parser (`research/experiments/exp_0034_sender.py`), unchanged. The sender's
  workspace is built once per task and used by arms 3S and 3S2, for every receiver and repeat.
- **Arm 1 is not run** (ADR-0006 §3 lists the arms). EXP-0034's arm 1 passed 0.006 and 0.000.
  So the net-of-prompt token ratio (EXP-0034's P19) is not reported, and the validity check on arm
  1's input is replaced by the task check's own rule that no required pattern matches the message
  or the work order.
- **Linker v2 replaces only the linker.** The closure, the resolver, the canonical form and the
  0.2 markdown rendering are EXP-0034's pinned files (its P6), at the same sha256.
- **Linker v2's arms run only if** linker v2 is at `batch_passed` in `research/candidates/pool.json`,
  and an addendum to the record states its sha256 and its size bound (§6, Q9) before any v3 model
  call (ADR-0006 §3; the pool's `preregistered` step). Otherwise v3 runs **without arms 3L2 and
  3S2**, as a second replication of EXP-0034's Q1, Q5 and Q6, and Q9 is reported as not run.

## 4. Receivers and prompts

As EXP-0034 §4 and its P11:
- G0 only, with EXP-0024's G0 prompt strings, imported from the frozen
  `research/experiments/exp_0024.py`. Arms 3L2 and 3S2 put their material where 3L and 3S put
  theirs.
- Receivers: **haiku** (`claude-haiku-5-5`) decides, and **sonnet** (`claude-sonnet-5-5`) is the
  second receiver. The sender, the writer and the opus gold run use `claude-opus-5-5`; the sonnet
  gold run uses `claude-sonnet-5-5`.
- 2 repeats per held-out task, arm and receiver, and 1 on the dev tasks.

## 5. Scoring (deterministic, no model judgments)

As EXP-0034 §5: checker v1 (`work_order.check_artifact`) unchanged and primary, with **no second
scorer**. EXP-0034's Amendment 3 lenient flag reading is reported apart and does not decide.

## 6. Questions and decision rules (held-out, G0, haiku decides)

"Success" is the pass rate on confirmed and kept required checks, micro-pooled over tasks and
repeats (EXP-0034's P2), with `exp_0024_analysis.at_least` and `EPS = 1e-9` for every threshold.

**Q9, linker v2 (primary when its arms run).** Arm 3S2 against arm 3S. Linker v2 is **better** if
all four hold:
1. arm 3S2's pooled success is greater than arm 3S's (the difference is at least `EPS`);
2. on no task is arm 3S2's success more than 0.20 below arm 3S's;
3. arm 3S2's packets stay within **the size bound fixed in linker v2's record** before linker
   v2's first measurement (ADR-0006 §3). The addendum restates it, with how it is measured on
   these packets, before any v3 model call;
4. haiku's arm 3S2 artifacts keep out **no fewer** superseded or distractor values than its arm
   3S artifacts: the count of forbidden checks not matched, pooled over tasks and repeats, as in
   EXP-0034's table "forbidden kept out".

Otherwise **not better**, with the failing conditions named. A "better" verdict promotes nothing:
promotion is the owner's (ADR-0006 §2).

**Q9L (reported, not deciding).** The same four conditions for arm 3L2 against arm 3L.

**Q9c (deterministic, reported, not deciding).** For arms 3, 3L, 3L2, 3S and 3S2: the carried
values (`exp_0024_runs.carried`, as EXP-0034's P22), the rendered packet characters, and haiku's
passes on carried and not-carried values. Computed only after the addendum, as part of the
registered analysis.

**Q1r, the replication (haiku).** Arm 3 against arm 2, by EXP-0024's rule as EXP-0034 §7 Q1
states it: pooled difference at least -0.05, no task more than 0.20 below, and mean input tokens
at most 0.5 of arm 2's. **Q1s** (sonnet) is reported and does not change Q1r.

**Q5r and Q6r.** EXP-0034 §7's Q5 and Q6, unchanged (M = 10; its P5, P7, P8 and P9). Following
ADR-0006 §3 ("with v2 in place of v1"), they are decided on **arm 3S2** when the v2 arms run, and
on **arm 3S** otherwise. The other arm's result is reported beside them.

**Q4 is not run:** no model elicitors and no labeller (ADR-0006 §3 names neither).

**Reported, not deciding,** as EXP-0034 §7 and its amendments: every rate by arm, receiver and
task; gap outcomes; forbidden values kept out; pass rates by artifact format; the carried split;
the sender's concept counts and dropped relations; arm 5's words against B; sonnet's results; and
task-level bootstrap 95% intervals (10,000 resamples, seed 44).

**Stated before any data:**
- **Q9:** no expected direction. Linker v2's gains on development data may not transfer. The v3
  authors write from EXP-0034's template, in the style linker v2 is developed on, which may
  favour linker v2 for reasons of style rather than generality.
- **Q1r:** replication on success is expected; the token condition may fail again (EXP-0034:
  0.531).
- **Q5r:** expected to fail. In EXP-0034 all three conditions failed, and arm 3S's receiver input
  alone exceeded half of arm 2's.
- **Q6r:** arm 5 is expected to have the higher success, as in EXP-0034.

## 7. Runs, order, cost cap and time limits

| Calls | Count |
|---|---|
| Held-out receivers: 8 tasks × 7 arms × 2 receivers × 2 repeats | 224 (160 without arms 3L2 and 3S2) |
| Dev receivers: D11 and D12 × 7 arms × 2 receivers × 1 repeat (a pipeline check, never pooled) | 28 |
| Gold check: arm 2 at G0 with opus and with sonnet, once each per held-out task | 16 |
| Arm 3S senders, one per held-out task (plus at most one retry each) | 8 |
| Arm 5 writers, one per held-out task (plus at most one retry each) | 8 |
| Dev senders and writers (or EXP-0034's committed dev outputs, reused; the record says which) | at most 4 |

- **Cost cap: USD 10** for all EXP-0044 model calls. The driver stops starting calls when the
  recorded total reaches it, and no verdict is made on a phase that did not finish.
- **Subagents** (the authors) are reported with their tokens and durations from the Agent tool's
  reports, because the ledger misses them.
- **Order:**
  1. authoring (session 55);
  2. per-task freezes, then `heldout.json`, before linker v2 is frozen;
  3. the driver and the analysis code: written, tested on synthetic rows and the dev run, reviewed
     by a fresh Reviewer, and registered by sha256 in the record before any held-out call;
  4. the linker v2 addendum, or a dated note that the v2 arms will not run;
  5. the dev run and a pipeline review (dev tasks may be read);
  6. the validity checks (§8), counts only;
  7. the held-out senders and writers;
  8. the gold check and its verdicts. This is the first held-out reading, and amendments close
     there (EXP-0034's P1);
  9. the held-out receivers: all haiku calls first, then sonnet; within each receiver, arms 2,
     3, 3S2, 3S, 5, 3L2, 3L;
  10. the analysis.
- **Time limits (ADR-0006 §2 and §11).** The driver and the analysis code are registered before
  the code freeze at 03:30:10Z on 2026-11-05. The held-out model calls must finish by 05:10:58Z.
  A phase not finished by then is reported as not run, with no verdict on it.

## 8. Validity checks before any held-out receiver call

As EXP-0034 §9, without arm 1:
- the task check accepts `heldout.json`;
- the oracle scores every defined referent `correct` and every gap `flagged`, and the null
  scores everything `omitted`;
- arm 2's input holds every required value;
- arm 3's carried share is recorded per task;
- arm 3S's workspace acceptance, concept counts and carried share are recorded per task (for both
  linkers when the v2 arms run);
- arm 5's acceptance and word counts are recorded per task.

None of these is a gate: what a sender, writer or linker misses is part of the result.

## 9. Reproduction

The registered analysis gets a harness case in `research/reproduce` when its results are
recorded, as EXP-0034's did. That is a new case for a record (ADR-0006 §2's allowance after the
freeze).

## 10. Limits, stated now

As EXP-0034 §10 and its P10, plus:
- **8 tasks,** fewer than EXP-0034's 12: a pilot.
- **Shared style.** The v3 authors use EXP-0034's template, and linker v2 is developed on
  EXP-0034's tasks, so a gain may reflect the template's style.
- **One model family.** Authors, sender, writer, receivers and linker v2's Developer are all
  Claude models.
- **No arm 1,** so no net-of-prompt token ratio.

## 11. Substitutions in EXP-0034's text

- H31 to H38 (8 held-out tasks) for H11 to H22 (12). D11 and D12 stay the dev tasks.
- `research/benchmarks/cross_context_v3/` for `cross_context_v2/` where it names the frozen
  held-out files. The task check stays `research/benchmarks/cross_context_v2.py`.
- USD 10 for USD 15. 7 of 8 tasks for P25's 10 of 12. Seed 44 for seed 34.
- Wherever EXP-0034 lists the arms (for example P14 and P22), arms 3L2 and 3S2 are added when they
  run, and arm 1 is dropped.
- Linker v2 joins through the addendum of §3. That is EXP-0034's P6 route ("by an amendment made
  before P1's close").
