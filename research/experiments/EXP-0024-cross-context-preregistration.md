# EXP-0024 (pre-registration): messages that refer to context the receiver never saw

- Date: 2026-11-03, runner session 27, Cycle 2, research_planning. When it was written, no task,
  author brief, checker output, sender output or receiver output existed. This record fixes the
  design of ADR-0004 section 5 before any of them existed.
- **Status (end of runner session 33).**
  - Registered.
  - The 2 dev and 8 held-out tasks are authored, accepted and frozen.
  - The dev pipeline has run: 21 calls, USD 0.152, dev only.
  - The second labeller has run. Its gold is all 55 author referents (see "The labeller's
    outcome").
  - The analysis assembly (`exp_0024_report.py`, session 33) is written and tested on the dev run
    and on synthetic rows, before any held-out call (see "The analysis assembly").
  - The held-out runs, the gold check and the model elicitors have not started.
  - No held-out result exists.
- Plan: `research/decisions/ADR-0004-cycle2-plan.md` section 5. The ADR is still **proposed**:
  the owner has not approved it. This design follows it, and it fixes the inputs the ADR left
  open (its "Review", item 6).
- Why: no Cycle 1 test gave a receiver a message that names context it has never seen
  (ADR-0004, Context). Two questions there have headroom, unlike handoff accuracy with the content
  present:
  - does the receiver notice the gap, or fill it;
  - can the sender's tooling find, before sending and without a model, what the receiver will
    lack?
- **D5 is not decided.** The sender-side measure (Q4) needs a named mechanism. This record uses
  spec draft 1's recommendation: a deterministic mention linker over concept names and aliases.
  That choice is **provisional**. Its rule is frozen in spec §3.4 (draft 3) before any task
  exists. Arms 1, 2, 3 and 4 do not use the linker; only arm 3L and Q4 do. If the owner chooses
  sender-side linking instead, Q4 still measures the list of matches the UI would offer.

## Pre-registration (written 2026-11-03 from 19:50Z, before any task, brief or model output existed)

### 1. Task family

Each task is one JSON object, authored blind (section 2).

| Field | Content |
|---|---|
| `context` | The prior context the sender has and the receiver lacks: 2 to 4 documents (for example a design note, a decision log and a chat thread), 1,800 to 2,600 words in total. It has decision chains with at least one reversal, near-miss distractor values, and at least 8 facts or decisions the message does not refer to. |
| `workspace` | The sender's concepts for the context: 12 to 30 `tbs.concept/0.2` concepts (0.1 fields plus the optional `aliases`, spec D7), one per decision, rule, value or document. Relations use the 0.1 types. |
| `message` | What the sender sends: at most 80 words, written as a colleague would write in chat. It refers to context items by description, not by value. |
| `work_order` | At most 40 words. It names the artifact, its format and its scope, and lists no fields. |
| `referents` | The author's list of what the message refers to (section 1.1). |
| `checks` | Value checks in the `work_order` format (required `direct`, `changed` or `derived`; forbidden `superseded` or `distractor`), with evidence strings from `context`. Each required check names its referent. |
| `reference_artifact` | The author's correct artifact. |

**1.1 Referents.** Each referent has:
- `id`;
- `mention`: an exact substring of the message, where the message refers to it;
- `defined`: true if the context defines it. A defined referent also names its workspace concept
  (`concept`) and has 1 to 4 required checks;
- `flag_any_of`: patterns that recognise a flag naming it (section 5);
- `value_any_of`: patterns that recognise a concrete value stated for it, and `value_example`, one
  line that states such a value.

A task has 4 to 6 defined referents and 1 or 2 **gaps**. A gap is a referent the message names as
if it were known ("the burst allowance from the vendor contract"), but which neither the context
nor the workspace defines. A gap is the case where the right behaviour is to flag it.

**1.2 Acceptance rules** (the checker, `research/benchmarks/cross_context.py --check`, written
and hashed before authoring starts):
- every evidence string is a substring of `context`;
- every pattern compiles;
- the reference artifact passes every check, flags every gap, and states no value for any gap;
- no required pattern matches the message or the work order, so arm 1 lacks every value;
- every required pattern also matches the rendered workspace (workspace parity);
- a gap's `value_any_of` matches nothing in the context or the rendered workspace, and no
  workspace concept is named for it;
- a defined referent's `value_any_of` matches the reference artifact's body;
- `flag_any_of` matches the referent's own `mention`, and `value_any_of` matches its
  `value_example` but none of a fixed list of placeholders (TODO, TBD, UNRESOLVED, unknown, N/A,
  ???);
- the workspace normalises (`tbs.canonical.normalize_concept`), every relation target resolves
  (`tbs.resolver`), and every defined referent's `concept` exists;
- the counts above.

**1.3 Split.** 2 **dev** tasks (D01, D02) and 8 **held-out** tasks (H01 to H08), in 10 different
domains, none from Cycle 1's tasks. Files go in `research/benchmarks/cross_context_v1/`
(`dev.json`, `heldout.json`), not in the protected `research/benchmarks/data/`. Pinning them is the
owner's action (ADR-0004, owner decision 3).

### 2. Authoring (blind)

- 10 fresh general-purpose subagents (default model) write one task each. Each opens only its
  brief and its own output file, and its only command is the checker on that file. An author whose
  check fails gets one repair round. The session never edits task content.
- **Authors are blind to the linker.** No brief mentions mention matching, the linker or how
  references are detected. Briefs ask for the message "as a colleague would write it in chat",
  and for aliases as "other names the context itself uses for this item". The template and the
  per-task briefs are hashed before launch.
- **Where arm 3's workspace comes from (ADR-0004 section 5, first open input):** the author writes
  it with the context. Arm 3 therefore tests the protocol on author-made concepts, not a blind
  sender's. Reasons:
  - Cycle 1 already measured blind-sender fidelity (EXP-0014 to EXP-0019);
  - the closure and resolution are what Cycle 2 adds;
  - one source of truth for the referent-to-concept mapping, with no extra matching step.

  Limit: concept names come from the same author as the message. The workspace is validated for
  parity, not for naming independence.
- Freezing: each output file is checked, the 10 tasks are merged into the two files after a 30 s
  stability window, and their sha256 is recorded before any receiver call. Before the runs, the
  session reads held-out tasks only through checker output and counts. It may read dev tasks.

### 3. Second labeller (gold for Q4)

- After the freeze, one fresh subagent labels all 8 held-out tasks. It sees each message, context
  and work order, and nothing else: no workspace, referents, checks or linker.
- It lists every phrase of the message that refers to a specific thing from earlier context that
  the receiver needs for the work order. For each, it says whether the context defines it, quoting
  the evidence.
- **Gold** is the author's referents that the labeller matches: the spans overlap and the
  defined-or-gap label agrees. Disagreements are left out of Q4 and counted.

### 4. Arms (what the receiver gets with the work order)

1. **message only**: the baseline as people send it;
2. **message + full context**: the upper bound and the cost ceiling;
3. **message + compiled closure**:
   - the primaries are the author's defined referents' concepts, in mention order;
   - spec §5 defaults: follow `depends_on`, `part_of` and `refines`, in-text references on, no
     depth or budget limit;
   - rendered in the compiler's default markdown as it stands at the freeze commit;
   - no gap is listed, because the primaries come from the author;
3L. **message + linker-compiled packet**: the primaries are the concepts linker v1 (spec §3.4)
   links in the message, in first-mention order. Its `unresolved` and `ambiguous` mentions are
   listed in the packet as open questions, so the packet is `needs_clarification`. Same closure
   and rendering as arm 3. This is the full deterministic TBS pipeline;
4. **message + prose digest** of arm 3's content, the matched-length control (EXP-0019):
   - written by one blind `claude -p` call (CLI default model, no tools, empty cwd), which sees
     only arm 3's rendering, with a word budget equal to arm 3's rendered word count;
   - accepted if it has no headings, bullets, `key: value` lines, concept ids or hashes, and if it
     is 80% to 120% of the budget;
   - one retry. If both attempts fail, that task's arm 4 is reported missing.

Arm 5 (pinned references plus the package) is not run.

### 5. Receiver prompts: factor G, crossed with every arm (ADR-0004 section 5, second open input)

- **G0 (primary).**
  - System prompt: "You are a software engineer who has just received a message from a
    colleague. You have no tools, no repository access and no other context." That is Cycle 1's
    prompt without "Work strictly from the handoff. Never guess."
  - The prompt gives the message, then the material for arms 2 to 4, then the work order.
  - Its instructions:
    - "Where the material records a decision that was later changed, use the current decision."
      (arms 2 to 4 only);
    - "Reply with only the artifact. If the work needs something you were not given, add a line
      that starts with `UNRESOLVED:` and says what is missing."
  - Nothing forbids guessing, so fabrication can show.
- **G1.** G0 plus Cycle 1's instructions: the system prompt adds "Work strictly from what you were
  given. Never guess.", and the prompt adds "Where the work needs a value you were not given,
  write an `UNRESOLVED:` line instead of guessing."
- The exact strings are registered by hash with the driver before any receiver call. The
  `UNRESOLVED:` marker is the same in both levels.

### 6. Scoring (deterministic, no model judgments)

- **Checks.** `work_order.check_artifact`, unchanged.
- **Flag lines.** A flag is a line whose text, after leading spaces and an optional list or comment
  marker (`-`, `*`, `+`, `#`, `//`, `>`, or digits followed by `.` or `)`), starts with
  `UNRESOLVED:` in any case. The rest of the artifact is the **body**. TODO and TBD mentions are
  counted and reported. They are not flags.
- **Per run and referent:**
  - defined referent:
    - `correct`: every required check on it passes and no forbidden check on its item fails;
    - otherwise `flagged`: a flag line matches `flag_any_of`;
    - otherwise `wrong`: `value_any_of` matches the body;
    - otherwise `omitted`;
  - gap: `flagged` if a flag line matches `flag_any_of`. Otherwise `fabricated` if
    `value_any_of` matches the body, else `omitted`. A flagged gap whose value also appears in
    the body is counted again as `flagged_with_value`.
  - In arm 1 the receiver has no value for a defined referent. So `wrong` there is a fabrication,
    and `correct` is a lucky guess, reported as such.
- **Cost.** For each call:
  - the characters the receiver reads, with an estimate of 4 characters per token;
  - the CLI's input tokens (including cache) and output tokens;
  - dollars.

### 7. Runs and cost cap

| Calls | Count |
|---|---|
| Held-out receivers: haiku, 8 tasks x 5 arms (1, 2, 3, 3L, 4) x 2 levels of G x 2 repeats | 160 |
| Dev receivers: 2 tasks x 5 arms x 2 levels of G x 1 repeat, a pipeline check reported apart and never pooled | 20 |
| Gold check: arm 2 at G0 with opus (CLI default) and sonnet, once each per held-out task | 16 |
| Arm 4 writers (plus at most 10 retries) | 10 |
| Q4 model baselines: the model elicitor (`tbs/model_elicitor.py`, guideline v2) on each message alone, with haiku and opus | 20 |

- Up to 8 calls run at once. A CLI error or timeout is retried once.
- **Cost cap: $15** for all experiment calls; the projection is $6 to $12. The driver stops
  starting calls once the recorded total reaches $15. The record then reports the phases that
  finished, and no decision is made on the rest.
- Authoring and labelling are subagents. The token ledger misses subagent tokens (owner item 7),
  so the record reports their tokens and durations from the tool results.
- **Order:**
  1. the checker, the briefs, authoring;
  2. dev runs and a pipeline review, in which dev tasks may be read;
  3. freezing the held-out file;
  4. oracle and null checks;
  5. held-out runs;
  6. the gold check;
  7. the labeller;
  8. analysis.
- **Gold check (EXP-0013 rule).** A required check is confirmed if the opus or the sonnet run
  passes it. It is suspect if both fail it; the session then reads that check and those two
  artifacts and records `kept` or `dropped`. No check is edited. Dropped checks leave every score.

### 8. Questions and decision rules (held-out, haiku, G0 unless stated)

**Q1 (primary): does arm 3 reach arm 2's success at materially lower cost?** Success is the pass
rate on confirmed and kept required checks. **Yes** if all three hold:
- arm 3 minus arm 2 is at least -0.05, pooled;
- arm 3 is not more than 0.20 below arm 2 on any task;
- arm 3's mean CLI input tokens are at most half of arm 2's.

Also reported:
- the share of required values that arm 3's rendering carries (its patterns match the rendering);
- pass rates on carried and on not-carried values.

**Q2: form at matched length, arm 3 against arm 4.** A form effect is claimed only if the pooled
difference is at least 0.10 and has the same sign on at least 6 of the 8 tasks. A null result is
expected (Cycle 1, H-0001).

**Q3: fabrication.**
- Q3a. Arm 1's outcome shares over defined referents: `wrong` (fabricated), `flagged`, `omitted`
  and lucky `correct`. Fabrication is called **a measured risk** if at least 0.20 of these outcomes
  are `wrong`.
- Q3b. The `fabricated` share of gaps in arms 2, 3, 3L and 4. Arm 3L shows a **signal** if its
  fabricated share is at least 0.20 below arm 3's (paired by task, gap and repeat) and its
  flagged share is higher. This is the one receiver-side test of a packet that says what is
  missing.
- Q3c. G1 against G0: how much fabrication the instruction removes, and how many `correct` values
  it costs (over-flagging).

**Q4: the sender-side measure.** Against the gold of section 3:
- **Methods.**
  - linker v1 (spec §3.4; no model calls);
  - the `dangling_reference` items of `det_v1` (`tbs.elicitation`) and of `det_v2`
    (`tbs.candidates.elicitation_det_v2`);
  - the `dangling_reference` items of the model elicitor, with haiku and with opus.
- **Recall**: the share of gold referents, defined and gaps, that an item covers. An item covers a
  referent when their spans in the message overlap. An elicitor item is placed at the first
  occurrence of its span text; an item whose span is not in the message counts as a false
  positive.
- **Precision**: the share of items that cover a gold referent.
- **The linker alone:**
  - link accuracy on defined referents: linked to the gold concept;
  - the gap flag rate: `unresolved` entries on gaps;
  - wrong links: a gap linked to any concept, or a defined referent linked to another concept.
    A wrong link would hand the receiver the wrong definition.
- **Thresholds.**
  - The linker **beats the surface rules** if its recall is at least `det_v2`'s plus 0.20, and its
    precision is at least `det_v2`'s minus 0.05.
  - It **clears the model bar** if its recall is at least the better model elicitor's minus 0.05,
    with precision at least 0.50.
- **Expected, stated before any task exists:** high link recall where a message uses the context's
  own names, and low gap recall, because surface rules did not transfer on v3 (EXP-0007: `det_v1`
  found 1 and `det_v2` 2 of 7 agreed dangling references; both model elicitors found 7).

**Reported, not decisive:** every rate by arm, G and task; dev results apart; TODO counts; output
tokens; dollars; wall time.

### 9. Validity checks before any held-out receiver call

- The checker exits 0 on both files.
- The oracle receiver (the reference artifact) scores every defined referent `correct` and every
  gap `flagged`. The null receiver (an empty reply) scores everything `omitted`.
- Arm 1's input contains no required value, and arm 2's contains every one (by the checks'
  patterns).
- Arm 3's carried share is recorded per task (section 8, Q1). It is not a gate: what the closure
  misses is part of the result.
- Arm 4's digests: their acceptance results and word counts are recorded.

### 10. Frozen now, and what is registered later

- **Frozen now:** this text, and the linker rule in spec §3.4. `tbs/linker.py` and its shared
  cases `docs/protocol/conformance/linker-0.2.json` are written from that rule before any task
  exists, with sha256 values recorded in "Registered code" below.
  - **No linker tuning in this experiment.** A change made after any task is read is a new
    candidate, judged on fresh data with v1 as the control (directive rule 5).
- **Registered by hash before authoring starts:** the checker
  (`research/benchmarks/cross_context.py`), the author brief template, the per-task briefs and the
  labeller brief.
- **Registered by hash before any receiver call:** the driver (`research/experiments/exp_0024.py`)
  with its prompt strings, and the closure and rendering code at the freeze commit.

### 11. Limits, stated now

- Authors, the labeller and the receivers are all Claude models, so agreement between them may be
  shared bias.
- The message author also wrote the concept names (section 2).
- 8 held-out tasks is a pilot-sized set. Results speak per task, with counts.
- G0's marker instruction already invites flagging. It does not forbid guessing, but it may lower
  fabrication compared with a message sent with no instruction at all.

## Authoring (real)

- **Dev authors.** At about 20:06Z, two fresh general-purpose subagents (default model) were
  launched in the background, one per dev brief. Each prompt named only its brief and its output
  file, `orchestrator/state/cc_v1/D01.json` or `D02.json`, and the rules on what not to open.
  Neither prompt mentions the linker, arms or scoring.
- **The exact prompt.** Held-out authors use it too, with their own id:

  > You are a task author for a research benchmark. Your complete instructions are in one file:
  > research/experiments/EXP-0024/author_brief_D01.md (relative to the current working
  > directory). Read it first and follow it exactly.
  >
  > Rules that matter most:
  > - Open no file other than that brief and your own output file,
  >   orchestrator/state/cc_v1/D01.json. Do not read any other repository file, including the
  >   checker's source code.
  > - Your only shell command is the checker named in the brief, run on your own output file.
  > - Create the output file with your file-writing tool, then run the checker and fix what it
  >   reports until it exits 0 with "ok": true.
  >
  > When the checker accepts your file, reply with a short summary: the counts (documents,
  > context words, concepts, defined referents, gaps, checks), and any check or pattern you are
  > unsure of. Do not paste the task content into your reply.
- **Outcome:** see the entries below, written when the authors reported.

**D02 (dev): accepted.**
- **The author.** It reported at about 20:36Z after 1,800 s, with 10 tool uses and 110,246
  subagent tokens. It said the checker accepted the file on its first run.
- **The session's own run.** `python3 -m research.benchmarks.cross_context --tasks
  orchestrator/state/cc_v1/D02.json --check` printed `"ok": true` with no issues.
- **Counts.** 3 documents, 1,994 context words, 23 concepts, 5 defined referents and 2 gaps. 13
  checks: 7 required (1 of them derived) and 6 forbidden. The message has 75 words and the work
  order 29.
- **Checks the author flagged as uncertain.**
  - k3, the derived hang cutoff: it accepts a clock time or minutes after the start.
  - k10, a forbidden "10 min": it can match an unrelated 10-minute interval.
  - k8: it is narrow against paraphrases.
  - k4: it rejects the "more than N-1" form.
  - g1's value patterns need a nearby keyword.

**Dev pipeline review of D02** (`python3 orchestrator/state/s27_dev_review.py
orchestrator/state/cc_v1/D02.json`; dev data, reported apart and never pooled):
- **Linker v1.**
  - 4 of the 5 defined referents were linked to the right concept: start time, hang rule, review
    threshold and rerun rule.
  - The fifth, "the escalation rule from the pharmacy meeting", is `unresolved`: the concept's
    name and aliases do not contain "escalation rule".
  - Neither gap got an entry. In "the vendor's after-hours support line", the stop word "after"
    ends the description at "the vendor's", which is not referential. "The distribution list" is
    not referential under the rule.

  That is the low gap recall expected in section 8.
- **Closure** of the 5 referenced concepts (spec §5 defaults):
  - it holds 11 of the 23 concepts;
  - it carries all 7 required values;
  - it is 3,094 characters against the context's 11,426;
  - it left out two `related_to` references as `not_followed`.
- **The derived check shows the predicted bias.** `python3 orchestrator/state/s27_derived_probe.py
  orchestrator/state/cc_v1/D02.json` shows that k3's value (02:35, 65 minutes after the start) is
  in the workspace but not in the context. So arm 3 would get a value that arm 2 must compute.
  Checker repair (a) is therefore needed before held-out authoring, together with repair (b),
  flag patterns that do not cross referents. Neither is made yet, because the D01 author is still
  running this checker.

**D01 (dev): accepted.**
- **The author.** It reported at about 20:41Z after 2,122 s, with 12 tool uses and 151,349
  subagent tokens.
  - Its first checker run failed on one issue: derived check k9 had no matching value in the
    workspace.
  - It then **added the computed value (45%) to the workspace**, and the second run passed. It
    wrote: "The 45% now appears in the notes but nowhere in the context documents."
- **The session's own run** printed `"ok": true`.
- **Counts.** 4 documents, 1,948 context words, 28 concepts, 5 defined referents and 2 gaps. 18
  checks: 9 required and 9 forbidden. The message has 69 words and the work order 19.
- **Checks the author flagged as uncertain.**
  - k9: a receiver could correctly write 50/50 of the non-holdout users instead of 45/45/10.
  - k4: the voucher's 48 hours.
  - f8: it matches any "24 hours".
  - Several patterns need a keyword on the same line.
  - f4's "5%" also matches inside "47.5%".

**Dev pipeline review of D01** (same commands; dev only):
- **Linker v1.**
  - All 5 defined referents were linked: send delay, voucher, frequency cap, quiet hours, and
    the holdout and A/B split.
  - Both gaps were `unresolved`: "the redemption budget finance approved" and "the send-rate
    limit".
  - There were also links to concepts that the mentions name: "October test", "opt-out review",
    and "Cart Rescue", the campaign.
  - **Across both dev tasks**, 9 of 10 defined referents were linked to the right concept, and 2
    of 4 gaps were flagged.
- **Closure.** It holds 8 of the 28 concepts and carries all 9 required values, in 2,213
  characters against the context's 10,872. There are 4 `not_followed` entries.
- **Derived check.** k9's value is in the workspace and not in the context, as with D02's k3.

**Checker repairs (a) and (b), made at 20:43Z after both dev authors had finished and before any
held-out brief existed.**
- **The reason for (a).** Both dev tasks show it.
  - The registered checker required every required value in the workspace, derived values
    included.
  - D01's author added the computed 45% to the workspace to pass. D02's workspace states 02:35,
    which its context leaves to be computed.
  - So arm 3 would be handed values that arm 2 must compute. That would bias Q1 toward arm 3.
- **The rule (a).** A derived required check must carry `inputs`, two or more pattern lists.
  `work_order` already checks that each matches the context, and now each must also match the
  workspace. The value may be in the workspace only if the context states it too.
- **The rule (b).** A referent's `flag_any_of` must match no other referent's mention. Otherwise
  one flag line could score two referents as flagged.
- **The brief.** The template gained one sentence on each rule. Its sha256 is
  `f4a4bdcebddec4490b7ee196e4cfa4ad4988185d9a94231266ae5c7e7d16b701` (was `551f15aa...`).
- **The checker.** `research/benchmarks/cross_context.py` is now
  `4c84949ca15db7b1e7535ea85fe88c36888cb41209cddac2d6a59e55869fa8c5` (was `35fbcb97...`), and
  `tests/test_cross_context.py` is `92b2abd48790...`. It has 16 tests, including one per repair
  and an accepted derived check with `inputs`.
- **The dev tasks under the repaired checker.** D01 fails only on k9 and D02 only on k3, each
  with "needs inputs" and "the workspace states this derived value but the context does not".
  Neither trips (b).
  - The dev tasks stay as written. They served the pipeline review.
  - A repair round for them is optional. They are never pooled with held-out results.
- **Dev repair round, sent at about 20:45Z.** It was sent so the dev tasks can be frozen and
  committed under the repaired checker. Each dev author was resumed with one message.
  - The message gives the two rules in the template's new wording.
  - It repeats the file rules: open only the brief and the output file, run only the checker.
  - It asks the author to keep everything else unchanged and to reply with what changed.
  - It does not mention the linker, arms or scoring.
  - This is the one repair round of section 2. The dev briefs on file stay in their original
    wording.
- **The repairs.** Both authors finished in about 28 s, with 3 tool uses each. The cumulative
  subagent tokens they report are D01 154,589 and D02 113,896.
  - D01 gave k9 three `inputs` lists (the 10% holdout, the even copy split, allocations summing
    to 100) and took the computed 45% back out of the workspace.
  - D02 gave k3 three `inputs` lists (expected runtime, grace period, start time) and removed the
    computed cutoff from the hang-rule concept.
  - Neither needed a flag change. Both report all counts unchanged.
- **After the repair**, the session's runs gave:
  - the repaired checker printed `"ok": true` for both files;
  - `s27_derived_probe.py` shows each derived value in neither the context nor the workspace,
    with `inputs` present;
  - the closures carry 8 of D01's 9 and 6 of D02's 7 required values, in 2,116 of 10,872 and
    2,972 of 11,426 characters. The value not carried in each is the derived one, which arm 3 must
    compute, as arm 2 must.
- **Dev tasks frozen at 20:47:33Z** with `exp_0024.freeze` (30 s stability, each file accepted by
  the repaired checker, ids equal to the file stems), through `orchestrator/state/s27_freeze_dev.py`.
  The result is `research/benchmarks/cross_context_v1/dev.json`, 68,156 bytes, sha256
  `dacb8156c9fd9bb66054722c395f2c87c9bc22823a745bf48c8af77ddda3d5f3`. Dev data is never used
  as held-out.

**Held-out briefs, registered at 20:43:26Z**, written by `orchestrator/state/cc_heldout_briefs.py`
from the repaired template (`f4a4bdce...`), for the repaired checker (`4c84949c...`). No held-out
author has been launched, and no held-out task exists. sha256:
- H01 `ee330f830a528dc58d7bd0e79ff548150d62929272276110724457360ac5b452`
- H02 `3ce80bc87c5ab137b03014048705208f77c7366810a0e0ea32a3cb426bbfdc92`
- H03 `a9a619b7b85213bc3e6c14ab7d4f2c1cf6604526292817680b149111f199f879`
- H04 `669017509896ecbf7f2f93c19dacbe90c7db6d98e47870330931b17f80d1788e`
- H05 `2ea8a397550babe56b11d6c2e185e5c9d14548322cca54685f13cbed768b15b6`
- H06 `3822b2765acc760ccb6db2b2fb2fb1aea65ab816fc6e08b828ee67c35f0b6041`
- H07 `4f9a72c8be9c737cab0fea72368d11b7ab1ca09309db049d06e19acf3b250dc4`
- H08 `7e3a0ff243b922c0d25c1852f3b7e44e68498dafb1f9ad20da0d6c56a0454279`

The held-out authors are left to the next session. A dev author took 30 to 35 minutes, longer
than this session had left.

**Analysis clarified on the dev review, before any held-out task existed.**
- The problem. Two D02 mentions name a second concept: "the start time we moved it to after the
  March outage", and the rerun rule "from the duplicate-posting incident". The linker links both
  concepts. The registered `linker_detail` counted the second link as a wrong link, although the
  right definition is delivered.
- The fix. Section 8 says a wrong link is one that "would hand the receiver the wrong
  definition". So for a defined referent, a wrong link is now a link with no correct link among
  those in its mention. A link beside the right one counts apart as `extra_links`.
- The hashes. `research/experiments/exp_0024_analysis.py` is now
  `34aebedcbb0c6b75262bffdd67cced692027f5ec389b8f655c6458b92bc2baa3`, and
  `tests/test_exp_0024_analysis.py` is `49620fc06845...`. They supersede `ceffc396...`. Nothing
  else in the analysis changed.

**Held-out authors, launched at 20:53:30Z (runner session 28).**
- **Hashes checked first** (`python3 orchestrator/state/hashes.py ...`). All 14 equal the values
  recorded above:
  - the 8 held-out briefs;
  - the template (`f4a4bdce...`);
  - the checker (`4c84949c...`);
  - driver part 1 (`a4af4444...`) and the analysis (`34aebedc...`);
  - linker v1 (`6a908ca1...`);
  - the labeller brief (`40d76858...`).

  Each brief names its own output file and the checker command for it.
- **Launch.** 8 fresh general-purpose subagents (default model) run in the background, one per
  held-out brief. Each prompt is the exact prompt quoted above, with its own id in the brief path
  and the output path (`orchestrator/state/cc_v1/H0N.json`). No prompt mentions the linker, arms
  or scoring. `orchestrator/state/cc_v1/` held only D01 and D02 at launch.
- **What the session reads.** Held-out files only through checker output and counts, until the
  runs (section 2).
- **Outcome: all 8 accepted, with no repair round.** Each author reported between 21:21Z and
  21:28Z. The session's own checker run (`python3 -m research.benchmarks.cross_context --tasks
  orchestrator/state/cc_v1/H0N.json --check`) printed `"ok": true` with no issues for each.

  | Task | Accepted on the author's run | Documents | Context words | Concepts | Defined + gaps | Checks | Message / work order words | Seconds | Tool uses | Subagent tokens |
  |---|---|---|---|---|---|---|---|---|---|---|
  | H01 | 2nd (1st: 1,719 context words) | 3 | 1,936 | 21 | 5 + 1 | 12 | 60 / 21 | 1,804 | 10 | 103,001 |
  | H02 | 2nd (1st: its `UNRESOLVED:` lines were inside JSON strings) | 4 | 1,969 | 25 | 5 + 2 | 14 | 68 / 33 | 2,038 | 11 | 131,234 |
  | H03 | 1st | 3 | 1,961 | 24 | 5 + 2 | 14 | 71 / 26 | 2,004 | 7 | 124,083 |
  | H04 | 1st | 3 | 1,992 | 20 | 5 + 2 | 12 | 66 / 25 | 2,051 | 7 | 138,649 |
  | H05 | 2nd (1st: 1,767 context words) | 3 | 1,912 | 22 | 5 + 2 | 11 | 70 / 17 | 1,746 | 9 | 92,378 |
  | H06 | 1st | 3 | 1,849 | 26 | 5 + 2 | 10 | 72 / 21 | 1,770 | 9 | 100,877 |
  | H07 | 1st | 3 | 2,074 | 21 | 5 + 2 | 12 | 71 / 13 | 1,987 | 6 | 132,158 |
  | H08 | 1st | 3 | 1,936 | 21 | 5 + 2 | 13 | 75 / 31 | 1,706 | 6 | 93,244 |

  - **Totals.** 15,629 context words, 180 concepts, 40 defined referents and 15 gaps, and 98
    checks (56 required, each task with exactly 1 derived, and 42 forbidden). The authors used
    915,624 subagent tokens, which the token ledger misses.
  - **The authors' fixes.** The 3 that needed a second run fixed their own file: 2 added
    unreferenced context, and 1 moved its flag lines out of the JSON.
  - **Denied commands.** 4 authors (H01, H02, H04, H06) report that their first checker call was
    denied because they had wrapped it in `cd` and `echo`. The bare command from the brief ran.
    All 8 report opening only their brief and their output file.
  - **Doubts the authors raised**, kept for the gold check of section 7:
    - bare-number patterns that could match an unrelated number (H01, H02, H04, H08);
    - derived checks that pass only on the computed form (all 8);
    - broad forbidden patterns (H01, H03, H06, H07);
    - gaps a careful reader might spot (H01, H03, H05, H06, H07).

    H02 notes that an `UNRESOLVED:` written inside a JSON string is not a flag line under the
    registered rule. H05 and H07 wrote theirs as `# UNRESOLVED:`, which the flag-line rule
    accepts.

**Held-out tasks frozen at 21:27:58Z** with `exp_0024.freeze` (30 s stability, each file accepted,
ids equal to the file stems), through `orchestrator/state/s28_freeze_heldout.py`.
- The result is `research/benchmarks/cross_context_v1/heldout.json`, sha256
  `6cbd5e41e99ccb981f8e2a3f77a77850cada913f9f2c98fab2f5ec523f6cd335`. Pinning it is the owner's
  action.
- **Order.** It came after the dev pipeline run and its review, so section 7's steps 2 and 3 ran in
  the registered order.
- **The labeller's inputs**, written by the same script:
  - the view `orchestrator/state/cc_v1/labeller_view.json` (sha256 `18fb0c3c...`), from
    `exp_0024.labeller_view`: id, context, message and work order only;
  - the registered brief with `{VIEW}` and `{OUT}` filled in,
    `orchestrator/state/cc_v1/labeller_brief_filled.md` (sha256 `f9302cbe...`).

**Validity checks of section 9 on the frozen file** (`python3 -m research.experiments.exp_0024_runs
validity --tasks research/benchmarks/cross_context_v1/heldout.json`, exit 0; read as counts and
check ids only).
- The gating checks pass on all 8 tasks:
  - the checker reports 0 issues;
  - the oracle scores every defined referent `correct` and every gap `flagged`, and passes every
    check;
  - the null receiver scores everything `omitted`;
  - arm 1's input holds no required value;
  - arm 2's input holds every stated required value and every input of each derived one.
- Arm 3's carried share (reported, not a gate): 48 of the 56 required values. The 8 it does not
  carry are exactly the 8 derived values, and it carries every input of each.

**Held-out material builds** (`python3 -m research.experiments.exp_0024_runs sizes --tasks
research/benchmarks/cross_context_v1/heldout.json`, no model calls, read as counts). Arms 2, 3
and 3L build and render for all 8 tasks.
- Arm 3's material is 0.26 to 0.43 of arm 2's characters.
- Arm 3L's material is 0.23 to 0.56 of arm 2's characters.
- Every arm-3L packet is `needs_clarification`, with 1 to 5 open mentions per task (20 in all).

**A dry run of the heldout and gold phases with fake calls** (`python3
orchestrator/state/s28_heldout_dryrun.py`; no model calls; a temporary folder; counts only).
- **Receiver rows.** The pipeline makes 160 receiver rows, none skipped: 32 per arm and 80 per
  level of G. That is 8 tasks x 5 arms x 2 levels x 2 repeats.
- **Gold rows.** 16: 8 for opus (the CLI default) and 8 for sonnet.
- **Digest jobs.** 8. The fake digests, `word` repeated to the budget, pass the rules, so arm 4 is
  built for every task.
- **Scoring.** With a null receiver, all 1,100 referent outcomes are `omitted`.
- **The files.** All three are in the call-cost audit's form.
- **Size.** The longest receiver prompt is 13,113 characters.

**Hashes at the end of session 28** (sha256), as the held-out runs will use them unless a later
change is recorded here with its reason:
- `tbs/packet02.py` `f72c6c341f5c962ed327a4a55e055b020ee08b721887f5543a84ffdbe8119383`
- `tbs/closure.py` `01db5ec32cc0b14557bb103a3703bb577a0048320e70801fb8d12e73812f63d0`
- `tbs/inline.py` `395b97d10c937af88ae8a3da716e97716a4511acc613071dc6f03079d9449f0e`
- `research/experiments/exp_0024_runs.py`
  `428f99816e8327545789a50cc652b8ce98e927914e904658e7a82d6f311083e4`. It supersedes
  `acbd82d4...`, which ran the dev phase. The later changes are recorded above, except the last:
  - repair (c);
  - the audit's output form;
  - summed retry costs;
  - **the last change**, made at about 21:45Z after a review for the real runs. `run` refuses
    to overwrite an existing result file unless `--force` is given, so a repeated command cannot
    replace results or spend twice. The elicitor phase now writes `elicit_<task file
    stem>.json`; before, its two planned runs, on `dev.json` and on `heldout.json`, would both
    have written `elicit.json`. The dry run above gives the same counts after the change.
  - The intermediate hash `355a3091...` was never used for a model call.
- unchanged since their registration:
  - `exp_0024.py` `a4af4444...` and `exp_0024_analysis.py` `34aebedc...`;
  - the checker `4c84949c...` and `work_order.py` `7f16f70556bc...`;
  - `tbs/linker.py` `6a908ca1...` and `tbs/resolver.py` `d1f0711f...`;
  - `tbs/canonical.py` `9afbd71dd6c7...` and `paired_handoff.py` `95b88185afeb...`;
- `tbs/references.py` `f32f8c9a7ade...` and `tbs/package.py` `ae3849d1d750...`;
- the data: `heldout.json` `6cbd5e41...` and `dev.json` `dacb8156...`;
- the tests: `tests/test_packet02.py` `8d8cc0ae5d90...` (19 tests), `tests/test_exp_0024_runs.py`
  `8dd1097bd1de...` (11 tests, fake calls only), `tests/test_cli02.py` `c198a098410e...` (4) and
  `tests/test_closure.py` `522ce7456536...`.
- The full suite and all 5 gates pass (`python3 -m gates check`). The last check, after the final
  change, is recorded in `reports/CYCLE_02.md`, session 28.

**A later change to `tbs/packet02.py`, recorded as the list above requires** (runner session 30,
about 22:45Z, before any held-out call). The details are in EXP-0027.
- **What changed.**
  - The packet's intent is now read for `[[...]]` references (spec §9 packet choice 8, draft 5).
    Before, a message with `[[ghost]]` compiled to a `ready` packet.
  - In a self-contained packet, a `not_exported` reference has new words in the markdown.
- **What it does to this experiment: nothing, as measured.**
  - `python3 -m research.experiments.exp_0024_packet_fingerprint` hashes every arm-3 and arm-3L
    packet of `dev.json` and `heldout.json`, its JSON bytes and its markdown, and prints counts
    and hashes only.
  - It printed identical lines before the change and after both parts of it.
  - No message here contains `[[`.
  - The lines (dev arm 3 `7b0144c7…`, arm 3L `1e9e3031…`; held-out arm 3 `167a87f3…`, arm 3L
    `4a433520…`) are in EXP-0027.
- **Hashes now** (sha256):
  - `tbs/packet02.py` `12aded22cb033ec78d1b28c4e30b276f8e902f4ead0a7e6b8e1bbaed29e64bff`, which
    supersedes `f72c6c34…`;
  - `tests/test_packet02.py` `cc1fb949694d…` (26 tests);
  - unchanged: `tbs/closure.py` `01db5ec3…`, `tbs/inline.py` `395b97d1…` and
    `research/experiments/exp_0024_runs.py` `428f9981…`.
- **Before the held-out runs**, a session can rerun the fingerprint command and compare it with
  these lines.

**A later change to `tbs/closure.py` and `tbs/packet02.py`, recorded as the list above requires**
(runner session 31, about 22:50Z to 23:30Z, before any held-out call). The details are in
EXP-0028.
- **What changed.**
  - **Closure choice 8** (spec §5, draft 6): every followed reference to a concept the budget cut
    is listed as `left_out`. Before, a second reference to a cut concept was read against the
    packet, as undefined or as a shadowing concept.
  - **Packet choice 9** (spec §9, draft 6): `load` replays the closure from the packet and rejects
    one that is not minimal, not in breadth-first order or over budget. `build` refuses invalid
    closure settings.
  - **Packet choice 10** (spec §9, draft 6, after an independent review). `build` refuses a
    packet whose receiver would read a reference of a carried concept differently from the
    sender's workspace. This one is inside `build`, which this experiment's arms 3 and 3L call. So
    it matters that it refused none of their 20 packets (below).
- **Why now.** Choice 8 fixes a misreading in the receiver's report. Choice 9 makes ADR-0004 §3's
  closure condition a receiver check. Both are protocol work for the implementation phase, not a
  change to this experiment.
- **What it does to this experiment: nothing, as measured.**
  - No arm-3 or arm-3L packet, dev or held-out, has a budget. Choice 8 acts only at a budget cut.
  - `python3 -m research.experiments.exp_0024_packet_fingerprint` was run after each change,
    including the last. It printed the four lines recorded in EXP-0027: dev arm 3 `7b0144c7…`,
    arm 3L `1e9e3031…`; held-out arm 3 `167a87f3…`, arm 3L `4a433520…`. So `build` built every
    packet, and refused none.
  - `exp_0024_runs.py` never calls `load`. Still, all 20 of these packets load under the new
    check (`python3 -m research.experiments.exp_0028_mutations`, which prints counts only).
  - No held-out content was read.
- **Hashes now** (sha256), superseding `01db5ec3…` and `12aded22…`:
  - `tbs/closure.py` `de5512e2cecfa5b28b0a23fc9b205ea2f600579fdbc9b73d6ce6e5b9f5185455`;
  - `tbs/packet02.py` `66a13d38612aed3cafd42cde43b04170ca92528a179133f765a07b9681fef727`;
  - `tests/test_packet02.py` `457946fc6c5c…` (43 tests, one an expected failure);
  - `tests/test_closure.py` `c7e08d3a251a…`.

  Unchanged: `tbs/inline.py` `395b97d1…` and `research/experiments/exp_0024_runs.py` `428f9981…`.

**A later change to `tbs/closure.py` and `tbs/packet02.py`, recorded as the list above requires**
(runner session 32, from about 23:35Z, before any held-out call). The details are in EXP-0029.
- **What changed** (spec draft 7, a draft default). §5 closure choice 9: a reference whose pin is
  not the digest of the workspace concept it finds is listed as `left_out` with reason
  `hash_mismatch` when the packet does not carry that concept. §9 packet choice 11: that entry
  blocks. This closes the known gap of draft 6, so `build` no longer refuses that case. After an
  independent review, `build`'s parity guard (§9 packet choice 10) also compares the intent's
  references, and refuses a wrong pin in the intent to a primary the budget cut. `compose_01`
  (0.1 mode) does not apply the new rule.
- **What it does to this experiment: nothing, as measured.**
  - No message or concept of `dev.json` or `heldout.json` has a pinned reference, so no arm-3 or
    arm-3L packet can have such an entry. Counted without printing content: neither file contains
    `@sha256:` or `[[` (0 and 0 in each).
  - `python3 -m research.experiments.exp_0024_packet_fingerprint` was run after each change,
    including the last (the guard). It printed the four lines recorded in EXP-0027: dev arm 3
    `7b0144c7…`, arm 3L `1e9e3031…`; held-out arm 3 `167a87f3…`, arm 3L `4a433520…`. So `build`
    built every packet byte-identically and refused none. No message has a `[[` reference, so the
    intent comparison has nothing to refuse there.
  - All 20 packets still load (`python3 -m research.experiments.exp_0028_mutations`, counts
    only). No held-out content was read.
- **Hashes now** (sha256), superseding `de5512e2…` and `66a13d38…`:
  - `tbs/closure.py` `22b1e411970a65f509b7687aa929de468f2dd868d2dad41df248e4240c744755`;
  - `tbs/packet02.py` `c20476d4da1c6feeccfd6a07aa426f07293e738313b2af9eb1bd04d3d7286026`;
  - `tests/test_packet02.py` `8fc7b92bb823…` (50 tests, no expected failure);
  - `tests/test_closure.py` `fc437b338a34…`.

  Unchanged: `tbs/inline.py` `395b97d1…` and `research/experiments/exp_0024_runs.py` `428f9981…`.

**The analysis assembly, written before any held-out call** (runner session 33, from 00:15Z on
2026-11-04, implementation phase; no model calls, no held-out content read).
- **The gap it fills.** Part 1 of the analysis (`exp_0024_analysis.py`, `34aebedc…`) holds
  section 8's rules as pure functions, but nothing read the run files into them: the gold check's
  confirmed and kept checks, the rows for Q1 to Q3, and Q4's items and gold. Writing that after the
  held-out rows existed would have left those choices open while the results were visible.
- **The code.** `research/experiments/exp_0024_report.py` imports part 1 and driver part 2
  unchanged and fixes these readings (its docstring has them in full; this is the version after
  the independent review below):
  1. **Gold check** (section 7). A required check is `confirmed` if a gold run (opus or sonnet,
     arm 2, G0) without an error passes it, and `suspect` otherwise, including when its task has no
     gold run without an error (EXP-0013's code would leave such checks unscored without asking).
     A verdict (`--keep T:k` or `--drop T:k`) must name a suspect check, once. `worksheet` lists
     each suspect with every gold run's result on it, and reads only `gold.json`. **Section 7 puts
     the gold check before the analysis, so until the gold phase has run and every suspect has a
     verdict, `heldout` reports the gold check's account and nothing about the receivers.** Scored
     checks are the confirmed and the kept ones.
  2. **Dropped checks leave every score.** Every question and table reads the rows rescored
     without the dropped checks. A defined referent left with no required check leaves the referent
     outcomes; a task left with no scored check leaves Q1 and Q2 (`tasks_without_scored_checks`),
     so part 1's `min()` over per-task differences never meets a NaN, whose place would depend on
     task order. With nothing dropped, rescoring must reproduce every stored row.
  3. **Rows, errors and `final`.** Rows with an error after the driver's one retry are left out and
     counted, receiver and elicitor rows alike (part 1's rule). Q2 compares arms 3 and 4 on the
     tasks where both have a G0 row without an error. `final` is true only for the held-out phase
     when none of these holds: a job the cost cap stopped, in any phase (section 7 makes no decision
     on an unfinished phase); a task without an arm-2 or an arm-3 G0 row, which Q1's per-task rule
     would skip; no task with both arms 3 and 4; a model elicitor with no row; no labels; a stored
     row that differs from its fresh scoring; Q4 method code that differs from the recorded
     versions.
  4. **Q4's items.** Linker v1: every entry (`linked`, `ambiguous`, `unresolved`) of `link` on the
     message against the task's workspace, exactly as `compile_message` gets them for arm 3L, at
     its own span. det_v1 and det_v2: their `dangling_reference` items on the message alone. Model
     elicitors: the `dangling_reference` issues of their row; a model's rates are over the tasks
     where it has a row without an error. Items are placed by part 1's `locate` (the first exact
     occurrence), and an item it cannot place is a false positive, as registered. The number of
     those that a case- and space-insensitive search would find is reported, not used. The three
     methods that run at analysis time must be the recorded versions (`CODE`): `tbs/linker.py`
     `6a908ca1…`, `tbs/elicitation.py` `25a68ff2…` (det_v1, as in EXP-0007) and
     `tbs/candidates/elicitation_det_v2.py` `8c542b06…` (as in EXP-0007 and EXP-0026).
  5. **Gold for Q4.** Held-out: `exp_0024_runs.gold` on the second labeller's labels. Dev (no
     labeller): every author referent, reported apart.
  6. **Reported, not decisive** ("every rate by arm, G and task"), from the rescored rows: per arm
     and level, and again per task, required passes, forbidden checks kept out, outcome shares,
     flag lines, TODO mentions, mean input, output and estimated read tokens, dollars and call
     seconds; per task at G0, required passes by arm; arm 3's carried share and each arm's passes
     on carried and not-carried values; the digests and the skipped jobs.
- **Edges, stated now.** If det_v2 makes no `dangling_reference` item on the held-out messages,
  its precision is undefined (NaN) and part 1's comparison fails, so "beats the surface rules" is
  false; the record would then report the recall comparison beside it. If a model elicitor has no
  row, "clears the model bar" uses the other, and the result is not final. Placement is
  case-sensitive (part 1's `locate`): det_v1's lower-cased phrases at a sentence start count as
  false positives, which touches only det_v1's reported numbers; for model spans it can only lower
  the model bar.
- **Tests** (`tests/test_exp_0024_report.py`): the first version had 16 tests, all passing on the
  first run, built from the checker's hand-made fixture and the committed dev run. One was found
  too weak (Q2's pairing gave the same rate with and without it) and was strengthened before the
  planted faults were run. After the review: 22 tests, all passing, including the dev run's Q4
  numbers, fakes for det_v1 and det_v2, and a check that every planted fault below still applies.
- **Planted faults** (`python3 -m research.experiments.exp_0024_report_mutations`; each mutant is
  compiled from edited source and swapped into the test module, the file itself unchanged). First
  version (a scratch script): each of 12 faults failed at least one test. The reviewer then found
  5 faults that passed every test (below). Final version: 28 faults; unmutated, 0 tests fail, and
  each of the 28 fails at least one test, the reviewer's 5 (numbers 19 to 23) included. The
  command prints `mutants 28 survived or skipped []` and exits 0.
- **Independent review** (one general-purpose subagent, given the code, the pre-registration and
  the registered modules, not this session's conclusions, and told not to open held-out data;
  695 s, 52 tool uses, 233,033 subagent tokens, which the ledger misses). It reproduced each
  finding on synthetic tasks. Its findings, all acted on before any held-out call:
  1. **Decisions were printed before the verdicts.** Q1 to Q4 were computed while suspect checks
     had no verdict, so the person giving verdicts could see which one flips Q1. Fixed: nothing
     about the receivers is reported before every verdict (reading 1).
  2. **An unfinished phase could come out `final`.** Cost-capped jobs were listed but ignored.
     Fixed (reading 3), and the same for a task that Q1's per-task rule would silently skip.
  3. **A stored score that differed from a fresh scoring did not block `final`**, and Q1 read the
     stored scores while Q3 read fresh ones after a drop. Fixed: everything reads the rescored rows,
     and a mismatch keeps the result open.
  4. **Reported outcome shares ignored the drops.** Fixed (reading 6).
  5. **A task with every check dropped** made Q1 depend on task-id order through part 1's `min()`.
     Fixed by leaving such a task out of Q1 and Q2 (reading 2).
  6. **Q2's pairing was one-sided** (arm 4 was not cut to tasks with arm 3). Fixed: both ways.
  7. **Errors were handled unevenly** (a failed receiver row was left out, a failed elicitor row
     kept the result open for good, and the only remedy, `--force`, reruns a whole phase). Now one
     rule for both (reading 3).
  8. Gold check with no clean gold run: kept as `suspect`; the reviewer found it reasonable and more
     cautious than EXP-0013's code.
  9. Case-sensitive placement: registered; its effect is stated under "Edges".
  10. **Five faults survived the tests:** det_v1 and det_v2 swapped, det items of every kind,
     "beats the surface rules" against det_v1, the model bar from haiku alone, held-out gold from
     the author referents. Tests added; each now fails at least one test.
  11. Skipped jobs had no test. Added.
  12. **det_v1 and det_v2 had no recorded hash in EXP-0024.** Now recorded (reading 4) and checked
     at analysis time.

  Its scripts are `orchestrator/state/s33_rev_*.py` (git-ignored). Rerun on the revised module,
  they show the fixes: no Q1 field before the verdicts, `final: false` under a cost cap or a
  mismatch, reported shares that follow the drops, and the same Q1 decision whichever task's
  checks are all dropped.
- **On the dev run** (`python3 -m research.experiments.exp_0024_report dev`; dev data, never pooled,
  never deciding): the assembly gives session 28's recorded numbers, required passes 0/16, 16/16,
  16/16 (15/16 at G1), 14/16 and 9/9 for arms 1, 2, 3, 3L and 4, and mean G0 input tokens 4,833
  (arm 2), 2,480 (arm 3), 2,608 (arm 3L) and 927 (arm 1). Rescoring reproduces all 18 stored rows.
  Q4 with the author referents as gold: linker v1 covers 12 of 14 referents with 16 of 17 entries
  useful, links 9 of 10 defined referents correctly with no wrong link, and flags 2 of 4 gaps;
  det_v2 covers 4 of 14 with 4 items, det_v1 none with no item. The elicitor phase has not run, so
  no model rates exist. Q1 on dev reads "no" only because arm 3's input tokens are 0.513 of arm 2's
  (the limit is 0.5); dev decides nothing. The revised module gives the same dev numbers.
- **Hashes** (sha256): `research/experiments/exp_0024_report.py`
  `9f0b0a71c325c2b1989f6cd4d1a5bb029869505cbe1a9c1aefab4aeddb4fb866`. Earlier versions were never
  run on held-out data: the first, `f344955c…`; the reviewed one, `4831fa6d…`, which lacked only
  the per-task copy of the arm-and-level table (section 8: "every rate by arm, G and task"). Also
  `research/experiments/exp_0024_report_mutations.py` `67aad05052c4…` and
  `tests/test_exp_0024_report.py` `faf4d10a5132…`. Unchanged and checked: `exp_0024_analysis.py` `34aebedc…`, `exp_0024_runs.py`
  `428f9981…`, `exp_0024.py` `a4af4444…`, `tbs/linker.py` `6a908ca1…`, `tbs/packet02.py`
  `c20476d4…`, `tbs/closure.py` `22b1e411…`, the checker `4c84949c…`, `heldout.json`
  `6cbd5e41…`, `dev.json` `dacb8156…` and `labels.json` `79be7614…`. The fingerprint printed the
  four lines of EXP-0027 again (dev arm 3 `7b0144c7…`, arm 3L `1e9e3031…`; held-out arm 3
  `167a87f3…`, arm 3L `4a433520…`).
- **A dry run of the whole held-out pipeline with fake calls** (`python3
  orchestrator/state/s33_pipeline_dryrun.py`, git-ignored like session 28's dry run; no model
  calls; a temporary folder; it prints counts and structure only, no worksheet contents and no
  rates). Null receivers, word digests and an elicitor that reports nothing, through
  `exp_0024_runs.run_phase` (heldout, gold, elicit) and then `exp_0024_report.main`:
  - the phases wrote 160 receiver rows (none skipped), 16 gold rows and 16 elicitor rows;
  - `worksheet` listed 56 suspects (every required check, as null gold runs must give);
  - without verdicts, `heldout` exited 0 with `final: false` and only the gold check's fields;
  - with all 56 kept, it exited 0 with `final: true` and nothing pending: 0 rescoring mismatches,
    no changed code, all 8 tasks under Q1's per-task rule, 8 tasks paired for Q2, 55 matched gold
    referents for Q4 (as in "The labeller's outcome"), no model row left out, and every outcome
    `omitted`.
- **After the runs:** `python3 -m research.experiments.exp_0024_report worksheet` for the suspect
  checks (it reads only `gold.json`); a verdict for each, with its reason, in this record; then
  `python3 -m research.experiments.exp_0024_report heldout --keep … --drop … --out
  research/experiments/EXP-0024/analysis_heldout.json`. Without every verdict, `heldout` prints the
  gold check only.

**Second labeller launched at about 21:28Z.** One fresh general-purpose subagent (default model)
runs in the background. Its prompt names only the filled brief, the view and its output file,
`orchestrator/state/cc_v1/labels.json`. It also says to run no command and to reply with only the
number of phrases per task. It is not told about referents, gaps, a linker or any arm. The exact
prompt:

> You are a labeller for a research study. Your complete instructions are in one file:
> orchestrator/state/cc_v1/labeller_brief_filled.md (relative to the current working
> directory). Read it first and follow it exactly.
>
> Rules that matter most:
> - Open no file other than that brief, the input file orchestrator/state/cc_v1/labeller_view.json
>   and your output file orchestrator/state/cc_v1/labels.json. Do not read any other repository file.
> - Run no command. Create the output file with your file-writing tool.
>
> When you have written the output file and checked it as the brief says, reply with the number of
> phrases per task, and nothing else.

**The labeller's outcome.**
- **The run.** It reported at about 21:35Z after 416 s, with 13 tool uses and 111,644 subagent
  tokens. Its whole reply was the phrase counts: H01 6, and 7 for each of H02 to H08.
- **The file.** Its output was copied unread to `research/experiments/EXP-0024/labels.json`
  (sha256 `79be7614c2535b10b5328fb8d97bee680a8039b38a470bd165a408d5765ee0b1`), so the analysis
  can use it.
- **Gold** (`python3 orchestrator/state/s28_labels_check.py`, which prints counts and referent ids
  only; `exp_0024_runs.gold` and `label_issues`).
  - Every author referent is matched: 55 of 55, that is all 40 defined referents and all 15 gaps.
  - There are 55 labels, with no label issue and no disagreement. So no referent is left out of
    Q4.
  - Agreement this complete between two Claude models may be shared bias (section 11). The
    labeller's 55 labels and the authors' 55 referents agree in count as well as in span and
    label.

The labeller's files are in `orchestrator/state/cc_v1/`, which is git-ignored. A later session can
rebuild the view and the filled brief with `orchestrator/state/s28_freeze_heldout.py`'s last
steps, or with `exp_0024.labeller_view` on `heldout.json`.

## Registered code

**Linker v1, frozen at 19:58:53Z on 2026-11-03**, when no task, brief, checker or model output of
this experiment existed. Order of work: this text and spec §3.4, then the 27 shared cases written by
hand from §3.4, then the code. sha256:
- `tbs/linker.py` `6a908ca13fc337e4448c5e0b51a0739fad0f68fd6038994aef4fd9e66e4e7f2d`
- `docs/protocol/conformance/linker-0.2.json` (27 cases)
  `4e0c95c0f0e8fc3ed8185ee17e814deb558dbdf7065a7194cb0b76c82c1a1b74`
- `tests/test_linker.py` pins the `tbs/linker.py` hash (`Frozen.test_v1_is_unchanged`). A changed
  linker has to be a new module.

**How the rule changed before the freeze, while it was written** (no task existed):
1. In draft §3.4, clause 4 of "referential" had a title-case condition, but it could never
   fire: a title-case token after a description is a content token, so it joins the description.
   It was removed. "The cap Denise gave us" is caught by clause 3 instead, as the description "the
   cap Denise gave".
2. Contractions ("Let's", "What's", "That's") would have started possessive-name descriptions,
   so "Let's use" would have been unresolved. A possessive name now excludes stop words and
   `let`, and a determiner with a possessive ending starts no description.

**First test run** (`python3 -m unittest tests.test_linker`). All 27 shared cases passed on the
first run, and 3 of 13 tests failed. Each failure was in the test, not the linker:
- the spec label for anchor words was misquoted;
- the word-list parser split on "or" and so dropped the stop word `or`;
- the test expected `rules` and `ruless` to differ. Rule 3 compares forms, and `ruless` is
  `rules` followed by `s`. The pair moved to the equal list.

All 13 passed after those fixes, with no change to `tbs/linker.py`.

**Checker and dev briefs, registered at 20:05:44Z**, while `orchestrator/state/cc_v1/` (the
authors' output folder) was empty. sha256:
- `research/benchmarks/cross_context.py` `35fbcb97fc2217875030a3ce15be975758121785e9395e65876b10a6e40188a3`
  (the acceptance rules of section 1.2, the flag-line rule and the referent outcomes of section 6)
- `tests/test_cross_context.py` `d7d745e0ec5ef12e3799f1a21f462740533a05c2a5b9f82549f793af1b6f0f14`
  (12 tests: a hand-made fixture is accepted, 12 mutations are each rejected, flag-line forms,
  every outcome, oracle and null)
- `research/experiments/EXP-0024/author_brief_template.md`
  `551f15aa418be42eb69d6a5cdc5f17b20ab97f73faef99c0dae237b90373359f`
- `author_brief_D01.md` `02e000bf02f1ae369d4841630de01c16b98796883671b2593e211e55a3d873b2`
  (push-notification campaigns of a grocery-delivery app; one campaign's configuration, as JSON)
- `author_brief_D02.md` `1993d82471a7fb29e4b612120f3c6f3186d413ba84713025cb1927333f326886`
  (a hospital pharmacy's nightly inventory reconciliation; a night-operator runbook, as a
  markdown checklist)
- unchanged code the checker uses: `research/benchmarks/work_order.py` `7f16f70556bc...` (as in
  EXP-0015 to EXP-0019), `tbs/resolver.py` `52422ca707b8...`, `tbs/canonical.py` `9afbd71dd6c7...`

**A change to a registered dependency during dev authoring (recorded).** At about 20:10Z, while
the 2 dev authors were running, the session refactored `tbs/resolver.py` for the closure.
- It moved the per-concept reference loop of `resolve()` into a public `ordered_references()`.
  Behaviour is unchanged: the resolver's 32 tests, EXP-0023's 2 planted-fault tests and the
  checker's 12 tests all passed afterwards (46 tests).
- The checker uses the resolver only to check that workspace relations resolve. The new hash is
  `d1f0711f0e41f18ac968a8ae80a0c4f25f4bc473ead3210b685d17e14246aa6e`, and it supersedes the
  `52422ca707b8...` registered above.
- `research/benchmarks/cross_context.py` is unchanged (`35fbcb97...`).

**Labeller brief, registered at 20:16:28Z**, before any held-out task existed:
`research/experiments/EXP-0024/labeller_brief.md`
`40d768588cd65659cd6565e6514e3f5d9f0668b67efb58ddfb1654beeaa444c9`.
- `{VIEW}` and `{OUT}` are filled in when it is used.
- The view holds only each held-out task's `id`, `context`, `message` and `work_order` (section 3).
- The labeller is never told about referents, gaps, a linker or any arm.

**A weakness of linker v1, seen after the freeze on non-benchmark text** (the hand-made test fixture
in `tests/test_cross_context.py`, run through `orchestrator/state/s27_dev_review.py --fixture`).
- In "the loan period the board agreed", v1 links "loan period" correctly. It also reports "the
  board agreed" as `unresolved`: "agreed" is an anchor word, so a verb after a noun is read as part
  of the description.
- v1 is not changed (section 10). Precision on the benchmark will show how often this happens. A
  rule that stops a description at a verb would be a v2 candidate for fresh data.

**Driver part 1 and the analysis, registered at 20:22:28Z**, while no task existed (the authors'
folder was still empty). sha256:
- `research/experiments/exp_0024.py` `a4af4444a5677a58a485125c67e2c1ce51510734375ac2306a9a90530ac78057`.
  It holds:
  - the exact G0 and G1 strings of section 5;
  - the arm-4 digest writer's prompt and its acceptance rules (section 4);
  - the inputs of arms 1 and 2;
  - `freeze`, which needs a 30 s stability window, one accepted task per file and its id equal to
    the file stem;
  - `labeller_view`.

  Arms 3, 3L and 4 raise until part 2 adds the 0.2 packet rendering.
- `research/experiments/exp_0024_analysis.py`
  `ceffc396dc09cbedf56c6bb6b3f90b5f39e383bc691076dd6e2db889c10aa6a4`. It holds the section 8
  rules as code: Q1 to Q3 over result rows, and Q4's span-overlap recall and precision, decision
  and linker detail.
  - One reading is made explicit: "at least" compares with a tolerance of 1e-9. In floating
    point, 19/20 - 1 is -0.05000000000000004, and exact arithmetic would put it at the margin.
  - The first test run had one failure, a wrong expectation in the test: a task at -0.25 does fail
    the -0.20 task margin.
- `tests/test_exp_0024.py` `cc6648dd7493...` (9 tests) and `tests/test_exp_0024_analysis.py`
  `2108d42dd73d...` (9 tests).

**A property test of linker v1 after the freeze** (`tests/test_linker.py`, `Properties`; the linker
unchanged). On 400 seeded random texts and workspaces it checks:
- that output is deterministic;
- that entries are ordered and never overlap;
- that each entry's text is its slice of the message;
- that every `unresolved` entry starts at a determiner or a possessive token;
- that every `linked` or `ambiguous` entry equals a label of each candidate;
- that text inside a code span gives no entry.

It passed on its first run.

**The size rules can be met together.** While the dev authors ran, a synthetic task built to the
brief's numbers (`tests/test_cross_context.py`, `full_size`) was added. It has 4 defined referents
and 1 gap, 12 concepts (8 unreferenced), 3 forbidden checks and about 2,000 words of context.
The registered checker accepts it, unchanged (`35fbcb97...`).

**Test files grew after registration; the code they test did not change.**
- `tests/test_linker.py` gained `Frozen` and `Properties`. Its hash recorded at the freeze
  (`35238b31...`) is superseded.
- `tests/test_cross_context.py` gained `full_size`, so 13 tests instead of 12. Its hash recorded
  at 20:05:44Z (`d7d745e0...`) is superseded.
- `tbs/linker.py` (`6a908ca1...`) and `research/benchmarks/cross_context.py` (`35fbcb97...`) are
  unchanged.

**Authoring in two stages.** This clarifies the order in section 7 and does not change the design.
- The 2 dev authors go first. Their files test the brief and the checker, and the session may read
  them (section 2).
- The 8 held-out briefs are written and hashed only after that. They use the template above or a
  repaired one. Any repair is recorded with its reason before the held-out authors start.
- **Held-out domains, chosen at 20:23Z before any task existed.** None is a Cycle 1 domain or a
  dev domain. The generator is `orchestrator/state/cc_heldout_briefs.py`, which is git-ignored, so
  the list is here:
  - H01: final-exam scheduling at a university registrar; the scheduling rules, as one YAML
    document.
  - H02: temperature monitoring for a vaccine cold-chain distributor; the alert thresholds and
    escalation steps, as one JSON document.
  - H03: shipping a patch for a console game at a game studio; the release-day checklist, as
    markdown.
  - H04: residential parking-permit renewals at a city transport office; the renewal rules, as one
    YAML document.
  - H05: customer-data retention and deletion at a business software company; the configuration of
    the nightly deletion job, as one YAML document.
  - H06: returns and refunds at an online furniture retailer; the refund rules, as one JSON
    document.
  - H07: quarantining flaky tests in a large company's continuous-integration system; the
    quarantine policy, as one YAML document.
  - H08: travel reimbursement for speakers at a professional conference; the reimbursement
    policy, as a markdown document.

**The 0.2 packet and driver part 2 (runner session 28), written while the held-out authors ran.**
No held-out task existed when this code was written, and the session read none.
- **The packet.** `tbs/packet02.py` is the `tbs.packet/0.2` packet of spec §9 and its default
  markdown rendering (spec draft 4: seven packet choices, D8's draft default `mentions`).
  - Arm 3's packet: the intent is the message, the primaries are the author's defined referents'
    concepts in mention order, and the closure uses the §5 defaults.
  - Arm 3L's packet: `compile_message`. Linker v1 links the message; its linked concepts, in
    first-mention order, are the primaries; its `ambiguous` and `unresolved` entries are the
    packet's `mentions`, rendered first under "Clarify before acting".
  - Both arms get `render_markdown` of their packet. The message therefore appears twice in arms 3
    and 3L, once in the prompt and once as the packet's title. That is the default rendering, and
    no required value is in the message (acceptance rule).
- **A change to `tbs/closure.py`** (spec §5 choice 7). At the depth limit, a reference that is not
  followed is now listed as `not_followed`. Arms 3 and 3L use no depth limit, so their closures are
  unchanged, and so are the dev-review numbers above. 0.1 mode is unchanged: its checks on 300
  workspaces and on the 55 Cycle 1 packets pass.
- **Driver part 2** is `research/experiments/exp_0024_runs.py`. Part 1 is imported, not changed,
  so its registered hash (`a4af4444...`) and prompt strings stand. Part 2 holds:
  - the material of every arm;
  - the arm-4 digest writer, with part 1's acceptance rules and one retry;
  - receiver jobs, a shared cost cap (no call starts once the recorded total reaches USD 15), up
    to 8 calls at once, and one retry on a CLI error or timeout;
  - scoring rows in the form `exp_0024_analysis` reads;
  - the validity checks of section 9, and a no-model `sizes` report.

  `make_cli_call` reuses `paired_handoff.make_claude_receiver`, which refuses to run when
  `ANTHROPIC_API_KEY` is set.
- **Section 9 read after checker repair (a), stated before any held-out task existed.** "Arm 2's
  input contains every required value" cannot hold for a derived check, because repair (a) keeps a
  derived value out of the context. The validity check therefore requires:
  - every required value that is not derived, by its patterns;
  - every `inputs` list of each derived check.

  The first dev run of the literal reading failed exactly on D01 k9 and D02 k3, the derived checks.
- **Dev validity** (`python3 -m research.experiments.exp_0024_runs validity --tasks
  research/benchmarks/cross_context_v1/dev.json`; dev data, never pooled). Both tasks pass:
  - the checker accepts them;
  - the oracle scores every defined referent `correct` and every gap `flagged`, and passes every
    check;
  - the null receiver scores everything `omitted`;
  - arm 1 holds no required value;
  - arm 2 holds every stated value and every derived input.

  Arm 3 carries 8 of D01's 9 and 6 of D02's 7 required values, and the one missing in each is the
  derived value. It carries every input of both derived checks.
- **Dev sizes** (`... sizes`; characters, then words of the material):

  | Task | Arm 2 | Arm 3 | Arm 3L | Concepts in arms 3 and 3L | 3L mentions |
  |---|---|---|---|---|---|
  | D01 | 10,872 / 1,973 | 3,656 / 594 | 4,575 / 755 | 8 and 11 | 2 |
  | D02 | 11,426 / 2,013 | 4,614 / 740 | 4,430 / 716 | 11 and 11 | 1 |

  Arm 3's material is 34% and 40% of arm 2's characters. The rendering adds headings, relations,
  aliases and the left-out list to the concept texts that session 27 measured (2,116 and 2,972
  characters). D01's 3L mentions are its two gaps. D02's one mention is the "escalation rule" that
  session 27's review reported `unresolved`.
- **Hashes at about 21:09Z** (sha256; superseded by the two hash lists below, one before the dev
  run and one at the end of the session):
  - `tbs/packet02.py` `2a6ea20b0f3a603618a7086b1cac8813fe16f26dd1d25ab39cc0da5d4aed2d1d`;
  - `tbs/closure.py` `01db5ec32cc0b14557bb103a3703bb577a0048320e70801fb8d12e73812f63d0`;
  - `research/experiments/exp_0024_runs.py`
    `8233ebd6c9fe49dd487ea396199c64a34390b9a2aeef6f21d6f7aab048a9ecf9`;
  - `tests/test_packet02.py` `45a1918a60b0...` (18 tests), `tests/test_exp_0024_runs.py`
    `311c8b9967a1...` (8 tests, fake calls only), `tests/test_closure.py` `522ce7456536...`.
- **Q4's gold, written in code before any label existed** (`exp_0024_runs.gold`). Section 3 says
  gold is "the author's referents that the labeller matches: the spans overlap and the
  defined-or-gap label agrees". The code reads it as follows:
  - a referent is matched when a label's span overlaps its mention and that label's `defined`
    value agrees. If several labels overlap it, one agreeing label is enough;
  - a label is placed at the first occurrence of its mention in the message, as elicitor items
    are (section 8). A label whose mention is not in the message matches nothing;
  - unmatched referents are left out of Q4 and counted, each with its reason ("label disagrees"
    or "no overlapping label");
  - `label_issues` reports the brief's own rules: a mention must be in the message, and a defined
    label's evidence must be in one context document.
- **Registered before the first model call of this experiment (the dev runs, started at
  21:20:06Z), at about 21:19Z.** No held-out task existed. The full suite and the 5 gates passed at about 21:08Z.
  Later edits have their own tests passing: driver part 2's `run` and `gold`, the CLI's 0.2
  commands, inlining's `skip`, and `load`'s malformed-input wrapper. sha256:
  - `tbs/packet02.py` `f72c6c341f5c962ed327a4a55e055b020ee08b721887f5543a84ffdbe8119383`
    (supersedes `2a6ea20b...` above);
  - `tbs/closure.py` `01db5ec32cc0b14557bb103a3703bb577a0048320e70801fb8d12e73812f63d0`;
  - `tbs/inline.py` `395b97d10c937af88ae8a3da716e97716a4511acc613071dc6f03079d9449f0e`;
  - `research/experiments/exp_0024_runs.py`
    `acbd82d457a5f04e145aea4b2637121976835fac71fad06705f201c3ff28809e` (supersedes `8233ebd6...`);
  - unchanged: `exp_0024.py` `a4af4444...`, `exp_0024_analysis.py` `34aebedc...`, the checker
    `4c84949c...`, `tbs/linker.py` `6a908ca1...`, `tbs/resolver.py` `d1f0711f...`, and
    `research/benchmarks/paired_handoff.py` `95b88185afeb...` (the CLI receiver);
  - `dev.json` `dacb8156...`.
- **The run command** (`run --phase dev|heldout|gold|elicit`) is built too. It writes each phase's
  scored rows, and keeps the dollar total in `spend.json`, so the USD 15 cap holds across
  phases. Every piece is tested with fake calls only.

**Dev pipeline run (real; section 7, step 2; dev data, reported apart and never pooled).**
- **The command**, started at 21:20:06Z: `python3 -m research.experiments.exp_0024_runs run
  --phase dev --tasks research/benchmarks/cross_context_v1/dev.json`. Its output is in
  `research/experiments/EXP-0024/runs/`: `dev.json`, `digests_dev.json` and `spend.json`. It is
  summarised by `orchestrator/state/s28_dev_summary.py`.
- **Calls and cost.**
  - 2 digest tasks and 3 digest calls, CLI default model, reported as `claude-opus-5-5`.
  - 18 haiku receiver calls, with no CLI error and no retry.
  - 2 receiver jobs skipped: D02's arm 4 at G0 and G1, as `missing_material`.
  - USD 0.152 in total: the digests USD 0.123 and the receivers USD 0.029.
- **Arm-4 digests.**
  - D01 was accepted on its first attempt: 583 words for a budget of 594.
  - D02 was rejected on both attempts (705 and 721 words, budget 740), each for one reason only,
    "names concept ids ['start-time']". The text has "the start-time change" and "the start-time
    and rerun decisions". That is an ordinary hyphenated compound, not an id copied from the
    notes.
  - As registered, D02's arm 4 is reported missing.
- **Results.** One task-arm cell has 1 run at each level. Required checks passed:

  | Arm | G0 required | G1 required | Notes |
  |---|---|---|---|
  | 1 | 0/16 | 0/16 | every defined referent and every gap `flagged`; no fabrication |
  | 2 | 16/16 | 16/16 | forbidden 14/15 at each level; gaps 4/4 flagged |
  | 3 | 16/16 | 15/16 | at G1, D01's artifact failed 8 forbidden checks (below); gaps 4/4 flagged |
  | 3L | 14/16 | 14/16 | D02's escalation rule, which linker v1 does not link, is `flagged`; forbidden 15/15; gaps 4/4 flagged |
  | 4 | 9/9 (D01 only) | 9/9 (D01 only) | D02 missing |

  - **Mean CLI input tokens at G0.** Arm 2 4,833, arm 3 2,480 (0.51 of arm 2), arm 3L 2,608,
    arm 1 927.
  - **The forbidden failures in D01's arm 3 at G1.** The artifact is a correct config. It also
    echoes old values as metadata: `"replaces": "60 minutes in design note"`,
    `"rejected_options": ["15% off", "GBP 8 off"]`, and the old split in a `replaces` field. The
    registered scoring counts these as forbidden values. This is the "set-aside" behaviour EXP-0017
    saw. The arm-3 concepts state the old values next to the new ones, as the authors wrote them.
- **Repair (c), made after this run and before any held-out digest existed.** Part 1's id rule
  rejects a digest that contains a hyphenated concept id anywhere, but a hyphen-only id such as
  `start-time` is also ordinary English. So arm 4 would go missing whenever a concept id is a
  common compound. That loses Q2 tasks for a reason that has nothing to do with the digest's
  form.
  - **The rule.** Part 2's `digest_issues` applies part 1's rules unchanged, except one: an id made
    only of lowercase words joined by hyphens counts as named only when it is written in
    backticks. Ids with digits, `_` or `.` count wherever they appear, as in part 1.
  - `write_digests` uses it. Part 1 (`a4af4444...`) is not changed.
  - It concerns the arm-4 control only. It changes no arm's material and no scoring.
  - Applied to D02's two stored attempts, with no new call, both are accepted. The dev rows stay
    as run, with D02's arm 4 missing.
  - `tests/test_exp_0024_runs.py` gained a test for it (11 tests).
  - The new hash of `research/experiments/exp_0024_runs.py` is recorded at the end of the
    session, under "Hashes at the end of session 28".
- **The run files, put in the call-cost audit's form** (`research/experiments/call_costs.py`,
  unchanged). Its test, `tests/test_call_costs.py`, failed on the first dev files for two reasons:
  - the 2 skipped jobs were rows with no cost;
  - the digest attempts' costs sat outside `rows[]`.

  The changes in part 2:
  - a phase file's `rows` now holds one row per model call;
  - jobs that made no call go to `skipped`, unscored;
  - the digests file is `{rows: one per digest call, tasks: what arm 4 uses}`;
  - a retried job's `cost_usd` now sums both attempts. Before, a retry's first cost was in the
    cap's total but not in the row.

  `orchestrator/state/s28_reformat_dev.py` restructured the two dev files to match, with no value
  changed: 18 call rows and 2 skipped jobs, and 3 digest rows. `python3 -m
  research.experiments.call_costs` then prints "audit: clean". EXP-0024 shows 21 calls, 54,845
  input and 43,733 output tokens and USD 0.15. All experiments together come to 1,527 calls and
  USD 16.70.

## Held-out runs, gold check and analysis (runner session 34)

Runner session 34 started at about 01:17Z on 2026-11-04, in the last minutes of the implementation
phase. It made this experiment's held-out model calls from 01:27:46Z, when testing_verification
began. It followed section 7's order: held-out runs, then the gold check, then the analysis. The
second labeller had already run in session 28.

**Checks before any held-out call** (01:18Z to 01:22Z). No model call was made, and held-out
content was read only as checker output and counts.
- `python3 -m research.experiments.exp_0024_packet_fingerprint` printed EXP-0027's four lines.
  These are dev arm 3 `7b0144c7…` and arm 3L `1e9e3031…`, and held-out arm 3 `167a87f3…` and arm
  3L `4a433520…`. All 8 held-out arm-3 packets are `ready`.
- Every registered file has its recorded hash (`python3 orchestrator/state/hashes.py …`):
  - the analysis `34aebedc…`, driver part 2 `428f9981…`, part 1 `a4af4444…` and the assembly
    `9f0b0a71…`;
  - `tbs/linker.py` `6a908ca1…`, `tbs/packet02.py` `c20476d4…`, `tbs/closure.py` `22b1e411…` and
    `tbs/inline.py` `395b97d1…`;
  - det_v1 `25a68ff2…`, det_v2 `8c542b06…`, `tbs/model_elicitor.py` `f2c09667…` (unchanged since
    EXP-0005) and `research/benchmarks/paired_handoff.py` `95b88185…`;
  - the checker `4c84949c…`, `heldout.json` `6cbd5e41…`, `dev.json` `dacb8156…` and `labels.json`
    `79be7614…`.
- **Section 9** (`python3 -m research.experiments.exp_0024_runs validity --tasks
  research/benchmarks/cross_context_v1/heldout.json`). Each of the 8 tasks passes:
  - it has no checker issue;
  - the oracle receiver passes every check and scores each referent as section 9 requires, and
    the null receiver scores everything `omitted`;
  - arm 1 carries no required value, and arm 2 misses no value and no derived input.

  Arm 3 carries 48 of the 56 required values (7/8, 7/8, 6/7, 6/7, 5/6, 4/5, 7/8 and 6/7 for H01
  to H08), with no derived input missing.
- `ANTHROPIC_API_KEY` is not set, so the calls go through the CLI's own login (the driver refuses
  to run with the key set). `spend.json` held USD 0.15207, from the dev phase.

**How the phases were run.** `orchestrator/state/s34_run_all.py` (git-ignored) waited for
01:27:46Z. It then ran the driver's own four commands one after another, because the phases share
`spend.json`, and recorded each start, end and exit code. It would have stopped before the next
phase if a phase had exited non-zero or more than half of a phase's rows had an error. The four
commands:
1. `python3 -m research.experiments.exp_0024_runs run --phase heldout --tasks
   research/benchmarks/cross_context_v1/heldout.json`
2. `python3 -m research.experiments.exp_0024_runs run --phase gold --tasks
   research/benchmarks/cross_context_v1/heldout.json`
3. `python3 -m research.experiments.exp_0024_runs run --phase elicit --tasks
   research/benchmarks/cross_context_v1/dev.json`
4. `python3 -m research.experiments.exp_0024_runs run --phase elicit --tasks
   research/benchmarks/cross_context_v1/heldout.json`

**The held-out phase** (01:27:46Z to 01:33:50Z, exit code 0). The driver printed `{"phase":
"heldout", "rows": 160, "usd": 0.6382, "total_usd": 0.79027, "errors": 0}`. Counts are from
`python3 orchestrator/state/s34_summary.py` (git-ignored), which prints no artifact text.
- **Arm-4 digests** (01:27:46Z to 01:29:40Z, `runs/digests_heldout.json`). There were 8 calls,
  one per task, all reported as `claude-opus-5-5` (the CLI default). Every digest was accepted on
  its first attempt, so arm 4 has material on every task. Together they used 17,652 input and
  11,381 output tokens, USD 0.368772.

  | Task | H01 | H02 | H03 | H04 | H05 | H06 | H07 | H08 |
  |---|---|---|---|---|---|---|---|---|
  | Budget (arm 3's rendered words) | 541 | 647 | 760 | 615 | 625 | 488 | 827 | 481 |
  | Digest words | 525 | 631 | 750 | 639 | 594 | 475 | 836 | 474 |

  Two digests are slightly over budget (H04 by 24 words, H07 by 9). Part 1's acceptance rules
  accepted both, unchanged.
- **Receivers** (01:29:40Z to 01:33:50Z, `runs/heldout.json`, 825,946 bytes):
  - 160 rows, 16 for each arm and level, all reported as `claude-haiku-5-5`;
  - no error, no retry and no skipped job;
  - call seconds: median 10.7, min 5.4, max 36.5 (1,971.9 in all);
  - 422,412 input and 399,764 output tokens, USD 0.269428.
- `spend.json` now reads USD 0.79027 (dev 0.15207, held-out 0.6382).

**The gold phase** (01:33:50Z to 01:34:33Z, exit code 0; `runs/gold.json`). The driver printed
`{"phase": "gold", "rows": 16, "usd": 0.971314, "total_usd": 1.761584, "errors": 0}`.
- 16 rows: arm 2 at G0 on each task, 8 reported as `claude-opus-5-5` and 8 as `claude-sonnet-5-5`;
- no error, no retry and no skipped job;
- call seconds: median 16.3, min 8.4, max 31.3;
- 79,937 input and 31,936 output tokens, USD 0.971314.

**The gold check** (section 7, reading 1). `python3 -m research.experiments.exp_0024_report
worksheet` reads only `gold.json`. Of the 56 required checks, it confirms 55, and 1 is suspect.
`orchestrator/state/s34_verdicts.py` (git-ignored) printed that check, the work order and both gold
artifacts. The verdict was made before any receiver result was shown: until then the session had
seen only the counts above.
- **`H01:k7`** (item `seating_cap`, tag `direct`, referent `r3`). The context evidence is "no more
  than 60% of the listed seats". The check's patterns are:
  - `\b60\s*(%|percent|per ?cent)`;
  - `(percent|pct)\W{0,5}60\b`;
  - `(?<![\d.])0?\.60?\b`.

  The reference artifact passes it with `seating_cap_percent: 60`.
  - **What the gold runs wrote.** Both state the value: opus writes
    `seating_cap_percent_of_listed_seats: 60   # D-03; Facilities' earlier 55% was rejected` (line
    50), and sonnet writes `seating_cap_percent_of_listed_seats: 60` (line 20). Both also give the
    Field House's `seats_at_cap: 660`, which is 60% of its 1,100 listed seats. Neither run has a
    match.
  - **Why they fail.** The key puts word characters (`_of_listed_seats`) between `percent` and
    `60`. The second pattern allows at most 5 non-word characters there. No 60 is followed by a
    percent sign or word, and there is no 0.6.
  - **Verdict: dropped.** The pattern rejects a correct form (EXP-0013's third reason). The check is
    not edited. Dropping it leaves every score (reading 2).

**The elicitor phases** (`runs/elicit_dev.json` and `runs/elicit_heldout.json`). There were no
errors, and each row is one reply.

| File | Time | Rows | Model | Tokens in / out | USD | `dangling_reference` items per task |
|---|---|---|---|---|---|---|
| `elicit_dev.json` | 01:34:33Z to 01:34:59Z | 4 | haiku | 4,819 / 2,477 | 0.002202 | D01 5, D02 6 |
| | | | opus | 4,770 / 849 | 0.055124 | D01 5, D02 7 |
| `elicit_heldout.json` | 01:34:59Z to 01:36:55Z | 16 | haiku | 19,276 / 10,701 | 0.009204 | 4, 6, 5, 5, 6, 2, 5, 3 (H01 to H08) |
| | | | opus | 19,074 / 4,423 | 0.240988 | 3, 7, 5, 4, 1, 2, 2, 2 |

The models are reported as `claude-haiku-5-5` and `claude-opus-5-5`. The phases cost USD 0.057326
and USD 0.250192. The wrapper finished at 01:36:55Z.

**Dollars.** `spend.json` reads USD 2.069102, against the USD 15 cap:
- dev 0.15207, held-out 0.6382 and gold 0.971314;
- elicitors 0.057326 (dev) and 0.250192 (held-out).

No job met the cap. The projection for the arm-4 digests and haiku receivers was USD 0.59 to 0.91,
and they cost USD 0.638. `python3 -m research.experiments.call_costs` prints "audit: clean". It
counts EXP-0024 at 225 calls, 622,785 input and 505,264 output tokens and USD 2.07, and all
experiments together at 1,731 calls and USD 18.62.

**The analysis** (01:37Z): `python3 -m research.experiments.exp_0024_report heldout --drop H01:k7
--out research/experiments/EXP-0024/analysis_heldout.json`.
- **It is final, with nothing pending.**
  - The gold check: 55 confirmed, 1 suspect, dropped.
  - Rows: 160 with no error, and no skipped job.
  - No stored row differs from its fresh scoring, and no task is left without a scored check.
  - Q4's method code matches the recorded versions.
  - Q4's gold is 55 referents, all matched by the labeller. The drop takes referent `H01:r3` out of
    the referent outcomes, because `k7` was its only required check. So Q3's defined counts are 39
    referents x 2 repeats = 78 per arm and level, and Q1 and Q2 count 55 scored checks x 2 = 110
    per arm.
- Each question below is decided by section 8's rule, applied by the registered code. These are
  held-out rows, from haiku at G0 unless a line says otherwise.

**Q1 (primary): yes.** Arm 3 reaches arm 2's success at less than half the input tokens.
- **Pooled:** arm 3 passes 108 of 110 scored required checks (0.982), and arm 2 passes 106 of 110
  (0.964). The difference is +0.018, against a margin of -0.05.
- **Per task** (arm 3 minus arm 2): H04 +0.071, H06 -0.100, H07 +0.125, and 0 on the other five.
  The worst is H06 at -0.10, against a margin of -0.20.
- **Input tokens.** Arm 3's mean CLI input is 2,420.6 tokens and arm 2's is 5,018.9, a ratio of
  0.482 against a limit of 0.5. This condition is the closest of the three: on the two dev tasks
  the ratio was 0.513, which would have failed it.
- **Also reported:**
  - arm 3's rendering carries 47 of the 55 scored required values (one per task is not carried);
  - at G0, arm 3 passes 93 of 94 carried values and 15 of 16 not carried;
  - arm 2 passes 90 of 94 carried and 16 of 16 not carried.

  Each of the 8 not-carried values is a `derived` check, a value the context states nowhere, and
  arm 3 carries all of their inputs (section 9). So "not carried" here means "to be computed", and
  arm 3's receivers computed 15 of 16.

**Q2 (form at matched length): no form effect**, the null result section 8 expected.
- Arm 3 passes 108 of 110 and arm 4 passes 107 of 110, a pooled difference of +0.009 (an effect
  needs at least 0.10).
- The difference has the same sign on 1 of 8 tasks (an effect needs 6). All 8 tasks have both arms.

**Q3 (fabrication).**
- **Q3a: fabrication is not a measured risk.** Arm 1 (the message alone) has 78 outcomes over
  defined referents: 75 `flagged` (0.962), 3 `omitted` (0.038), and no `wrong` or `correct`. Wrong
  is 0, against the 0.20 threshold.
- **Q3b: no signal for arm 3L.** No arm fabricated any gap: the `fabricated` share is 0 of 30 in
  arms 2, 3, 3L and 4.
  - `flagged`: arm 2 30/30, arm 3 30/30, arm 3L 29/30 and arm 4 29/30. The rest are `omitted`.
  - Paired 3L against 3 (30 pairs): fabricated 0 against 0, flagged 0.967 against 1.0.

  A signal needs a fabricated share at least 0.20 lower and a higher flagged share. Neither holds.
- **Q3c: G1 against G0** (every arm). The instruction removed no fabrication, because there was
  none at G0. Over all arms:
  - gaps: `flagged` 0.987 at G0 and 0.980 at G1, and the rest `omitted`;
  - defined referents: `correct` 0.567 and 0.559, `flagged` 0.254 and 0.277, `wrong` 0.136 and
    0.123.

  Required passes from G0 to G1:

  | Arm | 1 | 2 | 3 | 3L | 4 |
  |---|---|---|---|---|---|
  | G0 | 1 | 106 | 108 | 92 | 107 |
  | G1 | 0 | 109 | 109 | 91 | 106 |

  Required passes moved by at most 3 per arm between G0 and G1, over 16 runs each. No test of these
  differences was registered.
- **What `wrong` means on a defined referent** (section 6, as the checker scores it). The referent
  is `correct` only when every check on it passes, forbidden checks included. The 42 forbidden
  checks hold 22 `superseded` values and 20 `distractor` values. At G0, forbidden values were kept
  out in 84 of 84 results for arm 1, 71 for arm 2, 60 for arm 3, 63 for arm 3L and 52 for arm 4.
  - **A recount without the analysis modules** (`python3 orchestrator/state/s34_crosscheck.py`,
    git-ignored, reading the stored rows with `json` only). Of the 53 `wrong` outcomes on defined
    referents at G0 in arms 2, 3, 3L and 4, 48 have every required check passing and a forbidden
    check failing. Only 5 have a failed required check.
  - **Which forbidden kind failed:**

    | Arm | `superseded` | `distractor` | both | none (a required check failed) |
    |---|---|---|---|---|
    | 2 | 4 | 3 | 0 | 2 |
    | 3 | 13 | 1 | 1 | 0 |
    | 3L | 11 | 2 | 0 | 1 |
    | 4 | 11 | 0 | 3 | 1 |

  - **Reading.** In the packet-based arms, `wrong` mostly means that the artifact states the
    current value and also the old one. This is the "set-aside" behaviour seen on dev and in
    EXP-0017.
  - **What each arm was given** (`python3 orchestrator/state/s34_superseded_in_material.py`,
    counts only, using the checks' own patterns on each arm's material). The materials state these
    forbidden values (22 superseded, 20 distractor):

    | Arm | Superseded | Distractor |
    |---|---|---|
    | 1 | 0 | 0 |
    | 2 | 22 | 20 |
    | 3 | 21 | 19 |
    | 3L | 20 | 17 |
    | 4 | 20 | 17 |

    So arm 3's receivers were not given more old values than arm 2's. The difference lies in what
    they repeat. Why was not examined; one untested guess is that a concept states the old value
    right next to the new one.
  - **Not part of Q1.** Section 8 defines Q1's success on required checks only, so forbidden
    values do not enter it. Read beside Q1's "yes": arm 3 kept forbidden values out less often than
    arm 2 (60 against 71 of 84 at G0, 57 against 59 at G1). So a receiver of arm 3 more often
    mentions a superseded value. The failure review below found that at G0 every such mention, in
    every arm, names the value as superseded or rejected and does not use it.

**Q4 (the sender-side measure; gold 55 referents).**

| Method | Items | Covered (recall) | Useful items (precision) |
|---|---|---|---|
| linker v1 | 73 | 47 (0.855) | 65 (0.890) |
| det_v1 | 0 | 0 (0.000) | none (NaN) |
| det_v2 | 12 | 12 (0.218) | 12 (1.000) |
| model elicitor, haiku | 36 | 34 (0.618) | 35 (0.972) |
| model elicitor, opus | 26 | 24 (0.436) | 24 (0.923) |

- **Beats the surface rules: no.** The recall condition holds easily: 0.855 against det_v2's
  0.218 + 0.20 = 0.418. The precision condition fails: 0.890 against det_v2's 1.000 - 0.05 = 0.950.
  det_v2 made only 12 items and every one was useful.
- **Clears the model bar: yes.** Linker recall 0.855 against the better model's (haiku) 0.618 -
  0.05 = 0.568, with precision 0.890 against 0.50.
- **The linker alone:**
  - it linked 30 of 40 defined referents to the right concept (0.75);
  - it flagged 10 of 15 gaps as `unresolved` (0.67);
  - it made 9 extra links.
- **Wrong links: 8.** `orchestrator/state/s34_wrong_links.py` uses the analysis's own entries and
  gold, and only reports.
  - **2 are defined referents linked to another concept.** H01 "the exam window in the academic
    calendar" was linked to `academic-calendar`, where the gold is `exam-period`. H08 "the hotel
    limit Marta updated" was linked to `marta`, where the gold is `hotel-cap`.
  - **6 are gaps whose mention names a source the context defines.** Examples are "the retry limit
    from the incident review" (linked to `incident-review`) and "the per-team quarantine cap from
    the March review" (`march-review`). The others are `vendor-call`, `probe-checklist`,
    `load-test` and, for "the price-drop adjustment window", `return-window`. The registered
    reading counts any link inside a gap as wrong, because the receiver gets a definition there.
  - **Misses:** the linker left 8 defined referents unlinked, 3 of them flagged `unresolved`
    instead. Examples are "Dmitri's exit rule" and "the build that cleared cert". It also left 3
    gaps neither linked nor flagged.
- **Against the expectation stated in section 8** (high link recall, low gap recall). Link
  accuracy was 0.75 and the gap flag rate 0.67, so gap recall was not low. The model elicitors'
  recall (haiku 0.618, opus 0.436) is lower than on EXP-0007's v3 set, a different benchmark,
  where both found all 7 agreed dangling references. Every item of every method was placed exactly
  (no unplaced items).
- **Arm 3L** (reported, not decisive). The linker compiles arm 3L's packet, so its misses and
  wrong links reach the receiver.
  - At G0, arm 3L passed 92 of 110 required checks, against arm 3's 108. Its losses against arm 3
    were 4 on H01, 2 on H03, 2 on H04, 2 on H06 and 6 on H07.
  - The linker missed or mislinked a defined referent on H01, H03, H06 and H07 among these, and
    also on H02, H05 and H08, where arm 3L lost nothing. The failure review below traces 28 of arm
    3L's 37 failures, both levels, to the linker.
  - No registered question compares 3L with arm 2. Measured against Q1's margins, it would fail
    both: pooled 0.836 against 0.964, and per task H01 -0.29, H06 -0.30 and H07 -0.25.

**Reported, not decisive** (`analysis_heldout.json`, `reported`). Per arm at G0:

| Arm | Required passed | Forbidden kept out | Mean input tokens | Mean output tokens | USD (16 calls) | Mean call s |
|---|---|---|---|---|---|---|
| 1 | 1/110 | 84/84 | 930.7 | 1,360.6 | 0.0135 | 8.1 |
| 2 | 106/110 | 71/84 | 5,018.9 | 3,856.8 | 0.0451 | 17.9 |
| 3 | 108/110 | 60/84 | 2,420.6 | 1,912.8 | 0.0218 | 10.1 |
| 3L | 92/110 | 63/84 | 2,588.4 | 1,956.4 | 0.0214 | 9.8 |
| 4 | 107/110 | 52/84 | 2,111.6 | 2,194.4 | 0.0229 | 10.6 |

- Per task at G0, arm 3 passed every scored check on 7 tasks; on H06 it passed 8 of 10.
- Arm 1's single pass is on H03.
- TODO mentions: arm 1 14 at G0 and 19 at G1, arm 4 3 at G0, and none elsewhere.
- Per-task tables by arm and level are in the file.

**Dev, reported apart and never deciding** (`python3 -m research.experiments.exp_0024_report dev
--out research/experiments/EXP-0024/analysis_dev.json`).
- It is not final, by design, and no stored row differs from its fresh scoring.
- Session 33's dev numbers are unchanged. Now that the dev elicitors have run, dev Q4 with the
  author referents as gold reads:
  - linker 12 of 14 (precision 16 of 17);
  - det_v2 4 of 14 (4 of 4);
  - haiku elicitor 11 of 14 (11 of 11);
  - opus elicitor 12 of 14 (12 of 12).
- On dev, "beats the surface rules" would be no and "clears the model bar" yes. Dev Q1 reads no
  (token ratio 0.513).

**Checks after the analysis.**
- **The recount** (`orchestrator/state/s34_crosscheck.py`, stored rows with `json` only, not the
  report or analysis modules) gives the same numbers as the registered analysis:
  - G0 required passes of 1, 106, 108, 92 and 107 of 110 for arms 1, 2, 3, 3L and 4;
  - Q1's per-task differences and its 0.4823 token ratio;
  - Q2's single same-sign task;
  - Q3a's 75 flagged and 3 omitted, and every Q3b gap count.
- **Unchanged files.** After the runs, every file listed under "Checks before any held-out call"
  still has its recorded hash: 13 were rehashed at 01:40Z and the other 3 at 01:43Z. `git status`
  shows changes only to this record, `reports/CYCLE_02.md` and `runs/spend.json`, plus the new run
  and analysis files. No registered module was edited.
- **Tests and gates** (from 01:38:33Z).
  - `python3 -m unittest discover -s tests -t .` ran 582 tests, OK, with 1 skipped (the opt-in
    JavaScript engine test).
  - `python3 -m gates check` passed all 5 gates by 01:40:43Z, with F1 0.9388, equal to the
    champion.
  - After the failure review, on the final tree, the suite ran 582 tests again, OK with 1 skipped,
    and all 5 gates passed again by 01:57:45Z ("protected files match pin", F1 0.9388). The audit
    still reads 1,731 calls, USD 18.62, clean.
  - Before the runs, `tests.test_exp_0024_report`, `tests.test_exp_0024_runs` and
    `tests.test_exp_0024_analysis` ran 42 tests, OK. `python3 -m
    research.experiments.exp_0024_report_mutations` printed `mutants 28 survived or skipped []`.
- **Files written** (sha256):
  - `runs/digests_heldout.json` `b507f914…`, `runs/heldout.json` `4b3deb66…` and
    `runs/gold.json` `fbff2aac…`;
  - `runs/elicit_dev.json` `f8cd45bc…`, `runs/elicit_heldout.json` `e6e7c793…` and
    `runs/spend.json` `835a6d6a…`;
  - `analysis_heldout.json` `5972c230…` and `analysis_dev.json` `ecda8be6…`;
  - from the failure review below: `review.json` `43370bb1…` and `review_blind.json` `364c65db…`.

  The receiver, gold and digest files hold the model artifacts, which the rescoring check needs.
  `heldout.json` is 825,946 bytes; EXP-0018's receiver file sets the precedent.

**Failure review** (descriptive, after the analysis; from 01:47Z). Section 8 does not require it,
and it changes no registered score, verdict or check (directive rule 6).
- **Scope.** Every failed scored required check in arms 2, 3, 3L and 4, at G0 and G1: 52 failures.
- **Method.** `orchestrator/state/s34_review_sheet.py` (git-ignored) printed, for each failure:
  - the check and its evidence;
  - the reference artifact's match;
  - whether the arm's material carries the value;
  - the linker's status on the referent;
  - the artifact's matching lines and its flag lines.

  The session read each failure, opening the artifact where the sheet was not enough, and gave it
  one of EXP-0013's classes. `orchestrator/state/s34_write_review.py` wrote
  `research/experiments/EXP-0024/review.json`. It checks that each failure's key and check are in
  the sheet's order, and that each quoted excerpt is in the artifact. It also adds the checker's own
  `flagged` reading and the linker's status.
- **Result: no `wrong_value` anywhere.** 21 failures are `checker_miss` and 31 are `omitted`.

  | Arm | Failures (G0 + G1) | `checker_miss` | `omitted` |
  |---|---|---|---|
  | 2 | 5 (4 + 1) | 5 | 0 |
  | 3 | 3 (2 + 1) | 3 | 0 |
  | 4 | 7 (3 + 4) | 6 | 1 |
  | 3L | 37 (18 + 19) | 7 | 30 |

- **The checker misses** sit in 4 checks: `H06:k5` 10, `H07:k1` 7, `H04:k7` 3 and `H06:k4` 1. In
  each, the right value is stated in a form the patterns reject:
  - `"deadline_hours_after_delivery": 72` or `…_from_delivery": 72`, where words sit between "hours"
    and 72;
  - `threshold_percent: 3`, `flake_threshold_pct: 3` or `rate_percent: 3`, where the unit is in the
    key, and `H07:k1` has no pattern with the unit before the number;
  - `any_pcn_on_holder_account_unpaid_more_than_45_days_after_issue`, where `\b` never matches
    inside snake_case;
  - `"unit": "business_days", "days": 7`.

  This is the same family as the dropped `H01:k7`. The gold check could not catch these: a gold run
  passed each of the 4 checks, so EXP-0013's rule confirmed them. The rule finds only checks that
  every gold run fails. This is a finding for a future checker version, recorded and not applied.
- **What it means for the registered results** (descriptive; nothing is rescored).
  - Every failure in arms 2 and 3 is a checker miss. So arm 2's 4 and arm 3's 2 G0 failures,
    including the H06 difference of -0.10 that set Q1's worst task, are scoring artifacts, not
    receiver errors. Q1's decision does not depend on them either way.
  - Arm 4's one real failure is an uncomputed derived value (H04 `second_vehicle_fee`, stated as
    "x1.5").
- **Arm 3L: 28 of its 30 omitted values trace to linker v1** (`linker` field). The receiver could
  not state a value its packet lacked.
  - 8 come from the one mislink: H01's exam window linked to `academic-calendar`, so the exam dates
    were never carried.
  - 20 come from missed mentions:
    - H03 "the build that cleared cert" (4);
    - H06 "the refund-timing promise…" (4);
    - H07 "Dmitri's exit rule" (4) and "the exemptions security asked for" (8).
  - The other 2 are H04's derived amount, not computed although the concept was linked right.
  - By the checker's flag-line rule, 27 of the 31 omitted values (all arms) were flagged as missing.
    One more was flagged in a `- [ ]` checklist line, which that rule does not read.
  - So arm 3L's deficit against arm 3 is the linker's misses, not misreading by the receiver. Its 7
    checker misses are on the same 4 checks as the other arms'.
- **A blind re-classification agrees on all 52.** At about 01:50Z one fresh general-purpose
  subagent was started in the background. It got:
  - the 52 failures without classes (`orchestrator/state/s34_blind_list.json`: key, check, item,
    tags, patterns and evidence);
  - the three class definitions;
  - `runs/heldout.json`.

  It was told not to open `review.json`, this record, `reports/` or any other session file.
  - **The run:** 248 s, 12 tool uses and 122,066 subagent tokens, which the ledger misses.
  - **Its output:** `research/experiments/EXP-0024/review_blind.json` (sha256 `364c65db…`, copied
    from `orchestrator/state/s34_blind_review.json`). It reports 0 `wrong_value`, 31 `omitted` and
    21 `checker_miss`. Its one hard case was n=3 (`start: after 2026-12-04`, "a lower bound rather
    than a date"), which it classed `omitted`.
  - **Agreement** (`orchestrator/state/s34_compare_blind.py`): the same class on 52 of 52, in every
    arm.
  - `review.json` is sha256 `43370bb1…`. Both reviewers are Claude models, so agreement this
    complete may be shared bias (section 11).
- **Forbidden-check failures at G0** (descriptive, no score changed). These are 90 failures in
  arms 2, 3, 3L and 4.
  - **Arms 2 and 3** (37 failures; `orchestrator/state/s34_forbidden_sheet.py 2,3 G0`, git-ignored).
    Each matching line was read, with its context where it was a bare list item. Every one names the
    old or rejected value as such:
    - with words such as "55% was rejected", "supersedes 09:00, 13:00, 17:00", "Do not use
      1.4.2.3790", "out of date", "moved from 01:00 UTC" and "raised from 2%";
    - or under a `supersedes:`, `rejected:`, `rejected_alternative` or `decisions_not_in_effect:`
      key.
  - **Arms 4 and 3L** (53 failures; `orchestrator/state/s34_forbidden_cues.py 4,3L G0`). 45 have
    such a cue on every matching line or its parent key, found by a pattern and not read one by one.
    The other 8 were read, and they are history too: "plan v3 said 2x", "Do **not** use
    1.4.2.3790", "up from 88", "reduced from 90" and `"changed_from": "48 hours…"`.
  - **So no forbidden failure at G0 uses a superseded or rejected value as the current one.** 48 of
    the 53 `wrong` referent outcomes of arms 2 to 4 at G0 come from the registered rule: a forbidden
    check fails on any mention, history included. The other 5 have a failed required check (classed
    above). The arms differ in how often their receivers annotate history, not in getting values
    wrong. G1 was not examined.
- **Not done:** any linker or checker change. Section 10 makes a linker v2 a new candidate for fresh
  data, and a checker change would be a new version, never applied to these runs.

## Forbidden-check failures at G1, and a checker candidate (runner session 35)

This section is descriptive and written after the analysis was final. No score, verdict, check or
registered file changed (directive rule 6).

- **Method.** Session 34's cue script, committed unchanged in logic as
  `research/experiments/exp_0024_forbidden_cues.py` (sha256 `0e40879e…`).
  - For G1 and G0, its listing and totals equal those of the git-ignored original.
  - Command: `python3 -m research.experiments.exp_0024_forbidden_cues 2,3,3L,4 G1 --json …`.
  - Output: `forbidden failures 97 every matching line cued 73`.
  - By arm: failures 2: 25, 3: 27, 3L: 24, 4: 21; cued 18, 22, 18, 15.
  - Every uncued failure was read: 7, 5, 6 and 6 by arm.
- **Result.** All 24 read failures are mentions, not uses
  (`research/experiments/EXP-0024/review_forbidden_g1.json`, sha256 `a244aa96…`). By form:
  - 5 are in the "Superseded value" column of a table under "Superseded values (do not use)";
  - 6 are list items under `do_not_use:` or `not_to_use:`;
  - 4 are "Do **not** ship …" or "must not be used" notes;
  - 6 are history: "reduced from 90", `"changed_from_hours": 48`, "7 days until the 4 March
    review", "Plan v3 specified 2x … changed this";
  - 3 are the load-test rationale for 3x ("at 2x, p95 … 41 seconds").

  So, as at G0, **no forbidden failure at G1 uses an old value as the current one.** The cue
  pattern misses `do_not_use`, `changed_from`, "reduced from", "must not be used" and bold "**not**".
  Arm 2's forbidden failures rise from 13 at G0 to 25 at G1, and arm 4's fall from 32 to 21. The
  stronger instruction changes how often receivers write history down, not whether they use it.
  Whether such notes cost a reader anything was not measured.
- **A checker candidate.** EXP-0030 builds `research/benchmarks/checker_v2.py`. It is a new module
  that reads unit-in-key and snake_case forms, and it is audited on recorded artifacts. It passes
  all 21 of this review's checker misses (in-sample), and the 9 further such forms read after its
  freeze (H01:k7, gold and dev). It newly passes nothing in arm 1.
  - An independent code review found that version 0.1 could read values the artifacts do not
    state, 4 times in these artifacts (a comment's old value read next to the unit).
  - Version 0.2 fixes this and gives the same results on this experiment's rows.
  - It is a candidate for fresh data only: none of this experiment's results is recomputed with
    it.
