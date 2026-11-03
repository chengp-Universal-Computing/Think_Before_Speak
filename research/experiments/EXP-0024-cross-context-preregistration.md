# EXP-0024 (pre-registration): messages that refer to context the receiver never saw

- Date: 2026-11-03, runner session 27, Cycle 2, research_planning. **Status: registered, not
  run.** No task, author brief, checker output, sender output or receiver output exists. This
  record fixes the design of ADR-0004 section 5 before any of them exist.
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
