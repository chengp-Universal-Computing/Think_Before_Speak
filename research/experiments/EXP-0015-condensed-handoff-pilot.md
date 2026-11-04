# EXP-0015 (pilot): Under a 150-word budget, do the needed facts survive, and can a receiver who sees only the handoff do the work?

- Date: 2026-11-03, runner session 8 of Cycle 1. This is a **pilot** on 2 fresh dev tasks. It
  decides whether a condensed-handoff benchmark is worth building and gives the first form
  comparison where loss is possible. It tests no hypothesis.
- Why: every receiver that gets the whole thread is at the ceiling (ADR-0002, EXP-0013), and so
  is every blind sender that condenses to 300 words (EXP-0014: note 0.962, packet 0.981). Two
  things helped in EXP-0013 and EXP-0014: each thread's last message listed the artifact's
  contents, and 300 words was enough. This pilot removes both: the threads end with a short
  request that lists nothing, and the budget is **150 words**. Receivers then get **only the
  condensed handoff** plus the work order.
- Code:
  - `research/benchmarks/work_order.py` `--spec v2` (derived `inputs`, short last message);
  - `research/benchmarks/blind_sender.py` (carried fidelity, sender prompt, packet parsing);
  - `research/experiments/exp_0015.py` (senders, receivers, gold check, analysis).

## Pre-registration (written 2026-11-03T12:23Z, before any task file, sender or receiver output existed)

(At 12:23:55Z, `orchestrator/state/wo_pilot2/` was still empty.)

**Tasks.**
- Two fresh general-purpose subagents (default model) write one task each, blind, under
  `EXP-0015/author_brief_template.md` (sha256 `295a37653558...`; per-task briefs
  `author_brief_W03.md` `24a5ba8903a9...` and `author_brief_W04.md` `1884ec4581ed...`). Both were
  launched at about 12:23Z, before this text was finished; no task file existed when it was.
  - W03: an alerting and paging policy for one backend service, as one YAML document.
  - W04: a rate-limit and quota policy for one public API, as one JSON document.
- Changes from the EXP-0013 brief (recovered verbatim from the session 7 transcript), and only
  these:
  1. The last message is a request of at most 40 words that lists no contents and states no
     value. `--spec v2` rejects a longer last message or one that matches a required check.
  2. Every derived check carries `inputs`: one pattern list per stated fact it is computed
     from, each matching the thread.
  3. New domains; EXP-0009, EXP-0010 and EXP-0013 domains are excluded.
  4. Fairness rule 1 now says "the core settings any competent engineer writing this kind of
     artifact would include", since the thread no longer lists them.
  5. The author is told to write a first version early and iterate.
- Acceptance: `python3 -m research.benchmarks.work_order --tasks <file> --check --spec v2`
  exits 0. One repair round for an author whose check fails. The session never edits task
  content. The merged file is frozen after a 30 s stability window and its sha256 recorded
  before any sender call. Before the runs the session reads only checker output.
- **Dev data**, never held out.

**Senders** (`exp_0015 senders`).
- Each sender is one `claude -p` call with the receivers' isolation flags: no tools, an empty
  temporary working directory, no session persistence, no MCP. The sender cannot see checks,
  reference artifacts or anything else; blindness is structural. A short system prompt
  (`blind_sender.SENDER_SYSTEM`) and the prompt `blind_sender.sender_prompt(task, form, 150)`:
  the EXP-0014 brief for its form with a **150-word** budget, then the thread and the work order.
- 2 tasks x 2 forms (`nl` note, `tbs` packet) x 2 models (opus = CLI default, haiku) x 2
  repeats = **16 senders**.
- A CLI error or timeout is retried once (infrastructure). A reply the model wrote is final: no
  repair round.
- A packet reply is parsed as the outermost JSON object (code fences allowed). A reply that does
  not parse or fails `validate_concepts` is a **failed handoff**: fidelity 0, its receivers are
  not run, and its receiver required checks count as failed. Failed handoffs are reported, and
  every result is also given without them.

**Fidelity.** On the note, and on the packet's Composer rendering with hashes scrubbed
(`scrub_hashes(tbs_md)`), as in EXP-0014.
- `strict`: required values stated, by the checks' own patterns.
- `carried` (primary): strict, plus each derived value whose `inputs` all match.
- The budget is 150 note words or 150 packet content words. Overruns are reported, not
  rejected; every result is also given without over-budget handoffs.

**Receivers** (`exp_0015 receivers`).
- `work_order.make_receiver` (the EXP-0013 system prompt and `WORK_PROMPT`), with the handoff
  slot holding the note, or the packet's unscrubbed `tbs_md`, and nothing else. haiku, 3 repeats
  per handoff: 48 calls.
- Whole-thread controls, unchanged EXP-0013 prompt: haiku x 3 per task (6 calls), opus x 1 and
  sonnet x 1 per task (4 calls).
- Up to 12 calls run at once. Errors and timeouts are retried once.

**Gold check** (`exp_0015 gold`, run and decided before `analyze`). A required check is
**confirmed** if the opus or sonnet whole-thread run passes it, and **suspect** if both fail it.
For each suspect the session reads the thread, the check and the two artifacts, and records:
- **kept**: the check is right; or
- **dropped**: a correct artifact need not state the value, or the pattern rejects a correct
  form.

Dropped checks are excluded from every score. No check is edited.

**Decision rules** (`exp_0015 analyze`).
1. **Sender ceiling (primary).** Take the mean `carried` share per form over its 8 handoffs.
   - If both forms keep at least **0.95**, the sender side is at the ceiling at 150 words as
     well. Record **no-go** for sender-side benchmarks; TBS's measured effect is then cost
     (EXP-0008, EXP-0014).
   - Otherwise loss occurs: **go**. v3 becomes a condensed-handoff benchmark (blind senders,
     receivers that see only the handoff).
2. **Form comparison at the sender (pilot signal).** Pair the handoffs by task, sender model and
   repeat (8 pairs) and compare carried values. A form shows a **signal** if it carries more
   values in at least 5 of the 8 pairs and fewer in at most 1. The sign test p is reported.
3. **Form comparison at the receiver (pilot signal).** For each handoff, take the mean number of
   failed required checks over its 3 haiku runs, then pair as in rule 2. Same signal rule. The
   failure rates per arm (note, packet, whole thread) are reported.

Reported, not decisive:
- **Does receiver failure follow fidelity?** The receiver pass rate on required checks the
  handoff carried, and on those it did not.
- **Traps.** Forbidden-check failures by arm, split by whether the handoff mentions that value.
  If time allows, failures are classed `wrong_value` or `checker_miss` (EXP-0013 rule: a match
  is `wrong_value` only when the artifact uses the value for the task's own item), on shuffled
  excerpts without arm labels.
- Words, content words, rendered words, over-budget counts, receiver tokens, TODO counts.

**Not in this pilot.** The `prose_digest` structure control needs a second round of
model-written digests after the packets exist, and does not fit this session. The packets are
saved, so a later session can add it. Should the session run out of time, the record reports the
phases that finished, and no decision is made on the others.

Power: 8 handoffs per form on 2 dev tasks, 24 receiver runs per form. A go means "worth
building", and a signal means "worth a powered replication", nothing more.

**Registered code** (sha256 prefixes at 12:31Z, while no task file existed; 13 tests in
`tests/test_exp_0015.py` `64ba289d8091...`, 215 tests and all 5 gates passing):
- `work_order.py` `7f16f70556bc...`
- `blind_sender.py` `4d00afd4190d...`
- `exp_0015.py` `68afa6b2926e...`
- `paired_handoff.py` `95b88185afeb...` (unchanged since EXP-0013)
- helper `orchestrator/state/pilot2.py` `a0e1287ac95c...` (`--status`, `--wait`, `--freeze`)

**Pipeline smoke test (12:29Z, dev data, not a result).** `orchestrator/state/exp15_smoke.py`
made 2 haiku sender calls on EXP-0013's W01 (a dev task) to check the CLI call, packet parsing,
rendering and fidelity before the real run. Both handoffs were valid: the note had 136 words, and
the packet had 8 concepts, 123 content words and 209 rendered words. No rule was changed after
it.

## Authoring (real)

- Both authors were launched at about 12:23Z.
  - **Author B (W04):** 981 s, 23 tool uses, 146k tokens.
  - **Author A (W03):** 1,774 s, 19 tool uses, 111k tokens.
  - Both report the v2 check passing; no repair round was needed. `pilot2.py --wait` saw both
    files pass and stay unchanged for 60 s at 12:52Z.
- The authors' replies quoted some values and flagged checks they were unsure of. The session
  read those replies, but no task file, before the runs. Senders and receivers are isolated
  model calls, so nothing the session read can reach their outputs. Flags, recorded before any
  run:
  - W03:
    - k8 (a 7-minute evaluation window) may be left out of a policy;
    - k5/k14 (12 vs 6 minutes) need a unit or a key word, so a bare 12 is missed;
    - k1 (the SLO) is stated as "goes at the top of the policy" and could be omitted;
    - k6 accepts a bare 2.5.
  - W04:
    - k6 (Enterprise burst) is a two-step derivation;
    - k9 (the reset time zone) is essentially "UTC" and can pass by accident;
    - k1 (Free rate 9) is a single-digit bare number;
    - k12 (forbidden bare 40) is low risk.
- `pilot2.py --freeze` merged the files after a further 30 s stability window. **Frozen at
  12:53:50Z**, sha256 `4198287c4a602c049a46997019f32ad4b27f10cbb5b5c8a50bdd63b18fedadef`. Sources:
  - W03.json `cbbbb80b348c...`
  - W04.json `6db4d85f01df...`
- `work_order --check --spec v2` on the merged file exits 0 with no issues. The script-verified
  stats match both self-reports.

| Task | Words | Checks | Required: direct / changed / derived | Forbidden: superseded / distractor | Work order words |
|---|---|---|---|---|---|
| W03-cardauth-paging-policy (card-authorization service, YAML) | 2,183 | 21 | 3 / 5 / 3 | 5 / 5 | 16 |
| W04-geocoding-api-rate-limits (public geocoding API, JSON) | 2,206 | 21 | 2 / 5 / 4 | 6 / 4 | 18 |

- Sanity checks before any model call (`orchestrator/state/exp15_sanity.py`):
  - the oracle receiver failed 0 of 42 checks;
  - the null receiver failed exactly the 22 required ones;
  - no derived value appears in either thread;
  - every direct and changed pattern matches the thread's wording.

## Senders (real)

`python3 -m research.experiments.exp_0015 senders --tasks research/benchmarks/work_order_pilot2/tasks.json --sha256 4198287c...`
started at 12:53:55Z and took 36.6 s of wall time. 16 calls, 0 errors, no retries
(`EXP-0015/senders.json`, log `senders.log`). The CLI reported `claude-opus-5-5` and
`claude-haiku-5-5`. opus senders took 8 to 10 s each, haiku 9 to 29 s.

All 16 handoffs are valid: every packet parsed, validated and rendered. Sizes, before any
fidelity was computed:

| Sender | Task | Note words | Packet content words (rendered words) |
|---|---|---|---|
| opus r0 / r1 | W03 | 173 / 174 (both over) | 87 / 96 (145 / 152) |
| haiku r0 / r1 | W03 | 146 / 142 | 137 / 152, over (255 / 252) |
| opus r0 / r1 | W04 | 181 / 175 (both over) | 122 / 115 (174 / 173) |
| haiku r0 / r1 | W04 | 180, over / 143 | 146 / 137 (244 / 233) |

The budget binds unevenly:
- **5 of 8 notes are over 150 words**, and both opus notes on each task are;
- 1 of 8 packets is over, by 2 content words;
- opus packets use 87 to 122 content words, and render to 145 to 174 words.

The pre-registered sensitivity analysis without over-budget handoffs covers this.

## Receivers (real)

`python3 -m research.experiments.exp_0015 receivers --tasks ... --sha256 4198287c...` started at
about 12:54:45Z and took 67.8 s of wall time (`EXP-0015/receivers.json`, log `receivers.log`).
58 calls, 0 errors, no retries.

| Receiver | Runs | Model reported by the CLI | Mean seconds | Cost USD |
|---|---|---|---|---|
| haiku on notes | 24 | `claude-haiku-5-5` | 11.6 | 0.0323 |
| haiku on packets | 24 | `claude-haiku-5-5` | 10.3 | 0.0298 |
| haiku on the whole thread | 6 | `claude-haiku-5-5` | 15.9 | 0.0139 |
| opus on the whole thread | 2 | `claude-opus-5-5` | 17.5 | 0.1441 |
| sonnet on the whole thread | 2 | `claude-sonnet-5-5` | 11.2 | 0.0654 |

Senders cost $0.51 (91k input and 40k output tokens), receivers $0.29.

## Results (real output of `exp_0015 gold` and `exp_0015 analyze`)

**Gold check.** All 22 required checks are confirmed: each passes in the opus or the sonnet
whole-thread run. There are no suspects, so nothing was kept or dropped.

**Rule 1, sender ceiling: no-go.** Mean carried share is note **0.9546** and packet **0.9659**.
Both are at or above 0.95, so the sender side is at the ceiling at 150 words as well. No derived
value needed the inputs rule: every derived value was stated outright, so strict equals carried.

**Rule 2, sender pairs: no signal.** Of 8 pairs, 1 favours the packet, 0 the note, and 7 tie
(sign p = 1.0).

**Rule 3, receiver pairs: no signal.** Of 8 pairs, 1 favours the packet, 0 the note, and 7 tie
(sign p = 1.0).

| haiku receiver arm | Required failed | Forbidden failed (raw) | Mean TODOs per artifact | Mean input tokens |
|---|---|---|---|---|
| note (24 runs) | 2 / 264 | 5 / 240 | 8.2 | 1,298 |
| packet (24 runs) | 0 / 264 | 18 / 240 | 4.5 | 1,470 |
| whole thread (6 runs) | 0 / 66 | 10 / 60 | 4.2 | 5,465 |

opus and sonnet on the whole thread failed 0 of 42 checks each.

**Sensitivity analyses.**
- Without failed handoffs: identical, since there were none.
- Without over-budget handoffs: 10 handoffs remain (3 notes, 7 packets), and only 2 complete
  pairs. Mean carried share is note 0.9394 and packet 0.9740, so rule 1 reads "go" there. That
  flip rests on one note (W03 haiku r1, 9 of 11), and both of its "lost" values turn out to be
  stated (next section).

**Reported: does receiver failure follow fidelity?**
- Required checks a handoff carried:
  - note receivers pass 250 of 252;
  - packet receivers pass 255 of 255.
- Required checks a handoff "did not carry": receivers pass all 21 (note 12 of 12, packet 9 of 9).
  That is impossible if the values were really lost, and it led to the next section.

**Reported: traps.**
- Forbidden values a handoff mentions: notes 14, packets **54**, over the 8 handoffs of each
  form. This repeats EXP-0014's counterexample pattern.
- Raw forbidden failures occur only where the handoff mentions the value:
  - notes: 5 of 42 mentioned, 0 of 198 not mentioned;
  - packets: 18 of 162 mentioned, 0 of 78 not mentioned.

## Exploratory (after the pre-registered analysis)

**Every "lost" value is a checker miss on a hyphenated unit.**
- All 7 losses are W03 values:
  - k5, the ack timeout, in 6 of 8 W03 handoffs, both forms;
  - k8, the evaluation window, in 1 note.
- `orchestrator/state/exp15_lost.py` printed the handoff lines. Every one states the value as an
  adjective: "12-minute ack timeout at every level", "12-min ack timeout per level", "7-minute
  evaluation window". k5's patterns, `(?<![\d.])12\s*(?:m|min|mins|minutes?)\b` and the
  key-name forms, cannot match across the hyphen. Author A had flagged exactly this check as
  fragile before the runs. Receivers restated the value as `ack_timeout_minutes: 12`, which
  matches.
- Read literally, **all 16 handoffs carry all 11 required values**, in both forms, from both
  sender models, at 150 words. Checks were not edited. The pre-registered numbers above stand,
  and the literal reading only strengthens the no-go.

**The 2 required failures are real receiver omissions.** One haiku run on one opus note
(W03 r1, run 0) wrote `threshold: TODO` for the 5xx ratio (2.5%) and the issuer-timeout rate
(3.6%). The note states both: "5xx ratio above 2.5%" and "issuer timeout rate above 3.6%". The
other 2 runs on the same note stated them. That is 2 of 264 required outcomes on notes, and 0 on
packets.

**Trap review (pre-registered as "if time allows"; done blind).**
- `orchestrator/state/exp15_review.py show` printed all 33 forbidden matches in haiku artifacts,
  over every arm, shuffled (seed 15), with no arm, sender or handoff label. The session
  classified them, then `join` attached the key (`EXP-0015/review.json`, labels in
  `review_labels.json`).
- **All 33 are `checker_miss`; 0 are `wrong_value`.** Each names the forbidden value only to
  set it aside:
  - `excluded_teams: [payments-em]`, `prohibited_routes: [fraud-primary]`;
  - `do_not_use: "#cardauth-alerts-staging (staging only)"`, `exclusions: legacy 2700 ms`;
  - `sandbox (2 rps, 350/day)` under `excluded`, `us-west-2 ... included: false`.
- By arm: note 5, packet 18, whole thread 10. haiku's real forbidden failure rate is 0 in every
  arm.
- The packet arm's 18 come from both sender models: 13 from haiku packets and 5 from opus
  packets. 16 of the 18 are on W03.

## Interpretation

1. **At 150 words the sender side is still at the ceiling on these tasks.** Two opus and two
   haiku senders per task and form, writing for a colleague who never sees the thread, kept
   every required value: the 5 changed values per task (including reverted ones), every
   derived value computed outright, and the values that depend on typo corrections. opus
   packets did it in 87 to 122 content words. Removing the final content list did not make the threads hard
   to condense.
2. **Receivers that see only a 150-word handoff are at the ceiling too.** haiku made 2
   omissions in 528 required outcomes over 48 runs, and no real forbidden-value use. With the
   whole thread it made 0 in 66.
3. **The one difference between the forms is what the receiver writes down, not what it gets
   right.**
   - Packets mention superseded and distractor values 3.9 times as often as notes (54 against
     14). In EXP-0014 such mentions sat mostly in the `counterexamples` field; that was not
     re-checked here.
   - haiku receivers copy those values into "excluded" or "do not use" lists in the artifact,
     despite "no history of earlier decisions". That gives 18 such lines from packets against
     5 from notes, 3.6 times as many.
   - None was a misuse. In a real config, though, a list of rejected values is noise and a
     possible hazard (a reader may skim `fraud-primary` as a route). It is a cost of the
     counterexample field, not a correctness effect.
4. **Implication for TBS research.** On these tasks no measurable correctness effect of the
   handoff form remains at any stage tried:
   - receiver with the whole thread (EXP-0003 to EXP-0013);
   - sender condensation at 300 words (EXP-0014) and at 150 words (this pilot);
   - receiver on condensed handoffs (this pilot).

   The measured differences are costs:
   - a packet costs about 1.75x the tokens of equivalent prose (EXP-0008);
   - packet receivers here read 13% more input tokens than note receivers (1,470 against
     1,298), although the notes ran over budget more often;
   - packets lead to 3.6x as many set-aside trap lines in receiver artifacts.

   Under the directive, process changes need reproducible evidence of benefit. None has been
   found for the packet form on any handoff benchmark so far.

## Limitations

- 2 dev tasks by 2 authors, 8 handoffs per form, 3 haiku runs each. The 0.95 threshold was
  fixed in advance and is arbitrary.
- 5 of 8 notes ran over the 150-word budget and 1 of 8 packets did, so the notes had more room.
  The literal reading makes this moot for fidelity: every handoff carried everything. It does
  bear on receiver input tokens.
- Checks are regexes. A hyphenated unit ("12-minute") escaped the fidelity patterns. Any
  sender-side benchmark built on these checks needs a number-unit normalisation, pre-registered
  for both forms.
- The trap review was done by the session. It was blind to arm, but the session had read the
  analysis summary (arm counts) first. Every one of the 33 items was a plain "excluded" or "not
  applicable" listing, so the call was not close.
- The `prose_digest` structure control was not run. With no correctness difference between the
  forms, it could only explain the trap-mention difference.
