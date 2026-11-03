# ADR-0003: Next research direction: large-content, multi-artifact handoffs

- Status: accepted (runner session 9, Cycle 1, 2026-11-03, after EXP-0017)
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
