# EXP-0013 (pilot): Does a work order take receivers off the ceiling?

- Date: 2026-11-03, runner session 7 of Cycle 1. This is a **pilot**: 2 dev tasks, a go/no-go
  signal for the design of paired-handoff v3. It tests no hypothesis.
- Why: quiz answers about a handoff sit at the ceiling in every design tried (EXP-0003 to
  EXP-0011). EXP-0012 cannot give a clarification-centred v3 a go: its gold needs both blind
  labellers to say `required`, labeller B marked only 1 of the 8 candidates `required`, and the
  rule needs at least 2 (labeller A was still working when this was written). By the rules
  pre-registered in EXP-0010 and EXP-0011, v3 moves to work-applying receivers. The receiver gets
  the handoff and a short work order and writes the artifact; a deterministic checker scores it.
- Code: `research/benchmarks/work_order.py` (written before any task existed; tests in
  `tests/test_work_order.py`).

## Pre-registration (written 2026-11-03T11:15Z, before any pilot task or receiver output existed)

**Design.** The receiver sees the thread and a work order of at most 60 words that names the
artifact, its format and its scope, lists no fields and states no values (for example "Write the
production rollout config for ledger-sync as one YAML document"). It is told to use current
decisions, include every value the work needs that the handoff gives, write TODO for values the
handoff does not give, and reply with only the artifact (`WORK_PROMPT`). The checker scores the
artifact against value checks, each a list of case-insensitive regexes:
- `required` (passes on a match): `direct`, `changed` (the current value of a decision that
  changed) or `derived` (exact arithmetic over two or more stated facts);
- `forbidden` (passes on no match): `superseded` or `distractor` values.

**Tasks.**
- Two fresh general-purpose subagents (default model) write one task each, blind: each opens
  no repository file other than its own output file. Its only command is the check below, run on
  its own file. Author A writes W01, a service rollout config (YAML). Author B writes W02, a
  cutover runbook (markdown checklist). Domains must differ from EXP-0009 and EXP-0010.
- Thread: Slack style, 2,000 to 2,600 words, 4 or more participants, decision chains with at
  least one revert, near-miss distractors, corrections and chit-chat. The facts are scattered.
  The last message asks the reader to produce the artifact.
- 16 to 24 checks per task: at least 10 required and 6 forbidden; at least 4 `changed` (each with
  a `superseded` forbidden check on the same item), 3 `derived` and 3 `distractor`.
- Every required value must be one that any correct artifact for the work order states. Optional
  details are not checked.
- Each task includes the author's `reference_artifact`.
- Stored as `research/benchmarks/work_order_pilot/tasks.json`. **Dev data:** never use it as
  held-out v3 data.

**Acceptance before any receiver call.**
- `python3 -m research.benchmarks.work_order --tasks <file> --check` exits 0. This covers:
  - every evidence string is in the thread;
  - every pattern compiles;
  - the reference artifact passes every check;
  - every forbidden check matches its own trap evidence;
  - the work order gives no required value away;
  - the pilot mix above.
- An author whose check fails gets one repair round. The session never edits task content.
- The merged file is frozen after a 30 s stability window, and its sha256 is recorded before any
  receiver call. The session reads only checker output before the runs.

**Runs.** Prose only:

```
python3 -m research.benchmarks.work_order --tasks research/benchmarks/work_order_pilot/tasks.json \
    --receiver claude --model haiku --repeats 3 --out research/experiments/EXP-0013/haiku.json
python3 -m research.benchmarks.work_order --tasks research/benchmarks/work_order_pilot/tasks.json \
    --receiver claude --model sonnet --repeats 2 --out research/experiments/EXP-0013/sonnet.json
python3 -m research.benchmarks.work_order --tasks research/benchmarks/work_order_pilot/tasks.json \
    --receiver claude --repeats 2 --out research/experiments/EXP-0013/opus.json
```

**Gold check.**
- A check is **confirmed** if at least one opus or sonnet run passes it.
- It is **suspect** if every opus and sonnet run fails it. The session then reads the thread, the
  check and the failing artifacts and records a verdict:
  - **kept**: the check is right and the models are wrong; it counts as hard;
  - **dropped**: the value cannot be derived, a correct artifact need not state it, or the
    pattern rejects a correct form.
- No check is edited.

**Failure review.** Done after the runs, before the decision, and recorded in
`EXP-0013/review.json` with the artifact excerpt. Every failed scored check in every run gets
one class:
- `wrong_value`: the artifact states another value for that item;
- `omitted`: the artifact does not state the item, or writes TODO;
- `checker_miss`: a required value is stated in a form the patterns reject, or a forbidden
  pattern matched text that is not that item.

**Decision rule (haiku, on confirmed plus kept checks).** Real failures are `wrong_value` plus
`omitted`.
- **Go: v3 uses work orders** if the real failure rate is at least **10%**. v3 then gets fresh
  tasks, and the packet arms use a packet written by a blind sender who sees only the thread.
- **Checker repair** if the raw failure rate is at least 10% but the real rate is below 10%.
  Patterns are repaired in a new file as a new experiment, and no design decision is made.
- **No-go** if the raw failure rate is below 10%.

Reported, not decisive: rates by kind and tag, the shares of omissions and wrong values, opus and
sonnet rates (and their review classes), TODO counts, output tokens.

```
python3 -m research.experiments.exp_0013 [--keep W01:k7 ...] [--drop W02:k3 ...]   # writes EXP-0013/analysis.json
```

Power: about 2 x 20 checks x 3 haiku runs, roughly 120 outcomes. A go means "worth building".

**Registered code** (sha256 prefixes at 11:21Z, while no task file existed):
- `work_order.py` `92fcfa78c0cb...`
- `exp_0013.py` `fe3b859bb9c5...`
- `paired_handoff.py` `95b88185afeb...`, which only adds an optional `system_prompt` parameter
  to the receiver; the default command is unchanged (tested)
- helpers `orchestrator/state/freeze_wo_pilot.py` `1c09798b098f...` and `run_wo_pilot.py`
  `3999b33967a2...`

`exp_0013.py` also reports (not decisive) any derived check whose value the thread states, and
any direct or changed check whose pattern never matches the thread's wording.

## Authoring (real)

- Both authors were launched at about 11:17Z, right after the pre-registration.
  - **Author A (W01):** 1,763 s, 7 tool uses, 101k tokens.
  - **Author B (W02):** 1,851 s, 16 tool uses, 117k tokens.
  - Both report the check passing and no repair round was needed. The session's wait script
    saw both files pass and stay unchanged for 60 s at 11:47Z.
- In their reports, the authors flagged checks that could misfire:
  - bare-number bake times in W01 (k9, k15, k17);
  - a lenient superseded check in W01 (k10);
  - forbidden values that a runbook might mention incidentally in W02: a 01:30 pre-step (k16),
    a staging dry run (k21), and the EU cutover listed as out of scope (k22).
- **Review rule clarified before any receiver output existed (11:47Z).** A forbidden match
  counts as `wrong_value` only when the artifact uses that value for the task's own item. It is
  `checker_miss` when the artifact attributes the value to the other thing, for example "EU
  cutover at 04:00 UTC is out of scope", or when the match is unrelated text. This applies the
  pre-registered definition ("a forbidden pattern matched text that is not that item")
  consistently.
- `orchestrator/state/freeze_wo_pilot.py` merged the two files after a further 30 s stability
  window. It prints metadata and checker output only. **Frozen at 11:48:16Z**, sha256
  `77d5c430944362b639d49befc66c047fc53bf5f3cccb30a38d3e74c9a0fd2640`. Source hashes:
  - W01.json `4acce0609467...`
  - W02.json `53bba1285c2f...`
- Acceptance: `work_order --check` on the merged file exits 0 with no issues. The script-verified
  stats match both self-reports.

| Task | Words | Checks | Required: direct / changed / derived | Forbidden: superseded / distractor | Work order words |
|---|---|---|---|---|---|
| W01-herald-dispatch-prod-rollout (notification fan-out service, YAML) | 2,054 | 23 | 3 / 6 / 4 | 6 / 4 | 21 |
| W02-invoices-db-pg16-cutover (Postgres 12 to 16, markdown checklist) | 2,151 | 23 | 6 / 5 / 3 | 6 / 3 | 23 |

- Pipeline sanity check before any model call: the oracle receiver failed 0 of 46 checks, and the
  null receiver failed exactly the 27 required ones.
- `exp_0013` thread diagnostics: no derived value appears in either thread, and every direct
  and changed value's pattern matches the thread's own wording.
- The session read no task content before the runs.

## Runs (real)

`orchestrator/state/run_wo_pilot.py 77d5c430...` refused to run unless the frozen hash matched.
It ran the three pre-registered commands in parallel, with each log in `EXP-0013/<model>.log`.
Start 11:48:28Z, end 11:51:04Z. All exited 0, with 0 receiver errors.

| Receiver | Runs | Model reported by the CLI | Mean input tokens | Mean output tokens | Mean artifact chars | Mean TODOs | Wall time | Cost USD |
|---|---|---|---|---|---|---|---|---|
| haiku | 6 | `claude-haiku-5-5` | 5,402 | 5,915 | 2,966 | 6.2 | 155.9 s | 0.0204 |
| sonnet | 4 | `claude-sonnet-5-5` | 5,381 | 1,961 | 2,635 | 1.0 | 54.7 s | 0.1253 |
| opus | 4 | `claude-opus-5-5` | 5,377 | 2,193 | 2,492 | 2.0 | 79.3 s | 0.2689 |

## Results (real output of `python3 -m research.experiments.exp_0013`)

- **Gold check.** opus and sonnet pass every check in every run: 0 failures in 92 check outcomes
  each. All 46 checks are confirmed, none is suspect, and none was kept or dropped.
- **haiku: 6 failures in 138 check outcomes, a raw rate of 0.0435.**
  - All 6 are forbidden checks on W02: 4 distractor (4 of 21) and 2 superseded (2 of 36).
  - Required checks: 0 failures in 81. That covers changed (0 of 33), derived (0 of 21) and
    direct (0 of 27).
  - W01: 0 failures in all 3 runs. W02: 2, 1 and 3.
- **Decision by the pre-registered rule: no-go.** 4.35% is below the 10% threshold.
- **Failure review** (`EXP-0013/review.json`, with an excerpt for each): all 6 are
  `checker_miss`; there are 0 `wrong_value` and 0 `omitted`. haiku's real failure rate is 0 of
  138. In every case the artifact names the forbidden value only to set it aside:
  - the replaced host: "`inv-pg16-b1` is out of service", "Do not use inv-pg16-b1";
  - the staging host, inside the staging dry-run step;
  - the EU ticket and EU time, under "Out of scope".
  
  Each of these artifacts uses the current value for the task's own item (inv-pg16-b3,
  CHG-73214, 02:00 UTC).

## Interpretation

1. **Applying a handoff is at the ceiling too, on these tasks.** Each artifact had to find 13 to
   14 values in a 2,000-word thread whose work order lists no fields (but see Limitations: the
   thread's last message names the contents), including:
   - 5 or 6 values that changed, with reverts in both tasks (W01's instance type, W02's
     freeze start);
   - derived values (a sum of three connection pools, a go/no-go time computed from the window).

   haiku stated every required value in every run (81 of 81). In none of its 6 artifacts did it
   use a superseded or distractor value for a task item. opus and sonnet made no errors at all.
2. **The only failures measure checker design, not comprehension.** Two runs added
   "out of scope" or "do not use" lines despite "no history". The value patterns cannot tell a
   use from a disclaimer. The checker side of this design would need either a
   structured-artifact convention or a use-versus-mention rule. Neither matters while the
   receiver side is at the ceiling.
3. **For TBS research: through EXP-0013, no receiver-side benchmark separates handoff forms.**
   Quizzes, clarification menus and work orders all fail to:
   - a capable receiver reading the *whole thread* gets the work right.

   What remains open is the **sender side**. When a handoff is condensed, as real handoffs are,
   do the needed facts survive? `research/benchmarks/blind_sender.py`'s fidelity metric
   measures exactly that with these checks, without any receiver call. These tasks are now dev
   data for it.

## Limitations

- 2 tasks by 2 authors, with 6 haiku runs. The 10% threshold was fixed in advance and is
  arbitrary.
- The review was done by the session, which is not blind. It is auditable: each excerpt is
  recorded, and the decision does not depend on it (raw 4.35% < 10%).
- **The field list moved into the thread.** The author brief said the last message "asks the
  reader to write the artifact ... That makes clear what belongs in it." Both authors made that
  message a content list, read after the runs:
  - W01's lists "the version, start date and time, instance type, region order, per-region min
    and max replicas, canary steps with traffic and bake times, both rollback triggers, and the
    queue", and asks for rules to be computed into literal values;
  - W02's asks for "ordered steps, each with its owner and the concrete values it needs,
    absolute UTC times ..., plus the rollback triggers, the go/no-go and the post-cutover step.
    Final decisions only."

  W01's work order also says "covering what the last message of the thread asks for." The
  result therefore holds for work orders whose scope is spelled out in the thread. Real requests
  often do that, but an implicit scope ("write the config") is untested. EXP-0011 suggests a
  content list acts as a cue.
- The receiver always had the full thread. Lossy handoffs, which are what TBS is about, were
  not tested here.
- Cost: 14 receiver calls, $0.41. Authoring: 2 subagents, 218k tokens.
