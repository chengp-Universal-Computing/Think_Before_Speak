# ADR-0004: Cycle 2 plan: concept protocol, portable packages, the MV3 extension, and cross-context tests

- Status: **proposed** (runner session 12, 2026-11-03), for the owner to review. Nothing in it has
  been built yet.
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
- **Every Cycle 1 receiver got its content.** No test asked what a receiver can do when the
  message refers to context it does not have. That is the setting Cycle 2's features are for, and
  it is untested.

**What exists:** `tbs/concept.py` (typed concepts with relations and content hashes),
`workspace.py` (versioned concepts, dangling-relation check), `composer.py` (one-hop closure that
reports what it leaves out; markdown, compact and JSON renderings), and `elicitation.py` and
`model_elicitor.py`. The packet schema is `tbs.packet/0.1`. Ids are global within a workspace, and
there is no package format.

**Constraints:**
- Python standard library only.
- There is no `node` on PATH in sessions, so JavaScript cannot be executed or unit-tested here.
- No paid API credentials. The token budget is a ceiling, not a target. Cycle 1 used 162.9M
  tokens and $150.96 over 11 sessions, 97.9% of it cache reads.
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
`tbs.packet/0.1` packet must still load; new fields are optional.

| Feature | Requirement | Verified by |
|---|---|---|
| **Concept references** | In any text field: `[[id]]` (local), `[[pkg:id]]` (exported by a package) and `[[pkg:id@sha256:...]]` (pinned to a content hash). A concept's references are its explicit relations plus its in-text references. | Parser round-trip tests; references inside code spans or URLs are not matched. |
| **Dependency resolution** | A deterministic resolver classifies every reference as one of: resolved (and where from), unresolved, ambiguous (two candidates), hash mismatch, or part of a `depends_on` cycle. | Unit tests per class, plus a seeded random-workspace generator. |
| **Lexical scope** | Scopes nest: package, then workspace, then section (for example one artifact), then packet. A name resolves to the innermost scope that defines it. Shadowing is legal and reported. The same id may exist in two scopes. A packet carries enough scope data that the receiver resolves every reference exactly as the sender did. | A test that sender-side and receiver-side resolution are equal. The motivating case is EXP-0018's merged four-task file, where 13 checker patterns matched another task's text and scoring had to be per artifact. |
| **Context closure** | Transitive over configurable relation types (default `depends_on`, `part_of`, `refines`). Budgets: depth, concept count and rendered characters. The closure is the smallest set in which every reference resolves inside the packet or to a pinned import. Everything left out is listed with the reason. | Minimality and budget tests. Today's one-hop behaviour is the depth-1 case. |
| **Recursive inlining** | A rendering option: at a reference's point of use, inline the target's definition, recursively up to depth k and safe against cycles. Default off. | Cycle-safety tests. Its cost (duplicated text) is reported on saved packets before any receiver sees it. |
| **Portable packages** | `tbs.package/0.1`: name, version, exports, concepts with hashes, and imports by name, version and package hash. The package hash covers the sorted concept hashes and imports, and serialisation is deterministic. A packet either embeds its closure (self-contained) or references pinned package concepts (smaller, but the receiver needs the package). | Round-trip, tamper detection and import-resolution tests. |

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
  eliciting.
- The UI labels the deterministic elicitor as a weak offline baseline (F1 0.14 to 0.29 on
  independent sets), so it makes no claim the evidence does not support.
- Permissions: `activeTab`, `storage` and `scripting`. No host permissions by default, no network
  calls and no remote code (an MV3 rule).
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

Cost: the protocol and the extension make no model calls. By analogy with EXP-0018 ($4.41 for 130
calls), the benchmark should cost roughly $5 to $15 in model calls, plus the authoring.

### 6. Self-improvement in Cycle 2 (directive rule 5)

- Rerun `python3 -m research.experiments.exp_0022 --cycle 2` before the cycle closes. It is a cheap
  integrity monitor (invalid, stale or truncated handoffs, mode mismatches), not a causal test.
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
| research_planning (first 1.2 h) | `docs/protocol/tbs-0.2.md`; the reference parser and its tests; pre-register the cross-context benchmark design and start blind authoring, which needs no new code. |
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
4. Whether TBS handoffs may reference a committed standing package, and whether the runner should
   inline it (a runner change).

## Risks

- **The extension cannot be executed in sessions.** Its behaviour rests on an owner-run checklist.
  Mitigations: minimal JavaScript, rule data generated from Python, and static checks.
- **Python and JavaScript regexes differ.** Named groups are written differently, and Unicode
  `\b` and lookbehind behave differently. Exported rule data must stay within a common subset,
  checked by a Python test that rejects Python-only syntax, because a behavioural parity test needs
  `node`.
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
