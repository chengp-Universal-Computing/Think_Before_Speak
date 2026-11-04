# EXP-0028: budget cuts misread a second reference, and receivers did not check the closure

- Runner session 31, 2026-11-03, from 22:45:53Z, implementation phase. No model calls. One
  reviewer subagent (see "Independent review").
- Spec: `docs/protocol/tbs-0.2.md` draft 6.
  - §5 closure choice 8.
  - §9 packet choices 9 and 10, which `tbs/packet02.py` numbers 10 and 11.
  - §4.3's known gap.
- Started from a clean tree at `dc39ecb` (session 30's commit).
- **Final state.** Read "Independent review" and "Final results" at the end: they supersede the
  intermediate counts in the middle sections, which are kept as the record of each step.

## Question

ADR-0004 §3 calls a compilation verified when, among other things, "the closure is minimal and
within budget". Session 30's handoff proposed a JavaScript packet verifier, tested against the
shared packet cases (EXP-0027). Before porting, this session asked two questions:
1. Do the shared cases test what a receiver recomputes, or only the digest?
2. Does `load` check the closure at all?

## What was found (probes, `orchestrator/state/s31_probe.py`, on the code at `dc39ecb`)

1. **Every one of EXP-0027's 22 rejects is an edit whose hash was not recomputed.** The packet
   digest alone rejects each of them. So a port that checked only digests would have passed the
   whole file (measured below).
2. **`load` did not check the closure.** With the digest recomputed after the edit, each of these
   loaded:
   - an extra unreachable concept;
   - the concepts out of breadth-first order;
   - `max_concepts: 0` while carrying a concept;
   - `follow: ["no_such_type"]`;
   - `text_refs: "yes"`.

   (Status and resolution edits were already caught, by recomputation.)
3. **A sender defect under budgets.** Thinking through how a receiver would replay the closure
   showed that `close()` lists only the reference that first discovered a concept the budget
   cuts. Step 2 queues a concept once, so a second reference to it had no `left_out` entry, and
   the packet resolved it against its own concepts.
   - `a` and `b` both `depends_on c`, `max_concepts=2`: `b`'s `c` read as `unresolved`
     `not_defined`, and the packet was `needs_clarification` for a concept that is defined.
   - With a shadow: `x`, `s/a` and `s/b` refer to `c`. From `s/a` and `s/b` that is `s/c`, which
     the budget cuts. The packet carries the root `c` (via `x`). Probe output on the old code:

     ```
     ready [([], 'x'), (['s'], 'a'), (['s'], 'b'), ([], 'c')]
     [{'from': 's/a', 'via': 'depends_on', 'target': 'c', 'reason': 'budget'}]
     ...
     {'from': 's/b', 'field': '/relations/0/target', 'via': 'depends_on', 'target': 'c', 'class': 'resolved', 'flags': [], 'resolved_to': 'c'}
     ```

     The receiver is told that `s/b`'s `c` is the root `c` ("The root c"), in a `ready` packet.
     That is the misreading §9 packet choice 1 exists to prevent.
   - **Why the tests missed it.** The packet property test (`tests/test_packet02.py`,
     `GeneratedParity`) has no budgets. Its agreement check would have caught it: a reference to
     a workspace concept that the packet does not carry must be `left_out`. The closure's
     minimality test is also budget-free.
   - **EXP-0024 is not affected.** No EXP-0024 packet uses a budget (measured below).

## Changes

- **`tbs/closure.py`, closure choice 8.** Every followed reference to a concept the budget cut is
  listed.
  - Order: at the cut, the discoverer's entry, then the other references found before the cut;
    a reference found after the cut is listed when it is found.
  - Without a budget nothing changes, because the extra entries are emitted only at a cut.
- **`tbs/packet02.py`, `verify_closure`** (spec packet choice 9), called by `load` after the field
  checks and before the report.
  - It replays §5 over the carried concepts. A reference that matches a `left_out` entry is not
    followed, and its reason must be the one the settings give.
  - A cut concept is never expanded, and admission depends only on what was admitted before it.
    So the replay must give exactly the carried concepts, in their order. That one comparison is
    minimality, reachability and order.
  - Also checked:
    - every `left_out` entry is a reference a carried concept makes (or a primary the budget
      cut);
    - a budget entry needs a budget, and the budgets hold;
    - a concept-count cut leaves exactly `max_concepts` concepts;
    - every import, and every concept it carries, is used;
    - an intent reference to a carried concept names a primary;
    - the settings' types.
  - `build` refuses settings that `load` would reject.
- **Tests.**
  - `tests/test_closure.py`: 1 new test.
  - `tests/test_packet02.py`: `BudgetCuts` (2), `ClosureVerification` (6) and `KnownGaps` (1, an
    expected failure; see below). `GeneratedParity` gained two property tests.
    - `test_generated_with_budgets`: 300 seeded workspaces with concept and character budgets.
      Every packet must load and agree with the workspace, and the test asserts that a cut
      concept referred to twice actually occurs.
    - `test_generated_with_intent_references`: 300 more, with references in the intent.

    The existing test is unchanged; its checks moved into a shared helper.
  - `tests/test_packet_conformance.py` reads the rehashed rejects.
- **Shared cases** (`docs/protocol/conformance/packets-0.2.json`, by
  `python3 -m research.experiments.exp_0028_cases`).
  - **2 new cases.** `budget-cuts-a-concept-two-carried-concepts-refer-to` is the shadow case
    above, and `intent-reference-to-a-context-concept` is the base for the intent check.
  - **23 new rejects marked `rehash`.** After the patch, `hash` is set to `hash_after`, the
    digest of the edited packet. That digest is pinned by `--pin`, so a port needs no digest code
    to apply the edit, and only a recomputed field can reject it.
  - **The driver.** `research/experiments/exp_0027_packet_conformance.py` applies rehashed edits,
    checks `hash_after`, flags a rehashed reject that the digest rejects, and reports a patch that
    does not apply instead of crashing.
  - **Written by hand.** The new cases' `expect` values and every patch were written by hand from
    spec draft 6 before the reference ran on them.

## Results (real commands, real output)

**Hand-written expectations against the reference.**

```
$ python3 -m research.experiments.exp_0027_packet_conformance         # new code, session 30's file
counts: cases 13, expect_equal 13, pinned_equal 13, round_trips 13, rejects 22, rejected 22, accepts 2, accepted 2; mismatches []
$ python3 -m research.experiments.exp_0028_cases                       # first 1 case and 20 rejects
$ python3 -m research.experiments.exp_0027_packet_conformance
counts: cases 14, expect_equal 14, pinned_missing 1, rejects 42, rejected 42, rehashed 20; mismatches: only the 20 unpinned hash_after values
```

- After pinning, a planted fault showed that the `max_concepts` check could be disabled without
  any reject loading, because another check covered the only reject. Two rejects were added
  (`over-max-concepts-with-nothing-cut`, `over-max-chars`).
- The intent check had no shared reject at all. One case and one reject were added for it.
- Each round's hand-written expectations matched on its first run. Final pin:

```
$ python3 -m research.experiments.exp_0027_packet_conformance --pin
counts: cases 15, expect_equal 15, pinned_equal 15, pinned_missing 0, canonical_checked 1, round_trips 15,
        rejects 45, rejected 45, accepts 2, accepted 2, rehashed 23; mismatches []
```

**A digest-only receiver and planted faults** (`python3 -m research.experiments.exp_0028_mutations`,
final run):

```
== 1. a digest-only receiver
session 30 file: {"rejects": 22, "digest_only_rejects": 22, "digest_only_accepts": []}
now: {"rejects": 45, "digest_only_rejects": 22, "digest_only_accepts": 23}
== 2. planted faults
no fault: shared cases 0 mismatches; unit 53 tests, 0 failures, 0 errors
closure choice 8 reverted (dc39ecb): shared cases 2 mismatches; first: ["budget-cuts-a-concept-two-carried-concepts-refer-to: expect differs in ['closure', 'resolution']", 'reject second-cut-reference-dropped-rehashed: the patch does not apply: IndexError: pop index out of range']
  unit 53 tests, 6 failures, 0 errors
packet choice 9 removed: shared cases 14 mismatches; first: ['reject unreachable-concept-carried-rehashed: loaded=True', 'reject concepts-out-of-breadth-first-order-rehashed: loaded=True']
  unit 53 tests, 29 failures, 0 errors
the breadth-first order check disabled: shared cases 2 mismatches
the left_out reason check disabled: shared cases 2 mismatches
the unused left_out entry check disabled: shared cases 1 mismatches
the max_concepts check disabled: shared cases 1 mismatches
the max_chars check disabled: shared cases 1 mismatches
the unused import check disabled: shared cases 1 mismatches
the intent primary check disabled: shared cases 1 mismatches
== 3. EXP-0024 packets under the new check (counts only)
dev.json arm 3: packets 2 load 2 with a budget 0
dev.json arm 3L: packets 2 load 2 with a budget 0
heldout.json arm 3: packets 8 load 8 with a budget 0
heldout.json arm 3L: packets 8 load 8 with a budget 0
```

- On session 30's file, a digest-only receiver is indistinguishable from a full verifier (22 of
  22 rejects). On the new file it accepts 23 of 45.
- Every planted fault, in either module, breaks at least one shared case.
- The unit-test counts are over `tests.test_closure`, `tests.test_packet02` and
  `tests.test_packet_conformance`; a failing subtest counts once.

**EXP-0024 fingerprint** (`python3 -m research.experiments.exp_0024_packet_fingerprint`, after both
changes). The four lines equal those recorded in EXP-0027 for the code at `dc39ecb`: dev arm 3
`7b0144c7…`, arm 3L `1e9e3031…`; held-out arm 3 `167a87f3…`, arm 3L `4a433520…`. No held-out
content was read; the scripts print counts and hashes only.

## A further gap, found by the new intent property test, not fixed

`tests/test_packet02.py` gained `test_generated_with_intent_references`. It builds 300 packets
whose intents refer to workspace concepts (by section path or bare id), package exports and
`ghost`, sometimes under budgets. On its first run, seed 98 failed the agreement check:

```
intent 98: [[s0/s1/c1]], [[c3]]   follow ('related_to',), text_refs False, no depth limit, no budget, pinned mode
carried ['s0/s1/c1', 'c3']; workspace concepts with id c3: ['c3', 's0/c3']
 workspace /relations/1/target depends_on c3@sha256:2448a487… hash_mismatch  s0/c3
 packet    {... 'target': 'c3@sha256:2448a487…', 'class': 'resolved', 'flags': [], 'resolved_to': 'c3'}
```

(`orchestrator/state/s31_probe98.py`.) A minimal case, now an expected failure in
`tests/test_packet02.py` (`KnownGaps`), gave:

```
workspace: [('hash_mismatch', 's/c3')]
packet:    ready [('resolved', 'c3')]
```

- **What happens.** A pinned reference is `hash_mismatch` when the nearest concept with that id
  has another digest.
  - Such a reference is not followed. Closure choice 2 keeps `left_out` for references that
    resolve, so the nearest concept is neither carried nor listed.
  - The receiver's search therefore goes on outward. When the packet carries an outer concept
    with that id whose digest is the pin, it reads `resolved`. The packet can then be `ready`
    where the sender's workspace blocks.
- **Older than this session.** The case has no budget, so closure choice 8 plays no part, and
  `verify_closure` only rejects. Nothing in it was changed this session. The code at `dc39ecb`
  builds the same packet: `orchestrator/state/s31_gap_old.py` loads `tbs/closure.py` and
  `tbs/packet02.py` from that commit and prints `dc39ecb packet ready [('resolved', 'c3')]`.
- **Why the earlier tests missed it.** Their 600 packets (with and without budgets) never had
  this shape. The intent test meets it once in 300.
- **The only class that can flip.** A packet's concepts are a subset of the workspace's. An
  unresolved or ambiguous reference finds no more in the packet, so it still blocks.
- **Not fixed: it needs a protocol choice** (spec §4.3, "A known gap"):
  - carry the mismatched concept as a closure concept at the depth limit;
  - or a `left_out` form that keeps the block, which needs `resolved_to` and `digest`.
- **The property tests pin their counts:** 0, 0 and 1 (seed 98). A fix would make the third one
  fail until its count is updated.
- **EXP-0024 is unaffected.** `research/benchmarks/cross_context_v1` contains no `@sha256:` at
  all (a count, by Grep), so no task has a pinned reference.

## Independent review

One general-purpose subagent, launched at about 23:04Z. It was given the diff, the spec sections
and the resolver, but not this session's conclusions, and was told not to edit files. Its tool
result reported 176,809 subagent tokens, 25 tool uses and 782 s; the ledger does not count
these. It built 7,500 random honest packets, and all of them loaded. It then reported five
problems, each with code that reproduces it:
1. **A false reject from the known gap.** The packet resolves a mismatched pin to an outer
   carried concept. The replay follows it and queues that concept early, so `load` rejects an
   honest packet ("replayed [s/a, x, c, s/m], carried [s/a, x, s/m, c]").
2. **A relation whose type is the string `primary`** was read as a cut primary, so its honest
   packet was rejected.
3. **With only `max_concepts`, a forgery that cut the wrong concept loaded.** Here the
   "forgeries" have their report, status and digest all recomputed.
4. **A forged entry on a reference to a carried concept at the source's own scope** loaded, and
   hid a wrong pin, so the packet read `ready`.
5. **The order and count of entries were not checked.**

It found nothing in its third class: without a budget, `close()`'s output was identical on 1,200
seeded runs, and with `max_concepts` the old `left_out` was always a subsequence of the new one.

**Changes after the review** (all in `tbs/packet02.py`):
1. **§9 packet choice 10** (`_parity_problem`): `build` compares each carried concept's references
   as the packet reads them with how the workspace reads them, and refuses the packet on any
   difference. This handles both symptoms of the known gap (case 1 and seed 98).
   - On the old closure it also refuses the old budget defect: "the receiver would read `s/b`
     depends_on `c` as resolved `c`, where the workspace reads resolved `s/c`".
2. **Cut primaries are told apart by their empty `from`** (case 2), in `verify_closure`,
   `_verified` and `packet_resolution`.
3. **With `max_concepts` alone** (case 3): no budget cut is found before the last carried
   concept is queued, and a cut primary leaves no later primary, and no other concept, carried.
4. **An entry on a reference** that the packet resolves to a carried concept at the source's own
   scope, or through a section path, is rejected (case 4).
5. **Entries are listed once per occurrence**, and those that are not budget cuts in discovery
   order (case 5).

Tests: `ClosureVerification` gained four tests (cases 2 to 5), and `KnownGaps` now checks the
refusal (two tests), keeping the ideal behaviour as an expected failure. The shared file gained 5
rehashed rejects, each hand-written so that only one check catches it: entries out of order, a
repeated entry, a repeated budget entry, a count budget that cut the wrong concept, and an entry
hiding a wrong pin.

## Final results (real output, after the review's fixes)

```
$ python3 -m research.experiments.exp_0027_packet_conformance --pin
counts: cases 15, expect_equal 15, pinned_equal 15, round_trips 15, rejects 50, rejected 50,
        accepts 2, accepted 2, rehashed 28; mismatches []
$ python3 -m research.experiments.exp_0028_mutations
session 30 file: {"rejects": 22, "digest_only_rejects": 22, "digest_only_accepts": []}
now: {"rejects": 50, "digest_only_rejects": 22, "digest_only_accepts": 28}
no fault: shared cases 0 mismatches; unit 61 tests, 0 failures, 0 errors
closure choice 8 reverted (dc39ecb): shared cases 1 mismatches; first: ['crash PacketError: the receiver would read `s/b` depends_on `c` as resolved `c`, where the workspace reads resolved `s/c`; ...']
  unit 61 tests, 1 failures, 7 errors
packet choice 9 removed: shared cases 19 mismatches
  unit 61 tests, 38 failures, 0 errors
the breadth-first order check disabled: shared cases 2 mismatches
the left_out reason check disabled: shared cases 1 mismatches
the unused left_out entry check disabled: shared cases 0 mismatches
the max_concepts check disabled: shared cases 1 mismatches
the max_chars check disabled: shared cases 1 mismatches
the unused import check disabled: shared cases 1 mismatches
the intent primary check disabled: shared cases 1 mismatches
the entry count check disabled: shared cases 1 mismatches
the entry order check disabled: shared cases 1 mismatches
the nearest-scope entry check disabled: shared cases 1 mismatches
the count-budget order check disabled: shared cases 1 mismatches
dev.json arm 3: packets 2 load 2 with a budget 0   (and arm 3L 2 of 2; held-out arm 3 8 of 8, arm 3L 8 of 8)
$ python3 -m research.experiments.exp_0028_defect_rate
closure at dc39ecb, no guard:   {'packets': 300, 'packets with a misreported reference': 8, 'packets ready but misreported': 0, 'references to a workspace concept not carried': 123, 'misreported as unresolved': 8, 'misreported as ambiguous': 1}
closure at dc39ecb, with guard: {'packets': 292, ..., 'packets refused by the parity guard': 8}
closure now, with guard:        {'packets': 300, 'packets with a misreported reference': 0, 'packets ready but misreported': 0, 'references to a workspace concept not carried': 123}
```

- **The unused-entry check is now subsumed** by the per-occurrence count. It is kept because it
  gives the clearer message.
- **The budget defect in random workspaces.** Under budgets, the session 30 closure misreported
  9 references in 8 of 300 packets, all as false blocks (`unresolved` or `ambiguous`). The
  silent misreading of a shadowed concept needs the shape of the hand-built case.
- **EXP-0024.** After these changes, `python3 -m research.experiments.exp_0024_packet_fingerprint`
  printed the four EXP-0027 lines again, and `build` refused none of the 20 packets.

## Limits

- **What a receiver cannot check.** It cannot see that the sender's workspace held nothing more,
  that a reference the packet reads as undefined was undefined there, or how large a cut concept
  was. A sender that drops a `left_out` entry and recomputes everything produces a consistent
  packet that says something else. That is why closure choice 8 is a sender rule that the
  receiver cannot enforce (rejects `second-cut-reference-dropped-rehashed` and
  `left-out-list-emptied-rehashed` are caught only because the carried report then differs).
- **Not independent.** The same session wrote the fix, the check, the cases and the rejects. The
  cases were written after the code.
- **Owner decisions.** Closure choice 8 and packet choice 9 are draft-6 choices for the owner to
  confirm. Without a budget, nothing a sender produces changes.
- **No JavaScript.** No JavaScript was written or run. The JavaScript packet verifier session 30
  proposed is still not built. Its shared cases now test what it would recompute.

## Hashes at the end of session 31 (sha256, via `python3 orchestrator/state/hashes.py`)

- `tbs/closure.py` `de5512e2cecfa5b28b0a23fc9b205ea2f600579fdbc9b73d6ce6e5b9f5185455` and
  `tbs/packet02.py` `66a13d38612aed3cafd42cde43b04170ca92528a179133f765a07b9681fef727`, also
  recorded in EXP-0024's addendum for session 31.
- `docs/protocol/conformance/packets-0.2.json`
  `ef6faaa798506f33bc34fb5f30658fadbe6bb646ff1d5c639bee3883c4824930`.
- Tests:
  - `tests/test_packet02.py` `457946fc6c5c…` (43 tests);
  - `tests/test_closure.py` `c7e08d3a251a…`;
  - `tests/test_packet_conformance.py` `e969e030b2fb…`.
- Scripts:
  - `research/experiments/exp_0027_packet_conformance.py` `04f08ba42115…`;
  - `exp_0028_cases.py` `df17dd8745f5…`;
  - `exp_0028_mutations.py` `d857d713c50b…`;
  - `exp_0028_defect_rate.py` `3e25404d3912…`.
- Unchanged: `tbs/inline.py` `395b97d1…` and `research/experiments/exp_0024_runs.py` `428f9981…`.
