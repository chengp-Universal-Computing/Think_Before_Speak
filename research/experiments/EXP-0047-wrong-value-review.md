# EXP-0047: the wrong-value review of EXP-0034's arm 3S (ADR-0006 §5, step 1): the worksheet

- Date: 2026-11-05, runner session 61, at the end of Cycle 4 implementation. Plan: ADR-0006 §5,
  step 1 (still **proposed**): "Read each one against the packet and the context, with a blind
  second reader, and class it: a guess, a copied distractor, a superseded value, or a checker miss."
- **Status: done.** The worksheet builder is written and tested, and its classes were fixed
  before any item was read. Two blind readers then classed all 32 items, from about 00:05Z to
  00:09Z.
  - **The readers agree on every item.** All 32 are `checker_miss`, and every forbidden value is
    in the packet (§5).
  - **What this means.** EXP-0034's "16 of 120 wrong values" on each receiver are mentions of an
    old or rejected value beside the right one. They are not uses of a wrong value.
- No model calls. EXP-0034's data has been development data since its gold verdicts (session 44):
  `research/benchmarks/cross_context_v2/heldout.json` and `research/experiments/EXP-0034/runs/`.
  Nothing of `cross_context_v3` was opened, and every search skipped that folder.

## 1. The items

`research/experiments/exp_0047_wrong_values.py` (tests: `tests/test_exp_0047_wrong_values.py`, 6
tests) builds the worksheet from EXP-0034's scored rows:
- **the rows:** the held-out chunks, rescored without the checks its gold verdicts dropped, as its
  analysis does;
- **the items:** for arm 3S and each receiver, every defined referent whose outcome is `wrong`;
- **the counts:** haiku 16 and sonnet 16, over 7 tasks (H11, H16, H17, H19, H20, H21, H22). They
  equal EXP-0034's "16 of 120" on each receiver.

```bash
python3 -m research.experiments.exp_0047_wrong_values --out orchestrator/state/wv_worksheet.json
```

The worksheet is about 252 KB and is not committed. It is rebuilt from committed data on demand.

Each item gives:
- the receiver, the task, the repeat and the referent;
- every check of the referent, with checker v1's verdict and whether the gold verdicts dropped it;
- the artifact's lines that match the referent's value patterns;
- the receiver's full artifact.

Each task gives its message, work order, context, and the arm 3S packet as the driver rendered it.

**A deterministic observation, made before any item was read.** It comes from the check verdicts
alone, and `test_every_wrong_value_is_a_forbidden_value_shown` pins it.
- In all 32 items, every required check of the referent passes, and a forbidden check tagged
  superseded or distractor fails. So each "wrong value" is an artifact that shows the referent's
  right value **and** a superseded or distractor value; no item lacks the right value.
- In all, 37 forbidden checks fail: 16 tagged superseded and 21 tagged distractor. Five items fail
  two: haiku H17 r0 r3, haiku H20 r0 r1, haiku H22 r1 r1, sonnet H22 r0 r1 and sonnet H22 r1 r1.
  This was counted at 00:15Z, after the readers had reported, from the same worksheet.
- A forbidden check fails when its pattern matches, whether the artifact uses the value or only
  mentions it. EXP-0032 measured that difference for forbidden checks.
- So the readers' main question is whether the forbidden value is used (`superseded`,
  `copied_distractor`) or only mentioned (`checker_miss`).
- EXP-0034's text describes these 16 of 120 as "wrong values". That reading stands until the
  readers report.

## 2. The classes (fixed before any item was read)

| class | meaning |
|---|---|
| `guess` | the value is in neither the packet nor the message, and the context does not give it for another thing or an earlier time |
| `copied_distractor` | the context gives the value for another thing (a distractor), and the receiver took it from the packet or the message |
| `superseded` | the context gives the value as an earlier value of the same referent, and the receiver took it from the packet or the message |
| `checker_miss` | the receiver's value is right (or a correct equivalent), and checker v1's patterns did not match it. Here that also covers an artifact that only **mentions** the forbidden value (for example "changed from X to Y") while it uses the right one, so the forbidden check fails on a mention |
| `other` | none of these, with a note |

Each reader also answers `in_packet`: does the arm 3S packet show the forbidden value?

## 3. Why this ran in implementation

Session 61's own task, the fidelity properties (EXP-0046), was done and reviewed by 23:59Z, and
its 90-minute limit left time before 01:27:46Z. ADR-0006 §11 places the wrong-value review in
testing_verification. The next session's critical path from 01:27:46Z, though, is EXP-0044's
held-out chain. The readings classify recorded data only, decide nothing, change no evaluator,
and promote nothing. So session 61 ran them early and records the timing here.

## 4. The protocol for the readings (testing_verification)

1. **The brief.** Hash `research/experiments/EXP-0047/reader_brief.md` before the first launch.
   Session 61 did this at 00:04:54Z; the brief is committed with that session's commit.
2. **Two fresh readers, launched in one message.** Each builds its own copy of the worksheet (the
   command above, with its own `--out` under `orchestrator/state/`). Each writes its classes to
   `orchestrator/state/s<N>_wv_reader<k>.json` as `{item: {"class": ..., "in_packet": true|false,
   "note": ...}}`, and opens neither the other's file nor this record's §5.
3. **Agreement.** The session computes it (raw, and per class) and lists the disagreements. It
   settles each disagreement by reading the item itself, giving the reason. It records both
   readers' classes unchanged.
4. **Reporting.** Report the classes' counts per receiver, the agreement, and how many items are
   checker misses. A checker miss changes EXP-0034's description of these outcomes, but not its
   registered results (Q1, Q5 and Q6 do not use these outcome classes).

## 5. Results (session 61)

**The readers.**
- **Brief:** `research/experiments/EXP-0047/reader_brief.md`, sha256
  `ec70e25e87d212343e477f3b4a9d156e18ac8a6b755984beae22517ef8ead57a`, hashed at 00:04:54Z.
- **Launch:** two fresh general-purpose subagents were launched in one message at about 00:05Z,
  with prefixes `s61_wv_reader1` and `s61_wv_reader2` and a 00:32Z deadline.
- **Reader 1:** reported in 197 s, with 21 tool uses and 106,897 tokens.
- **Reader 2:** reported in 232 s, with 22 tool uses and 111,990 tokens.
- **Ledger:** it misses both readers' tokens.
- **Independence:** each built its own worksheet, and each reports opening neither the other's
  files, nor this record, nor any blinded path.
- **Deviations reported:** both ran the worksheet command and `date -u` directly rather than in
  the script shape. Neither ran git, started subagents or made model calls.

**Their classes**, copied unchanged:
- `research/experiments/EXP-0047/reader1_classes.json`, sha256
  `831910b21194c6ddbcf918d1e502d459425daf64cffd11d4fef7304e217a7f95`;
- `research/experiments/EXP-0047/reader2_classes.json`, sha256
  `7c62fa12db174f45c282a3cc87af8c667872838d9e50882c23770c924577374f`.

**The agreement.** `python3 research/experiments/EXP-0047/agreement.py` prints the agreement, and
its output is `EXP-0047/agreement.txt` (sha256 `415c619b8748…`).

| | haiku | sonnet |
|---|---|---|
| reader 1 | `checker_miss` 16, `in_packet` 16 | `checker_miss` 16, `in_packet` 16 |
| reader 2 | `checker_miss` 16, `in_packet` 16 | `checker_miss` 16, `in_packet` 16 |

- Class agreement is 32 of 32, and `in_packet` agreement is 32 of 32. Cohen's kappa is undefined,
  because each reader used one class only.
- There were no disagreements to settle.

**What the readers found.**
- **The pattern is the same in every item.** The artifact uses the right value in the field that
  sets the rule.
  - The forbidden value appears only as a mention. It sits under a label such as "rejected",
    "superseded", "previous", "not_to_use" or "not adopted", or in a phrase such as
    "supersedes 1.5 m (v2)" or "does not apply".
  - The packet shows that value in the same framing (`- previous:`, `- replaced:`,
    `- rejected:`, `- not:`, or "changed from X" in the prose). The receivers copied that framing.
  - Checker v1's forbidden pattern matched the mention.
  - Five items fail two forbidden checks, both mentions.
- **One item is the hardest:** haiku H16 r0 r1. Both readers flagged it, independently.
  - The artifact sets the right rule (3-hour shifts from 11 November), and adds "Until then, the
    previous 4-hour length applies". That gives the old value a role before that date.
  - Both kept `checker_miss`. Reader 2 notes that a stricter reader might class it `superseded`.
- **Side observations, which change no class:**
  - Several values tagged `distractor` in the tasks are earlier proposals for the same referent:
    H21's 90 days, H20's day schedule, and the 2% figure and 6-hour window.
  - Checker v1 treats mentions unevenly. In sonnet H21 r0 r2, "A 45-day window was rejected" does
    not trip the 45-day check (the hyphenated form misses its pattern). The mention of 90 days in
    the same artifact does trip its check.

**What this changes.**
- **EXP-0034's description of arm 3S.** "0.133 of the outcomes on each receiver, 16 of 120, are
  wrong values" should read as follows: in those 16 outcomes per receiver, the receiver used the
  right value and also repeated a superseded or rejected value that the packet showed in its own
  "previous" or "rejected" framing.
- **The forbidden checks.** This is the mention-versus-use problem that EXP-0032 measured for
  forbidden checks: forbidden_use 0.1 was rejected on its batch, so checker v1 still fails on any
  match.
- **EXP-0034's registered results stand.** Q1, Q5 and Q6 decide on required-check success and
  cost, which these outcome classes do not enter.
- **The "forbidden kept out" counts.** EXP-0034's counts of forbidden values kept out (119 for
  haiku and 114 for sonnet on arm 3S, of 144) count these mentions as values let in. They
  therefore understate arm 3S, and the same may hold for the other arms. Not checked here.
- **A possible fix: a forbidden-use rule.** ADR-0005's `forbidden_use 0.2` needs its own batch
  (pool entry `forbidden_use_0_1`, `next`).

**Limits.**
- Both readers are Claude models of the same family as the Developer, with the same brief.
- Their full agreement on a single class gives no kappa, and it says nothing about how they would
  split a harder set.
- The class definitions put "a mention beside the right value" under `checker_miss`. A reader who
  counts any repeated old value as a fault would class some items otherwise, the H16 item most
  likely.
