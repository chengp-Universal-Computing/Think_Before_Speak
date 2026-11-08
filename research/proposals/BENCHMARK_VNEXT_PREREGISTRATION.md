# Benchmark vNext: preregistration proposal (PENDING the founder)

**Status: PROPOSED. Nothing in this document is approved, frozen, registered or run.**

- **Who wrote it.** Runner session 6 of Cycle 05 (`run-28617b6b`), on 2026-11-06, for taskbook v3.1
  §11 (`docs/directives/v3.1-cycle05.md`, lines 772 to 858) and founder decision D-01.
- **What it builds on.** The companion sender design, `research/proposals/CONTEXT_SELECTION_VNEXT.md`
  (§4 and §5), and session 5's deterministic infrastructure (§9 below).
- **What this cycle does not do.**
  - Taskbook line 858: "Any new confirmatory benchmark must wait until the required frozen
    evaluation assets and approval are in place." So Cycle 05 runs no confirmatory study.
  - Line 856 says the cycle "must **not** automatically start an unrestricted new research
    campaign". D-07 says "Any further autonomous research requires another explicit
    authorization". So Cycle 05 runs no pilot and makes no model call for this benchmark either.
- **Approval.** Each rule below is a proposed rule in the sense of
  `governance/FOUNDER_DECISIONS_C05.md`. It is not an approved rule until the founder records a
  decision. §12 lists the choices that need one.
- **Numbers.** The sample-size figures come from `research/experiments/C05/session06/sample_size.py`,
  which reads committed records only; its output is `sample_size.out` in the same folder.
- **Checks so far.** Two fresh-context development checks by the same model:
  - the first, of the first version (`research/review/c05/session06-prereg-check/FINDINGS.md`, P1
    to P23, none high);
  - the second, of the fixes (`research/review/c05/session06-prereg-fixcheck/FINDINGS.md`, R1 to
    R13, none high).

  This version answers both. The answers are in `research/experiments/C05/session06/README.md`
  §6 and §8. The text after the second check's answers has had no check of its own. The document
  is not yet independently reviewed. The taskbook's gate G10 asks for "Independently reviewable
  benchmark preregistration" (line 959).
- **Updated 2026-11-06 by runner session 7** for its harness change. The places are §3, §7, §9
  (a dated note under the hash table), §10 and §12 item 9, each marked with session 7. The updates
  had no check of their own: the fresh check of the change (`research/review/c05/session07-harness-check/`)
  read the code and this document's earlier text.

## 1. Questions

Taskbook §10 separates two questions (lines 713 and 714):

- **Q1, selection.** Does better context selection improve communication?
- **Q2, format.** Does concept formatting add anything when the selected information is identical?

The arms answer them as follows:

| Comparison | What it isolates | Question |
|---|---|---|
| C against B | the **selection pipeline as a whole** against an ordinary model summary of matched length. The pipeline is model selection, deterministic verification with its repair turn, and the prose template. Both arms are written by the same sender model from the same intent and context. A difference cannot be credited to selection alone, because C also differs from B in its template (fresh check P2) | Q1 |
| C against C\* | **selection, nearly alone**: the selector's facts against the gold facts, through the same renderer. The statements' wording and length still differ: C's are written by the selector model, C\*'s by the task's author, and C\* is not length-matched to C (second check R10) | Q1 |
| C against A | whether the pipeline loses task accuracy compared with everything, and what it saves | Q1 |
| D against C | **rendering only**: the same Selected Fact Set, as a TBS packet or as prose | Q2 |

The evaluation principle is the taskbook's (lines 766 and 768). A shorter message that omits a
needed fact is worse, not better. The cost counted is end to end, with clarification and recovery
included.

## 2. What the first run tells this design

These are historical records. Most are cited through the companion proposal §2, which gives the
sources.

- **Selection, not form, carried the saving** (EXP-0024).
- **Form added nothing at matched length.**
  - In EXP-0019, packet senders at 150 content words carried 32.50 values against 32.83 for a note
    given the packets' rendered length (p = 0.72; H-0007 not supported). That is a sender-side
    measure of carried values, not receiver success (`research/hypotheses/H-0001-tbs-handoffs.md`,
    line 19; EXP-0019's record, line 92).
  - H-0001 is "not supported on any stage measured" (the same file, line 13).
- **The automatic sender path lost the values** (EXP-0034, EXP-0044). On EXP-0044's held-out tasks,
  with haiku, the sender-built packets succeeded 0.287 with linker v1 (over 7 tasks) and 0.597 with
  linker v2 (over 8; E44:819, 825).
- **The conventional arms were at or near the ceiling.** On EXP-0044, with haiku, full context
  succeeded 1.000 over 7 tasks (108 of 108 required checks) and the digest arm 0.992 over 8 (123 of
  124; E44:814-819, 829-832, 854).

The digest arm (arm 5) was a natural-language digest written by a model that saw the full context
and the message. That is close to this design's arm B. So a benchmark built like EXP-0044 would
leave no room for C to beat B. That is the ceiling effect the taskbook forbids (line 816), and
§5.1, §5.3 and the ceiling guard of §4.2 are written against it.

## 3. Arms

**What is the same in every arm.** The receiver gets the same receiver instruction, the same task
statement and the same output limit; the arms differ only in the message. The output limit is set
before the pilot and recorded (§12). Where the receiver's interface has no output limit, the
receiver instruction states one word limit for the artifact, the same in every arm. Every arm
uses the identical task definition (taskbook line 814).

| Arm | Message | Produced by |
|---|---|---|
| **A** Full context | the task's **frozen intent**, then every permitted document under a `Document <id>:` line | `vnext_harness.render_full_context` (deterministic) |
| **B** Conventional model summary | an ordinary prose summary for the recipient, of **about N words**, where N is arm C's word count for the same task, stated in the summarizer prompt (second check R2). If the summary falls outside 0.9N to 1.1N words, the summarizer is prompted once more with the target restated; the second text is used whatever its length, recorded, and never truncated. For a task with no valid SFS, N is the median of C's word counts over the other tasks | the **sender model**, which sees the frozen intent and the full permitted context, with a frozen summarizer prompt |
| **C** Selected context as prose | the task's Selected Fact Set (SFS) rendered as prose | the **sender model** with a frozen selector prompt, which sees the frozen intent and the full permitted context and writes an SFS (`tbs.sfs/0.1`). The deterministic checks follow, then `selected_fact_set.render_prose` |
| **C\*** Gold facts as prose (recommended, §12) | the task's gold facts, written as an SFS, rendered by the same `render_prose`. Each statement is the gold's one-sentence statement, written by the task's author and checked in the human gold review. Missing facts carry their question and never their answer | the task's gold (deterministic) |
| **D** The same SFS as a TBS packet | the same SFS as C, rendered as a `tbs.packet/0.2`; the receiver reads its markdown rendering | `selected_fact_set.render_packet`, which calls the product's `tbs.packet02.build` and `render_markdown` |

**The frozen intent** (fresh check P1). The intent is part of the task file, frozen with it.
- As first built (session 5), `vnext_harness.assemble` took the intent from the SFS
  (`sfs["intent"]`), checked only its form, and wrote it at the head of arms A, C and D. So a
  selector could put an unsourced claim in all three arms, and the identity check would pass. The
  fresh check showed this on the smoke example.
- The rule proposed here: `assemble` takes the task's frozen intent, and refuses any SFS whose
  intent is not byte for byte the same. This is a harness change, listed in §10 item 3.
  - **Updated 2026-11-06 by session 7:** the harness half is built, and not yet independently
    reviewed (§9's dated note). The first text's "Until it is made, no run may start" now reads: no
    run may start until it is reviewed.
  - `assemble(task_id, context, sfs, summary=None, *, intent)` takes the frozen intent, and the
    CLI's `arms` takes `--intent TEXT`.
  - The driver writes the task id and the frozen intent. So a fault in either is a `HarnessDefect`,
    which stops the run, whatever else is wrong with the SFS. The harness checks these first.
  - The other defects are also a `HarnessDefect`: an invalid frozen intent, and arms C and D that
    differ.
  - Only an SFS that is not an object, or that fails its own checks, is a `SelectionFailure`.
  - In the CLI, a file that cannot be read is a third kind, `input_error`, which also stops the run.
- **Who writes the intent into the SFS** (second check R3). The sender driver does, not the
  selector model. The model's own intent line, if any, is recorded and discarded. So the byte check
  guards the driver, and a model that changes a quotation mark cannot void its SFS.

**The C/D identity rule** (taskbook line 796).
- `vnext_harness.assemble` refuses to return arms C and D unless `selected_fact_set.identity`
  passes. That check needs each delivered text to be byte for byte the canonical rendering of the
  SFS. It also needs the facts read back from the delivered texts alone to equal the SFS's facts,
  in order, with nothing added.
- Every task's identity record is stored. Every sender call and every identity check finishes
  before the first receiver call (§8).
- **A failed identity or intent check is a harness defect, not a selection failure** (second check
  R4).
  - It stops the run before any receiver call.
  - After a reviewed fix, the stored sender outputs are assembled again, with no new sender calls.
  - The fix is recorded as a dated deviation (§8).

**Same sender model for B and C.** B and C use the same sender model and see the same input. So C
against B compares the methods (a free summary, or structured selection with verification and a
template), not the models. C against C\* then comes nearest to separating the selector's own loss
from the template (§1).

**Verification in this benchmark** (fresh check P10).
- The deterministic checks are `selected_fact_set.problems` and `span_problems`: the form, the
  spans, at most one current value per key, `derived_from` ids, and a question for every missing
  fact.
- They do not check that the facts the task needs are present. That is the taskbook's Coverage
  Verification ("Check whether required facts are present", line 740), and the proposal's model-backed
  check (§4.2) does it. That check is not part of any arm here.
- So this benchmark does not test the proposal's cause C3 (no coverage check before sending).
  Whether to add a coverage-checked arm is for the founder (§12).

**Selection without the concept graph** (fresh check P9). The proposal's selection stage "expands
dependencies through the concept graph" (proposal §4.2). Raw documents have no concept graph, and no
such step exists in the infrastructure. Arm C here has no dependency expansion beyond the
selector's own `derived_from`. This differs from the proposal and is listed in §12.

**Sender order** (second check R13). The senders run task by task, in the assignment's seeded task
order: each task's selector, then its summarizer. Summarizers for tasks without a valid SFS run last,
once the median of C's word counts is known.

**Sender failures**, with one rule for both senders (fresh check P5).
- **Errors.** A sender call (selector or summarizer) that errors, refuses or returns nothing is
  retried up to 2 times. EXP-0044 allowed its digest writers "at most one retry each"
  (`research/experiments/EXP-0044/analysis_plan.md`, line 148).
- **Facts that fail a check.** A fact that fails a per-fact check (for example, a span that is not in
  the context) is removed, as proposal §4.2 intends ("refused before rendering"). Each removal is
  recorded.
- **A set that fails.** If the set fails as a whole (for example, two current values for one key),
  the selector gets one repair turn with the problem list. This is part of method C. B has no
  machine check, so it has no such turn.
- **If no valid SFS results,** C and D of that task score 0 on every required check in H1 and H2,
  and H3 leaves the task out (§4.2). If the summarizer still returns nothing, B scores 0 the same
  way.

**Elicitation is held fixed** (a difference from the proposal, §12).
- Each task ships a frozen **sender answers** document: the answers the sender gave to the task's
  material questions before sending. This stands in for proposal §4.2's Concept Elicitation output.
- It is part of the permitted context in every arm, and an SFS cites it like any other document
  (`selected_fact_set` choice 4).
- The elicitor itself is evaluated apart (§6.3), and does not enter the A to D decision.

**Arm C\*** is reported only and never decides. It is recommended because it is the contrast
nearest to selection alone (fresh check P2; second check R10). With 5 arms the Williams design has
10 rows, so the number of tasks is a multiple of 10 (§5.2, §7).

## 4. Hypotheses, outcomes and thresholds

### 4.1 Primary outcome: Task Completion Accuracy (TCA)

- **Per receiver run.** TCA is the share of the task's required checks that the final artifact
  passes. A required check passes when the artifact's slot for it holds the gold current value,
  after the checker's frozen normalisation (dates, numbers, units).
- **Uses, not mentions** (taskbook line 751, EXP-0047). The artifact is structured, with one slot
  per required value, so a value counts only where it is used. A value mentioned in a comment, a
  note or the questions field is not scored.
- **Per (task, arm).** The mean over the R receiver runs.
- **The analysis unit is the task.** Every task weighs the same. This differs from EXP-0034's frozen
  `compare`, which pooled checks over tasks (E44:816-818). The pooled figure is reported as well,
  for comparison.
- **Receivers.** The deciding receiver is the one named before the run (§12). The second receiver is
  reported, and does not decide.
- **The primary sender-side measure** is Critical Fact Coverage (§4.3), which is selection recall
  against the gold facts. The companion proposal makes selection recall "a primary measure, not an
  assumption" (its §6). It is reported first for every arm, with intervals, but no hypothesis is
  decided on it, because the taskbook judges end-to-end task execution (line 768). The founder may
  make it a deciding measure (§12).

### 4.2 Hypotheses and decision rules

- **Notation.** d(X, Y) is the mean over tasks of TCA(X) minus TCA(Y). Intervals are paired t
  intervals over tasks; the bootstrap is reported beside them (§8).
- **Length is measured on the message alone** (fresh check P4; second check R8).
  - The **length conditions** use the words of the arm's message text, as `vnext_harness.measure`
    counts them before any call. Shared prompt parts (the instruction and the task statement) would
    otherwise shrink the gap between arms.
  - Words do not capture token density. A key-dense message can carry more tokens per word than
    prose. So the message's own token count is reported beside the word count, with the C to B
    ratio of each. The message's token count is the receiver's prompt tokens less those of one
    fixed call with an empty message.

| Id | Hypothesis | Decided as | Prediction stated now |
|---|---|---|---|
| **H1** (primary, Q1) | C completes tasks better than B | In this order (second check R1): **C worse** if the upper bound of the two-sided 95% interval of d(C, B) is below 0. Then **ceiling: not informative** if B's mean TCA is 0.95 or more, since +0.05 would be out of reach. Then **supported** if the lower bound of the 95% interval is above 0, d(C, B) is at least +0.05, and C's mean message words are at most 1.10 times B's. **Length not matched** (not decided) if both accuracy conditions hold but the length condition fails. **Not supported** in every other case, with any length mismatch noted. The power figures of §5.2 assume the length condition holds; B's word band (§3) is there to make it hold | no direction is predicted. The first run's digest arm was near the ceiling, and its automatic senders lost values |
| **H2** (secondary, Q1; tested only if H1 is supported, so Q1's error rate stays at one-sided 0.025) | C is not worse than A by more than 0.05 | **Non-inferior** if the lower bound of the 95% interval of d(C, A) is above −0.05, C's mean message words are at most 0.5 times A's, and the sensitivity analysis of §8 that leaves out tasks with failed runs agrees. Otherwise **not shown**. If H1 is not supported, H2 is **not tested**, and d(C, A) with its interval is reported as an estimate only | non-inferiority is uncertain. At 60 tasks, this test has power 0.969 if the SD of the per-task differences is 0.10, 0.719 at 0.15 and 0.474 at 0.20 (§5.2) |
| **H3** (primary, Q2) | D and C differ in TCA | **D better** if the 95% interval of d(D, C) is above 0; **D worse** if it is below 0; **equivalent within ±0.10** if the 90% interval (two one-sided tests at 0.05) lies inside (−0.10, +0.10); **inconclusive** if none of these holds. A direction and equivalence can both hold, and are then both reported ("D better, by less than 0.10"). Whether the 90% interval also lies inside ±0.05 is reported. H3 uses only the tasks with a valid SFS (below) | equivalent or inconclusive (form added nothing at matched length in EXP-0019, §2) |

- **Multiplicity.** H1 and H3 answer the taskbook's two separate questions, and each is decided at
  its own level, with no correction between them. The alternative, for the founder (§12), is
  Bonferroni over the two: one-sided 0.0125, which needs 62 rather than 51 tasks at SD 0.25 (§5.2).
- **The ceiling guard.**
  - For H1 it is the condition in the table: B at 0.95 or more.
  - H2 and H3 have no guard. A non-inferiority or equivalence result at the ceiling is reported as
    such, with both arms' means beside it, because it is still a result about these tasks.
- **Tasks without a valid SFS.**
  - In H1 and H2 they count, with C at 0 (§3), because selection failed there.
  - H3 leaves them out, because D and C would both be 0 by rule. That would add a difference of 0
    that says nothing about format, and would push the result toward "equivalent" (fresh check P6).
  - How many tasks are left out is reported. If more than 10% of the tasks have no valid SFS, H3
    is reported as **"not decided: data quality"**.
  - So H3 measures the format effect **on tasks where selection succeeded** (second check R12). At
    the 10% limit, 54 tasks remain. Equivalence within ±0.10 then has power 0.794 at SD 0.25 and
    0.955 at SD 0.20 (`sample_size.out` §2h).
- **H2's length condition** is on the message, the recipient's burden.
  - The total cost is different. Arm C's sender reads the whole context, so for one recipient, C's
    total model tokens (selector plus receiver) are expected to be higher than A's.
  - The companion proposal §6 says the same: selection "cannot be amortised over messages the way a
    standing workspace could".
  - Total tokens are therefore reported (§6.2) and never hidden behind the length condition.

### 4.3 Secondary outcomes (reported for every arm; none decides)

| Metric (taskbook lines 824 to 834) | Level | Definition | How measured |
|---|---|---|---|
| Critical Fact Coverage (the primary sender-side measure, §4.1) | message | share of the task's gold critical facts that the message carries as current | the labeller, for B, C, C\* and D alike (fresh check P23). For C and D, a deterministic figure from the SFS (a current fact whose value equals the gold value) is reported beside it as a cross-check. A carries every stated fact by construction |
| Current-Value Accuracy | artifact | share of required checks on **changed keys** (keys with an older, rejected or superseded value in the context) that pass; and the **stale-use rate**, the share of those slots that hold an older value | frozen checker (uses, not mentions) |
| Semantic Fidelity | message | share of the message's factual statements that the labeller judges supported by the permitted context, with the right status | labeller. A is the frozen intent plus the context, so 1 by definition once the frozen-intent rule of §3 holds |
| Task Completion Accuracy, strict | artifact | share of runs that pass every required check, use no stale value and make no unsupported inference | frozen checker |
| Unsupported Inference | artifact and message | artifact: share of missing-fact slots, and of any slot with no support in the context, filled with a concrete value instead of the declared unknown marker (in the interactive condition, a value taken from the stand-in's answer counts as supported). Message: statements that the context does not support and that are not marked as an inference | checker (artifact); labeller (message) |
| Missing Dependency Rate | message and artifact | message: share of gold dependency facts (the inputs of derived values) not carried. Artifact: share of derived-value checks failed | labeller (message); checker (artifact) |
| Prompt Tokens | run | the receiver's input tokens as the provider reports them (input plus cache writes plus cache reads). The harness's characters, UTF-8 bytes and words for every message are recorded before any call. Shared prompt parts are the same in every arm, so they shrink ratios; the message's own size is reported beside them | usage records through usage ledger v2; `vnext_harness.measure` |
| Total Model Tokens | task and arm | sender tokens (the summarizer for B; the selector and any repair for C and D, counted once per task and shown for both) plus receiver tokens (input and output) plus any interactive turns. Evaluation tokens (labeller, gold review) are reported apart | usage ledger v2 |
| Latency | call and task | wall-clock of each sender and receiver call; per task and arm, the sum along the path | driver timestamps |
| Clarification Turns | run | one-shot: the questions in the artifact's questions field. Interactive (§6.1): question rounds and questions | checker; driver |
| Recovery Cost | run | one-shot: the number of required slots that are wrong, unknown or stale, each of which needs a correction. Interactive: the tokens and latency after the first receiver turn, plus the slots still wrong | checker; usage ledger v2 |

A composite is also reported: total model tokens per required check passed.

## 5. Tasks and sample size

### 5.1 The tasks

- **Previously unseen.** The tasks are authored after this preregistration is approved, by blind
  authors in fresh contexts from one frozen authoring brief. No sender, selector, summarizer or
  receiver prompt is developed on them.
- **New domains.** No domain repeats one of EXP-0024's, EXP-0034's or EXP-0044's tasks, or Cycle 1's
  paired-handoff tasks (E44:121-123). The tasks cover at least 12 domain families, at most 5 tasks
  each (so 60 tasks fit), with mixed artifact formats (YAML, JSON, markdown).
- **What each task contains** (a task schema to be built, `tbs.vnext-task/0.1`):
  - the sender's **intent**: short and underspecified, as a real message is, and frozen with the
    task (§3);
  - 4 to 8 **permitted documents** of mixed kinds (thread, decision log, specification, meeting
    notes, change log), plus the **sender answers** document;
  - the **artifact specification**: one slot per required value, a declared unknown marker, and a
    questions field;
  - the **gold**: critical facts with keys, current values, statuses and supporting spans;
    superseded, rejected and historical values; dependencies and derived values; constraints;
    missing facts; and the required checks, the stale-use checks and the missing-fact checks over
    the artifact's slots.
  - A **missing fact** is one the task needs that no permitted document states, the sender answers
    included. Each has its question, and the answer the sender gives when asked. These answers form
    the **answer key**, which is in no arm's message or context; only the stand-in of §6.1 holds
    it.
- **Difficulty, frozen in the brief before any task is authored** (taskbook lines 816 and 818:
  "realistic opportunities for omission or misunderstanding"). Each task needs:
  - at least 10 required checks;
  - at least 4 of them on keys whose value changed in the context;
  - at least 2 derived values whose inputs sit in different documents;
  - at least 2 constraints;
  - at least 1 missing fact, with an unknown slot;
  - at least 3 distractor values (plausible values of other keys, or hypothetical values);
  - permitted documents of 5,000 to 10,000 words in all.
  
  Each of these numbers is a proposed value (§12).
- **Gold review** (taskbook line 811, "Independent or human-reviewed labels"). The first run's labels
  were all Claude models (proposal §6). Here a human reviews every required check and its span
  before the gold is frozen (who does it is for the founder, §12).

### 5.2 Sample size: 60 tasks, R = 3 runs per (task, arm), 2 receivers

- **The quantity that matters** is the standard deviation (SD) of the per-task difference between
  two arms. The first run's held-out analyses give anchors (`sample_size.out` §1, read from the
  `per_task_diff` of EXP-0034's and EXP-0044's registered comparisons):
  - **Arms that carry different values** (3S against 2 or 5; 3S2 against 2, 5 or 3S): 14 rows over
    7 to 12 tasks each. Their SDs run from 0.198 to 0.294, with a median of 0.2524.
  - **Two linkers on the same author workspaces** (3L2 against 3L): 0.207.
  - **Arms both at the ceiling** (3 against 2): 0.000 to 0.073, which says nothing about tasks
    built to avoid the ceiling.
- **The design point:** SD 0.25, about the median anchor, not the smallest one (fresh check P8). The
  minimal important difference for H1 is 0.10. Tasks needed for one-sided α 0.025
  (`sample_size.out` §2a; normal approximation with a t correction):

  | Difference | Power | SD 0.10 | SD 0.15 | SD 0.20 | SD 0.25 | SD 0.30 |
  |---|---|---|---|---|---|---|
  | 0.10 | 0.80 | 10 | 20 | 34 | 51 | 73 |
  | 0.10 | 0.90 | 13 | 26 | 44 | 68 | 97 |
  | 0.05 | 0.80 | 34 | 73 | 128 | 198 | 285 |

  The fresh check computed the exact noncentral-t power. The approximation is optimistic by at most
  0.004, and 51 tasks at SD 0.25 give 0.7999. So, by the exact computation, 52 is the smallest number
  of tasks with power 0.80 at SD 0.25.
- **Proposed: 60 tasks.** That is above 51, and a multiple of both Williams designs: 4 rows for arms
  A to D, and 10 for A to D with C\*. 52 is a multiple of 4 only. At 60 tasks (`sample_size.out`
  §2g):
  - **H1** (difference 0.10, one-sided 0.025) has power 0.864 at SD 0.25 and 0.969 at SD 0.20,
    if the length condition holds.
  - **H2** (margin 0.05, true difference 0) has power 0.969 at SD 0.10, 0.719 at SD 0.15 and
    0.474 at SD 0.20. It is underpowered unless C and A are close on most tasks.
  - **H3, equivalence** (two one-sided tests at 0.05, true difference 0):
    - with a ±0.10 margin, power 0.847 at SD 0.25 and 0.972 at SD 0.20 (0.794 and 0.955 at 54
      tasks, §4.2);
    - with a ±0.05 margin, only 0.972 at SD 0.10, 0.638 at SD 0.15 and 0.209 at SD 0.20.
    - Hence the ±0.10 decision margin, with ±0.05 reported.
- **Not relied on: R = 3.** Three repeats reduce noise within a task, and the anchors came from 2
  repeats per task, arm and receiver (all 144 entries of EXP-0034's `by_task` record `"rows": 2`;
  EXP-0044's `analysis_plan.md` line 82). The reduction is not quantified, and the design point
  does not assume it.
- **Alternatives for the founder** (§12), noting the Williams rows:
  - **52 tasks** without C\* (power 0.810 at SD 0.25, `sample_size.out` §2f; a multiple of 4, not of 10).
  - **Bonferroni over H1 and H3:** 62 tasks at SD 0.25 (`sample_size.out` §2b), so 64 for arms A
    to D or 70 with C\*.
  - **40 tasks**, the first draft's choice, rests on SD 0.20 (power 0.873 there, 0.694 at SD 0.25;
    `sample_size.out` §2e).
- **Call counts for 60 tasks with C\*** (`sample_size.out` §3, revised design):
  - one-shot receiver calls: 60 × 5 × 3 × 2 = 1,800;
  - the interactive condition, on the deciding receiver and arms A to D: at most 2,160 calls;
  - senders: 120 calls, plus at most 60 selector repairs and up to 2 retries per sender call;
  - labellers and the gold review on top.
- **Tokens and cost are UNKNOWN until measured.** Billing must stay on the existing subscription: the
  taskbook prohibits unapproved paid API billing (line 1061).

### 5.3 A pilot against the ceiling, on development tasks only

1. **Freeze the prompts first** (fresh check P11; second check R5).
   - The selector, summarizer, receiver and stand-in prompts are frozen before the pilot.
   - After the pilot, a prompt may be revised only for a listed kind of defect: output that breaks
     its schema, a refusal, a misread instruction, or a word target missed outside B's band.
   - A revision of the selector's or the summarizer's prompt is made to both alike where the defect
     is shared. Each is recorded with its reason. No prompt is tuned on pilot accuracy.
   - All prompts are frozen again before any confirmatory task is authored.
2. **The development tasks.** Author 8 development tasks with the frozen brief. They are never used
   in the confirmatory analysis, and are published as development data.
3. **Run the whole pipeline on them** to find defects. The calibration rule uses only arms A and B,
   and never the accuracy of C, C\* or D.
4. **The calibration rule** (proposed). The pilot passes if, on the deciding receiver, all three of
   these hold:
   - arm A's mean TCA is at least 0.80, so that the tasks are doable with everything and failures
     measure communication, not receiver capacity;
   - arm B's mean TCA is at most 0.90, which leaves room for H1's 0.10;
   - the mean message-word ratio of C to B is at most 1.10, so that H1's length condition can hold
     (second check R2). This uses C's length, not its accuracy.

   The pilot also reports the SD of the per-task differences between A and B.
5. **If the pilot fails,** the difficulty parameters of §5.1 are moved once, along a ladder fixed
   now: more changed keys, then longer documents, then more distractors. A new set of development
   tasks is authored. After a second failure, the founder decides. A failed length condition is
   answered by the summarizer prompt (item 1), not by the tasks.
6. **The order.** Confirmatory tasks are authored only after the parameters are frozen. The pilot's
   results are reported in full. This is not "regenerate a favorable test set" (taskbook line
   1057): it happens before any confirmatory task exists, on a fixed rule, and its calibration rule
   never uses the accuracy of C, C\* or D. Its known bias is in §11.

## 6. Conditions and secondary studies

### 6.1 Receiver conditions

- **One-shot (primary).** The receiver gets the receiver instruction, the task statement and its
  message, and returns the artifact. If something is missing it may fill the questions field and
  use the unknown marker.
- **Interactive (secondary, deciding receiver only, arms A to D; recommended, §12).** It has its own
  seeded 4-arm assignment (§7), because dropping C\* from the 5-arm rows unbalances the slots
  (second check R6: 12/18/18/12 or 18/12/12/18 at 60 tasks).
  - **Turn 1.** The receiver may return the artifact, or up to 3 questions.
  - **Answers.** A **stand-in sender** answers the questions. It is a model with a frozen prompt,
    the full permitted context and the answer key (§5.1), and it is the same in every arm.
  - **Turn 2.** The receiver then returns the artifact.
  - **Measured:** clarification turns, recovery cost, and the final TCA. Questions about facts the
    message omitted are told apart from questions about truly missing facts (labeller).

### 6.2 Cost reporting

- Total model tokens per task and arm, with the sender's share shown.
- Each arm's ratio to A and to C, with 95% intervals.
- No token result is reported without the TCA difference of the same comparison next to it.

### 6.3 Elicitation (secondary, separate)

- **Input.** The model-backed elicitor (`tbs/model_elicitor.py`, a candidate) sees the raw intent
  and the context without the sender answers document.
- **Measured.** Its questions are compared with the task's gold material questions: recall, and the
  share of questions that are not material. A labeller judges the matches.
- **Status.** Reported only. It decides nothing about A to D.

## 7. Randomization and assignment

- **Why an assignment, when every task gets every arm.**
  - The design is within-task: every task is run in all arms, so the task distributions are matched
    by construction (taskbook line 804).
  - Each receiver call is a fresh context, so no arm carries over into another inside a model
    receiver.
  - The seeded assignment fixes the **order** in which a task's arms are run and labelled. That
    balances, across the arms, drift in the model service over the run and labeller fatigue.
- **The algorithm** is `vnext_harness.assignment(task_ids, arms, seed)`, algorithm string
  "sha256-rank, Williams design (vnext_harness 0.1)":
  - tasks are ranked by SHA-256 of the seed, a salt and the task id, which does not depend on the
    Python version;
  - the arm order is seeded;
  - each task, in seeded order, takes the next row of a Williams design.
  - When the number of tasks is a multiple of the design's rows (4 for 4 arms, 10 for 5), each arm
    takes each slot equally often, and each ordered pair of arms is adjacent equally often.
- **Command:** `python3 -m research.benchmarks.vnext_harness assign --seed SEED --arms A B C D
  --tasks t01 t02 ... t60`.
  - Task ids, like arm ids, must be slugs (such as `t01`) or single capital letters, so `T1` is
    refused (wording corrected by session 7, from its fresh check K1). The harness docstring's first
    example, `--tasks T1 T2 ...`, failed with "items must be slugs or single capital letters" (fresh
    check P16). Session 7 changed it to `t01 t02 ...` (§9's dated note).
  - With C\* the arm list needs a single capital letter for it, for example `E`, because arm ids
    are single capital letters or slugs.
- **Verification** is `vnext_harness.verify_assignment(record, expected_hash=REGISTERED_HASH)`. It
  recomputes the record from its seed and compares the stored lists and the registered hash.
  - There was no CLI subcommand for it. Session 7 added
    `python3 -m research.benchmarks.vnext_harness assign --verify RECORD.json --expect HASH`. It
    requires `--expect`, compares every field as canonical JSON, and refuses a record file that
    gives a key twice (§9's dated note). It still needs the independent review before registration
    (§10 item 6).
- **The seed** (a choice for the founder, §12).
  - The harness accepts 1 to 64 characters from `A-Z a-z 0-9 . _ -` (its `_SEED` pattern).
  - Proposed: the founder chooses the seed, and records it in a dated entry after the confirmatory
    tasks and gold are frozen and their manifest hash is registered.
  - Nobody who authored tasks or wrote prompts sees it before then.
  - The assignment hash is then registered before any sender call.
- **Two assignments from the one seed.** The one-shot condition uses arms A, B, C, D and C\* (5
  arms, 10 rows). The interactive condition uses A to D (4 arms, 4 rows) with the same seed. Both
  are balanced at 60 tasks, and both hashes are registered.
- **The analysis seed** for the bootstrap is recorded in the same entry.

## 8. Analysis

- **Unit.** The task. Let y(t, a) be the mean TCA over the R runs of task t in arm a. For each
  comparison the analysis takes the paired differences y(t, X) − y(t, Y) and their mean.
- **Intervals** (fresh check P15).
  - The decisions use **paired t intervals** over tasks, which the sample-size reasoning assumes:
    95% two-sided, and 90% for the equivalence test.
  - Reported beside them are a paired percentile bootstrap over tasks (10,000 resamples, indices
    from SHA-256 of the analysis seed, the resample number and the draw number, so it does not
    depend on the Python version), and the count of tasks better, equal and worse.
  - If the bootstrap would give a different verdict, both verdicts are reported, and the verdict
    is marked as **method-sensitive**. The t verdict stands.
- **Order of the calls** (fresh check P14; second check R13).
  - The senders run task by task in the seeded task order (§3, sender order).
  - Every sender call and every identity check finishes before the first receiver call.
  - Every message is then frozen and hashed.
- **Amendments.**
  - Allowed only before the first confirmatory **sender** output exists, each one dated and with its
    reason.
  - EXP-0044's amendments closed in a similar way, at its first held-out reading (E44:158-159).
    Here the senders' outputs and B's lengths come first, so the rule closes earlier.
  - After that, nothing about the primary outcome, the hypotheses, the thresholds or the analysis
    changes (taskbook line 850).
- **Deviations** (second check R4).
  - A defect found after amendments close (in the harness, the checker or the labeller brief) is
    fixed only after review, and is recorded as a dated **deviation**.
  - The registered analysis and the corrected one are both reported.
  - A failed identity or intent check stops the run before any receiver call (§3).
  - Amendments and deviations are dated entries that cite the registered hash of this document,
    which they never edit.
- **Missing data** (fresh check P13).
  - A receiver call that errors or refuses is retried up to 2 times.
  - A run with no usable artifact after that scores 0 on every check, in the primary analysis.
  - A sensitivity analysis leaves out every task with such a run in any arm. H2's "non-inferior"
    needs it to agree (§4.2).
  - The data-quality limit is counted per arm and per receiver, over receiver runs. If more than
    10% of an arm's runs have no usable artifact, every comparison with that arm on that receiver is
    reported as **"not decided: data quality"**.
  - Sender failures are counted apart, by §3 and H3's rule in §4.2.
- **Model versions.**
  - Every call records the model id the CLI reports, and the CLI version.
  - A call answered by another model is re-run once. If it is still another model, the task is
    reported apart and left out of the primary analysis, with a sensitivity analysis that keeps it.
- **Secondary outcomes.** Means per arm with 95% intervals, and the same paired comparisons. No
  decisions and no multiplicity correction; they are labelled as secondary.
- **Second receiver.** The same analysis, reported as a replication. It does not decide.
- **No interim analysis.** The study stops early only for a safety, budget or authorization reason,
  as taskbook §15 lists.

## 9. The infrastructure this cites (session 5; PROPOSED, PENDING the founder)

| File | sha256 at `352760b` (the same as `research/experiments/C05/session05/final_hashes.txt`, 09:36:48Z) |
|---|---|
| `research/benchmarks/selected_fact_set.py` | `a546490dc667f5e75d61a02693f0feea0b5b25c0a8b2b91fe198cf02fa2c6353` |
| `research/benchmarks/vnext_harness.py` | `35fd5a2b2b9c9b5c3cf583c70765f05292d12b0f1c856c63fd331e24ba99be01` |
| `tests/test_selected_fact_set.py` | `f73eb63b325495df10530ae8456e805533f4ff8a8d584eb211b1dda6cee45462` |
| `tests/test_vnext_harness.py` | `cc6215b2e267e540a896c8f5945f519e6f9518a5b379a24ffc610cc8c2d68211` |

**Dated note, 2026-11-06, runner session 7.** The table above stays as it was: the state at
`352760b`. Session 7 changed two of the four files. Record: `research/experiments/C05/session07/README.md`.

| File | sha256 after session 7 (printed at 11:43:36Z) |
|---|---|
| `research/benchmarks/selected_fact_set.py` | unchanged: `a546490dc667f5e75d61a02693f0feea0b5b25c0a8b2b91fe198cf02fa2c6353` |
| `research/benchmarks/vnext_harness.py` | `4e2ba1976c5319e5e9863cd8919fd9ea321ede148bcf611d1578105c0aaffc61` |
| `tests/test_selected_fact_set.py` | unchanged: `f73eb63b325495df10530ae8456e805533f4ff8a8d584eb211b1dda6cee45462` |
| `tests/test_vnext_harness.py` | `22c037e16ead6cd94685106b8ee826623cc9a1f70262ad5d3dd2b5a2ad575548` |

(An intermediate version, `c725e488...` and `b55e1714...` at 11:28:00Z, was the one the fix-check
read; its findings L1 to L7 are answered in the version above.)

- **What changed.**
  - **P1.** `assemble` takes the task's frozen intent and refuses an SFS whose intent differs
    from it byte for byte (§3).
  - **P16.** The docstring's `assign` example is now valid (§7).
  - **The verifier.** `assign --verify RECORD.json --expect HASH` (§7, §10 item 6).
  - **After a fresh check of the change** (`research/review/c05/session07-harness-check/`, K1 to
    K11):
    - the mismatch message names the first differing code points;
    - verification compares every field as canonical JSON and refuses duplicate keys;
    - malformed `--expect` values and invalid seeds or ids are usage errors (exit 2);
    - refusals are `SelectionFailure` or `HarnessDefect` (§3), shown in the CLI as `kind`;
    - the help texts are clearer;
    - this document's statements of the old behaviour are updated, each marked with session 7 and
      its date.
  - **After a check of those fixes** (`research/review/c05/session07-fixcheck/FINDINGS_code.md`,
    L1 to L7):
    - the task id and the intent are checked before the SFS's own checks, so a driver fault is a
      `HarnessDefect` whatever else fails (L1);
    - every JSON file the CLI reads is read strictly (L2, L3);
    - `input_error` is documented (L4), the index is said to count from 0 (L5), and two more
      tests pin the refusal classes and a NaN in a record (L6);
    - §3 and §10 here are reworded (L7).
- **Tests.**
  - The two modules have 116 tests, all OK.
  - Session 7's mutation check (`research/experiments/C05/session07/mutate_check.py`) catches 34 of
    35 mutants. The survivor is equivalent: arm A built from the SFS's intent, once the byte check
    holds.
- **Review.** Not yet independently reviewed.
- **Not built.** The sender driver's half of P1: writing the frozen intent into the SFS, and reading
  it from a frozen task file (§10 items 1 and 3; fresh check K10).

- **What it provides.**
  - `tbs.sfs/0.1` with its checks: `problems`, `span_problems` and `verify`;
  - the canonical `sfs_digest`;
  - arms C and D, and the identity check;
  - `assemble`;
  - the seeded Williams assignment;
  - dataset manifests: `dataset_manifest` and `verify_manifest(root, manifest, expected_hash)`.
- **CLI.** The commands as the harness docstring gives them, updated by session 7 from its fresh
  check K1. The first text of this block lacked `arms --intent TEXT` and the `assign --verify` line.

  ```
  python3 -m research.benchmarks.vnext_harness check SFS.json [--context DIR]
  python3 -m research.benchmarks.vnext_harness arms SFS.json --task ID --intent TEXT --context DIR [--summary FILE]
  python3 -m research.benchmarks.vnext_harness assign --seed SEED --arms A B C D --tasks t01 t02 ...
  python3 -m research.benchmarks.vnext_harness assign --verify RECORD.json --expect HASH
  python3 -m research.benchmarks.vnext_harness manifest DIR [--verify MANIFEST.json [--expect HASH]]
  ```

- **Pinned by its tests.**
  - The example digest: `sha256:0b62a46d2282a6eb5e641e530183af1e2db1229afccf86032ff82e3af081c2c0`.
  - One assignment hash: `sha256:d1546a9d4dbe9cd4c503c83e972ddc2dd53489c04a115142499004f82d2cb91d`.
  - A change to the canonical form or to the algorithm fails these tests until someone makes it
    deliberately.
- **Checked by two development checks** by fresh contexts of the same model
  (`research/review/c05/session05-infra/`, `session05-fixcheck/`). They were not the cycle's
  independent review, which is due in the review phase.
- **Known limits.**
  - From session 5's record §6:
    - The checks bound what a fact may cite, not what it may claim.
    - Model tokens are UNKNOWN in the harness.
    - Arm B needs a model call.
    - Manifests do not record empty directories.
    - Arm D writes each statement on a line of its own.
    - The smoke example is tiny: there, arm A had 259 characters against C's 610 and D's 954.
  - From this proposal's fresh check, the harness half of each fixed by session 7 (the dated note
    above; the driver's half of P1 is not built):
    - The intent is taken from the SFS (P1).
    - The docstring's `assign` example fails (P16).
- **The hashes to register** are the ones at the registration commit. These will differ after the
  changes of §10 and the review; the table above is today's state, not a registration.

## 10. What must exist before a confirmatory run (none of it existed when first written)

(Heading and note updated 2026-11-06 by session 7: the harness parts of items 3 and 6 now exist, and
are not yet independently reviewed. The rest of every item does not exist; §9's dated note.)

Each item needs tests, an independent review on a clean copy, and its hash in the registration entry.

1. **The task.** The task schema `tbs.vnext-task/0.1` and its checks, with the frozen intent; the
   authoring brief with the difficulty rules of §5.1; a freeze tool that copies accepted tasks byte
   for byte.
2. **The artifact checker.** Slots, normalisation, and the required, stale-use and missing-fact
   checks; uses, not mentions.
3. **The senders.** The selector and summarizer prompts, and the sender driver: the retries, the
   removal record, the repair turn and the failure rule of §3. Also the change to `assemble` that
   takes the task's frozen intent and refuses an SFS whose intent differs (§3, fresh check P1; built
   by session 7, to be reviewed), and the gold-facts SFS for arm C\*.
4. **The receivers.** The receiver instruction, its output limit, and the driver for the one-shot and
   interactive conditions; the stand-in sender's prompt.
5. **The labeller brief.** Coverage, fidelity, unsupported inference in messages, and the elicitation
   matches; plus the human sampling rule (§12).
6. **The analysis code and the CLI.**
   - The analysis code: the t intervals and the SHA-256 bootstrap, every decision rule of §4, the
     ceiling guard, the data-quality rules and the sensitivity analyses.
   - An `assign --verify` CLI with `--expect` (built by session 7; to be reviewed).
   - A corrected `assign` example in the harness docstring (done by session 7; to be reviewed).
7. **The registration entry**, holding:
   - this document's hash once approved;
   - every hash above;
   - the dataset and gold manifest hashes, from `vnext_harness manifest`;
   - the seed and analysis seed;
   - the assignment hash;
   - the model ids for every role, and the CLI version.

Whether the frozen assets also join the trusted manifest is a pin, which is a human action (D-06;
`governance/PIN_PROPOSAL_C05.md`).

## 11. Risks and limits

- **C against B measures the pipeline, not selection alone** (§1). C\* gives the nearest
  selection-only contrast, and it is reported only. Even C against C\* differs in the statements'
  wording and length (second check R10).
- **The SFS check bounds citation, not truth.** A statement can cite a real span and still misstate
  it. Semantic Fidelity measures that, through a labeller.
- **No coverage check, no concept graph.** The tested arm C lacks two parts of the proposal's
  design (§3), so a negative H1 would not show that the full design fails.
- **B's limit depends on C.** If the selector over-selects, B gets a larger budget too. H1's
  length condition, on message words, reports whether the lengths really matched. B's words are
  checked against a word limit, while tokens are reported apart.
- **The pilot's ladder adds the very difficulties the SFS design addresses** (changed keys, longer
  documents, distractors). It is fixed now and applied on A and B alone. Even so, harder tasks of
  this kind may favour a selector with status words over a free summary. The per-task difficulty
  features are reported with the results.
- **The gold mirrors the SFS's structure** (keys, statuses, spans). Authors who write gold in that
  form may favour the selector, and a labeller may find C's and D's facts easier to match. The
  labeller's figure is used for every arm, and this risk is reported.
- **Format is visible.** Receivers and labellers can see which format they read. That is the
  treatment in D against C, but it means the labellers are only partly blind.
- **Same-family models.** If the authors, senders, receivers and labellers are all Claude models,
  shared style may favour one arm. The human gold review limits this, and the models used are
  recorded.
- **Sampling settings.** The subscription CLI may not let a temperature be set. If so, that is
  recorded as UNKNOWN (not settable), and R = 3 repeats carry the variability (taskbook line 807:
  "where supported").
- **The calibration can fail.** The confirmatory tasks may still sit at the ceiling. The ceiling
  guard then reports "not informative" for H1, not a null, unless C is clearly worse (§4.2).
- **A refusal-prone domain** can cost a task's rows: on EXP-0044, haiku's comparisons with arms 2
  and 3S rest on 7 tasks "because H38's rows were refused" (E44:881-882). The pilot should expose
  such domains.

## 12. Decisions for the founder (all PENDING)

**The design**

1. Approve, change or reject this preregistration as a whole.
2. Approve or change the decisions in the companion proposal §7. These cover the SFS as the unit of
   selection; whether the selector sees the message; the vocabularies; who labels; and the linkers
   as controls only.
3. The deciding receiver, the second receiver and the sender model, each by model id; the
   receivers' output limit.
4. n = 60 tasks with R = 3 and C\* (proposed); 52 without C\*; 64 or 70 under Bonferroni; or 40 (SD
   0.20).
5. **The thresholds.**
   - H1: above 0, at least +0.05, and a message-word ratio of at most 1.10.
   - H2: the margin of 0.05 and a message-word ratio of 0.5.
   - H3: the ±0.10 decision margin.
   - H1's order of verdicts: C worse first, then the ceiling guard at B ≥ 0.95, then the rest. H2
     and H3 have no ceiling guard.
   - H2 needs the sensitivity analysis to agree, and is not tested unless H1 is supported.
   - The data-quality limits of 10% (receiver runs per arm and receiver; tasks without a valid SFS
     for H3).
6. **The analysis rules.**
   - Multiplicity: no correction between H1 and H3 (proposed), or Bonferroni.
   - t intervals decide; the bootstrap (10,000 resamples) is reported.
   - Amendments close at the first confirmatory sender output; later defects are dated deviations,
     with both analyses reported.
   - Receiver calls that error or refuse are retried up to 2 times; a run without a usable artifact
     scores 0.
   - A call answered by another model is re-run once, and the task is then reported apart.
   - The message's token count, from one fixed call with an empty message, is reported beside its
     words.
7. **The tasks.**
   - The difficulty rules of §5.1 (10 checks, 4 on changed keys, 2 derived, 2 constraints, 1 missing
     fact, 3 distractors, 5,000 to 10,000 words).
   - The domain spread: at least 12 families, at most 5 tasks each.
8. **The pilot.** Its size (8 development tasks), its rule (A at least 0.80, B at most 0.90, and a
   C to B word ratio of at most 1.10), its ladder, and the prompt rules of §5.3 (frozen first;
   revised only for listed defects, alike for both senders, never on accuracy).
9. **The arms.**
   - The interactive condition (recommended), arm C\* (recommended), and the elicitation study.
   - B's word target: about N words, with N C's word count (or the median for a task without a valid
     SFS), and one more prompt outside 0.9N to 1.1N.
   - The sender rules of §3: 2 retries, the removal of failing facts, and one repair turn for the
     selector. The driver writes the frozen intent into the SFS.
   - The sender order: each task's selector, then its summarizer, in the seeded task order.
   - C\*'s statements: the gold's one-sentence statements, written by the task's author and checked
     in the gold review; missing facts carry no answers.
   - The interactive condition's own 4-arm assignment.
   - Whether arm B's message opens with the frozen intent, as A, C and D do. As built, B is the
     summary text alone (added by session 7, from its fresh check K11).
   - Whether the driver sets the SFS's task id as it sets the intent. Session 7's harness assumes
     so, and treats a mismatch of either as a harness defect that stops the run (added by session 7).
10. **Departures from the companion proposal** (fresh check P9, P10).
    - Elicitation is held fixed by a frozen sender answers document.
    - Selection has no concept-graph expansion.
    - No arm has the model-backed coverage check, so cause C3 is not tested. A coverage-checked arm
      could be added.
    - Critical Fact Coverage is reported first but does not decide.
11. **The labels.** Who reviews the gold. Whether every message label is reviewed by a human, or a
    seeded 20% sample, in which case all are reviewed if the sample's agreement with the model
    labeller is below 0.90.
12. **The seed.** Who draws it, and when (proposed: the founder, after the manifest hash is
    registered).

**The infrastructure's open choices (session 5)**

13. The five numbered choices in the `selected_fact_set` docstring: what is rendered; the rendering
    order; the vocabularies and their pairings; the sources; the input domain.
14. **Empty sources** (session 5's F7 and G1).
    - Proposal §4.1 lets a source be empty "only for `missing` facts and sender answers", and §6
      says "Derived values need `derived_from`".
    - The module is narrower on both counts. A source may be empty only for a `missing` fact or a
      derived **inference** (`role: inference` with `derived_from`), which must be grounded. Sender
      answers must cite the answers document (F10).
    - The founder may widen either rule.
15. The other kept rules (F10): `key` and `value` must be present (possibly empty), and `unknown`
    goes only with `missing`.
16. **Invisible characters** (F12, G4).
    - Now Unicode category Cf is refused in rendered text. That includes ZWNJ, ZWJ and the soft
      hyphen, so some legal text is refused, such as a zero-width non-joiner in Persian.
    - Other invisible characters are not refused: variation selectors, U+034F, Hangul fillers,
      U+2800 and private-use characters.
    - The options are in session 5's record §11.
17. The arms' wording differences, frozen as intended (F20). Arm C opens each role's paragraph with
    a sentence; arm D shows the role in an attribute, names keyless facts `fact N`, and shows the
    packet hash and status.
18. Statements that read like markdown lines in arm D, such as `- status: Rejected, do not use`
    (session 5's record §6). Refuse them, or accept them as part of the format.
19. Whether D is delivered as the markdown rendering (proposed) or as the packet's JSON.

**Governance**

20. A new authorization for the pilot and the confirmatory run (D-07). Neither may start in
    Cycle 05.

Founder decision: ___  Date: ___

## Appendix: where each of taskbook §11's requirements is answered

| Taskbook §11 (line) | Here |
|---|---|
| Arms A to D (778 to 792) | §3 |
| C/D isolate rendering; no packages with different facts (794, 796) | §3, the identity rule |
| Previously unseen tasks (802) | §5.1 |
| Seeded randomized assignment (803) | §7 |
| Matched task distributions (804) | §7 (within-task design), §5.1 (domain spread) |
| Comparable output budgets (805) | §3 (the same receiver output limit; B's limit is C's word count); H1's length condition |
| Recorded model versions (806) | §8, model versions |
| Controlled sampling settings where supported (807) | §11, sampling settings |
| Immutable input files; hash-verified datasets (808, 809) | §9, §10 item 7 (manifests and `--expect`) |
| Predefined evaluation criteria (810) | §4, §10 item 2 (the checker, frozen before any output) |
| Independent or human-reviewed labels (811) | §5.1 (human gold review), §12 item 11 |
| Uncertainty estimates (812) | §8 |
| Identical task definitions across arms (814) | §3 (what is the same in every arm) |
| No ceiling effect; difficult, realistic tasks (816, 818) | §2, §5.1 (difficulty rules), §5.3 (pilot), §4.2 (ceiling guard) |
| The metrics (824 to 834), with variance or intervals (836) | §4.1, §4.3, §8 |
| Hypothesis (842) | §4.2 |
| Primary and secondary outcomes (843) | §4.1, §4.3 |
| Acceptance threshold (844) | §4.2 |
| Sample size justification (845) | §5.2 |
| Dataset and randomization registered (846) | §5.1, §7, §10 item 7 |
| Hashes recorded (847) | §9 (today's), §10 item 7 (at registration) |
| Human governance approval (848) | §12 |
| Criteria not changed after outcomes (850) | §8, amendments |
| Cycle 05 scope: infrastructure, proposal, smoke tests only (854 to 858) | the status block; §10 |

## Addendum, 2026-11-06: the independent reviews (added by runner session 8; the text above is unchanged)

**The reviews.**
- **This document.** `research/review/c05/proposals/REVIEW.md`, topic `proposals`, of commit
  `1087174`: **PASS**, and **PASS** for acceptance gate G10 ("independently reviewable"). It names
  blockers for registration, not for G10: §10 items 1 to 7 must be built and reviewed, and its F5
  should be settled before the prompts are frozen. Its verdict says that all ten of its findings
  "should be fixed before registration".
- **The infrastructure this document cites** (§3, §7, §9). `research/review/c05/vnext-infra/REVIEW.md`:
  **FAIL**, for two reasons:
  - the C/D identity check does not read back arm D's delivered markdown (its F1);
  - a legal statement can forge lines in arm D's markdown (its F2).

  So §3's "the facts read back from the delivered texts alone" (lines 117 to 121) holds for arm C,
  but at `1087174` not for arm D's markdown.

  The same review has six more findings, and two of them qualify §3:
  - **Its F3 (low).** §3 lines 107 to 108 say that a fault in the task id the driver writes is a
    `HarnessDefect`. At `1087174`, a task id that is not a slug is a `SelectionFailure`.
  - **Its F6 (medium).** Arm A's document ids, which are file names, are not checked against the
    text domain, so a file name can forge lines in arm A. Arm A also drops each document's
    trailing newlines.
  - **Its F4, F5, F7 and F8 (low).** The `manifest` CLI, mutants the tests miss, the Python
    version's Unicode database, and combining marks.

  See the review for each finding's reproduction and proposed fix.

These notes are PROPOSED and PENDING the founder, and have had no check of their own. The
review's F1 is answered in `research/experiments/C05/session06/README.md`, and F7, F8 and F10 in
`research/proposals/CONTEXT_SELECTION_VNEXT.md`.

- **F2: H2 at the design point.** At SD 0.25, H2's power at 60 tasks is 0.326
  (`research/experiments/C05/session06/sample_size.out` line 76; the Reviewer's exact value is
  0.3314). H2 is tested only if H1 is supported, so its unconditional chance of "non-inferior" is
  lower still.
- **F3: the call counts.** §5.2's sender count (line 349) leaves out arm B's re-prompt (§3, line 90).
  Add at most 60 summarizer re-prompts. `sample_size.out` line 91 has the same omission; the script
  is not changed here.
- **F4: arm B and the frozen intent.** Arms A, C and D open with the frozen intent, and arm B is the
  summary text alone (§12 item 9). This is now a risk to H1 for §11: B's message may lack the task's
  own statement of intent, while B's word target N counts C's intent words. No default is chosen
  here; §12 item 9 stays with the founder.
- **F5 (medium): the quality of arm B's prompt.** B is H1's comparator, and the people who write its
  frozen summarizer prompt also designed C. Nothing in §3, §5.3 or §10 item 3 requires B to be a
  strong conventional baseline. A new §12 item 21 asks for a rule for B's prompt. The Reviewer's
  options:
  - (a) the arm-5 digest writer's prompt of EXP-0034 and EXP-0044, with only the word target added;
  - (b) a prompt written and reviewed by a context that did not design the selector.
- **F6: more choices for the founder.** New §12 items 22 to 26:
  - 22: the model ids of the labeller, the stand-in (§6.1) and the task authors. §10 item 7 asks
    for every role, and §12 item 3 names only three.
  - 23: who authors the tasks ("blind authors in fresh contexts", line 265).
  - 24: the interactive condition's limit of 3 questions (§6.1).
  - 25: the minimal important difference of 0.10 behind the sample size (lines 311 to 312).
  - 26: a token or cost ceiling for the pilot and the run (§5.2 gives them as UNKNOWN).
- **F9: the approximate table.** §5.2's table (lines 314 to 319) is a normal approximation with a t
  correction. Two of its cells are below the exact smallest n (the Reviewer's `exact_n_table.out`):
  - difference 0.10, power 0.80, SD 0.25: the table gives 51, but the exact n is 52, as the text
    says;
  - difference 0.05, power 0.80, SD 0.25: the table gives 198, at which the exact power is 0.7997.

  Line 222's "62 rather than 51" compares an exact n (62) with the approximate 51; the exact
  comparison is 62 rather than 52.

## Addendum, 2026-11-06: the infrastructure's fixes (added by runner session 9; the text above is unchanged)

These notes answer the `vnext-infra` review (FAIL; its F1 to F8; session 8's addendum above).
Record: `research/experiments/C05/session09/README.md`. PROPOSED and PENDING the founder.

**New hashes.** §9's tables and session 7's note under them stay as they were. At `ec49e32` the four
files still had session 7's hashes; session 9 changed all four.

| File | sha256 after session 9 (printed at 14:09:56Z) |
|---|---|
| `research/benchmarks/selected_fact_set.py` | `dd1040d5cc4fc44a65c0e568a5dce50d275894f5bf672c35b2a3fe7466bba2e1` |
| `research/benchmarks/vnext_harness.py` | `c0e6236a22f4983896b3f48138e4efe60581d690e45e0ba22bfcd64fc154b23f` |
| `tests/test_selected_fact_set.py` | `00564a1e8dc031443bb18b5d16077a273913a1cc5627f0a5c994ec863bb2fd0a` |
| `tests/test_vnext_harness.py` | `43110cf6ebe7146b97496076033303a896447671748d1678b654eda5f1b3e687` |

(Two earlier versions were checked, both in `research/review/c05/vnext-infra-fixes/`. The fix check
read the state of `fixes.diff` (13:30:28Z: `74dabf77…4aca`, `5944643e…489a`, `c66ca426…cd22`,
`e91cec28…a414`); its FX1 to FX5 are answered by `fixes2.diff` (13:54:40Z: `2421615b…f77a`,
`1abe95ce…9934`, `8623c630…4548`, `de6766ff…48cc`). A narrow second check read that state; its FY1
to FY3 are answered by `fixes3.diff`, which gives the version above.)

**What §3 says, now.**
- **The C/D identity rule (lines 117 to 121).** "The facts read back from the delivered texts alone"
  now holds for arm D's markdown too: `identity` reads it back with the new strict reader
  `parse_markdown`, and a renderer fault in the markdown fails the check (F1). The reader takes each
  field from its position in the layout. Whether a receiver reads a statement shaped like markdown
  as structure is item 18 below; no parser can settle it.
- **The task id (lines 107 to 108).** Now true as written: a task id that is not a slug is a
  `HarnessDefect`, checked first (F3).
- **Arm A (line 89).** Document ids are now checked against the SFS text domain (F6): `assemble`
  refuses such a context as a `HarnessDefect`, and `load_context` refuses such a file name. Arm A
  still drops each document's trailing newlines (now documented and pinned by a test), and a
  document's own text can still hold a line such as `Document x:`. New item 27.
- **The rest of the review.** F4 (the `manifest` CLI), F5 (tests for the surviving mutants M8, M18
  and R2) and F8 (combining marks) are fixed. F2 is open: items 18 and 19 (its evidence is the test
  `test_markdown_like_statements_are_read_by_position`). F7 is new item 28.

**New founder items for §12** (PROPOSED, PENDING the founder; Founder decision: ___ Date: ___):

27. Arm A's layout (`vnext-infra` F6): keep dropping each document's trailing newlines, or carry
    every document byte for byte; and whether to use document delimiters that a document's text
    cannot forge.
28. The text domain's dependence on the Python version's Unicode database (`vnext-infra` F7): refuse
    unassigned code points (category Cn) in rendered text, or record `unicodedata.unidata_version`
    and the Python version in the arms record and the registration, or pin the Python version for
    the run.

**The check of these fixes.** A fresh context checked them as a hashed patch on a clean copy of
`ec49e32` (`research/review/c05/vnext-infra-fixes/REVIEW.md`): **UNKNOWN**, with no high finding.
F1's fix held under attack (the review's faults and 13 more all fail identity; 89,856 fuzzed
non-canonical markdown texts, none accepted), and F3, F4, F6 and F8 are fixed without breaking
legal input; the pinned digest, assignment and arm texts are unchanged. Its FX1 (medium): the new
reader was not total, since a Clarify label of more than 4,300 digits raised `ValueError` (failing
closed). FX2 to FX5 (low): six mutants of the new checks that the tests missed, `--verify ""`,
the `input_error` kind for a refused file name, and two docstrings. Session 9 answered all five
(`fixes2.diff`: the label is no longer converted with `int`; new test cases; docstrings). A narrow
second check of `fixes2.diff` (`REVIEW_FIXES2.md` in the same folder) found FX1 to FX5 answered
correctly and gave UNKNOWN for one pre-existing gap, FY1 (low): `identity` still raised on a packet
JSON holding an integer of more than 4,300 digits. FY1 to FY3 (low) are answered by `fixes3.diff`,
which has had no check of its own.

## Note, 2026-11-06: the infrastructure after session 10 (added by runner session 10; the text above is unchanged)

PROPOSED and PENDING the founder. Record: `research/experiments/C05/session10/README.md`.

- **A review of session 9's code** (`research/review/c05/vnext-infra-fixes3/REVIEW.md`, of `ba8c39c`):
  **UNKNOWN**. The patch chain gives the committed files byte for byte, and `fixes3.diff` answers FY2
  and FY3. F1 (medium): `identity` still raised on a packet `tbs.packet02.load` accepts (digests
  recomputed) whose concept `attributes` is not an object; F2 to F4 low.
- **Session 10's answers** (`research/review/c05/vnext-infra-fixes3/fixes4.diff`): `parse_packet` checks
  the field types it relies on and reads the packet under a last guard; non-text keys and arm texts are
  problems; five tests; a mutation check of 11 mutants. A narrow fresh check of it (`REVIEW_FIXES4.md`):
  **UNKNOWN**; F1 to F3 answered correctly; FZ1 and FZ2 (low) left open for the founder.
- **New hashes** (sha256, printed at 14:49:21Z), replacing two of the four in session 9's table above:

| File | sha256 after session 10 |
|---|---|
| `research/benchmarks/selected_fact_set.py` | `a2d34e1a1c537b5baa620a2b65af10aa0a7e1e154fbb27e766d517ebcd90ea69` |
| `research/benchmarks/vnext_harness.py` | `c0e6236a22f4983896b3f48138e4efe60581d690e45e0ba22bfcd64fc154b23f` (unchanged) |
| `tests/test_selected_fact_set.py` | `f3b2f05e7f46dea0570387120154435713965c9baf4a1ccb50eb367ad2b31854` |
| `tests/test_vnext_harness.py` | `43110cf6ebe7146b97496076033303a896447671748d1678b654eda5f1b3e687` (unchanged) |

- No founder item is decided or changed; §12 items 1 to 28 stay as they are.
