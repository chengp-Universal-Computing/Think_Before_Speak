# Review brief: EXP-0034's analysis plan, before any receiver call

You are a Reviewer of a pre-registered analysis plan. A Developer wrote it, and you did not. Your
job is to find what in it is ambiguous, inconsistent, unfair between arms, or open to tuning after
the data are seen. You are not asked to approve it.

## Read

- `research/experiments/EXP-0034/analysis_plan.md`: the plan under review.
- `research/decisions/ADR-0005-cycle3-plan.md`, section 5 (the plan the analysis must follow) and
  its "Review" section, item 3.
- `research/experiments/EXP-0024-cross-context-preregistration.md`, lines 1 to 295 (the
  registration that the plan reuses "as EXP-0024").
- `research/experiments/EXP-0035-rev0002-batch-result.md` (why there is no second scorer).
- `research/experiments/EXP-0034-cross-context-v2-preregistration.md` (the record: what was
  frozen and when).

Do not open anything under `orchestrator/state/cc_v2/` (the task files being authored now), and
no other task file. Use only the Read, Grep and Glob tools. Run no commands.

## Questions

1. **Computability.** Can each decision rule (Q1, Q1s, Q5, Q6, Q4) be computed from recorded
   data with no further choice by the Developer? Name every term that is undefined or has two
   readings. Examples: what is pooled, how missing arms or tasks are handled, which tokens count,
   how M* is computed, and how a tie is decided.
2. **Fidelity to ADR-0005 §5.** List every deviation from its arms, receivers, questions and
   scoring, and say whether the plan states the deviation.
3. **"As EXP-0024".** Where the plan defers to EXP-0024, does EXP-0024's text transfer? It
   speaks of arm 4, G1 and 8 tasks. Name what breaks.
4. **Fairness of Q5 and Q6.** Check the information each arm's sender or writer gets, the length
   caps, the models, and the cost accounting (tokens against dollars, amortisation). Is either
   arm favoured in a way the plan does not state?
5. **Forking paths.** What could a Developer still choose after seeing results, and so change a
   verdict?
6. **Cost.** Do the stated call counts fit the USD 15 cap under the projection's assumptions?
   What happens if the cap is hit mid-phase?

## Report

Write your findings to `orchestrator/state/s42_planrev.md` with the Write tool, rewriting the whole
file each time you add to it. Each finding has: an id (P1, P2, ...), a severity (high: a verdict
could change or cannot be computed; medium: an unstated deviation or an unfairness; low: a
wording issue), the plan's exact words, the problem, and a proposed amendment in one or two
sentences. End your final reply with the same findings, as a JSON list of objects with keys `id`,
`severity`, `quote`, `problem` and `amendment`.

**Deadline: reply by 08:35Z** (check the time with `date -u +%H:%M:%SZ` only if you can; otherwise
keep the report short). If you are not finished by then, reply with what you have.
