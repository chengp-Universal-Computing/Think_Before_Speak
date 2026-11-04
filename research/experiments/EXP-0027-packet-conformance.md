# EXP-0027: shared conformance cases for `tbs.packet/0.2`, and the intent gap they found

- Date: 2026-11-03, runner session 30, Cycle 2, implementation phase (session started 22:25Z).
  Deterministic: no model calls and no subagents.
- What it is for: ADR-0004 §3, "verified concept compilation", and spec §10. The packet was
  the one part of the 0.2 protocol with no shared cases a second implementation (the extension's,
  or any other) could be checked against. The cycle report listed this as the gap in that
  deliverable.

## What was built

- `docs/protocol/conformance/packets-0.2.json` (schema `tbs.conformance.packet/0.2`), sha256
  `e3e1778cbdfe…` (final): 13 cases, 22 rejects and 2 accepts.
  - **Inputs.** Each case gives a workspace (concepts, plus packages as name to version, concepts
    and exports) and its build inputs: `intent` and `primary` for `build`, or `message` for
    `compile_message`.
  - **`expect`, written by hand from the spec:**
    - primary;
    - the carried concepts in breadth-first order;
    - imports, as name and carried concepts, or `null` when pinned;
    - the closure field and the resolution report;
    - mentions, open questions and status.
  - **`canonical` and `canonical_concepts`.** Case `one-concept-ready` also gives the exact
    canonical JSON of its packet digest and of its concept, written by hand. The concept
    digest inside the packet string was computed with `hashlib` from the hand-written concept
    string, with no reference code.
  - **`pinned`**, copied from the reference by `--pin` only when every hand-written expectation
    matches:
    - the packet document;
    - the sha256 of its file bytes;
    - its digest;
    - its markdown, with inlining at depths 1 and 2 for one case.
  - **`rejects` and `accepts`** are JSON Patch edits (add, remove, replace, move) of a pinned
    packet.
- `research/experiments/exp_0027_packet_conformance.py` (sha256 `0b53b59fd9de…`): builds every
  case with `tbs/packet02.py`, compares, and with `--pin` writes the pinned blocks.
- `tests/test_packet_conformance.py` (6 tests, sha256 `59054415ed43…`). Its comparisons are
  written out separately from the script's `check`. The receiver-side tests start from the
  pinned packet alone, as a port would.
- `research/experiments/exp_0027_mutations.py`: the reject reasons and the planted faults below.

**Coverage.**
- **Statuses:** `ready` and `needs_clarification`.
- **Classes:** `resolved`, `unresolved`, `ambiguous`, `hash_mismatch` and `left_out`.
- **Reasons and flags:**
  - the reasons `not_defined`, `not_visible`, `not_exported` and `malformed`;
  - the flags `shadowed` and `cycle`;
  - the left-out reasons `not_followed`, `depth` and `budget`, by concept count and by
    characters.
- **Imports:** self-contained and pinned.
- **Mentions** from linker v1, and a choice-1 override.
- **Rendering:** a multi-line intent, aliases, non-string attributes, notes and inlining.

## The gap found while writing the cases (fixed: spec draft 5, §9 packet choice 8)

- **The defect.** Spec §3.2 lists the packet `intent` as a text field where references are
  recognised, but `tbs/packet02.py` never read it.
- **Probe, before any change** (`python3 -c` with `build(u, 'Apply [[ghost]] and [[x]].', ['x'])`):
  output `ready [] []`. The status was `ready`, with an empty resolution and nothing left out.
- **Why it matters.** It breaks ADR-0004 §3's first condition for a verified compilation:
  every reference resolves, or the packet is `needs_clarification` and lists it.
- **The pipeline was affected too.** `compile_message` lost every link the sender had accepted
  as `[[id]]`, because linker v1 takes no token from inside a reference.
- **The fix** (`tbs/packet02.py`, `intent_references`, module docstring item 9):
  - intent references are resolved from the root;
  - one that resolves to a workspace concept is a primary, after the given ones;
  - one that resolves to an imported concept is carried;
  - in the report they come first, with `from` `""` and `field` `/intent`, resolved against the
    packet;
  - one whose target, without its pin, is a primary cut by a budget is `left_out`.
- **A second fix, found by reading the pinned markdown.** In a self-contained packet, a
  `not_exported` reference read "is not exported by its package" even when the package exports
  it and the packet just does not carry it (spec §4.4, item 2, makes the class cover both). It
  now reads "is not exported by its package, or this packet does not carry it".
- **Tests:** `tests/test_packet02.py` gained the class `IntentReferences` (7 tests). The one
  existing call of `packet_resolution` passes the intent.

**What was hand-written before the code, and what was not.**
- **11 of the 13 cases test rules older than this session.** Their expectations were written
  before the reference was run on them:
  - all 12 first-batch cases were written before the first comparison;
  - the 13th, `local-pins-correct-and-wrong`, was written by hand before it was run.
- **Two cases are less independent.** The intent cases, `blocking-references-…` (its first
  entry) and `intent-references`, were written after the fix. They encode the rule this session
  wrote, so they check the code against its author's reading of draft 5, not an independent one.

## Commands and outputs (real)

1. **The first comparison, before pinning:**
   `python3 -m research.experiments.exp_0027_packet_conformance`. Output:

   ```
   "cases": 12, "expect_equal": 12, "pinned_equal": 0, "pinned_missing": 12,
   "canonical_checked": 1, "round_trips": 12, "rejects": 21, "rejected": 21,
   "accepts": 2, "accepted": 2,  "mismatches": []
   ```

   Every hand-written expectation matched on the first run.
2. **The first pin:** `--pin` wrote 12 pinned blocks.
3. **The wording fix (above).** After it, the comparison reported exactly one difference:
   `self-contained-import-and-a-wrong-pin: differs from its pinned block`. Re-pinning cleared it.
4. **The 13th case and the 22nd reject** (`hash-mismatch-digest-forged`).
   - The case was added by `orchestrator/state/s30_add_case.py`, and the reject by
     `s30_add_reject.py`.
   - These are scratch scripts that hold the hand-written data. The data is now in the
     conformance file.
   - The comparison gave `"expect_equal": 13` and `"mismatches": []` on its first run.
   - The final `--pin` printed `"cases": 13, "expect_equal": 13, "pinned_equal": 13,
     "rejects": 22, "rejected": 22, "accepts": 2, "accepted": 2, "mismatches": []`.
5. **Are the checks vacuous?** `python3 -m research.experiments.exp_0027_mutations`.
   - **Reject reasons.** Every reject is rejected for the reason it was written for:
     - the packet hash, for intent, sender, order, depth and mention edits;
     - a concept digest, for a definition change and a forged carried import;
     - the schema, and the field set;
     - `primary must name distinct concepts the packet carries or left out`;
     - the derived status, and the derived open questions;
     - `the resolution report differs from the one recomputed from the packet`, for an emptied
       `left_out` list, a removed intent entry, a left-out entry rewritten as resolved, a
       removed intent reference and a forged `hash_mismatch` digest;
     - a pinned import with no package, or with a stale one;
     - a repeated mention.
   - **Planted faults.** Each of the seven breaks at least one hand-written expectation:

     | Planted fault | Expectations broken |
     |---|---|
     | one resolution class flipped in `expect` | 1 |
     | one status flipped in `expect` | 1 |
     | one character changed in `canonical` | 1 |
     | the intent's references ignored, which is the code before this session | 2 cases |
     | status ignores mentions | 1 |
     | the digest leaves out `notes` | 1 (caught only by the hand-written canonical string) |
     | the `left_out` override dropped | 5 |
6. **Tests:** `python3 -m unittest tests.test_packet_conformance tests.test_packet02` ran 32
   tests, OK. The full suite, `python3 -m unittest discover -s tests -t .`, ran 532 tests, OK, with
   1 skipped (the opt-in JavaScript engine test).

## The registered benchmark is unaffected (EXP-0024)

- `python3 -m research.experiments.exp_0024_packet_fingerprint` prints, for arms 3 and 3L on
  `dev.json` and `heldout.json`, one sha256 over every packet's JSON bytes and markdown.
- It printed identical lines before the change, after the intent fix and after the wording fix.
  The scratch runs were saved in `orchestrator/state/s30_fp_before.txt`, `s30_fp_after.txt` and
  `s30_fp_after2.txt`, and the committed script reproduces them:

  ```
  dev.json tasks 2 messages with [[ 0
   arm 3 packets 2 ready 2 sha256 7b0144c7a2299e8cd7e78e1c736a989ab9a3d4454226270744fb7d36bc2aeb5e
   arm 3L packets 2 ready 0 sha256 1e9e3031fa2279167c073e3ce8102d47c95ab0145e19ecb07852712066283842
  heldout.json tasks 8 messages with [[ 0
   arm 3 packets 8 ready 8 sha256 167a87f3f0f4ab561a53ac36e39e1e96325145d23b7d5cbe2488610427a0fd4d
   arm 3L packets 8 ready 0 sha256 4a4335207c2acae0be47bcd5accc79e3c936321830c375c18b6050162b6ae98b
  ```

- No message contains `[[`. The fingerprints are identical after each change, so neither change
  reaches these packets.
- The script prints no task content. The held-out content stayed unread.
- The change is recorded in the EXP-0024 pre-registration as its terms require.
- **Hashes:**
  - `tbs/packet02.py` is now `12aded22cb033ec78d1b28c4e30b276f8e902f4ead0a7e6b8e1bbaed29e64bff`;
    it was `f72c6c34…`;
  - `tbs/closure.py` `01db5ec3…`, `tbs/inline.py` `395b97d1…` and
    `research/experiments/exp_0024_runs.py` `428f9981…` are unchanged.

## Findings for a JavaScript port (spec §7.3, draft 5)

Pinning the file bytes showed three places where `JSON.stringify` cannot reproduce Python's
output without help:
1. a float `confidence` such as `1.0` or `1e-07`;
2. integer-like attribute keys, which a JavaScript object reorders;
3. Python's `", "` and `": "` separators in the markdown's attribute values.

The cases avoid the first two, and the rendering case includes the third (`- tags: ["x", "y"]`).

## Limits

- **No JavaScript was run.** There is no packet port yet, and `jsc` needs an approval sessions do
  not have. The cases are ready for a port, but none exists.
- **Pinned outputs are regression pins.** Bytes, digests and markdown come from the reference and
  were read against §9, not derived by hand. Only one packet digest has a hand-written canonical
  form.
- **The intent rule is a draft-5 choice made in this session**, for the owner to confirm with the
  other packet choices (spec §9, choice 8). The asymmetry it leaves is in the spec: a reference
  that does not resolve in the workspace is reported as the packet resolves it, for example
  `not_defined` rather than `not_visible`.

## Later change (runner session 31)

- **What session 31 found.** Every one of this record's 22 rejects is caught by the packet digest
  alone, so a port that checked only digests would pass them all (measured: 22 of 22).
- **What it added.** 2 cases and 23 rehashed rejects. `load` now also checks the closure (spec
  draft 6, §9 packet choice 9).
- **The file now** holds 15 cases, 45 rejects and 2 accepts, so the file hash above is superseded.
- **The driver.** `exp_0027_packet_conformance.py` gained rehashed edits (`rehash`, `hash_after`).
- See EXP-0028.
