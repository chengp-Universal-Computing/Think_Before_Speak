# Review brief: the vNext benchmark infrastructure (topic `vnext-infra`)

**Status: FINAL for the launch by runner session 8** (drafted by runner session 7, 2026-11-06).
Commit under review: `1087174e75b08dc759ee4a251197a4d83638cd46`. The message that starts you gives
the clean copy's path and your deadline. This brief was hashed before you started.

Read `research/review/c05/BRIEF_COMMON_REVIEW_PHASE.md` first; it is binding. Acceptance gate G10's
infrastructure (taskbook `docs/directives/v3.1-cycle05.md` §11, lines 852 to 858: infrastructure may
be built in this cycle; no confirmatory run).

## Under review (at the commit named in your first message)

- The code: `research/benchmarks/selected_fact_set.py` and `research/benchmarks/vnext_harness.py`.
- Their tests: `tests/test_selected_fact_set.py` and `tests/test_vnext_harness.py`.
- What they implement:
  - `research/proposals/CONTEXT_SELECTION_VNEXT.md` §4 to §6;
  - `research/proposals/BENCHMARK_VNEXT_PREREGISTRATION.md` §3, §7, §9 and §10;
  - the modules' own docstrings, which list the choices they make where the proposals are open.

## Checks

- **V1 The tests pass:**
  `python3 -B -m unittest tests.test_selected_fact_set tests.test_vnext_harness`.
- **V2 C/D identity.**
  - Can arms C and D that differ in any fact, or that carry anything the other lacks, pass
    `selected_fact_set.identity` or `vnext_harness.assemble`? Attack it.
  - Can the renderers drop or change a fact while the check still passes?
- **V3 The input domain.** Can any rendered field (the intent, a statement, key, value or question,
  a document id) forge a fact line, a role paragraph or a packet field in either arm? This is the
  lesson of the values 0.2 F1 line forgery (taskbook §5). Is legal input ever silently changed or
  dropped?
- **V4 The frozen intent.** Can text that a selector wrote into the SFS's intent reach any arm when it
  differs from the task's frozen intent?
- **V5 The canonical digest.** Is it independent of fact and source order, and stable? Does the pinned
  example digest reproduce?
- **V6 The seeded assignment.**
  - Is it deterministic across Python versions (no `random`), and balanced as documented?
  - Does `assign --verify --expect` find every tampering, including a whole record under another
    seed?
- **V7 The manifests.** Is every added, missing or changed file found? Are symbolic links, special
  files and unreadable directories refused? Is a forged but self-consistent manifest found through
  `--expect`?
- **V8 Negative controls.** Write at least five mutants of the checks, in a copy in your scratch
  directory. Report which the tests catch.
- **V9 The constraints.** No model calls, no reads of `research/benchmarks/data/`, standard library
  only, deterministic. Does every command line in the docstrings run as written, once its
  placeholders are filled?
