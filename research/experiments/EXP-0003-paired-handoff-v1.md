# EXP-0003: Paired handoff benchmark v1 (prose vs TBS packet)

- Date: 2026-11-03, runner session 1 of Cycle 1.
- Tests: H-0001 (accuracy), H-0002 (clarification overhead), partly H-0003 (tokens).
- Code: `research/benchmarks/paired_handoff.py`; tasks: `research/benchmarks/paired_handoff_tasks_v1.json`.
- Raw data: `EXP-0003/run1.json` (rows, per-question answers, summary), `EXP-0003/run1.log`,
  `EXP-0003/smoke.json` (one-task smoke run before the full run).

## Design

- 12 development tasks, 67 questions. Each task has one question whose answer the handoff
  does **not** contain (gold `UNKNOWN`); a guess there counts as a fabrication.
- Three arms per task: `prose`, `tbs_md` (packet markdown, as runner sessions receive it),
  `tbs_json` (canonical packet JSON). Packets are built with the real Workspace and Composer.
- **Parity check** before any model call: every gold fact's evidence string must appear in
  every arm. Result: `parity_ok: true` for all 12 tasks and all 3 arms.
- Receiver: a fresh `claude -p` per call, `--tools ""`, own `--system-prompt`, no session
  persistence, no MCP, run in an empty temp dir (no repo or CLAUDE.md). Prompt text identical
  across arms except the handoff body (unit-tested). Arm order rotates per task.
- Scoring is deterministic (numbers, single options, option sets, UNKNOWN). No LLM judge.
- 3 repeats, so 36 runs per arm, 108 calls total.

## Command

```
python3 -m research.benchmarks.paired_handoff --receiver claude --arms prose,tbs_md,tbs_json \
    --repeats 3 --out research/experiments/EXP-0003/run1.json
```

Exit code 0, wall time 525.3 s. Receiver model reported by the CLI: `claude-opus-5-5` for every call.

## Results (real output, `run1.json`)

| Arm | Accuracy | Known-fact acc. | Fabrication rate | Parse failures | Handoff chars | Input tokens (mean) | Output tokens (mean) | Seconds (mean) | Clarifying Qs (mean) | Cost (USD, CLI-reported, total) |
|---|---|---|---|---|---|---|---|---|---|---|
| prose | 1.000 | 1.000 | 0.000 | 0 | 368.8 | 1184.8 | 269.5 | 4.90 | 5.03 | 0.3703 |
| tbs_md | 1.000 | 1.000 | 0.000 | 0 | 718.4 | 1344.1 | 230.5 | 4.60 | 4.08 | 0.3569 |
| tbs_json | 1.000 | 1.000 | 0.000 | 0 | 2078.8 | 1909.2 | 306.7 | 5.09 | 5.36 | 0.4774 |

Paired accuracy: `tbs_md` vs `prose` 0 wins / 0 losses / 36 ties; `tbs_json` vs `prose` the same.

Clarifying questions, summed per task over 3 repeats: `tbs_md` asked fewer than `prose` on
8 tasks, more on 1, the same on 3 (exact sign test p = 0.039). Per run: fewer 18, more 4,
same 14.

## Interpretation

1. **H-0001 not supported and not refuted: the benchmark hit a ceiling.** With short handoffs
   and identical facts, the receiver answers every question correctly from either form and
   never fabricates. v1 cannot tell the arms apart on accuracy.
2. **Cost:** the markdown packet uses about 13% more input tokens than prose (1344 vs 1185) and
   about 2x the characters; the JSON packet uses 61% more input tokens. At equal accuracy,
   prose is the cheaper handoff on this task set. JSON is the worst arm on every cost metric.
3. **Clarifying questions:** `tbs_md` receivers asked fewer clarifying questions. There is no
   gold for which questions were necessary, so fewer is **not** shown to be better (a receiver
   that asks about the unstated burst limit is behaving correctly). Treat this as an
   observation that motivates a gold-scored clarification metric, not as support for H-0002.
4. Same-author caveat: tasks, both arms and gold were written by the agent that wrote the
   Composer. The task file is not yet protected data.

## What would make v2 informative (decided before seeing v2 results)

- Longer handoffs (multi-paragraph, conversation-like) with superseded decisions, distractor
  facts and facts that require combining two statements, while keeping the parity check.
- Gold for clarification: per task, the set of questions that *should* be asked (the UNKNOWN
  items), scored deterministically by question id, so clarification overhead has a meaning.
- A weaker or cheaper receiver (e.g. `--model haiku`) as a second condition, since a strong
  receiver may mask form effects.
- Tasks authored by a separate session, then moved into `research/benchmarks/data/` and
  re-pinned by a human.
