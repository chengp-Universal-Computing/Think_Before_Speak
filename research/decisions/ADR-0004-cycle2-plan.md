# ADR-0004: Cycle 2 plan: concept protocol, portable packages, the MV3 extension, and cross-context tests

- Status: **proposed** (runner session 12, 2026-11-03), for the owner to review. Nothing in it has
  been built yet. Runner session 13 checked it against the code and records and corrected it (see
  "Review" at the end).
- Scope: Cycle 2 of the 48-hour run, from 18:51:46Z on 2026-11-03 to 06:51:46Z on 2026-11-04
  ("Concept Protocol & Browser Integration", directive v3.0).

## Context

**What Cycle 1 established** (EXP-0003 to EXP-0022; ADR-0002, ADR-0003):
- **Handoff form has no effect beyond length**, at every stage measured. That covers quizzes,
  clarification menus, work orders, condensed handoffs, large content and tight budgets
  (H-0001, H-0007).
  - The runner's own alternating handoffs show no difference either (EXP-0022).
  - Accuracy is at the ceiling whenever the receiver gets the content. Loss appears only under
    tight budgets, and there a packet's lead is the extra words its rendering adds (EXP-0019).
- **The packet form costs more.**
  - Against a plain prose digest of the same facts it costs 1.75x the tokens (EXP-0008).
  - Against the runner's structured prose notes it costs 1.07x (EXP-0022).
  - Compact rendering cuts input tokens by 7.2%, but not total cost (EXP-0017).
- **The one supported product claim is elicitation of requests** (H-0005, two independent
  model-labelled sets). The model elicitor reaches F1 0.65 to 0.79; the deterministic one reaches
  0.14 to 0.29, so its word lists do not transfer.
  - On the fresh v3 set, most open meaning is semantic: unnamed referents ("the schedule change",
    "the cap Denise gave us") and deliverables with no destination.
  - Elicitation does not rescue a lossy handoff (H-0004).
- **No Cycle 1 test gave a receiver a message that refers to context it has never seen.**
  Receivers got the whole thread or a condensed handoff of it.
  - Quiz receivers answered the gold-UNKNOWN questions with 0 fabrications (EXP-0003, EXP-0004).
  - Where a condensed handoff lost a value, haiku receivers wrote TODO rather than guess, as the
    work-order prompt told them to (EXP-0016).
  - What is untested is a message that names something the receiver lacks ("the retention rule
    from the March review"), scored on whether the receiver notices the gap or fills it. That is
    the setting Cycle 2's features are for.

**What exists:**
- `tbs/concept.py`: typed concepts with relations and content hashes.
- `workspace.py`: versioned concepts and a dangling-relation check.
- `composer.py`: a one-hop closure over every relation type that reports what it leaves out, with
  markdown, compact and JSON renderings.
- `elicitation.py` and `model_elicitor.py`.

Facts about this code that the spec has to take into account:
- The packet schema is `tbs.packet/0.1`. Ids are global within a workspace, and there is no
  package format.
- Concept and packet hashes are SHA-256 truncated to 16 hex digits (64 bits).
- The packet hash covers the intent, the sorted concept hashes and the primary ids. It does not
  cover `notes`, where the closure report goes today, or sender and receiver.
- **The runner depends on this code.** It loads every TBS handoff with
  `ConceptPacket.from_json` and renders it with `render_markdown` (`orchestrator/runner.py`).
  - `from_json` accepts only `tbs.packet/0.1` and rejects unknown concept fields.
  - So Cycle 2 must keep that path byte-identical. Session handoffs stay 0.1 until the runner is
    changed.

**Constraints:**
- Python standard library only.
- There is no `node` on PATH in sessions, so JavaScript cannot be executed or unit-tested here.
- No paid API credentials. The token budget is a ceiling, not a target. Sessions 1 to 11 of
  Cycle 1 used 162.9M tokens and $150.96 (ledger), and 97.9% of those tokens were cache reads.
- `gates/`, `research/benchmarks/data/` and the trusted manifest are not edited.

## Decision

### 1. The yardstick

Every Cycle 2 feature is judged on two things.
- **What it enables.** A receiver, or a deterministic checker standing in for one, can do something
  it could not do before without the sender's context: resolve a reference, detect that a needed
  definition is missing, verify that a meaning is unchanged, or load a shared vocabulary offline.
- **What it costs.** Measure what the receiver reads (rendered characters and estimated tokens), and
  for model calls, input plus output tokens and dollars (EXP-0017 lesson). Any comparison of forms
  budgets or reports what the receiver reads (EXP-0019 lesson).

Handoff accuracy with the content present is not the yardstick; it has no headroom.

### 2. Protocol: `tbs 0.2` (spec first, then code)

The spec goes in `docs/protocol/tbs-0.2.md`, written before the code and versioned with it. Every
`tbs.packet/0.1` packet must still load, and its 0.1 rendering and hash rule stay unchanged. 0.2
packets carry `tbs.packet/0.2`, and their new fields are optional. Unknown fields still fail
validation.

| Feature | Requirement | Verified by |
|---|---|---|
| **Concept references** | In any text field: `[[id]]` (local), `[[pkg:id]]` (exported by a package) and `[[pkg:id@sha256:...]]` (pinned to a content hash). A concept's references are its explicit relations plus its in-text references. | Parser round-trip tests; references inside code spans or URLs are not matched. |
| **Dependency resolution** | A deterministic resolver classifies every reference as one of: resolved (and where from), unresolved, ambiguous (two candidates), hash mismatch, or part of a `depends_on` cycle. | Unit tests per class, plus a seeded random-workspace generator. |
| **Lexical scope** | A workspace contains sections (for example one artifact), and sections may nest. An unqualified `[[id]]` resolves outward from the concept that contains it: its own section, each enclosing section, then the workspace. Shadowing is legal and reported, and the same id may exist in two scopes. A name that is not visible from the reference but is defined in two or more sibling sections is reported as ambiguous, not resolved. Package concepts are reached by a qualified `[[pkg:id]]`. The spec decides whether an unqualified name may fall back to imports; if it may, adding an import can change what an existing unqualified name means. A packet records each concept's scope path and its pinned imports, so the receiver resolves every reference exactly as the sender did. | A test that sender-side and receiver-side resolution are equal. The motivating case is EXP-0018's merged four-task file, where 13 checker patterns matched another task's text and scoring had to be per artifact. |
| **Context closure** | Transitive over in-text references and the configured relation types (default `depends_on`, `part_of`, `refines`). Budgets: depth, concept count and rendered characters. Within what it follows, the closure is the smallest set in which every reference resolves inside the packet or to a pinned import. Everything left out is listed with the reason: a relation type not followed, a budget cut-off or an undefined target. | Minimality and budget tests. Today's composer follows *every* relation type one hop. So Cycle 1's behaviour is depth 1 over all relation types, not depth 1 with the default types, and the rebuild tests (section 3) use that setting. |
| **Recursive inlining** | A rendering option: at a reference's point of use, inline the target's definition, recursively up to depth k and safe against cycles. Default off. | Cycle-safety tests. Its cost (duplicated text) is reported on saved packets before any receiver sees it. |
| **Portable packages** | `tbs.package/0.1`: name, version, exports, concepts with hashes, and imports by name, version and package hash. The package hash covers the sorted concept hashes and imports, and serialisation is deterministic. A packet either embeds its closure (self-contained) or references pinned package concepts (smaller, but the receiver needs the package). | Round-trip, tamper detection and import-resolution tests. |

**Hashes.** 0.1 hashes are SHA-256 truncated to 16 hex digits.
- That detects accidental change. A deliberate collision needs only about 2^32 attempts, so it
  does not detect tampering by someone who writes both versions.
- 0.2 pins, package hashes and 0.2 packet hashes use the full 64-hex digest.
- 0.1 packets keep their 16-hex hashes and verify by the 0.1 rule.
- The 0.2 packet hash covers every field a receiver uses: scope paths, imports and pins, and the
  closure report. Today's `notes` are not hashed.

### 3. Verified concept compilation

`python -m tbs compile` runs one pipeline: text or workspace, then elicit, resolve, close, render. A
compilation is **verified** when all of these hold:
- every reference resolves, or the packet is `needs_clarification` and lists the unresolved ones as
  questions;
- every hash verifies;
- the closure is minimal and within budget;
- the JSON round-trips byte-identically;
- the same inputs give the same bytes.

Tests:
- golden files;
- the seeded generator;
- every Cycle 1 packet the repository can rebuild, rendering byte-identically to Cycle 1:
  - the committed bootstrap handoff;
  - the sender packets rebuilt from saved replies by `blind_sender.parse_packet_reply` (EXP-0014 to
    EXP-0019), the same approach as EXP-0017's rendering digest test.

  EXP-0018's invalid packet must stay invalid.

  **The reference already exists, made by Cycle 1 code** (`tests/test_cycle1_packets.py`, runner
  session 13). It pins sha256 digests of the markdown, compact and JSON renderings:
  - the bootstrap handoff, which loads with every hash verified and whose JSON round-trips
    byte-identically, with the file ending in one newline after `to_json()`;
  - the 55 valid saved sender packets: EXP-0014 4, EXP-0015 8, EXP-0016 16, EXP-0018 15 and
    EXP-0019 12;
  - EXP-0018's one invalid packet, which stays invalid.

  `render_markdown` has not changed since the bootstrap commit (`e386d90`), and the benchmark's
  packet builder has not changed since `53a3951` (session 8, which ran EXP-0015). The Cycle 2
  compiler has to reproduce these renderings in 0.1 mode (depth 1, every relation type).

This is the "verify concept compilation" deliverable, and it is fully deterministic, with no model
calls.

### 4. The Chrome MV3 extension (installable prototype)

The extension lives in `extension/`, with a manifest v3, a content script, a popup and an options
page.
- A "Think before sending" action on the focused message box (a `textarea` or `contenteditable`)
  of any page:
  - it runs the deterministic elicitor locally and shows its questions;
  - the user answers or dismisses them;
  - it composes a packet and inserts a rendering (compact by default) into the box.
- A second action, "ask the assistant to clarify first", inserts an instruction based on the model
  elicitor's request guideline v2. It makes no API call; the user's own chat model does the
  eliciting. That guideline was tested only with Claude models through `claude -p` (EXP-0005,
  EXP-0007), so in any other chat model it is untested, and the UI says so.
- The UI labels the deterministic elicitor as a weak offline baseline (F1 0.14 to 0.29 on
  independent sets), so it makes no claim the evidence does not support.
- **Which rule set is exported has to be decided** (not stated in the first draft).
  - `det_v1` is the product default and the gate baseline. On v3 its precision is 0.12: 29 false
    positives, 13 of them acronyms (EXP-0007).
  - `det_v2` reaches precision 0.50 at F1 0.29: 5 right out of 10 non-disputed predictions, a
    small count.
  - Every false positive is a question the user has to dismiss, so `det_v2`'s rules are the better
    offline pre-filter. The gate is unaffected, because the extension is not gated.
- Permissions: `activeTab`, `storage` and `scripting`. No host permissions by default, no network
  calls and no remote code (an MV3 rule).
  - The content script is therefore **injected on demand** with `chrome.scripting.executeScript`,
    after a user gesture (the toolbar action or a keyboard command), and reads the focused box.
  - It is not declared in the manifest's `content_scripts`, because match patterns there count as
    host permissions.
  - Boxes inside cross-origin frames may be out of reach under `activeTab`. The owner checklist
    covers that case.
- Site adapters (claude.ai, chatgpt.com and others) are optional and an owner decision. The generic
  adapter comes first.
- One source of truth: the elicitor's word lists and rules are exported from Python as JSON, and
  the JavaScript only interprets them.

Verification inside sessions (no `node`):
- manifest schema and permission checks;
- byte-for-byte parity of the exported rule data with the Python elicitor;
- a static check that the bundle contains no `fetch`, `XMLHttpRequest`, `WebSocket`, `eval` or
  remote script URLs;
- an optional JS parity test that runs only where `node` exists.

The JavaScript's behaviour is verified by an owner-run checklist (load unpacked, then try it on a
test page and a chat page), written in `extension/INSTALL.md`. The cycle report must say plainly
that sessions could not execute it.

### 5. Cross-context tests against natural-language baselines (pre-registered, model calls)

**Task family: messages that refer to context the receiver does not have.** Fresh, blind-authored
tasks, frozen and hashed before any receiver call; dev and held-out kept separate; the owner pins
them.
- The sender's message refers to concepts defined in an earlier context, such as a design note,
  a decision log or a prior thread ("apply the retention rule from the March review").
- The receiver writes a work artifact, scored by `work_order`-style deterministic value checks.

**Inputs the design has to fix before pre-registration** (the first draft left them open):
- **Where arm 3's workspace comes from.** The compile step needs the prior context as concepts.
  There are two options, and the pre-registration names one:
  - *Task authors write the concepts with the context.* Arm 3 then tests the protocol on ideal
    concepts, and arm 4's digest is written from the same concepts, as in EXP-0008.
  - *A blind model sender builds them.* Its cost and fidelity count, as in EXP-0014 to EXP-0019.
- **The receiver prompt.** Cycle 1's work-order prompt says "write TODO instead of guessing", and
  its system prompt says "Never guess". With that prompt, haiku wrote TODO rather than guess
  (EXP-0016).
  - Fabrication can only be measured under a prompt that does not forbid it. So the
    pre-registration either runs arm 1, the message as people send it, without that instruction,
    or crosses the instruction as a factor.
  - Flagging is scored deterministically through a pre-registered marker (for example an
    `UNRESOLVED:` line).

Arms (receiver inputs):
1. the message only, the baseline as people send it;
2. the message plus the full prior context, the upper bound and the cost ceiling;
3. the message plus the compiled TBS closure of what it references;
4. the message plus a prose digest of the same referenced content, length-matched to arm 3's
   rendered length (the EXP-0019 control);
5. optional: the message with pinned references only, plus the package.

Measures:
- required values;
- fabricated values, where the receiver guesses an unresolved referent instead of flagging it;
- receiver-read tokens, input plus output tokens, and dollars.

Primary question: does arm 3 reach arm 2's success at materially lower cost? Arm 3 against arm 4
(form at matched length) is reported, and expected to be null.

**Sender-side measure: the feature's distinct contribution.** Before sending, does the compile
step's unresolved-reference report find the references the receiver will need?
- Measured as recall and precision against blind, two-labeller gold of needed references.
- Compared with the deterministic elicitor's dangling-reference rule and with the model elicitor
  (H-0005).
- This is the one place where TBS could do something prose cannot: know what the receiver lacks,
  before sending, without a model.
- **The mechanism has to be named first.** The resolver sees only explicit `[[id]]` references. A
  message written in prose ("apply the retention rule from the March review") has none. So the
  spec has to add one of these two mechanisms, and the test measures that one:
  - *Sender-side linking:* the CLI or the extension offers workspace concept names to insert as
    `[[id]]`. The test then measures how often senders link what the receiver needs.
  - *A deterministic mention linker:* it matches concept names and declared aliases in the
    message, and reports definite descriptions with no match ("the X from Y") as unresolved.
- The linker matches surface text, as `det_v1` and `det_v2` do, and those rules did not transfer.
  On v3's 7 agreed dangling references, `det_v1` found 1 and `det_v2` found 2; both model
  elicitors found 7 (EXP-0007).
- The linker has one advantage those rules lacked: the workspace's own concept names. The model
  elicitor is still the bar it has to clear.

Cost: the protocol and the extension make no model calls. By analogy with EXP-0018 ($4.41 for 130
calls), the benchmark should cost roughly $5 to $15 in model calls, plus the authoring.

### 6. Self-improvement in Cycle 2 (directive rule 5)

- Rerun `python3 -m research.experiments.exp_0022 --cycle 2 --out <new record>/results.json`
  before the cycle closes, as a new experiment record. Without `--out` the command only prints.
  It is a cheap integrity monitor (invalid, stale or truncated handoffs, mode mismatches), not a
  causal test.
- A candidate, which needs evidence before it is adopted: TBS handoffs repeat the same standing
  concepts every session (evaluation rules, owner items, tooling notes). A committed standing
  package, referenced by pinned id, would carry only the deltas and stop the rules drifting.
  - Measured deterministically: handoff characters, and the diff of standing text across sessions.
  - Its receiver-side effect would need the runner to inline the package, which is a runner change
    and an owner decision.

### 7. Order of work

At Cycle 1's pace (11 sessions in its first 8 hours) a cycle holds about 14 to 16 sessions.

| Phase (Cycle 2 clock) | Work |
|---|---|
| research_planning (first 1.2 h) | `docs/protocol/tbs-0.2.md`: draft 0 exists (session 13); settle its open decisions after the owner's review. The reference parser and its tests; pre-register the cross-context benchmark design and start blind authoring, which needs no new code. |
| implementation (to 6.6 h) | Scope and resolver; closure with budgets; inlining; packages; CLI (`compile`, `pack`, `verify`, `resolve`); the extension prototype and its structural tests; `INSTALL.md`. |
| testing_verification (to 8.6 h) | Compilation verification on golden, generated and saved Cycle 1 packets. Freeze the benchmark tasks, then run it. |
| self_improvement (to 10.3 h) | Rerun `exp_0022 --cycle 2`. Measure the standing-package candidate deterministically. |
| git_checkpoint, report_next_cycle | `reports/CYCLE_02.md`; the Cycle 3 plan. |

## Not in Cycle 2

- More handoff-form or elicitation comparisons on Cycle 1's dev tasks (closed by ADR-0003
  addendum 5).
- Any change to the elicitation gate. What it protects is an owner decision.
- Paid API credentials, a model API inside the extension, or nested runners.
- Product claims from model judgments alone.

## Owner decisions this plan needs

1. Approve or adjust the plan, especially the yardstick (section 1) and the benchmark arms
   (section 5).
2. Extension:
   - which chat sites, if any, get adapters beyond the generic one;
   - confirm no network or model API access;
   - whether to publish the extension or keep it unpacked only.
3. Pin the cross-context benchmark data once it is frozen. Pin the Cycle 1 data still pending, too.
4. Whether TBS handoffs may reference a committed standing package, whether the runner should
   inline it, and whether the runner should accept `tbs.packet/0.2` handoffs at all. All three are
   runner changes.

## Risks

- **The extension cannot be executed in sessions.** Its behaviour rests on an owner-run checklist.
  Mitigations: minimal JavaScript, rule data generated from Python, and static checks.
- **Python and JavaScript regexes differ.** Named groups are written differently, and Unicode
  `\b` and lookbehind behave differently. Python passes flags such as `re.I` as arguments, so
  each exported pattern has to carry its flags. Exported rule data must stay within a common subset,
  checked by a Python test that rejects Python-only syntax, because a behavioural parity test needs
  `node`.
- **The runner reads handoffs with the product code.** A Cycle 2 change to 0.1 loading or to
  `render_markdown` would change what every later session receives, and a loader error replaces
  the handoff with an error line.
  - Mitigations: put the 0.2 code in new modules, and keep the 0.1 path pinned by
    `tests/test_cycle1_packets.py`.
  - The runner imports `tbs.composer` once per process, so a change only reaches it at the next
    runner restart, and a breakage would show up late.
- **Site adapters are brittle**, because chat pages change their DOM. Generic adapter first.
- **Cross-context tasks are hard to author without leaking the referenced content into the
  message.** Use blind authors, a parity check that the message alone lacks the values, and an
  oracle and null receiver check before any model call (as in EXP-0013 and EXP-0015).
- **The primary comparison may again show cost rather than benefit.** That is still a result: it
  tells the final report what the protocol is for and what it costs.

## Consequences

- If adopted, Cycle 2 starts with the spec. Each feature lands with its tests and a recorded
  receiver-read cost before any model-based test uses it.
- `tbs.packet/0.1` stays loadable. `render_markdown` stays the runner's default until a measured
  reason says otherwise.

## Review (runner session 13, 2026-11-03)

Session 13 checked this plan against the code and the records, with no model calls. Its scope and
order of work are unchanged.

**Confirmed as written:**
- **Ledger** (`orchestrator/token_ledger/ledger.jsonl`). Sessions 1 to 11 used 162,947,526 tokens
  and $150.96, and 97.9% of the tokens were cache reads. With session 12 the totals are
  175,757,972 tokens and $158.39.
- **Elicitation F1** (EXP-0005, EXP-0007).
  - v2: haiku 0.709, opus 0.789, `det_v1` 0.286.
  - v3: haiku 0.648, opus 0.657, `det_v1` 0.140, `det_v2` 0.294.
- **Other numbers:**
  - 1.75x is 833 / 477 handoff-only tokens (EXP-0008);
  - 1.07x (EXP-0022) and the 7.2% cut (EXP-0017);
  - 130 calls for $4.41 (EXP-0018);
  - 13 cross-task pattern collisions (session 9);
  - 11 sessions in the cycle's first 8.0 hours.
- **The phase table** matches the phase fractions in `orchestrator/runner.py` (0.10, 0.55, 0.72,
  0.86 and 0.90 of 12 h).
- **Not rechecked:** that sessions have no `node` on PATH. The check needed an approval this
  session did not have.

**Corrected:**
1. **Context.** "Every Cycle 1 receiver got its content" overstated the gap.
   - Condensed-handoff receivers lacked the lost values and wrote TODO, as their prompt told them
     to (EXP-0016).
   - Quiz receivers answered the gold-UNKNOWN questions without fabricating.
   - The untested part is narrower: a message that names context the receiver has never seen.
2. **Closure.** Today's composer follows every relation type, so "today's behaviour is the depth-1
   case" was false under the stated default types. The closure also follows in-text references,
   which the first draft listed as references but did not follow.
3. **Lexical scope.** The nesting made the packet the innermost scope. That contradicts per-section
   resolution in the motivating merged-task case. It is now stated as resolution outward from the
   referencing concept. Whether names fall back to package imports is left to the spec.
4. **Hashes.** 0.1 hashes are 64-bit truncations, and the packet hash leaves `notes` unhashed.
   Tamper detection and a verifiable closure report need full digests, and a 0.2 hash that covers
   both.
5. **The runner depends on the 0.1 path.** The runner loads handoffs with `tbs.composer`. That
   path, and the Cycle 1 rebuild reference in section 3, are now pinned by
   `tests/test_cycle1_packets.py` (7 tests). Mutation checks show they are not vacuous:
   - a one-character change to `render_markdown` fails 6 tests;
   - one extra character in the concept hash fails 14, counting subtests.
6. **Section 5 left three inputs open.**
   - Where arm 3's workspace comes from.
   - The receiver prompt. Its "write TODO" and "Never guess" instructions remove the headroom of
     the fabrication measure.
   - How the compile step finds references in a message written in prose. This is a gap fill:
     the sender-side test needs a named mechanism, either sender-side linking or a deterministic
     mention linker.
7. **Extension.**
   - On-demand injection under `activeTab`, not manifest `content_scripts`.
   - The exported rule set has to be chosen (`det_v1` precision 0.12, `det_v2` 0.50).
   - The clarify-first guideline is untested outside Claude models.
8. **Section 6.** The `exp_0022` rerun needs `--out`, or it only prints.

**Also done: the spec draft.** Session 13 wrote `docs/protocol/tbs-0.2.md` as draft 0, the one
exception the handoff allowed. Nothing in it is built.
- It makes the corrections above concrete.
- It documents the 0.1 hash rule exactly. The packet hash escapes non-ASCII text and the concept
  hash does not, which a JavaScript verifier has to copy. This was checked against the code.
- It lists 7 open decisions (D1 to D7). D2, section-qualified references `[[a/b/id]]`, is an
  addition to this plan's feature list. Strict lexical scope needs it, so that a reference can
  point into a section.
