# EXP-0029: a pin that does not match, listed as `left_out` (draft 7, closing draft 6's known gap)

- Runner session 32, 2026-11-03, from 23:31Z, implementation phase. No model calls. One reviewer
  subagent (see "Independent review").
- Spec: `docs/protocol/tbs-0.2.md` draft 7: §4.3 ("A known gap"), §5 closure choice 9, §9 packet
  choices 10 and 11 (`tbs/packet02.py` numbers them 11 and 12).
- Started from a clean tree at `3c32f4b` (session 31's commit).
- **A draft default, for the owner.** ADR-0004 is still "proposed" (line 3), and no owner input
  was found in the repository. The rule below is one of the three fixes draft 6 listed. The owner
  may choose another.

## Question

Draft 6 (EXP-0028) found a receiver-parity gap and only refused it. A pinned reference
`[[c@sha256:…]]` is `hash_mismatch` in the workspace when the nearest `c` visible from it has
another digest. If the packet did not carry that nearest `c`, the receiver's search went on
outward. When the packet carried an outer `c` whose digest is the pin, the receiver read
`resolved`: in drafts 4 and 5 that packet could be `ready`, and draft 6's `build` refused it.

Can the gap be given a faithful form that every receiver can check, without breaking anything that
already works, and without changing EXP-0024's packets?

## The rule chosen (draft 7)

- **Closure choice 9** (`tbs/closure.py`). A reference of a closure concept whose pin is not the
  digest of the workspace concept it finds (that concept not an import) is never followed, as
  before. It is now also listed as `left_out` with a new reason, `hash_mismatch`, whatever
  `follow`, `depth` and the budgets say, in discovery order. Closure choice 1 applies: if the
  closure carries the mismatched concept anyway, the entry is dropped, and the receiver finds that
  concept and recomputes the mismatch itself.
- **Packet choice 11** (`tbs/packet02.py` choice 12, `blocks()`). The resolution report gives the
  reference class `left_out` with that reason, like every `left_out` entry, and it blocks: `status`,
  the markdown's "Clarify before acting" and the parity guard count it with the resolver's
  blocking classes.
- **Receiver check** (`verify_closure`). Such an entry must be on a pinned reference without a
  package, whatever the settings. The existing nearest-scope check applies to it too: the packet
  must not resolve the reference to a concept it carries at the reference's own scope (or, for a
  section-qualified target, at that path).
- **Not checkable by a receiver:** the mismatch itself. A receiver does not hold the mismatched
  concept. The entry is a sender claim that can only make a packet block.

**Why this fix and not the other two** (spec §4.3).
- *Carrying the mismatched concept* would queue a concept the pin says was not meant, with its own
  references. A budget could still cut it, and then its reference needs a blocking entry anyway.
  Reasoning through it (not built or run) also suggested a false reject: if the cut concept's
  reference resolved in the packet to an outer concept with another digest, a replay that follows
  mismatches would queue that outer concept early.
- *A receiver rule* cannot work without sender data: the receiver cannot see that a scope it
  searched was not filled.
- *The entry form* needs no new field (`{from, via, target, reason}` with one more reason value),
  leaves the closure's concepts and their order unchanged, and covers every setting. It does not
  give the receiver `resolved_to` or the digest of the concept it found, which a receiver could not
  check; the rendering does not name that concept.

## Commands and results (all real, this session)

**Unit tests after the change** (`python3 -m unittest tests.test_packet02 tests.test_closure
tests.test_packet_conformance tests.test_cycle1_packets tests.test_cli02`):
- First run, before the tests were updated: 73 tests, 5 failures, 1 expected failure. The failures
  were the expected ones: the parity helper of the three property tests (a `left_out`
  `hash_mismatch` entry was not in the resolver's blocking classes) and two `KnownGaps` tests that
  expected `build` to refuse.
- After the tests were updated (`KnownGaps` replaced by `PinMismatch`, 7 tests; the property tests'
  parity helper accepts the entry, checks it, and counts it; the intent property test now expects
  no refusal): 77 tests, OK.

**EXP-0024 fingerprint** (`python3 -m research.experiments.exp_0024_packet_fingerprint`), run after
the code change:

```
dev.json tasks 2 messages with [[ 0
 arm 3 packets 2 ready 2 sha256 7b0144c7a2299e8cd7e78e1c736a989ab9a3d4454226270744fb7d36bc2aeb5e
 arm 3L packets 2 ready 0 sha256 1e9e3031fa2279167c073e3ce8102d47c95ab0145e19ecb07852712066283842
heldout.json tasks 8 messages with [[ 0
 arm 3 packets 8 ready 8 sha256 167a87f3f0f4ab561a53ac36e39e1e96325145d23b7d5cbe2488610427a0fd4d
 arm 3L packets 8 ready 0 sha256 4a4335207c2acae0be47bcd5accc79e3c936321830c375c18b6050162b6ae98b
```

These are EXP-0027's four lines, unchanged.

**Shared cases before adding any** (`python3 -m research.experiments.exp_0027_packet_conformance`):
15 cases, all 15 hand-written expectations and all 15 pinned blocks equal, 50 of 50 rejects
rejected, 2 of 2 accepts accepted, no mismatches. So no existing shared case changed.

**EXP-0028's checks** (`python3 -m research.experiments.exp_0028_mutations`), on the new code,
before the new shared cases were added: the same results as session 31's. A digest-only receiver
accepts 28 of the 50 rejects; every planted fault breaks at least one shared case, except the
unused-entry check, which the count check subsumes; all 20 EXP-0024 arm-3 and arm-3L packets load,
none with a budget.

Rerun on the final code (after the new cases, the 0.1-mode switch and the review's fixes):
- a digest-only receiver accepts 32 of the 54 rejects: session 31's 28 and the 4 new ones;
- with packet choice 9 removed, 22 shared cases mismatch (19 before): three of the new rejects need
  the replay;
- with the nearest-scope check disabled, 2 mismatch: session 31's reject and
  `pin-mismatch-entry-on-a-carried-target-rehashed`;
- with the reason check disabled, still only session 31's reject loads. The new
  `pin-mismatch-entry-given-a-settings-reason-rehashed` is then caught by the entry order check,
  because its entry, taken as a budget entry, drops out of the discovery order. A probe with that
  fault planted printed `rejected: closure.left_out entries other than budget cuts must be in
  discovery order (spec 5)`. So the reason check fires first on it, but it is not the only check
  that catches it;
- with closure choice 8 reverted to `dc39ecb`, the unit counts rose from 6 failures and 11 errors
  (65 tests) to 11 failures and 21 errors (70 tests). That closure has neither choice 9 nor the
  `list_mismatches` parameter that `compose_01` now passes;
- with packet choice 9 removed, the unit tests give 43 failures (70 tests);
- the unused-entry check is still the one fault no shared case isolates;
- all 20 EXP-0024 packets load.

**New shared cases** (`research/experiments/exp_0029_cases.py`). One case,
`pinned-reference-whose-nearest-target-has-another-digest` (the example of spec §4.3), with its
expectations written by hand from draft 7, and four rehashed rejects:
- `pin-mismatch-entry-dropped-rehashed`: without the entry, `s/a`'s pin reads as the root `c`;
- `pin-mismatch-entry-given-a-settings-reason-rehashed`: the entry, its report line and the
  status rewritten as `not_followed` and `ready`;
- `pin-mismatch-entry-on-an-unpinned-reference-rehashed`;
- `pin-mismatch-entry-on-a-carried-target-rehashed`.

The pin is the digest of the root concept `{"id": "c", "name": "C", "definition": "C."}`, which
the existing case `local-pins-correct-and-wrong` already pins (it resolves there). The comparison
before pinning (`python3 -m research.experiments.exp_0029_cases` then
`python3 -m research.experiments.exp_0027_packet_conformance`) gave 16 of 16 expectations equal
and 54 of 54 rejects rejected; the only mismatches were the four missing `hash_after` digests. So
the hand-written expectations matched on the first run, and
`python3 -m research.experiments.exp_0027_packet_conformance --pin` wrote the block: 16 cases, 54
rejects (32 rehashed), 2 accepts, no mismatches. The file only gained lines (275 insertions, no
deletions).

`tests/test_packet_conformance.py` pins the file's counts, so its shape test failed until the
counts (16, 54, 2; 32 rehashed) and the new reason were added to it.

After the review, a second case was added the same way:
`pinned-reference-whose-nearest-target-has-another-digest-not-followed`, the same workspace with
`follow: []`. Its expectations matched on the first run (17 of 17), and `--pin` wrote it: 17
cases, 54 rejects (32 rehashed), 2 accepts, no mismatches. The file still only gained lines (450
insertions in all).

**Do the new checks catch what they are for?** (`python3 -m research.experiments.exp_0029_mutations`)

```
== 1. session 32's shared rejects
pin-mismatch-entry-dropped-rehashed: digest-only receiver accepts; reference: the resolution report differs from the one recomputed from the packet
pin-mismatch-entry-given-a-settings-reason-rehashed: digest-only receiver accepts; reference: left_out `s/a` depends_on `c@sha256:9ed284fbfd661ded5130e11fc37ed71a7da7e4ace8313aa6a7cd31e438617301` gives reason 'not_followed'; the closure setting
pin-mismatch-entry-on-an-unpinned-reference-rehashed: digest-only receiver accepts; reference: left_out `a` related_to `r` gives reason 'hash_mismatch', which needs a pinned reference without a package
pin-mismatch-entry-on-a-carried-target-rehashed: digest-only receiver accepts; reference: left_out `a` text `b@sha256:0000000000000000000000000000000000000000000000000000000000000000`: the packet carries the concept this names at its neares
== 2. planted faults
no fault: shared cases 0 mismatches; unit 70 tests, 0 failures, 0 errors
closure choice 9 removed: shared cases 1 mismatches; first: ['crash PacketError: the receiver would read `s/a` depends_on `c@sha256:9ed284fbfd661ded5130e11fc37ed71a7da7e4ace8313aa6a7cd31e438617301` as resolved `c`, where the workspace reads hash_mismatch `s/c`, so the packet is not built (spec 4.3; spec 9, packet choice 10)']
  unit 70 tests, 5 failures, 10 errors
packet choice 11 removed: shared cases 1 mismatches; first: ['crash PacketError: the receiver would read `s/a` depends_on `c@sha256:9ed284fbfd661ded5130e11fc37ed71a7da7e4ace8313aa6a7cd31e438617301` as left_out, where the workspace reads hash_mismatch `s/c`, so the packet is not built (spec 4.3; spec 9, packet choice 10)']
  unit 70 tests, 2 failures, 16 errors
the pinned-reference condition disabled: shared cases 1 mismatches; first: ['reject pin-mismatch-entry-on-an-unpinned-reference-rehashed: loaded=True']
the entry accepted only on a followed reference: shared cases 1 mismatches; first: ["crash PacketError: left_out `s/a` depends_on `c@sha256:9ed284fbfd661ded5130e11fc37ed71a7da7e4ace8313aa6a7cd31e438617301` gives reason 'hash_mismatch'; the closure settings give 'not_followed' and there is no budget"]
a receiver that does not know the reason: shared cases 1 mismatches; first: ["crash PacketError: a left_out entry is {from, via, target, reason}: {'from': 's/a', 'via': 'depends_on', 'target': 'c@sha256:9ed284fbfd661ded5130e11fc37ed71a7da7e4ace8313aa6a7cd31e438617301', 'reason': 'hash_mismatch'}"]
== 3. the gap on the property tests' workspaces
generated: {"packets": 300, "packets with a hash_mismatch entry": 37, "hash_mismatch entries": 41, "without the entry: unresolved": 41}; seeds misread: []
budgets: {"packets": 300, "packets with a hash_mismatch entry": 22, "hash_mismatch entries": 24, "without the entry: unresolved": 24}; seeds misread: []
intent references: {"packets": 300, "packets with a hash_mismatch entry": 38, "hash_mismatch entries": 47, "without the entry: unresolved": 46, "without the entry: resolved": 1, "packets drafts 4-5 misread, draft 6 refused": 1}; seeds misread: [98]
```

This is the last run, on the final code. Earlier runs differed in three ways:
- the first run showed 1 unit failure with no fault: the shape test above, before its counts
  were updated;
- the unit count grew from 65 to 70 as tests were added after the review;
- **the first version of the script replayed `test_generated`'s draws wrongly.** It left out the
  shuffle that test draws after each build, so after seed 0 it built other packets. For that test
  it printed 34 packets with an entry, 39 entries, 38 `unresolved` and 1 `hash_mismatch`.
  Session 32's review found this; `after_build` now makes the draw. The other two tests' lines
  are unchanged.

The planted fault "the entry accepted only on a followed reference" was added after the review,
with the shared case under `follow: []`.

What this shows:
- **Each new reject is rejected first by the check it was written for** (the first line of the
  reference's error, above), and a digest-only receiver accepts all four. Disabling the
  pinned-reference check lets exactly its reject load; disabling the nearest-scope check lets its
  reject and session 31's one load. The settings-reason reject is also caught by the order check
  (see EXP-0028's rerun above). Each of
  the four planted faults breaks a shared case and, for the two faults in the sender, the unit
  tests.
- **How often the gap occurs.** On the 900 packets of the three property tests, 97 carry a
  `hash_mismatch` entry (112 entries). Without its entry (draft 6's packet before its guard), each
  such reference reads as `unresolved` (111) or as `resolved` (1, seed 98 of the intent test, the
  case draft 6 refused). So the misreading is rare on these generated workspaces (1 packet in
  900), but the entry changes the class a receiver reads for all 112 references: from "not
  defined in this packet" to "pinned to a digest that the concept it names does not have", which
  is what the workspace says.

**More seeds** (`python3 -m research.experiments.exp_0029_sweep`): the three property tests' draws
and checks on workspace seeds 300 to 3299, which the tests do not use, so 9,000 packets:

```
generated: {"packets": 3000, "left_out hash_mismatch": 408, "hash_mismatch recomputed": 520, "blocking hash_mismatch": 1215, "left_out budget": 0, "left_out depth": 198, "left_out not_followed": 1115}
budgets: {"packets": 3000, "left_out hash_mismatch": 318, "hash_mismatch recomputed": 278, "blocking hash_mismatch": 764, "left_out budget": 416, "left_out depth": 19, "left_out not_followed": 759}
intent references: {"packets": 3000, "left_out hash_mismatch": 362, "hash_mismatch recomputed": 508, "blocking hash_mismatch": 1129, "left_out budget": 266, "left_out depth": 18, "left_out not_followed": 829}
problems: 0
```

`build` refused none, every packet's bytes loaded to the same document, and every carried
reference agreed with the workspace. That covers 1,088 `hash_mismatch` entries and 1,306 local
mismatches the receiver recomputed (counts are per reference, as the tests count them). This is
the run on the final code, with the intent rows in the guard and the replay's draws corrected. The
first run, before the draw fix, gave the same last two lines and also 0 problems.

**The defect-rate script of EXP-0028** (`python3 -m research.experiments.exp_0028_defect_rate`)
printed the same three lines as in EXP-0028, on the new code.

**A side effect in 0.1 mode, found and removed.** The spec text first said that 0.1 mode would lose
the "closure depth 1" note for a mismatched pin at depth 1. A probe
(`orchestrator/state/s32_probe01b.py`, git-ignored) compared `compose_01` with the Cycle 1
`Composer.compose`, on the current closure and on session 31's (`git show 3c32f4b:tbs/closure.py`),
for a correct and a wrong pin from a primary (`a`) and from a depth-1 concept (`b`):

```
correct pin from a: equal to Composer now False, at 3c32f4b False; concepts now ['a', 'b', 'c'], Composer ['a', 'b']
correct pin from b: equal to Composer now True, at 3c32f4b True; concepts now ['a', 'b'], Composer ['a', 'b']
wrong pin from a: equal to Composer now True, at 3c32f4b True; concepts now ['a', 'b'], Composer ['a', 'b']
wrong pin from b: equal to Composer now False, at 3c32f4b True; concepts now ['a', 'b'], Composer ['a', 'b']
```

So choice 9 broke 0.1 mode's match with Cycle 1's composer for a wrong pin at depth 1 (the
composer reads any pinned target as an undefined id). Cycle 1 has no pins, so no Cycle 1 packet
changed, but 0.1 mode exists to reproduce that composer. `close()` now takes
`list_mismatches=False`, which `compose_01` passes, and the same probe then printed `True, at
3c32f4b True` for the last line too; the other three lines were unchanged. The correct pin from a
primary already differed at `3c32f4b`: the 0.2 resolver resolves it, and the closure follows it.
`tests/test_closure.py` (`ZeroOneMode.test_pinned_targets`) holds the four cases.

**Full checks**: see "Final checks" below.

## Independent review

One general-purpose subagent, launched at about 23:48Z with the diff, the spec sections and a list
of things to try to break, but not this session's conclusions. It ran 1,015,603 ms with 73 tool
uses and 227,329 tokens, which the ledger misses. It wrote probes in `orchestrator/state/rev32_*`
(git-ignored) and edited no tracked file. The tree changed while it worked (the 0.1-mode switch),
and it reran its checks on the final `tbs/closure.py`.

**What it tried that found nothing.**
- **A fuzz** of 30,000 cases from a generator heavy in shadowing: 6 scopes, pins to same-id
  concepts at other scopes, wrong and package pins, random settings, budgets, pinned intent
  references and both import modes. Of those, 4,457 packets had 5,887 `hash_mismatch` entries,
  with no refusal by `build`, no rejection by `load` and no concept reference read differently
  from the workspace.
- **Targeted cases.** The example, in-text pins with `text_refs` off, depth 0, a mismatched
  concept reached by another path and then admitted or cut, self-references, intermediate scopes,
  section paths and package pins.
- **Packets without an entry** are identical to those built without the rule (6,851 of 8,000).
- **0.1 mode** matches the Cycle 1 composer for wrong pins.

**What it found, and what this session did** (each reproduced here before acting):
1. **A wrong pin in the intent to a primary the budget cut gave a `ready` packet.** Example:
   `Unit([c])`, `build(u, "see [[c@sha256:000…]]", ["c"], max_concepts=0)`. The intent row read
   `left_out` `budget`, while the workspace reads `hash_mismatch`. It is older than this change:
   draft 5's packet choice 8 matches cut primaries on the target without its pin, and the parity
   guard skipped the intent's rows. In its fuzz: 330 intent rows, 114 packets `ready` while the
   workspace blocks.
   - **Done:** the guard now compares the intent's rows with the workspace's resolution from the
     root, so `build` refuses these packets.
   - **Tested:** `PinMismatch.test_a_wrong_pin_in_the_intent_to_a_cut_primary_is_refused` covers
     its three reproducers, a matching pin (still built, `left_out`) and no budget (blocks).
   - **Not fixed:** a faithful form needs an intent entry in `left_out`, a protocol choice for the
     owner (spec §9 packet choice 11, "Not covered").
   - None of the property tests' intents has a pinned reference, so they are unaffected.
2. **Spurious `cycle` flags.** A packet's cycle graph includes the edges of left-out references as
   the packet resolves them, for every reason, not only `hash_mismatch`. So a packet can flag
   `cycle` where the workspace does not. In its fuzz: 24 flags in 10 packets. Flags do not change
   a class or the status. This is older than draft 7 and **recorded, not fixed**: whether flags
   must agree with the workspace is for the owner (spec §4.3, "Cycle flags", with the reproducer
   and one possible fix).
3. **The "Measured" numbers were not from the property tests' packets** (the replay bug above).
   **Corrected**: 97 packets and 112 entries, not 94 and 110.
4. **Test gaps, closed.**
   - The `pin.package` condition had no test:
     `PinMismatch.test_load_rejects_an_entry_on_a_package_reference`.
   - The guard's `not blocks(e)` had no test:
     `PinMismatch.test_the_guard_refuses_a_blocking_entry_on_a_resolved_reference`.
   - No shared case had the entry under non-default settings, so a receiver that accepted it only
     on a followed reference passed them all. Added the `follow: []` case; the new planted fault
     shows the shared cases now catch that receiver.
5. **Spec wording, fixed.** §5 choice 9 now names section paths in the nearest-scope check. §9
   packet choice 11 gives the in-text wording ("in its text").

It also confirmed that each of the four new rejects is rejected by exactly the check its `why`
names, and that the patches' row indices are right.

## Limits

- The workspaces are the resolver's generator's, not real ones. EXP-0024's tasks have no pinned
  reference, so no benchmark packet exercises the rule.
- A receiver cannot check the mismatch, only that the entry is well placed. Dropping the entry and
  also rewriting the report and the status gives a packet that loads, as does any edit made with
  the digest recomputed: the packet digest is not a signature (spec §2's note on tampering applies).
- The choice is a draft default. ADR-0004 and the spec are unapproved.
- Two related problems stay open, both older than this change and both for the owner: a wrong pin
  in the intent to a primary the budget cut is refused by `build`, not given a faithful form; and
  a packet's `cycle` flags can disagree with the workspace's.
- The same session wrote the rule, the checks and the cases. The independent review is the only
  outside reading, and it was one model run.

## Final checks (on the final tree)

- `python3 -m unittest discover -s tests -t .`: 560 tests, OK, 1 skipped (the opt-in JavaScript
  engine test). No expected failure is left: `KnownGaps` became `PinMismatch`.
- `python3 -m gates check`: all 5 gates passed (`evaluator_integrity`, `no_secrets`, `file_size`,
  `unit_tests` with 560 tests, `benchmark_non_regression` with F1 0.9388, equal to the champion),
  finishing at 00:10:45Z on 2026-11-04, and again after the records were written, finishing at
  00:12:50Z.
- `python3 -m research.experiments.exp_0024_packet_fingerprint`: EXP-0027's four lines, after the
  last code change too.
- `python3 -m research.experiments.exp_0027_packet_conformance`: 17 cases, 54 rejects, 2 accepts,
  no mismatches.
- `python3 -m research.experiments.exp_0028_mutations`, `exp_0029_mutations` and `exp_0029_sweep`:
  as shown above.
- **Hashes** (sha256):
  - `tbs/closure.py` `22b1e411970a65f509b7687aa929de468f2dd868d2dad41df248e4240c744755`;
  - `tbs/packet02.py` `c20476d4da1c6feeccfd6a07aa426f07293e738313b2af9eb1bd04d3d7286026`;
  - `docs/protocol/conformance/packets-0.2.json`
    `5eead81f7f73d2b30179667ce2060aeca6673e41ef67a0dc256ffaeb3b1b6d28`;
  - `tests/test_packet02.py` `8fc7b92bb823…`, `tests/test_closure.py` `fc437b338a34…`,
    `tests/test_packet_conformance.py` `4fb14a88b26d…`;
  - `research/experiments/exp_0029_cases.py` `13a864c1c113…`, `exp_0029_mutations.py`
    `4a2218c1e4f7…`, `exp_0029_sweep.py` `a6b825307a8d…`.
- Unchanged: `tbs/inline.py` `395b97d1…`, `research/experiments/exp_0024_runs.py` `428f9981…`.
