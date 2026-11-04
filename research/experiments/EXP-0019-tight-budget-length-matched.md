# EXP-0019: Under a tight budget, does a packet carry more values than a note, beyond its rendered length? (H-0007)

- Date: 2026-11-03, runner session 10 of Cycle 1. This is a confirmatory test on fresh sender
  calls of a lead that EXP-0018's exploratory analysis produced. It uses the same dev task, so a
  positive result needs fresh tasks before any claim.
- Why: at 150 words for 49 values, haiku packets carried 30, 32, 33 and 33 scored values against
  30, 30, 30 and 30 for haiku notes (EXP-0018). Sender pairs were packet 4, note 1, tie 3, which
  is not a registered signal. But the rendering adds 21 to 50% to a packet's content words, so
  the packet's receiver gets more words. Two questions follow:
  - does the direction replicate on fresh senders?
  - is it structure, or only length?
- Code: `research/experiments/exp_0019.py`, which reuses EXP-0018's prompts, handoff builder and
  fidelity, and `exp_0015`'s call runner.

## Pre-registration (written 2026-11-03T14:10Z, before any EXP-0019 sender output existed)

**Task.** The frozen EXP-0018 merged task, `research/benchmarks/multi_artifact_pilot/tasks.json`,
sha256 `f5c642c9d1647561db32728e775a63daf9dcdda5cffd1e8ccbe53bd1d3a3c439`, unchanged.

**Senders.** **haiku** only: opus carried 0.993 of the values at 150 words in both forms, so it
has no headroom. Each sender is one fresh isolated `claude -p` call (no tools, an empty
temporary cwd) with `blind_sender.SENDER_SYSTEM` and `blind_sender.sender_prompt`. There are
three arms of **12 senders** each, 36 in all:
- **`nl150`**: a note with EXP-0015's 150-word brief.
- **`tbs150`**: a packet with the same brief (150 content words).
- **`nl208`**: a note at 208 words, the **length-matched control**. 208 is the mean rendered
  length of EXP-0018's four haiku packets at 150 content words (207.75), rounded up. A test
  checks that the brief differs from `nl150`'s only in the number.

A CLI error or timeout is retried once, and a written reply is final.

**Fidelity.** EXP-0018's measure, unchanged (`exp_0018.build_handoff`): the 37 scored values,
packets on `scrub_hashes(render_markdown)`, and a value counts if it matches the text as written
or its normalised form.

**Validity is separate from content** (the EXP-0018 lesson). A packet that cannot be parsed or
rendered is counted in a reported validity rate. It is left out of the content comparison and
is not scored as 0 values.

**Rules.** Each rule compares the valid handoffs' carried counts with a one-sided Monte Carlo
permutation test on the difference of means: 20,000 permutations, seed 19, p = (hits + 1) /
20,001, alpha 0.05.
1. **Replication**: `tbs150` carries more than `nl150`.
2. **Structure beyond length**: `tbs150` carries more than `nl208`.

What a result means:
- **Both pass**: H-0007 is supported on this task. The next step is fresh tasks, before any claim
  about packets.
- **Rule 1 passes and rule 2 fails**: the direction replicates, but a note given the packet's
  rendered length does as well. H-0007 is not supported, and H-0001's last lead is length, not
  structure.
- **Rule 1 fails**: the EXP-0018 direction does not replicate, and H-0007 is not supported.

Reported, not decisive:
- `nl208` against `nl150` (does length alone help);
- rendered words, content words and over-budget counts per arm;
- values lost, by check;
- the validity count;
- cost.

No receivers: in EXP-0018, receivers stated 98% of carried values and 7 to 10% of lost ones, so
sender fidelity is the measure H-0007 is about.

**Registered code** (sha256 at 14:10Z, while no EXP-0019 output existed):

| File | sha256 prefix |
|---|---|
| `research/experiments/exp_0019.py` | `631a1b917708` |
| `tests/test_exp_0019.py` | `5b1af082f2dc` (3 tests) |
| `research/experiments/exp_0018.py` | `0e9234cdbc44` (unchanged since EXP-0018) |
| `research/benchmarks/blind_sender.py` | `4d00afd4190d` (unchanged) |

## Runs (real)

- Senders: `python3 -m research.experiments.exp_0019 senders --sha256 f5c642c9...`
  - Ran 14:11:01Z to 14:14:01Z (180.0 s).
  - 36 calls, 0 errors, 0 retries, $0.26 (`EXP-0019/senders.json`).
  - The CLI reported `claude-haiku-5-5`.
- Analysis: `python3 -m research.experiments.exp_0019 analyze --sha256 f5c642c9...` wrote
  `EXP-0019/analysis.json`.

## Results (real output of `exp_0019 analyze`)

| Arm | Valid | Carried values: mean (sd, range) | Share | Content words: mean (range) | Rendered words: mean (range) | Over budget |
|---|---|---|---|---|---|---|
| `nl150` | 12 / 12 | 29.25 (1.60, 26 to 31) | 0.791 | 149.3 (134 to 163) | 149.3 | 5 |
| `tbs150` | 12 / 12 | **32.50** (2.02, 29 to 35) | 0.878 | 149.5 (144 to 157) | **196.7** (178 to 251) | 2 |
| `nl208` | 12 / 12 | **32.83** (1.40, 31 to 36) | 0.887 | 204.8 (187 to 214) | 204.8 | 4 |

- **Rule 1 (replication), packet at 150 > note at 150: p = 0.0001, pass.** Packets carry 3.25 more
  values than notes on the same content budget.
- **Rule 2 (beyond length), packet at 150 > note at 208: p = 0.72, fail.** A note given about the
  packet's rendered length carries as many values (32.83 against 32.50).
- Reported: note at 208 > note at 150, p = 0.0001. Length alone adds 3.6 values.
- **Validity:** 12 of 12 packets were valid. Over EXP-0015, -0016, -0018 and -0019, 1 of 52
  isolated-sender packets has failed, and that one is EXP-0018's 99-concept packet.
- **Decision (registered): the direction replicates, but not beyond length, so H-0007 is not
  supported.** The packet's lead at a tight budget comes from the words its rendering adds outside
  the content budget: 196.7 rendered words against 149.5 content words, so 47 words.
- Values lost most often:
  - notes at 150: W02.k1, k7 and k14 (12 of 12 each), W02.k13 (11), and W01.k18, W03.k7 and
    W04.k11 (10 each);
  - packets: W02.k13 (10), and W02.k7, W02.k14 and W03.k7 (7 each);
  - notes at 208: W02.k7 (11), and W02.k14 and W04.k11 (9 each).

  These are the same identifiers as in EXP-0018.
- Output tokens per sender call (mostly hidden reasoning): notes at 150 8,585, packets 21,996,
  notes at 208 10,196.

## Interpretation

1. **The one lead H-0001 had is length.**
   - On the same content budget a packet carries more values, because the receiver also gets the
     words the structure adds.
   - Give a note those words and it carries as much.
   - Per word the receiver reads, the forms are equal.

   This matches every earlier result: a handoff carries about what its length allows, whatever its
   form.
2. **A content-word budget favours packets by construction.** Labels, names and kinds are left
   out of the count, but they still reach the receiver. Any future form comparison must budget
   what the receiver reads (rendered words or input tokens), or report it as this test did.
3. **H-0001 has no remaining lead on this programme's tasks.** The stages tested are listed in
   H-0001's status (ADR-0003 addendum 2).

## Limitations

- One synthetic dev task (EXP-0018's merge) and one sender model (haiku). There are 12 senders
  per arm, and the comparisons are unpaired.
- The length-matched budget was set from EXP-0018's four haiku packets (207.75 words). The
  packets in this run rendered to 196.7 words on average, so the matched notes had about 8 more
  words (204.8).
  - Notes gained 3.6 values for about 55 words, roughly 0.065 values per word, so 8 words are
    worth about 0.5 values.
  - At exactly matched length the forms would therefore be about equal: notes about 32.3,
    packets 32.5.
  - Nothing near rule 1's 3.25-value gap remains.
- Fidelity only, with no receivers. In EXP-0018, receivers stated 98% of carried values and 7 to
  10% of lost ones.
