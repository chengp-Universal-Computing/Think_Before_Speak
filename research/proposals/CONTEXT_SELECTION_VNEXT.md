# Context Selection vNext: a sender design (proposal, PENDING the founder)

**Status: PROPOSED.** Written 2026-11-06 by runner session 4 of Cycle 05 (`run-28617b6b`) for the
founder's decision D-01 and taskbook v3.1 §10. Nothing here is approved, built or measured. No
experiment was run for it: it is written from committed records. Its companion,
`research/proposals/BENCHMARK_VNEXT_PREREGISTRATION.md` (to be written), will define how this design
is tested. Taskbook line 858: "Any new confirmatory benchmark must wait until the required frozen
evaluation assets and approval are in place." Its first version was fact-checked by a fresh context
(19 findings, none high; `research/review/c05/session04-factcheck-csv/FINDINGS.md`), and this version
answers them, together with the problems a third context found in the fixes
(`research/review/c05/session04-factcheck-fixes/FINDINGS.md`). Not yet independently reviewed.

Citations: "FINAL:N" is `reports/FINAL_RESEARCH_REPORT.md` line N at `dde1634`; "E34:N" is
`research/experiments/EXP-0034-cross-context-v2-preregistration.md` line N; "E34 plan:N" is
`research/experiments/EXP-0034/analysis_plan.md` line N; "E44:N" is
`research/experiments/EXP-0044-cross-context-v3-preregistration.md` line N.

## 1. The question this design serves

D-01: help a sender identify and transmit the information the recipient needs to understand and
carry out the task, distinguishing essential information, optional background, dependencies,
current values, historical or rejected values, explicit constraints, missing information and
uncertain inferences. Taskbook §10 separates two questions, and this design serves the first:

1. Does better context selection improve communication?
2. Does concept formatting add anything when the selected information is identical?

## 2. What the first run found

| Finding | Numbers | Source |
|---|---|---|
| Selection, not form, carried the saving | On the authors' workspaces, with haiku receivers at G0 and 8 held-out tasks, a closure of the concepts the message references matched full context (108 of 110 required checks against 106 of 110) at 0.482 of its input tokens; a prose digest of the same content at the same length did as well (Q2, +0.009) | FINAL:127 (EXP-0024) |
| Form had no effect at matched length | H-0001 not supported; a packet does not beat a length-matched note (p = 0.72) | FINAL:176-179 (EXP-0019, EXP-0024 Q2) |
| From the right starting concepts the closure keeps success | on 12 fresh held-out tasks, the author's closure: success 0.976 against full context's 0.963, at 0.531 of its input tokens, so Q1 is not replicated, on tokens only (the bound was 0.5) | FINAL:128 (EXP-0034) |
| The automatic sender path lost the values | a blind model sender's workspace compiled by linker v1 (arm 3S) succeeded 0.378, against 0.982 for a natural-language digest (arm 5) | FINAL:128 (EXP-0034 Q5, Q6) |
| On arm 3S, receivers passed what the packet carried | arm 3S carried 31 of 82 counted values; haiku passed 62 of 62 checks on carried values and 0 of 102 on values not carried, sonnet 61 of 62 carried. Other arms pass some values they do not carry: arm 3L 18 of 62, and arms 2 and 3 their derived checks, by computing them | E34:1029-1032, 1050-1058 |
| Linker v1 finds the concepts a message names, but not at the registered precision | recall 0.855 and precision 0.890 (EXP-0024 Q4), 0.892 and 0.857 (EXP-0034 Q4); by EXP-0024's failure review, which no harness case reproduces, 28 of arm 3L's 30 omitted values over G0 and G1 trace to linker v1 (20 missed mentions, 8 one mislink); the other 2 are a derived amount the receiver did not compute | FINAL:129; EXP-0024 record lines 1529-1537 |
| Linker v2 raised success but was not better by its registered rule | development: carried values 44 to 65 over 14 blind senders' workspaces at 1.243 times linker v1's characters. Held out (EXP-0044 Q9): success 0.597 (3S2) against 0.287 (3S), not better, the size and forbidden conditions failing; against the other arms, 0.597 and 0.287 against 0.992 (arm 5) and 1.000 (full context) | FINAL:520-521; E44:825, 829-832; `research/candidates/AUDIT-0001-linker-v2.md` |
| On the digest arm, receivers kept out fewer old values | arm 5 carried 80 of 82 values; haiku kept out 80 of 144 superseded or distractor values on arm 5, against 111 on arm 3 and 107 on arm 2, a reported difference that no registered question compares. The record suggests a cause: "A digest that mentions old values may let a receiver copy them." These counts use checker v1's forbidden patterns, which EXP-0047 found to count mentions on arm 3S | E34:1039-1044, 1056; FINAL:584-588 |
| The checker read mentions as uses | two blind readers classed all 32 of EXP-0034 arm 3S's wrong values as checker misses, and agreed on 32 of 32: the right value was used, and the old or rejected value was mentioned under the packet's own "previous" or "rejected" framing; one item is borderline (haiku H16 r0 r1) | FINAL:581-588 (EXP-0047) |

Values 0.2's token result (no loss at about 22% fewer input tokens on author packets, and about 16%
on sender-built packets; FINAL:130) is a rendering result. This proposal reads it as not bearing on
selection.

## 3. Why the automatic senders omitted values (diagnosis)

Taskbook §10 asks why the earlier linkers omitted critical values. **The records state one cause,
C2**, the link between the message's words and the workspace's names (E34:1036-1037 and 1114-1115;
the EXP-0024 record, lines 1529-1536; FINAL:129). C1 and C3 are this proposal's inferences from what
the arm designs lacked; no record measures them. C4 is a lesson about measurement, and a risk for
digests, rather than a cause of omission. The design is meant to answer all four.

- **C2. Surface matching between two vocabularies (stated by the records).** "The cause is
  upstream: linker v1 links the message's descriptions to few of the blind sender's concept names.
  On H12 it linked none, so the packet holds no concept" (E34:1036-1037). And: "What the next
  candidate must fix is the link between the message's words and the workspace's names"
  (E34:1114-1115). On the authors' workspaces, 28 of arm 3L's 30 omitted values trace to linker v1:
  8 to one mislink, 20 to missed mentions (EXP-0024 record, lines 1529-1536). Linker v2's code review
  found a possessive cut that yields false links (F1; the false links are in the F1 entry of
  `research/review/records/REV-0008.json`), and heads that take in verbs, so that a second concept in
  the tail is never linked (F2; FINAL:524-526). These are code-review defects, not measured causes of
  EXP-0044's results.
- **C1. A workspace built without the message (inferred from the design).** Arm 3S's sender built its
  workspace from the context documents only: "not the message, the work order, the referents or any
  budget" (E34 plan:53-56). Linker v1 and the closure then compiled the message over that workspace
  (E34 plan:67-69). Arm 5's writer saw the full context and the message (E34 plan:70-74). No record
  cited here measures what the blind workspaces lacked. In EXP-0044, with both linkers over the same
  blind sender workspaces, linker v2 raised success from 0.287 to 0.597 (E44:825), so linking accounts
  for at least part of the loss there.
- **C3. No coverage check before sending (inferred from the design).** No step of arms 3L and 3S
  checked the packet against what the task needs before it was sent. Unresolved and ambiguous
  mentions were listed as open questions (E34 plan:52), which flags names the linker could not
  resolve, not values the task needs. On arm 3S, haiku then passed 62 of 62 carried results and 0 of
  102 not carried (E34:1031-1032).
- **C4. Mention against use (a lesson about measurement).** The forbidden-value check counted old
  or rejected values mentioned under the packet's own "previous" or "rejected" framing as wrong
  values (EXP-0047; FINAL:584-588), and on the digest arm, receivers kept out fewer old values; the
  record suggests that old values the digest mentions "may let a receiver copy them" (E34:1039-1044;
  reported, not registered). This design therefore requires a sender that carries history to mark
  which value is current, and an evaluator that scores uses, not mentions: a design rule, not a
  finding.

Not supported as a cause: the closure from the author's concepts (arm 3 carried 70 of 82 values, as
many as full context; E34:1052-1053), and the receivers' reading: "The rendering and the receivers
are not the problem" (E34:1115). One caveat: 2 of arm 3L's 30 omitted values were a derived amount
that the receiver did not compute, although the concept was linked right (EXP-0024 record, line 1537).

## 4. The design

Taskbook §10's pipeline: **Raw User Intent → Concept Elicitation → Context Selection → Coverage
Verification → Recipient-Specific Rendering.** One intermediate object joins the stages.

### 4.1 The Selected Fact Set

A **Selected Fact Set** (SFS) is the sender's selection for one message, independent of any
rendering. Each fact has:

| Field | Meaning |
|---|---|
| `id` | stable within the set |
| `statement` | one self-contained sentence |
| `key`, `value` | optional: the thing a value belongs to, and the value as written in the source |
| `status` | `current`, `historical`, `rejected`, `superseded`, `hypothetical` or `unknown` (taskbook §10) |
| `role` | `essential`, `background`, `dependency`, `constraint`, `missing` or `inference` (D-01's categories) |
| `source` | the document and the verbatim span the fact rests on; empty only for `missing` facts and sender answers |
| `derived_from` | for a derived value, the ids it is computed from |
| `uncertain` | true for an inference the sources do not state |

D-01's eight categories map onto `role` and `status`: current values are `status: current`;
historical or rejected values are `historical`, `rejected` or `superseded`; missing information is
`role: missing` with `status: unknown`; uncertain inferences are `role: inference` with
`uncertain: true`.

### 4.2 The stages

| Stage | Input | Output | Kind | Meant to answer |
|---|---|---|---|---|
| Concept Elicitation | raw intent | the intent plus answers to at most a few targeted questions | model-backed, with the deterministic elicitor as a control | asks only where a missing fact would change the task (taskbook §10); each answer becomes a fact with the sender as its source |
| Context Selection | intent, answers, permitted context | a draft SFS | hybrid: a model proposes facts **seeing the message and the context**; deterministic code checks that each `source` span occurs verbatim and expands dependencies through the concept graph | C1, C2 |
| Coverage Verification | draft SFS | the SFS, or a list of gaps | deterministic first: every span exists; at most one `current` value per `key`; every `derived_from` id exists; every `missing` fact carries a question; optional model-backed check that the task's needs are covered, reported apart | C3, C4 |
| Recipient-Specific Rendering | SFS, recipient | prose, a TBS packet, a structured task handoff or a portable package | deterministic renderers; every rendering states each fact's status in words | C4 |

Two properties would make the design testable:

- **Selection and rendering would be separate functions of the SFS.** The same SFS could be rendered
  as prose (benchmark arm C) or as a TBS packet (arm D), and a deterministic fact-identity check would
  confirm that both carry exactly its facts. This is the isolation taskbook §11 asks for.
- **Every fact would point at its source.** A fact whose span does not occur in the permitted
  context would be refused before rendering, which would bound fabrication and make coverage
  checkable against gold.

### 4.3 What exists and what is new

| Piece | Exists | New |
|---|---|---|
| Concepts, workspaces, closure, the 0.2 packet with its markdown rendering, portable package | `tbs/concept.py`, `tbs/workspace.py`, `tbs/closure.py`, `tbs/packet02.py`, `tbs/package.py`; the other renderings are candidates in `tbs/candidates/` (values 0.2 is not approved, D-02) | none for the design |
| Elicitation | `tbs/elicitation.py` (deterministic), `tbs/model_elicitor.py` (model-backed; its docstring says "candidate, opt-in") | a materiality rule for questions |
| Mention linking | linker v1 (`tbs/linker.py`); linker v2 (`tbs/candidates/linker_v2.py`, rejected for promotion, D-03) | replaced as the selector by message-aware selection; kept as controls |
| SFS schema, span check, coverage checks, SFS renderers, fact-identity check | none | first as deterministic benchmark infrastructure with tests (the fourth objective of this cycle, `orchestrator/cycles_c05.json`; taskbook line 854 allows benchmark infrastructure in Cycle 05), moved into `tbs/` only after measurement (D-05: no new features before the priorities) |

## 5. How it would be evaluated

By the companion preregistration, with taskbook §11's arms: A full context; B a conventional model
summary; C the SFS as concise prose; D the same SFS as a TBS packet. C against B tests selection
(question 1); D against C, with identical facts, tests format (question 2). The evaluation principle
is the taskbook's: a shorter message that omits a needed fact is worse, and the cost counted is
end-to-end, clarification and recovery included. Two lessons of the first run would go into the
measures: selection recall against gold facts would be measured apart from task success (C3), and
wrong-value scoring would read uses, not mentions (C4, EXP-0047).

## 6. Risks and limits

- **A model selector may still omit facts.** Taskbook line 736: "Do not presume that simply replacing
  deterministic extraction with LLM extraction guarantees success." Selection recall is therefore a
  primary measure, not an assumption.
- **The span check rejects facts that are true but paraphrased or derived.** Derived values need
  `derived_from`; how strict the span match is (whitespace, case) must be fixed before any run.
- **Status errors are the dangerous ones:** an old value tagged `current` reproduces the stale-value
  failure. Coverage Verification can catch two `current` values for one key, not a single wrong one.
- **Gold facts and labels.** The first run's labels were all Claude models (FINAL:222-224); the
  taskbook asks for independent or human-reviewed labels.
- **Cost.** Message-aware selection is one more model call per message, and it cannot be amortised
  over messages the way a standing workspace could (E34 plan:80 notes the same for arm 5).

## 7. Decisions for the founder (PENDING)

1. Whether this design, with the SFS as the unit of selection, is the direction to test under D-01.
2. Whether the selector may see the message (this design says yes, because of C1).
3. The value-status and role vocabularies of §4.1, which the evaluation would freeze.
4. Who labels the gold facts, and whether a human reviews them.
5. That linker v1 and linker v2 serve only as controls.

Founder decision: ___  Date: ___

## Addendum, 2026-11-06: the independent review (added by runner session 8; the text above is unchanged)

`research/review/c05/proposals/REVIEW.md`, topic `proposals`, of commit `1087174`: **PASS**. Its
check R1 found taskbook §10 (lines 718 to 768) covered except for F7 and F8, and its check R7 found
F10. All three are low.
These notes are PROPOSED and PENDING the founder, and have had no check of their own.

- **F7: which renderings exist, and taskbook line 762.**
  - Line 137 says "the other renderings are candidates in `tbs/candidates/`". That folder holds:
    - `compact_render.py`, which by its docstring is kept for the EXP-0017 driver; the compact
      rendering now lives in `ConceptPacket.render_compact`;
    - the renderings `render02_compact.py`, `render02_values.py` and `render02_values_0_2.py`;
    - linker and elicitation candidates.

    None is a structured task handoff.
  - The SFS code has `render_prose` and `render_packet` only.
  - Of taskbook §10's four renderings, then: ordinary prose (arm C), the Concept Packet (arm D) and
    the portable package (`tbs/package.py`, line 137) exist. The structured task handoff does not.
  - Taskbook line 762, "Do not prefer a more elaborate format merely because it is more
    structured", is not restated in either proposal.
  - New founder decision 6 (after §7 item 5), proposed: prose by default, and another format only where it is
    measured to help that recipient. D-01: "The output format should be selected according to
    measured utility".
- **F8: Coverage Verification.**
  - Line 121 makes the model-backed check that the task's needs are covered optional, yet lists C3
    among the causes the stage answers.
  - Taskbook line 740 asks the stage to "Check whether required facts are present", and the
    deterministic checks cannot do that. So C3 is answered only if that check is adopted, with its
    own measured recall.
  - New founder decision 7: whether the check is a required part of the stage.
  - The preregistration already says that no arm has the check, so C3 is not tested there (its §12
    item 10).
- **F10: a citation.** Line 34's "(the bound was 0.5)" cites FINAL:128, which gives 0.531 but not
  the bound. The bound is at E34:963: "cost (needs ≤ 0.5 of arm 2) ... 0.5309: fails".

## Note, 2026-11-06 (added by runner session 9; the text above is unchanged)

Lines 127 to 128 say a deterministic fact-identity check "would confirm that both carry exactly its
facts". The check built for it (`research/benchmarks/selected_fact_set.identity`) did not do that
for arm D's delivered markdown at `1087174`: it compared the markdown only with a second call of
the same renderer (`research/review/c05/vnext-infra/REVIEW.md`, F1). Since runner session 9 it reads
the facts back from the markdown too (`parse_markdown`). It reads each field by its position, so it
confirms that the renderers wrote the same facts into both texts. Whether a receiver reads a
statement shaped like markdown (a heading, an attribute line) as structure is not something such a
check can confirm: that is the preregistration's §12 item 18, PENDING the founder. Record:
`research/experiments/C05/session09/README.md`.
