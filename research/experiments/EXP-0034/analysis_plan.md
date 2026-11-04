# EXP-0034 analysis plan (`cross_context_v2`), fixed before any task file was read

Written by runner session 42 on 2026-11-04 from 07:56Z, while the 14 blind authors ran. The
Developer had read no task file and seen no author output when this file was hashed. Its sha256 is
stated in `research/experiments/EXP-0034-cross-context-v2-preregistration.md`. A change after
that is an amendment: it is dated, gives a reason, and must come before the first held-out
receiver call. A change after that call is not allowed.

Where this plan says "as EXP-0024", the text of EXP-0024's pre-registration
(`research/experiments/EXP-0024-cross-context-preregistration.md`, sections 1 to 11) applies
unchanged.

## 1. Purpose (ADR-0005 §5)

1. Replicate EXP-0024's Q1 on 12 fresh held-out tasks: does a compiled closure (arm 3) reach the
   full context's success (arm 2) at half its input tokens?
2. Test what Cycle 2 left open:
   - does the saving survive when no person writes the concepts (arm 3S, a sender-built
     workspace)?
   - does TBS beat a natural-language request that does the same selection (arm 5)?

## 2. Tasks

- 2 dev tasks (D11, D12) and 12 held-out tasks (H11 to H22), one blind author each. The template,
  the plan and the briefs are frozen by hash in the record.
- Acceptance is by `python3 -m research.benchmarks.cross_context_v2 --tasks FILE --check`:
  - v1's frozen validator, unchanged (EXP-0024 §1.2);
  - plus 1,800 to 2,100 context words and exactly 5 defined referents.
- **Freezing.** Each accepted file is checked again by the session. The 14 tasks are merged
  into `research/benchmarks/cross_context_v2/dev.json` and `heldout.json`, and their sha256 are
  recorded before any receiver call.
- **Until the freeze,** the session reads held-out tasks only through checker output and counts.
  It may read dev tasks.
- **A missing author.** An author that has not delivered an accepted file when its session ends
  is relaunched once, by a later session, with the same frozen brief. That is recorded. A task
  still without an accepted file is left out, and the record says so; nothing else is replaced.

## 3. Arms (what the receiver gets with the work order)

| Arm | Material | Source of the selection |
|---|---|---|
| 1 | message only | none |
| 2 | message + full context | none (upper bound, cost ceiling) |
| 3 | message + compiled closure of the author's workspace, primaries = the author's defined referents' concepts | the author (EXP-0024's arm 3: the replication) |
| 3L | message + linker-compiled packet over the author's workspace | linker v1 over the author's concepts (EXP-0024's arm 3L) |
| 3S | message + linker-compiled packet over a **sender-built workspace** | a blind model sender, then linker v1 and the closure |
| 5 | message + a **natural-language digest** of what the message needs | a model with the full context and the message |

- **Arms 3 and 3L** are as EXP-0024 §4:
  - closure by spec §5's defaults;
  - the compiler's default markdown rendering;
  - in 3L, unresolved and ambiguous mentions are listed as open questions.
- **Arm 3S, the sender-built workspace.**
  - One `claude -p` call per task, with the CLI default model, no tools and an empty working
    directory. The sender sees the context documents only: not the message, the work order, the
    referents or any budget.
  - It is asked for the sender's notes, with the workspace rules of the author brief: 12 to 30
    concepts, one per decision, rule, value, document or entity, with fields `id`, `name`, `kind`
    and `definition` (stating current values explicitly), and optional `aliases`, `relations`,
    `attributes`, `constraints`, `examples`, `counterexamples` and `open_questions`. The reply
    is one JSON list.
  - **Accepted** if the reply parses as a JSON list of objects, and each object normalises with
    `tbs.canonical.normalize_concept` to a `tbs.concept/0.2` concept. Relations whose target does
    not resolve are dropped and counted. The concept count is recorded and is not a gate.
  - One retry, on a parse or normalisation failure. If both attempts fail, the task's arm 3S is
    reported missing.
  - The message is then compiled exactly as in arm 3L, over this workspace: linker v1, the
    closure and the rendering. **The workspace is built once per task** and used for every
    receiver and repeat.
- **Arm 5, the natural-language selection baseline.**
  - One `claude -p` call per task, with the CLI default model, no tools and an empty working
    directory. The writer sees the full context and the message, but not the work order, the
    referents or the workspace.
  - It is asked to write, for the colleague who will act on the message, what the message needs
    from the context, in plain natural language, in at most B words. B is arm 3's rendered word
    count for that task, as for EXP-0024's arm 4.
  - **Accepted** if it is non-empty and at most 1.2 × B words, and has no concept ids or hashes.
    Any form of plain text is allowed. One retry; if both attempts fail, arm 5 is reported
    missing for that task.
  - Arm 5 is written per message: its cost is not amortised.
- **Same model.** Arm 3S's sender and arm 5's writer use the same model (the CLI default; the
  model each call reports is recorded). Q6 then compares the two methods, not two models.
- EXP-0024's arm 4 (a prose digest of arm 3) is not run, and the number 4 is not reused.

## 4. Receivers and prompts

- **G0 only,** with EXP-0024's G0 prompt strings unchanged (imported from the frozen
  `research/experiments/exp_0024.py`, not copied). Arm 3S's material goes where arm 3L's does,
  and arm 5's where arm 4's did. The marker is `UNRESOLVED:`.
- **Two receivers:**
  - **haiku** (primary: the replication's receiver);
  - **sonnet** (the second receiver, chosen in session 42). Its projected total is USD 7.31,
    against USD 11.09 for opus, under the USD 15 cap. It leaves room if the planning figure is
    low, and opus is already one of the two gold models.
- **Repeats:** 2 per task, arm and receiver on held-out tasks, and 1 on dev tasks.

## 5. Scoring (deterministic, no model judgments)

- **As EXP-0024 §6:** `work_order.check_artifact` (checker v1) unchanged, flag lines, the
  per-referent outcomes, and the costs (characters, CLI input and output tokens, dollars).
- **No second scorer.** Checker v2 0.2 was rejected by its held-back batch (REV-0002, EXP-0035),
  and no other version has passed a committed batch. A later version may be added as a second
  scorer, reported apart, only by an amendment recorded before the first held-out receiver call.
- **Known limit.** v1 misses values written only in key forms. The artifact format is fixed per
  task by its work order, so all arms of a task write the same format, and within-task arm
  differences are largely protected. Pass rates are also reported by format (YAML, JSON,
  markdown).

## 6. Runs, order and cost cap

| Calls | Count |
|---|---|
| Held-out receivers: 12 tasks × 6 arms × 2 receivers × 2 repeats | 288 |
| Dev receivers: 2 tasks × 6 arms × 2 receivers × 1 repeat (a pipeline check, never pooled) | 24 |
| Gold check: arm 2 at G0 with opus and with sonnet, once each per held-out task | 24 |
| Arm 3S senders, one per task (plus at most one retry each) | 14 |
| Arm 5 writers, one per task (plus at most one retry each) | 14 |
| Q4 model elicitors: haiku and opus on each message (dev reported apart) | 28 |

- **Cost cap: USD 15** for all experiment calls. The driver stops starting calls when the
  recorded total reaches it, and no decision is made on the phases that did not finish.
- The projection (`python3 -m research.experiments.adr_0005_cost_projection`, rerun at 07:56Z)
  is USD 7.31 with sonnet. It is a planning figure: EXP-0024 projected USD 6 to 12 and spent
  USD 2.07.
- **Subagents** (the authors and the labeller) are reported with their tokens and durations
  from the tool results, because the ledger misses them.
- **Order:**
  1. authoring;
  2. dev runs and a pipeline review (dev tasks may be read);
  3. freezing the held-out file;
  4. the validity checks (section 9);
  5. arm 3S's senders and arm 5's writers;
  6. held-out receivers;
  7. the gold check;
  8. the labeller;
  9. analysis.
- **Gold check, as EXP-0024 §7 (EXP-0013's rule).** A required check is confirmed if the opus or
  the sonnet gold run passes it. A check both fail is read by the session and recorded `kept` or
  `dropped` before any receiver result is shown. No check is edited.
- **The driver.** A new `research/experiments/exp_0034.py` (prompt strings included) and its
  tests are registered by sha256 in the record before any held-out call, as EXP-0024's driver
  was. It reuses EXP-0024's frozen functions by import.

## 7. Questions and decision rules (held-out, G0)

"Success" is the pass rate on confirmed and kept required checks, pooled over tasks and repeats.
"Tokens" are the receiver's CLI input tokens, cache included, as in EXP-0024.

**Q1, the replication (primary; haiku).** Arm 3 against arm 2, by EXP-0024's registered rule.
**Replicated** if all three hold:
- arm 3's success minus arm 2's is at least -0.05, pooled;
- arm 3 is not more than 0.20 below arm 2 on any task;
- arm 3's mean tokens are at most 0.5 of arm 2's.

Otherwise **not replicated**, with the failing conditions named.

**Q1s, the second receiver (sonnet).** The same rule, with sonnet's runs. It is reported as
whether the result holds for a stronger receiver. It does not change Q1's verdict.

**Q5, the sender-built workspace (haiku).** Arm 3S against arm 2.
- **Success:** Q1's first two conditions.
- **Cost:** the receiver's mean tokens plus the sender's tokens (CLI input plus output) divided
  by M must be at most 0.5 of arm 2's mean tokens. M is the number of messages that one
  workspace serves, **M = 10** (a context worked on for weeks and referred to by many messages).
- **Also reported:**
  - the break-even M*, the smallest M at which the cost condition holds, in tokens and in
    dollars;
  - the result at M = 1 (no amortisation).

**Q6, TBS against natural-language selection (haiku).** Arm 3S against arm 5.
- **Matched success:** the pooled success difference is within ±0.05.
- **If matched,** the cheaper arm wins on dollars per message:
  - arm 3S costs the sender's dollars / M (M = 10) plus its receiver's dollars;
  - arm 5 costs its writer's dollars plus its receiver's dollars.

  The break-even M* at which they cost the same is also reported.
- **If not matched,** the higher-success arm and the difference are reported, and no cost
  verdict is made.

**Q4, the sender side.** As EXP-0024 §8 Q4, on the 12 held-out messages, against the second
labeller's gold:
- linker v1 against `det_v1`'s and `det_v2`'s `dangling_reference` items and the model elicitor
  (haiku and opus);
- EXP-0024's thresholds, unchanged.

Also reported for arms 3, 3L and 3S: the carried share, meaning the share of required values
whose patterns match the arm's rendering.

**Reported, not decisive:**
- every rate by arm, receiver and task;
- gap outcomes (`flagged`, `fabricated`, `omitted`) by arm;
- pass rates by artifact format;
- dev results apart;
- output tokens, dollars and wall time;
- arm 3S's concept counts and dropped relations;
- arm 5's word counts against B.

**Stated before any data:**
- Q1: replication is expected, but the token condition may be tight again: EXP-0024 passed at
  0.482.
- Q5: success is expected below arm 3's, because a blind sender's names need not match the
  message's descriptions, and linker v1 recalled 0.855 of defined referents on authors'
  workspaces. The cost condition at M = 10 may fail, because the sender writes the whole
  workspace.
- Q6: arm 5 sees the message, so it is expected to match or beat arm 3S on success. It is
  expected to be cheaper at M = 1, and arm 3S cheaper only for large M.

## 8. Second labeller (gold for Q4)

As EXP-0024 §3: after the freeze, one fresh subagent labels the 12 held-out messages from the
message, the context and the work order only. Its brief is EXP-0024's labeller brief with the new
paths, hashed in the record before it runs.

## 9. Validity checks before any held-out receiver call

As EXP-0024 §9:
- the checker accepts both files;
- the oracle scores every defined referent `correct` and every gap `flagged`, and the null
  scores everything `omitted`;
- arm 1's input holds no required value, and arm 2's holds every one;
- arm 3's carried share is recorded per task.

In addition:
- arm 3S's workspace acceptance, concept counts and carried share are recorded per task;
- arm 5's acceptance and word counts are recorded per task.

None of these is a gate: what a sender or writer misses is part of the result.

## 10. Limits, stated now

- Authors, sender, writer, labeller and receivers are all Claude models, so agreement between
  them may be shared bias.
- Arm 3's concept names come from the message's author. Arm 3S's do not, which is the point
  of Q5.
- Arm 5's writer sees the message but not the work order, and arm 3S's sender sees neither. Arm
  5 therefore has information arm 3S's sender lacks; that is the comparison ADR-0005 asks for.
- 12 held-out tasks is still a small set. Results are reported per task, with counts.
- M = 10 is a stated assumption, not a measurement, so M* is reported beside it.
