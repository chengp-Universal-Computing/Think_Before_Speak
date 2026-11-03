# EXP-0023: verifying the TBS 0.2 resolver (spec §4) and the 0.2 concept digest (spec §7.2)

- Date: 2026-11-03, runner session 26, Cycle 2, research_planning phase (19:14Z to 19:35Z).
- Why: spec §10 asks for these resolver tests:
  - one test per class and flag;
  - a seeded generator whose sender-side and receiver-side reports are equal.

  The resolver is also the first 0.2 component that gives Cycle 1 data a meaning 0.1 did not
  compute, so it is measured on the committed Cycle 1 packets.
- Kind: deterministic verification. There are no model calls, no experiment calls, no subagents
  and no comparison between arms, so there is no pre-registration.
- Code:
  - `tbs/canonical.py` and `tbs/resolver.py`;
  - `tests/test_resolver.py`, with the generator, the oracle and the Cycle 1 checks;
  - `research/experiments/exp_0023.py`, with the coverage, corpus and planted-fault report;
  - `tests/test_exp_0023.py`, which keeps every planted fault caught;
  - the shared cases `docs/protocol/conformance/digests-0.2.json` and
    `docs/protocol/conformance/resolver-0.2.json`.

## Method

1. **Oracle.**
   - `tests/test_resolver.py::oracle` reads spec §4.2 independently. It scans every definition
     by brute force instead of using an index, and finds strongly connected components by
     pairwise reachability instead of Tarjan's algorithm.
   - It shares the reference parser (`tbs/references.py`, checked against 46 hand-written cases in
     session 25) and `concept_digest` (checked below) with the resolver.
2. **Generator.** `generate(seed)` builds a random workspace with the following, for seeds 0 to
   399:
   - sections up to two deep;
   - ids drawn from 5 names, so that the same name recurs, which makes shadowing and hidden
     definitions;
   - 0 to 2 packages with random exports, each imported with probability 0.8;
   - relations, `depends_on` with probability 0.55;
   - in-text references, some inside code spans;
   - malformed targets and text;
   - pins: correct, wrong in the last hex digit only, or all zero.

   A concept pins only concepts built before it, so every correct pin is well defined.
3. **Receiver.** The workspace is serialised to JSON bytes, loaded back, its concepts shuffled,
   and resolved again. Packets do not exist yet, so this is the receiver side until §4.3 is
   built.
4. **Planted faults.** Eight variants each break one rule. A fault is caught when at least one
   seed's report differs from the oracle.
5. **Cycle 1 corpus.**
   - The 56 committed packets the repository can rebuild (the same set as session 25).
   - Each packet's own concepts are resolved at scope `[]`.
   - The non-resolved references are compared, as a multiset, with the packet's 0.1 notes
     ("not defined in the workspace" and "not included (closure depth 1)").

## Commands and outputs

`python3 research/experiments/exp_0023.py` (after the fix below), verbatim:

```
generator: 400 workspaces, 2331 concepts, 7094 entries, 0.337 s
coverage: {'ambiguous': 257, 'cycles': 13, 'flag:cycle': 38, 'flag:shadowed': 276, 'hash_mismatch': 555, 'lints': 576, 'reason:malformed': 374, 'reason:not_defined': 1797, 'reason:not_exported': 562, 'reason:not_imported': 933, 'reason:not_visible': 508, 'resolved': 2108, 'unresolved': 4174}
cycle1 cycle: ['go-no-go', 'rollback-triggers'] | intent: Write the us-east invoices-db Postgres 12 to 16 cutover runbook as mar
cycle1 cycle: ['paging-ack-timeout', 'paging-routing'] | intent: Write four production artifacts from this thread, in order: (1) herald
cycle1: {'packets': 56, 'concepts': 596, 'resolved': 287, 'unresolved': 1, 'ambiguous': 0, 'hash_mismatch': 0, 'shadowed': 0, 'cycle': 4, 'cycles': 2, 'lints': 0, 'notes': 1}
mutant 'search inward instead of outward': 143 of 400 seeds differ from the oracle
mutant 'never flag shadowed': 143 of 400 seeds differ from the oracle
mutant 'ignore pins': 274 of 400 seeds differ from the oracle
mutant 'one hidden definition reads ambiguous': 223 of 400 seeds differ from the oracle
mutant 'unqualified falls back to imports (D1 off)': 31 of 400 seeds differ from the oracle
mutant 'skip the export check': 126 of 400 seeds differ from the oracle
mutant 'compare 16 hex digits only': 134 of 400 seeds differ from the oracle
mutant 'cycle flag on depends_on only': 8 of 400 seeds differ from the oracle
```

**A gap found and closed.**
- **The first run.** It came from the same code in a scratch copy,
  `orchestrator/state/s26_resolver_stats.py`. Its generator's wrong pins were all zero, and it
  printed `mutant 'compare 16 hex digits only': 0 of 400 seeds differ from the oracle`. So a
  resolver that compared pins on 16 hex digits, as the 0.1 hash does, would have passed every
  test.
- **The fix.** The generator now also writes near-miss pins: the correct digest with its last hex
  digit changed. `test_pins` checks two such pins directly.
- **The second run** caught all eight faults, as above.
- **It is not a change of acceptance criteria.** The tests got stricter, and the resolver's code
  did not change.

The 0.2 digest's own check is in `tests/test_resolver.py`, and it runs on every committed Cycle 1
concept, all 596. Dropping `scope` and `aliases` and cutting the digest to 16 hex digits gives back
each concept's 0.1 `hash`.

`python3 orchestrator/state/s26_digest_corpus.py` checks the hand-written canonical strings. It
printed `canonical MATCH` and `impl MATCH` for all 10 digest cases on the first run, and `rejected`
for all 6 rejects. The 10 hand-written resolver cases (50 entries) passed on their first run
(`tests.test_resolver.ConformanceCorpusTests`).

**Suite and gates.**
- `python3 -m unittest discover -s tests -t .` printed `Ran 389 tests in 53.727s` and `OK`. That is
  355 before this session plus 34 new: 32 in `tests/test_resolver.py` and 2 in
  `tests/test_exp_0023.py`.
- `python3 -m gates check` passed all 5 gates.
- The elicitation benchmark is unchanged at F1 0.9388, the champion.

## Results

1. **The resolver agrees with the oracle on all 400 workspaces.** The receiver rebuilt from bytes
   in shuffled order gets the identical report on all 400. Every class, reason and flag occurs.
2. **Every planted fault is caught**, by 8 to 274 seeds each. The weakest are the `cycle` flag on
   non-`depends_on` references (8 seeds) and D1 fallback (31 seeds). Both also have class tests.
3. **Cycle 1.**
   - 287 of 288 relation targets resolve.
   - The one that does not is the corpus's only 0.1 note:
     ``context `paired-handoff-benchmark` depends_on `runner-handoff-log`, not included (closure
     depth 1)`` in the bootstrap handoff. The non-resolved references equal the 0.1 notes
     exactly, as a multiset, in all 56 packets.
   - There is no ambiguity, no shadowing, no pin and no lint.
   - Two sender packets hold a two-way `depends_on` pair each, which 0.1 never reported:
     `go-no-go` and `rollback-triggers` in a Postgres-cutover packet, and `paging-ack-timeout` and
     `paging-routing` in a paging packet.
   - A third packet with the same `go-no-go` and `rollback-triggers` pair uses `measured_by` one
     way only, and is correctly not a cycle.

## Limits

- Receiver parity is checked on units, not packets. §4.3 (`left_out`, closure-relative reports)
  needs the closure (§5), which is not built.
- **The generator.**
  - It makes few cycles: 13 in 400 workspaces, carrying 38 flags.
  - Its package concepts have no relations of their own.
  - Its text references are only in `definition`.

  The class tests and the shared cases cover the other text fields and the cycle rules. Tarjan's
  algorithm is also checked against brute force on 400 random graphs, and on a 20,000-node cycle
  that would exceed Python's recursion limit.
- **What the oracle shares with the resolver.** It uses the same parser and digest function, so a
  fault in those would not show here. They are checked separately: the 46 parser cases; the 0.1
  hash on 596 concepts; and 10 canonical strings written by hand.
- **JavaScript.** No JavaScript ran, because sessions cannot run it. The shared cases are written
  for a port, but no port exists yet.
- **Choices.** The resolver's choices in spec §4.4 are this session's readings of an open draft,
  for the owner to confirm or overrule.
