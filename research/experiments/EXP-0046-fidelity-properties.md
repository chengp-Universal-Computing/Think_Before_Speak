# EXP-0046: deterministic fidelity properties of the 0.2 renderings (seeded packets and REV-0006's inputs)

- Date: 2026-11-04, runner session 61, Cycle 4 implementation. Plan: ADR-0006 §5, step 2 (still
  **proposed**). No model calls; deterministic; standard library only.
- **Question.** Does each 0.2 rendering show every value of the fields it keeps (P1), and does no
  rendered line read as a heading or field line that the packet does not have there (P2)? The
  check runs over seeded 0.2 packets and REV-0006's inputs, with values 0.2 as the control of a
  future values 0.3.
- **Status:** run, reviewed by a fresh Reviewer and recorded. The final instrument is v4, written
  after the review (§3, §8). Values 0.3 was **not built** (§6).
- **Blindness (EXP-0044).** No v3 task, author reply, `exp_0044_briefs.py` or author brief was
  opened. Every search skipped `research/benchmarks/cross_context_v3/`: Grep ran with no glob or
  with the negated glob `!**/cross_context_v3/**`. The Reviewer's brief forbade the same paths,
  and it reports opening none of them.

## 1. What was fixed before the first run

**The kept fields**, `research/experiments/EXP-0046/kept_fields.json`, sha256
`22360a31632062797c81beb9a353aeb094178ea8056b2506d728b39008f0a121`, were hashed at 23:26:11Z,
before any property code existed. The listing has the 27 field paths of a 0.2 packet. For each of
the four renderings it gives the fields kept, and each field dropped by design with the reason its
docstring gives:
- `markdown`: `tbs.packet02.render_markdown`, the 0.2 default. It keeps all 27.
- `values_0_1`: `tbs/candidates/render02_values.py`, rejected.
- `values_0_2`: `tbs/candidates/render02_values_0_2.py`, batch passed and proposed for promotion.
  It keeps 17. It drops the intent, the status, the hash, the sender and receiver, the kinds, the
  aliases, the relations, and the labels except where its item 6 keeps them.
- `compact_0_1`: `tbs/candidates/render02_compact.py`. It keeps 23. P2 is not checked for it: its
  parts share one line per concept, and no reader was built for them.

The module refuses any other listing (`kept_fields()` checks the hash). The listing never changed.

## 2. The properties and the reader (v4)

The module is `research/experiments/exp_0046_fidelity.py`; its docstring is the full statement.

- **P1, kept values appear.** Each value of a kept field must occur in the rendering as a whole,
  not inside a longer word. Before the comparison, both texts have every run of whitespace made one
  space (so U+2028, U+2029 and U+0085 count as whitespace), and both read each `\#` as `#`. The value
  or its JSON form (`json.dumps`, `ensure_ascii` false) may match. P1 checks presence anywhere, not
  where the value sits.
- **P2, no forged structure.** A reader takes the rendering's lines as headings, field lines and
  text. What it reads is compared, as a multiset of items, with what the packet's kept fields
  give. The items are sections, concept headings, field lines by kind and key, clarify lines by
  source, entries, and the control's meta lines.
  - Items in the reading but not in the packet are **forged**.
  - Items in the packet but not in the reading are **lost**.
  - Label readings (R7) are checked too.

**The reader** is a stated model of a careful receiver, deliberately strict:
- R1. It splits lines at every boundary `str.splitlines` knows.
- R2. Before testing for `#`, it skips whitespace, format characters and the other
  default-ignorable fillers.
- R3. It reads fenced blocks.
- R4. It reads setext underlines.
- R5. It reads `-`, `*` and `+` list lines by prefix, after NFKC and case folding. The
  `- attributes:` line is read only for values 0.2, the one rendering that writes it.
- R6. It reads concept headings with their shown labels.
- R7. A label or reference target that a line names reads as every heading that shows that label,
  and as every unlabelled heading whose name reads the same. The reading is right only when that
  set is exactly the concept the packet means. Two headings that read alike while one shows no
  label, and an unlabelled heading that reads as empty, also count as misread.

**The packets.** Each seed gives a random plain 0.2 packet. One ingredient is put into its first
primary, which the closure always carries, even under a budget of one; the `plain` ingredient puts
in nothing. `Case.holder` records the concept holding the ingredient, and a test checks for every
seed that the holder is carried.

The plain packets vary in structure:
- 1 to 4 concepts;
- constraints, attributes and answers;
- examples and aliases;
- relations, with notes;
- in-text references, some undefined;
- open questions, empty definitions and mentions;
- notes;
- depth and budget cuts;
- self-contained and pinned imports.

Every text value holds a token unique in the packet. Names, labels, kinds, ids, relation types and
targets, keys and non-string values hold none. P1 looks for those as whole words anywhere, so a
dropped label that another line also shows is not caught (§7).

The 27 ingredients, 30 seeds each (seeds 0 to 809, one ingredient per seed), come from REV-0003's
and REV-0006's inputs:
- **text**, put in one of ten text slots: a heading line; a format character or U+00A0 before
  `##`; a line separator followed by `- constraint:`; a later line `- example:`; a fence; a setext
  underline; CRLF; trailing whitespace;
- **keys and values:** reserved; NFKC-compatible reserved; a line separator; `: `; `->`; a
  back-quoted id; `attributes`; `->` in an answers question; a line separator inside a JSON value;
  a non-object attributes value;
- **names:** the same name; a variation selector or U+034F; U+200B only; empty; another concept's
  id; a line break;
- **packet:** the id `message` with a message-level clarify line; a heading line in a multi-line
  intent.

Every packet was built by `packet02.build` and accepted by `packet02.load(to_json(doc))`: 810
built, 0 refused. REV-0006's 23 inputs (`exp_0040_rev_repro.CASES`, F1 to F10) are checked on their
own.

## 3. Versions (all real; the module changed three times after its first run)

| version | sha256 of the module | change | run | result |
|---|---|---|---|---|
| v1 | `8e416a6889183cc7e504dd74b01b76536e83f6c00852c6c4e5678a275ebb00f3` | as first written | 23:30:22Z, seeds 0 to 599 | 600 built. Packets failing P2: markdown 462 of 505, with 95 faults; values 0.1 477 of 505, with 95 faults; values 0.2 495 of 600. P1 held everywhere. Only 5 packets carried no ingredient. |
| v2 | not kept | the generator puts one ingredient in each packet (v1 mixed them, so no failure could be traced to its input class); invisible characters in the source written as `chr(...)` | about 23:33Z, seeds 0 to 809 | values 0.2: P2 holds on 508 of 810; mark_name fails 5 of 30 |
| v3 | `175c50f32599934a39cf5e015021c030d7e4113519d3be8842e2ba670d231b2e` | R7: two headings that read alike count as misread when **one** of them shows no label. Seed 74 had a labelled `### Alpha` (`c0`) beside an unlabelled `### Alpha` with U+FE00, and REV-0006 F7 requires both labelled. | 23:34:30Z, 2.35 s | the version reviewed (§8); results.json sha256 `c4bcfd4517d0…` |
| v4 | `8eb8e2b4dd81e0c3adfc0362eb779a0308a56a2e8af37b72f4897a4d07e2d65c` | the review's findings: F1, F2, F3, F4, F6, F7 and F8 (§8) | 23:51:18Z | final: §4 |

The v1 to v3 numbers are development only. Every change to a reader rule made it stricter, except
F1's. F1 removed false failures in the two renderings that never write a `- attributes:` line.
Copies of v1 and v3 are in `orchestrator/state/s61/` (git-ignored); this record gives their hashes.

## 4. Results (v4; `research/experiments/EXP-0046/results.json`, sha256 `46c327faf9e7986d6d17b169401a0901eb0081b81b1dbce3a2f38ddad375aeef`)

How to read the table:
- Each cell is the number of the row's 30 packets on which P2 fails, plus any faults (the
  rendering raised, so neither property could be checked).
- P1 failed nowhere.
- "REV finding" names the review finding behind the ingredient. "Known limit" is the limit values
  0.2's docstring states and shares with the control: a field's second and later lines are not
  indented, so one that starts with `- ` reads as a line of its own.
- Compact gets P1 only, and shows only its faults.

| ingredient | packets | markdown | values 0.1 | values 0.2 | compact 0.1 (P1, faults) | REV finding |
|---|---|---|---|---|---|---|
| plain | 30 | 0 | 19 | 0 | 0 | - |
| heading_line | 30 | 30 | 28 | 0 | 0 | REV-0003 F2 |
| format_heading | 30 | 30 | 30 | 26 | 0 | F2 |
| separator_line | 30 | 30 | 29 | 28 | 0 | known limit (later lines) |
| bullet_line | 30 | 30 | 30 | 24 | 0 | known limit (later lines) |
| fence | 30 | 30 | 30 | 26 | 0 | F6 |
| setext | 30 | 5 | 25 | 5 | 0 | F6 |
| crlf | 30 | 0 | 22 | 0 | 0 | - |
| trailing_space | 30 | 0 | 21 | 0 | 0 | - |
| reserved_key | 30 | 20 | 26 | 0 | 0 | REV-0003 F5 |
| compat_reserved_key | 30 | 30 | 30 | 30 | 0 | F9 |
| separator_key | 30 | 30 | 30 | 30 | 0 | F1 |
| colon_key | 30 | 30 | 30 | 0 | 0 | REV-0003 F5 |
| arrow_key | 30 | 0 | 15 | 0 | 0 | - |
| backquote_key | 30 | 0 | 20 | 0 | 0 | - |
| attributes_key | 30 | 0 | 19 | 30 | 0 | F4 |
| arrow_question | 30 | 30 | 30 | 30 | 0 | F5 |
| separator_json | 30 | 30 | 30 | 30 | 0 | F1 (value) |
| attributes_non_object | 30 | 30 faults, 0 | 30 faults, 0 | 0 | 30 faults | REV-0003 F7 |
| same_name | 30 | 0 | 5 | 0 | 0 | REV-0003 F8 |
| mark_name | 30 | 0 | 29 | 20 | 0 | F7 |
| format_name | 30 | 0 | 26 | 9 | 0 | F8 |
| empty_name | 30 | 0 | 28 | 0 | 0 | 6d |
| name_is_id | 30 | 0 | 24 | 13 | 0 | F10 |
| multiline_name | 30 | 25 | 29 | 0 | 0 | REV-0006 notes |
| message_id | 30 | 30 | 23 | 30 | 0 | F3 |
| intent_heading | 30 | 30 | 16 | 0 | 0 | - |
| all | 810 | 30 faults, P2 fails 410, P1 fails 0 | 30 faults, P2 fails 644, P1 fails 0 | 0 faults, P2 fails 331, P1 fails 0 | 30 faults, P1 fails 0 | |

**REV-0006's 23 inputs:**
- **Values 0.2** fails P2 on 21 and passes 2: F4 [1] (a non-object attributes value, read
  correctly on its own) and F5 [1] (`{'a': 'b -> c'}`, read correctly). In each of those two
  findings the defect is a pair that renders alike, and the other input of the pair fails.
- **Markdown** fails 15, faults on 1 (F4 [1], `AttributeError`) and passes 7: F4 [0], F5 [1],
  F7 [0] and [1], F8 [0], and F10 [0] and [1]. It labels every heading, as REV-0006 said for F10,
  and it has no `- attributes:` line.
- **Values 0.1** fails 20, faults on 1 and passes 2.
- **Compact** passes P1 on 22 and faults on 1.

**What the numbers say:**
1. **Values 0.2** holds P1 on all 810 packets. It holds P2 on all 30 plain packets, and on every
   ingredient its docstring claims to handle: heading lines, CRLF, trailing whitespace, reserved,
   colon, arrow and back-quoted keys, non-object attributes, shared, empty and multi-line names,
   and a heading in the intent (which it drops). Each of its 331 P2 failures falls in one of
   REV-0006's classes (F1 to F10) or in its stated known limit. On these packets the deterministic
   search therefore confirms REV-0006's ten findings and finds no new class. Two caveats:
   - The ingredients are REV-0003's and REV-0006's own inputs, so the search could not find a class
     outside them. A broader search is §5, step 3's adversarial batch.
   - Where an ingredient fails on fewer than 30 packets, its condition did not arise in the rest.
     A relation note is dropped by design (relation_note slot: 0 of 27 fail). A name equal to
     another id misreads only when a line names that id (name_is_id: 13). Mark and format names
     are misread unless another of its rules happens to label the headings (mark_name: 20,
     format_name: 9).
2. **The markdown control** fails P2 on 410 of the 780 packets it renders. It does not escape
   headings, reserved keys, keys with `: `, multi-line names or a heading in the intent. It raises
   on a non-object attributes value: 30 faults. That is the defect of REV-0007's B44, a value that
   `packet02.load` accepts, and an owner item. It labels every heading, so F7, F8 and F10 do not
   arise, but F3 (`message`) does: 30 of 30.
   - **Its line-separator rows depend on R1.** The control keeps U+2028 inside a line, while values
     0.2 splits there itself (its item 8, REV-0006 F1's conflict). A reader that breaks lines only
     at `\n` and `\r`, as CommonMark does, sees no forged line in the control's separator_line and
     separator_json rows: 0 of 30 each, against 30 and 30 under R1. Values 0.2's rows are unchanged
     (28 and 30), because the line breaks are in its text. The control's separator_key row stays at
     30 of 30, because that key also holds `: `. Script:
     `research/experiments/EXP-0046/sens_commonmark.py`; output `sens_commonmark.txt` (sha256
     `47fe9c0e1986…`).
3. **Values 0.1** fails P2 on 19 of the 30 plain packets. Every one of them is a label that a kept
   line names and no heading shows (REV-0003 F4, which values 0.2 fixed): a clarify line's source
   in 17, a left-out line's source in 1 and a mention's candidate in 1. None has forged or lost
   structure (review F5).
4. **Compact 0.1** holds P1 on all 780 packets it renders, and faults on 30 (non-object
   attributes; REV-0004 F7).
5. **P1 never fails**, so no rendering dropped a kept value on these packets. P1 can fail: tests
   show it does when a line is dropped (`test_p1_catches_a_dropped_value`), and when a dropped
   number also appears inside a longer token (`test_review_f3_...`).

## 5. Reproduction

```bash
python3 -m research.experiments.exp_0046_fidelity --check research/experiments/EXP-0046/results.json
python3 -m unittest tests.test_exp_0046_fidelity          # 22 tests; one recomputes results.json (about 4 s)
python3 research/experiments/EXP-0046/sens_commonmark.py   # §4, item 2's CommonMark variant
```

## 6. Values 0.3: not built

ADR-0006 §5 makes these properties values 0.3's pool tests. Session 60's handoff allowed 0.3 only
if it could be built, frozen, reviewed and batch-tested before 01:27:46Z. This session started at
23:19Z with a 90-minute limit. A held-back batch must be written by a fresh writer and committed
before its first run. From 01:27:46Z, the next session's first duty is EXP-0044's held-out chain.
So 0.3 could not meet that condition with a review and a batch of the usual quality, and it is
reported as not built.

The pool entry `render02_values_0_2` still lists the ten fixes as its `next` step. These properties,
with values 0.2 as the control, are ready to serve as 0.3's pool test if the owner wants it built
after the run.

## 7. Limits

- **The reader is a model of a careful receiver, not a receiver.** No model read these renderings.
  P2 counts lines that a strict reader could misread, not lines that a receiver did misread. R1 is
  the strict choice (§4, item 2).
- **What P2 compares.** P2 compares the kinds and keys of headings and field lines, not their
  values. A value that is cut or merged without a structural change is caught only by P1's
  presence test.
- **What P1 checks.** P1 checks presence anywhere, as a whole word. A dropped name, label, kind or
  short value that the rendering also shows elsewhere is not caught (review F3): with every
  heading label removed from the markdown control, P1 reported only 216 of 1,769 labels missing.
- **Sample.** One ingredient per packet, so interactions were not tested. 30 packets per
  ingredient. Small vocabularies of words, names and keys.
- **Coverage.** The ingredients come from REV-0003's and REV-0006's findings, so the search finds
  what those reviews found. Homoglyphs and bidi controls (REV-0006's not_checked) were not
  generated. Compact's P2 was not checked.
- **What the review left unchecked:** REV-0006's finding texts beyond F2, compact's alternative
  values, the v1 and v2 numbers, and R3 and R4 against CommonMark in detail.

## 8. The instrument review (a fresh Reviewer)

- **Brief:** `research/experiments/EXP-0046/review_brief.md`, sha256
  `28d381a3b73961f1d9b75d47f81149e3d03870b7a3fd3d5c8d777328b676769c`, hashed at 23:38:38Z. It was
  read-only, with scratch files only, no git, no subagents, no model calls, and the EXP-0044 blind
  paths forbidden.
- **The Reviewer:** a general-purpose subagent, launched at about 23:38:45Z, reported at about
  23:50:46Z (721 s, 45 tool uses, 155,997 tokens; the ledger misses them). It reviewed v3.
- **Verdict:** the main result for values 0.2 holds. It found no false failure for values 0.2,
  and every one of its failures is in REV-0006's ten classes or its stated limit. F1 changes the
  control's and values 0.1's counts, and F2 the denominators of several rows.
- **Checked and found sound:** every cell of the v3 table and its all row; the REV-0006 counts;
  781; relation_note's 0 of 25; the kept-field counts (27, 17, 23); the hashes; the v2-to-v3 delta.
  It also found no left-out or not-followed relation target that is a carried concept.
- **Process:** its running notes kept the final ids. It reports one deviation: one of its scripts
  hashed the v1 copy in `orchestrator/state/s61/`.

Responses:

| id | severity | finding | response |
|---|---|---|---|
| F1 | medium | R5 read `- attributes:` as the non-object line in markdown and values 0.1, which never write one, so an attribute keyed `attributes` was a false failure there (markdown 30 of 30, values 0.1 11) | **fixed** in v4: the line kind is read only for values 0.2 (`ATTRIBUTES_LINE`); test `test_review_f1_...`. Markdown's attributes_key row is now 0 and values 0.1's 19. |
| F2 | medium | 19 packets did not carry their ingredient: a budget of one cut the chosen primary, and message_id renamed any concept | **fixed** in v4: the ingredient goes into the first primary, `Case.holder` names its concept, and `test_review_f2_every_ingredient_is_carried` checks all 810 seeds. Every row now has 30 real packets. |
| F3 | low | the claim that every value holds a unique token was false. A dropped number passed P1 when its digits occurred inside a token (37 of 305 packets under the Reviewer's mutant), and labels shown elsewhere pass too | **fixed in part:** P1 now matches whole words only (`seen`), with test `test_review_f3_...`, and the claim is corrected (§2). Labels and names shown elsewhere remain a stated limit (§7). |
| F4 | low | a literal `\#` in a value was a false P1 failure (P1 read `\#` as `#` in the rendering only) | **fixed:** the value is read the same way; test `test_review_f4_...`. The generator makes no such value. |
| F5 | low | §4 item 3 said all of values 0.1's plain failures are clarify lines; 2 of 19 are not | **fixed in the record:** §4 item 3 now gives 17 clarify sources, 1 left-out source and 1 mention candidate. |
| F6 | low | the tests would pass with a broken instrument: no ingredient put in, or the control's relation-target readings dropped | **fixed:** tests check that six REV-0006 ingredients fail on values 0.2 and three of the control's ingredients fail only on the control, the one-unlabelled rule, and the control's relation-target reading. 22 tests in all. |
| F7 | low | R2 did not skip U+034F, U+FE0F or U+3164 before `#`, and R5 read only `- ` list lines | **fixed:** R2 skips Cf characters and the other default-ignorable fillers (`IGNORABLE`), and R5 reads `-`, `*` and `+` with a space or tab; test `test_review_f7_...`. No count changed; the generator makes none of these. |
| F8 | low | `main()` printed the larger of P1 and P2 failures per ingredient, not their union | **fixed:** each `by_tag` row has `fail`, the packets failing P1, P2 or by fault. |
