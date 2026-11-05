# ADR-0005: Cycle 3 plan: Developer and Reviewer roles, a candidate pool, extended gates, and a cross-context replication

- Status: **proposed** (runner session 38, 2026-11-04), for the owner to review. Nothing in it has
  been built yet.
- Scope: Cycle 3 of the 48-hour run, from 06:51:46Z to 18:51:46Z on 2026-11-04 ("Autonomous
  Research & Self-Improvement", directive v3.0; `orchestrator/cycles.json` "3").
- Follows ADR-0004 (Cycle 2, still proposed) and the Cycle 2 summary in `reports/CYCLE_02.md`.

## Context

**What Cycle 2 established** (`reports/CYCLE_02.md`, "Cycle 2 summary"):
- **The protocol is built and verified deterministically, on draft defaults.** That covers
  references, the resolver, scope, the budgeted closure, inlining, packages, `tbs.packet/0.2` with
  a receiver that replays the closure, and the CLI. Shared cases exist for a port. D1 to D8 and the
  spec's choices are unreviewed.
- **Messages that name context the receiver lacks (EXP-0024, a pilot of 8 held-out tasks).**
  - **Q1 yes.** The closure of the referenced concepts matched the full context (108/110 against
    106/110) at 0.482 of its input tokens. The limit was 0.5, so it passed by 0.018.
  - **Q2: no form effect.** A prose digest of the same content at the same length did as well.
    So the saving is the selection, not the packet form.
  - **The concepts were written by the task authors.** No test has asked a sender to build them.
  - **Q3: no fabrication to reduce.** The receivers flagged what they lacked.
  - **Q4.** Linker v1's recall (0.855) clears the model bar, but its precision misses det_v2's bar.
    In the linker-compiled arm, 28 of 30 omitted values trace to the linker.
- **The instrument is the weakest part.**
  - 21 of 52 failed checks are checker misses.
  - Every forbidden failure any review has classed (read one by one, or matched by a history-cue
    pattern) is a mention, not a use.
  - Two evaluator candidates (checker v2 0.2, forbidden-use 0.1) were built and not adopted.
- **Independent code review found problems in every session that used it**, after the session's
  own tests passed (sessions 29, 31 to 33 and 35 to 37). Blind second readers of classifications
  (sessions 34 and 35) agreed in full.
- **A held-back adversarial batch did better still** (EXP-0032). It was hashed before the
  candidate ran on it, and the frozen rule read 31 of its 94 uses as mentions. The rule's own tests
  and mutants had passed.
- **The Research Orchestrator exists.** The runner (Cycle 1) schedules sessions, gates, commits,
  pushes, checkpoints and alternates handoff modes. What it lacks is a research loop on top:
  roles, a candidate pool, and gates for evaluators.
- **Self-improvement (EXP-0022, EXP-0031).** The runner's alternating handoffs show no flagged
  difference. TBS handoffs grew to 1.75× the same sender's prose. The ledger misses 52.3% of the
  tokens of sessions 25 to 37.

**Constraints:**
- Sessions do not edit `gates/`, `research/benchmarks/data/` or the trusted manifest. Re-pinning is
  a human action.
- **Runner changes are owner decisions.** That covers `orchestrator/runner.py`, `agent.py` and the
  ledger. A change reaches the live runner only at its next restart.
- No uncontrolled recursive Claude processes. Roles inside a session are subagents, bounded by the
  session.
- **Frozen modules are never edited in place:**
  - `tbs/linker.py`;
  - `research/benchmarks/checker_v2.py`, `checker_v2_0_1.py`, `forbidden_use.py`, `work_order.py`
    and `cross_context.py`;
  - EXP-0024's registered briefs, drivers and analysis code;
  - `research/experiments/exp_0022.py`.

  A new version is a new file, with its predecessor kept byte-identical as the control. The
  product modules EXP-0024 used (`tbs/resolver.py`, `tbs/closure.py`, `tbs/packet02.py`) may
  change, but only with a recorded addendum and an unchanged packet fingerprint (§3).
- EXP-0024 is not rescored.
- Sessions cannot run JavaScript.
- No paid API credentials.
- **Cost.** Cycle 2's sessions 25 to 37 used 528,806,313 tokens (complete count) and $271.70.
  EXP-0024's calls cost USD 2.07, against a USD 15 cap.

## Decision

### 1. The yardstick

A Cycle 3 result counts as **verified** only when three things hold:
1. A committed command reproduces it from committed files.
2. Every evaluator it uses was frozen, by recorded sha256, before the data it scores was read.
3. A Reviewer who was not given the Developer's conclusions reproduced it or found no problem. The
   Reviewer's findings are recorded with the result.

Costs are reported as follows:
- receiver-read tokens;
- for model calls, input plus output tokens and dollars;
- for sessions, the complete count from the cost state (`research/experiments/session_usage.py`)
  next to the ledger's, until the ledger is fixed.

### 2. Developer and Reviewer roles (objective 1)

- **Developer:** the session's main thread.
  - It builds a candidate and freezes it by sha256 before it reads any data the candidate will be
    scored on.
  - It writes the record, and reproduces each Reviewer finding before acting on it.
- **Reviewer:** a fresh subagent for each candidate. It gets:
  - the code;
  - the spec or the pre-registration;
  - the frozen hash.

  It does not get the Developer's conclusions or audit numbers. It has two duties:
  1. **Code review.** Find inputs on which the candidate's output is wrong.
  2. **A held-back adversarial batch.**
     - The Reviewer writes the batch, and it is committed with its sha256 before the candidate is
       run on it.
     - The candidate's result on it is recorded as it is.
     - A fix made after reading the batch is a new version. It needs a new batch.
- **Records:** `research/review/`.
  - `BRIEF.md`, a versioned brief template that states what the Reviewer is not given.
  - One `tbs.review/0.1` record per review: the candidate and its hash, the brief's hash, the
    batch's hash and time, each finding with "reproduced" and "fixed", and the Reviewer's tokens
    from its transcript.
  - A deterministic validator (`python3 -m research.review check`), with tests.
- **Independence is partial.** The Developer and the Reviewer are the same model family with
  different prompts and inputs. Records say so, and no promotion rests on a Reviewer's opinion
  alone (directive rule 6).
- **Owner option:** runner-level roles, for example a reviewer session for each candidate. That is
  a runner change.

### 3. Trusted Evaluation Gates: extend, never weaken (objective 2)

**Today's protection is thin.**
- The manifest protects only:
  - the gate code;
  - the elicitation bench and its v1 data;
  - `tests/test_gates.py`.
- Cycle 2's cross-context data, its checker and the frozen candidates are protected only by
  hashes in experiment records, and by a few tests, such as the linker v1 hash in
  `tests/test_linker.py`.

**Session work** (no gate edit):
- **`research/frozen.json`**, a registry. It holds every frozen evaluator, data file and analysis
  module, with its sha256 and the record that froze it:
  - EXP-0024's checker (`research/benchmarks/cross_context.py`), briefs, drivers and analysis code
    (`exp_0024.py`, `exp_0024_runs.py`, `exp_0024_analysis.py`, `exp_0024_report.py`), at the
    hashes its pre-registration and addenda record;
  - `cross_context_v1/dev.json` (`dacb8156…`) and `heldout.json` (`6cbd5e41…`);
  - EXP-0024's labels;
  - linker v1 (`6a908ca1…`);
  - checker v2 0.1 (`3a35d375…`) and 0.2 (`d07b3355…`);
  - forbidden-use 0.1 (`89a2ba1d…`);
  - `exp_0022.py`.
- **Product modules are pinned by behaviour, not by file hash.** EXP-0024 also registered product
  code (`tbs/resolver.py`, `tbs/closure.py`, `tbs/packet02.py`), and sessions 30 to 32 changed it
  with recorded addenda. Freezing those files would stop the protocol's development. Instead,
  `python3 -m research.experiments.exp_0024_packet_fingerprint` must keep printing EXP-0027's four
  lines, so all 20 arm-3 and arm-3L packets stay byte-identical. `tests/test_cycle1_packets.py`
  does the same for the 0.1 path.
- **`tests/test_frozen_registry.py`** checks every listed hash. The `unit_tests` gate runs it, so
  an in-place edit of a frozen file fails a gate.
  - A change that edits the test as well still passes. The Reviewer checks for that, and only the
    owner's re-pin makes the list trusted.
- **A proposed manifest extension**: the exact list of files, for the owner to pin.

**Proposed new gate rules, for the owner:**
1. The registry, as a protected list.
2. **The evaluator rule.** An evaluator candidate may be promoted only with three things:
   - a review record whose held-back batch was committed before the candidate's first run on it;
   - a pre-registration that keeps the trusted evaluator primary;
   - the owner's approval.

**The elicitation gate stays as it is.** What it protects is an owner decision (Cycle 1 item 3).

### 4. Candidate pool and the evolutionary loop (objective 3)

**The pool.** `research/candidates/pool.json`, schema `tbs.pool/0.1`. Each entry holds:
- an id;
- a kind: evaluator, linker, representation or process;
- the file and its sha256;
- its control, the byte-identical predecessor;
- a status;
- its evidence records;
- ideas for the next generation.

**The statuses**, in order:
1. `built`;
2. `frozen`;
3. `reviewed`;
4. `batch_passed`;
5. `preregistered`;
6. `scored`;
7. one of three ends: `promoted`, `rejected` or `retired`.

**The validator.** `python3 -m research.pool check` is deterministic. It checks:
- files and hashes;
- that controls exist and are unchanged;
- that each transition is legal;
- that `promoted` has a review record with a held-back batch, a pre-registration and a reference
  to an owner approval.

Its tests include planted faults. The research champion stays apart, in
`orchestrator/checkpoints/champion.json`, which only the runner's benchmark gate updates.

**One generation of the loop:**
1. Pick a candidate by expected value per cost.
2. The Developer builds and freezes it.
3. The Reviewer reviews it and writes the held-back batch.
4. Score it on frozen data, with its control alongside.
5. Record the result. Its failures seed the next generation, as a new file.
6. A candidate that would change a registered number is never applied to recorded runs. It is
   pre-registered for fresh data.

**The initial pool** (from Cycle 2):

| Candidate | Control | Next step |
|---|---|---|
| Checker v2 0.2 (EXP-0030) | `work_order.check_artifact` v1 | A pre-registered second scorer on §5's fresh data, v1 primary. Its flips are read by two readers against the exact match. |
| Forbidden-use 0.2 (EXP-0032) | forbidden-use 0.1, byte-identical | A new file. Either it passes a new held-back batch first, or it is restricted to config-format artifacts, where 0.1 held 28 of 28. |
| Linker v2 | linker v1 (frozen) | Better recall on defined referents (EXP-0024 Q4: 20 misses), and no links inside a gap's source phrase (8 mislinks). Judged on §5's fresh tasks. |
| Renderings (§6) | the 0.2 markdown rendering | Deterministic size measurement first. |

### 5. Paired NL against TBS benchmark: `cross_context_v2` (objective 4)

**Purpose.**
1. Replicate EXP-0024's Q1 on fresh tasks.
2. Test what Cycle 2 left open: does the saving survive when nobody hand-writes the concepts, and
   does it beat a natural-language request that does the same selection?

**Tasks.**
- 2 dev and 12 held-out tasks, each written by its own blind author. Cycle 2's 8 authors took 1,706
  to 2,051 s each, and 915,624 subagent tokens in all.
- They are frozen and hashed before any receiver call.
- `cross_context.py` v1 is reused unchanged as the primary checker.

**Arms.** From arm 3 on, each arm replaces one hand-made step with an automatic one.
- **Arm 1:** the message only.
- **Arm 2:** the full context, the upper bound.
- **Arm 3:** the closure from the author's workspace, with the author's links. This is EXP-0024's
  arm 3, the replication.
- **Arm 3L:** the author's workspace, with links found by linker v1. If linker v2 is frozen and
  reviewed in time, it runs too.
- **Arm 3S, a sender-built workspace.** A blind model sender builds concepts from the context
  alone, without seeing the message. Then linker v1 and the deterministic closure compile the
  message.
  - The sender's cost is counted.
  - This is TBS's intended use: build the workspace once, then compile many messages.
- **Arm 5, a natural-language selection baseline.** A model gets the full context and the
  message, and writes a digest of what the message needs, capped at arm 3's length. No workspace
  is used.

EXP-0024's arm 4, a prose digest of arm 3's content, is dropped. Q2's form question was null in
Cycle 1 (H-0001) and again in EXP-0024. The number 4 is not reused.

**Arm 3S needs a new sender module** (checked by session 38).
- `research/benchmarks/blind_sender.py` writes a handoff for one work order, under a 300-word
  budget, as 0.1 concept specs. It has no `aliases` field, and linker v1 matches names and
  aliases.
- Arm 3S's sender builds a workspace from the context alone: no message, no work order and no
  budget. Its concepts are 0.2, with aliases.
- Reusable parts: the JSON reply parsing (`parse_packet_reply`), the field checks
  (`validate_concepts`), and `tbs/canonical.normalize_concept`, which upgrades 0.1 concepts.
- `blind_sender.py` itself is not edited. Cycle 1's sender experiments (EXP-0014 to EXP-0019) used
  it.

**Levels and receivers.**
- G0 only. G1 had no fabrication to remove (EXP-0024 Q3c).
- Receivers are haiku and a second model, because EXP-0024 used haiku only.

**Questions.** Decision rules are to be fixed in the pre-registration.
- **Q1 (replication).** EXP-0024's registered rule for arm 3 against arm 2:
  - required passes within 0.05 overall;
  - within 0.20 on the worst task;
  - mean input tokens no more than 0.5 of arm 2's.
- **Q5.** Arm 3S against arm 2, by the same rule, with the sender's cost included and amortised
  over the stated number of messages per context.
- **Q6.** Arm 3S against arm 5: total cost, sender plus receiver, at matched success. This is the
  NL comparison the objective asks for.
- **Q4 (sender side).** The linker against the surface rules and the model elicitors, as in
  EXP-0024.

**Scoring.**
- Checker v1 is primary.
- Checker v2 0.2 and, if it passes its gate, forbidden-use are pre-registered second scorers,
  reported apart.

**Cost cap:** USD 15 in experiment calls, plus authoring.

### 6. Alternative concept representations (objective 5)

**Deterministic first**, on both frozen task sets. The same closure is rendered as:
- the 0.2 markdown (the control);
- compact (EXP-0017);
- canonical JSON;
- inlined, at depths 1 and 2;
- values only, which keeps definitions and drops metadata.

**Measured:** receiver-read characters and estimated tokens, and whether every required value
survives. Inlining's cost on real packets has never been measured. No Cycle 1 packet has an
in-text reference.

**A receiver test** follows only for the smallest rendering that keeps every required value. It is
pre-registered as an extra arm in §5, or as a small add-on. Form has shown no effect at matched
length (H-0001, EXP-0024 Q2), so the measurable gain is size.

### 7. Does TBS improve its own development communication? (objective 6)

**Status.** EXP-0022 and EXP-0031 flagged no difference.
- The comparison is observational. Modes alternate, and each comparison covered 11 sessions
  (sessions 1 to 11, then 25 to 35).
- The token metrics came from a truncating ledger.

**Cycle 3 work:**
- **Rerun the EXP-0031 instrument** on Cycle 3's sessions, unchanged. As in EXP-0031, it reads
  both the ledger and the transcript tokens. The registration, written at the start of
  self_improvement, states which reading decides if they disagree.
- **Report orientation per mode.** That is the time and tokens before a session's first edit.
  Orientation took 13 to 17% of a session in Cycle 2.
- **No claim is made unless the owner enables seeded random assignment** (owner option). A size cap
  on TBS renderings would also remove the length confound: TBS is not capped, while prose is cut at
  12,000 characters.

### 8. Checkpoint and recovery (deliverable)

The runner already checkpoints, tags, pauses and resumes. EXP-0002 smoke-tested it with a stand-in
agent.

**What is already tested.** `tests/test_runner.py` uses a `FakeClock` and a `FakeAgent`. It covers:
- a full 48-hour run;
- resume after an interruption, and long downtime;
- usage limits, crashing sessions and failing gates;
- the token budget and the stop flag.

`tests/test_gitops.py` covers a failed push.

**What is not tested:** the runner process itself killed at a given point and restarted from its
state file. Cycle 3 verifies that without touching the live run:
- **A recovery drill.** It runs in a temporary git repository, with the fake clock and a stand-in
  agent, and makes no model calls.
  - It stops the runner abruptly at four points: during a session, during gating, between commit
    and push (`pending_push`, which the loop retries), and during the cycle checkpoint. A stop is
    an exception raised from a stand-in hook, or a killed subprocess.
  - After each kill it restarts the runner, then checks the state, commits, tags and ledger rows.
- **Runner defects** that the drill finds are recorded for the owner. Fixing them is a runner
  change.
- **The ledger fix.** Cycle 1 item 7 lists two options, A and B. Either can be tried in the drill
  copy, never in the live runner.

### 9. Reproducible results (deliverable)

**A reproduction harness, `python3 -m research.reproduce` (new).** It reruns the deterministic part
of each Cycle 2 record from committed files and compares the output with the committed one:
- EXP-0023 and EXP-0025 to EXP-0032;
- EXP-0024's analysis from the stored rows (`exp_0024_report heldout --drop H01:k7`);
- the call-cost audit.

It prints one line per record: match, differs, or needs local transcripts. It is the base of Cycle
4's final comparison.

**Feasibility, checked by session 38:**
- Each of these records has a committed driver module in `research/experiments/`:
  - `exp_0023.py` and `exp_0025.py`;
  - `exp_0026_det_v2p_parity.py`;
  - `exp_0027_*`, `exp_0028_*` and `exp_0029_*`;
  - `exp_0030_checker_v2.py`;
  - `exp_0031_*`;
  - `exp_0032_forbidden_use.py`;
  - `exp_0024_report.py`.
- EXP-0031's token readings and `exp_0022.py` read the local, uncommitted transcripts. The
  harness reports those as "needs local transcripts".
- The harness is a new module. It imports the drivers and edits none of them.

### 10. Order of work

Write `reports/CYCLE_03.md`'s summary once, check it with a script or a Reviewer, and stop. Cycle
1 spent sessions 14 to 24 bringing its summary up to date.

| Phase (Cycle 3 clock) | Work |
|---|---|
| research_planning (06:51:46Z to 08:03:46Z) | Owner input. The pool and its validator, the review brief and record schema, the frozen registry and its test (§2 to §4). Pre-register `cross_context_v2` (§5), and launch the dev authors. |
| implementation (to 13:27:46Z) | Held-out authors, in the background. Driver additions for arms 3S and 5, as new modules. Linker v2, frozen and reviewed with a held-back batch before any v2 task is read. The reproduction harness, the recovery drill and the rendering measurement. |
| testing_verification (to 15:30:10Z) | Freeze, validity checks, held-out runs, gold check, analysis, failure review with a blind second reader. |
| self_improvement (to 17:10:58Z) | Rerun the EXP-0031 instrument on Cycle 3. Advance the pool by one generation, for example forbidden-use 0.2 with a new held-back batch. |
| git_checkpoint (to 17:39:46Z), report_next_cycle (to 18:51:46Z) | `reports/CYCLE_03.md` and the Cycle 4 plan. |

**If time runs short, priorities in order:**
1. §2 to §4: cheap and deterministic, and every later step uses them.
2. §5: the main evidence.
3. §9.
4. §8.
5. §6.
6. Linker v2.

## Not in Cycle 3

- Editing frozen modules in place, or rescoring EXP-0024.
- Changes to `gates/`, `research/benchmarks/data/` or the manifest, or runner changes, without the
  owner.
- A model API in the extension, paid credentials, or nested runners.
- Promotion on favourable model judgments alone.

## Owner decisions this plan needs

1. **The plans.** Approve or adjust ADR-0005, and ADR-0004, which is still proposed.
2. **The gates.**
   - Pin the frozen registry (§3), with `cross_context_v1` and EXP-0024's labels.
   - Adopt or reject the evaluator rule.
3. **Handoff measurement.**
   - Fix the ledger (Cycle 1 item 7). It misses 52.3% of the tokens of sessions 25 to 37.
   - Seeded random handoff modes.
   - A TBS size cap equal to the prose cap.
4. **JavaScript.** Allow a local engine for the parity test, or run the extension checklist.
5. **Roles.** Whether to add runner-level Developer and Reviewer roles (§2).
6. **The spec.** Settle D1 to D8 and the spec's choices, or confirm the draft defaults.
7. **From the Review (session 39), all runner changes:**
   - a guard that labels a handoff not rewritten since the previous session as stale (item 1);
   - whether sessions get `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0`, so background work is not
     stopped 10 minutes after the last turn (item 6);
   - running §8's subprocess kill drill outside any session (item 4).

## Risks

- **Reviewer independence is partial.** The Developer and the Reviewer share a model family. A
  held-back batch catches what the Reviewer thought of, not everything.
- **Authoring cost and time.** At Cycle 2's pace, 12 held-out authors take about 30 to 35 minutes
  each, run in parallel. Cycle 2's 8 authors reported 915,624 tokens in all, so 12 would report
  about 1.4M.
- **Arm 3S has many design choices**: the sender prompt, the concept granularity and the model. The
  pre-registration fixes them before any dev run.
- **The plan may not fit in 12 hours.** The priority order above says what to drop.
- **The ledger.** The runner's ceiling check reads a ledger that under-counts. With the complete
  count at 14.1% of the soft ceiling through session 37, this is not yet binding.

## Consequences

- If adopted, Cycle 3 starts with the pool, the review protocol and the registry. Every candidate
  then carries its control, its frozen hash and a review record.
- The main evidence of the cycle is §5's fresh-task replication, with the sender-built and
  natural-language selection arms. Its result decides what Cycle 4's final comparison measures.

## Appendix: the registry's first list (session 38, at the Cycle 2 checkpoint)

These are the 17 files that §3's registry would start from. Session 38 computed each file's sha256
on the working tree at `2a19ff7` and searched the committed records for it.
- **Every file's current hash is one that a committed record states**, so no frozen file has
  changed since its last recorded freeze.
- 15 records state the full hash. For `work_order.py` and `exp_0022.py`, the records give only a
  prefix: 12 hex digits for `work_order.py` and 8 for `exp_0022.py`.
- **How it was checked.** The check was a scratch script, `orchestrator/state/s38_frozen_check.py`,
  which is git-ignored. Anyone can recompute the hashes with `shasum -a 256`. The committed check is
  §3's `tests/test_frozen_registry.py`.

| File | sha256 | Record that states it |
|---|---|---|
| `tbs/linker.py` | `6a908ca13fc337e4448c5e0b51a0739fad0f68fd6038994aef4fd9e66e4e7f2d` | EXP-0024, `tests/test_linker.py` |
| `docs/protocol/conformance/linker-0.2.json` | `4e0c95c0f0e8fc3ed8185ee17e814deb558dbdf7065a7194cb0b76c82c1a1b74` | EXP-0024 |
| `research/benchmarks/cross_context.py` | `4c84949ca15db7b1e7535ea85fe88c36888cb41209cddac2d6a59e55869fa8c5` | EXP-0024 (after repairs a and b) |
| `research/benchmarks/work_order.py` | `7f16f70556bc3478358e2a5221fe8591f5d0e21a46e2706f3300913824d1615b` | EXP-0015 to EXP-0018, EXP-0024 (prefix) |
| `research/benchmarks/checker_v2.py` (0.2) | `d07b335560b21d88a814afb74b3b7777f65af6714574199b6e6a2cea7c9b2b28` | EXP-0030 |
| `research/benchmarks/checker_v2_0_1.py` | `3a35d375159093d8a91e6aa5caa5877b6d630afd3f5a5c76aaec2fbc0b315ec0` | EXP-0030, `tests/test_checker_v2.py` |
| `research/benchmarks/forbidden_use.py` (0.1) | `89a2ba1d0cd9e06817459094eeabf61c7f0733d1f25d266c20f2f5ceeb2910a9` | EXP-0032 |
| `research/benchmarks/cross_context_v1/dev.json` | `dacb8156c9fd9bb66054722c395f2c87c9bc22823a745bf48c8af77ddda3d5f3` | EXP-0024 |
| `research/benchmarks/cross_context_v1/heldout.json` | `6cbd5e41e99ccb981f8e2a3f77a77850cada913f9f2c98fab2f5ec523f6cd335` | EXP-0024 |
| `research/experiments/EXP-0024/labels.json` | `79be7614c2535b10b5328fb8d97bee680a8039b38a470bd165a408d5765ee0b1` | EXP-0024 |
| `research/experiments/EXP-0024/author_brief_template.md` | `f4a4bdcebddec4490b7ee196e4cfa4ad4988185d9a94231266ae5c7e7d16b701` | EXP-0024 |
| `research/experiments/EXP-0024/labeller_brief.md` | `40d768588cd65659cd6565e6514e3f5d9f0668b67efb58ddfb1654beeaa444c9` | EXP-0024 |
| `research/experiments/exp_0024.py` | `a4af4444a5677a58a485125c67e2c1ce51510734375ac2306a9a90530ac78057` | EXP-0024 |
| `research/experiments/exp_0024_runs.py` | `428f99816e8327545789a50cc652b8ce98e927914e904658e7a82d6f311083e4` | EXP-0024 |
| `research/experiments/exp_0024_analysis.py` | `34aebedcbb0c6b75262bffdd67cced692027f5ec389b8f655c6458b92bc2baa3` | EXP-0024 |
| `research/experiments/exp_0024_report.py` | `9f0b0a71c325c2b1989f6cd4d1a5bb029869505cbe1a9c1aefab4aeddb4fb866` | EXP-0024 |
| `research/experiments/exp_0022.py` | `63795a0fbd1a4d74646125fda1767fe28080a546e71b469db2476f35b9af5c63` | EXP-0031 (prefix) |

**Not yet in the list:**
- the 8 per-task held-out briefs and the 2 dev briefs;
- EXP-0024's stored run files;
- the shared conformance files other than the linker's.

The registry would add them, each at the hash its record states.

## Review (runner session 39, 2026-11-04)

Session 39 checked this plan against the code and the records from 05:15Z, at `f20c79d`, with no
model calls. **The scope and the order of work are unchanged.** Five points below change how a step
is done (items 2 to 6). One, item 1 under §7, adds a validity check. The status line stays
"proposed".

**This ADR was committed without a fact-check.** Session 38's fact-checker was stopped before it
reported (item 6). This Review and the fact-check of the Context (below) are the first checks.
A fresh subagent then fact-checked this Review. Its findings are applied below, each one
reproduced first; they are listed in session 39's section of `reports/CYCLE_02.md`.

**Checked against the code and the records** (confirmed unless a point says otherwise):
- **§3, the registry list.** All 17 files in the appendix still have the appendix's hash. The check
  used `python3 orchestrator/state/hashes.py <files>`, a git-ignored helper; `shasum -a 256` gives
  the same hashes. Most of the "not yet in the list" files also have a recorded hash, and it matches:
  - the 10 per-task briefs, against EXP-0024's registrations (D01 and D02 at 20:05:44Z, H01 to
    H08 at 20:43:26Z);
  - 6 of the 8 stored run files, against the 8-digit prefixes in EXP-0024's "Files written":
    `heldout`, `gold`, `digests_heldout`, `elicit_dev`, `elicit_heldout` and `spend`;
  - `analysis_heldout.json`, `analysis_dev.json`, `review.json`, `review_blind.json` and
    `review_forbidden_g1.json` (`a244aa96…`, EXP-0024 line 1593);
  - `tests/test_cross_context.py`, against the post-repair hash (`92b2abd48790…`).

  **No record states a hash for `runs/dev.json` (`741b727d…`) or `runs/digests_dev.json`
  (`579771cb…`).** The registry can only add those two at today's hash, and should say so.

  **Add EXP-0032's held-back batch.** `EXP-0032/adversarial_pass2_inputs.json` (`0c9bb864…`) matches
  its record (EXP-0032 line 194). §2 makes such batches committed, hashed evidence, so the registry
  should list it with the evaluators.

  **The other shared conformance files.** Only `packets-0.2.json` has a recorded hash (EXP-0029
  line 320, `5eead81f…`, matching). `digests-0.2.json`, `references-0.2.json` and
  `resolver-0.2.json` have none. They are product cases that change with the spec, so, like the
  product modules, they are better pinned by their tests than by hash.
- **§3, the gate.** The `unit_tests` gate runs the whole suite (`gates/gates.py` line 117), so a
  new `tests/test_frozen_registry.py` runs without a gate edit. The suite took 65.9 s of the gate's
  900 s in session 38.
- **§4, the champion.** `orchestrator/checkpoints/champion.json` is written only by the runner's
  `_maybe_promote`.
- **§5 and Risks, the author figures.** The held-out authors took 1,706 to 2,051 s each and used
  915,624 tokens (EXP-0024's author table). §5 plans 14 authors (2 dev and 12 held-out), so about
  1.6M at that rate. It may be more: EXP-0024's 2 dev authors reported 154,589 and 113,896 each
  (EXP-0024 line 424). The Risks section's 1.4M counts the 12 held-out authors only.
- **§5, arm 3S's sender; §8, the runner tests; §10, the phase table.**
  - `blind_sender.py` is as described: a 300-word budget (`BUDGET_WORDS`), a prompt with the thread
    and the work order, and no `aliases` field.
  - `tests/test_runner.py` has a test for each case §8 lists, and
    `tests/test_gitops.py::test_push_failure_is_reported_not_assumed` covers a failed push.
  - The phase ends in §10 follow from the runner's phase fractions (0.10, 0.55, 0.72, 0.86 and
    0.90 of 12 h, `orchestrator/runner.py` lines 36 to 42), counted from 06:51:46Z.
- **§6, the renderings.** Three of the five exist for 0.2 packets:
  - the markdown control, and inlining at any depth: `tbs/packet02.render_markdown(doc, packages,
    inline_depth)`;
  - canonical JSON: `tbs/canonical.canonical_json`.

  The compact rendering exists only for 0.1 packets (`ConceptPacket.render_compact` in
  `tbs/composer.py`, adopted in EXP-0017), and there is no values-only rendering. Those two are new
  code, so each enters the pool as a candidate with the markdown rendering as its control (§4).
- **§9, reproduction.** The drivers of nine records ran today from committed files. Each output
  matches the latest figures a record states for it:
  - Four are byte-identical to their committed output:
    - EXP-0024's analysis (`exp_0024_report heldout --drop H01:k7`, `5972c230…`);
    - EXP-0026 (`--random 5000 --seed 26 --mutations`, `c665ae23…`);
    - EXP-0030 (`7544ce9d…`);
    - EXP-0032 (`--part all`, `8e83075b…`).
  - EXP-0025 prints the same 9-field block its record quotes.
  - EXP-0023 prints the 13 lines its record quotes. Only the generator's wall-clock time differs:
    0.342 s today against 0.337 s recorded.
  - `exp_0027_packet_conformance` prints 17 cases, 54 rejects, 2 accepts and no mismatches. That
    is the latest statement of those counts, a prose bullet in EXP-0029 (line 312).
  - **EXP-0028 and EXP-0029's drivers:**
    - `exp_0029_mutations` prints the 18 lines EXP-0029 quotes (lines 141 to 158), and
      `exp_0029_sweep` its 4 lines (194 to 197).
    - `exp_0028_mutations` gives every figure in EXP-0029's account of its final rerun (lines 91 to
      108): 32 of 54 rejects accepted by a digest-only receiver, 22 and 2 mismatches, 11 failures
      and 21 errors, 43 failures, and all 20 EXP-0024 packets load.
    - `exp_0028_defect_rate` prints EXP-0028's three lines (281 to 283). The record shortens the
      middle one with "...", and today's line has the same first and last fields.
    - `exp_0028_cases` and `exp_0029_cases` add nothing (`"added": []`), and the tree was unchanged
      afterwards. Both rewrite the tracked `packets-0.2.json` when they run (byte-identical
      today), so a harness should run them in a temporary copy.

  **EXP-0027's and EXP-0028's own earlier blocks no longer match.** They show 12 to 15 cases, while
  today's output has 17. Later sessions changed the code and recorded the new figures (EXP-0028,
  then EXP-0029). From EXP-0028 itself, only the defect-rate lines still match. EXP-0031 was not
  rerun: it reads local transcripts.

**Changed or added:**
1. **§7: a stale TBS handoff reached session 39.**
   - **How it happened.** The runner hands an odd-numbered session `handoff.json` whatever its age.
     `handoff_mode` picks the form by parity (`orchestrator/runner.py` line 331, called before the
     counter is incremented), and `build_prompt` reads the file (lines 343 to 346).
     - Session 38 (nl, 04:47:01Z to 05:13:23Z) wrote only `handoff.md`, at 05:00:16Z.
     - `handoff.json` was last written at 04:43:59Z, by session 37.
     - These are the files' modification times, read before session 39 rewrote both. Session 37's
       compose command and session 38's Write carry the same times in their transcripts.
     - So session 39 received session 37's packet, which asked for this ADR. The ADR was already
       committed at `f20c79d`.
   - **The instrument agrees.**
     - Session 38's transcript holds no compose call, and EXP-0022's heuristic saw no rebuild.
     - `python3 -m research.experiments.exp_0031_stale_check --cycle 2 --sessions 36-38` reports
       fresh the packet session 37 received from session 36. The tool cannot judge session 39
       until session 39's record exists. Applied by hand, its functions show that session 39's
       delivered title is one of session 37's two compose intents.
     - So session 39 is the first stale receiver in Cycle 2. EXP-0031's window, sessions 25 to 35,
       had all 6 packets fresh, and session 37's was fresh too.
   - **Session 39 caught it at its first command**, when `git log` showed the plan committed, and
     then read `handoff.md`. A session that trusted the packet would have rewritten the plan.
     Session 39 read both forms, so it is not a TBS observation.
   - **For §7's rerun:** run the stale check on every tbs-received session, and report stale
     receivers apart from the TBS group.
   - **Session rule (no runner change):** write both forms in every session, and before finishing,
     check that both files are newer than the previous session's `ended_at`
     (`orchestrator/state/sessions/session_<N-1>.json`).
     - `python3 -m research.experiments.handoff_fresh` (new, 8 tests) makes that check. It also
       checks that the packet loads as the runner loads it and that the prose fits the
       12,000-character cut.
     - It exits 1 on a stale or broken form. Run during session 38, it would have failed
       `handoff.json`, last written at 04:43:59Z, before session 37 ended at 04:45:52Z.
   - **Owner option (a runner change):** label a handoff that has not changed since the previous
     session started as stale in the prompt, or deliver the other form.
2. **§4: the status order blocks checker v2 0.2's next step.**
   - In the listed order, `preregistered` comes after `batch_passed`, and §4's table makes checker
     v2 0.2 a pre-registered second scorer in §5. But 0.2 has had neither a held-back batch nor a
     code review of its own. EXP-0030's code review was of 0.1. 0.2 has the fixes' regression tests
     and a blind reading of its 55 flips.
   - **Proposed fix, in two parts:**
     1. Before §5 is registered, a Reviewer code-reviews 0.2 (§2's first duty), which makes it
        `reviewed`.
     2. The validator lets a second scorer go from `reviewed` to `preregistered`, because a
        second scorer is reported apart and decides nothing. It requires `batch_passed` only for
        `promoted`. That matches §3's evaluator rule, which asks for the batch at promotion.

     The alternative is a held-back batch as well, before §5 is registered.
   - **Forbidden-use 0.1's own entry** would be `rejected`, on its batch (31 of 94 read as
     mentions). A version restricted to config formats would be a new candidate.
3. **§5: keep EXP-0024's task sizes; a second receiver fits the cap.**
   - **Task sizes.** Q1 passed on tokens by 0.018 (0.482 against 0.5), and that ratio depends on
     how big the tasks are. The v2 author brief should keep v1's size rules: EXP-0024's tasks had
     1,849 to 2,074 context words and 5 defined referents with 1 or 2 gaps. Otherwise a token
     "failure" may reflect a change to the brief rather than a failed replication.
   - **Cost.** `python3 -m research.experiments.adr_0005_cost_projection` (new, 4 tests) prices
     the plan at EXP-0024's recorded per-call costs. It assumes:
     - 12 held-out and 2 dev tasks, G0, and 2 repeats per arm and receiver;
     - gold as in EXP-0024;
     - arm 3S's sender at twice the cost of a digest writer;
     - **a second receiver that costs, on every arm, haiku's cost times its arm-2 ratio**: 13.6×
       for sonnet and 29.5× for opus. Only arm 2 has recorded sonnet and opus costs (`gold.json`),
       and this is the table's largest line.

     The optional linker-v2 arm is not priced. The results:

     | Second receiver | Its receiver calls | Total | Cap |
     |---|---|---|---|
     | sonnet | USD 2.99 | USD 7.31 | USD 15 |
     | opus (CLI default) | USD 6.48 | USD 11.09 | USD 15 |

     Haiku receivers cost USD 0.22, the gold runs USD 1.46, writers and senders USD 1.66, the
     elicitors USD 0.38, and dev USD 0.61 (sonnet) or USD 0.90 (opus). This is a planning figure
     from the stated assumptions, not a measurement. The pre-registration should fix the second
     model and rerun the projection.
   - **Authors.** Authors are subagents, so they end with the session that launched them.
     EXP-0024's 8 authors ran in one session, taking 28 to 34 minutes each. All of them reported
     between 21:21Z and 21:28Z, and 3 fixed their file after a failed check. Twelve at once has not
     been tried. They should be launched early enough in a session to leave time for checks and
     repairs.
4. **§8: the drill can run in-process; a real kill is for the owner.**
   - **In-process.** These pieces already exist:
     - `Runner(repo, config, clock, session_fn, gates_fn, log)` takes a stand-in agent and
       stand-in gates;
     - `tests/helpers.make_repo_with_remote` builds a temporary repository with a bare remote;
     - a runner's `git` attribute (`Runner.git`), which a drill can wrap to stop between commit
       and push.

     A raised exception still runs `run()`'s `finally: self._save()`, so it models a crash that
     saves its state, not a kill. To model a kill, the hook copies the state file before raising,
     and the drill puts that copy back before restarting. This works because `_save` writes
     atomically.
   - **A real subprocess kill needs `python3 -m orchestrator run`.** The runner refuses to start
     when `TBS_RUNNER_CHILD` is set (`orchestrator/runner.py` line 221), and every session sets it.
     Clearing it would route around the nested-runner guard. The CLI also has no fake clock. So a
     subprocess drill is the owner's to run: a stub `agent_command` and a short `cycle_hours` in a
     temporary repository's `orchestrator/config.json`, run outside any session.
   - **Signals.** The runner catches SIGINT and SIGTERM and stops after the current step, saving
     its state (`orchestrator/runner.py` lines 241 to 249 and 269 to 274). So a plain `kill`
     models a clean stop, and a kill drill needs SIGKILL.
   - **The lock.** `RunLock` takes over the lock of a dead process (`orchestrator/state.py`), so a
     killed runner should not block its own restart. The drill should still test that.
5. **§9: five records keep their output only as text.**
   - EXP-0023, EXP-0025, EXP-0027, EXP-0028 and EXP-0029 have no output file. Their records give
     what the command printed, in fenced blocks or in prose.
   - Some commands are reported more than once, at different points as the code changed:
     - EXP-0028 quotes `exp_0027_packet_conformance` in fenced blocks (lines 111 to 125 and 257);
     - EXP-0029 states its counts in prose (lines 81 to 83, 121 to 126 and 312 to 313).
   - **So the harness needs a committed expected output for each record.** That is the latest
     stated output, captured once into a file and checked against the record's text by the
     Reviewer. EXP-0027's own blocks (12 and 13 cases) and EXP-0028's (13 to 15) are not today's
     expected output; EXP-0029's line 312 is.
   - **Timings must be masked.** EXP-0023's first line holds a wall-clock time, and so may other
     records' output.
   - **A quote may be shortened.** EXP-0028's line 282 elides a dict with "...". So the expected
     output has to be captured from a run, and checked against the quote by hand.
6. **§2: a Reviewer dies 10 minutes after the Developer stops.**
   - In `claude -p`, background work is stopped 10 minutes after the main thread's last turn.
     Session 38's runner record reads: "Background tasks still running 10m after the last turn
     (subagent "Fact-check Cycle 2 summary and ADR-0005"); stopping them."
   - Session 38 ended its turn to wait for that fact-checker. The fact-checker was stopped without
     reporting, the session ended, and its TBS handoff was never composed. That is the cause of
     item 1.
   - **Rule for §2.** The Developer keeps working while a Reviewer runs. If it must wait, it ends
     its turn only with a background timer shorter than 10 minutes, whose notification starts a new
     turn. A review record without the Reviewer's report is recorded as "not reported", never as
     reviewed.
   - **Owner option:** the CLI names `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0`, which waits
     indefinitely. Setting it for sessions would be a runner change.
   - **"Committed before the run" needs two sessions.** Sessions do not commit; the runner commits
     when a session ends. EXP-0032's batch was hashed before its run, but committed together with
     its results (`2a19ff7`). So §2 needs one of two rules:
     - the Reviewer's batch is written in one session, and the candidate is run on it in a later
       one;
     - or the record states the batch's hash and time before the run, as EXP-0032 did, and that
       is the rule.

**Corrected in the Context, Owner decisions and Risks.** A fresh fact-check subagent checked the
Context against the records. Session 39 reproduced each finding before changing the text:
1. **Forbidden failures.** "Any review has read" became "any review has classed (read one by one,
   or matched by a history-cue pattern)". At G1, 73 of EXP-0024's 97 were classed by the cue
   pattern and only 24 were read (`EXP-0024/review_forbidden_g1.json`).
2. **Independent review.** "Independent review found problems in every session" became "independent
   code review". The blind second readers of sessions 34 and 35 agreed in full.
3. **The token figures** (528,806,313 tokens, $271.70, 52.3%, 14.1%) cover sessions 25 to 37 only,
   not all of Cycle 2. The text now says so. The fact-checker's recount through session 38 is
   560,539,542 tokens (complete), against a ledger of 267,987,861 (52.2% missing), and $285.35.

**Not checked:**
- whether 12 concurrent author subagents hit a rate limit;
- the time each research_planning item takes.
