# Review of EXP-0034's analysis plan (session 42, Reviewer subagent)

- Started 07:59:58Z. Read: `research/experiments/EXP-0034/analysis_plan.md` (the plan);
  ADR-0005 §5 and its Review item 3; EXP-0024's pre-registration lines 1 to 295; EXP-0035;
  EXP-0034's record. To settle readings I also read, without changing anything:
  `research/experiments/exp_0024_analysis.py` lines 1 to 110, the docstring of
  `exp_0024_report.py`, the assumptions in `adr_0005_cost_projection.py`, a grep of
  `research/frozen.json`, and a grep of the v2 author template for gaps (it keeps 1 or 2 gaps).
  No task file and nothing under `orchestrator/state/cc_v2/` was opened. No commands except `date`.
- Severity: **high** = a verdict could change or cannot be computed; **medium** = an unstated
  deviation or an unfairness; **low** = wording.
- Where to find each question's answers: computability P2 to P5, P7 to P9, P14; fidelity to
  ADR-0005 §5 P18 (plus P10, P12); "as EXP-0024" P15 (plus P2, P3, P6, P21); fairness of Q5/Q6
  P5, P8, P10, P11, P16, P17, P20; forking paths P1, P3, P6, P13, P20; cost P14, P24.

## Findings

**P1 (high). Amendments stay open after the Developer has seen the held-out material.**
- Plan: "A change after that is an amendment: it is dated, gives a reason, and must come before
  the first held-out receiver call."
- Problem: by the first held-out receiver call (order step 6) the Developer has read the frozen
  held-out tasks (step 3), the validity checks (step 4: arm 1/2 contents, arm 3's carried share),
  and every arm 3S workspace and arm 5 digest (step 5). Receiver input tokens are a deterministic
  function of the prompt, so Q1's and Q5's token conditions and the carried shares are close to
  known before any receiver runs. M, the token definition, the rendering, the pooling, the
  missing-arm rule or a second scorer could then be amended with that knowledge.
- Amendment: close the amendment window when the Developer first reads a held-out task (the
  freeze). After that, allow only recorded pipeline-bug fixes, reported as deviations, with the
  analysis as registered also reported and deciding.

**P2 (high). "Pooled", error rows and margin arithmetic have two readings.**
- Plan: "\"Success\" is the pass rate on confirmed and kept required checks, pooled over tasks and
  repeats."
- Problem: pooled can mean all check results together (micro: tasks with 20 checks weigh 4x a task
  with 5) or the mean of per-task rates. Neither is stated. Also unstated: what happens to a
  receiver row that still errors after a retry (scored as empty, or left out, which unpairs arms),
  whether receiver calls are retried at all (the plan cites EXP-0024 §7 only for the gold check),
  and the float tolerance at the margins. EXP-0024 fixed these in code and in its later "analysis
  assembly" section (micro pooling in `exp_0024_analysis.pass_rate`; error rows after one retry
  left out and counted; `EPS = 1e-9` because "19/20 - 1 = -0.05 in exact arithmetic,
  -0.05000000000000004 in floating point"). Those are outside "sections 1 to 11", so the plan does
  not import them. A pooled difference or a per-task difference exactly at -0.05 or -0.20 flips
  on this.
- Amendment: state that success is micro-pooled over check results, receiver calls are retried once
  on a CLI error and rows still in error are left out and counted, and every threshold comparison
  uses EXP-0024's `at_least` with `EPS = 1e-9`.

**P3 (high). The analysis code for Q1s, Q5, Q6 and M\* is not registered before data.**
- Plan: "A new `research/experiments/exp_0034.py` (prompt strings included) and its tests are
  registered by sha256 in the record before any held-out call, as EXP-0024's driver was. It reuses
  EXP-0024's frozen functions by import."
- Problem: only the driver is registered. EXP-0024's frozen `q1` (in `research/frozen.json`)
  hard-codes arms "3" and "2" and does not filter by receiver model, and no frozen function computes
  Q5's amortised cost, Q6's matched success and dollar comparison, or M\*. That code would be
  written later, possibly after results, and every reading in P2, P4, P5, P7 and P8 would be fixed
  by it.
- Amendment: write the analysis functions for Q1, Q1s, Q5, Q6 and M\* (reusing
  `exp_0024_analysis` by import), test them on synthetic rows and the dev run, and register them by
  hash before the first held-out receiver call, as EXP-0024 did in session 33.

**P4 (high). A missing arm 3S or arm 5 has no scoring rule.**
- Plan: "If both attempts fail, the task's arm 3S is reported missing." and "One retry; if both
  attempts fail, arm 5 is reported missing for that task."
- Problem: not stated whether the task is dropped from Q5 and Q6 (and whether arm 2's or the other
  arm's runs on it are dropped too, i.e. paired), or scored as a failure. Dropping it hides a
  failure of the method, which contradicts §9's "what a sender or writer misses is part of the
  result"; Q6 could compare arms on different task sets; Q5's "on any task" condition is undefined
  for that task. The choice can flip Q5 and Q6.
- Amendment: score a missing arm 3S or arm 5 task as every required check failed for both repeats,
  charging the failed attempts' cost, and report the analysis on tasks where both compared arms
  exist apart, not deciding.

**P5 (high). Q5's cost rule: which tokens count, and the operator order.**
- Plan: "the receiver's mean tokens plus the sender's tokens (CLI input plus output) divided by M
  must be at most 0.5 of arm 2's mean tokens"
- Problem: (a) "plus ... divided by M" reads as R + S/M or (R + S)/M; Q6's text implies the first,
  Q5's admits the second, which passes trivially at M = 10. (b) The receiver's tokens are "cache
  included"; the sender's "CLI input" is not, and the CLI's usage reports uncached input, cache
  creation and cache reads as separate fields, so the readings can differ by orders of magnitude.
  (c) Per task or mean over tasks; whether a failed first attempt counts. (d) The sender's tokens
  (CLI default model, its output tokens included) are added one-for-one to haiku input tokens,
  although they cost several times more per token; Q5's verdict is in tokens only, so this favours
  arm 3S against any cost reading, unstated. Q1's rule counts input tokens only.
- Amendment: define Q5's cost as R3S + S/M with S = the mean over tasks of input + cache creation +
  cache read + output tokens summed over all attempts; state that tokens of different models are
  added as equal units, and report the same rule in dollars beside it (tokens decide).

**P6 (high). The closure and rendering code are not pinned.**
- Plan: "closure by spec §5's defaults;" and "the compiler's default markdown rendering;"
- Problem: EXP-0024 §4 used the default markdown "as it stands at the freeze commit" and §10
  registered the closure and rendering code by hash before any receiver call; the plan imports §4
  for arms 3 and 3L but not §10, and registers only the driver. `research/frozen.json` pins
  `tbs/linker.py` (v1) and `exp_0024_analysis.py`, but no closure or rendering file. ADR-0005 §4
  and §6 run rendering candidates in this cycle. Q1's token condition passed at 0.482 and depends
  directly on the rendering's size, so a change of "default" before the freeze, chosen with P1's
  knowledge, changes the replication's verdict.
- Amendment: register by hash now the closure and the 0.2 markdown rendering code (named as the
  control, not "the default"), add them to `research/frozen.json`, and require them unchanged for
  arms 3, 3L and 3S.

**P7 (medium). M\* is undefined in dollars and when no M works.**
- Plan: "the break-even M*, the smallest M at which the cost condition holds, in tokens and in
  dollars"
- Problem: the cost condition exists only in tokens; its dollar form (0.5 of arm 2's haiku receiver
  dollars?) is not written. "Smallest M": integer or real? If arm 3S's receiver alone exceeds 0.5
  of arm 2, or (Q6) its receiver costs more than arm 5's writer plus receiver, no M\* exists and the
  report form is not stated.
- Amendment: define M\* = ceil(S / (0.5·R2 − R3S)) for integer M ≥ 1, the same with dollars, and
  "none" when the denominator ≤ 0; for Q6, M\* = S$ / (W$ + R5$ − R3S$), "none" when ≤ 0.

**P8 (medium). Q6's cost accounting, tie and dependence on M = 10.**
- Plan: "If matched, the cheaper arm wins on dollars per message"
- Problem: unstated whether failed attempts' dollars count (arm 5 has a length gate arm 3S lacks,
  so it retries more), whether costs are means over all tasks or paired tasks, and what an exact
  tie means. The winner is decided at M = 10, "a stated assumption, not a measurement" (§10), and
  unlike Q5 no result at M = 1 is reported.
- Amendment: count every attempt's dollars, use means over the tasks where both arms have rows,
  call a difference under USD 0.0001 per message "no cost difference", and report Q6's cost result
  at M = 1 beside M = 10.

**P9 (medium). Q6's "matched" is narrow and has no per-task condition.**
- Plan: "Matched success: the pooled success difference is within ±0.05."
- Problem: unlike Q1 and Q5 there is no per-task condition, so the arms can be "matched" while one
  fails badly on some tasks. Inclusive or not is unstated (P2's tolerance). With about 12 tasks ×
  5 to 20 checks × 2 repeats per arm, the sampling error of the difference is of the same order as
  0.05, so matched against not matched can turn on noise, and no interval is reported.
- Amendment: state |3S − 5| ≤ 0.05 with `EPS`, report the per-task differences with Q1's 0.20
  condition, and report a task-level bootstrap interval of the difference, not deciding.

**P10 (medium). Length caps differ between arms 3S and 5, unstated.**
- Plan: "in at most B words. B is arm 3's rendered word count for that task, as for EXP-0024's arm
  4." and "Accepted if it is non-empty and at most 1.2 × B words"
- Problem: arm 5 is capped at arm 3's length (the author's closure), +20%; arm 3S's packet has no
  cap (closure with no depth or budget limit, plus open questions), so Q6 may compare materials of
  different length. Words are not tokens: arm 3's markdown with ids and hashes has more tokens per
  word than prose, so B words of arm 5 are cheaper to read. The 1.2 tolerance also exceeds ADR
  §5's "capped at arm 3's length" (P18).
- Amendment: state this in §10, and report per task arm 3S's and arm 5's words and receiver input
  tokens beside B.

**P11 (medium). "Same model" is not enforced.**
- Plan: "Arm 3S's sender and arm 5's writer use the same model (the CLI default; the model each call
  reports is recorded)."
- Problem: the CLI default is not pinned and can change between sessions or by fallback; the plan
  says what is recorded but not what happens when a sender and writer report different models, so
  the Developer would decide after seeing it. The receivers' model ids (haiku against EXP-0024's
  haiku) are not required to be recorded or compared either.
- Amendment: pass an explicit model id to senders, writers and gold runs; rerun once any call that
  reports another model, and report a task whose pair still differs apart from Q6; record every
  receiver's reported model and compare haiku's with EXP-0024's.

**P12 (medium). The gold check is coupled to Q1s's arm 2.**
- Plan: "A required check is confirmed if the opus or the sonnet gold run passes it."
- Problem: sonnet is now also the second receiver. A sonnet gold run is the same model, prompt and
  input as Q1s's arm 2, so the dropped checks are ones sonnet's arm 2 tends to fail. That raises
  sonnet's arm 2 success against arm 3's, a bias toward arm 2 in Q1s that EXP-0024 (haiku receiver)
  did not have. Unstated.
- Amendment: state the coupling, and report Q1s also on all required checks (and on opus-confirmed
  checks only), not deciding.

**P13 (medium). The gold check runs after the receivers.**
- Plan: "A check both fail is read by the session and recorded `kept` or `dropped` before any
  receiver result is shown." with the order "6. held-out receivers; 7. the gold check;"
- Problem: the kept/dropped reading is a Developer judgment made when receiver results already
  exist; blinding rests on discipline. If the cap stops step 6, no gold exists and no success rule
  can be computed.
- Amendment: run the gold check (arm 2 only, no dependence on receivers) and record every
  kept/dropped verdict before the first held-out receiver call.

**P14 (medium). A cap hit mid-phase is undefined.**
- Plan: "The driver stops starting calls when the recorded total reaches it, and no decision is made
  on the phases that did not finish."
- Problem: "phase" is not mapped to questions. Step 6 holds both receivers, so read literally a stop
  during sonnet runs voids Q1, Q5 and Q6 even when every haiku run finished; the call order inside
  step 6 is not fixed. Calls in flight at the cap can pass USD 15. The 28 elicitor calls and the dev
  senders and writers are not placed in the order.
- Amendment: run all haiku held-out calls before any sonnet call, decide each question when all its
  rows exist, place the elicitors and dev senders/writers in the order, and stop starting calls when
  the total plus the in-flight calls' projected cost reaches USD 15.

**P15 (medium). "As EXP-0024 ... applies unchanged" imports text that contradicts the plan.**
- Plan: "Where this plan says \"as EXP-0024\", the text of EXP-0024's pre-registration
  (`research/experiments/EXP-0024-cross-context-preregistration.md`, sections 1 to 11) applies
  unchanged."
- Problem: unchanged, the cited sections say: §7's table "8 tasks x 5 arms (1, 2, 3, 3L, 4) x 2
  levels of G" (and §7 is cited whole for the gold check); §4 "Arm 5 (pinned references plus the
  package) is not run"; §3 "labels all 8 held-out tasks"; §5's instruction "(arms 2 to 4 only)",
  where 3S and 5 now sit; §8's "(held-out, haiku, G0 unless stated)"; §9's arm-4 digests; §1.3's
  ids and `cross_context_v1/` paths; §1's 2,600 words and 4 to 6 referents. There is no precedence
  rule. The readings that made EXP-0024 computable (P2) are outside sections 1 to 11.
- Amendment: state that the plan overrides EXP-0024 where they conflict, list the substitutions
  (H11 to H22, 12 tasks, `cross_context_v2/`, G0 only, no arm 4, "arms 2 to 4" = arms 2, 3, 3L,
  3S and 5), and import EXP-0024's "analysis assembly" readings by name.

**P16 (medium). Arm 3S's acceptance is all-or-nothing, arm 5's is lenient.**
- Plan: "Accepted if the reply parses as a JSON list of objects, and each object normalises with
  `tbs.canonical.normalize_concept` to a `tbs.concept/0.2` concept."
- Problem: one bad object among 30 rejects the whole reply (then the task is missing, P4), while
  arm 5 accepts "any form of plain text". Duplicate ids or names (which make linker v1 report
  "ambiguous") are not addressed. The strictness differs between the two Q6 arms, unstated.
- Amendment: drop and count objects that fail normalisation, as for unresolved relations, reject
  the reply only if no concept survives, and keep the first of duplicate ids, counting the rest.

**P17 (medium). The "known limit" argument is an untested assumption.**
- Plan: "The artifact format is fixed per task by its work order, so all arms of a task write the
  same format, and within-task arm differences are largely protected."
- Problem: a fixed format (YAML, JSON) does not fix whether a receiver writes `retention_days: 30`
  or `retention: 30 days`; that can follow the material's style (arm 2's documents, arm 3's
  attribute lines, arm 5's prose), so v1's misses may differ by arm, which matters most for Q6.
  EXP-0035 named a second option, reading every v1-failed required check against the text (session
  34's method); the plan does not say why it was not taken.
- Amendment: report per arm the v1-failed required checks whose value appears in a key form, by a
  deterministic search registered now or a blind reading, apart and not deciding.

**P18 (medium). Deviations from ADR-0005 §5 the plan does not state.**
- Plan: "No second scorer. Checker v2 0.2 was rejected by its held-back batch (REV-0002, EXP-0035),
  and no other version has passed a committed batch."
- Problem: stated: no checker v2 scorer; sonnet chosen; task sizes (Review item 3); authors run
  while the plan is written (record). Not stated: (a) forbidden-use as a second scorer "if it passes
  its gate"; (b) linker v2 in arm 3L "if ... frozen and reviewed in time" (not in the table or
  cost); (c) arm 5 "capped at arm 3's length" becomes ≤ 1.2 × B; (d) ADR's Q6 is "total cost,
  sender plus receiver", and the plan amortises the sender over M = 10 in Q6; (e) Q5 "by the same
  rule" adds the sender's output tokens, which Q1's input-only rule does not count.
- Amendment: add a "Deviations from ADR-0005 §5" list naming (a) to (e) with a reason each, and
  state that forbidden-use and linker v2 are not run in EXP-0034.

**P19 (medium). CLI overhead and version can move the token ratio.**
- Plan: "\"Tokens\" are the receiver's CLI input tokens, cache included, as in EXP-0024."
- Problem: CLI input tokens include what the CLI adds to every call, a fixed amount that pulls the
  arm 3/arm 2 ratio toward 1. If the CLI or its prompt changed since EXP-0024, the token condition
  (0.482 last time) moves for reasons outside TBS. The CLI version is not recorded.
- Amendment: record the CLI version per call, and report beside the registered ratio the ratio net
  of arm 1's mean input tokens, not deciding.

**P20 (medium). The sender and writer prompts can be tuned on dev, unequally.**
- Plan: "dev runs and a pipeline review (dev tasks may be read);"
- Problem: the exact sender and writer prompts are not in the plan; the driver is registered only
  before the held-out calls, so both can be revised after the dev outputs are read, with no rule
  that the two arms get equal treatment. Iterating one arm's prompt more favours it in Q6.
- Amendment: hash both prompt strings before the dev runs; any dev-stage change is recorded with its
  reason and the dev observation behind it, and applied to the other arm's prompt where it applies.

**P21 (low). The Q4 elicitor and the surface rules are not named by version.**
- Plan: "Q4 model elicitors: haiku and opus on each message (dev reported apart)"
- Problem: EXP-0024 §7 named `tbs/model_elicitor.py`, guideline v2; the plan imports §8 Q4 but
  names no guideline. Linker v1 is pinned in `research/frozen.json`; the model elicitor, det_v1 and
  det_v2 are not.
- Amendment: name guideline v2 and register the hashes of the elicitor's, det_v1's and det_v2's code
  with the driver.

**P22 (low). Carried share is not reported for arm 5.**
- Plan: "Also reported for arms 3, 3L and 3S: the carried share, meaning the share of required
  values whose patterns match the arm's rendering."
- Problem: Q6 needs arm 5's carried share to separate selection from use; EXP-0024's pass rates on
  carried and not-carried values are dropped.
- Amendment: report the carried share for arms 2, 3, 3L, 3S and 5, and per-arm pass rates on carried
  and not-carried values.

**P23 (low). "Before any receiver call" conflicts with the order.**
- Plan: "The 14 tasks are merged into `research/benchmarks/cross_context_v2/dev.json` and
  `heldout.json`, and their sha256 are recorded before any receiver call."
- Problem: dev receivers run in step 2, before "freezing the held-out file" in step 3, and a
  relaunched author may deliver after the dev runs.
- Amendment: say `dev.json` is frozen before the dev receiver calls and `heldout.json` before the
  first held-out call of any kind (senders and writers included).

**P24 (low). Cost fits the cap; two assumptions are optimistic.**
- Plan: "The projection (`python3 -m research.experiments.adr_0005_cost_projection`, rerun at 07:56Z)
  is USD 7.31 with sonnet."
- Problem: the counts fit: 288 + 24 + 24 + 14 + 14 + 28 = 392 calls, the same as the projection's
  `project()` for 12 held-out and 2 dev tasks and 2 repeats (6 arms, gold on held-out only), at USD
  7.31, about half the cap. But arm 5's writer is priced as EXP-0024's arm-4 writer, which read only
  arm 3's rendering, not the full context; arm 3S's receiver is priced as arm 3's (`V2_ARMS` maps
  "3S" to "3"), although its packet is uncapped; the sender's factor 2 and sonnet's 13.6x (from arm
  2 only) are guesses. A 2x error stays under USD 15; a cap hit is handled as in P14.
- Amendment: reprice the writer at the full context's input and state the headroom; if the recorded
  total after the haiku held-out runs exceeds a stated figure, run Q1s's arms 2 and 3 first.

**P25 (low). No minimum number of held-out tasks.**
- Plan: "A task still without an accepted file is left out, and the record says so; nothing else is
  replaced."
- Problem: with fewer tasks the per-task 0.20 rule is easier to pass and the pooled rate noisier; no
  floor is set.
- Amendment: state a minimum (for example 10 of 12 held-out tasks) below which the verdicts are
  reported as indicative.
