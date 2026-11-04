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
  - Every forbidden failure any review has read is a mention, not a use.
  - Two evaluator candidates (checker v2 0.2, forbidden-use 0.1) were built and not adopted.
- **Independent review found problems in every session that used it**, after the session's own
  tests passed (sessions 29, 31 to 33 and 35 to 37).
- **A held-back adversarial batch did better still** (EXP-0032). It was hashed before the
  candidate ran on it, and the frozen rule read 31 of its 94 uses as mentions. The rule's own tests
  and mutants had passed.
- **The Research Orchestrator exists.** The runner (Cycle 1) schedules sessions, gates, commits,
  pushes, checkpoints and alternates handoff modes. What it lacks is a research loop on top:
  roles, a candidate pool, and gates for evaluators.
- **Self-improvement (EXP-0022, EXP-0031).** The runner's alternating handoffs show no flagged
  difference. TBS handoffs grew to 1.75× the same sender's prose. The ledger misses 52.3% of Cycle
  2's tokens.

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
- **Cost.** Cycle 2's sessions used 528,806,313 tokens (complete count) and $271.70. EXP-0024's
  calls cost USD 2.07, against a USD 15 cap.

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
   - Fix the ledger (Cycle 1 item 7). It misses 52.3% of Cycle 2's tokens.
   - Seeded random handoff modes.
   - A TBS size cap equal to the prose cap.
4. **JavaScript.** Allow a local engine for the parity test, or run the extension checklist.
5. **Roles.** Whether to add runner-level Developer and Reviewer roles (§2).
6. **The spec.** Settle D1 to D8 and the spec's choices, or confirm the draft defaults.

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
  count at 14.1% of the soft ceiling, this is not yet binding.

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
