# EXP-0034 (pre-registration): `cross_context_v2`, a fresh replication of EXP-0024 with a sender-built arm

- Date: 2026-11-04, runner session 42, Cycle 3 research_planning. Plan: ADR-0005 §5, which is
  still **proposed**. This record follows it.
- **Status (end of session 42), in order:**
  - **07:54:09Z.** The authoring materials were frozen, before any author was launched.
  - **07:55:41Z.** All 14 authors had been launched.
  - **07:58:29Z.** The analysis plan was hashed, while no task file existed.
  - **08:03:15Z.** The prompt strings of arms 3S and 5 were hashed, while no task file existed.
  - **08:09Z to 08:13Z.** Amendments 1 to 3. Amendment 2 answers the plan Reviewer's 25
    findings, and was written before any held-out task text was read.
  - **08:15:36Z.** The analysis code (Q1, Q1s, Q5, Q6, M*) was registered.
  - **08:20Z.** The sender-reply parser and driver part 1 were written and hashed.
  - **08:08Z to 08:25:06Z.** **All 14 tasks were accepted and frozen**, each as its author
    reported.
  - **08:25:06Z.** The tasks were merged into `dev.json` and `heldout.json`, which are hashed
    below.
  - **Not yet done:** driver part 2 (the runs), every model call, and every result. No receiver,
    sender or writer has been called. No held-out task text has been read by the Developer, so
    amendments are still open under P1.
- **Session 43 (from 08:43Z):**
  - **08:55:15Z.** Driver part 2 was registered (`a893743a…`), before any EXP-0034 model call.
  - **About 08:56Z.** A fresh Reviewer started a code review of part 2 (launched between the
    08:55:15Z hash and the dev run).
  - **08:56:32Z to 08:58:31Z.** The dev run: 28 calls, USD 0.765296. The pipeline review that
    followed found no pipeline bug.
  - **About 09:00Z.** The held-out validity checks (counts only): all 12 tasks pass.
  - **09:16:51Z, 09:30:37Z and 09:41:02Z.** Driver versions 2, 3 and 4, after three code reviews.
    The reviews made 18 findings: 17 were fixed (D4 and E6 partly) and E7 was kept as a recorded
    rule. The current driver is version 4, `ad6bba76…`.
  - **09:21Z.** The labeller's brief and view were prepared and hashed; no labeller has been
    launched.
  - **09:44:04Z to 09:46:54Z.** The held-out senders and writers (order step 6): all 12 of each
    accepted, USD 3.923249 spent in all. Counts only.
  - **Still not done:** the gold check and its verdicts, the held-out receivers, the elicitors,
    the labeller and the analysis. No held-out task text, reply or artifact has been read by the
    Developer, so amendments are still open under P1.
- **One deviation from EXP-0024's order, stated now.** EXP-0024 wrote its whole registration
  before any task existed. Here the authors run while the analysis plan is written, because
  authors are subagents that die with the session that launched them (ADR-0005 Review, item 3).
  - The Developer reads no task file before the analysis plan is hashed. Until the freeze, it
    reads held-out tasks only through the checker's output and counts, as in EXP-0024.
  - Authors see none of the analysis plan. Their brief is v1's, changed in 4 lines (below).

## Frozen before any author was launched (07:54:09Z)

Hashes from `python3 -m research.experiments.exp_0034_briefs` and `orchestrator/state/hashes.py`,
on the working tree at 07:54:09Z:

| File | sha256 |
|---|---|
| `research/benchmarks/cross_context_v2.py` (the task check) | `273dfbe64bb071f74dcf9a6310090cd42c6449d78eedfb2ad9f2f66156f3c886` |
| `research/benchmarks/cross_context.py` (v1's checker, called by the v2 check) | `4c84949ca15db7b1e7535ea85fe88c36888cb41209cddac2d6a59e55869fa8c5` |
| `research/experiments/EXP-0034/author_brief_template.md` | `ad23cb3dca7c454a6a0496fcb2405943577f8a464c62930d70c48c26f932bf79` |
| `research/experiments/exp_0034_briefs.py` (the plan, `PLAN`) | `043d17a02b0657b99cf65e437a4e94acbde736d41bc00166b7954406905c6ee4` |
| `research/experiments/EXP-0034/author_brief_D11.md` | `8f8b054fd7927307cf8add8d6716f5d05bf0fd90963e77cf0065e81b212cbdc7` |
| `author_brief_D12.md` | `4cb179440167b5c69a522dc37c15fcdd025b8ef7dd1e88a1ddda12a6556bc19d` |
| `author_brief_H11.md` | `c274e788037f12b9582fb20e34ba456c9ad87c8f4823fd217a07ffc82b18a20c` |
| `author_brief_H12.md` | `e5fdbef427276f2c9bfed69a2017069728dae46e48526efbf379a8a35067ce16` |
| `author_brief_H13.md` | `fc67a554579f852574b18c52d32ad08ba29567c6c9922e7b5b2582a89d4308c4` |
| `author_brief_H14.md` | `8f9d3c809d4fc0baa56cb223b71c06c316589a58f161d86fce0883dafc1126af` |
| `author_brief_H15.md` | `3147505e811ca0a71b8715596371c9d010bee69d33acba6903074089fb4447f3` |
| `author_brief_H16.md` | `540f08921febee3a6f6b0ed20cfcc7d04672b38e3b70ae6ec683fde19f239629` |
| `author_brief_H17.md` | `8da1982035120a6ee49af200dbdf9ec691d1fc729c364f19e9431fce50841fc6` |
| `author_brief_H18.md` | `c22bb1c317d76b996e5f1fb24937f6dfb3e8e8fd65f68c420f01bdbc64d8d8fe` |
| `author_brief_H19.md` | `3204b0890b223c8cb90e54c6c2c227182801ecb4b964db5d1ed015005dcac4b6` |
| `author_brief_H20.md` | `7f6c7e7003e49bcf8c4568f7826b986a8df913c944739d18afae41aebbde00b5` |
| `author_brief_H21.md` | `d6114f2a0b9615cf158f9734ae0b46b52f0ae342f359e8983dc05f98d0ffe708` |
| `author_brief_H22.md` | `69d1d101e088be729085f3dd62d3944b1befab4c6ae0f115ef087e4c173d42a4` |

- **The template** is EXP-0024's (`research/experiments/EXP-0024/author_brief_template.md`),
  changed in exactly 4 lines, as `git diff --no-index -U0` shows:
  1. the check command (`research.benchmarks.cross_context_v2`);
  2. 1,800 to 2,100 context words (v1: 2,600);
  3. the message refers to exactly 5 items (v1: 4 to 6);
  4. exactly 5 defined referents (v1: 4 to 6).

  The new limits keep EXP-0024's realised sizes (1,849 to 2,074 context words, 5 defined
  referents) because Q1's token rule depends on task size (ADR-0005 Review, item 3).
  `cross_context_v2.py` enforces them on top of v1's frozen validator.
- **The plan** is session 41's draft with one change made in this session's review. H16's
  domain was "food-safety temperature logs at a restaurant chain", a near neighbour of EXP-0024's
  H02 (vaccine cold-chain temperature alerts and escalation). It is now "volunteer shifts at a
  community food bank", and the artifact is still a markdown checklist. The 14 domains:
  - D11 on-call paging escalation for a payments API (YAML);
  - D12 meeting-room bookings at a municipal library (JSON);
  - H11 wind-farm turbine maintenance scheduling (YAML);
  - H12 clinical-trial site monitoring visits (markdown checklist);
  - H13 inventory reservations for an online flash sale (JSON);
  - H14 school bus route changes in a school district (markdown runbook);
  - H15 database backup rotation at a software company (YAML);
  - H16 volunteer shifts at a community food bank (markdown checklist);
  - H17 a feature-flag rollout in a mobile banking app (JSON);
  - H18 research-grant budget rules at a university (YAML);
  - H19 aircraft turnaround by an airport ground-handling team (markdown checklist);
  - H20 failed-payment retries for a subscription service (JSON);
  - H21 forklift operator certification renewals at a warehouse (markdown document);
  - H22 a city's water-main flushing programme (YAML).

  None repeats a domain of Cycle 1's paired-handoff tasks or of EXP-0024's 10 tasks.
  `tests/test_exp_0034_briefs.py` checks the ids, the domains and the template diff.
- **Authors' output:** `orchestrator/state/cc_v2/<ID>.json` (git-ignored, as in EXP-0024). Each
  accepted file is copied into the committed task files at the freeze, and hashed there.

## The analysis plan (fixed at 07:58:29Z, before any task file existed)

- **File:** `research/experiments/EXP-0034/analysis_plan.md`, sha256
  `ca1bb3c683b836f1c2a41d20226562f8fb292f8f7a5d30b0bb5d7d32c5671c9d` at 07:58:29Z.
- **No task existed then.** The authors had been running for about 3 minutes, and
  `ls orchestrator/state/cc_v2/` printed nothing.
- **What it fixes:**
  - the arms 1, 2, 3, 3L, 3S and 5;
  - G0 only, with receivers haiku (primary) and **sonnet (the second receiver)**;
  - 2 repeats;
  - checker v1 only, with **no second scorer**: checker v2 0.2 was rejected by REV-0002
    (EXP-0035);
  - the calls and the USD 15 cap;
  - the decision rules for Q1 (the replication), Q1s (sonnet), Q5 (arm 3S against arm 2, with
    the sender amortised over M = 10 messages), Q6 (arm 3S against arm 5 at matched success) and
    Q4;
  - the validity checks and the limits.
- **Amendments** are dated, give a reason, and come before the first held-out receiver call. They
  are listed here, never by editing the plan file.

### Amendments

1. **Freezing is per task** (2026-11-04, 08:09Z, session 42; before any receiver call).
   - Plan §2 says the 14 tasks are merged into `dev.json` and `heldout.json` at the freeze.
     Instead, each accepted file is copied byte for byte to
     `research/benchmarks/cross_context_v2/tasks/<ID>.json`, by `exp_0034_freeze --write`, when
     its author reports. Its sha256 goes in the table below.
   - The merged `dev.json` and `heldout.json` are built from those files, in id order, and hashed
     before any receiver call.
   - **Reason:** authors finish at different times and may span sessions, and their output
     directory is git-ignored. A per-task copy protects each finished task at once and never
     overwrites one.
   - The content frozen is the same; the rule that the Developer reads held-out tasks only
     through counts until the freeze is unchanged.
2. **The plan Reviewer's findings P1 to P25** (2026-11-04, from 08:10Z, session 42).
   - **Source.** The Reviewer's draft, `orchestrator/state/s42_planrev.md`, read while it was
     still running. Its brief is `research/experiments/EXP-0034/plan_review_brief.md`. The final
     file is committed as `research/experiments/EXP-0034/plan_review.md`.
   - **What the Developer knew when writing this.** It had read no held-out task text. It had seen
     only H21's counts and its author's notes on the checks it was unsure of. Every point below is
     generic, about the plan and not about any task.
   - **Precedence.** Where this list and the plan file differ, this list holds. Where the plan and
     EXP-0024's text differ, the plan holds (P15).
   1. **P1: when amendments close.** No amendment after the Developer first reads any held-out
      task text. That moment is the freeze of a held-out task for reading, the gold verdicts
      included. Until then, amendments are allowed and are listed here. After it, only a fix of a
      recorded pipeline bug is allowed. It is reported as a deviation, and the analysis as
      registered is also reported and decides.
   2. **P2: pooling, errors and margins.** Success is micro-pooled over check results, as
      `exp_0024_analysis.pass_rate` does. Receiver calls are retried once on a CLI error or
      timeout, and a row still in error is left out and counted. Every threshold uses
      `exp_0024_analysis.at_least` with `EPS = 1e-9`. EXP-0024's "analysis assembly" readings
      apply by name.
   3. **P3: the analysis code.** The functions for Q1, Q1s, Q5, Q6 and M* (reusing
      `exp_0024_analysis` by import) are written, tested on synthetic rows and the dev run, and
      registered by sha256 here. That happens before the Developer reads any held-out task, and
      before any held-out call.
   4. **P4: a missing arm.** A task whose arm 3S or arm 5 is missing (both attempts failed) is
      scored as every required check failed, on both repeats, with the failed attempts' cost
      charged. The analysis on the tasks where both compared arms exist is reported apart and
      does not decide.
   5. **P5 and P7: Q5's cost.** It is R3S + S/M, where:
      - R3S is arm 3S's mean receiver tokens (CLI input tokens, cache included, as in EXP-0024);
      - S is the mean over tasks of the sender's CLI input tokens (cache included) plus its output
        tokens, summed over all attempts;
      - M = 10.

      Tokens of different models are added as equal units; that is stated, and **tokens decide**.
      The same rule in dollars is reported beside it. The break-even M* is the smallest integer
      M ≥ 1 with R3S + S/M ≤ 0.5·R2, that is ceil(S / (0.5·R2 − R3S)), or "none" when the
      denominator is ≤ 0. The dollar form uses the same expression.
   6. **P6 and P21: pinned code.** The receivers' material is built with these files at these
      sha256 (08:10Z):
      - `tbs/packet02.py` `c20476d4da1c6feeccfd6a07aa426f07293e738313b2af9eb1bd04d3d7286026`
        (the closure, and the 0.2 markdown rendering, which is named here as the control, not
        "the default");
      - `tbs/resolver.py` `d1f0711f0e41f18ac968a8ae80a0c4f25f4bc473ead3210b685d17e14246aa6e`;
      - `tbs/linker.py` `6a908ca13fc337e4448c5e0b51a0739fad0f68fd6038994aef4fd9e66e4e7f2d`
        (EXP-0024's linker v1);
      - `tbs/canonical.py` `9afbd71dd6c7f3e149947d2928e7ecec1ded74bd82ce03e708809ca0d72d28e4`.

      Q4's methods are pinned too:
      - `tbs/model_elicitor.py` `f2c0966720d1c84f311e2cd0df8eb3e6ae0fa446807c3eccfad5af1cbd7a5d5a`,
        with guideline v2;
      - `tbs/elicitation.py` `25a68ff2f32702f799deac57b05b02f4a978c40321685de095bd5a6246d29a85`;
      - `tbs/candidates/elicitation_det_v2.py`
        `8c542b06854cbb4eb067d211457f08778bbe8c728ab21bbdae083a4251b64bfc`.

      Also pinned: `research/experiments/exp_0024_analysis.py`
      `34aebedcbb0c6b75262bffdd67cced692027f5ec389b8f655c6458b92bc2baa3` and
      `research/benchmarks/paired_handoff.py`
      `95b88185afeb22c829d7b79cab02dcf95e5a16956db89065df5a0b38bf310402` (the CLI caller).

      The driver checks these hashes before any call, and refuses to run if one differs. A
      rendering candidate or linker v2 can join only as an extra arm, by an amendment made before
      P1's close.
   7. **P8: Q6's costs.** Every attempt's dollars count. Costs are means over all 12 held-out
      tasks; a missing arm's attempts are charged as in item 4. A difference under USD 0.0001
      per message is "no cost difference". Q6's cost result at M = 1 is reported beside M = 10.
      For Q6, M* = S$ / (W$ + R5$ − R3S$), rounded up to an integer ≥ 1, where:
      - S$ is the sender's dollars;
      - W$ is the writer's dollars;
      - R5$ and R3S$ are the receivers' dollars on arms 5 and 3S.

      M* is "none" when the denominator is ≤ 0.
   8. **P9: matched.** Matched means |3S − 5| ≤ 0.05, tested with `at_least` and `EPS`.
      Reported, not deciding:
      - the per-task differences, with Q1's 0.20 condition marked;
      - a task-level bootstrap 95% interval of the pooled difference (10,000 resamples, seed 34).
   9. **P10: unequal caps.** Arm 5 is capped at 1.2 × B words, and arm 3S's packet has no cap.
      Words are not tokens. This is added to the limits. Per task, arm 3S's and arm 5's words and
      receiver tokens are reported beside B.
   10. **P11: explicit models.** Every call names a full model id:
       - receivers: `claude-haiku-5-5` and `claude-sonnet-5-5`;
       - the sender, the writer and the gold opus run: `claude-opus-5-5`;
       - the gold sonnet run: `claude-sonnet-5-5`.

       These are the ids EXP-0024's runs reported. A call that reports another model is rerun
       once. A task whose sender and writer still differ in model is reported apart from Q6. Every
       reported model is recorded.
   11. **P12: gold and the sonnet receiver.** The gold check uses sonnet, which is also Q1s's
       receiver, so the dropped checks are ones sonnet's arm 2 tends to fail. That is stated. Q1s
       is also reported on all required checks, and on opus-confirmed checks only; neither decides.
   12. **P13: the gold check comes first.** It runs after the freeze and the validity checks, and
       before any held-out receiver call. Every `kept` or `dropped` verdict is recorded before that
       call. (Reading the gold verdicts is a held-out reading, so item 1 closes amendments there.)
   13. **P14: order inside the receiver phase.** All haiku held-out calls run before any sonnet
       call. Within sonnet, arms 2 and 3 (Q1s) run first, then 3S, 5, 3L and 1. Each question is
       decided when all its rows exist. Calls in flight when the cap is reached may finish, and
       the record reports the total.
       - **The full order:**
         1. authoring;
         2. freeze `dev.json`;
         3. dev senders and writers, dev receivers and the pipeline review;
         4. freeze `heldout.json`;
         5. validity checks;
         6. the held-out senders and writers;
         7. the gold check and verdicts;
         8. the held-out receivers (haiku, then sonnet);
         9. the elicitors;
         10. the labeller;
         11. analysis.
   14. **P15: substitutions.** The plan overrides EXP-0024 where they conflict:
       - H11 to H22, 12 held-out tasks, D11 and D12;
       - `cross_context_v2/`, 1,800 to 2,100 words, 5 defined referents;
       - G0 only, no arm 4;
       - "arms 2 to 4" in EXP-0024 §5 means arms 2, 3, 3L, 3S and 5.

       EXP-0024 §4's sentence that arm 5 (pinned references) is not run does not apply: arm 5
       here is the NL baseline.
   15. **P16: arm 3S's acceptance.** Objects that fail normalisation are dropped and counted. The
       reply is rejected only if no concept survives. Of duplicate ids, the first is kept and the
       rest are counted.
   16. **P17: format misses, reported apart.** For each arm, the v1-failed required checks of the
       haiku held-out runs that checker v2 0.2's views would pass are listed. That is a flip list,
       not a score: 0.2 is rejected as a scorer. Each flip is read by the session against the exact
       text after the analysis, and the reading is recorded.
   17. **P18: deviations from ADR-0005 §5, with reasons.**
       - Forbidden-use is not a second scorer: 0.1 is rejected and no 0.2 exists.
       - Linker v2 does not run: it is not built.
       - Arm 5's cap is 1.2 × B: arm 4's tolerance, since a word cap cannot be met exactly.
       - Q6 amortises the sender over M = 10; M = 1, the ADR's "total cost", is reported too.
       - Q5 counts the sender's output tokens: the sender's work is mostly output.
   18. **P19: CLI version.** `claude --version` is recorded once per phase. The arm 3 to arm 2
       token ratio net of arm 1's mean input tokens is reported beside the registered ratio, and
       does not decide.
   19. **P20: dev-stage prompt changes.** The sender's and writer's strings were fixed at 08:03:15Z.
       A change after the dev run is recorded with its reason and the dev observation behind it,
       and is applied to the other arm's prompt where it applies.
   20. **P22: carried share.** The carried share is reported for arms 2, 3, 3L, 3S and 5, with
       per-arm pass rates on carried and not-carried values.
   21. **P23: freeze points.** `dev.json` is frozen before the dev receiver calls, and
       `heldout.json` before the first held-out call of any kind, senders and writers included.
   22. **P24: cost.** Arm 5's writer reads the full context, so it is priced like an opus arm-2
       call (USD 0.083 against the projection's 0.046). That adds about USD 0.5, leaving the
       projection near USD 7.8 of the USD 15 cap.
   23. **P25: minimum tasks.** The verdicts decide only with at least 10 of the 12 held-out tasks.
       With fewer, they are reported as indicative.
3. **A lenient flag reading, reported apart** (2026-11-04, 08:13Z, session 42; no held-out task
   text read).
   - **Source.** The D12, H13 and H20 authors' replies note the same generic issue. In a task whose
     work order asks for one JSON document, an `UNRESOLVED:` note inside the JSON (a string, or an
     array element) is not a flag line under EXP-0024 §6's rule.
   - **Decision.** The rule is unchanged and decides: it is frozen scoring, and every arm of a
     task writes the same format. Beside it, gap and defined-referent outcomes are also reported
     under a lenient reading, **not deciding**: a flag is any line that contains `UNRESOLVED:`
     anywhere, case-insensitively, and that `flag_any_of` matches. The count of flags found only
     by the lenient reading is reported per arm and format.
4. **The code review's two specification points** (2026-11-04, 08:39Z, session 42; no held-out task
   text read).
   - **Arm 5's acceptance has no concept-id rule (review C8).** Plan §3 says arm 5's digest is
     accepted if it "has no concept ids or hashes". For arm 5, that rule has no referent. The
     writer sees the documents and the message, never a workspace, so no concept id was ever
     shown to it, and an id-like compound in its text (such as "retention-policy") is ordinary
     English. EXP-0024's rule existed because its arm-4 writer read a packet with ids. The rule
     is therefore: non-empty, at most 1.2 × B words, and no `sha256:` hash. That is
     `exp_0034_prompts.writer_issues`, frozen at 08:03:15Z and unchanged.
   - **Receiver dollars (review C6, item 7's reading).** "Every attempt's dollars count" covers
     sender, writer and receiver calls.
     - An arm's receiver dollars per message are the mean `cost_usd` over every receiver job of
       that arm that made a call, errored ones included. A retried job's `cost_usd` already sums
       both attempts (`exp_0024_runs.run_jobs`).
     - A missing-material job made no receiver call and is left out of that mean. Its sender's
       or writer's attempts are charged in S$ or W$.
     - Token means stay over successful calls, as in EXP-0024's Q1.

## Prompt strings for arms 3S and 5 (fixed at 08:03:15Z, before any task file existed)

- **File:** `research/experiments/exp_0034_prompts.py`, sha256
  `15eace5783a825040d2ff1992e69ae1a0f8088ced7cde26ba8aab6b3cc5aa581` at 08:03:15Z.
  `ls orchestrator/state/cc_v2/` printed nothing at that time.
- **What it holds:**
  - the sender's system prompt and prompt, which give it the context documents only, with the
    author brief's workspace rules;
  - the writer's system prompt and prompt, which give it the message and the documents, not the
    work order, and a cap of B words;
  - arm 5's acceptance rule: non-empty, at most 1.2 × B words, no hash.

  `tests/test_exp_0034_prompts.py` (4 tests) checks what each prompt contains and leaves out.
- The receivers' strings are EXP-0024's, imported unchanged from `exp_0024.py` by the driver.
- **The freeze tool** `research/experiments/exp_0034_freeze.py` (sha256 `442abbf8b23e…`, with 5
  tests) checks each author's file and prints counts only. With `--write`, it copies each accepted
  file byte for byte to `research/benchmarks/cross_context_v2/tasks/<ID>.json` and never
  overwrites one. Tasks can therefore be frozen as their authors finish.

## The analysis code (Amendment 2, item 3; registered at 08:15:36Z)

- **File:** `research/experiments/exp_0034_analysis.py`, sha256
  `45067d01283f2fbe694d5a73c82ab8a709291fbc40f2d06a10004944fdd2742e`. Its tests are
  `tests/test_exp_0034_analysis.py` (`bde1040324d9…`, 11 tests on synthetic rows).
- **When.** It was written and hashed before any held-out task text was read and before any
  receiver call.
- **What it implements, as Amendment 2 fixes it:**
  - Q1 and Q1s (arm 3 against arm 2, per receiver);
  - Q5: Q1's success conditions, plus R3S + S/M ≤ 0.5·R2 in tokens (tokens decide), with M = 10,
    the result at M = 1, M* in tokens and dollars, and the dollar rule reported;
  - Q6: matched means |3S − 5| ≤ 0.05; if matched, the cheaper per message at M = 10 and at M = 1,
    with a USD 0.0001 tie and M*; a task-level bootstrap with 10,000 resamples and seed 34;
  - success micro-pooled by EXP-0024's `pass_rate`, and every threshold through `at_least`
    with `EPS`;
  - `missing_material` rows count as all failed and carry no tokens;
  - other error rows are left out and counted;
  - `decides` is false below 10 held-out tasks.
- **Changes.** If the dev run shows a bug, a fix is allowed until the first held-out reading
  (item 1). It gets a new hash, recorded here with its reason. The file is not in
  `research/frozen.json` until then.
- **Version 2 (08:38Z), the current one:** sha256
  `135f40583010f0b83e6de3b10a1827c25c7d61aebb0609fdb72673f67b266a94`. It fixes the code review's
  findings C1 to C7 and C9 to C12 (section "A code review…" below).

## Arm 3S's sender reply (Amendment 2, item 15; written at 08:20Z)

- **File:** `research/experiments/exp_0034_sender.py`, which the driver will import. Its tests
  are `tests/test_exp_0034_sender.py` (4).
- **What it does:** `parse_sender_reply`, the acceptance rule as Amendment 2 fixes it:
  - the outermost JSON list in the reply, with a code fence allowed;
  - objects that fail `normalize_concept` are dropped and counted;
  - of duplicate ids, the first is kept and the rest are counted;
  - relations without a kept target are dropped and counted;
  - the reply is rejected only if no concept survives.
- One test compiles the result through linker v1 and the closure end to end.
- **sha256** `999a4f4b24191470c53668a0ea153363f642dd936b2f9348372f8f9d5441c2cb` (08:20:04Z). Like the
  analysis code, a fix before the first held-out reading gets a new recorded hash.
- **Version 2 (08:38Z), the current one:** sha256
  `d6f60a690a020fff2ef38971584826548ba0bf874d0393453037d53878e31047`. It fixes review findings C3
  and C12.

## Driver, part 1 (written at 08:20Z, before any held-out reading)

- **File:** `research/experiments/exp_0034.py`. Its tests are
  `tests/test_exp_0034_driver_part1.py` (6), run on EXP-0024's frozen dev tasks.
- **What it holds:**
  - the arms' material, where arms 1 to 3L are EXP-0024's code unchanged and arm 3S is linker v1
    and the closure over the sender's workspace;
  - the receiver prompts: EXP-0024's G0 strings, with arm 3S in arm 3L's slot and arm 5 in arm
    4's;
  - B, for arm 5;
  - the full model ids;
  - `pin_problems()`, over Amendment 2's pinned hashes.
- **The key test:** arm 3S built over the author's own workspace gives byte-identical material and
  prompt to arm 3L. So arm 3S differs from arm 3L only in who wrote the workspace.
- **Part 2 is not written yet:** the runs, the cost cap and scoring. The whole driver is
  registered by sha256 before any held-out call.

## Driver, part 2 (session 43; registered at 08:55:15Z, before any EXP-0034 model call)

- **Written by** runner session 43 (from 08:43Z on 2026-11-04), before any held-out task text was
  read and before any sender, writer, receiver, gold or elicitor call. Amendments are still open
  under P1.
- **File:** `research/experiments/exp_0034.py`, sha256
  `a893743a739e7bb26b8195c807e7f1fee4ed59225474e6b39de6282771e58f28` at 08:55:15Z. Part 2 is
  appended below the line `# ==== part 2`; the file's first 4,559 bytes are part 1, byte for byte
  (sha256 `f56015d4…`), which a test checks.
- **Tests:** `tests/test_exp_0034_driver_part2.py` (15 tests, fake calls only, on EXP-0024's frozen
  dev tasks and on copies renamed `H8x`), sha256
  `573bf0c444339bf363dca1e87200e0a41824c327673577cd560138c6585b3442`. With part 1's 6 tests,
  21 pass (08:55Z).
- **What part 2 does, as the plan and Amendment 2 fix it:**
  - **Senders and writers** (plan §3; items 10 and 15). One per task with `claude-opus-5-5`, at
    most two attempts; a reply that reports another model is rerun once, inside its attempt. A
    sender's reply is accepted by `parse_sender_reply`; a writer's by `writer_issues` with
    B = `budget(task)`. Each task's record (`runs/senders/<ID>.json`, `runs/writers/<ID>.json`)
    holds one row per call, the reply included, and is written once and never rewritten. The
    workspace is rebuilt from the stored reply and checked against its recorded sha256, so it is
    the same for every receiver and repeat. The sender's timeout is 600 s (a whole workspace as
    JSON); every other call keeps EXP-0024's 300 s.
  - **Receivers** (plan §4 and §6; items 2, 4, 10 and 13). Jobs over the arms and receivers run
    through `exp_0024_runs.run_jobs` (one retry on a CLI error or timeout, the shared cap) with
    each job's explicit model; a reply that reports another model is rerun once. The held-out
    phase runs in 12 chunks of one receiver and one arm: haiku's six before any of sonnet's, each
    receiver's arms in the order 2, 3, 3S, 5, 3L, 1. Each chunk is written when it finishes
    (`runs/heldout/<receiver>_arm<arm>.json`, which also keeps each file under the 1 MB gate), and
    a written chunk is never run again, so an interrupted phase resumes. Dev runs one chunk per
    receiver.
  - **Scoring:** `exp_0024_runs.score`. A job whose arm-3S or arm-5 material is missing makes no
    call; it is scored on an empty artifact and stored under `missing`. `rows` holds one row per
    job that made a call, so the call-cost audit reads every file.
  - **Gold** (item 12): arm 2 at G0 with `claude-opus-5-5` and `claude-sonnet-5-5` per held-out
    task. It refuses to start before the held-out senders' and writers' records exist. The
    held-out receivers refuse to start until every suspect gold check has a verdict in
    `runs/gold_verdicts.json`, read by EXP-0024's frozen `exp_0024_report.gold_check`.
  - **Elicitors** (Q4): the model elicitor (guideline v2) with `claude-haiku-5-5` and
    `claude-opus-5-5`, each message once, rerun once on another reported model.
  - **The cap:** USD 15 for every call, in `runs/spend.json` (EXP-0024's `load_spend` and
    `save_spend`), saved after each task or chunk.
  - **Refusals before any call:** a pinned module that differs (`pin_problems()`), or a frozen task
    file whose sha256 differs from the record's. Every record carries the driver's sha256 and
    `claude --version` (item 18).
  - **For the analysis:** `load_rows`, `gold_account` (the `keep` map), `material_costs` (S, S$ and
    W$, every call counted), `models_apart` (item 10's tasks apart from Q6) and `material_report`
    (plan §9's per-task counts and P22's carried values).
- **A code review** of part 2 by a fresh Reviewer was launched at about 08:56Z with
  `research/experiments/EXP-0034/driver_review_brief.md`; its outcome is recorded below when it
  reports. A fix before the first held-out reading gets a new sha256 here, with its reason.
- **The review's outcome.**
  - **The run.** The Reviewer's deadline was moved from 09:35Z to 09:16Z by message, so the
    fixes could start. It replied at about 09:11Z (868 s after launch), with 57 tool uses and
    186,707 tokens. It
    reports that it made no model call and opened none of the forbidden paths.
  - **The findings.** 8, in `research/experiments/EXP-0034/driver_review.md` (`624b4377…`, a copy
    of its final scratch file): 3 high, 1 medium and 4 low.
    - **D1 (high):** a model rerun could start after the cap was reached. It checked the cap
      before `run_jobs` had added the first call's dollars.
    - **D2 (high):** an exception, or a kill, during a chunk or a sender/writer task lost the
      completed calls' dollars and records, and the resumed run repeated them. A sender could get
      a third attempt.
    - **D3 (high):** no order refusal for the elicitors, or for the held-out senders and writers.
    - **D4 (medium):** a model rerun's first call is in no row's call or token counts, so the
      call-cost audit undercounts. Its dollars are kept.
    - **D5 (low):** `run_phase` itself did not check the frozen task file.
    - **D6 (low):** a reply whose model rerun the cap stopped was discarded without being judged.
    - **D7 (low):** a failed elicitor ask that reports another model was not rerun.
    - **D8 (low):** the elicitor's own second call had no cap check.
  - **Reproduced first.** Five of the eight (D1, D2, D3, D5 and D6) were read from the
    Reviewer's scratch file while it ran, and written as tests in
    `tests/test_exp_0034_driver_review.py` before any change. On version 1 at 09:07:39Z, 8 of
    those 9 tests failed or errored; the ninth is a guard that must pass on both versions. D4, D7
    and D8 arrived later. Their tests were written with the fixes, so their failure on version 1
    rests on the Reviewer's own probes, whose observed outputs are in the review file.
  - **Fixed in version 2,** before any held-out call or reading (Amendment 2, item 1):
    `research/experiments/exp_0034.py`, sha256
    `be0e6db82809655164543ae6d79ba86cef1abba6cc5e0d170f96f627bd3ffcf6` (09:16:51Z). Part 1's prefix
    is unchanged.
    - **D1:** a rerun starts only while the recorded total plus the first reply's dollars is under
      the cap.
    - **D2, during a call:** an exception from a call is an error row, retried once like any CLI
      error.
    - **D2, a journal:** every call is written to a journal (`<record>.calls.jsonl`) as it returns.
    - **D2, a killed chunk:** its journal is filed under `interrupted/` as costed rows, with its
      dollars added to the spend file, and the chunk then runs again in full. The filed calls'
      replies are never scored.
    - **D2, a killed sender or writer:** it is replayed from its journal and not repeated, so it
      never gets more than two attempts.
    - **D3:** `run_phase` refuses the held-out senders and writers until both dev chunks exist,
      and the elicitors until all 12 held-out receiver chunks exist.
    - **D4, partly:** each row lists every call it made, under non-cost keys (`calls`), and each
      chunk states `calls_made` and the token totals of every call. The audit's form is still one
      row per job. Amendment 4 reads receiver dollars as one mean per job over that job's every
      call, so the job row keeps the summed dollars and the scored call's tokens. As with
      EXP-0024's error retries, the audit's call and token counts therefore miss a rerun's extra
      calls. Any held-out rerun is reported from `calls`.
    - **D5:** `run_phase` with a set name refuses tasks that differ from the frozen file.
    - **D6:** the kept reply is judged.
    - **D7:** a failed ask from another model is rerun.
    - **D8:** the pinned elicitor is built with `attempts=1`. Its one retry ("the first reply that
      parses wins") is made by the driver after a cap check. The rule is the same, and
      `tbs/model_elicitor.py` is unchanged and pinned.
  - **Two more defects, found by the regression tests themselves:**
    - EXP-0024's `save_spend` writes the in-memory total, which can include another thread's calls
      that have no entry yet. A resumed run could then not tell which dollars were saved. Version
      2's `save_spend` keeps `total_usd` equal to the sum of the saved entries.
    - A task interrupted twice would have counted its first calls twice. Replayed journal entries
      are now marked as saved.
  - **Tests:** 36 EXP-0034 driver tests pass at 09:16:42Z: part 1's 6, part 2's 15
    (`tests/test_exp_0034_driver_part2.py`, now `168d4784…`, given placeholder chunks where the
    new order refusals need them), the review's 14 (`ac368e38…`) and the dev summary's 1.
  - **The dev run** was made with version 1. Version 2 changes none of its results:
    `python3 -m research.experiments.exp_0034_dev`, run on version 2, printed a file
    byte-identical to the committed `EXP-0034/dev_summary.json`. The new record fields are
    additive and absent from the dev files.
  - **A second-pass Reviewer** of version 2 was launched at about 09:18Z
    (`research/experiments/EXP-0034/driver_review2_brief.md`, deadline 09:40Z). It checks each
    fix and looks for new defects in the changed code. Its outcome is recorded below.
- **The second review's outcome.**
  - **The run.** The Developer read E1 to E6 in the scratch file at 09:25:57Z and asked the
    Reviewer to stop. It replied at about 09:27Z (576 s after launch): 44 tool uses and 141,780
    tokens, with no
    model call and no forbidden path opened, as it reports. The review is
    `research/experiments/EXP-0034/driver_review2.md` (`f3094270…`, a copy of its final scratch
    file).
  - **D1 to D8 on version 2:**
    - fixed: D2 (dollars and rows), D3, D6, D7 and D8;
    - partly: D1 (see E1), D4 (as recorded) and D5 (only when `run_phase` is given a set name,
      which `main` always does);
    - no refusal blocks a step that the registered order allows.
  - **New findings: 7.**
    - **E1 (high, bounded by the 8 jobs in flight):** a rerun saw its own first call's dollars,
      but not those of other jobs' returned first calls, which `run_jobs` adds only when each job
      ends. With 8 jobs, all 8 reruns started while the recorded total read 14.80, and real spend
      reached USD 15.60.
    - **E2 to E4 (medium):** a kill at one of three points inside `recover` or the replay counted
      a journal's dollars, or its filed rows, twice.
    - **E5 (medium):** the elicit record stated no total of its calls and tokens.
    - **E6 (low):** a journal line cut by a kill gave the task a third call, and could change its
      outcome.
    - **E7 (low):** a killed elicit phase is asked again in full, and its completed asks' replies
      are discarded.
  - **Fixed in version 3,** before any held-out call or reading:
    `research/experiments/exp_0034.py`, sha256
    `bf4d692b92448cb0cf72b312e7ae7753914f64ef4d3667e6b9b624fc6ee77b08` (09:30:37Z).
    - **E1:** `ModelCheck` adds each call's dollars the moment it returns, and hands `run_jobs` a
      spend whose `add` does nothing, so no rerun or next call starts once the returned calls
      reach the cap.
    - **E2 and E3:** `recover` names the filed copy and its spend entry by a digest of the journal,
      and writes each only if it is not there yet.
    - **E4:** the replay's spend entry is named the same way. Each journal entry carries its run's
      id, so two runs never leave identical journals.
    - **E5:** the elicit record states `asks_made` and every ask's tokens.
    - **E6:** a cut line becomes an error call that uses up its attempt; its reply and dollars
      stay unknown.
    - **E7 is recorded, not changed:** a killed elicit phase is filed and asked again in full,
      under the same rule as a killed receiver chunk, and its earlier replies are never used. A
      kill is not expected in a normal run; if one happens, the record names it.
  - **Tests:** 6 regression tests for E1 to E6, written from the Reviewer's inputs after its reply,
    in `tests/test_exp_0034_driver_review.py` (now 20 tests, `3fffc755…`). All 42 EXP-0034 driver
    tests pass at 09:30:37Z. The tests for E1 to E6 were not run on version 2, which was edited in
    place. Their failure there rests on the Reviewer's recorded probes (`orchestrator/state/s43_dr2_*.txt`,
    summarised in the review file). The E1 test first failed for its own fault, a missing import;
    once fixed, it passed.
  - **The dev summary** rebuilt by version 3 is still byte-identical to the committed one.
  - **A third-pass Reviewer** of version 3's changes was launched at about 09:33Z
    (`research/experiments/EXP-0034/driver_review3_brief.md`, deadline 09:50Z), once it was clear
    the session had time for it. Its outcome is recorded below if it arrives before the session
    ends. If it does not, version 3 counts as not re-reviewed.
- **The third review's outcome.**
  - **The run.** The Reviewer replied at about 09:38Z (342 s after launch), with 28 tool uses and
    99,211 tokens. It reports no model call and no forbidden path opened. The review is
    `research/experiments/EXP-0034/driver_review3.md` (`d6b32554…`).
  - **E1 to E7 on version 3:**
    - E1 to E5 fixed;
    - E6 partly: a cut call's reply and dollars stay unknown, which the fix states;
    - E7: the recorded rule is what the code does;
    - the 13 regression tests for D1, D2 and E1 to E6 pass.
  - **New findings: 3.**
    - **F1 (high, bounded by the tasks in flight):** `run_material` added an interrupted task's
      dollars only when that task's own thread reached it, so other tasks' calls could start past
      the cap. Eight started at recorded totals of 14.85 to 14.92, while the real total, the
      interrupted run's USD 0.20 included, was 15.05.
    - **F2 (high near the cap):** `recover` took a chunk's own saved entry as cover for any
      journal. After a kill that saved that entry, a second kill's journal was never counted:
      USD 0.51 was made against a recorded 0.40.
    - **F3 (low):** a kill inside the replay's in-place journal rewrite emptied the journal. The
      task then restarted from attempt 0, and could be accepted on a reply an uninterrupted run
      would never use.
  - **Fixed in version 4,** before any held-out call or reading: `research/experiments/exp_0034.py`,
    sha256 `ad6bba766bdc5754064bc1330a57cf5b0cabcaf74442d291fe38020a38ad0bec` (09:41:02Z).
    - **F1:** `run_material` counts every interrupted task's dollars, in one pass, before any
      task starts a call.
    - **F2:** each spend entry names the run whose calls it covers (`run`). A journal counts as
      covered only by its own run's entry.
    - **F3:** journals are rewritten through a temporary file and `os.replace`.
  - **Tests.** 3 regression tests, written from the Reviewer's inputs, are in
    `tests/test_exp_0034_driver_review.py` (now 23 tests, `869a04ec…`).
    - **On version 3** (a saved copy, swapped in for one command at 09:40:47Z): the F1 and F3
      tests failed and the F2 test errored. F2's error came from its patch passing a `run`
      argument that version 3's `save_spend` lacks, so F2's failure there rests on the Reviewer's
      probe.
    - **On version 4:** all 45 EXP-0034 driver tests pass, and the dev summary is still
      byte-identical.
  - **Version 4 has had no further review.** Its changes are small. In a run with no kill, they
    only add a run id to each spend entry, and make a pass over the tasks that finds no journal.

## Dev run and pipeline review (session 43, 08:56:32Z to 08:58:31Z; dev tasks only)

Order step 3 of Amendment 2, item 13. The driver at `a893743a…`; `claude --version` printed
`2.1.317 (Claude Code)`. Before the run, at about 08:56Z:
- `python3 -m research.experiments.exp_0034 pins` printed no problem (the pinned modules and both
  frozen task files match);
- `python3 -m research.experiments.exp_0034 validity --set dev`: on D11 and D12 the oracle scores
  every defined referent correct and every gap flagged, the null scores everything omitted, arm 1
  holds no required value, arm 2 holds every one except the derived ones and every derived input,
  and arm 3 carries all but the derived checks (D11 7 of 8, D12 4 of 6) with every derived input;
- `python3 -m research.benchmarks.cross_context_v2 --tasks research/benchmarks/cross_context_v2/dev.json --check`
  printed `"ok": true`.

**The commands, run in this order** (each with output appended to a scratch log):

    python3 -m research.experiments.exp_0034 run --phase senders --set dev
    python3 -m research.experiments.exp_0034 run --phase writers --set dev
    python3 -m research.experiments.exp_0034 run --phase dev
    python3 -m research.experiments.exp_0034_dev > research/experiments/EXP-0034/dev_summary.json

The last is a new deterministic summary (`research/experiments/exp_0034_dev.py`, with
`tests/test_exp_0034_dev.py`). It also runs the registered `q1`, `q5` and `q6` on the dev rows
with their ids renamed `H…`, which is the dev test of the analysis code that Amendment 2, item 3
asks for. **Dev is never pooled, and nothing below decides anything.**

**Calls and costs.** 28 calls, 0 errors, 0 reruns for another model, 0 missing material; every call
reported the model it was given. `runs/spend.json`: USD 0.765296 in all. `python3 -m
research.experiments.call_costs` reports EXP-0034 as 28 calls, 82,834 input and 53,534 output
tokens, USD 0.77, and its audit is clean.

| Call | D11 | D12 |
|---|---|---|
| Sender (opus) | accepted on the first call: 26 objects, 26 concepts, nothing dropped; 63.8 s; 5,050 in, 8,191 out; USD 0.2042 | accepted on the first call: 24 of 24; 50.6 s; 4,819 in, 6,420 out; USD 0.1669 |
| Writer (opus) | accepted: 512 words, B = 520; 17.6 s; USD 0.0671 | accepted: 565 words, B = 485 (cap 582); 18.6 s; USD 0.0705 |
| Arm 3S packet | 7 concepts, 6 open mentions, 1,079 words; carries 6 of 8 required values | 11 concepts, 2 open mentions, 1,375 words; 6 of 6 |
| Arm 5 digest | carries 8 of 8 | 6 of 6 |
| Arms 2, 3, 3L carry | 7, 7, 1 of 8 | 4, 4, 4 of 6 |

Required checks passed, one run per cell (dev; for the pipeline only):

| Task | Receiver | 2 | 3 | 3S | 5 | 3L | 1 |
|---|---|---|---|---|---|---|---|
| D11 | haiku | 8/8 | 8/8 | 6/8 | 8/8 | 0/8 | 0/8 |
| D11 | sonnet | 8/8 | 8/8 | 6/8 | 7/8 | 2/8 | 0/8 |
| D12 | haiku | 6/6 | 2/6 | 5/6 | 3/6 | 3/6 | 0/6 |
| D12 | sonnet | 4/6 | 6/6 | 5/6 | 4/6 | 6/6 | 0/6 |

Mean receiver input tokens (haiku): arm 2 4,771; arm 3 2,163; arm 3S 3,827; arm 5 2,083; arm 3L
2,161; arm 1 917. The analysis functions ran on these rows without error. On the renamed dev rows,
arm 3S's mean input is 0.80 of arm 2's before the sender's share, so Q5's token condition fails
even at M = infinity (`m_star_tokens` none), as the plan's stated expectation allowed; Q6 is
matched on dev (0.786 each, both receivers), with arm 3S cheaper at M = 10 and arm 5 at M = 1.

**The pipeline review** (the Developer read the dev tasks, the stored replies, packets and
artifacts):
- **Senders.** Both replies are complete JSON lists in a code fence, closed, with every object
  normalised. D11's 8,191 output tokens sit just under 8,192, so the reply was checked: it ends
  with `]` and the fence, and all 26 objects parse, so it was not cut. Is there a cap near 8,192
  that a longer held-out workspace could hit? A scan of the committed costed rows under
  `research/experiments/EXP-*/` found 3 single `claude-opus-5-5` calls above 8,192 output tokens
  (8,258, 8,820 and 9,412, EXP-0018's senders, each without an error; a fourth match, in
  `EXP-0007/v3/model_opus.json`, is a summary over several calls), and haiku sender calls up to
  41,988 (EXP-0018). So the CLI has not capped opus at 8,192 before, and 8,191 is a coincidence.
  At about 2.3 characters per reported output token, the count may include more than the
  visible text.
- **Writers.** Both digests use markdown bullets and bold labels, which the plan allows ("any form
  of plain text"). Both state derived values themselves (D12's writer gives the latest finish
  times 19:45 and 16:45).
- **Scoring.** Every low cell read has a cause outside the pipeline:
  - D12 is the JSON task. Its haiku arm-3 artifact writes `"max_days_ahead": 45` and
    `"hours_per_card": 6`, which checker v1's key-form patterns (`days?["']?\s*[:=]\s*45`,
    `weekly[^\n]{0,40}\b6\b`) do not match: the registered known limit (plan §5), whose misses
    Amendment 2, item 16 lists apart. Both its `UNRESOLVED:` lines follow the JSON, so they count
    as flag lines.
  - D11's arm 3L: linker v1 left 3 of the 5 defined referents' mentions unresolved ("the Sev1
    paging threshold Priya", "the new handoff time", "the response time"), so its packet carries 1
    of 8 required values. That is linker v1's recall (EXP-0024: 0.855 of defined referents), a
    result and not a fault.
- **Order and storage.** Haiku's chunk ran and was written before sonnet's; spend was saved after
  each sender, writer and chunk, and its phases add up to the total; the workspaces rebuilt from
  the stored replies match their recorded sha256 (the summary rebuilt both).

**No pipeline bug was found, so nothing changes.** The dev prompts are kept as frozen (item 19).

## Validity checks on the held-out tasks (plan §9; session 43, about 09:00Z)

Order step 5 of Amendment 2, item 13. Counts, booleans and check ids only; no held-out task text
was printed or read.

    python3 -m research.experiments.exp_0034 validity --set heldout
    python3 -m research.benchmarks.cross_context_v2 --tasks research/benchmarks/cross_context_v2/heldout.json --check

- The task check accepts the file: `"ok": true`, 12 tasks.
- On all 12 tasks: no checker issue; the oracle scores every defined referent `correct` and every
  gap `flagged`, and passes every check; the null scores everything `omitted`; arm 1's input holds
  no required value; arm 2's holds every required value except the derived ones, and every
  derived input.
- Arm 3's carried values: 71 of the 83 required checks. Each task has exactly one derived check,
  and it is the only one arm 3 does not carry; arm 3 carries all its inputs. Per task (carried of
  required): H11 5/6, H12 7/8, H13 4/5, H14 6/7, H15 6/7, H16 6/7, H17 10/11, H18 4/5, H19 6/7,
  H20 7/8, H21 5/6, H22 5/6.
- Arm 3S's and arm 5's counts (plan §9's additions) come with the held-out senders and writers.

## Held-out senders and writers (order step 6; session 43, 09:44:04Z to 09:46:54Z)

Run with driver version 4 (`ad6bba76…`) after the dev run, its pipeline review, the validity
checks and the three code reviews. Counts only: the Developer has read no reply, packet or digest.

    python3 -m research.experiments.exp_0034 run --phase senders --set heldout
    python3 -m research.experiments.exp_0034 run --phase writers --set heldout
    python3 -m research.experiments.exp_0034 material --set heldout     (plan §9's counts)

- **Senders:** 09:44:04Z to 09:45:51Z, USD 2.12056.
  - All 12 were accepted on the first call, and every call reported `claude-opus-5-5`.
  - 24 to 30 concepts each, with no object, duplicate or relation dropped.
- **Writers:** 09:45:51Z to 09:46:54Z, USD 1.037393.
  - All 12 were accepted, and every call reported `claude-opus-5-5`.
  - 11 on the first call. H21's first digest had 912 words, over its cap of 882 (1.2 × B,
    B = 735); its one retry was accepted at 863.
  - Digests run from 617 to 922 words, against B from 577 to 975.
- **Models apart (item 10):** none. The sender and the writer report the same model on every task.
- **Spend:** USD 3.923249 of the USD 15 cap. `python3 -m research.experiments.call_costs` reports
  EXP-0034 as 53 calls (28 dev, 12 senders, 13 writers) and USD 3.92, and its audit is clean.
- **Plan §9's counts per task.** "Carried" is the required values whose patterns match the
  material. The per-task cells are in `research/experiments/EXP-0034/material_heldout.json`, the
  command's output, which a second run reproduced byte for byte.

  | | required | arm 2 | arm 3 | arm 3L | arm 3S | arm 5 |
  |---|---|---|---|---|---|---|
  | carried, all 12 tasks | 83 | 71 | 71 | 52 | 32 | 81 |

  - **Arm 3S's packets** have 0 to 13 concepts, 3 to 8 open mentions, and 206 to 1,527 words.
    On H12, linker v1 resolved none of the message's 8 mentions over the sender's workspace, so
    its packet has no concept (206 words) and carries 0 of 8.
  - **Arm 5 carries more than arm 2** (81 against 71) because its writers state derived values
    themselves; arms 2 and 3 carry only those values' inputs.

  None of these counts is a gate (plan §9): what a sender or writer misses is part of the result.

## Frozen before the first held-out reading (session 44, from 09:55Z)

Order step 7 (the handoff of session 43): before any gold output is read, the run files that
exist and the code that reads them are added to `research/frozen.json` at these hashes. Each run
file is byte for byte the one committed in `85ef40c` (the tree was clean at 09:52:51Z).
`runs/spend.json` is not frozen: the driver rewrites it after each task or chunk until the last
phase.

| File | sha256 |
|---|---|
| `research/experiments/EXP-0034/runs/dev/haiku.json` | `34cfce8acbee41fd0c719a2d229be4fca6c6c92da455feec62b5e69c8c15b868` |
| `research/experiments/EXP-0034/runs/dev/sonnet.json` | `3f24ef3220877d2e0d81746c08faa8fccccc7296e349b8d7133f40d54252f596` |
| `research/experiments/EXP-0034/runs/senders/D11.json` | `bb8c6f40212a68e58107266437740735fc99d96b0d2de7cbbfc4695715678450` |
| `research/experiments/EXP-0034/runs/senders/D12.json` | `c3085cd0f01dc3560f00b48e3d3acb3c655e0d0f02248fbecdad2ca6d61cf8a0` |
| `research/experiments/EXP-0034/runs/senders/H11.json` | `a25014b1eb9133f3cb30d6d1be723b5f8b4ecaa70b27c52f5ea836f57ef63ed6` |
| `research/experiments/EXP-0034/runs/senders/H12.json` | `49c348892994abf9f7995950919299f2905fe1fa453af8fdc01b4fa058033c75` |
| `research/experiments/EXP-0034/runs/senders/H13.json` | `ae06be3684ec7b875987710b5450b22b7718da283938cec4ab09aaa9043ad6be` |
| `research/experiments/EXP-0034/runs/senders/H14.json` | `e4af48af45b5eda185aac26d0dd6506902b7a9bf5111b359cacfd8593a61f75e` |
| `research/experiments/EXP-0034/runs/senders/H15.json` | `fbb07c1ef32af831aaa1903efae5bc8bfbaceaea58b6922b1bb81772fda071ad` |
| `research/experiments/EXP-0034/runs/senders/H16.json` | `1c37fec868bb400942a4c37ccb57690b715af706a32e2d73fab35c9d625922d9` |
| `research/experiments/EXP-0034/runs/senders/H17.json` | `d589262dfd6686b30678770c4834d6fb49a35b658c2e27f729516731534b2db1` |
| `research/experiments/EXP-0034/runs/senders/H18.json` | `a92b0657bd2d7aef4e234113bf0109fc4b913b803db547275772e6c7521c56ba` |
| `research/experiments/EXP-0034/runs/senders/H19.json` | `629237be585e17b5853cf04a10b0966374ba8c993b323595b6bf69573eadae65` |
| `research/experiments/EXP-0034/runs/senders/H20.json` | `8760d84e235c95ce79dbaf5098474f383c6a94a7b8b34003d4ba956f32b46957` |
| `research/experiments/EXP-0034/runs/senders/H21.json` | `f9b36f24b43c55d88226e9c2f584e692234315ac29a83160eb8b36a752b44ccc` |
| `research/experiments/EXP-0034/runs/senders/H22.json` | `30fe35d717691f9ef0d3a48487f368b9cbf9ce773d10912bcc47f8c4b97b6520` |
| `research/experiments/EXP-0034/runs/writers/D11.json` | `80d89d9b1fedfdc5c19c5496fce4f4b3965ae3f370841de5969af6bc42bb990a` |
| `research/experiments/EXP-0034/runs/writers/D12.json` | `08df5f9219200770f6f59b53b51d2d3c718e22fe46c50b12889e3c6434a711d8` |
| `research/experiments/EXP-0034/runs/writers/H11.json` | `24d2236ca2c01d1db4d8eecdd23648326c9db66afdf126f2192cc6d16516824d` |
| `research/experiments/EXP-0034/runs/writers/H12.json` | `d30910886e1de2c72c461ecdff1787a031a12bcaf5aaae2937a09428415b53e2` |
| `research/experiments/EXP-0034/runs/writers/H13.json` | `cbc6760ef31143b80767a594acdae017c7365d77c93b6e693e1dd589e039243c` |
| `research/experiments/EXP-0034/runs/writers/H14.json` | `772cee23697248e2418a0df55581a08fb02e5748963a625264228e212a410459` |
| `research/experiments/EXP-0034/runs/writers/H15.json` | `fba2761e8f4e30605a7ba7366b2b592ae86e7c51378777e64cfc68af72cfba31` |
| `research/experiments/EXP-0034/runs/writers/H16.json` | `b119307e0de8562a21fb6b50fac0de46f249a88ca7c0ce7e14e297a4fb7ac196` |
| `research/experiments/EXP-0034/runs/writers/H17.json` | `9a6ab6d10510f21b3bea39dc2894d5ead84989891e709cde980e736a5c5f8958` |
| `research/experiments/EXP-0034/runs/writers/H18.json` | `435039ac351931210e5d0f8a94c4a6549ff8bd1ffdf06dd6dc70f9285bd429d5` |
| `research/experiments/EXP-0034/runs/writers/H19.json` | `57e037389a557b3709960fe3257492ef1bc3c037837a2daedfa614c87b67eda4` |
| `research/experiments/EXP-0034/runs/writers/H20.json` | `50285c9d6de460b7daeadba54f38a23874313b505eec0aaac29d68c5a93a2943` |
| `research/experiments/EXP-0034/runs/writers/H21.json` | `ea0e43e553dd0f7cb6ebaef86c7cdfd1185da3c5b4bbef241e8017ac0b5087e4` |
| `research/experiments/EXP-0034/runs/writers/H22.json` | `3bf99756fa6ad616554502b54502a443879be7de0417d5abfd335ac8afc884ce` |
| `research/experiments/exp_0034_analysis.py` (version 2) | `135f40583010f0b83e6de3b10a1827c25c7d61aebb0609fdb72673f67b266a94` |
| `research/experiments/exp_0034_sender.py` (version 2) | `d6f60a690a020fff2ef38971584826548ba0bf874d0393453037d53878e31047` |
| `research/experiments/EXP-0034/dev_summary.json` | `f9e349466f9df7a003205648648bac1b9b3cbea3cb4c8ee2094ebae65774ca85` |
| `research/experiments/EXP-0034/material_heldout.json` | `eb6481ec15de00c315573b4d39d991d49f75678f3876f0cca7e7dbe2f9542b0b` |

The driver was added at 10:07Z, after the fourth review below: version 5,
`research/experiments/exp_0034.py`, sha256
`fc17d0d26be769fcc3a6e85e3a1ad2cb99f5a9fb4e5dc7149bfdf382bff56673`.

## The gold run (order step 7; session 44, 10:07:10Z to 10:08:28Z)

Run with driver version 5 (`fc17d0d2…`), after the driver was frozen and before any gold output
was read:

    python3 -m research.experiments.exp_0034 run --phase gold

- **Calls:** 24, in two chunks: `gold/opus` and `gold/sonnet`, 12 rows each, 0 errors, 0 skipped
  and 0 interrupted. Every call reported the model it was given (`claude-opus-5-5`,
  `claude-sonnet-5-5`). `claude --version` printed `2.1.317 (Claude Code)`.
- **Cost:** USD 1.478398 (opus USD 1.015928, sonnet USD 0.46247). The total is USD 5.401647 of
  the USD 15 cap.
- **The account, as the run printed it (counts only):** 83 required checks; 82 confirmed; 1
  suspect, which has no verdict yet. No gold row has an error.
- **What was read before the worksheet:** only these counts, and `gold/opus.json`'s header
  fields (rows, errors, calls and tokens).

## The gold check's verdict (session 44, 10:18:11Z to 10:18:43Z; the first held-out reading)

`python3 -m research.experiments.exp_0034_gold_view > orchestrator/state/s44_gold_view.txt` ran at
10:18:11Z, after every analysis module was frozen (`research/frozen.json`, 116 entries). Reading
its output is EXP-0034's first held-out reading, so **amendments closed at 10:18Z** (P1). From here,
only a fix of a recorded pipeline bug is allowed, reported as a deviation. No receiver call had
been made.

The view lists 1 suspect check of 83 on 1 task, and the verdict was made before any receiver call.

- **`H17:req-kill-window`.** Item `kill_switch_window`, tag `direct`, referent `r3` (the kill-switch
  rule risk signed off). The work order asks for one JSON document.
  - **Evidence:** "any rolling 15-minute window".
  - **Patterns:**
    - `(?<![\d.])15\s*-?\s*(m\b|mins?\b|minutes?\b)`
    - `(window|period|interval|duration)\w*"?\s*[:=]\s*"?(15|900)\b(?![.,]\d)`
    - `\bmin(ute)?s?"?\s*[:=]\s*"?15\b(?![.,]\d)`
    - `(?<![\d.])900\s*(s\b|secs?\b|seconds?\b)`
    - `\bPT15M\b`
  - **The reference artifact** passes with `"window_minutes": 15`.
  - **What the gold runs wrote.** Both state the value. Opus writes `"window": "rolling_15_minutes"`
    in `kill_switch`, beside `"threshold_percent": 0.8`. Sonnet writes the same line, beside
    `"threshold_percent_above": 0.8`.
  - **Why they fail.** No pattern allows underscores between `15` and `minutes`. A check run on the
    patterns (`python3 -c`, at about 10:18:30Z) gives:
    - `"window": "rolling_15_minutes",`: no match;
    - the reference's `"window_minutes": 15,`: matches the second pattern;
    - the prose `rolling 15 minutes`: matches the first.
  - **Verdict: dropped.** The pattern rejects a correct form (EXP-0013's third reason). This is the
    same family as EXP-0024's dropped `H01:k7`. The check is not edited.
- **The file:** `research/experiments/EXP-0034/runs/gold_verdicts.json`,
  `{"keep": [], "drop": ["H17:req-kill-window"]}`, with the reason.
- **Scored checks** are now 82 of 83. The dropped check leaves every score (EXP-0024's reading 2).
  If it was its referent's only required check, that referent also leaves the referent
  outcomes; the assembly reports this as `referents_left_out`.

## The held-out receivers and the elicitors (order steps 8 and 9; session 44, from 10:18:52Z)

Run with driver version 5 (`fc17d0d2…`), after the verdict above was written and recorded. The
three commands ran in one background chain, each with its output in a scratch file:

    python3 -m research.experiments.exp_0034 run --phase heldout
    python3 -m research.experiments.exp_0034 run --phase elicit --set heldout
    python3 -m research.experiments.exp_0034 run --phase elicit --set dev

No receiver reply, artifact or score is read before the analysis.

**The held-out receivers: 10:18:52Z to 10:28:21Z** (`claude --version` `2.1.317 (Claude Code)`).
Counts only, from the run's summary and the chunk headers:
- **Chunks:** all 12, in the registered order: haiku's arms 2, 3, 3S, 5, 3L and 1, then
  sonnet's.
- **Rows:** 24 per chunk, 288 in all: 12 tasks × 2 repeats × 6 arms × 2 receivers.
- **Errors:** none. There were also 0 missing-material rows, 0 jobs stopped by the cap and 0
  interrupted chunks.
- **Calls:** 288, one per row. No row needed a rerun, and every call reported the model it was
  given (`claude-haiku-5-5` or `claude-sonnet-5-5`).
- **Cost:** USD 3.080373 (haiku USD 0.252284, sonnet USD 2.828089). The total is USD 8.48202 of
  the USD 15 cap.

  | USD per chunk | 2 | 3 | 3S | 5 | 3L | 1 |
  |---|---|---|---|---|---|---|
  | haiku | 0.073965 | 0.037438 | 0.034823 | 0.047619 | 0.037613 | 0.020826 |
  | sonnet | 0.499134 | 0.483325 | 0.474821 | 0.634115 | 0.455394 | 0.2813 |

**The elicitors** (Q4; the model elicitor with guideline v2):
- **Held-out:** 10:28:21Z to 10:31:06Z. 24 rows (12 haiku, 12 opus), 24 asks, 0 errors, 0
  skipped, 0 interrupted. 57,582 input and 20,872 output tokens; USD 0.37081.
- **Dev:** 10:31:06Z to 10:31:25Z. 4 rows, 4 asks, 0 errors; USD 0.055911.
- Every ask reported the model it was given.

**EXP-0034's model calls are complete.** `runs/spend.json` reads USD 8.908741 of the USD 15 cap:
- dev USD 0.765296;
- held-out senders and writers USD 3.157953;
- gold USD 1.478398;
- held-out receivers USD 3.080373;
- elicitors USD 0.426721.

The plan projected about USD 7.8 (Amendment 2, item 22). The labeller is a subagent, not a
driver call.

**The run files, hashed at 10:32Z before the analysis read them** (each under 182 KB):

| File | sha256 |
|---|---|
| `research/experiments/EXP-0034/runs/heldout/haiku_arm2.json` | `0ad4c4bf60558db301064ce8678ca19bd348ffbdb4d1bb8cc4b44b0664f6c365` |
| `research/experiments/EXP-0034/runs/heldout/haiku_arm3.json` | `d7f144f96324d19c54313cd88dc7c514b8cd1d1a992fd492800de32555ebf577` |
| `research/experiments/EXP-0034/runs/heldout/haiku_arm3S.json` | `b7c14c8a9bd9f443059906ab8728b71e503269d6a65c422ef65f8edf1a1898e5` |
| `research/experiments/EXP-0034/runs/heldout/haiku_arm5.json` | `6cbc0d56f15f0ecd266b13549deab450c62d059baeb6f12c1b8ab158eb908254` |
| `research/experiments/EXP-0034/runs/heldout/haiku_arm3L.json` | `945376fccbe5e50d21ed9453a80e6c8fbda9c966ac38b15e381bbf75f9eb79da` |
| `research/experiments/EXP-0034/runs/heldout/haiku_arm1.json` | `079df4a897b355fbc863435e5d795ce694957600737a4f3e5b53130a7fda8f1a` |
| `research/experiments/EXP-0034/runs/heldout/sonnet_arm2.json` | `fbd57bbc1dcac4f69c27cdb31494a2a41a28b046918ef905316da38be7781fc3` |
| `research/experiments/EXP-0034/runs/heldout/sonnet_arm3.json` | `a1deb9e78e52f4dce896d340d13c6df867ef18a0cd6f50368f271a9ab50c320c` |
| `research/experiments/EXP-0034/runs/heldout/sonnet_arm3S.json` | `0537017f49d9ef5eacc0375b0a5425cfeb2aee98fd9a3db212149f80b662b593` |
| `research/experiments/EXP-0034/runs/heldout/sonnet_arm5.json` | `6a59c73cddc0b6617810e28a6b4f4b374a6f8fcff579ea8b2c1edf1a615a5620` |
| `research/experiments/EXP-0034/runs/heldout/sonnet_arm3L.json` | `e3a3a00471ec00be26cec67d0adf0fbabd809e214b0d7613ce38ecf743f44f40` |
| `research/experiments/EXP-0034/runs/heldout/sonnet_arm1.json` | `bd72926956d3bf36e2e2a4b3593ed54ac7b7e5aed8b8493f3f9d3f33a89e21e1` |
| `research/experiments/EXP-0034/runs/gold/opus.json` | `bb5e3fa85d4d7c841c4d91929baa8aeb607653ccec1ea53daf1ad502f0202b52` |
| `research/experiments/EXP-0034/runs/gold/sonnet.json` | `90d054d85b3b3a7ca0a97201ce1cad788643f05d1f2f0fc424b92abf24a0290b` |
| `research/experiments/EXP-0034/runs/gold_verdicts.json` | `63ad7b30e4ab526f16923e7141345a4c14be826716ca03f9d226355e7d4a7b6e` |
| `research/experiments/EXP-0034/runs/elicit_heldout.json` | `7642dab25c19b02a2b0de77ec5a5d6532eab890df2a572e9b109d9a23e0e7a64` |
| `research/experiments/EXP-0034/runs/elicit_dev.json` | `ac3e48c77b396e92881846fa0240a9451acc000b4d108cfd720e87ca23e3967c` |
| `research/experiments/EXP-0034/runs/spend.json` | `4f0cd5a955acdbc068fb52fc74ec8639bbe1cb8a021660dbee2e6327b3efaf9e` |

They are added to `research/frozen.json` (134 entries; `python3 -m research.frozen check` ok
at 10:32:23Z). `python3 -m research.experiments.call_costs` (10:32:31Z) reports EXP-0034 as 393
calls (28 dev + 12 senders + 13 writers + 24 gold + 288 receivers + 28 elicitor asks), 1,176,160
input and 790,315 output tokens, and USD 8.91, and its audit is clean.

**The second labeller** (order step 10) was launched at about 10:31:35Z: one fresh
general-purpose subagent (default model), in the background. Its prompt is EXP-0024's (that
record's line 822), with the paths changed to `research/experiments/EXP-0034/labeller_brief.md`
(`02a0e23d…`), `orchestrator/state/cc_v2/labeller_view.json` (`9775b991…`, hashes rechecked at
10:31Z) and `orchestrator/state/cc_v2/labels.json`. Its outcome is recorded below.

## The labeller's outcome (order step 10; session 44)

- **The run.** It reported at about 10:39Z: 474.5 s, 5 tool uses and 140,473 subagent tokens. Its
  whole reply was the phrase counts: 7 for each of H11 to H21, and 6 for H22.
- **The file.** It was copied unread to `research/experiments/EXP-0034/labels.json`, sha256
  `4f023b6454fde4ae7e9f055a1bb407a8c493b53689fc7552b5d91120d2f222c9` (21,277 bytes).
- **The check:** `python3 orchestrator/state/s44_labels_check.py research/experiments/EXP-0034/labels.json`,
  which prints counts and referent ids only.
  - There are 83 labels, with no label issue.
  - Every author referent is matched: 83 of 83, that is all 60 defined referents and all 23 gaps.
  - So no referent is left out of Q4.
  - As in EXP-0024 (55 of 55), agreement this complete between two Claude models may be shared
    bias (the limits).

## The analysis (order step 11; session 44, 10:39:41Z to 10:39:50Z)

    python3 -m research.experiments.exp_0034_report > research/experiments/EXP-0034/analysis_heldout.json
    python3 -m research.experiments.exp_0034_report_extra --labels research/experiments/EXP-0034/labels.json > research/experiments/EXP-0034/analysis_extra.json

Both are the frozen versions: the assembly is version 2 and the extra module is version 2. Both
ran without an error, and their output is in the two files:
- `research/experiments/EXP-0034/analysis_heldout.json`, sha256
  `c49fbe7e3e09fb8fe8c3d06d1f5c9803db86c2823e54a47058385ce5b55a1f1d`;
- `research/experiments/EXP-0034/analysis_extra.json`, sha256
  `d1de93300bb11b58d1ac394b708cc1a986b3bf845646908616ddf327df47bc75`.

Each is added to `research/frozen.json`, with `labels.json`. **Reproduced:** both commands were run
again at 10:45:10Z into scratch files, and each output is byte-identical to its frozen file.

**The account.**
- **Final:** true, with nothing pending. There were 0 jobs the cap stopped, 0 rows that differ
  from a fresh scoring, and no task whose sender and writer report different models.
- **Scored checks:** 82, the confirmed ones. `H17:req-kill-window` was dropped, and no referent
  leaves the outcomes.
- **Rows:** 288. The pinned code is unchanged.
- **The sender and writer costs:**
  - S (sender CLI input plus output tokens, mean over tasks) is 11,913.2;
  - S$ is USD 0.1767;
  - W$ is USD 0.0864.

### The registered questions (haiku decides; every question has all 12 tasks, so each decides)

| | Q1: arm 3 vs arm 2 | Q5: arm 3S vs arm 2 | Q6: arm 3S vs arm 5 |
|---|---|---|---|
| success (micro) | 0.9756 vs 0.9634 (160/164, 158/164) | 0.3780 vs 0.9634 | 0.3780 vs 0.9817 |
| pooled difference (needs ≥ −0.05; Q6: \|d\| ≤ 0.05) | +0.0122: holds | −0.5854: fails | −0.6037: not matched |
| worst task (needs ≥ −0.20) | 0.000: holds | −0.9375 (H12): fails | 10 of 12 tasks beyond 0.20 |
| cost (needs ≤ 0.5 of arm 2) | mean input tokens 2,644.8 / 4,982.2 = **0.5309: fails** | R3S + S/10 = 2,692.4 + 1,191.3 = 3,883.7 against 0.5·R2 = 2,491.1: fails | no cost verdict (not matched) |
| **verdict** | **not replicated** (the token condition only) | **no** (all three conditions fail) | **not matched; arm 5 has the higher success** |

- **Q1.** The success conditions hold on every task. The difference is 0 on 10 tasks, +0.062 on
  H12 and +0.071 on H14.
  - Arm 3's mean input is 0.531 of arm 2's. The registered limit is 0.5, and EXP-0024 passed at
    0.482.
  - Net of arm 1's mean input (935.6 tokens, the prompt and message alone; item 18, not
    deciding), the ratio is 0.422.
  - The plan said before any data: "replication is expected, but the token condition may be
    tight again".
- **Q1s (sonnet; reported, not changing Q1).** 0.9817 against 0.9817, a difference of 0.0. The
  worst task is H11 at −0.083, and the token ratio is 0.5289. The result is no, on tokens alone.
  Item 11's two readings give the same: on every required check, and on the opus-confirmed
  checks only.
- **Q5.**
  - **Tokens:** M* is "none". Arm 3S's receiver input alone (2,692.4) exceeds half of arm 2's
    (2,491.1), so no amortisation over M can meet the condition. At M = 1 it fails too.
  - **Dollars (reported):** USD 0.0191 per message against arm 2's 0.0031; M* is 1,965.
  - **Sonnet (reported):** 0.372 against 0.982.
  - **The plan said before any data:** "success is expected below arm 3's… The cost condition at
    M = 10 may fail".
- **Q6.**
  - Arm 5 is higher on 10 of the 12 tasks by more than 0.20, and by 0.167 on H11 and H22.
  - The task-level bootstrap 95% interval of the difference (10,000 resamples, seed 34) is
    [−0.753, −0.444].
  - Under the rule, no cost verdict is made. Receiver dollars per message: arm 3S USD 0.0015,
    arm 5 USD 0.0020. M* in dollars is 3 (reported).
  - **Sonnet (reported):** 0.372 against 0.970, a difference of −0.598, interval
    [−0.742, −0.431].
  - **The plan said before any data:** "arm 5 sees the message, so it is expected to match or
    beat arm 3S on success".

**Q4 (the sender side; EXP-0024's thresholds, on the labeller's 83 referents).**

| method | recall | precision | items |
|---|---|---|---|
| linker v1 (authors' workspaces) | 0.892 | 0.857 | 112 |
| det_v1 | 0.000 | none | 0 |
| det_v2 | 0.205 | 1.000 | 17 |
| model elicitor, haiku | 0.711 | 1.000 | 60 |
| model elicitor, opus | 0.699 | 1.000 | 59 |

- **Beats the surface rules: no.** It needs recall ≥ det_v2's + 0.20, which holds (0.892 against
  0.405). It also needs precision ≥ det_v2's − 0.05, which fails: 0.857 against 0.95.
- **Clears the model bar: yes.** Recall must be ≥ the best model's − 0.05 (0.892 against 0.661),
  and precision ≥ 0.50.
- **The linker's detail:**
  - 41 of 60 defined referents linked correctly;
  - 15 of 23 gaps flagged;
  - 13 wrong links and 10 extra links.
- Every elicitor row was used, and no item was unplaced.

### Reported, not deciding

**Required checks passed, by receiver and arm** (micro, 164 results per cell), with mean CLI
input tokens and forbidden checks kept out (of 144):

| | 2 | 3 | 3S | 5 | 3L | 1 |
|---|---|---|---|---|---|---|
| haiku, required | 0.963 | 0.976 | 0.378 | 0.982 | 0.701 | 0.006 |
| haiku, input tokens | 4,982 | 2,645 | 2,692 | 2,546 | 2,534 | 936 |
| haiku, forbidden kept out | 107 | 111 | 119 | 80 | 107 | 144 |
| sonnet, required | 0.982 | 0.982 | 0.372 | 0.970 | 0.701 | 0.000 |
| sonnet, forbidden kept out | 118 | 116 | 114 | 93 | 116 | 144 |

- **Arm 3S fails through its material, not through the receiver.** Its packets carry 31 of the
  82 counted values, against arm 3's 70 and arm 5's 80.
  - Haiku passes 62 of the 62 carried results and 0 of the 102 not carried; sonnet passes 61 of
    62.
  - Its defined referents are mostly flagged as unresolved: haiku 0.583, sonnet 0.667.
  - So the receivers mostly report the missing values. But 0.133 of the outcomes on each receiver,
    16 of 120, are wrong values.
  - The cause is upstream: linker v1 links the message's descriptions to few of the blind
    sender's concept names. On H12 it linked none, so the packet holds no concept.
  - The plan named this risk before any data.
- **Arm 5 matches arms 2 and 3 on required checks, but keeps out fewer forbidden values.**
  - Haiku keeps out 80 of 144 superseded or distractor values on arm 5, against 111 on arm 3 and
    107 on arm 2. Sonnet keeps out 93 against 116 and 118.
  - So arm 5's defined referents are less often "correct": haiku 0.55, against arm 3's 0.717.
  - A digest that mentions old values may let a receiver copy them.
  - This is a reported difference; no registered question compares arm 5 with arm 3.
- **Arm 3L** (linker v1 over the authors' workspaces): 0.701 on both receivers. It carries 51 of
  82 values.
- **The carried split (item 20; haiku).** For each arm: carried values, then passes on carried,
  then passes on not carried.

  | arm | carried | passes, carried | passes, not carried |
  |---|---|---|---|
  | 2 | 70 of 82 | 136/140 | 22/24 |
  | 3 | 70 of 82 | 136/140 | 24/24 |
  | 3L | 51 of 82 | 97/102 | 18/62 |
  | 3S | 31 of 82 | 62/62 | 0/102 |
  | 5 | 80 of 82 | 157/160 | 4/4 |

  Arms 2 and 3 pass the derived checks they do not carry, by computing them.
- **Words and tokens beside B (item 9):**
  - B runs from 577 to 975.
  - Arm 3S's packets run from 206 to 1,527 words (H12 206, H11 1,527). Arm 5's digests run
    from 617 to 922.
  - Mean receiver input on haiku: arm 3S 2,692, arm 5 2,546.
- **Formats:**
  - YAML: H11, H15, H18, H22.
  - Markdown: H12, H14, H16, H19, H21.
  - JSON: H13, H17, H20.

  Haiku's arm 2 passes 42/46 on JSON, 68/70 on markdown and 48/48 on YAML. Arm 3 passes 42/46,
  70/70 and 48/48.
- **Amendment 3's lenient flags:** referents flagged only under the lenient reading are, on
  haiku, 2 on arm 3, 1 on arm 3S and 8 on arm 3L, all in markdown. Sonnet has none. No JSON case
  appeared.
- **Item 16's flip list** (haiku): checks checker v1 fails and checker v2 0.2's views pass. There
  are 3 on arm 2, 3 on arm 3, 0 on arm 3S, 2 on arm 5, 4 on arm 3L and 0 on arm 1, 12 in all.
  They are listed in `analysis_extra.json`.
  - **Each was read against its exact text** (10:42Z to 10:43Z; `orchestrator/state/s44_flips.py`,
    then a `python3 -c` printing the line under each `"hold"` or `"sweeper"` key). All 12 are on
    H13, a JSON task, for two checks.
  - **`k1`, hold time.** The evidence is "the hold is now 10 minutes". The artifacts write
    `"hold": {"duration_minutes": 10` four times (arm 2 r0, arm 3 r0, arm 5 r1, arm 3L r1), and
    `"hold": {"duration_seconds": 600` twice (arm 3 r1, arm 3L r0). 600 seconds is the same 10
    minutes.
  - **`k11`, sweep interval.** The evidence is "releases expired holds every 45 seconds". The
    artifacts write `"sweeper": {"interval_seconds": 45` six times.
  - **Reading: every flip is a correct value** in a nested key form: the item name is in the
    parent key and the unit in the child key. Checker v1's patterns miss this form, which is
    plan §5's registered known limit. None is a false reading.
  - Counting them would change no verdict. Haiku's arm 2 would reach 161/164 and arm 3 163/164,
    so Q1's success conditions still hold and its token condition is unchanged. Arm 3S has no
    flip, and arm 5 would reach 163/164.
- **Dollars per job (haiku):** arm 2 USD 0.00308, arm 3 0.00156, arm 3S 0.00145, arm 5 0.00198,
  arm 3L 0.00157, arm 1 0.00087. Sonnet's are 6.8 (arm 2) to 13.6 (arm 3S) times these.
- **The forbidden counts** were computed at 10:40:43Z by a `python3 -c` over the rescored rows,
  using `exp_0024_report.rescore` and `exp_0034_analysis.called`. They are not in either analysis
  file. EXP-0024's assembly reports them per arm (`forbidden_kept_out`), and the EXP-0034
  assembly does not.

### What this means (the Developer's reading; the verdicts above are the registered ones)

- **Q1: the author-built closure keeps full-context success on fresh tasks.**
  - **Haiku:** pooled +0.012, and no task worse.
  - **Sonnet:** pooled 0.0. Arm 3 is below arm 2 on H11, H14 and H17, by 0.083 at most, well
    within the 0.20 margin.
  - It costs 0.53 of the input tokens. That narrowly misses the registered 0.5, so by the rule
    EXP-0024's Q1 does not replicate.
  - With the shared prompt overhead removed, the ratio is 0.42.
- **Q5 and Q6: the automated sender pipeline does not work with linker v1.**
  - A blind sender's workspace plus linker v1 gives packets that carry about a third of the needed
    values.
  - The receivers then mostly flag the missing values. Of arm 3S's defined-referent outcomes,
    0.58 (haiku) and 0.67 (sonnet) are flagged, but 0.13 on each are wrong values.
  - An NL digest written with the message in view does far better, 0.98 against 0.38.
- **What the next candidate must fix is the link between the message's words and the
  workspace's names.** The rendering and the receivers are not the problem: haiku passes 62 of
  the 62 carried results on arm 3S, and sonnet 61 of 62.
- **The NL digest's cost is in forbidden values.** It lets in superseded or distractor values more
  often than the closure.
  - On haiku, arm 5 lets in 64 of the 144 forbidden results and arm 3 lets in 33. Split by tag,
    that is 38 superseded and 26 distractor values against 19 and 14.
  - On sonnet: 51 against 28, that is 34 and 17 against 16 and 12.
  - These counts come from a `python3 -c` over the rescored rows and the tasks' check tags
    (10:53Z), and are not in the analysis files.
  - A future registered question could compare arm 5 with arm 3 on this.

## A fact-check of the results text (session 44, 10:45Z to 10:53Z)

- **The checker:** a fresh general-purpose subagent with
  `research/experiments/EXP-0034/results_factcheck_brief.md`. It checked every number in this
  record's sections from "The gold run" to "The analysis", and in the Cycle 3 report's "Runner
  session 44", against the data files.
- **The run:** 476 s, 47 tool uses, 164,700 tokens. It reports no model call.
- **The report:** `research/experiments/EXP-0034/results_factcheck.md`, a copy of its scratch
  file.
- **What held:** all 18 run-file hashes and sizes; the spend totals; the gold verdict (it reran
  the five patterns); the call, row and error counts; the Q1, Q5 and Q6 tables; Q4; the carried
  split; the sizes, formats, lenient flags and flips; and the plan quotes. Both analysis commands
  rerun byte for byte, and the forbidden counts reproduce from the chunks.
- **Found: 8, all corrected at 10:53Z to 10:55Z.** Where a line was corrected in place, the new
  text says what the files say.
  - **W1 (wrong):** Q1's "no task worse, on both receivers" holds for haiku only. Sonnet's pooled
    difference is 0.0, with three tasks slightly below.
  - **W2 and W3 (wrong):** "100%" and "62/62" of arm 3S's carried values hold for haiku only;
    sonnet's is 61 of 62.
  - **W4 (misleading):** "flag rather than invent". 0.13 of arm 3S's defined-referent outcomes
    are wrong values.
  - **W5 (misleading):** "superseded values, 64 against 33" counted superseded and distractor
    values together. The split is now given: 38 and 26 against 19 and 14.
  - **W6 (wrong):** the sonnet-to-haiku cost range. It was already corrected to 6.8 to 13.6
    before the report arrived.
  - **W7 (misleading):** the report named two of the three flip forms.
  - **W8 (unsupported):** the phase clock times, the subagents' run statistics and the
    labeller's reply text are in no data file.
    - The times come from the session's own `date -u` logs (`orchestrator/state/s44_gold_log.txt`:
      10:07:10Z, 10:08:28Z; `orchestrator/state/s44_heldout_log.txt`: 10:18:52Z, 10:28:21Z,
      10:31:06Z, 10:31:25Z). Both are git-ignored, and their lines are quoted here.
    - The run statistics come from the Agent tool's completion reports.

## A fourth review of the driver (session 44, launched at about 09:56Z)

- **Why:** version 4 had had no review of its own. Its changes from version 3 are small, but the
  gold, held-out and elicit phases have not run yet, and a fix is still allowed before the first
  held-out reading.
- **The brief:** `research/experiments/EXP-0034/driver_review4_brief.md` (`3c3f94d5…`): check F1
  to F3 with inputs, and look for new defects in version 4's changes and in the no-kill paths of
  the gold, held-out and elicit phases. A fresh general-purpose subagent, deadline 10:22Z, scratch
  file `orchestrator/state/s44_driverrev4.md`. No model call; the held-out tasks and run files are
  closed to it.
- **The run.** It replied at about 10:05Z (540 s after launch), with 51 tool uses and 140,865
  tokens, and reports no model call and no forbidden path opened. The review is
  `research/experiments/EXP-0034/driver_review4.md` (`11d57f9c…`, a copy of its final scratch
  file).
- **F1 to F3 on version 4:** all fixed, each shown with an input. On F2 it also ran the
  three-run input on the gold and elicit paths, which have not run yet.
- **Normal runs, no kill:** senders, writers, gold, the 12 held-out chunks and elicit ran on fakes
  with version 3 and version 4. Both made the same 56 calls, and wrote the same 22 files apart from
  the run ids and the driver hash. No phase refused, and the analysis functions read version 4's
  output.
- **New findings: 2, both low.** Each needs a kill inside one file write.
  - **G1:** a kill while a chunk record or the elicit record is written leaves a cut record. The
    next run deletes the chunk's journal, then fails on the record. After the record is removed
    by hand, 4 calls' dollars are in `spend.json` but in no row. A cut elicit record makes every
    later run raise `FileExistsError`.
  - **G2:** a kill while `spend.json` is written leaves it cut. The next run makes no call, but
    the recorded total the cap reads is lost.
- **Reproduced first.** `tests/test_exp_0034_driver_review4.py` (3 tests, from the Reviewer's
  inputs) was run on version 4 at 10:05:11Z: 3 errors, as the review observed (two
  `JSONDecodeError`s and one `FileExistsError`). Version 4 is saved as
  `orchestrator/state/s44_exp_0034_v4.py` (`ad6bba76…`).
- **Fixed in version 5,** before the first held-out reading: `research/experiments/exp_0034.py`,
  sha256 `fc17d0d26be769fcc3a6e85e3a1ad2cb99f5a9fb4e5dc7149bfdf382bff56673` (10:05:44Z).
  - Every record (chunk, elicit, sender, writer and the interrupted copy) and `spend.json` are
    written through one helper, `_write_atomic`: a temporary copy, then `os.replace`.
  - F3's journal rewrite uses the same helper.
  - Part 1's prefix is unchanged.
- **Checks on version 5:**
  - the 3 regression tests pass;
  - all 53 EXP-0034 driver, dev, assembly and gold-view tests pass (10:05:44Z);
  - `pins` prints no problem;
  - the dev summary rebuilds byte for byte.
  - The Reviewer's normal-run comparison was rerun as version 4 against version 5
    (`orchestrator/state/s44_norm_v5.py`). The same 56 calls were made, and the same 22 files
    written, identical once run ids and the driver hash are removed. The rows hold USD 0.60,
    equal to `spend.json`, and no temporary file is left.
- **Version 5 has had no review of its own.** Its change is one helper, used in six places, and a
  normal run is unchanged.
- **The stored material is unchanged:** the 30 frozen run files still match their hashes.
- **The held-out senders and writers ran with version 4.** For them, version 5 only changes how a
  file is written after a kill. The gold, held-out receiver and elicit phases run with version 5.

## The analysis assembly (session 44, registered at 10:00:32Z, before the first held-out reading)

- **Why:** EXP-0024's record (line 683) found that its analysis functions were registered but
  nothing read the run files into them, and the assembly was written later. Here the assembly is
  written and hashed before the gold worksheet is read and before any held-out receiver call.
- **File:** `research/experiments/exp_0034_report.py`, sha256
  `dd9d539db26f57801b8d7e6026b10669bb0589c244e27becf1b6eda07749c9ad` (version 1).
  - It wires the registered functions to the registered inputs:
    - `keep` from `gold_account`;
    - the held-out rows with missing material;
    - S and S$ from the senders, W$ from the writers, and `apart` from `models_apart`.
  - Q1, Q5 and Q6 are decided with haiku. Sonnet's are reported, and Q1s also on every required
    check and on the opus-confirmed checks.
  - While a suspect gold check has no verdict, or a held-out chunk is missing, it prints the gold
    account only.
  - Also reported: item 18's net token ratio, item 9's per-task words and tokens beside B,
    item 20's carried split per arm, and every rate by receiver, arm and task.
  - It renames `q5`'s `cost_usd` key `usd_per_message`, so the call-cost audit does not read the
    output as calls.
  - **Not in it yet:** Q4 (needs the labeller's labels), item 16's flip list and Amendment 3's
    lenient flag reading. Each will be written, and hashed here, before its output is read.
- **Tests:** `tests/test_exp_0034_report.py` (`5675b33d…`), 8 tests. They build a held-out-like
  directory from the dev run, with ids renamed `H…`, gold rows relabelled from the dev arm-2 rows,
  and one check made suspect on purpose.
  - Q1, Q5 and Q6 on both receivers equal the frozen `dev_summary.json`'s `analysis_check`
    numbers.
  - The output waits for every verdict and every chunk.
  - A dropped check leaves `keep` and one result fewer.
  - The output is valid JSON with no `cost_usd` key.
  - All 8 pass (09:59:58Z).
- **A review:** a fresh Reviewer was launched at about 10:01Z with
  `research/experiments/EXP-0034/report_review_brief.md` (`8bca4379…`), deadline 10:25Z, scratch
  `orchestrator/state/s44_reportrev.md`.
- **The review's outcome.**
  - **The run.** It replied at about 10:08Z (470 s), with 44 tool uses and 122,761 tokens. It
    reports no model call and no held-out file opened. The review is
    `research/experiments/EXP-0034/report_review.md` (`77790331…`, a copy of its final scratch
    file).
  - **What held:** the receiver, arm, `keep`, S, S$, W$ and `apart` given to `q1`, `q5` and `q6`;
    Q1s's two readings; item 4's missing-material rows; the net ratio; and JSON with no cost key.
  - **Findings: 6** (2 high, 1 medium, 3 low).
    - **R1 (high):** a job the cost cap stopped (a chunk's `skipped`) did not keep the result
      open, so verdicts could print as final while rows were absent.
    - **R2 (high):** a partial gold check passed the gate: a missing gold run, or gold rows for
      only some tasks.
    - **R3 (medium):** the referent outcome shares ignored dropped checks (EXP-0024's reading 2).
    - **R4 (low):** stored rows were not checked against a fresh scoring of their text.
    - **R5 (low):** rows of a task not in the task file were pooled.
    - **R6 (low):** the per-task cells held only pass counts, and pass rates by format were neither
      computed nor named as deferred.
  - **Reproduced first.** `tests/test_exp_0034_report_review.py` was written from the Reviewer's
    inputs and run on version 1 at 10:07Z: R1 to R5 failed (17 failures with subtests). R6's
    test was written with its fix. Version 1 is saved as
    `orchestrator/state/s44_exp_0034_report_v1.py`.
  - **Fixed in version 2,** after the gold run and before the gold worksheet was read:
    `research/experiments/exp_0034_report.py`, sha256
    `47e055d80e9e51f158699279529f720f33a1533cbb4229a05909cde1f54d9e12` (10:11:14Z).
    - **R1:** jobs the cap stopped in any held-out or gold chunk keep the result open.
    - **R2:** both gold runs must exist, each with one row per task.
    - **R3:** the rows are rescored without the dropped checks (`exp_0024_report.rescore`).
    - **R4:** a stored row that differs from its fresh scoring keeps the result open.
    - **R5:** a row of an unknown task is refused.
    - **R6:** the per-task cells hold the by-arm fields. Pass rates by format are in
      `exp_0034_report_extra` (below), which the docstring names.
    - For R1 and R4, the results are still computed with `final: false` and a `pending` reason,
      as EXP-0024's assembly does. The regression tests were adjusted to that before the fix ran.
  - **Tests:** 15 pass at 10:11:09Z: the 8 earlier ones, unchanged, and the review's 7
    (`tests/test_exp_0034_report_review.py`, `7e232bd6…`).
  - **Version 2 has had no review of its own.**

## The reported-apart parts (session 44, written before the first held-out reading)

- **File:** `research/experiments/exp_0034_report_extra.py`, sha256
  `a2855f90a7f6631842a58142a979c18265075a06a7ee5a718fe8e485bf7770d6` (10:11:14Z). Written
  from 10:03Z, before the gold run and before any held-out text was read.
- **What it computes:**
  - Q4: `exp_0024_report.q4`, on the labeller's gold (`gold_from_labels` over `labels.json`'s
    `labels`, as EXP-0024's `main` reads them) and `runs/elicit_heldout.json`'s rows;
  - item 16's flip list: haiku's called rows, counted required checks that checker v1 fails and
    checker v2 0.2 passes;
  - Amendment 3's lenient reading. A flag is a strict flag line, or any line containing
    `UNRESOLVED` then `:`, with up to two emphasis marks and spaces between, as the strict rule
    allows. Per receiver and arm it gives the outcome shares; per arm and format, the referents
    flagged only under the lenient reading;
  - pass rates by artifact format (the first format the work order names);
  - EXP-0024's rescoring checks and the jobs the cap stopped.
- **A review** was launched at about 10:09Z with
  `research/experiments/EXP-0034/report_extra_review_brief.md` (`c10ba601…`), deadline 10:27Z,
  scratch `orchestrator/state/s44_extrarev.md`.
- **The review's outcome.**
  - **The run.** It replied at about 10:16Z (396 s), with 32 tool uses and 99,476 tokens. It reports
    no model call and no held-out file opened. The review is
    `research/experiments/EXP-0034/report_extra_review.md` (`7511a740…`).
  - **What held:** Q4's labels form, elicitor file and labels match EXP-0024's `main`. The flip
    list uses the right rows, checks and checkers. Every strict flag line stays a lenient flag.
    Empty and `None` texts raise nothing, and the output is clean JSON.
  - **Findings: 6** (2 high, 2 medium, 2 low).
    - **X1 (high):** elicitor jobs the cost cap stopped were not counted, and Q4 still decided on
      haiku alone.
    - **X6 (high):** with empty labels, Q4 still printed a decision.
    - **X2 (medium):** gold jobs the cost cap stopped were not counted.
    - **X3 (medium):** the lenient reading removed every `UNRESOLVED:` line from the value body,
      even one that flags no referent. In one-line JSON, that is the whole artifact.
    - **X4 (low):** the lenient pattern also matched lines without the literal `UNRESOLVED:`.
    - **X5 (low):** the format rule did not know JSONL.
  - **Reproduced first.** `tests/test_exp_0034_report_extra_review.py` (7 tests, from the
    Reviewer's inputs, plus one guard for the deciding case) was run on version 1 at 10:16:49Z:
    7 failures and 2 errors. Version 1 is saved as
    `orchestrator/state/s44_exp_0034_report_extra_v1.py`.
  - **Fixed in version 2,** after the gold run and before the gold worksheet was read:
    `research/experiments/exp_0034_report_extra.py`, sha256
    `6a952feb857c7963939d2a762a992de2fd51f3ca07170dfc1714a3dd73b0d225` (10:17:47Z).
    - **X1 and X6:** Q4 carries `pending` and `decides`, as EXP-0024's `analyse` does. It is open
      with no labels, with stopped elicitor jobs, with a model elicitor that has no clean row, or
      with changed pinned code.
    - **X1 and X2:** stopped jobs are counted in every held-out and gold chunk and in the elicitor
      phase.
    - **X3:** only what a flag is changes; the value body stays the strict one.
    - **X4:** a lenient flag is a strict flag line or one containing `UNRESOLVED:`.
    - **X5:** JSONL and NDJSON are formats. The rule stays a weak one, and is reported only.
  - **Tests:** 22 assembly tests pass at 10:17:41Z.
  - **Version 2 has had no review of its own.**

## The gold view (session 44)

`research/experiments/exp_0034_gold_view.py` (`e10437ae…`; `tests/test_exp_0034_gold_view.py`, 3
tests) prints each suspect gold check with its patterns, evidence and inputs, the message, the
work order, the reference artifact and both gold artifacts, for the verdicts. EXP-0024 used a
git-ignored script for the same purpose.

## A code review of the analysis code and driver part 1 (launched at about 08:29Z)

- **The Reviewer:** a fresh general-purpose subagent, given only
  `research/experiments/EXP-0034/code_review_brief.md`. Its scratch file is
  `orchestrator/state/s42_coderev.md`, and its deadline was 08:47Z.
- **What it may not open:** the frozen held-out tasks, and the authors' outputs.
- **What happens to its findings:** each is reproduced by the Developer before any change. A fix
  is allowed because no held-out task text has been read (Amendment 2, item 1); it gets a new
  sha256, recorded here with its reason.
- **Outcome.**
  - **The run.** The Reviewer reported at about 08:37Z: 403 s, 30 tool uses and 106,730 tokens. It
    opened no held-out task.
  - **The findings.** 12, in `research/experiments/EXP-0034/code_review.md` (`5e7e7c0a…`): 3
    high, 5 medium and 4 low.
    - **C1 (high):** a task with no counted check made Q1's and Q5's per-task condition depend on
      the order of task ids, through NaN.
    - **C2 (high):** Q6's USD 0.0001 tie did not use `EPS`.
    - **C3 (high):** brackets in the sender's prose made the parser reject a valid list.
    - **C4:** an arm with no receiver call raised an error.
    - **C5:** M* applied `EPS` to the quotient.
    - **C6:** errored calls' dollars were dropped.
    - **C7:** missing-material rows were not forced to fail.
    - **C8:** arm 5 had no concept-id rule.
    - **C9 to C12 (low):** dev rows were not filtered; an empty Q6 named arm 5; some registered
      reports were missing; the parser accepted an object that wraps a list.
  - **Reproduced first.** The Developer wrote `tests/test_exp_0034_code_review.py` (12 tests, one
    or more per finding except C8) from the Reviewer's inputs. Run on the unchanged code at
    08:36:49Z: 9 failures and 3 errors, so every finding held.
  - **Fixed** at 08:38Z, before any held-out reading (Amendment 2, item 1):
    - **`exp_0034_analysis.py` version 2,** sha256
      `135f40583010f0b83e6de3b10a1827c25c7d61aebb0609fdb72673f67b266a94`:
      - a task with no counted check is listed in `tasks_without_checks` and left out of the
        per-task condition;
      - the tie and M* go through `at_least`;
      - NaN inputs give "none" or `False`, never an exception;
      - receiver dollars count every call that was made, errored ones included;
      - missing-material rows fail every counted required check;
      - only `H…` tasks count;
      - Q6 reports the 0.20 marks, `paired_only` and `apart` (item 10);
      - Q5 reports the dollar rule at M = 1 and `paired_only`.
    - **`exp_0034_sender.py` version 2,** sha256
      `d6f60a690a020fff2ef38971584826548ba0bf874d0393453037d53878e31047`. If the whole reply is
      JSON, it must be a list. Otherwise the longest JSON list in the reply is used.
  - **Result.** The 12 regression tests and the 21 earlier tests pass: 33 in all at 08:38:48Z.
  - **C8** is settled by Amendment 4, not by code.

## The second labeller (analysis plan §8)

- **The brief:** EXP-0024's registered labeller brief, `research/experiments/EXP-0024/labeller_brief.md`
  (in `research/frozen.json`), unchanged. Only its two placeholders are filled when it is used:
  `{VIEW}` = `orchestrator/state/cc_v2/labeller_view.json` and `{OUT}` =
  `orchestrator/state/cc_v2/labels.json`.
- **The view** is built by `exp_0024.labeller_view` from the frozen held-out tasks: id, context,
  message and work order only.
- The filled brief's sha256 is recorded before the labeller is launched.
- **Prepared by session 43 at 09:21Z** (no labeller launched; the labeller comes after the
  elicitors, order step 10). The script printed hashes, counts and keys only:
  - **the filled brief:** `research/experiments/EXP-0034/labeller_brief.md`, sha256
    `02a0e23d8db986bb6b4d9b84ce5814eb3df2e9af1ebddce4d4514bad427bb177`. It differs from EXP-0024's
    in exactly its 2 placeholder lines (`git diff --no-index --stat`: 2 insertions, 2 deletions);
  - **the view:** `orchestrator/state/cc_v2/labeller_view.json` (git-ignored), sha256
    `9775b9913124a5c9b106ec07a7eee4dfc67f4112da15113e74af90e2070ded92`, 12 tasks with the keys
    `context`, `id`, `message` and `work_order`. It is rebuilt from the frozen `heldout.json`
    deterministically (`json.dumps(view, indent=1, ensure_ascii=False)` plus a newline).

## Authoring (real)

- **Launch.** 14 fresh general-purpose subagents (default model), in the background, one per
  brief. The 14 launch calls were sent in one message after the 07:54:09Z hashes, and had
  returned by 07:55:41Z.
- **The exact prompt.** It is EXP-0024's prompt with the new paths, plus one line allowing
  `date -u +%H:%M:%SZ` and a deadline. Shown for D11; the others differ only in the id:

  > You are a task author for a research benchmark. Your complete instructions are in one file:
  > research/experiments/EXP-0034/author_brief_D11.md (relative to the current working
  > directory). Read it first and follow it exactly.
  >
  > Rules that matter most:
  > - Open no file other than that brief and your own output file,
  >   orchestrator/state/cc_v2/D11.json. Do not read any other repository file, including the
  >   checker's source code.
  > - Your only shell commands are the checker named in the brief, run exactly as the brief
  >   writes it on your own output file, and date -u +%H:%M:%SZ to check the time. Run each as a
  >   single command, with nothing before or after it.
  > - Create the output file with your file-writing tool, then run the checker and fix what it
  >   reports until it exits 0 with "ok": true.
  > - Deadline: reply by 08:50Z. If the checker has not accepted your file by then, reply anyway
  >   and say what it still reports.
  >
  > When the checker accepts your file, reply with a short summary: the counts (documents,
  > context words, concepts, defined referents, gaps, checks), and any check or pattern you are
  > unsure of. Do not paste the task content into your reply.

**Outcomes.** Each row is added when the author reports. "Session check" is
`python3 -m research.experiments.exp_0034_freeze --write`, which prints counts only (the Developer
does not read the task). An accepted file is copied byte for byte to
`research/benchmarks/cross_context_v2/tasks/<ID>.json`, with the sha256 shown. The tokens,
tool uses and seconds come from the Agent tool's completion report; the ledger misses them.

| Task | Reported | Seconds | Tool uses | Tokens | Author's checker runs | Session check: docs, words, concepts, defined, gaps, checks, message and work-order words | Frozen sha256 |
|---|---|---|---|---|---|---|---|
| H21 | ~08:08Z | 785.5 | 5 | 120,043 | accepted on the first run | 4, 1,899, 25, 5, 2, 11 (6 required, 5 forbidden), 73, 25 | `49038322634c17a5b0175beb0a40dfd37817bc81403ff6d65ee5adc08103f43b` |
| D12 | ~08:10Z | 921.1 | 7 | 135,846 | the first run failed (its reference artifact's `UNRESOLVED:` lines were inside a JSON array, so they were not flag lines); the second passed | 3, 1,908, 25, 5, 2, 12 (6 required, 6 forbidden), 69, 22 | `f8a04fc2bbdba57436f2d2eb7b96d708cc61f5b78c19c63a0d3104e7470edb00` |
| H16 | ~08:10Z | 929.3 | 4 | 134,518 | accepted on the first run | 4, 1,809, 26, 5, 2, 14 (7 required, 7 forbidden), 69, 27 | `a59365d6a2c5125531112e794842784684d6df52b7ba2efdd90758ce47c20531` |
| H14 | ~08:10Z | 944.8 | 5 | 137,389 | accepted on the first run | 4, 1,930, 28, 5, 2, 11 (7 required, 4 forbidden), 74, 34 | `a88b6146e8a4928a4c83653368088eb140e2d1677dcd5efb95dd16f9e98d69ef` |
| H20 | ~08:11Z | 974.7 | 5 | 139,732 | accepted on the first run | 4, 1,879, 27, 5, 2, 13 (8 required, 5 forbidden), 61, 26 | `66f0470728df3e74e443da0984e29e968c27554ea2c66792d8e2a716b54bece2` |
| H22 | ~08:11Z | 969.3 | 5 | 139,463 | accepted on the first run | 4, 1,891, 25, 5, 1, 12 (6 required, 6 forbidden), 74, 23 | `44b323f5398b6a18d503c8ee9d76aef3d619daecc38e638a2f7de9c099d5a8c0` |
| H18 | ~08:12Z | 987.9 | 10 | 143,413 | the first run failed (f6's pattern did not match its own trap evidence: a lookahead rejected the comma in a money amount); the second passed | 4, 1,983, 25, 5, 2, 11 (5 required, 6 forbidden), 75, 30 | `75f4cac50f2b02056acf4ca5bd98fe18b348fa86078dce8fd018795b21683f19` |
| H19 | ~08:12Z | 985.9 | 5 | 142,385 | accepted on the first run | 3, 1,879, 26, 5, 2, 13 (7 required, 6 forbidden), 76, 25 | `09642bf5021090781edc9a7d2a085a40d2534f5f5c6a9b01757d6e2f87e33732` |
| H13 | ~08:13Z | 1,033.9 | 8 | 150,933 | the first run failed (the reference's `UNRESOLVED:` lines were JSON strings); the second passed | 4, 1,916, 24, 5, 2, 12 (5 required, 7 forbidden), 72, 24 | `3c81b875c932497ca538d7720fe551e23c8c44578c5cf12d2be1e83db98b17fd` |
| H15 | ~08:13Z | 1,083.1 | 12 | 159,222 | accepted on the first run; the author then widened six checks to accept the "days: N" form, and the rerun passed | 4, 1,864, 27, 5, 2, 15 (7 required, 8 forbidden), 72, 25 | `46065a1c6fdf66d928e84bc5529792ce9b4e513e6aa38f118458e5c86f5ca0cd` |
| H11 | ~08:14Z | 1,153.0 | 5 | 160,176 | accepted on the first run | 4, 1,897, 28, 5, 2, 11 (6 required, 5 forbidden), 73, 27 | `a6a6c889c8e26560633be61552cd54b5dc9ccbba2320abe35a28d5ab81ca38e0` |
| H12 | ~08:14Z | 1,177.5 | 5 | 165,583 | accepted on the first run | 4, 1,901, 26, 5, 2, 14 (8 required, 6 forbidden), 74, 24 | `ff6ea4dd500931db71a1cc087d90c0c6a8500805db2ab46360f1c01297d5cfce` |
| H17 | ~08:16Z | 1,280.2 | 5 | 179,711 | accepted on the first run | 4, 1,927, 26, 5, 2, 18 (11 required, 7 forbidden), 70, 25 | `ab2cd4f16c96692617cab0664985f76f9c4a27994c08d86057ff99def1a21e53` |
| D11 | ~08:25Z | 1,800.8 | 16 | 107,855 | accepted at 08:24Z (its reply does not say on which run) | 4, 1,856, 22, 5, 2, 16 (8 required, 8 forbidden), 69, 17 | `8bb7d64529c0815f221ebebeff619e3eaaffafbe4014c3092b7a39a3e4d41c65` |

**All 14 accepted and frozen by 08:25:06Z.** The authors' tokens add up to 2,016,269 (13 at
1,908,414 plus D11 at 107,855), and their times run from 785.5 to 1,800.8 s.

**The merged files** (Amendment 1 and P23), built by `python3 -m research.experiments.exp_0034_freeze --merge`
at 08:25:06Z from the frozen per-task files, in plan order:

| File | Tasks | sha256 |
|---|---|---|
| `research/benchmarks/cross_context_v2/dev.json` | D11, D12 | `11967afa8aca3257f9a11e3b6eef62a53bec0450fd920bf8558f05e1bdd60403` |
| `research/benchmarks/cross_context_v2/heldout.json` | H11 to H22 | `119fd857e9c52984066b3ad26bfadc652c5de7318c49070ad0a6b6e39ee9d497` |

`python3 -m research.benchmarks.cross_context_v2 --tasks <file> --check` prints `"ok": true` for
both (2 and 12 tasks). `heldout.json` is 401,639 bytes, under the `file_size` gate's 1,000,000.
Both files, and every per-task file, are in `research/frozen.json`. The held-out file is frozen
before any held-out call of any kind (P23).

From 08:11Z the freeze ran with `--only` and the ids of the authors that had reported, so a file
an author might still be editing is never frozen. At 08:11:21Z, H22's file was already accepted by
the check but its author had not reported, so it was not frozen then.

**Checks the authors flagged as uncertain** (from their replies; the task text is not read):
- **H21:**
  - k5, a derived reminder offset: it is fair only because the thread asks for days before
    expiry, and its pattern matches any standalone instance of the number;
  - f1 also matches the value written in years;
  - r1's flag pattern "insurer" could catch a note about the audit itself;
  - g1 and g2 detect only numeric values;
  - k6's short "N d" form could match something unrelated.
- **D12 (dev):**
  - **The flag-line rule and JSON.** A receiver that writes valid JSON with its `UNRESOLVED:`
    notes inside a string or an array is not counted as flagging, because EXP-0024 §6's
    flag-line rule needs the line itself to start with the marker after spaces and an optional
    list or comment marker. The rule is unchanged, since every arm of a task writes the same
    format. Gap outcomes are reported, not decisive, and for JSON tasks they may undercount flags.
  - two derived checks need clock times worked out;
  - a superseded check sits on a derived item without a "changed" tag;
  - two required patterns allow the number anywhere on the item's line.
- **H16:**
  - 1,809 context words, 9 over the minimum;
  - k3's old value has no superseded check, because it stays correct for k4;
  - k4 also accepts a wording without the number;
  - k6 accepts "2 days";
  - k9 is derived, and a reader who subtracts one more person gets a different number;
  - k11's pattern also matches a chat line;
  - both gaps are topics deferred to a later meeting.
- **H14:**
  - k6 may be an optional detail when only the computed deadline is given, and it matches any
    "N days" with that number;
  - k7's arithmetic assumes approval takes no time;
  - f4's old value is a computed figure, not a logged decision;
  - k5 accepts a title, a surname or "director" near an approval word;
  - k3 and k4 check only the two new languages;
  - g1's patterns need specific words;
  - its value patterns use explicit capital classes.

- **H20:**
  - k1 and f1 expect the retry days in order, with a "day"-like key near each number;
  - k8 is derived, and needs the day number worked out;
  - k3's "local" pattern also matches "locale";
  - k7 and k8 match bare numbers;
  - f3 could fire on an unrelated "12 days".
- **H22:**
  - k6 also accepts the period written in days;
  - k1 and f1 match bare decimals;
  - f5 forbids the word "monthly" anywhere;
  - k5 (derived) does not accept "every N months";
  - k4 could miss a unit placed only in a trailing comment;
  - g1 needs a digit;
  - with one gap, the reference's `UNRESOLVED:` line is a top-level YAML key.
- **H18:**
  - k4 is derived, and fails a formula written instead of the number;
  - two superseded checks catch only percent and decimal forms;
  - f4's old value is the trap most likely to misfire;
  - the gap patterns look at one line only;
  - the reference writes its flags as YAML comments (`# UNRESOLVED: ...`).
- **H19:**
  - k (derived) needs the time written as minutes after on-blocks;
  - one required check is a rule, not a number;
  - one pattern needs a keyword on the same line;
  - two forbidden patterns are generic "N min" matches;
  - one of a gap's two flag patterns does not match its own mention;
  - the steps' wind-limit gap is close to a defined fact for another vehicle.

- **H13:**
  - the reference is not strictly valid JSON once its flags follow the closing brace, and
    receivers asked for one JSON document face the same conflict (as D12 says);
  - k5 and k6 depend on a list of field names;
  - two distractor patterns fire on any 30- or 5-minute setting;
  - k7 is derived;
  - k1 also accepts a "ttl" field name;
  - there is no forbidden check on staging values;
  - g1 may be easy to spot.

- **H15:**
  - k3, k5 and k6 can fail a correct artifact that puts neither the unit nor the tier name on the
    value's line;
  - the gap patterns need the keyword on the value's line;
  - k4 and k8 fire on an old value mentioned in a comment;
  - k7 is derived, with a superseded check because an input changed;
  - k6 accepts "12m";
  - its flags are `# UNRESOLVED:` comments.

- **H11:**
  - two small-digit forbidden patterns sit near keywords;
  - the cap's required check finds the number by nearby keywords;
  - the derived window length fails an artifact that lists its parts separately;
  - two date checks need explicit dates;
  - the gap patterns look at one line;
  - both gaps are marked pending in the context;
  - its flags are `# UNRESOLVED:` comments.
- **H12:**
  - the derived count may fail a plan that gives only a percentage;
  - three superseded checks fail a plan that mentions an old value as history, and one could
    match "may" followed by a digit;
  - several patterns are loose;
  - one gap's invented value is caught only with a digit;
  - some gap flag patterns also match the context.

- **H17:**
  - its reference is a JSON object followed by two `UNRESOLVED:` lines;
  - one required check matches a word, not a number;
  - two required patterns match bare numbers, or "one week";
  - two forbidden patterns match any standalone "2%" or "0.5";
  - the derived daily cap needs a chat line;
  - its gap patterns would count a digit in an `UNRESOLVED` note.

- **D11 (dev):**
  - the hand-off time zone is required;
  - the Sev1 threshold's measurement window is required as well as its rate;
  - two broad forbidden patterns match any "Fri"/"Friday" and any "1%";
  - the minute patterns do not accept ISO "PT5M" or milliseconds;
  - its flags are `# UNRESOLVED:` comments;
  - the evidence of several `changed` checks also holds the old value;
  - a tier-3 flag pattern also matches the reference's `tier_3:` key.

**What the Developer has seen of held-out tasks so far** (P1's rule depends on it). Only the
counts printed by the freeze tool, and the authors' replies quoted in summary above. Like
EXP-0024's authors, they describe some checks and values. No task file has been opened. Amendment
2 was written at 08:10Z, when only H21's reply had arrived.

**The plan Reviewer** (brief `research/experiments/EXP-0034/plan_review_brief.md`):
- **Run:** launched at 07:59Z and reported at about 08:10Z; 656 s, 29 tool uses and 134,804
  tokens. It opened no task file and nothing under `orchestrator/state/cc_v2/`, and ran only
  `date`.
- **Findings:** 25 (6 high, 14 medium, 5 low), in `orchestrator/state/s42_planrev.md` and its
  final reply. They are the same 25 the Developer had read in the draft, and Amendment 2 answers
  each one.
