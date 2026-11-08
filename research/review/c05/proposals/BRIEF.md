# Review brief: the context selection proposal and the benchmark preregistration (topic `proposals`)

**Status: FINAL for the launch by runner session 8** (drafted by runner session 7, 2026-11-06).
Commit under review: `1087174e75b08dc759ee4a251197a4d83638cd46`. The message that starts you gives
the clean copy's path and your deadline. This brief was hashed before you started.

Read `research/review/c05/BRIEF_COMMON_REVIEW_PHASE.md` first; it is binding. Acceptance gate G10,
"independently reviewable benchmark preregistration" (taskbook `docs/directives/v3.1-cycle05.md`
§10, §11 and §13, line 959).

## Under review (at the commit named in your first message)

- `research/proposals/CONTEXT_SELECTION_VNEXT.md`.
- `research/proposals/BENCHMARK_VNEXT_PREREGISTRATION.md`, with every dated note in it.
- `research/experiments/C05/session06/sample_size.py`, its output `sample_size.out`, and the record
  of how the preregistration was written, `research/experiments/C05/session06/README.md`.
- The code they cite: `research/benchmarks/selected_fact_set.py` and `vnext_harness.py`. Their own
  review is topic `vnext-infra`; here, check only that the proposals describe them correctly.

## Checks

- **R1 Taskbook §10.** Does the context selection proposal cover the sender architecture, from raw
  intent to recipient-specific rendering? Does it cover the six value statuses (current, historical,
  rejected, superseded, hypothetical, unknown), the EXP-0047 lesson, the four renderings and the
  evaluation principle (lines 718 to 768)?
- **R2 Taskbook §11.** Does the preregistration cover:
  - the four arms, with C and D carrying exactly the same facts;
  - every control of lines 802 to 812, and every metric of lines 824 to 834;
  - the seven preregistration steps of lines 842 to 848;
  - the scope restriction of lines 854 to 858?
  Is its appendix's mapping right?
- **R3 Statistics.**
  - Re-run `python3 -B research/experiments/C05/session06/sample_size.py` and compare its output with
    `sample_size.out` byte for byte.
  - Check the power and sample-size figures independently, for example with an exact noncentral t
    computation of your own.
  - Look for decision rules that could favour one arm.
- **R4 Design validity.**
  - Can the design separate information selection from message formatting (taskbook §17 D)?
  - Look at the ceiling risk, leakage between arms, the frozen intent, arm C\* and the length
    matching. Is anything here a confirmatory run, or a step toward one, that the cycle may not take?
- **R5 Agreement with the code.** Do the names, commands, schemas and hashes in the preregistration's
  §3, §7, §9 and §10, and in its dated notes, match the code at the commit?
- **R6 Governance.** Is nothing in either document presented as approved? Is every choice that
  needs the founder in a list for the founder? Is the status PENDING throughout?
- **R7 Citations.** Is every taskbook line, record line, number and quotation right?
- **G10.** Your judgement, with evidence: is this an independently reviewable benchmark
  preregistration, as taskbook line 959 requires? Answer PASS, FAIL or UNKNOWN, with the blockers if
  not PASS.
