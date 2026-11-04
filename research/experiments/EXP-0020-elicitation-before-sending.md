# EXP-0020: Does elicitation before sending recover values a tight handoff lost? (H-0004)

- Date: 2026-11-03, runner session 11 of Cycle 1 (testing and verification phase).
- Why: H-0004 says elicitation before composing reduces downstream rework. Every earlier attempt
  to test it had no headroom: receivers with the whole thread were at the ceiling, and at natural
  length no sender lost a value (EXP-0018). Loss does exist at a 150-word budget on the merged
  four-artifact task: EXP-0019's 12 haiku notes carried 29.25 of 37 scored values (26 to 31). They
  mostly lost identifiers: W02.k1, k7, k13, k14, W01.k18, W03.k7 and W04.k11. ADR-0003 addendum 3
  names this as the next test. It tests the part of TBS that has support (the model elicitor,
  H-0005) on the handoff problem.
- Code: `research/experiments/exp_0020.py`, which reuses EXP-0018's handoff builder and fidelity,
  `exp_0015`'s call runner, `blind_sender`'s sender prompt and the product's
  `tbs/model_elicitor.py`.

## Decision: the product's elicitor as-is

The model elicitor's guideline (`tbs/prompts/elicitation_v2.md`) was written for requests, not
handoffs. It is used **unchanged**: same guideline, system prompt and template, model haiku, the
class's default 2 attempts. This is the honest product test: TBS elicits the meaning of a message
before it is sent, and this is the elicitor the product ships (`tbs elicit --model haiku`).

- What fits: the guideline's receiver "was not present in earlier conversations ... unless the text
  states them", which is a handoff receiver's position.
- Known mismatches, recorded before any output:
  - most lost values are omitted, not referenced vaguely, and the guideline asks for
    `missing_information` "sparingly";
  - the guideline's receiver "can open the project and find anything the text names explicitly",
    which the colleague here cannot.

  Both could make the elicitor under-ask. A handoff-specific guideline would be a new candidate
  that needs its own validation first, so it is not part of this test.

## Pre-registration (written 2026-11-03T14:25Z, before any EXP-0020 output existed)

**Task.** The frozen EXP-0018 merged task, `research/benchmarks/multi_artifact_pilot/tasks.json`,
sha256 `f5c642c9d1647561db32728e775a63daf9dcdda5cffd1e8ccbe53bd1d3a3c439`, unchanged.

**Drafts.** EXP-0019's 12 `nl150` haiku notes (`EXP-0019/senders.json`, sha256 prefix
`2242b7dc6359`), unchanged. A test pins their mean to 29.25 carried values.

**Elicitation.** One `ModelElicitor("haiku").ask(text)` per draft. `text` is all the colleague will
get: the draft, a blank line, then `Work order: ` and the work order. The elicitor never sees the
thread.
- A **ready** draft (an empty issue list) is sent unchanged in the elicitor arm, as the product
  would send it.
- An **elicitation failure** (no parsable reply after the class's 2 attempts) is a validity
  count. The draft leaves both arms.

**Revision.** Isolated haiku `claude -p` calls (no tools, empty temporary cwd) with
`blind_sender.SENDER_SYSTEM`. The prompt is the exact EXP-0019 sender prompt (the 150-word brief,
the thread and the work order), followed by the draft, "Before it is sent, check the draft against
the thread.", and a request to revise it within the same word limit, replying with only the note.
- **`elicitor`** arm: the request also lists the elicitor's questions, numbered (a blank question
  gets `model_elicitor.to_result`'s default).
- **`control`** arm: the same request with no questions. A test checks that the two prompts differ
  only by the questions block.

There are **3 revisions per arm per draft**, with the arms interleaved in the job order. A CLI error
or timeout is retried once, and a written reply is final.

**Fidelity.** EXP-0018's measure, unchanged (`exp_0018.build_handoff`): the 37 scored values, each
matched on the text as written or its normalised form. Words are the note's words, which are what
the receiver reads.

**Rules.** For each draft, take the mean over its handoffs in each arm. The comparison is paired by
draft: a one-sided exact sign-flip test over all 2^n sign assignments of the per-draft differences,
alpha 0.05.
1. **Values**: `elicitor` carries more values than `control`.
2. **Values per word**: `elicitor` carries more values per 100 words than `control` (the EXP-0019
   lesson: judge on what the receiver reads).

What a result means:
- **Both pass**: H-0004 is supported on this dev task. Elicitor-guided revision carries more values
  than a plain revision pass, and not by being longer. Fresh tasks and receivers come before any
  claim.
- **Rule 1 passes and rule 2 fails**: the gain is length. H-0004 is not supported.
- **Rule 1 fails**: the questions add no values beyond a plain revision pass at this budget. H-0004
  is not supported here.

Rule 2 is conservative: a revision that gains values with a few more words can fail it while
beating what length alone would add. With both arms on the same 150-word limit, the words should
differ little, and they are reported.

Reported, not decisive:
- `control` against the draft, and `elicitor` against the draft (does a revision pass help?);
- words per arm (`elicitor` against `control`) and over-budget counts;
- values recovered and dropped against each handoff's own draft, and values lost by check;
- the elicitor's issues per draft, kinds, the ready count, failures and the verbatim-span share;
- the values rule on all 49 required values (sensitivity);
- cost: input plus output tokens, dollars and seconds for the elicitor calls and for each arm's
  revision calls.

No receivers: in EXP-0018 receivers stated 98% of carried values and 7 to 10% of lost ones, so
sender fidelity is what this test is about. 12 pairs give a smallest possible p of 1/4096; a pass
needs a consistent advantage across drafts.

**Registered code** (sha256 at 14:25Z, while no EXP-0020 output existed):

| File | sha256 prefix |
|---|---|
| `research/experiments/exp_0020.py` | `9f2a042f69de` |
| `tests/test_exp_0020.py` | `c2ee883dab56` (6 tests) |
| `research/experiments/exp_0018.py` | `0e9234cdbc44` (unchanged since EXP-0018) |
| `research/experiments/exp_0015.py` | `aa8feb822030` (unchanged) |
| `research/benchmarks/blind_sender.py` | `4d00afd4190d` (unchanged) |
| `tbs/model_elicitor.py` | `f2c0966720d1` (unchanged) |
| `tbs/prompts/elicitation_v2.md` | `1af12c03e4a5` (unchanged) |

## Runs (real)

- Order: the record file's time is 14:24:26Z (the header rounds it to 14:25Z), and the elicitor
  started at 14:24:38Z. No EXP-0020 output existed before the record was written.
- Elicitor: `python3 -m research.experiments.exp_0020 elicit --sha256 f5c642c9...`
  - 14:24:38Z, 27.3 s. 12 calls, 0 retries, 0 failures, $0.028 (`EXP-0020/elicitor.json`).
  - Prompt hash `sha256:8b800473cb7acebf`. The CLI reported `claude-haiku-5-5`.
- Revisions: `python3 -m research.experiments.exp_0020 revise --sha256 f5c642c9...`
  - 14:25:11Z, 366.8 s. 72 calls, 0 errors, 0 retries, $0.62 (`EXP-0020/revisions.json`).
  - The CLI reported `claude-haiku-5-5`.
- Analysis: `python3 -m research.experiments.exp_0020 analyze --sha256 f5c642c9...` wrote
  `EXP-0020/analysis.json`.
- Total cost: $0.65.

## Results (real output of `exp_0020 analyze`)

**The elicitor.** No draft was ready and no call failed. It raised 4 to 10 issues per draft (mean
6.8), 82 in all: `missing_information` 47, `vague` 18, `dangling_reference` 14, `unquantified` 2
and `undefined_acronym` 1. Every span was verbatim.

| Arm | Handoffs | Carried values: mean (sd, range) | Per 100 words | Words: mean (range) | Over 150 | Recovered / dropped vs draft |
|---|---|---|---|---|---|---|
| draft (EXP-0019 `nl150`) | 12 | 29.25 (1.60, 26 to 31) | 19.67 | 149.3 (134 to 163) | 5 | - |
| `elicitor` | 36 | 30.44 (1.70, 26 to 33) | 19.05 | **160.5** (140 to 199) | **28** | 1.64 / **0.44** |
| `control` | 36 | 30.42 (1.23, 28 to 32) | **20.27** | 150.3 (138 to 165) | 16 | 1.19 / 0.03 |

- **Rule 1 (values), elicitor > control: mean difference +0.03 values per draft; drafts 4 better, 5
  worse, 3 tied; p = 0.50. Fail.**
- **Rule 2 (values per 100 words), elicitor > control: mean difference -1.21; drafts 2 better, 10
  worse; p = 0.998. Fail.**
- **Decision (registered): the elicitor's questions add no values beyond a plain revision pass.
  H-0004 is not supported here.**
- Reported, not decisive:
  - **A plain revision pass helps.** Control beats the draft by +1.17 values at the same length
    (11 drafts better, 0 worse, 1 tied; p = 0.0005; 150.3 against 149.3 words).
  - The elicitor arm also beats the draft, by +1.19 (11 / 1 / 0, p = 0.003), but with 11 more
    words.
  - Guided revisions are longer than control ones: +10.2 words, longer for all 12 drafts
    (p = 0.0002).
  - On all 49 required values, the values rule gives the same result (+0.03, 4 / 5 / 3, p = 0.50).
- Values lost, of 36 revisions per arm (drafts: of 12):

  | Check | Value | Draft | `elicitor` | `control` |
  |---|---|---|---|---|
  | W02.k7 | write-freeze flag | 12 | **25** | 36 |
  | W03.k7 | warning Slack channel | 10 | **20** | 24 |
  | W04.k11 | HTTP 429 on limit | 10 | **26** | 30 |
  | W04.k6 | Enterprise burst capacity | 7 | 9 | **4** |
  | W01.k18 | prod queue | 10 | 32 | **28** |
  | W02.k14, k1, k13 | DNS record, old host, retention | 12, 12, 11 | 36, 34, 33 | 35, 36, 33 |

  Guided revisions dropped 16 values their draft carried (W01.k5, k18 and k19, W02.k2 and k5,
  W03.k1, k2 and k7, W04.k10). Control revisions dropped 1.
- **Cost.**

  | | Calls | Input / output tokens per call | Dollars | Seconds per call |
  |---|---|---|---|---|
  | Elicitor calls | 12 | 3,063 / 3,381 | 0.028 | 18.0 |
  | `elicitor` revisions | 36 | 20,080 / **18,534** | 0.403 | 74.2 |
  | `control` revisions | 36 | 19,803 / 8,093 | 0.218 | 32.1 |

  Per draft, the guided path cost $0.036 against $0.018: twice as much, mostly in revision output
  (hidden reasoning).

## Exploratory (not pre-registered; `research/experiments/exp_0020_explore.py`)

The keyword rules below were written after reading the questions, so this reading is non-blind.
- **A question that points at a lost value recovers it.**
  - 8 drafts asked what "unlock" is, or about the freeze. Both point at the write-freeze flag
    (W02.k7), which is set at the freeze and removed at the unlock. In those drafts, guided
    revisions recovered the flag 10 times in 24, and control revisions 0 times in 24. In the other
    4 drafts the counts were 1 in 12 and 0 in 12.
  - 4 drafts asked which Slack channel gets the warnings (W03.k7). There, guided revisions
    recovered the channel 12 times in 12, and control revisions 5 times in 12. In the other 6
    drafts that lost it: 1 in 18 and 2 in 18.
  - A second, broader keyword search found three indirect pointers:
    - r10 asked "what happens to requests beyond" the burst. That points at the 429 status
      (W04.k11), which all 3 guided revisions recovered (control 0 of 3).
    - r5 asked about the old primary's read-only period, and r11 asked which Postgres versions
      are upgraded. Both point at the old host (W02.k1), recovered 1 time in 3 each (control 0 of
      6).
  - Over all 15 (draft, value) pairs where a question pointed at a lost value, guided revisions
    recovered the value 27 times in 45, and control revisions 5 times in 45.
- **Few questions point at what was lost.** Only 15 of the drafts' 93 lost values drew a question.
  No question pointed at the DNS record, the prod queue or a lost retention period. Most questions
  asked about what the draft states but leaves open (which bake follows which step, time zones,
  evaluation windows, "combined" across what). The request guideline is built to find exactly
  that.
- The guided reviser answered those questions too: on average it wrote 10 words more and dropped
  more values. Its gains on the targeted values were offset by smaller gains elsewhere (Enterprise
  burst capacity recovered 12 times against the control's 17, and the prod queue 0 times against
  2).

Command: `python3 -m research.experiments.exp_0020_explore targeted` (and `by-check`).

## Interpretation

1. **The product's elicitor, used as-is before sending, does not make a tight handoff carry more
   values than a plain second pass.** Both passes add about 1.2 values to a 150-word draft. The
   guided one spends 10 more words and twice the cost to do it.
2. **The mechanism works where it is aimed.** A question that names a lost value's referent
   recovers that value most of the time (exploratory). But a request elicitor looks for openness
   in what is written ("which bake follows which step?"), while a lossy handoff's problem is what
   is left out (a host, a flag, a status code). On this task its questions rarely point there.
3. **For handoffs, the useful question is coverage:** what the work order needs that the handoff
   does not state. That is a different elicitation task from the one the v2 guideline defines.
   A coverage-oriented elicitor is a new candidate, proposed here from dev data. A test on these
   drafts would be dev evidence only.
4. **A plain revision pass is a cheap, measured gain** in this setting: +1.17 values at the same
   length (reported, not a registered rule). This is the comparison any future elicitor arm has to
   beat.

## Limitations

- One synthetic dev task, and one model (haiku) for drafts, elicitation and revision. There are 12
  drafts and 3 revisions per arm. The unit of inference is the draft.
- Fidelity only, with no receivers. In EXP-0018, receivers stated 98% of carried values and 7 to
  10% of lost ones.
- The 150-word budget binds. Every value added displaces words, so a question about content that is
  not scored has a real cost here. Without a budget there is nothing to recover (EXP-0018).
- The elicitor saw the draft and the work order, but not the receiver's instructions.
- The control is a revision pass, as ADR-0003 specified. Comparisons with the unrevised draft are
  reported, not registered.
