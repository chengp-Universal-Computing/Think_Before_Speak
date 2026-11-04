# EXP-0017: Does compact packet rendering cut receiver tokens without harm?

- Date: 2026-11-03, runner session 9 of Cycle 1. Dev data only; no new tasks.
- Why: EXP-0008, EXP-0015 and EXP-0016 found that the packet form's measured effects are
  costs: the Composer markdown (`render_markdown`) spends about 43% of its tokens on structure
  (headings, hash, sender and receiver, ids, one bullet per relation), and packet receivers read
  13% more input tokens than note receivers. `tbs/candidates/compact_render.py` keeps every
  piece of meaning `render_markdown` shows and drops that structure. No benchmark off the
  ceiling exists. The best available harm test is the one used here: receivers that see only a
  condensed handoff (EXP-0015/16), where receiver failures follow handoff content. At the
  ceiling, this test can show non-inferiority and a token saving. It cannot show a benefit.
- Code: `research/experiments/exp_0017.py` (jobs, analysis, blind trap review),
  `tests/test_exp_0017.py` (10 tests), `tbs/candidates/compact_render.py`. Added after the
  pre-registered analysis: `research/experiments/exp_0017_explore.py` (exploratory `fails`,
  `output`, `context`; 3 tests).

## Pre-registration (written 2026-11-03T13:19Z, before any EXP-0017 receiver call)

At 13:18:28Z `research/experiments/EXP-0017/receivers.json` did not exist and no EXP-0017
model call had been made.

**One change to the candidate before any run.** Printing the two renderings of a saved packet
(`orchestrator/state/exp17_show.py W03.tbs.opus.r0`) showed that the candidate wrote
`Not: payments-secondary. payments-em. fraud-primary: remove.`. The first full stop ends the
scope of `Not:`, so `payments-em.` reads as a positive statement. The markdown gives each
counterexample its own `- not:` bullet. The candidate now labels every item:
`Not: payments-secondary. Not: payments-em. Not: fraud-primary: remove.` Examples get the
same treatment. Constraints keep one shared `Must:`, since each item is a rule either way. A test
covers it (`test_each_counterexample_and_example_carries_its_own_label`). Only the rendering of
the inputs had been seen; no receiver output existed. Compact size after the fix: 17,534
characters against 22,871 for the markdown (0.767x) over the 24 packets.

**Inputs.** The 24 packets the packet senders wrote in EXP-0015 (8, 150 words) and EXP-0016
(16, at 75 and 40 words), parsed from the saved sender replies with
`blind_sender.parse_packet_reply`. All 24 render. Task file
`research/benchmarks/work_order_pilot2/tasks.json`, sha256 `4198287c4a602c04...` (frozen in
EXP-0015). Every required check is kept: EXP-0015's gold check confirmed all 22.

**Arms.** Each packet is rendered two ways:
- `md`: `blind_sender.render_tbs_md`, the Composer's `render_markdown`, byte-identical to what
  the EXP-0015/16 packet receivers read (test `test_md_arm_is_the_text_the_saved_receivers_read`).
- `compact`: `render_compact` of the same Composer packet.

Precondition, checked by test before the run: under the EXP-0016 fidelity measure, compact
loses no required value that md carries and mentions the same forbidden values, for every one of
the 24 packets (`test_compact_loses_no_checked_value`).

**Receivers.** haiku (`claude -p --model haiku`), the unchanged `work_order.RECEIVER_SYSTEM` and
`WORK_PROMPT`, with the handoff slot holding the rendering and nothing else, 3 runs per packet
per arm. That makes **144 calls**, issued as one batch in an order shuffled with seed 17, so
the `md` arm is a **concurrent control**. `exp_0015.run_calls` runs 12 at a time and retries a
CLI error or timeout once (infrastructure only).

**Historical control.** The 72 saved packet receiver rows of EXP-0015/16 (arm `saved`). The
prompt is the same as `md`, so the input tokens per handoff should be equal. Any mismatch is
reported.

**Decision rules** (`exp_0017 analyze`, then `traps` and `guard`).
0. **Inconclusive** if more than 10% of the runs in either new arm end in an error after the
   retry. No decision then.
1. **Non-inferiority on required checks (primary).** D = compact's required-failure rate
   minus md's (concurrent), over 24 packets x 3 runs x 11 checks = 792 outcomes per arm. The
   one-sided 95% upper bound of D comes from a cluster bootstrap over the 24 packets (10,000
   resamples, seed 17). Compact is **non-inferior** if the bound is below **1.0 percentage
   point**.
2. **Tokens.** Compact's mean receiver input tokens (input + cache creation + cache read, as the
   CLI reports them) must be at least **3%** below md's. Expected from character counts: the
   handoff is roughly a fifth of the receiver prompt and compact cuts it by about 23%, so about
   4 to 5%. The rule checks that the saving survives tokenisation and is not negligible.
3. **Trap guard.** `exp_0017 traps` lists every forbidden match in the two new arms, shuffled
   with seed 17, showing the task, check, item and a 40-character excerpt either side. It shows
   no arm, key or handoff; the key goes to `EXP-0017/trap_key.json`, which the session does
   not open before labelling. The session labels each match `wrong_value` or `checker_miss`
   under the EXP-0013 rule: a match is `wrong_value` only when the artifact uses the value for
   the task's own item. It writes the labels to `EXP-0017/trap_labels.json`, then
   `exp_0017 guard` joins them. The guard **passes** if compact has at most md's
   `wrong_value` count plus 1. If the session cannot label every match, the guard is
   "not evaluated" and rule 4 cannot adopt.
4. **Adoption.** If rules 1, 2 and 3 all pass, compact rendering becomes a supported
   product rendering: it moves out of `tbs/candidates/`, gets a CLI option and keeps its
   tests. `render_markdown` stays the default, and the runner's handoff rendering does not
   change in this session. That change needs evidence from receivers like the runner's (opus,
   with handoffs of about 1,500 words). Otherwise compact stays a candidate, and the record
   says which rule failed.

**Reported, not decisive.**
- Compact against the saved control (same statistics), and md against saved (replication of
  the control: its required-failure difference and an exact input-token comparison per handoff).
- Each statistic by budget: 150 (8 packets), 75 (8) and 40 (8).
- Raw forbidden matches per arm (EXP-0015's "set-aside lines"), paired by packet (sign test), and
  the labelled split after the review.
- TODOs per artifact, output tokens, seconds and cost.

**Power.** 24 packets. Packet receivers failed 3 of 792 required outcomes in EXP-0015/16, all
on one value its handoff really lost. At that rate a 1-point margin is reachable if compact
causes no extra failures. The test cannot detect harms smaller than about 1 point, and it
cannot show a benefit.

**Registered code** (sha256 at 13:18:28Z):
- `exp_0017.py` `b33eba9c66e9...`; `tests/test_exp_0017.py` `b64399e4c86f...`
- `tbs/candidates/compact_render.py` `a80cf74b7912...` (after the fix above)
- unchanged: `exp_0015.py` `aa8feb822030...`, `exp_0016.py` `721e781f2356...`,
  `work_order.py` `7f16f70556bc...`, `blind_sender.py` `4d00afd4190d...`,
  `paired_handoff.py` `95b88185afeb...`, `tbs/composer.py` `4d0fe64571f9...`
- saved data: EXP-0015 `senders.json` `347def5d9fa6...`, `receivers.json` `2bc0c25c9dc5...`;
  EXP-0016 `senders.json` `638d6f64a27d...`, `receivers.json` `bfea63287c8e...`

Commands:

```bash
python3 -m research.experiments.exp_0017 receivers --tasks research/benchmarks/work_order_pilot2/tasks.json --sha256 4198287c4a602c049a46997019f32ad4b27f10cbb5b5c8a50bdd63b18fedadef
python3 -m research.experiments.exp_0017 analyze   --tasks research/benchmarks/work_order_pilot2/tasks.json --sha256 4198287c...
python3 -m research.experiments.exp_0017 traps     --tasks ...   # blind listing
python3 -m research.experiments.exp_0017 guard     --tasks ...   # after labelling
```

## Run (real)

- `exp_0017 receivers ...` ran from 13:19:15Z to 13:21:26Z (131.2 s of wall time).
  - 144 calls, 0 errors, 0 retries; the CLI reported `claude-haiku-5-5` for every call.
  - Cost $0.153: md $0.073, compact $0.080.
  - Files: `EXP-0017/receivers.json` and `receivers.log`.
- Handoff size per call: md 953 characters and 136 words; compact 731 characters and 96 words.

**Order of the remaining steps (one change from the registered order, stricter).** The blind
trap listing and labelling were done **before** `analyze` ran, so the labeller had seen no
arm-level count. In EXP-0015 the labeller had seen the counts first.
- `exp_0017 traps` listed 64 matches.
- For 24 of them the 40-character excerpt cut off the list header (`...nnels:`,
  `..._values": {`). A session helper printed a wider window for those. It reads the key but
  prints only the rid, check, item and artifact text. That helper is git-ignored; the same logic
  is committed as `python3 -m research.experiments.exp_0017_explore context t002 ...`.
- Labels were written to `EXP-0017/trap_labels.json`, then `guard` and `analyze` ran.

## Results (real output of `exp_0017 guard` and `exp_0017 analyze`)

| Rule | Result | Verdict |
|---|---|---|
| 0. Errors | 0 of 72 in each arm | conclusive |
| 1. Non-inferiority, compact vs concurrent md | required failed **6 / 792 vs 7 / 792**; D = -0.13 points; 95% upper bound **+0.63** points (margin 1.0) | **non-inferior** |
| 2. Tokens | mean receiver input **1,194.6 vs 1,287.7**: a **7.23%** cut (threshold 3%), fewer in 24 of 24 handoffs | **pass** |
| 3. Trap guard | `wrong_value` **0 vs 0** (all 64 matches are `checker_miss`) | **pass** |
| 4. Adoption | rules 1 to 3 all pass | **adopt** (opt-in rendering; see below) |

**Trap review.** All 64 forbidden matches are set-asides, and none is a use of the value:
- `excluded_targets: [payments-secondary, payments-em, fraud-primary]`, `removed_teams: [fraud-primary]`;
- `excluded_channels: ["#payments-alerts", "#cardauth-alerts-staging"]`, with
  `#cardauth-alerts` as the destination;
- W04 `excluded_values` blocks (`"sustained_rps": [40, 75]` next to `"sustained_rps": 55`);
- `exclusions: [legacy 2700 ms]`, `excluded_reset_time: "midnight Pacific"`.

By arm: compact 51, md 13.

**Reported comparisons** (same statistics; reported, not decisive):

| Comparison | Required failed | Upper bound of D | Input tokens | Raw forbidden (set-aside) | Forbidden pairs: more / fewer / tie |
|---|---|---|---|---|---|
| compact vs md (concurrent) | 6 vs 7 | +0.63 | 1,194.6 vs 1,287.7 | **51 vs 13** | 9 / 0 / 15 (sign p 0.004) |
| compact vs saved (EXP-0015/16) | 6 vs 3 | +0.88 | 1,194.6 vs 1,287.8 | 51 vs 24 | 8 / 2 / 14 (p 0.11) |
| md vs saved (identical prompts) | 7 vs 3 | **+1.26** | 1,287.7 vs 1,287.8 | 13 vs 24 | 0 / 3 / 21 (p 0.25) |

By budget, compact vs concurrent md:

| Budget | Required failed | Upper bound | Token cut | Set-aside |
|---|---|---|---|---|
| 150 words | 2 vs 0 | +2.27 | 7.6% | **38 vs 7** |
| 75 words | 0 vs 1 | 0.0 | 7.3% | 7 vs 4 |
| 40 words | 4 vs 6 | +0.76 | 6.8% | 6 vs 2 |

**Prompt identity.** The md prompts are built by the same code path as the saved runs' prompts
(tested, and `blind_sender.py` and `work_order.py` are unchanged since EXP-0015). The saved
prompt text itself was not stored, so byte identity is inferred, not observed; the
pre-registration's "byte-identical" should be read that way.
- The input tokens agree: 22 of 24 handoffs differ by 0.3 to 2.0 tokens on average over 3 runs,
  and the means are 1,287.7 against 1,287.8.
- So either the CLI's count varies by a token or two between calls, or the prompts differ
  trivially. Both are negligible here.

## Exploratory (after the pre-registered analysis)

**The required failures are the same kinds in both arms**
(`python3 -m research.experiments.exp_0017_explore fails`):
- **The value is really lost.** The W03 haiku packet at 40 words names no warning Slack
  channel, so every run fails k7 in every arm: compact 3, md 3, saved 3.
- **Carried values.** compact 3 and md 3:
  - compact: k8 (sustain window) once, and k9 (UTC) twice on one W04 packet at 150 words;
  - md: k9 once, and k2 and k4 (burst sizes) in one run.
- **Derivable value.** md 1 on W04 k6 (1,305), which the fidelity measure counts as lost but
  can be derived by another path (EXP-0016).
- **Every k9 failure has the same form in both arms:** `"time_utc": "00:00"` for the daily
  reset and `"time_utc": "TODO"` (or `"timezone": "TODO"`) for the monthly one. The pattern
  `\bUTC\b` cannot match inside `time_utc`, so these are partly checker misses and partly a
  TODO for the monthly reset time.

**Run-to-run noise is about as large as the effects measured.** Two runs of identical md
prompts differ by 4 required failures (7 vs 3) and by 11 set-aside matches (13 vs 24). The
identical-prompt replication would itself fail the 1-point non-inferiority test (upper bound
1.26). This test therefore resolves about 1 point and no finer, and compact's pass is
"no harm detectable at that resolution".

**Set-aside lines rise with compact text.** compact has more than either md run in every
comparison: 51 vs 13 (concurrent) and vs 24 (saved). The effect sits in the 150-word packets,
which carry the most counterexamples: 38 vs 7 and vs 18. One plausible cause is the pre-run
fix: each `Not: X.` is now a separate, label-led sentence. This was not tested.

**Output tokens offset the input saving**
(`python3 -m research.experiments.exp_0017_explore output`):
- Output tokens per call: compact 1,962 vs md 1,851 (+6%). Compact is higher in 16 of 24
  handoffs (sign p 0.15).
- Output is mostly hidden reasoning: about 1,900 tokens for an artifact of about 1,400
  characters. The artifacts themselves are only about 5% longer (compact higher in 15 of 23
  untied handoffs, p 0.21).
- Input plus output per call: 3,157 vs 3,139 tokens (**+0.6%**). Compact is higher in 15 of
  24 handoffs (p 0.31).
- Cost per call: compact is higher in 18 of 24 handoffs (sign p 0.023), $0.080 against
  $0.073 for 72 calls, because output tokens are priced higher than input tokens.
- The registered token rule counted only input tokens, as the handoff that proposed this test
  did. On total tokens and cost, compact saves nothing for haiku receivers on these tasks.

## Decision and what changed

By the pre-registered rules compact rendering is **adopted**, with exactly the scope registered:
- `ConceptPacket.render_compact()` in `tbs/composer.py`. Its output is byte-identical to the
  evaluated candidate on all 24 packets (render digest `9438d93758a4...`, checked by a test).
- It adds a `(kind, context)` tag for non-primary concepts, which no evaluated packet had; this
  mirrors `render_markdown`'s `(context)`.
- `python -m tbs compose ... --compact`, and `python -m tbs render packet.json [--compact]`,
  which verifies the hashes first.
- `tbs/candidates/compact_render.py` is now a shim, so this driver runs unchanged.
- `render_markdown` stays the default, and the runner's handoff rendering is unchanged.
- The help text and docstring state the costs above.

The exploratory results argue against any wider adoption, such as making compact the default
or using it in the runner:
- the net token saving is about 0 and cost per call rose;
- set-aside lines rose;
- the accuracy test resolves only about 1 point.

A future rendering candidate should be judged on input plus output tokens and on cost, not on
input tokens alone. That is a lesson for pre-registration: this one measured the wrong token
quantity for a cost claim.

## Limitations

- 24 packets from 2 dev tasks, and one receiver model (haiku). Every receiver is at the
  ceiling, so the test can detect harm of about 1 point or more and cannot show a benefit.
- The set-aside and output-token findings are post-hoc. They need a pre-registered replication
  before they are claimed: for example, compact with and without per-item `Not:` labels, and
  total tokens as the primary measure.
- The trap review was done by the session, which wrote the candidate. It was blind to arm, and
  every item was a plain exclusion list, so the call was not close.
- `output_tokens` includes hidden reasoning. A rendering effect on reasoning length is plausible,
  but this run cannot separate it from run-to-run variation (p 0.15).
