# Protocol review package: open decisions D1 to D8 and the spec's other draft choices

- **What this is.** A review package for the founder, prepared in Cycle 05 by an attended Claude
  Code session (worktree branch `c05/governance`, based on `85dbf86`, 2026-11-06). It explains
  each open decision of `docs/protocol/tbs-0.2.md` (draft 7) and **recommends** an answer.
- **What it is not.** It decides nothing. Every "Recommendation" below is a proposal. Under
  `governance/FOUNDER_DECISIONS_C05.md` the draft defaults stay **proposed** until the founder
  records a decision there; implementing, testing or reviewing a default does not approve it.
- **How to use it.** Each item ends with a line for the founder: `Founder decision: ___  Date: ___`.
  Filling it in here is a convenience; the decision counts once it is recorded in
  `governance/FOUNDER_DECISIONS_C05.md` (its section "How a human decision gets recorded").
- **Quotes** are verbatim, marked `> "…" — path:line`. A `[…]` inside a quote joins two exact
  pieces of the cited lines. They were checked against the files at `85dbf86` (see the end).
- **Abbreviations.** "spec" is `docs/protocol/tbs-0.2.md`; "ADR-0004" is
  `research/decisions/ADR-0004-cycle2-plan.md`.

## The context decision D-01, and what it changes here

The founder's D-01 (`governance/FOUNDER_DECISIONS_C05.md`, line 28) redirects the research to
**Context Selection + Concept Elicitation** and says that "no serialization format is assumed to
improve receiver performance; the format is chosen by measured utility". Read against that:

| Item | Under D-01 it matters | Why |
|---|---|---|
| D1 imports fallback | less | No benchmark task has imports or packages (measured below). |
| D2 section paths | less | No benchmark concept has a scope; sections organise a workspace. |
| D3 in-text references | more | Whether the closure follows text references is a context-selection rule. |
| D4 budget cut order | more | Which concepts survive a size limit is context selection under a budget. |
| D5 prose messages | most | It is the Concept Elicitation question itself, and the measured bottleneck. |
| D6 resolution report | less | A serialization detail; receivers in the experiments read the markdown rendering. |
| D7 aliases | more | Aliases are how a sender's words reach concepts (elicitation). |
| D8 linker questions | more (content), less (field form) | D-01's "missing information" must go somewhere; the field form is serialization. |

**What the frozen experiments actually exercise** (measured for this package with a read-only
script over the committed task files; no task text was printed): every task workspace of
`cross_context_v1` (EXP-0024: 25 dev and 59 held-out concepts) and `cross_context_v2` (EXP-0034: 14
dev and 106 held-out concepts) is a flat list of concepts. **None has a scope, an import, a
package or a pin; every concept has non-empty `aliases`; and no concept contains `[[`** (the only
two `[[` strings in those files are inside one v2 held-out task's scoring checks). The drivers
build packets with the defaults (`research/experiments/exp_0024_runs.py:71-73`,
`research/experiments/exp_0034.py:65`), so no budget is used. Not checked: `cross_context_v3`'s
tasks (not opened) and the blind senders' workspaces (arm 3S).

**Why any change to a default is a re-versioning, not an edit.** The defaults live in files that
are frozen by sha256 today:
- `research/frozen.json` lists `tbs/resolver.py` (`d1f0711f…`), `tbs/packet02.py` (`c20476d4…`),
  `tbs/canonical.py` (`9afbd71d…`) and `tbs/linker.py` (`6a908ca1…`).
  `tests/test_frozen_registry.py` checks them, and the `unit_tests` gate runs it.
- The EXP-0034 driver refuses to run if those four differ (`research/experiments/exp_0034.py:39-60`).
  The EXP-0044 driver also pins `tbs/closure.py`, `tbs/concept.py`, `tbs/package.py` and
  `tbs/references.py` (`research/experiments/exp_0044.py:123-129`). All eight files equal their
  pins at `85dbf86`.
- `tests/test_frozen_registry.py:140` (`test_packet_fingerprint_is_unchanged`) and the harness
  capture `research/reproduce/expected/EXP-0027_fingerprint.txt` pin the JSON and markdown of
  EXP-0024's 20 arm-3 and arm-3L packets. Any default that changes a written packet changes them.

So a changed default means a new spec draft, new module files (the frozen ones stay as controls,
as ADR-0005 §4's pool requires), updated shared cases, and new evidence. The recorded results stay
historical records.

---

## D1. May an unqualified name fall back to imports?

**1. Original wording.**
> "| D1 | May an unqualified name fall back to imports? | No. With fallback, adding an import could change what an existing unqualified name means. |" — docs/protocol/tbs-0.2.md:1037

> "Unqualified names never fall back to imports in this draft (§11, decision D1)." — docs/protocol/tbs-0.2.md:370

> "The spec decides whether an unqualified name may fall back to imports; if it may, adding an import can change what an existing unqualified name means." — research/decisions/ADR-0004-cycle2-plan.md:88

**2. Practical meaning.** A reference written without a package prefix, `[[retention-rule]]`, is
looked up in the concept's own section, then each enclosing section, then the workspace root.
The question is whether the lookup may then continue into imported packages.
*Example:* the workspace imports package `policy`, which exports `retention-rule`, and the
workspace defines no `retention-rule`. Under the draft, `[[retention-rule]]` is `unresolved`
(`not_defined`) and the sender must write `[[policy:retention-rule]]`. With fallback it would
resolve to `policy`'s concept, until someone adds an import `legal` that also exports
`retention-rule`, and the old message changes meaning or becomes ambiguous.

**3. Alternatives.**
- (a) No fallback (the draft default).
- (b) Fallback to imports after the scope walk (the option ADR-0004:88 names, with its hazard).
- (c) *(mine)* Fallback only when exactly one import exports the id **and** the packet pins that
  import, otherwise `ambiguous`.
- (d) *(mine)* No fallback, but the `unresolved` result carries a hint naming the import that
  exports the id ("write `[[policy:retention-rule]]`"), as `not_visible` already does for sections.

**4. Compatibility impact.**
- Code: `tbs/resolver.py` `resolve_target` (lines 205-233). Step 3 searches `unit.paths` only and
  never `unit.imports`; the module docstring states the default (`tbs/resolver.py:34-35`).
- Tests: `tests/test_resolver.py:218` `test_unqualified_names_never_fall_back_to_imports`. The
  shared cases `docs/protocol/conformance/resolver-0.2.json` include a package case
  (`packages-imports-and-exports`); whether one of its entries exercises D1 directly was not checked.
- Frozen experiments: none of EXP-0024's or EXP-0034's workspaces has an import, so no recorded
  packet depends on D1. `tbs/resolver.py` is frozen (above), so (b) or (c) is a new resolver file
  and a new spec draft; (d) changes a reason's hint, also a new file.

**5. Risks.** (a) More typing; an unqualified name that only an import defines blocks the packet
(a safe failure). (b) Silent meaning change when imports change, the hazard both documents name;
receiver parity then also needs the full import list. (c) Rules a sender must learn; still
changes meaning when a second import arrives. (d) Low; one more hint text to keep identical in a
JavaScript port.

**6. Recommendation (for the founder; not a decision).** Confirm (a). Optionally add (d) later as a
separately versioned change. *Reason:* it fails safe (it blocks instead of changing meaning), and
nothing recorded depends on it.

Founder decision: ___  Date: ___

---

## D2. Section-qualified references `[[a/b/id]]`

**1. Original wording.**
> "| D2 | Section-qualified references `[[a/b/id]]`. They are not in ADR-0004's list, but strict lexical scope otherwise gives no way to refer into a section. | Added |" — docs/protocol/tbs-0.2.md:1038

> "| `[[w03/rollback]]` | Section-qualified: the path is absolute from the root |" — docs/protocol/tbs-0.2.md:189

> "D2, section-qualified references `[[a/b/id]]`, is an addition to this plan's feature list. Strict lexical scope needs it, so that a reference can point into a section." — research/decisions/ADR-0004-cycle2-plan.md:383-385

**2. Practical meaning.** Lookups only walk outward, so a concept in section `w04` cannot see a
concept inside sibling section `w03`. `[[w03/rollback]]` names it by an absolute path from the root.
*Example:* a merged file of four tasks, one section per task (ADR-0004:88's motivating case). Task
`w04` wants `w03`'s rollback rule; without D2 it would have to copy it or move it to the root.

**3. Alternatives.**
- (a) Added, absolute paths that must exist exactly (the draft default).
- (b) Not added: strict lexical scope only (ADR-0004's original feature list); shared concepts move
  to a common ancestor or into a package.
- (c) *(mine)* Relative paths (`[[../w03/rollback]]`); more grammar.
- (d) *(mine)* Cross-section reference only through packages (each section a package).

**4. Compatibility impact.**
- Code: the grammar of spec §3.1 (the regular expression's group 2) in `tbs/references.py`;
  `tbs/resolver.py` step 2 (lines 217-221); the `not_visible` hint, which tells the sender to write
  `[[w03/id]]` (spec:373); the receiver's nearest-scope check for a `hash_mismatch` entry names
  section-qualified targets (closure choice 9, spec:595-597).
- Tests: `tests/test_resolver.py:199` `test_section_qualified_is_absolute_and_exact`; shared cases
  `docs/protocol/conformance/references-0.2.json` and `resolver-0.2.json`.
- Frozen experiments: no recorded workspace has a section, so no recorded packet uses D2. Removing it
  changes the reference grammar that a JavaScript port shares, the `not_visible` hint, and two
  frozen-or-pinned files (`tbs/references.py` via the EXP-0044 driver, `tbs/resolver.py`).

**5. Risks.** (a) Absolute paths break when sections are renamed or moved. (b) No way to point into
a section: duplication, or ambiguities the sender cannot fix. (c) Path normalisation rules, and a
larger portable grammar. (d) Heavy: a package per section.

**6. Recommendation (for the founder; not a decision).** Confirm (a). *Reason:* it is the only way
the `not_visible` hint can be acted on, it costs nothing in the recorded results, and removing it
changes the shared grammar.

Founder decision: ___  Date: ___

---

## D3. Does the closure follow in-text references?

**1. Original wording.**
> "| D3 | Does the closure follow in-text references? | Yes, by default |" — docs/protocol/tbs-0.2.md:1039

> "`text_refs`, whether to follow in-text references (default on);" — docs/protocol/tbs-0.2.md:498

> "Transitive over in-text references and the configured relation types (default `depends_on`, `part_of`, `refines`)." — research/decisions/ADR-0004-cycle2-plan.md:89

**2. Practical meaning.** A concept's definition reads "Roll back as [[go-no-go]] says". No relation
links the two concepts. With `text_refs` on, the closure (the set of concepts a packet carries)
also brings `go-no-go`. With it off, `go-no-go` is listed as `left_out` with reason `not_followed`
(closure choice 4), and the receiver is told it was left out.

**3. Alternatives.**
- (a) Follow them by default (the draft default).
- (b) Do not follow by default; opt in. This is 0.1 mode's setting (spec:529).
- (c) *(mine)* Follow in-text references to a smaller depth than relations (for example one hop).

**4. Compatibility impact.**
- Code: `tbs/closure.py` `close(..., text_refs=True, ...)` (lines 122-123; the follow test at line
  162); `tbs/packet02.py` `build(..., text_refs=True, ...)` (line 143); `MODE_01` keeps it off for
  Cycle 1 packets (`tbs/closure.py:63`).
- Tests: `tests/test_closure.py:100` `test_default_follow_text_refs_and_reasons` and the
  `text_refs=False` case at line 132; packet choice 9's replay checks the `not_followed` reason
  for an in-text reference with `text_refs` off.
- Frozen experiments: the EXP-0024, EXP-0034 and EXP-0044 drivers use the default, but no authored
  workspace concept contains a reference, so the default changed nothing in those packets. Not
  checked: whether a blind sender's workspace (arm 3S) contains `[[`. `tbs/closure.py` is not in
  `research/frozen.json`, but the EXP-0044 driver pins it (`research/experiments/exp_0044.py:125`),
  and `tbs/packet02.py`, which carries the default, is frozen.

**5. Risks.** (a) Larger packets where text is reference-dense; more budget cuts. (b) A reference
the sender wrote in prose is not carried, so the receiver gets a `left_out` line instead of the
meaning; and it contradicts ADR-0004:86, where a concept's references are its relations plus its
in-text references. (c) One more setting, and a rule a receiver's replay must copy.

**6. Recommendation (for the founder; not a decision).** Confirm (a), and measure its size cost when
a benchmark first contains in-text references. *Reason:* it matches ADR-0004's definition of a
concept's references, and the left-out list stays complete either way. Under D-01 its *utility*
for receivers is unmeasured; this confirms a rule, not a benefit.

Founder decision: ___  Date: ___

---

## D4. The order in which budgets cut

**1. Original wording.**
> "| D4 | The order in which budgets cut | Breadth-first order. The alternative is priority by relation type. |" — docs/protocol/tbs-0.2.md:1040

> "Budget cut order is breadth-first (D4's draft default)." — tbs/closure.py:45

> "So the replay MUST give exactly the carried concepts, in their order. That is minimality, reachability and breadth-first order in one check." — docs/protocol/tbs-0.2.md:861-863

**2. Practical meaning.** With `max_concepts` or `max_chars`, some reachable concepts must be cut.
*Example:* `a depends_on b`, `a part_of c`, `b depends_on d`, primary `a`, `max_concepts=3`.
Breadth-first admits `a`, `b`, `c` and cuts `d` (`left_out`, reason `budget`). Priority by relation
type (say `depends_on` first) would keep `a`, `b`, `d` and cut `c`.

**3. Alternatives.**
- (a) Breadth-first (the draft default).
- (b) Priority by relation type (the alternative the spec names).
- (c) *(mine)* Priority by a sender-declared mark, "essential" before "optional background", which is
  D-01's own distinction.
- (d) *(mine)* Size-aware: under `max_chars`, prefer smaller concepts at the same depth.

**4. Compatibility impact.**
- Code: `tbs/closure.py` (breadth-first search, lines 5, 45 and 93); the receiver's replay in
  `tbs/packet02.py` (packet choice 9), which must reproduce the cut.
- Tests: `tests/test_closure.py:139` `test_concept_budget_cuts_in_breadth_first_order`;
  `tests/test_packet02.py` `BudgetCuts` (line 725), `test_generated_with_budgets` (line 497) and
  `test_a_count_budget_cuts_the_last_concepts_queued` (line 841).
- Frozen experiments: none uses a budget (spec:42 for EXP-0024; the EXP-0034 and EXP-0044 drivers
  pass none), so no recorded result depends on the cut rule. But the *listing* order of
  `concepts` is breadth-first in every packet, and the digest covers list order (packet choice 3):
  changing the listing order, not only the cut, would change every recorded packet.
- A different cut rule needs the rule in the packet (a `closure` setting) so the receiver's replay
  can check it: a packet format change.

**5. Risks.** (a) It can cut a deep dependency the task needs while keeping shallow background.
(b) A fixed ranking of relation types is arguable, and the replay must know it. (c) A new field the
sender must fill in, which the receiver cannot check (a sender claim); but it is what D-01 asks
the research to study. (d) Cuts that depend on rendering details; harder to port.

**6. Recommendation (for the founder; not a decision).** Keep (a) as the provisional default and do
not adopt (b). Treat (c) as a research candidate under D-01, measured on a new benchmark before
any protocol change. *Reason:* nothing recorded uses budgets, the replay needs one deterministic
rule, and the useful alternative is a research question, not a format choice.

Founder decision: ___  Date: ___

---

## D5. How a message written in prose gets references

**1. Original wording.**
> "| D5 | How a message written in prose gets references: sender-side linking or a deterministic mention linker (ADR-0004 section 5) | Not decided; it has to be decided before the cross-context benchmark is registered. Draft 1 recommends, pending the owner, a deterministic mention linker over concept names and D7 aliases." — docs/protocol/tbs-0.2.md:1041

> "Draft 3 specifies the rule as §3.4 (linker v1): case, word boundaries, plurals and which definite descriptions count as unresolved. EXP-0024 registered it as provisional. |" — docs/protocol/tbs-0.2.md:1041

> "*Sender-side linking:* the CLI or the extension offers workspace concept names to insert as `[[id]]`. The test then measures how often senders link what the receiver needs." — research/decisions/ADR-0004-cycle2-plan.md:233-234

> "*A deterministic mention linker:* it matches concept names and declared aliases in the message, and reports definite descriptions with no match (\"the X from Y\") as unresolved." — research/decisions/ADR-0004-cycle2-plan.md:235-236

(The last quote has `"the X from Y"` in plain double quotes in the file; the backslashes above only
escape them.)

**2. Practical meaning.** A sender writes "apply the retention rule from the March review". There
is no `[[…]]` in it, so the resolver sees no reference. Something has to turn the prose into
references: the sender (by accepting suggested `[[id]]` links), or a deterministic linker that
matches names and aliases and flags "the … from …" phrases that match nothing as questions.

**3. Alternatives.**
- (a) Sender-side linking (ADR-0004:233-234).
- (b) A deterministic mention linker (ADR-0004:235-236); draft 1's recommendation, specified as
  linker v1 (spec §3.4).
- (c) The draft's combination: the linker's matches are offered for the sender to accept, so
  "sender-side linking becomes a UI on the linker's output" (spec:1041).
- (d) *(mine)* Model-assisted elicitation (the model elicitor, ADR-0004:22-24) proposes the links and
  questions, with the deterministic linker as the offline baseline and control.

**4. Compatibility impact.**
- Code: `tbs/linker.py` (linker v1, frozen: `research/frozen.json` "linker v1, EXP-0024
  registration"); `tbs/packet02.py` `compile_message` (lines 206-214) calls it and is frozen too.
- Tests: `tests/test_linker.py:115-124` (`Frozen.test_v1_is_unchanged`, sha256 `6a908ca1…`); shared
  cases `docs/protocol/conformance/linker-0.2.json` (registered data, 27 cases).
- Frozen experiments: linker v1 makes arm 3L in EXP-0024, and arms 3L and 3S in EXP-0034 and
  EXP-0044. Linker v2 (`tbs/candidates/linker_v2.py`) is **rejected for promotion** (D-03). A new
  mechanism is a new candidate file with linker v1 as its control, judged by new, independently
  specified criteria (D-03); the recorded results stay historical.

**5. Risks.** (a) The result measures how diligent a sender is; recall depends on people. (b) Recall
is the measured bottleneck:
> "Linker v1 misses descriptions that do not repeat a concept's name. Over a blind sender's workspace, EXP-0034's arm 3S packets carried 31 of 82 counted values, and EXP-0044's 19 of 62." — RELEASE_NOTES.md:71-72

and surface rules did not transfer before (ADR-0004:237-239). (c) Inherits (b)'s recall limits; the
sender can correct, but the CLI/extension UI is unverified (no JavaScript has run). (d) Needs a
model call per message (cost, nondeterminism), and its F1 figures rest on model-made labels only.

**6. Recommendation (for the founder; not a decision).** Do not settle D5 by declaring a linker
"the" mechanism. Keep linker v1 frozen as the deterministic baseline and control; evaluate (c) and
(d) as candidates under D-01 on a new, independently specified benchmark with human-checked gold.
*Reason:* the evidence locates the loss in the linker's recall, linker v2 failed its registered
criteria, and D-01 makes the mechanism a matter of measured utility.

Founder decision: ___  Date: ___

---

## D6. Do packets carry the resolution report?

**1. Original wording.**
> "| D6 | Do packets carry the resolution report? | Optional. Receivers always recompute it and compare. |" — docs/protocol/tbs-0.2.md:1042

> "`resolution` is optional (D6); every other field is always present, and `imports` and `mentions` may be empty lists." — docs/protocol/tbs-0.2.md:802-803

**2. Practical meaning.** The packet may include the sender's report of how every reference
resolved. A receiver recomputes the report from the packet itself and rejects the packet if a
carried report differs. *Example:* a packet whose intent contains `[[ghost]]` carries
`{"class": "unresolved", "reason": "not_defined", …}` for it; the receiver gets the same row or
refuses the packet.

**3. Alternatives.**
- (a) Optional, always recomputed and compared (the draft default; `build` writes it unless
  `with_resolution=False`).
- (b) Required in every packet.
- (c) Never carried; receivers always compute it.
- (d) *(mine)* Carried outside the hashed packet, as a diagnostics sidecar.

**4. Compatibility impact.**
- Code: `tbs/packet02.py` `OPTIONAL = ("resolution",)` (line 111), `build(..., with_resolution=True)`
  (lines 147 and 197-198), `load` compares a carried report (line 434).
- Tests: `tests/test_packet02.py:120` `test_outside_the_digest_and_optional_resolution`, and
  `test_fields_closure_and_resolution` (line 59); the shared packet cases.
- Frozen experiments: the EXP-0024, EXP-0034 and EXP-0044 drivers build with the default, so
  their packets carry the report. The packet digest covers every field except `hash` (spec §7.2), so (c) or (d) changes
  every recorded packet's bytes and digest, and EXP-0024's fingerprint (above) fails. Receivers in
  the experiments read the markdown rendering (`research/experiments/exp_0024_runs.py:7-9`,
  `research/experiments/exp_0034.py:76`, `research/experiments/exp_0044.py:288`), not this field.

**5. Risks.** (a) One packet can have two byte forms (with and without), so two digests. (b) Larger
packets for no receiver that verifies. (c) A reader that does not verify learns nothing without
running the resolver; breaks the recorded fingerprint. (d) A second file to keep in sync.

**6. Recommendation (for the founder; not a decision).** Confirm (a). *Reason:* recomputation makes
it safe, it changes nothing recorded, and under D-01 it is a serialization detail with no
measured receiver effect.

Founder decision: ___  Date: ___

---

## D7. Concept `aliases`

**1. Original wording.**
> "| D7 | Concept `aliases` (names a mention linker may match) | Added as an optional list of strings. They are hashed, because they change what a message can refer to. |" — docs/protocol/tbs-0.2.md:1043

> "`aliases`, like `constraints`, are hashed in the order written." — docs/protocol/tbs-0.2.md:676-677

**2. Practical meaning.** A concept may list other names for itself:
`{"id": "retention-rule", "name": "Retention rule", "aliases": ["data retention policy"]}`. The
linker then also matches "data retention policy" in a message. Because an alias changes what a
message can refer to, it is part of the concept's digest: adding one is a change of meaning.

**3. Alternatives.**
- (a) An optional, hashed list of strings (the draft default).
- (b) No aliases: the linker matches only `name` and `id`.
- (c) Aliases outside the digest, as metadata (like `confidence`).
- (d) *(mine)* Aliases in a separate, hashed lexicon per workspace or package, so one concept can
  have context-specific names.

**4. Compatibility impact.**
- Code: `tbs/canonical.py` (the 0.2 field list at line 40, alias validation at lines 85-97, and the
  digest), frozen by `research/frozen.json`; `tbs/linker.py` labels (spec §3.4 rule 5).
- Tests: `tests/test_resolver.py:68` `test_concept_digest_is_the_0_1_rule_plus_scope_and_aliases`;
  shared cases in `digests-0.2.json`, `linker-0.2.json` and `packets-0.2.json`.
- Frozen experiments: **every** concept of the EXP-0024 and EXP-0034 workspaces has aliases, so arm
  3L's links depend on them directly. (b) or (c) changes every concept digest, the linker's output
  and every recorded packet.

**5. Risks.** (a) Authoring effort; a broad alias causes mislinks (EXP-0024's Q4 counted 8
mislinks, ADR-0006:142). (b) Recall, already the bottleneck, falls further. (c) A message's meaning
could change while every digest stays the same. (d) A new document type to version and port.

**6. Recommendation (for the founder; not a decision).** Confirm (a). *Reason:* every recorded
linker result relies on aliases, hashing them is the safe choice, and alias quality is an
elicitation question (D-01), not a format one.

Founder decision: ___  Date: ___

---

## D8. Where a packet carries the linker's questions about its message

**1. Original wording.**
> "| D8 | Where a packet carries the linker's questions about its message (§3.4 rule 9). §9's `open_questions` are derived from concepts, and an unresolved mention in the intent belongs to no concept. Found in draft 3, while EXP-0024's arm 3L was designed. | Not decided. Proposal: a hashed packet field `mentions`, which holds the linker's `ambiguous` and `unresolved` entries over the intent as `{kind, text, candidates}`." — docs/protocol/tbs-0.2.md:1044

> "**Draft 4 implements this proposal as the draft default** (§9, packet choice 4), because EXP-0024's arm 3L needs a place for these questions. The owner may still choose otherwise. |" — docs/protocol/tbs-0.2.md:1044

> "**Mentions** (D8, draft default) hold each distinct linker entry once, in text order. They are a sender claim: hashed, not recomputed, because the receiver does not hold the workspace." — docs/protocol/tbs-0.2.md:797-798

**2. Practical meaning.** The linker flags "the cap Denise gave" in a message as `unresolved`. The
question belongs to no concept, so `open_questions` (derived from concepts) has no place for it.
The draft adds `mentions: [{"kind": "unresolved", "text": "the cap Denise gave", "candidates": []}]`,
and a non-empty `mentions` makes the packet `needs_clarification`.

**3. Alternatives.**
- (a) A hashed `mentions` field (the draft default).
- (b) Message-level entries in `open_questions`.
- (c) Free-text lines in `notes` (hashed in 0.2).
- (d) *(mine)* A synthetic "message" concept whose `open_questions` hold them.

**4. Compatibility impact.**
- Code: `tbs/packet02.py` (the field list at line 110; `status`, lines 364-365; `load`'s checks,
  lines 416-423; `compile_message`, lines 206-214), frozen.
- Tests: `tests/test_packet02.py` class `Mentions` (line 193), the tamper cases at lines 98-111;
  the shared packet cases.
- Frozen experiments: all 10 of EXP-0024's arm-3L packets are `needs_clarification` ("ready 0" in
  `research/reproduce/expected/EXP-0027_fingerprint.txt`), and their status and "Clarify before
  acting" rendering come from `mentions`; the same holds for arm 3L and 3S in EXP-0034 and
  EXP-0044. Any alternative changes those packets' bytes and the fingerprint.

**5. Risks.** (a) A sender claim the receiver cannot recompute without the workspace (as the spec
says). (b) `open_questions` stops being purely derived, so the receiver can no longer recompute it.
(c) `status` would depend on parsing free text. (d) A fake concept enters the closure and its
minimality and replay checks.

**6. Recommendation (for the founder; not a decision).** Confirm (a). *Reason:* recorded arm-3L
results depend on it, it keeps derived fields derived, and it labels the questions as a sender
claim. Under D-01 the *content* (missing information, uncertain inferences) matters more than the
field's form; whether receivers use these questions is still to be measured.

Founder decision: ___  Date: ___

---

## The spec's other choices marked for the owner

Each row: the choice (spec lines), a recommendation (**not a decision**), and a blank for the
founder. "Confirm" means: keep the draft default as a recorded, provisional rule. Every row is
implemented in a frozen or pinned file, so any "change" is a new version, as explained above.

### §4.3 draft 7's "fix 2"

| Choice | Recommendation (proposal) | Founder decision / date |
|---|---|---|
| Fix 2: a `left_out` form that keeps the block, for a pin whose nearest target has another digest (spec:425-435) | Confirm. It blocks safely, needs no new field, and leaves all 20 EXP-0024 packets byte-identical (spec:23-24). | ___ / ___ |

### §4.4 resolver choices 1-5

| # | Choice (spec lines) | Recommendation (proposal) | Founder decision / date |
|---|---|---|---|
| 1 | A relation target outside the grammar is `unresolved`, reason `malformed`; malformed text stays a lint (459-461) | Confirm: a relation must point at a concept. | ___ / ___ |
| 2 | `not_exported` also covers "not defined in the package" (462-464) | Confirm: receiver parity needs it (§4.3). | ___ / ___ |
| 3 | `shadowed`/`cycle` flags on every reference that found a concept, `hash_mismatch` included (465-466) | Confirm. | ___ / ___ |
| 4 | Cycles: only `depends_on` edges inside the unit; flag on any `via`; self-loops are not cycles (467-474) | Confirm, and decide the "Cycle flags" case below together with it. | ___ / ___ |
| 5 | Canonical report order by qualified form, then §3.3 order (475-479) | Confirm: needed for byte-identical reports across ports. | ___ / ___ |

### §5 closure choices 1-9

| # | Choice (spec lines) | Recommendation (proposal) | Founder decision / date |
|---|---|---|---|
| 1 | A `left_out` entry is kept only if its target is not in the final closure (536-538) | Confirm. | ___ / ___ |
| 2 | Imports are recorded whether or not the reference is followed (539-540) | Confirm: a self-contained packet needs it (§4.3). | ___ / ___ |
| 3 | A budget entry names the discovering reference; a cut primary has empty `from`, `via` `primary` (541-542) | Confirm. | ___ / ___ |
| 4 | With `text_refs` off, in-text references are `not_followed` (543-544) | Confirm (follows D3). | ___ / ___ |
| 5 | At the depth limit an unresolved reference is listed both as `left_out` `depth` and in the report (545-546) | Confirm. | ___ / ___ |
| 6 | The 0.1 notes come from the closure (547-555) | Confirm: it keeps Cycle 1 packets byte-identical. | ___ / ___ |
| 7 | At the depth limit a reference that is not followed is still listed (556-562) | Confirm: it fixes a misreading. | ___ / ___ |
| 8 | Every followed reference to a budget-cut concept is listed (563-580) | Confirm: it fixes a misreading in `ready` packets. | ___ / ___ |
| 9 | A pin that does not match is listed as `left_out` `hash_mismatch` (581-609) | Confirm (it is fix 2). | ___ / ___ |

### §6 inlining choices

| # | Choice (spec lines) | Recommendation (proposal) | Founder decision / date |
|---|---|---|---|
| 1 | A "plain reference" is the reference text as written (623-625) | Confirm as provisional; inlining stays off by default. | ___ / ___ |
| 2 | The rendered concept starts the inlining path (626-627) | Confirm as provisional. | ___ / ___ |
| 3 | Only the target's `definition` is inlined; nested references resolve from the target's scope (628-629) | Confirm as provisional. | ___ / ___ |
| 4 | Masked text is never inlined (630) | Confirm. | ___ / ___ |
| In a packet | A `left_out` reference stays as written, even if another concept has that id (634-639) | Confirm: inlining the other concept hands the reader the wrong meaning. | ___ / ___ |

Inlining's cost "has not been measured yet" (spec:632). Under D-01 inlining is a rendering, so
keep it off until a receiver test measures its utility.

### §8 package choices 1-5

| # | Choice (spec lines) | Recommendation (proposal) | Founder decision / date |
|---|---|---|---|
| 1 | Canonical order; `load` rejects unsorted or repeated exports and imports (745-747) | Confirm: one byte form per package. | ___ / ___ |
| 2 | A `tbs.concept/0.2` document's field order and full digest (748-749) | Confirm. | ___ / ___ |
| 3 | `confidence`, `source` and `version` are outside the digests (750-752) | Confirm: as in 0.1, and no float enters a digest. | ___ / ___ |
| 4 | Import resolution needs exact name, version and hash; no fallback (753-754) | Confirm. | ___ / ___ |
| 5 | Import cycles are found across a set of packages (755-756) | Confirm. | ___ / ___ |

### §9 packet choices 1-11

| # | Choice (spec lines) | Recommendation (proposal) | Founder decision / date |
|---|---|---|---|
| 1 | Resolution against the packet; a `left_out` entry gives class `left_out`, which does not block (784-787) | Confirm. | ___ / ___ |
| 2 | `closure.left_out` lists only references to workspace concepts (788-792) | Confirm. | ___ / ___ |
| 3 | The packet digest replaces concept documents by their digests; list order counts (793-796) | Confirm. | ___ / ___ |
| 4 | `mentions` (D8's draft default) (797-798) | Decide with D8. | ___ / ___ |
| 5 | A packet may have no primaries; a budget-cut primary stays in `primary` (799-801) | Confirm. | ___ / ___ |
| 6 | Field order; `resolution` optional (D6) (802-803) | Confirm; decide `resolution` with D6. | ___ / ___ |
| 7 | Markdown rendering rules, JSON for non-string attributes, draft 5's two rules (804-819) | Confirm as the control rendering (EXP-0034 P6 names it the control, not "the default"); renderings are chosen by measured utility (D-01, D-02). | ___ / ___ |
| 8 | The intent's references: resolved from the root, become primaries, can block (820-845) | Confirm: it fixes `[[ghost]]` compiling to `ready`. | ___ / ___ |
| 9 | Receivers replay the closure (846-901) | Confirm. | ___ / ___ |
| 10 | `build` refuses a packet its receiver would misread (902-918) | Confirm as a guard (it stays even after fixes). | ___ / ___ |
| 11 | A `left_out` `hash_mismatch` entry blocks (919-942) | Confirm (fix 2), and decide its "Not covered" case below. | ___ / ___ |

---

## The two refused cases

### Refused case 1: a wrong pin in the intent to a primary the budget cut

> "**Not covered: the intent.** An intent reference is resolved from the root, and §9 packet choice 8 reads one whose target, without its pin, names a primary the budget cut as `left_out` with reason `budget`, whatever its pin." — docs/protocol/tbs-0.2.md:936-938

> "Draft 7 does not give it a faithful form. `build` refuses it instead (choice 10, which now compares the intent's rows too). A faithful form would need an intent entry in `left_out`, for the owner." — docs/protocol/tbs-0.2.md:940-942

> "**Not fixed:** a faithful form needs an intent entry in `left_out`, a protocol choice for the owner (spec §9 packet choice 11, \"Not covered\")." — research/experiments/EXP-0029-pin-mismatch-left-out.md:263-264

(The backslashes escape plain double quotes in the file.)

- **Meaning.** `build(u, "see [[c@sha256:000…]]", ["c"], max_concepts=0)`: `c` is cut by the
  budget, so the intent row reads `left_out` `budget`, while the workspace says the pin is wrong
  (EXP-0029:253-255). `build` now refuses such a packet.
- **Options.** (i) Keep refusing (today). (ii) Add an intent entry to `left_out` (empty `from`,
  `via` `text`, reason `hash_mismatch`) that blocks: a packet format change that the receiver's
  replay must accept. (iii) *(mine)* Never let a budget cut a primary named by a pinned intent
  reference (a closure rule change).
- **Compatibility.** No recorded task has a pinned reference (spec:23), so no recorded packet is
  affected by any option; (ii) and (iii) change frozen `tbs/packet02.py` behaviour (new version)
  and the shared cases.
- **Recommendation (proposal).** (i): keep refusing. *Reason:* the sender gets an error instead of
  a wrong packet, the case was only seen in a fuzz, and under D-01 it matters little.

Founder decision: ___  Date: ___

### Refused case 2: spurious `cycle` flags

> "**Cycle flags (found by session 32's review; older than draft 7; not fixed).** A packet's `cycle` flags are computed over the `depends_on` edges the packet itself resolves, including the edges of references the closure left out, read against the packet's concepts." — docs/protocol/tbs-0.2.md:441-443

> "Whether flags must agree with the workspace is for the owner. One fix would leave left-out references' edges out of the packet's cycle graph, in sender and receiver alike." — docs/protocol/tbs-0.2.md:450-452

> "This is older than draft 7 and **recorded, not fixed**: whether flags must agree with the workspace is for the owner (spec §4.3, \"Cycle flags\", with the reproducer and one possible fix)." — research/experiments/EXP-0029-pin-mismatch-left-out.md:269-271

- **Meaning.** A packet can flag a reference `cycle` where the workspace has no cycle, because a
  left-out reference's edge is read against the packet's own concepts (spec:444-448). Flags change
  no class and no status; the reviewer's fuzz found 24 in 10 packets (spec:449-450).
- **Options.** (i) Document that flags are packet-relative and need not agree. (ii) The spec's fix:
  leave left-out references' edges out of the packet's cycle graph, in sender and receiver. Flags
  then cover cycles among carried concepts only: none would be spurious, but a cycle through a
  left-out concept would go unflagged. (iii) *(mine)* Drop `cycle` flags from 0.2 packets and keep
  them in the workspace report only.
- **Compatibility.** (ii) and (iii) change the resolution rows of any packet that has such an edge,
  in frozen code (`tbs/packet02.py`, `tbs/resolver.py`): new versions. Whether any of EXP-0024's 20
  recorded packets would change was **not checked** here; the fingerprint check would show it.
- **Recommendation (proposal).** (ii), built as a new version on a candidate branch, with the
  EXP-0024 fingerprint and the shared cases run first; until then (i), recorded as a known limit.
  *Reason:* a flag that names a cycle that does not exist misleads a reader, and (ii) is the
  smallest rule that removes it.

Founder decision: ___  Date: ___

---

## `packet02.load` accepts a non-object `attributes` value

> "A side finding for the product, not fixed here: `packet02.load` accepts a concept whose `attributes` is a string or null, and `render_markdown`, the markdown control, then raises." — research/experiments/EXP-0041-rev7-values-0.2.md:54-55

> "**Not fixed by sessions:** the runner defects (owner), and `packet02.load` accepting a non-object `attributes` value. `tbs/packet02.py` is pinned by EXP-0034, so that fix is the owner's call; the release notes list it." — research/decisions/ADR-0006-cycle4-plan.md:236-238

> "`tbs.packet02.load` accepts a concept whose `attributes` value is not an object. The file is pinned by EXP-0034, so the fix is the owner's call (ADR-0006 §7)." — RELEASE_NOTES.md:64-65

- **Meaning.** A malformed packet whose concept has `"attributes": "x"` or `null` loads without an
  error; rendering it then raises (`render_markdown` reaches `c["attributes"].items()` in
  `_concept_lines`, `tbs/packet02.py:748`). A verifier says "valid" about a packet it cannot render.
- **Options.** (i) Fix `tbs/packet02.py` in place: it only rejects malformed input, but the file's
  sha256 changes, so `tests/test_frozen_registry.py` fails and the EXP-0034 and EXP-0044 drivers
  refuse to run until the registry and the record are amended (a historical record would then point
  at a file that no longer exists in the tree). (ii) Leave `tbs/packet02.py` byte-identical and
  reject non-object `attributes` in an unfrozen caller (`tbs/cli.py` calls `packet02.load` at line
  213) and in the next packet version. (iii) Keep it as a stated limit.
- **Recommendation (proposal).** (ii) now, on a candidate branch with a test; fold the check into
  the next `tbs/packet02.py` version when one is made for another reason. *Reason:* it fixes the
  user-facing path without touching frozen evidence. Under D-01 it is a robustness item, not
  research.

Founder decision: ___  Date: ___

---

## How the quotes were checked

Every `> "…" — path:line` line in this file was compared, by a throwaway stdlib script in the
session's scratchpad, with the cited lines of the file at `85dbf86` (whitespace collapsed, `[…]`
splitting a quote into pieces that must appear in order, `\"` read as `"`). The line numbers in
tables and prose were read from the same tree. Nothing in this file was produced by running a
model on the protocol.

---

## Addendum, 2026-11-06 (added by runner session 3; the text above is unchanged)

**Status: PENDING.** No human decision is recorded in `governance/FOUNDER_DECISIONS_C05.md` on any of
D1 to D8 or draft 7's choices; every recommendation above is a proposal.

The independent governance review found all 33 quotes verbatim and all six fields present (G1 PASS,
`research/review/c05/governance/REVIEW.md`). Its finding F3: the "Original wording" of D5 and D8
leaves out parts of their rows without marking the cut (D5 quotes 492 of 873 characters, and the
omitted part holds the draft's stated reasons; D8 leaves out 162 of 766). The full rows, copied from
`docs/protocol/tbs-0.2.md` lines 1041 and 1044 at `bf3ad7f` by session 3:

```text
| D5 | How a message written in prose gets references: sender-side linking or a deterministic mention linker (ADR-0004 section 5) | Not decided; it has to be decided before the cross-context benchmark is registered. Draft 1 recommends, pending the owner, a deterministic mention linker over concept names and D7 aliases. The CLI and the extension would offer its matches for the sender to accept as `[[id]]`, so sender-side linking becomes a UI on the linker's output. Reasons: the linker runs without a model, which is the property ADR-0004 section 5 names as TBS's distinct contribution (only the gold labels need labellers); and the measure is then the linker itself, not how diligent a sender is. Draft 3 specifies the rule as §3.4 (linker v1): case, word boundaries, plurals and which definite descriptions count as unresolved. EXP-0024 registered it as provisional. |
| D8 | Where a packet carries the linker's questions about its message (§3.4 rule 9). §9's `open_questions` are derived from concepts, and an unresolved mention in the intent belongs to no concept. Found in draft 3, while EXP-0024's arm 3L was designed. | Not decided. Proposal: a hashed packet field `mentions`, which holds the linker's `ambiguous` and `unresolved` entries over the intent as `{kind, text, candidates}`. A non-empty `mentions` makes the packet `needs_clarification`. Receivers recompute it only if they hold the same workspace, so it is a sender claim, like `notes`. **Draft 4 implements this proposal as the draft default** (§9, packet choice 4), because EXP-0024's arm 3L needs a place for these questions. The owner may still choose otherwise. |
```
