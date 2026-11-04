# EXP-0039: compact and values-only 0.2 renderings as pool candidates, measured on both frozen task sets (ADR-0005 §6)

- Runner session 46, Cycle 3 implementation, 2026-11-04, from 11:51Z. No model calls in the
  measurement. Two Reviewer subagents (REV-0003 and REV-0004) reviewed the frozen code. A third
  (REV-0005) wrote a held-back batch for values-only, which nobody has run yet.
- **Question (ADR-0005 §6, "deterministic first").** For the same closure, how many characters
  does a receiver read in each rendering, and does every required value survive? A receiver test
  follows only for the smallest rendering that keeps every required value. EXP-0036 (session 42)
  found no existing rendering smaller than the 0.2 markdown, and estimated a values-only
  rendering by cutting the markdown's lines (x0.633 and x0.648). Compact and values-only did not
  exist for 0.2 packets, so each is new code that enters the pool with the markdown as its
  control (ADR-0005 §4).

## The candidates

Each candidate varies one factor against the same control, `tbs.packet02.render_markdown`
(`tbs/packet02.py`, sha256 `c20476d4da1c…`, EXP-0034's registered pin, unchanged):

| Pool id | File | sha256 | What it changes |
|---|---|---|---|
| `render02_values_0_1` | `tbs/candidates/render02_values.py` | `f0040ec9cc1a42e8b05d045124a58bdfa6ab6d95b457675a02af1eb50d93b6d0` | **What** is rendered: it drops the title and intent, the status line, the hash, sender and receiver, each concept's id, kind and context tag, the aliases and the relations, and blank lines. It keeps the markdown lines of everything else. |
| `render02_compact_0_1` | `tbs/candidates/render02_compact.py` | `624bca0c1c2476c949faa67a4cde259fdf826ecf9d94a112767f7cb0fcc7c94d` | **How** it is rendered: the control's content in EXP-0017's compact form. That is one line per concept, labelled parts ended by a full stop, relation targets by name, and no headings, hash, ready-status line, sender, receiver or ids. |

- Both render the 0.2 packet document itself. Each states its rules in its module docstring,
  which is the spec the Reviewers checked against.
- Both keep a concept's id where text needs it: when an in-text reference names the concept, or
  when two carried concepts share a name.
- **Design input read before the code was written.** A feature count of the packets on both task
  sets. A scratch probe ran first. Its committed copy, `python3 -m
  research.experiments.exp_0039_features`, gives the same counts (run at 12:02Z):
  - 62 packets: v1 arms 3 and 3L (20), v2 arms 3, 3L and 3S (42).
  - No packet has an in-text reference, an import, a scoped concept, a note, a sender or
    receiver, a multi-line intent, a non-string attribute or an `answers` attribute.
  - 38 of 62 are `needs_clarification`, 54 have `left_out` entries, and 372 of 497 relations
    have notes.
  - So the data exercises the clarify, left-out, alias, relation, attribute, constraint, example
    and counterexample paths. The import, scope, reference and collision paths are exercised
    only by the tests and the Reviewers.
- **Tests.** `tests/test_render02_candidates.py` (18 tests) includes golden outputs on
  test_packet02's golden packet. It also checks that the values-only text equals EXP-0036's
  `values_view` estimate on packets where the estimate is defined.
- **Frozen at 2026-11-04T11:58:39Z**, sha256 as in the table, before the measurement first ran on
  either task set (12:00:21Z). Pool: `built`, `frozen`, then `reviewed` at 12:14:45Z after the
  reviews below (`python3 -m research.pool check`).

## Commands and output

```
python3 -m research.experiments.exp_0039_renderings --json research/experiments/EXP-0039/sizes.json
tbs/packet02.py c20476d4da1c
tbs/candidates/render02_compact.py 624bca0c1c24
tbs/candidates/render02_values.py f0040ec9cc1a
research/experiments/exp_0036_renderings.py 63bc9ffec4a4
research/benchmarks/cross_context_v1/dev.json dacb8156c9fd
research/benchmarks/cross_context_v1/heldout.json 6cbd5e41e99c
research/benchmarks/cross_context_v2/dev.json 11967afa8aca
research/benchmarks/cross_context_v2/heldout.json 119fd857e9c5
v1/3     compact  packets 10  chars  36109  est_tokens  9027  x0.920 (per packet 0.897 to 0.938)  prompt x0.936  survive 10/10  lost none  extra none
v1/3     values   packets 10  chars  24853  est_tokens  6213  x0.633 (per packet 0.574 to 0.698)  prompt x0.707  survive 10/10  lost none  extra none
v1/3     values equals the EXP-0036 estimate on 10/10
v1/3L    compact  packets 10  chars  40303  est_tokens 10076  x0.926 (per packet 0.913 to 0.937)  prompt x0.940  survive 10/10  lost none  extra none
v1/3L    values   packets 10  chars  28197  est_tokens  7049  x0.648 (per packet 0.601 to 0.693)  prompt x0.713  survive 10/10  lost none  extra none
v2/3     compact  packets 14  chars  55738  est_tokens 13934  x0.921 (per packet 0.901 to 0.945)  prompt x0.936  survive 14/14  lost none  extra none
v2/3     values   packets 14  chars  38724  est_tokens  9681  x0.640 (per packet 0.585 to 0.692)  prompt x0.708  survive 14/14  lost none  extra none
v2/3L    compact  packets 14  chars  52768  est_tokens 13192  x0.921 (per packet 0.895 to 0.944)  prompt x0.936  survive 14/14  lost none  extra none
v2/3L    values   packets 14  chars  38037  est_tokens  9509  x0.664 (per packet 0.590 to 0.700)  prompt x0.730  survive 14/14  lost none  extra none
v2/3S    compact  packets 14  chars  66577  est_tokens 16644  x0.943 (per packet 0.909 to 0.961)  prompt x0.952  survive 14/14  lost none  extra none
v2/3S    values   packets 14  chars  53441  est_tokens 13360  x0.756 (per packet 0.555 to 0.795)  prompt x0.797  survive 14/14  lost none  extra none
all      md       packets 62  chars 271215  est_tokens 67804  x1.000 (per packet 1.000 to 1.000)  prompt x1.000  survive 62/62  lost none  extra none
all      compact  packets 62  chars 251495  est_tokens 62874  x0.927 (per packet 0.895 to 0.961)  prompt x0.941  survive 62/62  lost none  extra none
all      values   packets 62  chars 183252  est_tokens 45813  x0.676 (per packet 0.555 to 0.795)  prompt x0.736  survive 62/62  lost none  extra none
all      values equals the EXP-0036 estimate on 62/62
```

This block leaves out the control's line for each arm, the v1 and v2 totals, and some of the
"values equals" lines. The command prints them all. The rows are in `research/experiments/EXP-0039/sizes.json` (91,974 bytes).
`tests/test_exp_0039_renderings.py` (6 tests) pins these numbers. It also checks that the
committed sizes file is what the driver produces.

- "prompt" is the whole G0 receiver prompt with the rendering as the material. That is
  `exp_0024.build_prompt` for v1 and `exp_0034.build_prompt` for v2, with arm 3S in arm 3L's
  slot. The prompt states the message apart from the material.
- "Survive" is EXP-0036's rule. No required check that the control's text carries
  (`exp_0024_runs.carried`) is lost, and no derived check's inputs become missing
  (`inputs_missing`). Tokens are estimated as characters / 4.

## Results

1. **Values-only is the smallest rendering that keeps every required value.**
   - It keeps them on all 62 packets of both frozen task sets: x0.676 of the control's characters
     overall, and x0.736 of the receiver's whole prompt.
   - By set and arm: x0.633 (v1 arm 3), x0.648 (v1 3L), x0.640 (v2 3), x0.664 (v2 3L) and x0.756
     (v2 3S). Per packet the range is x0.555 to x0.795.
   - **The sender-built packets (arm 3S) shrink least.** Measured at 12:20Z with EXP-0036's
     `composition` over v2's markdown, by arm, list lines that values-only keeps (attributes,
     constraints, examples) take a larger share in arm 3S, and the parts it drops a smaller one:

     | Share of the markdown's characters | arm 3S | arm 3 |
     |---|---|---|
     | List lines (kept) | 32.3% | 10.1% |
     | Definitions | 39.1% | 48.6% |
     | Aliases (dropped) | 0.6% | 4.3% |
     | Relations (dropped) | 8.8% | 12.6% |
     | Concept headings | 7.1% | 10.9% |

     The command was a one-line `python3 -c` over `exp_0039_renderings.packets("v2")` and
     `exp_0036_renderings.composition`.
2. **The real rendering is the estimate.** On all 62 packets, its text equals EXP-0036's
   `values_view` cut of the markdown, plus a final newline.
   - So EXP-0036's x0.633 and x0.648 were exact for these packets.
   - The renderer differs from the cut on inputs this data lacks:
     - a sender or receiver line;
     - multi-line intents or fields;
     - in-text references;
     - name collisions;
     - keys or lines that the cut's line classes misread.

     The docstring lists only the first three (see the Developer's note under Review).
3. **Compact saves about 7%:** x0.927 of the characters overall (x0.920 to x0.943 by arm), and
   x0.941 of the whole prompt. It keeps every required value on 62 of 62 packets. EXP-0017
   measured 7.2% fewer receiver input tokens for the 0.1 compact form. The 0.2 saving is about
   the same.
4. **What "survives" does not measure.** The checks test values with regexes. They do not test
   what values-only drops:
   - the aliases, which tie a word of the message to a concept;
   - the relations and their notes (372 of 497 relations here have a note);
   - the kinds and the context tags.

   Whether a receiver does as well without them is the receiver test's question. ADR-0005 §6
   allows that test for the smallest rendering only, which is values-only.

## Review (REV-0003 and REV-0004)

**Setup.**
- Two fresh Reviewers ran, one per candidate (ADR-0005 §2, duty 1). They were launched just
  after the briefs were hashed at 11:59:35Z, with a 12:40Z deadline.
- Each brief (`research/review/briefs/REV-0003.md`, `REV-0004.md`) gave the candidate's file and
  docstring, the modules it imports, the 0.2 spec, `test_packet02` and `test_resolver`, and the
  v1 dev tasks.
- Each brief kept back this record, the sizes, the other candidate and the candidates' tests.
- The records are `research/review/records/REV-0003.json` and `REV-0004.json`.
- `python3 -m research.experiments.exp_0039_rev_repro` reruns each finding's minimal input on the
  frozen code. **Every finding reproduced.** None is fixed: the candidates are frozen, and a fix is
  a new file (pool `next`).

**Values-only (REV-0003; 8 findings, reported at about 12:12:32Z after 777 s, 189,561
tokens).** All findings are on inputs the 62 measured packets do not contain, except F4:
- **F4 (other, on the data).** Clarify and Left out lines keep the control's ids, but the
  headings drop them, so the reader cannot tie such a line to its concept. It happens on **54 of
  the 62 packets (164 lines)**, by the same command's count. Every packet with a Left out entry is
  one of them.
- **F1 (false reading, medium).** An imported concept's `[[b]]` means its package's `b`. Item 6
  labels only concepts named by the packet's resolution report, so the packet's own `b` is
  labelled and the imported `b` is not.
- **F2 (false reading, medium).** A field line `### Timeout` looks exactly like a real heading,
  now that headings have no id or kind. A multi-line name splits its heading.
- **F3 (false reading, medium).** Under shadowing, a scoped concept's `[[t]]` sits next to the
  root concept's label `t`. The control has the same ids and text.
- **F5 (false reading, low).** An attribute key such as `also called`, `not` or
  `depends_on -> ...` reads as the field that values-only drops. The control writes the same
  lines.
- **F6 (contract, low).** The text ends with two newlines when the last field ends with one,
  because the control's final strip is missing. A field ending in a newline also leaves a blank
  line between blocks.
- **F7 (robustness).** A non-object `attributes` value raises AttributeError, as the control does.
- **F8 (robustness, low).** Duplicate names are compared as raw strings (NFC against NFD, or a
  trailing space).
- **The Reviewer's differential check.** On 600 seeded packets from `test_resolver.generate`
  (imports, scopes, pins, budgets and depths), `render_values` equalled a text derived
  independently from `render_markdown`. So the mechanical contract holds for single-line
  fields.
- **The Developer's own note.** The module docstring says the text equals EXP-0036's estimate
  whenever there is no sender or receiver, no multi-line intent or field, and no in-text
  reference. That list is incomplete. The two also differ when:
  - two carried concepts share a name (item 6 adds ids);
  - an attribute key or a field line looks like a line the estimate drops (F5's `also called`
    key; the estimate classifies lines by their start).

  On the 62 measured packets they are equal, so neither case occurs there. 0.2's docstring
  should state the full list.

**Compact (REV-0004; 12 findings, reported at about 12:13:38Z after 843 s, 177,826 tokens).**
Only F4 is on the measured packets: **10 of the 62 (13 Clarify lines)**, by the same command's
count. The others show what the compact form gives up when it drops the ids and puts every part
in one `label: value.` form:
- **F1 (false reading, high).** A relation target that is not carried is written raw. Under
  shadowing, that string is the name of a carried concept. This happens with default settings
  on a ready packet.
- **F2 (medium).** An imported concept's relation targets are written raw, and they read as the
  packet's own concepts.
- **F3 (medium).** An attribute whose key is a relation type reads as a relation, and a relation
  type `not` reads as a counterexample.
- **F4 (medium, on the data).** Clarify lines name concepts by ids that no concept line shows.
- **F5 (medium).** An empty part, or one ending in `:`, merges with the next part.
- **F6 (medium).** A line break or `. not: ` inside field text forges a concept line or a part,
  and a name with `; ` reads as two targets.
- **F7 (robustness).** A non-object `attributes` value raises, as the control does.
- **F8 (low).** A free-text kind such as `term, context` fakes the context or import marker.
- **F9 (low).** A shadowed in-text reference. The control has the same text.
- **F10 (robustness, low).** Names that are equal under NFC, or differ only by trailing space,
  get no label.
- **F11 (robustness, low).** A `\r` or U+2028 in the intent is not treated as a line break.
- **F12 (contract, low).** Item 4 does not say that a `hash_mismatch` target is written raw.
- **The Reviewer's sweep:** 4,000 generated packets and the 2 dev tasks gave no exception and no
  run near 1 s, and every output ended with exactly one newline.

**REV-0005: a held-back batch for values 0.1** (ADR-0005 §2, duty 2).
- **How it was written.** A third fresh subagent wrote it from the docstring alone: it never
  imported or ran the candidate. It was launched just after 12:04:23Z with a 12:50Z deadline and
  reported at 12:18:42Z (846 s, 188,167 tokens).
- **The batch.** `research/review/batches/REV-0005-render02-values-0.1.json`, sha256
  `ae699cb9693abc26fab6bfea640c12c41339a53ed638ef434bddff0487f24458`. It has 52 items, 160 keep
  texts (147 tied to a heading) and 375 drop texts. 2 items go through `compile_message`, and 10
  use packages.
- **What the Developer did with it.** Hashed and counted it at 12:18:42Z with a script that prints
  only counts; the Developer has not opened it.
- **What the Developer learned from the reply.** It describes a few items. B38 expects exactly
  one final newline after a note that ends with a line break: the behaviour REV-0003's F6 found
  in 0.1.
- **The pass rule** is fixed in its brief (`research/review/briefs/REV-0005.md`): no miss, no
  leak and no fault on any valid item. The scorer is `research/review/render_batch.py` version 2.
- **Its tier is committed.** The runner commits it when this session ends. It first runs in a
  later session, which names that commit in `research/review/records/REV-0005.json` before the
  run.
- **Frozen.** Both the batch and its scorer are in `research/frozen.json` (141 entries).

**What this changes.**
- The measured sizes and survival stand: they are for the frozen code on the data, and no
  finding changes the output on these packets.
- **REV-0003's F4 means values 0.1 is not the version a receiver test should use.** On 54 of 62
  packets it shows ids that no heading carries. 0.2's first fix is to show those ids on the
  headings, which adds a few characters per packet.
- Compact's findings matter less. It gets no receiver test (it is not the smallest), and its 0.2
  is low priority.

## Next

1. **REV-0005's batch runs on values 0.1** in a later session (committed tier), with the frozen
   scorer.
2. **Values 0.2, a new file,** fixes REV-0003's findings (pool `next`, F4 first) and the batch's
   misses. It is frozen, measured as here, reviewed, and given a new committed batch.
3. **A receiver test** of the values version that passes its batch, against the markdown,
   pre-registered as a small add-on (ADR-0005 §6).
   - Data: v2's held-out tasks, arms 3 and 3S, with EXP-0034's receivers and checker v1.
   - It needs a concurrent markdown control. EXP-0034's rows were run in session 44.
4. **A third candidate** that crosses the factors (values-only content in the compact form),
   only if both pass their reviews. Its size can be estimated from these rows first.

## Files

- `tbs/candidates/render02_values.py`, `tbs/candidates/render02_compact.py`,
  `tests/test_render02_candidates.py`
- `research/experiments/exp_0039_renderings.py`, `research/experiments/EXP-0039/sizes.json`,
  `tests/test_exp_0039_renderings.py`
- `research/review/briefs/REV-0003.md`, `research/review/briefs/REV-0004.md`,
  `research/review/briefs/REV-0005.md`
- `research/review/render_batch.py`, REV-0005's batch scorer. It was written from its brief
  before the batch existed and frozen before anyone ran it on the batch.
  - Version 1, sha256 `5bb1f50a764577480b9fed55f11dc03ad59013e81dddd7b86048a1c309b57d33`
    (12:08:54Z).
  - **Version 2, sha256 `80eee7f27ac41e3fe214eb1b92de286f6f4540a330ff57c353f8357b0bf4e2d2`
    (12:17:50Z), is the frozen one.** It makes an item that breaks the brief's format invalid;
    version 1 would have stopped the whole run on it.
  - It was changed while the batch writer was still working: before the Developer opened the
    batch, and before any run. The pass rule did not change.
  - Its tests are `tests/test_render_batch.py` (7).
- `research/experiments/exp_0039_features.py` (the feature count) and
  `research/experiments/exp_0039_rev_repro.py` (the Developer's reproduction of the review
  findings)
- `research/review/records/REV-0003.json`, `REV-0004.json` and `REV-0005.json`, and the batch
  `research/review/batches/REV-0005-render02-values-0.1.json`
- `research/candidates/pool.json` (two entries, both `reviewed`) and `research/frozen.json` (the
  two candidates, the scorer and the batch; 141 entries)
