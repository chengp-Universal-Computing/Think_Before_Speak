# EXP-0021: Does a coverage-oriented elicitor recover values a tight handoff lost? (H-0004, candidate)

- Date: 2026-11-03, runner session 11 of Cycle 1 (testing and verification phase). Same session as
  EXP-0020.
- Why: in EXP-0020 the product's request elicitor did not help a tight handoff carry more values
  than a plain revision pass (30.44 against 30.42, p = 0.50). The exploratory reading found two
  things:
  - questions that pointed at a lost value recovered it (27 times in 45, against 5 in 45);
  - only 15 of the 93 lost values drew such a question.

  The request guideline asks about openness in what is written, but a lossy handoff's problem is
  omission. ADR-0003 addendum 4 therefore proposes one cheap test of a coverage-oriented elicitor:
  for each deliverable in the work order, ask for the values it needs that the note does not state.
- **Status of the evidence.** The candidate was designed after seeing EXP-0020 on this dev task, so
  a pass is dev evidence only. Before any product claim it needs fresh tasks, and blind labels of
  whether its questions are needed.
- Code: `research/experiments/exp_0021.py`, which holds the guideline and reuses `exp_0020` for
  everything else.

## Pre-registration (written before any EXP-0021 output existed; see Runs for the times)

**The only change from EXP-0020: the guideline.** The candidate runs through the product's
`ModelElicitor` class with model haiku, the class's system prompt, prompt template and 2 attempts.
Only `guideline=exp_0021.GUIDELINE` is replaced, verbatim:

> The text below is a handoff: a note a sender wrote for a colleague, followed by the work order
> the colleague must carry out. The colleague will do the work using only this text. They cannot
> ask the sender, cannot see the conversation the note was written from, and cannot look anything
> up.
>
> Your job is to find what the colleague would still need. For each deliverable the work order
> asks for:
> 1. Think about what a correct, complete deliverable of that kind must contain: the specific
>    names, identifiers, numbers, times and other concrete values that someone would have to write
>    into it.
> 2. Check whether the note states each of those values.
> 3. For each value the deliverable needs that the note does not state, ask one question that
>    names exactly the value needed. Ask first about the values whose absence would most likely
>    make the deliverable wrong.
>
> Ask about values the work needs, not about wording. Do not ask about anything the note already
> states, about choices the work order leaves to the colleague, or about general practice that a
> professional would know. Do not guess the answers.
>
> Give each question the kind `missing_information`. For the span, copy verbatim the shortest part
> of the text the missing value belongs to: a phrase from the note, or the deliverable's name in
> the work order.

The guideline is generic. A test checks that it names none of the observed losses or task terms:
429, DNS, Slack, host, flag, queue, retention, freeze, unlock, status, channel, code, or the
services.

**Unchanged from EXP-0020** (by reusing `exp_0020`, whose registered hash is unchanged):
- the 12 drafts (EXP-0019 `nl150`, 29.25 of 37 values);
- the elicitor's input (`elicitor_text`: the draft, then the work order; never the thread);
- the handling of a ready draft (sent unchanged) and of an elicitation failure (the draft leaves
  both arms);
- the revision prompt (`revision_prompt`), with a **concurrent control** that gets the same
  prompt with no questions;
- 3 revisions per arm per draft, interleaved, with one retry on a CLI error;
- EXP-0018 fidelity (37 scored values);
- `exp_0020.analyze`.

**Rules (EXP-0020's, unchanged).** Paired by draft, a one-sided exact sign-flip test over all 2^n
sign assignments, alpha 0.05:
1. **Values**: `elicitor` (coverage) carries more values than `control`.
2. **Values per 100 words**: `elicitor` carries more values per 100 words than `control`.

What a result means:
- **Both pass**: on this dev task, the coverage candidate beats a plain revision pass, and not by
  being longer. It carries into Cycle 2 with a fresh-task test and blind need-labels. No product
  claim and no change to `tbs/model_elicitor.py` or its guideline follow from it.
- **Rule 1 passes and rule 2 fails**: the gain is length. Not supported.
- **Rule 1 fails**: not supported. H-0004 then has no support from either elicitor in the
  handoff setting.

In every case Cycle 1's handoff research line closes after this test (ADR-0003 addendum 4).

Reported, not decisive: everything `exp_0020.analyze` reports, which covers:
- each arm against the draft;
- words and over-budget counts;
- values recovered and dropped, and values lost by check;
- questions per draft and their kinds;
- the all-49-values sensitivity;
- cost.

A descriptive comparison with EXP-0020's arms is also reported. It is not concurrent, so it is not
a rule.

**Registered code** (sha256 before any EXP-0021 output):

| File | sha256 prefix |
|---|---|
| `research/experiments/exp_0021.py` | `a6281994629c` |
| `tests/test_exp_0021.py` | `f6edc0547a95` (3 tests) |
| `research/experiments/exp_0020.py` | `9f2a042f69de` (unchanged since EXP-0020's registration) |
| `tbs/model_elicitor.py` | `f2c0966720d1` (unchanged) |

## Runs (real)

- Order: the record was written at 14:40:16Z (file time) and the elicitor started at 14:40:19Z. No
  EXP-0021 output existed before the record was written.
- Elicitor: `python3 -m research.experiments.exp_0021 elicit --sha256 f5c642c9...`
  - 14:40:19Z, 26.4 s. 12 calls, 0 retries, 0 failures, $0.023 (`EXP-0021/elicitor.json`).
  - Prompt hash `sha256:abf50b3aad1068e2`, which differs from EXP-0020's `8b800473...` only by the
    guideline. The CLI reported `claude-haiku-5-5`.
- Revisions: `python3 -m research.experiments.exp_0021 revise --sha256 f5c642c9...`
  - 14:40:48Z, 280.4 s. 72 calls, 0 errors, 0 retries, $0.46 (`EXP-0021/revisions.json`).
  - The CLI reported `claude-haiku-5-5`.
- Analysis: `python3 -m research.experiments.exp_0021 analyze --sha256 f5c642c9...` wrote
  `EXP-0021/analysis.json`.
- Total cost: $0.48.

## Results (real output of `exp_0021 analyze`)

**The coverage elicitor.** No draft was ready and no call failed. It raised 5 to 9 questions per
draft (mean 6.25), 75 in all, every one `missing_information` with a verbatim span.

| Arm | Handoffs | Carried values: mean (sd, range) | Per 100 words | Words: mean (range) | Over 150 | Recovered / dropped vs draft |
|---|---|---|---|---|---|---|
| draft (EXP-0019 `nl150`) | 12 | 29.25 (1.60, 26 to 31) | 19.67 | 149.3 (134 to 163) | 5 | - |
| `elicitor` (coverage) | 36 | 30.61 (1.32, 28 to 33) | 19.17 | **160.3** (145 to 191) | **30** | 1.56 / 0.19 |
| `control` | 36 | 30.42 (1.08, 28 to 32) | **20.23** | 150.5 (140 to 163) | 15 | 1.17 / 0.00 |

- **Rule 1 (values), coverage > control: mean difference +0.19 values per draft; drafts 7 better, 4
  worse, 1 tied; p = 0.29. Fail.**
- **Rule 2 (values per 100 words), coverage > control: mean difference -1.07; drafts 1 better, 11
  worse; p = 0.9995. Fail.**
- **Decision (registered): the coverage candidate's questions add no values beyond a plain revision
  pass. Not supported.** H-0004 has no support from either elicitor in the handoff setting.
- Reported, not decisive:
  - **The plain revision pass replicates.** Control beats the draft by +1.17 values (11 / 0 / 1,
    p = 0.0005), with a mean of 30.42 at 150.5 words. EXP-0020's concurrent control gave +1.17,
    11 / 0 / 1, p = 0.0005 and 30.42 at 150.3 words.
  - The coverage arm also beats the draft, by +1.36 (10 / 1 / 1, p = 0.002), at about 11 more
    words.
  - Guided revisions are longer than control ones: +9.7 words, longer for 10 of 12 drafts
    (p = 0.001).
  - On all 49 required values, the values rule gives the same result (+0.19, 7 / 4 / 1, p = 0.29).
- Values lost, of 36 revisions per arm (drafts: of 12):

  | Check | Value | Draft | `elicitor` (coverage) | `control` |
  |---|---|---|---|---|
  | W02.k1 | old (source) host | 12 | **18** | 33 |
  | W03.k7 | warning Slack channel | 10 | 23 | 26 |
  | W02.k7 | write-freeze flag | 12 | 36 | 36 |
  | W02.k14 | DNS record | 12 | 36 | 36 |
  | W04.k11 | HTTP 429 on limit | 10 | 30 | 30 |
  | W01.k18 | prod queue | 10 | 29 | 27 |
  | W02.k13 | retention | 11 | 33 | 33 |
  | W04.k6 | Enterprise burst capacity | 7 | 8 | 6 |

- **Cost.**

  | | Calls | Input / output tokens per call | Dollars | Seconds per call |
  |---|---|---|---|---|
  | Coverage elicitor calls | 12 | 1,960 / 3,018 | 0.023 | 18.1 |
  | `elicitor` revisions | 36 | 20,120 / **13,421** | 0.311 | 54.8 |
  | `control` revisions | 36 | 19,804 / 7,791 | 0.150 | 30.8 |

  Per draft, the guided path cost $0.028 against $0.012, 2.2 times as much.
- **Descriptive comparison with EXP-0020.** This is not concurrent, so it is not a rule. The request
  elicitor arm carried 30.44 values at 160.5 words, and the coverage arm 30.61 at 160.3. Both
  controls carried 30.42.

## Exploratory (not pre-registered)

- **What the questions asked.** I read the four drafts r0 to r3 in full (non-blind). Most
  coverage questions repeat the request elicitor's topics:
  - which bake follows which step;
  - when the unlock happens;
  - evaluation windows;
  - batch cost per address;
  - the day the monthly quota resets.

  None asked for the DNS record, the prod queue or the 429 status. The per-check table agrees: the
  coverage arm lost those values exactly as often as the control did (36 / 36, 29 / 27, 30 / 30).
- **The question's target matters.** I listed every question that mentions the source, a host, the
  freeze or the unlock.
  - 4 drafts asked for the source instance by name (r2, r6, r8, r9), and 2 asked for its Postgres
    version (r0, r3). The coverage arm recovered the old host in 18 of 36 revisions, against 3 of
    36 for the control.
  - All 6 "unlock" questions (r0, r2, r4, r8, r9, r11) asked *when* the unlock happens, not *what*
    it is. The write-freeze flag was recovered 0 times in 36. In EXP-0020, the "what is unlock?"
    questions recovered it 10 times in 24.

  The reviser answers what is asked.

## Interpretation

1. **Neither elicitor beats a plain second pass.** With the request guideline (EXP-0020) or a
   coverage guideline (EXP-0021), haiku's questions do not make a 150-word handoff carry more
   values than a revision pass that has no questions. Both guided arms write about 10 words more
   and cost about twice as much. Per word, they are worse.
2. **A plain revision pass is the robust effect.** It adds about 1.2 values at the same length, and
   it replicated exactly in two concurrent controls. A sender that rereads the thread against its
   draft recovers values without being asked anything.
3. **Why the questions do not help.** The elicitor sees only the draft and the work order. It can
   ask about what is visibly open, but not about what it cannot know is missing. A runbook "needs a
   DNS record" only if you know the cutover repoints one. Questions that do point at a lost value
   recover it (EXP-0020 exploratory; the old host here), but these elicitors rarely produce them.
   The extra questions cost words under a binding budget.
4. **Cycle 1's handoff research line closes** (ADR-0003 addendum 4). In this programme's dev
   tasks:
   - handoff form has no effect beyond length (H-0001, H-0007);
   - loss appears only under tight budgets;
   - elicitation before sending does not reduce it more than a plain revision pass (H-0004).

## Limitations

- Same as EXP-0020: one synthetic dev task; one model (haiku) for drafts, elicitation and revision;
  12 drafts; fidelity only, with no receivers; a binding 150-word budget.
- The coverage guideline was written once, after EXP-0020, and not tuned. A different coverage
  prompt or a stronger elicitor model might ask better questions. That is untested.
- The elicitor never sees the thread, by design: it stands for the receiver's view. An elicitor that
  compared the draft with the thread would be a different tool (closer to the plain revision pass,
  which does see the thread).
