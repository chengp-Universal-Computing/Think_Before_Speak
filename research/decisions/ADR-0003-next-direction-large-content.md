# ADR-0003: Next research direction: large-content, multi-artifact handoffs

- Status: accepted (runner session 9, Cycle 1, 2026-11-03, after EXP-0017). Amended in session
  10:
  - addendum 2 (after EXP-0018): the go consequences are not started, and the owner should
    review this;
  - addendum 3 (after EXP-0019): H-0007 is not supported, and the next step is H-0004 where loss
    exists.

  Amended in session 11:
  - addendum 4 (after EXP-0020): H-0004 is not supported with the request elicitor as-is. A
    coverage-oriented elicitor is proposed as one cheap dev test, after which Cycle 1's handoff
    line closes.
  - addendum 5 (after EXP-0021): the coverage candidate is not supported either, and the handoff
    research line closes for Cycle 1.
- Supersedes nothing. It follows ADR-0002 addendum 2, which stopped form comparisons on tasks
  of about 11 required values.

## Context

- **Handoff form.** Across EXP-0003 to EXP-0016 the handoff form had no measurable correctness
  effect at any stage:
  - receivers with the whole thread;
  - sender condensation at 300, 150, 75 and 40 words;
  - receivers of condensed handoffs.

  Every one of those tasks needs about 11 values. opus carries all 11 in 35 to 39 words of
  prose.
- **Packet costs.** The packet form's measured effects are costs. EXP-0017 tried the cheapest
  fix, compact rendering:
  - input tokens fell 7.2% without detectable harm, and it is adopted as an opt-in rendering;
  - haiku receivers wrote about 6% more output, so input plus output was flat (+0.6%), and
    they listed counterexamples as "excluded" values more often.

  Rendering alone does not remove the cost.
- **Elicitation.** H-0005 is supported on two independent model-labelled sets. The model
  elicitor is already an opt-in CLI option (`tbs elicit --model haiku`). Its next steps (human
  labels, and deciding what the elicitation gate protects) are owner items.
- **Cycle 2.** "Concept Protocol & Browser Integration" asks for references, dependency
  resolution, context closure, recursive inlining, cross-context communication tests and
  comparison against natural-language baselines. Those features matter only when the content
  is too large or too spread out for one short message.

The options named in the session 8 handoff:
- (a) a large-content benchmark, with 50 or more required values or multi-artifact work. This
  is the only regime where the form comparison is untested, and it is expensive to author.
- (b) more elicitation work.
- (c) the counterexample field's set-aside lines, addressed in rendering or in the receiver
  brief.

## Decision

**Next: (a), starting with a cheap pilot.**
1. **EXP-0018 (pilot, pre-register first).** Build one multi-artifact task deterministically
   from frozen dev work-order tasks:
   - W03 and W04 (`work_order_pilot2`, 22 required values);
   - plus W01 and W02 (`work_order_pilot`, EXP-0013), if they pass `--spec v2` once their content-listing last
     messages are removed. If they do not, they are left out and the reason is recorded. Task
     content is never edited.

   The threads are concatenated, or interleaved by message, under one short final request for
   every artifact. Every check is reused unchanged. Then:
   - blind isolated senders in both forms, with **no word budget** (the natural length is the
     question) and one budgeted arm;
   - receivers that see only the handoff.

   Pre-registered go rule: mean carried share below 0.95 in either form means loss occurs at
   natural length.
2. **On go:**
   - fresh blind-authored large tasks (50 or more values, several artifacts, cross-references
     between them) become the Cycle 2 cross-context benchmark;
   - H-0004 (elicitation before sending reduces rework) is tested there as a sender-side
     revision arm: the model elicitor reads the draft handoff and the work order (never the
     thread), lists gaps, and the sender revises. Its control is a sender revision pass with no
     elicitor questions.
3. **On no-go** (ceiling at natural length even with 4 artifacts): H-0001 is closed as not
   supported on every regime measured. TBS research then moves to elicitation (b) and to the
   Cycle 2 protocol features, judged on cost and on what they enable, not on handoff accuracy.

**Not next:**
- (c) as its own direction. Set-aside lines vary about 2x between runs of identical prompts
  (EXP-0017: 13 vs 24), and none of 103 reviewed matches (EXP-0013 6, EXP-0015 33, EXP-0017 64)
  was a real use.
- Any further rendering candidate, unless it is judged on input plus output tokens and on
  cost.

## Consequences

- One pilot session (about $2 to $5 of model calls) decides whether expensive authoring is
  worth it.
- The pilot reuses validated checks, so no new gold is needed. A merged thread is synthetic: a
  go justifies authoring real large tasks, and a no-go closes the question for content of this
  kind.
- Every result stays dev data. The held-out rule is unchanged.

## Addendum: feasibility check (same session, deterministic, no model calls)

Script: `research/benchmarks/multi_artifact.py` (`python3 -m research.benchmarks.multi_artifact
--report`). It checks the four frozen work-order tasks under `--spec v2` and matches every check's
patterns against every other task's thread and reference artifact.

- **W03 + W04 merge cleanly.** Both pass `--spec v2` as-is, and neither task's patterns match
  the other's thread or reference artifact. Together: 22 required values, 2 artifacts, about
  4,400 words.
- **W01 and W02 need preparation.**
  - Their 7 derived checks (W01 k13-k16, W02 k9-k11) have no `inputs`, which v2 requires. The
    merged file would need new `inputs` patterns, written and validated before any model output.
  - Their last messages (78 and 58 words) list the artifact's contents. Every non-derived
    required value is stated earlier in the thread, so cutting those messages loses no value.
  - W01's work order says "covering what the last message of the thread asks for", so the
    merged work order must be written fresh.
  - With all four tasks: 49 required values, 4 artifacts, about 8,600 words.
- **Cross-task pattern collisions** (task A's patterns matching task B's text):

  | A on B | in B's thread | in B's reference artifact |
  |---|---|---|
  | W01 on W02 | required k9, k14, k17 | required k9, k14 |
  | W01 on W03 | required k15 | none |
  | W01 on W04 | required k17 | none |
  | W02 on W01 | forbidden k17 | none |
  | W02 on W03 | required k4 | none |
  | W04 on W01 | required k9; forbidden k12, k18 | required k9; forbidden k12 |
  | W04 on W02 | required k9; forbidden k12 | required k1, k9 |

  Consequences for EXP-0018:
  1. Receivers must write each artifact in its own marked block, and each task's checks are
     scored only on its own block.
  2. A handoff cannot be split by artifact, so fidelity checks that collide are excluded from
     fidelity scoring by this pre-computed list. The list is fixed before any model output
     exists.
  3. The cheapest clean pilot is W03 + W04. It has 2 artifacts and 22 values, which is twice the
     content of EXP-0015/16 and still short of 50. Including W01/W02 reaches 49 values at the
     cost of new `inputs` patterns and collision exclusions.

## Addendum 2: EXP-0018 outcome and the plan change (runner session 10, 2026-11-03)

Record: `research/experiments/EXP-0018-large-content-pilot.md`. The pilot used all four tasks:
49 required values (37 scored for fidelity), 4 artifacts and an 8,453-word thread. It had 32 blind
senders and 98 receiver calls, cost $4.41, and was pre-registered at 13:51Z.

- **Registered outcome: go.** On the no-budget arm, the packet's mean carried share is 0.875,
  below 0.95. Notes are at 1.000.
- **Cause: one invalid packet, not content loss.** haiku wrote a 99-concept packet with one
  relation placed as its own field (`measured_by`). The validator rejects the packet, and the
  rule counts it as 0 values.
  - Every other handoff carried all 37 scored values: 8 of 8 notes and 7 of 7 valid packets.
  - Receivers stated 888 of 888 and 776 of 777 carried values.
  - Exploratory: the packet becomes valid and carries 37 of 37 once that one field is moved into
    `relations`.
- **At 150 words** both forms lose values (notes 0.902, packets 0.929). Neither the sender rule
  (4 / 1 / 3) nor the receiver rule (5 / 3 / 0) shows a signal.

### Decision

1. **The go's planned consequences are not started.** That means no fresh 50-plus-value tasks
   for a natural-length form comparison, and no H-0004 revision arm at natural length.
   - Both assume senders lose content at natural length. None did, in either form, at 4.5 times
     the earlier content, so both would start with no headroom.
   - This change of plan was made **after seeing the results**, and the owner should review it.
     The rule and its outcome stand as registered: go.
2. **H-0001 is not closed by rule**, because the rule said go.
   - On content it remains unsupported at every stage measured. The natural-length ceiling now
     holds at 4 artifacts and 49 values.
   - The one open lead is exploratory: at 150 words the direction favours packets in every
     fidelity scope (4 / 1 / 3 primary; 5 / 0 / 3 in a non-blind literal reading).
   - The rendering adds 21 to 50% to a packet's content words, so the lead may be length, not
     structure. It is recorded as **H-0007** (proposed).
3. **Next experiment (recommended): EXP-0019, a pre-registered test of H-0007.**
   - Design:
     - fresh isolated haiku senders on the frozen merged task (opus has no headroom at 150
       words: 0.993);
     - arms: note at 150 words, packet at 150 content words, and a **length-matched note** at
       about the haiku packets' mean rendered length (207.75 words in EXP-0018);
     - at least 12 senders per arm;
     - measure: fidelity under the EXP-0018 measure. Receivers are optional, because fidelity
       predicts them: carried values are stated 98% of the time and lost ones 7 to 10%.
   - Unpaired rules fixed in advance:
     - packet at 150 against note at 150 replicates the direction;
     - packet against the length-matched note separates structure from length.
   - Reading of the result:
     - a packet advantage over the length-matched note goes to fresh tasks before any claim;
     - none closes H-0001's last lead.
4. **Second: H-0004 where loss exists** (150 words, haiku senders lose 4 to 7 of 37 values). The
   product's model elicitor reads only the draft and the work order and lists gaps, and the
   sender revises. The control is a self-revision pass with no questions.
5. **Product item (not adopted yet): packet validity at scale.** A lossless repair (a field named
   after a relation type, holding known targets, moves into `relations`) and an import path
   that reports exact issues fit Cycle 2's protocol work. Evidence so far is 1 failure in 40
   isolated-sender packets. The repair exists only as exploratory code in
   `exp_0018_explore.repair_relations`.
6. **Pre-registration lesson.** A rule on mean carried share that counts an invalid handoff as 0
   values mixes format validity with content loss. Future rules register them separately.

## Addendum 3: EXP-0019 outcome (runner session 10, same session)

Record: `research/experiments/EXP-0019-tight-budget-length-matched.md`. Pre-registered at
14:10Z; 36 fresh haiku senders, $0.26.

- **H-0007 is not supported.** On the same 150-word content budget, packets carry more values than
  notes: 32.50 against 29.25 (p = 0.0001). A note at 208 words, the packet's rendered length,
  carries as many: 32.83 (p = 0.72 for packet > note).
- The packets rendered to 196.7 words on a 149.5-content-word budget. Their lead is those words.
- **H-0001 has no remaining lead** on this programme's tasks:
  - receiver-side quizzes and work orders;
  - sender condensation from 300 down to 40 words;
  - large content at natural length;
  - tight budgets with length matched.

  It stays "not closed by rule" because EXP-0018's registered outcome was go. The owner may
  close it.
- **Lesson.** A content-word budget favours packets by construction. Any future form comparison
  budgets what the receiver reads (rendered words or input tokens), or reports it.

**Next, replacing item 3 of addendum 2: H-0004 where loss exists.**
- Setup: 150 words on the merged task, with haiku senders. Notes lose 7 or 8 of 37 values there
  (EXP-0019: 29.25).
- Arms:
  - the product's model elicitor (`tbs/model_elicitor.py`) reads only the draft and the work
    order and lists gaps, and the sender revises within the same budget;
  - control: the sender revises with no questions.
- This tests the part of TBS that has support (elicitation, H-0005) on the handoff problem.
  Products of elicitation are judged on values carried per word the receiver reads.

## Addendum 4: EXP-0020 outcome (runner session 11, 2026-11-03)

Record: `research/experiments/EXP-0020-elicitation-before-sending.md`. Pre-registered at 14:24Z,
before any output. 12 elicitor calls and 72 revision calls, 0 errors, $0.65.

- **H-0004 is not supported** with the product's request elicitor used as-is.
  - Setup: EXP-0019's 12 haiku notes at 150 words (29.25 of 37 values). The elicitor (haiku,
    guideline v2 unchanged) read each draft and the work order. Isolated haiku revisions then
    revised within 150 words, 3 per arm, with or without its questions.
  - Values: guided 30.44, control 30.42 (p = 0.50).
  - Values per 100 words: guided 19.05, control 20.27 (p = 0.998).
  - Guided revisions were 10 words longer, dropped more values, and cost twice as much.
- **Reported:** a plain revision pass alone adds 1.17 values at the same length (11 / 0 / 1,
  p = 0.0005). This is the bar any elicitor arm must clear.
- **Exploratory:**
  - Questions that point at a lost value recover it: 27 times in 45, against 5 in 45 for the
    control.
  - But only 15 of 93 lost values drew one. The request guideline asks about openness in what is
    written; a lossy handoff's problem is omission.

### Decision

1. **Next (recommended, one cheap session): EXP-0021, a coverage-oriented elicitor candidate**, on
   the same 12 drafts. The design is EXP-0020's, with one change: the questions come from a
   coverage prompt. The prompt sees the draft and the work order, never the thread. For each
   artifact the work order asks for, it lists the values the colleague would need that the draft
   does not state, as questions.
   - Keep everything else unchanged: the revision prompt, a **concurrent** control, 3 revisions
     per arm, and both registered rules (values, and values per 100 words).
   - The candidate is designed after seeing EXP-0020 on this dev task, so a pass is dev evidence
     only. Before any product claim it needs fresh tasks, and a check that its questions are
     needed (blind labels).
   - It is not a change to `tbs/model_elicitor.py` or its guideline. The request elicitor's
     evidence (H-0005) is about requests and stands.
2. **After EXP-0021, whatever its result, Cycle 1's handoff research line closes.** The cycle
   report summarises it, and Cycle 2's protocol work (references, dependency resolution, context
   closure) is planned on cost and on what it enables. If EXP-0021 passes, the candidate and a
   fresh-task test carry into Cycle 2.
3. **Not adopted:** a "revise before sending" step in the product. Its +1.17 values come from a
   reported comparison, not a registered rule, on one dev task. A product step would need its own
   pre-registered test.

## Addendum 5: EXP-0021 outcome and the end of Cycle 1's handoff line (runner session 11, same session)

Record: `research/experiments/EXP-0021-coverage-elicitor.md`. Pre-registered at 14:40Z, before any
output. 12 coverage-elicitor calls and 72 revision calls, 0 errors, $0.48.

- **The coverage candidate is not supported.**
  - Values: guided 30.61, concurrent control 30.42 (7 / 4 / 1, p = 0.29).
  - Values per 100 words: 19.17 against 20.23 (p = 0.9995).
  - Guided revisions were +9.7 words, over budget 30 times in 36 (control 15), and cost 2.2 times
    as much.
- **The plain revision pass replicated exactly:** +1.17 values over the draft (11 / 0 / 1,
  p = 0.0005) in both concurrent controls.
- **Exploratory:**
  - The candidate's questions repeated the request elicitor's topics.
  - Its "unlock" questions all asked *when* the unlock happens, and the write-freeze flag was never
    recovered (0 of 36). When it asked for the source instance, the old host was recovered (lost 18
    of 36 against 33).
  - It never asked for the DNS record, the prod queue or the 429 status.

### Decision

1. **Cycle 1's handoff research line closes.** On this programme's dev tasks:
   - **form** (H-0001, H-0007): no effect beyond length at any stage measured;
   - **loss** appears only under a tight budget;
   - **elicitation before sending** (H-0004): neither the product's request elicitor nor a coverage
     candidate beats a plain revision pass with no questions, on values or per word.
   - **Robust effect:** a sender that rereads the thread against its own draft adds about 1.2
     values at the same length (reported, replicated in two concurrent controls).
2. **Not adopted:**
   - any elicitor change. `tbs/model_elicitor.py` and its request guideline stay as they are, and
     H-0005's evidence about requests stands;
   - a product revision step. The revision pass is a reported comparison on one dev task.
3. **Next: plan Cycle 2.** Cycle 2's objectives are concept references, dependency resolution,
   lexical scope, context closure, recursive inlining, portable packages, the MV3 extension, and
   comparison against natural-language baselines.
   - The plan is written as an ADR (ADR-0004), and judged on cost and on what the features enable.
   - Handoff accuracy has no headroom on this programme's tasks, so it is not the yardstick.
   - Cross-context tests should measure what a receiver can do without the sender's context, such
     as resolving a reference to a concept defined elsewhere. They must budget or report what the
     receiver reads (EXP-0019 lesson).
