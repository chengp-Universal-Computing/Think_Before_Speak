# EXP-0016 (pilot): Where does condensation start to lose required values, and does the form matter there?

- Date: 2026-11-03, runner session 8 of Cycle 1. This is a **pilot** on the 2 EXP-0015 dev tasks.
  It tests no hypothesis.
- Why: at 150 words, both forms carried every required value literally (EXP-0015), and so did
  300 words in EXP-0014. Opus packets used only 87 to 122 content words. To compare forms where
  loss happens, the budget must be well below what the senders need.
- Code: `research/experiments/exp_0016.py`, which reuses `exp_0015`'s senders, receivers and
  analysis with a budget and a fidelity normaliser.

## Pre-registration (written 2026-11-03T13:01Z, before any EXP-0016 sender or receiver output existed)

**Tasks.** The frozen EXP-0015 file (`research/benchmarks/work_order_pilot2/tasks.json`, sha256
`4198287c4a602c04...`), unchanged. All 22 required checks are confirmed by EXP-0015's gold check;
none is dropped.

**Senders.** Exactly as EXP-0015 (isolated `claude -p` calls with no tools, the same briefs and
`SENDER_SYSTEM`), at two budgets: **75** and **40** words. Per budget: 2 tasks x 2 forms x 2
models (opus, haiku) x 2 repeats = 16 senders, so 32 in all. A CLI error is retried once; a
written reply is final; failed handoffs are handled as in EXP-0015.

**Fidelity.** As in EXP-0015 (carried values; packets on `scrub_hashes(tbs_md)`), with one
pre-declared normalisation applied to both forms before matching. A hyphen between a digit and a
lower-case letter becomes a space, so "12-minute" reads as "12 minute". (Amended at 13:00Z,
before any EXP-0016 output existed. The first version said "a letter", and its unit test showed
that it also rewrote ranges such as "L1-L3".) EXP-0015 showed that the checks'
unit patterns miss the hyphenated adjective form. Receiver artifacts are scored by the unchanged
checker.

**Receivers.** haiku x 3 per valid handoff, exactly as EXP-0015 (96 calls). No new whole-thread
controls: EXP-0015's apply to the same tasks.

**Decision rules, per budget** (the `exp_0015.analyze` rules with that budget).
1. **Loss occurs** at a budget if either form's mean carried share is below **0.95**.
2. **Sender signal:** a form carries more values in at least 5 of 8 pairs and fewer in at most
   1.
3. **Receiver signal:** the same rule, on mean failed required checks over 3 haiku runs.

What a result means:
- loss at some budget **with** a sender or receiver signal: go for a powered, fresh-task
  replication of the form comparison at that budget;
- loss **without** a signal: the form does not matter where loss occurs, on this evidence;
- no loss even at 40 words: the sender-side ceiling extends to 40 words on these tasks.

Reported, not decisive:
- realised words against the budget, and over-budget counts;
- every result again without handoffs more than 10% over their budget;
- fidelity without the normalisation;
- which values are lost, by tag;
- forbidden mentions and raw forbidden failures by arm.

Power: 8 handoffs per form per budget. A signal means "worth a powered replication", nothing
more.

**Registered code** (sha256 prefixes at 13:01Z, while no EXP-0016 output existed; 3 tests in
`tests/test_exp_0016.py` `cce2cf47f2f9...`):
- `exp_0016.py` `721e781f2356...`
- `exp_0015.py` `aa8feb822030...`. This adds optional `budget` and `normalize` parameters with
  identity defaults. Re-running `exp_0015 analyze` reproduces EXP-0015's `analysis.json` byte for
  byte (sha256 `97a670dcb5b17c0e...` before and after).
- `blind_sender.py` `4d00afd4190d...` and `work_order.py` `7f16f70556bc...`, unchanged since
  EXP-0015.

## Runs (real)

- Senders: `python3 -m research.experiments.exp_0016 senders --tasks research/benchmarks/work_order_pilot2/tasks.json --sha256 4198287c...`
  ran from 13:01:00Z for 111.4 s of wall time. 32 calls, 0 errors, 0 retries, $1.01
  (`EXP-0016/senders.json`).
- Receivers: `... exp_0016 receivers ...` ran 96 haiku calls in 81.0 s, finishing at 13:04:16Z.
  0 errors, 0 retries, $0.10 (`EXP-0016/receivers.json`).
- The CLI reported `claude-opus-5-5` and `claude-haiku-5-5`. All 32 handoffs are valid.

## Results (real output of `python3 -m research.experiments.exp_0016 analyze`)

| Budget | Mean carried share: note / packet | Strict | Sender pairs: packet / note / tie | Receiver pairs: packet / note / tie | haiku required failed: note / packet | Rule 1 |
|---|---|---|---|---|---|---|
| 75 | **1.000 / 1.000** | 1.000 / 1.000 | 0 / 0 / 8 | 1 / 0 / 7 | 1 / 264, 0 / 264 | no-go (ceiling) |
| 40 | **0.9659 / 0.9659** | 0.9432 / 0.9432 | 1 / 1 / 6 | 2 / 1 / 5 | 9 / 264, 3 / 264 | no-go (ceiling) |

**No loss by the pre-registered threshold at either budget, and no signal at either.** The
sender-side ceiling extends to 40 words on these tasks.

Sizes:
- At 75 words:
  - notes are 72 to 89 words, and 6 of 8 are over the budget (3 by more than 10%);
  - packets are 66 to 75 content words, none over, rendering to 104 to 166 words.
- At 40 words:
  - notes are 35 to 43 words, and 3 of 8 are over, none by more than 10%;
  - packets are 38 to 40 content words, rendering to 68 to 110 words.
- Packet receivers read 13% more input tokens than note receivers at both budgets: 1,246
  against 1,101 at 75 words, and 1,148 against 1,013 at 40.

Sensitivity:
- Without handoffs more than 10% over budget: at 75 words, 13 handoffs remain, both forms are at
  1.0, and the decision is still no-go. At 40 words nothing is excluded.
- Unnormalised fidelity:
  - at 75 words: 0.9546 / 0.9659, still no-go;
  - at 40 words: note 0.8977, packet 0.9205, which would read **go**. At that size, hyphenated
    units ("3-second", "12-min") are common enough to matter. The pre-declared primary is the
    normalised measure.

**Receiver failure follows fidelity exactly.**
- Required values a handoff carried are stated by every receiver: 263 of 264 notes at 75
  words, and 255 of 255 in both forms at 40.
- Every required failure at 40 words is on a value its handoff did not carry.
- Forbidden values: raw failures occur only where the handoff mentions the value:
  - at 75 words: notes 6, packets 4;
  - at 40 words: notes 6, packets 2.

  These were not reviewed (see EXP-0015, where all 33 were set-aside mentions).

## Exploratory (after the pre-registered analysis)

The 6 handoffs with a value counted as lost at 40 words, read literally
(`exp_0016` analysis plus a print of the handoff and receiver text):

| Handoff | Counted lost | Literal reading | Its 3 haiku receivers |
|---|---|---|---|
| W04 note, haiku r0 | k11 (HTTP 429) | **really lost**: no status code in the note | 0 of 3 state 429 |
| W04 note, haiku r1 | k11 (429), k6 (Enterprise burst 1,305) | 429 **really lost**. k6 is derivable by another path: "combined 435 rps" and "capacity rate×3" | 0 of 3 state 429; 0 of 3 compute 1,305 |
| W04 packet, haiku r0 | k6 (1,305) | derivable by the same other path ("435rps combined", "capacity=sustained-rate×3s") | 3 of 3 compute 1,305 |
| W04 packet, haiku r1 | k9 (UTC) | carried: "00:00UTC"; `\bUTC\b` needs a word boundary after the digit | 3 of 3 write "00:00 UTC" |
| W03 packet, haiku r1 | k7 (warning Slack channel) | **really lost**: "Warnings: Slack-only." names no channel | 0 of 3 |

- Real losses: 2 notes (one value, 429, twice) and 1 packet. All 3 are from haiku senders.
- opus kept every value at both budgets, in both forms. Its notes at 40 words were 35 to 39
  words long.
- Given the same derivable path (435 x 3), all 3 packet receivers computed 1,305 and none of the
  3 note receivers did. That is one handoff each: an anecdote, not evidence.
- The inputs rule credits only the author's derivation path. A sender who passes an intermediate
  result (435) plus the rule is not credited. This is a second measurement limit, next to
  EXP-0015's hyphenated units.

## Interpretation

1. **On these tasks the needed content is small, and capable senders compress it almost
   losslessly in either form.** opus carried all 11 required values per task in 35 to 39 words
   of prose, and in 38 to 40 content words of packet. haiku lost 1 value in 3 of its 8 handoffs
   at 40 words, in both forms. Over EXP-0014, EXP-0015 and this pilot, from 300 down to 40
   words, no budget separates the forms.
2. **What a receiver gets right is what the handoff carried.**
   - With the value in hand, haiku stated it in all but one case (1,037 of 1,038 receiver
     outcomes over both budgets and forms).
   - Without it, it wrote TODO, as instructed, rather than guess.
   - It got a value it was not handed only by computing a derivation or by matching a loose
     pattern.

   Handoff quality is therefore the sender's fidelity, and on these tasks both forms deliver it.
3. **The packet costs more and gains nothing measurable here.**
   - It renders to 1.8 to 2.75 times its content words at 40 words.
   - Its receivers read 13% more input tokens.
   - In EXP-0015 it also put 3.6 times more set-aside trap lines into artifacts.
   - The form comparison has now been tried at every stage this programme can measure, and the
     packet form has no correctness advantage on any of them.
4. **For TBS:** the product's value cannot rest on "packets carry facts better than prose" for
   tasks of this kind. That claim has no support across EXP-0003 to EXP-0016. What remains
   supported is elicitation (H-0005: model-backed elicitation finds independently labelled
   issues). Whether pinned-down concepts help where content is *large* (many more than 11
   values, or long-lived multi-session work) is untested. It needs tasks whose required content
   exceeds what a sender can hold in its head.

## Limitations

- 2 dev tasks (the EXP-0015 ones, so not fresh), 8 handoffs per form per budget, 3 haiku runs
  each.
- Fidelity is regex-based, with two known limits: hyphenated units, which the pre-declared
  normalisation handles, and alternative derivation paths, which it does not. The literal
  reading above is the session's own and was not blinded.
- Notes ran over budget more often than packets: 6 of 8 at 75 words, and 3 of 8 at 40 words
  (all within 10%). Packets stayed within their content-word budget but render longer.
- Senders saw the same threads as in EXP-0015 (fresh calls, no memory). The budgets were chosen
  after EXP-0015's results, which is legitimate for a dev pilot, but the tasks are now heavily
  used dev data.
