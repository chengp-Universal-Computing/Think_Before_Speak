# EXP-0025: the 0.2 closure (spec §5) reproduces the Cycle 1 composer in 0.1 mode

- Date: 2026-11-03, runner session 27, Cycle 2, implementation phase (from 20:03:46Z).
  Deterministic: no model calls and no subagents.
- What it checks: ADR-0004 §3 requires the Cycle 2 compiler to rebuild Cycle 1's packets
  byte-identically in 0.1 mode (depth 1, every relation type, no in-text references, no budgets).
  `tbs/closure.py` is the new closure. It does not change `tbs/composer.py`, so the runner's 0.1
  path is untouched.
- Code:
  - `tbs/closure.py` `09a3f4d81db5...`;
  - `tests/test_closure.py` `ea50a6d5e3d9...`;
  - `research/experiments/exp_0025.py`, which prints the counts below;
  - the reference order comes from `tbs/resolver.py`'s new `ordered_references()` (`d1f0711f0e41...`).
    It was moved out of `resolve()` with behaviour unchanged.

## Commands and outputs (real)

`python3 -m unittest tests.test_closure` gave `Ran 10 tests ... OK` on the first run. A second
run, after the 0.1 test was tightened to require both note kinds, also passed.

`python3 -m research.experiments.exp_0025`:

```
{
 "generated": 300,
 "equal_json": 300,
 "equal_markdown": 300,
 "notes_undefined": 456,
 "notes_depth": 112,
 "context_concepts": 149,
 "cycle1_packets": 55,
 "cycle1_identical": 55,
 "cycle1_notes": 0
}
```

**Generated workspaces.**
- There were 300 seeded workspaces of 1 to 8 concepts, with random relations of all seven types
  and with undefined and malformed targets. The primaries were random subsets, sometimes with a
  repeat.
- `compose_01` gave the same `ConceptPacket` as `Composer.compose` in all 300: the same JSON
  (hashes included) and the same markdown.
- The packets carried 456 "not defined" notes, 112 "closure depth 1" notes and 149 context
  concepts.

**Saved Cycle 1 sender packets.**
- All 55 valid packets of EXP-0014 to EXP-0019 were rebuilt identically, in JSON, markdown and
  compact form.
- They exercise little: every concept in them is a primary (`paired_handoff.build_packet`), so
  they carry no context concepts and no notes. The generated workspaces carry the depth logic.

**Spec §5 tests** (`tests/test_closure.py`):
- the default follow types, with in-text references followed;
- `not_followed`, `depth` and `budget` entries;
- an undefined target goes to the resolution report;
- imports are recorded whether followed or not;
- a character budget needs a `measure`.

**Minimality.** On 300 random cases (random follow sets, `text_refs`, depth and primaries), the
closure's concepts and depths equal a brute-force breadth-first reachability. No `left_out` entry
names a concept that is in the closure.

## Limits

- **The bootstrap handoff is not rebuilt.** It is the one Cycle 1 packet with a depth note, and
  its workspace is not committed. It stays pinned by `tests/test_cycle1_packets.py` through
  `ConceptPacket.from_json`.
- **Budgets are tested on small hand-made cases only.**
- **No 0.2 packet exists yet** (spec §9), so receiver parity over packets (§4.3) is still
  untested.
- **The six closure choices** recorded in spec §5 (draft 3) are this session's readings of an open
  draft.
