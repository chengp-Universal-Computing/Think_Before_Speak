# Cycle 01 report: Foundation & Working Prototype

**Status: in progress.** This report covers only the interactive bootstrap
segment that built the prototype and the runner. The 12-hour Cycle 1 window
has not been run: it starts when the owner launches the runner
(`python3 -m orchestrator init && python3 -m orchestrator run`). The runner
will add its own measured record below, between `runner:begin` and
`runner:end` markers, at the cycle boundary.

## 1. Timestamps (bootstrap segment)

- Start: 2026-11-03T04:07:58Z (task received). First repo change 04:09:37Z.
- End of segment: 2026-11-03T04:28:17Z.
- This was one interactive Claude Code session in a cloud sandbox. It cannot
  stay alive for 12 or 48 hours, so it did not attempt to.

## 2. Active and paused time

- Active: the whole segment, about 20 minutes of wall-clock time. No pauses.
- No runner time yet: 0 h active, 0 h paused.

## 3. Commits and push confirmation

Branch `dev/tbs-autonomous-research`, created from `main` at `aca85e1`
(the only existing commit; `main` was not modified).

| Commit | What |
|---|---|
| `4ffbc3d` | CLAUDE.md, directive v3.0 text, README |
| `6d198c5` | TBS core: concept, elicitation, workspace, composer, CLI, v0 control |
| `a962713` | Trusted gates, elicitation benchmark and data |
| `e92365f` | 4x12h runner. Pushed; remote read back as `e92365f` |
| `309ee8c` | Three runner fixes from the smoke test |
| `e386d90` | Closure-depth notes; TBS bootstrap handoff for the runner |
| `2ab3983` | Research records. Pushed; remote read back as `2ab3983` |

This report is committed on top of those; its push is confirmed in the
project thread. No `tbs-cycle-01` tag yet: the runner creates it at the
real cycle boundary and never overwrites one.

## 4. Implemented

- **Concept Representation** (`tbs/concept.py`): typed concepts with relations,
  examples and counterexamples, open questions, validation, meaning-only content hash.
- **Concept Elicitation** (`tbs/elicitation.py`): deterministic detection of vague
  terms, unquantified limits, dangling references, placeholders and undefined
  acronyms, with one clarifying question for each.
- **Concept Workspace** (`tbs/workspace.py`): versioned concepts, append-only history,
  question resolution, atomic save, tamper detection on load.
- **Concept Composer** (`tbs/composer.py`): hash-verified Concept Packets with one-hop
  context, `needs_clarification` until open questions are closed, markdown and JSON forms.
- **CLI**: `python3 -m tbs elicit | add | answer | list | compose | verify`.
- **Runner** (`orchestrator/`): 12 h cycle scheduler on wall-clock time, persistent
  state, single-runner lock, one bounded `claude -p` subprocess at a time, token
  ledger, usage-limit detection and wait, failure backoff, graceful stop and resume,
  downtime recorded as paused time, git checkpoints and tags, cycle-report generation,
  48 h and token-ceiling enforcement, refusal to nest or to use an API key without
  authorization.
- **Trusted Evaluation Gates** (`gates/`): evaluator integrity (pinned hashes), secrets,
  file size, unit tests, benchmark non-regression.
- **TBS in its own development**: runner sessions hand off to each other through TBS
  packets, alternating with prose handoffs so the two can be compared. The first
  runner session starts from `orchestrator/checkpoints/bootstrap_handoff.json`, which
  was built with the TBS CLI.

## 5. Tests

`python3 -m unittest discover -s tests -t .`: **52 tests, all passing**
(core 21, gates 8, git 5, agent subprocess 6, runner 12). `python3 -m gates check`:
all 5 gates pass on the committed tree.

The runner tests drive a simulated clock through a full 48 h run (4 cycles,
checkpoints, tags, reports), a 3 h outage with resume, a 30 h outage that skips
two cycle boundaries, a usage-limit pause, failure backoff, failed-gate candidates,
token-budget stop, stop flag, safety refusals and TBS handoff validation.

## 6. Experiments

- **EXP-0001** (elicitor v1 vs frozen v0 control): dev F1 0.824 to 0.939; holdout F1
  0.815 to 0.963. See `research/experiments/EXP-0001-elicitor-rules.md`.
- **EXP-0002** (runner smoke test through the real entry point, with a stand-in agent
  so no tokens were spent): passing work committed and pushed with read-back; an agent
  edit to `gates/gates.py` was rejected and preserved on a candidate branch; 3 bugs
  found and fixed.
- **Dogfooding**: composing the bootstrap handoff with TBS showed the Composer silently
  dropped a two-hop dependency. It now reports what it leaves out.

## 7. Verified improvements

- Runner: the three smoke-test bugs are fixed and covered by regression tests.
- Composer: no longer drops out-of-closure dependencies silently (test added).
- Elicitor v1 over v0: measured gain, but only on data written by the same agent.
  Treat it as **supported, not independently verified**.

## 8. Failed or unconfirmed hypotheses

- None tested to failure yet. H-0001 to H-0005 (`research/hypotheses/`) are untested.
  In particular, **there is no evidence yet that TBS handoffs beat prose handoffs.**
- Known elicitor misses: unnamed groups ("the team"), goals with no success criterion
  ("improve"), subjective qualities ("personal").

## 9. Token usage

- Runner ledger: 0 tokens (no runner sessions yet; the smoke test used a stand-in agent).
- This interactive session's own usage is not visible to the session and is not
  recorded. Starting with the runner, every session's CLI-reported usage goes to
  `orchestrator/token_ledger/ledger.jsonl`.

## 10. Next priorities (rest of Cycle 1, then Cycle 2)

1. Owner: run one supervised session (`python3 -m orchestrator run --max-sessions 1`),
   review the permission settings in `orchestrator/runner.py`, then start the full run.
2. Paired handoff benchmark (prose vs TBS packet, fresh `claude -p` receiver,
   deterministic scoring, at least 10 tasks per arm).
3. Independently labelled elicitation set (separate reviewer session), re-pinned by a human.
4. Model-backed elicitor compared against the deterministic baseline.
5. Cycle 2: concept references, dependency resolution, lexical scope, context closure,
   recursive inlining, portable packages, then the Chrome MV3 extension.

## Runner session 1 (2026-11-03): paired handoff benchmark v1

- Built `research/benchmarks/paired_handoff.py` and a 12-task set (67 questions, 12 with
  gold UNKNOWN). Arms: prose, TBS markdown, TBS JSON. The receiver is a fresh `claude -p` with
  no tools in an empty directory. Scoring is deterministic, and a parity check makes sure
  every gold fact appears in every arm. 14 new tests, 66 in total, all passing. All 5 gates pass.
- EXP-0003 (108 real receiver calls, `claude-opus-5-5`, 525 s): **100% accuracy and 0
  fabrications in every arm**, so v1 sits at a ceiling and cannot test H-0001. The TBS markdown
  packet used 13% more input tokens than prose, and the JSON packet 61% more. TBS markdown
  receivers asked fewer clarifying questions (fewer on 8 of 12 tasks, more on 1). Nothing says
  which questions were needed, so this is not evidence for H-0002.
- Next: harder v2 tasks with a gold-scored clarification metric and a weaker-receiver
  condition, written by a separate session and re-pinned by a human.

## Runner session 2 (2026-11-03): paired handoff benchmark v2

- Added task schema 0.2 to the benchmark:
  - question kinds (superseded, distractor, combine, unknown, direct), with accuracy reported per kind;
  - `trap_evidence`, which is parity-checked so the packet cannot drop traps;
  - a fixed menu of clarifying questions scored by id against gold required asks (precision, recall, missed, unneeded) and a paired sign test on clarification errors;
  - a structural validator.

  The v1 path is unchanged. There are 8 new tests, 74 in total, all passing, and all 5 gates pass.
- Two fresh subagents wrote `paired_handoff_tasks_v2.json` (10 tasks: chat threads of 300 to
  500 words, 85 questions, 60 clarification candidates). The tasks were frozen before any
  receiver call.
- EXP-0004 made 120 real calls: opus and haiku, 3 arms, 2 repeats. **Answer accuracy is at a
  ceiling again for both models**, with a single miss by haiku + tbs_json. Against clarification
  gold, tbs_md missed fewer required asks than prose (opus 6 vs 7, haiku 13 vs 17) and no arm
  asked an unneeded question. The sign tests are not significant (p=0.63 and p=0.45), and the
  misses cluster on gold items the authors labelled by judgment. With conversation-style
  prose, tbs_md input tokens were 2.5% lower than prose, but this is confounded by distillation.
  H-0001 is inconclusive and H-0002 directional only. Details:
  `research/experiments/EXP-0004-paired-handoff-v2.md`.

## Risks

- Agent permissions: `acceptEdits` with an allow-list. Shell access through
  `python3` means the deny rules are not a hard sandbox. The integrity gate is the
  real control on evaluator changes; run inside a container if possible.
- Usage-limit detection is pattern-based and untested against real CLI limit messages.
- The alternating tbs/nl handoff log is observational. Tasks differ between sessions,
  so it cannot show causation.
- Benchmark data is small and written by the same agent as the code it tests.
