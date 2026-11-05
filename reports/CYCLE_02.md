# Cycle 02 report: Concept Protocol & Browser Integration

**Status: summary written; the runner's record follows at the boundary.** Cycle 2 runs from
2026-11-03T18:51:46Z to 2026-11-04T06:51:46Z (run `run-976d7098`). Each runner session adds a
"Runner session N" section below. Runner session 38 (self_improvement) wrote the **Cycle 2 summary**
from those sections and the records, through session 37's ledger row. A session's ledger row is
written only when it ends, so session 38 is not in its figures. At the cycle boundary the runner
appends its measured record between `runner:begin` and `runner:end` markers. The Cycle 3 plan is
`research/decisions/ADR-0005-cycle3-plan.md` (proposed). Runner session 39 reviewed that plan against
the code (its "Review" section). It also found that session 38's fact-check of the summary was
stopped before it reported (the correction at the end of session 38's section), and had the summary
fact-checked again (session 39's section). Runner session 40 read the report as a whole and fixed
the contradictions between sections that a fresh reader found, without refreshing any figure (its
section lists each change).

## Plan and owner input

- **The plan** is `research/decisions/ADR-0004-cycle2-plan.md`. It is still **proposed** (line 3),
  with no owner approval recorded in the repository.
- **Session 25 found no owner input.**
  - The working tree started clean at `1133bfb`, the runner's Cycle 1 checkpoint.
  - No file records an owner decision.
  - The session could not read the remote refs (`git ls-remote` and `git log origin/...` needed an
    approval it did not have). So "`origin/main` is still `aca85e1`" was last confirmed by Cycle 1.
- **Owner-independent work goes ahead.** The cycle's objectives come from the directive
  (`orchestrator/cycles.json`). The owner-gated items wait:
  - ADR-0004 approval;
  - extension site adapters and publication;
  - pinning benchmark data;
  - runner changes (a standing package, inlining, accepting `tbs.packet/0.2`);
  - the ledger fix.

## Objectives and deliverables (`orchestrator/cycles.json`)

| Item | State | Evidence |
|---|---|---|
| Concept References | **Parser built** (session 25) | `tbs/references.py`, spec §3 draft 1, 46 shared conformance cases |
| Dependency Resolution | **Resolver built** (session 26) | `tbs/resolver.py`, `tbs/canonical.py`, spec §4.2 and §4.4 draft 2, EXP-0023 |
| Lexical Scope | **§4.1 and §4.2 built** (session 26); **§4.3, receiver parity over packets, built** (session 28). **Session 32** closed §4.3's known gap (a mismatched pin read as an outer concept) with a draft default, so `build` refuses none of the property tests' 900 packets. | Draft defaults for D1 and D2 implemented, not settled. `tests/test_packet02.py` checks parity on 300 seeded workspaces, three ways; EXP-0029. |
| Context Closure | **Built** (session 27), with 0.1 mode. Session 28 added choice 7 (the depth limit). **Session 31** fixed a budget defect: choice 8 lists every reference to a cut concept, where a second reference used to be misread. Receivers now replay the closure (packet choice 9). **Session 32:** choice 9 lists a pin that does not match as `left_out` with reason `hash_mismatch`, which blocks (a draft default). | `tbs/closure.py`, spec §5 draft 7 (nine choices for the owner), EXP-0025, EXP-0028, EXP-0029. D3 and D4 run on their draft defaults. |
| Recursive Inlining | **Built as a text function** (session 27), and **a packet rendering option**, off by default (session 28) | `tbs/inline.py`, `tests/test_inline.py`, spec §6 draft 3 (four choices). Cost on saved packets not measured: no Cycle 1 packet has an in-text reference. |
| Portable Representation Packages | **Built** (session 27): `tbs.package/0.1`. The packet's self-contained and pinned modes were built in session 28. | `tbs/package.py`, `tests/test_package.py`, spec §8 draft 3 (five choices for the owner); `tbs/packet02.py` |
| Chrome MV3 extension | **Both actions built.** Session 28: the manifest (`activeTab` and `scripting` only), the "ask the assistant to clarify first" action, data exported from Python, structural tests and an owner checklist. Session 29: the offline checker `det_v2p`, det_v2 ported with no regexes. In Python it equals det_v2 on 10,220 texts (EXP-0026), and the JavaScript is a line-by-line transcription. No JavaScript has been run: there is no `node`, and `jsc` needs an approval. | `extension/`, `tbs/extension_export.py`, `tbs/candidates/elicitation_det_v2p.py`, `tests/test_extension.py`, `tests/test_det_v2p.py`, `extension/INSTALL.md`; ADR-0004 §4 |
| Comparison with natural-language baselines | **Pre-registered** (session 27): EXP-0024, arms 1 to 4 and 3L, crossed with the guess instruction. **Driver complete and the dev pipeline run** (session 28; 21 calls, USD 0.15, dev only). **Analysis assembly written and tested before any held-out call** (session 33: the gold check and its verdicts, rescoring without dropped checks, Q2's pairing, Q4's items and gold; it reproduces session 28's dev numbers). **Held-out runs and the registered analysis done** (session 34; 204 calls, USD 1.92, no errors; final). Q1 yes: arm 3 passes 108/110 against arm 2's 106/110 at 0.482 of its input tokens. Q2 no form effect. Q3a not a measured risk, and Q3b no signal: no arm fabricated a gap. Q4: linker v1 clears the model bar, but does not beat the surface rules on precision (0.890 against 0.950). Arm 3 mentions superseded values more often than arm 2 (forbidden values kept out in 60 against 71 of 84), as history notes, not values in use. A failure review of all 52 failed checks found no wrong value: 21 are checker misses, including every failure in arms 2 and 3, and 28 of arm 3L's 30 omissions trace to linker v1. **Session 35:** all 97 forbidden failures at G1 are mentions too, none a use. A checker v2 candidate, built from the 21 misses, was audited on recorded artifacts and not applied (EXP-0030). | `research/experiments/EXP-0024-cross-context-preregistration.md`, `research/experiments/exp_0024_runs.py`, `research/experiments/exp_0024_report.py`, `research/experiments/EXP-0024/runs/`. D5 is still provisional; linker v1 is spec §3.4 |
| Installable extension prototype | **Loadable unpacked, not yet verified.** Both actions are built (sessions 28 and 29). The owner checklist in `extension/INSTALL.md` (12 items, 11 with expected outputs and one for reporting errors) has not been run, nor has the JavaScript parity runner `tests/js/det_v2p_parity.js`. | `extension/` |
| Verified concept compilation | **Built, on draft defaults** (as in the summary below). The parser (session 25), the digest and resolver (session 26); the closure with 0.1 mode, packages and inlining (session 27); `tbs.packet/0.2` with its rendering, receiver parity, inlining as a rendering option, and the CLI's `compile`, `resolve`, `pack` and 0.2 `verify` (session 28). **Session 30:** shared packet cases (13 cases, 22 rejects, 2 accepts; EXP-0027). Writing them found that the intent's references were never read, so `[[ghost]]` compiled `ready`. That is fixed in spec draft 5, §9 choice 8. **Session 31 (EXP-0028):** `load` now checks that the closure is minimal, in breadth-first order and within budget (§9 packet choice 9), so ADR-0004 §3's closure condition is checked by the receiver too, not only in the sender's tests. 2 new cases and 28 rehashed rejects. A receiver that checks only digests passed all 22 of session 30's rejects, and fails 28 of the 50 now. `build` refuses a packet its receiver would misread (§9 choice 10), which keeps a known parity gap (§4.3, mismatched pins) away from receivers. An independent review found 5 more problems, all fixed. **Session 32 (EXP-0029):** the known gap is closed by a draft default (spec §5 closure choice 9, §9 packet choice 11), so `build` no longer refuses it and the receiver reads the block the workspace reads. 2 new cases and 4 rehashed rejects (17 cases, 54 rejects, 32 rehashed), each rejected first by the check it was written for. An independent review found an older intent case (a wrong pin to a budget-cut primary read as `left_out` in a `ready` packet), now refused by `build`, and spurious `cycle` flags, recorded for the owner. No JavaScript port of the packet yet. | The Cycle 1 reference is pinned by `tests/test_cycle1_packets.py`; EXP-0023, EXP-0025, EXP-0027, EXP-0028, EXP-0029; `tests/test_packet02.py`, `tests/test_cli02.py`, `tests/test_packet_conformance.py`; `docs/protocol/conformance/packets-0.2.json`; spec draft 7 |
| Cross-context communication tests | **Tasks frozen and labelled** (session 28). The dev stage was done in session 27. In session 28 the 8 held-out tasks were authored blind, all accepted with no repair round, and frozen (`research/benchmarks/cross_context_v1/heldout.json`, sha256 `6cbd5e41…`). Section 9's validity checks pass on all 8. The second labeller matched all 55 author referents. **Run in session 34** (testing_verification): 160 receiver calls on 8 tasks, 5 arms and 2 instruction levels, with the gold check (55 of 56 checks confirmed, 1 dropped as a pattern miss) and the sender-side measure. | `research/benchmarks/cross_context.py`, `tbs/linker.py`, EXP-0024, `research/experiments/EXP-0024/analysis_heldout.json` |
| Checker v2 candidate (testing & verification, self-improvement prep) | **Built and audited, not adopted** (session 35, EXP-0030). It reads unit-in-key and snake_case forms. Version 0.1 recovers all 21 recorded EXP-0024 misses (in-sample) and 4 never recorded before, out of sample. An independent code review then found 8 ways it reads unstated values; one of them made 4 recorded passes misreadings. Version 0.2 fixes them, with the same audit results apart from the cross-task set, which loses 5 passes: those 4 and one faithful reading. 0.2 has no out-of-sample test. It never rescores; adoption needs a pre-registration and the owner. | `research/benchmarks/checker_v2.py`, `tests/test_checker_v2.py`, `research/experiments/exp_0030_checker_v2.py`, `research/experiments/EXP-0030/` |
| Self-improvement comparison (directive rule 5, ADR-0004 §6) | **Run** (session 36, EXP-0031): EXP-0022's instrument, unchanged, on sessions 25 to 35, plus the standing-package measure. **No metric flagged**, on ledger or transcript tokens; no process change. The integrity checks found that **the ledger keeps only the last segment of a re-invoked session**: 5 of 11 sessions, 184.8M tokens missing. TBS handoffs are now 1.75× the same sender's prose (Cycle 1: 1.07×). The standing package has 9 to 18% headroom: not supported. | `research/experiments/EXP-0031-cycle2-handoff-comparison.md`, `research/experiments/EXP-0031/`, `research/experiments/exp_0031_*.py` |
| Forbidden-use rule candidate (self-improvement) | **Built, reviewed and audited; not safe, not adopted** (session 37, EXP-0032). A forbidden check fails only where the old value is used, not where it is named as history. An independent review found the first draft read 75 of 97 adversarial uses as mentions; all 15 findings were fixed before the freeze. Frozen 0.1: 160 of 187 in-sample false alarms pass, and it fails all 989 injected uses. Out of sample, 12 of 12 on EXP-0024 dev but only 3 of 121 on the work-order runs, whose mentions are exclusion lists. **A second adversarial pass: 31 of 94 new uses read as mentions, all in prose or markdown** (0 of 28 in config formats). It never rescores. | `research/benchmarks/forbidden_use.py`, `tests/test_forbidden_use.py`, `research/experiments/exp_0032_forbidden_use.py`, `research/experiments/EXP-0032/` |
| This report | **Summary written** (session 38), **fact-checked by a fresh subagent and the Cycle 3 plan reviewed** (session 39), **read as a whole for contradictions between sections** (session 40). Sessions 25 to 40 each have a section. | "Cycle 2 summary" below; ADR-0005 "Review" |

## Cycle 2 summary

Written by runner session 38 from the session sections below and the committed records. Nothing in
it is new evidence. Each figure is cited to the session or experiment that measured it. The token
figures were recomputed in session 38 (see "Token use"). Session 39 had it fact-checked by a fresh
subagent and corrected one wrong attribution and five wordings; no figure changed (session 39's
section lists each). Session 39 also added one process lesson and owner item 9, each marked.
Session 40 relabelled two token percentages as covering sessions 25 to 37, as ADR-0005 already
does; no figure changed (session 40's section).

### Deliverables (directive v3.0, Cycle 2)

| Deliverable | State |
|---|---|
| Installable extension prototype | **Built; loads unpacked in principle; not verified.** MV3 with `activeTab` and `scripting` only: no host permissions, no declared content script and no network APIs (static scan). Both actions are built to work through on-demand injection: "ask the assistant to clarify first" and the offline checker `det_v2p`, which equals det_v2 on 10,220 texts in Python (EXP-0026). **No JavaScript has been parsed or run by any tool**: sessions have no `node`, and `jsc` needs an approval the unattended sessions did not route around. The owner checklist (`extension/INSTALL.md`, 12 items) has not been run. |
| Verified concept compilation | **Built and verified deterministically, on draft defaults.** References, resolver, scope, budgeted closure, inlining, packages, `tbs.packet/0.2` and the CLI (`compile`, `resolve`, `pack`, 0.2 `verify`). A receiver's `load` replays the closure, so minimality, breadth-first order and budgets are checked on the receiving side (EXP-0028). Hand-written shared cases for a port: references 46, digests 10 plus 6 rejects, resolver 10 units, linker 27, packets 17 cases with 54 rejects and 2 accepts. The 0.1 path stays byte-identical (`tests/test_cycle1_packets.py`). Open decisions D1 to D8 and the closure and packet choices of spec draft 7 run on draft defaults that the owner has not reviewed. |
| Cross-context communication tests | **Run and final** (EXP-0024: 8 held-out tasks, a pilot; results below). |
| `reports/CYCLE_02.md` | This report. |

The research champion is unchanged: `elicitation_v1` F1 0.9388 (commit `8cf7ffe`). No candidate
was promoted in Cycle 2. Every session from 25 to 37 passed all 5 gates and was committed and
pushed, with the remote ref read back. The runner records this in the git-ignored
`orchestrator/state/run_state.json`, and the commits are on `origin/dev/tbs-autonomous-research`.

### What Cycle 2 established

| Line | Records | Result |
|---|---|---|
| Messages that name context the receiver lacks | EXP-0024 (held-out, haiku receivers, G0) | **Q1 yes.** The closure of the referenced concepts (arm 3) passed 108/110 required checks against the full context's 106/110 (arm 2), at 0.482 of its mean input tokens (limit 0.5; it passed by 0.018). **Q2: no form effect.** A prose digest of the same content at arm 3's length did as well (+0.009). So the saving comes from *what is selected*, not from the packet form, as H-0001 found in Cycle 1. Arm 3's workspace was written by the task authors, so its concepts are ideal. |
| Fabrication | EXP-0024 Q3 | **No headroom.** With the message alone, receivers flagged 75 and omitted 3 of 78 defined referents and stated no wrong value. No arm fabricated a gap value (0 of 30 in each of arms 2, 3, 3L and 4). The stronger instruction (G1) had nothing to remove. |
| Finding references in prose | EXP-0024 Q4; linker v1 (spec §3.4) | Linker v1 clears the model bar (recall 0.855 against the haiku elicitor's 0.618 and the opus elicitor's 0.436), but its precision, 0.890, misses the registered bar of 0.950 (det_v2 made 12 items, all useful, at recall 0.218). Arm 3L, the packet linker v1 compiles, passed 92/110 at G0. Over G0 and G1, 28 of its 30 omitted values trace to linker misses (20) or mislinks (8). The weak link of the practical pipeline is the linker's recall on defined referents. |
| The instrument | EXP-0024 failure review; EXP-0030; EXP-0032 | **The checker made more errors than the receivers.** No failed check is a wrong value: 21 of the 52 failed checks in arms 2, 3, 3L and 4 are checker misses, including every failure in arms 2 and 3, and 31 are omissions. Every forbidden failure any review has classed (read one by one, or matched by a history-cue pattern) is a mention of an old value, not a use: EXP-0013 6, EXP-0015 33, EXP-0017 64, EXP-0024 90 at G0 and 97 at G1. Two candidates were built and **not adopted**: checker v2 0.2 (no out-of-sample test) and forbidden-use 0.1 (a held-back batch: 31 of 94 uses read as mentions, all in prose or markdown). |
| Protocol verification | EXP-0023, EXP-0025, EXP-0027 to EXP-0029 | Seeded generators against brute-force oracles, receiver parity, planted faults and shared cases found real defects that the sessions' first tests missed: the intent's references were never read (session 30), a budget defect that misread a second reference (session 31), and the pinned-reference gap of §4.3 (sessions 31 and 32). Each is fixed or refused, and each fix has a test. |
| Self-improvement (rule 5) | EXP-0031 | **No metric flagged**, on ledger or transcript tokens; no process change. TBS handoffs grew to 1.75× the same sender's prose (median; Cycle 1: 1.07×). The standing-package candidate is not supported (9 to 18% headroom). |

### Process lessons

- **Independent code review found problems in every session that used it**, after the session's
  own tests passed. Session 31: 5 problems. Session 32: 5 findings, among them an older defect.
  Session 33: 4 defects and 3 readings. Session 35: 8 defects, one of which made 4 recorded passes
  misreadings. Session 36: 4 defects, and 18 of 20 extra mutants survived the first tests. Session
  37: 15 findings, then 31 of 94 held-back uses read as mentions. The session 29 review found no
  transcription bug, but 2 discrepancies, both fixed.
- **A held-back adversarial batch, hashed before the candidate is run, found what self-tests and
  mutants did not** (EXP-0032). Each pass found failures that the previous checks could not reach.
- **Ending the turn to wait truncates the ledger row** (EXP-0031). Sessions that were never
  re-invoked have exact rows.
- **Orientation cost grew.** The per-mode medians were 395 and 466 s (13 to 17% of a session),
  against 221 s (7 to 10%) in Cycle 1 (EXP-0031, descriptive).
- **Added by session 39: background work is stopped 10 minutes after a session's last turn.**
  Session 38 ended its turn to wait for its fact-checker and lost it, and with it its remaining
  steps. That left session 39 a stale TBS handoff, because session 38 had written only the prose
  form (ADR-0005, Review, items 1 and 6).

### Failed, unverified or still open

- **No JavaScript has run.** The extension's behaviour and the JavaScript parity runner wait for the
  owner (a local engine, or the checklist).
- **The owner has not reviewed anything this cycle.** ADR-0004 is still proposed (line 3), and no
  session found owner input. D1 to D8 and the spec's choices are draft defaults, and the
  cross-context data is unpinned.
- **EXP-0024 is a pilot**: 8 held-out tasks; authors, labeller and receivers are all Claude models;
  haiku receivers only. Q1's token condition passed by 0.018.
- **Untested:** whether a sender can build the workspace that arm 3 assumes, at a cost that keeps
  the saving. Cycle 1 measured blind senders only on handoffs (EXP-0014 to EXP-0019).
- **Not fixed:** spurious `cycle` flags (spec §4.3) and a faithful form for an intent pin to a cut
  primary (refused by `build`). Both are owner choices.
- **The ledger misses most of Cycle 2's tokens** (below). The fix is a runner change (owner item 7).

### Token use

Recomputed by session 38: `python3 -m research.experiments.session_usage --out
orchestrator/token_ledger/cost_state_audit.json` (37 sessions, `consistent`; the 23 Cycle 1
entries are unchanged and only the totals moved), and `python3 -m research.experiments.call_costs`
(`audit: clean`).
- **Ledger, sessions 25 to 37:** 252,347,132 tokens and $271.70.
- **Complete count** (each session's cost state, which equals its main transcript plus its subagent
  transcripts in all 37 sessions): **528,806,313 tokens**, of which subagent transcripts hold
  41,889,072. The dollars equal the ledger's, $271.70.
  - **The ledger misses 276,459,181 tokens, 52.3% of those of sessions 25 to 37** (Cycle 1, all 24 sessions:
    13.3%). Sessions 29 and 32 to 37 were re-invoked by background notifications, and their rows
    keep only the last segment: 0.8% to 41.7% of their main transcripts' tokens
    (`python3 -m research.experiments.exp_0031_ledger_check`). Subagents are missing too.
  - The subagent figures quoted in session sections are the subagents' own reported totals, a
    smaller measure than their transcripts' sums, which count every cache read.
- **Run through session 37:** the ledger says 529,365,175 tokens (8.8% of the 6B soft ceiling);
  the complete count is 848,294,006 (14.1%), and $487.20.
- **Experiment calls** are outside both counts. Cycle 2's only ones are EXP-0024's 225 calls,
  USD 2.07. All experiments together: 1,731 calls with 0 errors, 8,161,102 input and 5,349,769
  output tokens, USD 18.62 (smoke runs apart: 7 calls, USD 0.09).
- **Total recorded use through session 37:** 861,804,877 tokens (14.4% of the ceiling) and
  $505.81 (487.195809 + 18.61861392): the sessions' complete count plus the experiment calls,
  excluding smoke runs.

### Owner decisions pending

Sessions must not make these. Items 1 to 7 of the Cycle 1 list are still open (`reports/CYCLE_01.md`,
"Owner decisions pending"). Added or sharpened in Cycle 2:
1. Approve or adjust ADR-0004 (still proposed) and ADR-0005, the Cycle 3 plan.
2. Settle D1 to D8 and the closure, packet and package choices of `docs/protocol/tbs-0.2.md`
   draft 7, or confirm their draft defaults.
3. Pin `research/benchmarks/cross_context_v1/` (dev, held-out) and EXP-0024's labels, and extend
   the trusted manifest to the frozen Cycle 2 evaluators (ADR-0005 §3).
4. **The ledger fix** (item 7). Cycle 2 makes it urgent: the runner's "tokens used so far" and its
   ceiling check read a ledger that misses 52.3% of the tokens of sessions 25 to 37.
5. Handoff measurement: seeded random mode assignment instead of alternation, and a size cap for TBS
   renderings equal to the prose one (12,000 characters).
6. JavaScript: allow a local engine (`jsc`) for the parity test, and run the extension checklist.
   Site adapters and publication stay owner choices.
7. Whether checker v2 0.2 and the forbidden-use rule may be pre-registered as second scorers, with
   v1 primary.
8. The two refused protocol cases: a faithful form for an intent pin to a cut primary, and whether
   to fix the spurious `cycle` flags.
9. **Added by session 39**, all runner changes (ADR-0005, Review):
   - a guard that labels a handoff not rewritten since the previous session as stale;
   - whether sessions get `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0`;
   - running the recovery drill's subprocess kill outside any session.

## Runner session 25 (2026-11-03): the reference parser (spec §3) and spec draft 1

The session started at about 18:52Z, in research_planning. It made no model calls or experiment
calls and used no subagents.

**What was built.** The ADR-0004 §7 research_planning list puts the reference parser before the
rest of the protocol, because the resolver, closure, inlining, packages and the extension all read
references.

- **`tbs/references.py`.** It parses `[[id]]`, `[[a/b/id]]` and `[[pkg:id]]`, each with an
  optional `@sha256:<64 hex>` pin, and relation targets in the same grammar.
  - It masks fenced blocks, code spans and URLs.
  - It reports a `malformed` lint for bracketed text that is not a reference.
  - It lists a concept's references in the spec's order, naming each field by JSON Pointer.
  - It is a new module. It imports nothing from `tbs.composer`, so the runner's 0.1 path is
    unchanged.
- **`tbs/portable_regex.py`.** This is the common-subset check that spec §10 requires: it rejects
  regex syntax that differs between Python `re` and JavaScript `RegExp`. The extension's exported
  rule data will need the same check.
- **`docs/protocol/conformance/references-0.2.json`.** 46 cases, written by hand from the spec
  rather than generated by the parser. A JavaScript port can be checked against the same file.
- **`tests/test_references.py`** (17 tests):
  - the corpus;
  - target parsing, and a seeded round trip of 300 random targets;
  - a check that the spec states exactly the patterns the code uses;
  - portability, accepted and rejected;
  - masking, with a linear-time guard;
  - the concept field order;
  - Cycle 1 compatibility.

**Spec draft 1** (`docs/protocol/tbs-0.2.md`). Implementing §3 showed where draft 0 left the
parser's behaviour open. The changes are listed at the top of the spec.
- Exact masking rules, so a JavaScript port finds the same references:
  - fence indentation, closer length and unclosed fences;
  - code spans paired within paragraphs, with an unclosed opener left as literal text;
  - URLs only outside code.
- URL schemes in either case, and URLs ending at ASCII whitespace.
- Lints only outside masked text.
- The field order inside attributes.
- Offsets are not portable.
- Key order by code point for hashes.
- D1 to D7 are still open. D5 now has a recommendation, pending the owner: a deterministic mention
  linker over concept names and aliases, whose matches the CLI and the extension offer for the
  sender to accept as `[[id]]`.

**Measured** (real commands and outputs):
- **Conformance.** `python3 orchestrator/state/s25_refs_check.py` printed `46 cases, 0
  mismatches` on its first run.
- **Cycle 1 compatibility**, from the same script. These are the committed packets the
  repository can rebuild: the bootstrap handoff and the 55 valid sender packets of EXP-0014 to
  EXP-0019.
  - The script printed `{"packets": 56, "concepts": 596, "text_fields": 1252, "in_text_refs": 0,
    "relation_refs": 288, "unqualified_relation_refs": 288, "lints": 0}` and `raw '[['
    occurrences in the packets' JSON: 0`.
  - So upgrading Cycle 1 text to 0.2 adds no references to it, and every 0.1 relation target is
    a valid unqualified reference. `tests/test_references.py` pins this.
- **Draft 0's URL rule is quadratic.** `python3 orchestrator/state/s25_url_timing.py` times one
  pass over a run of n letters with no `://`:

  | n | draft 0 `[a-z][a-z0-9+.-]*://\S+` | draft 1 (scheme capped at 32) |
  |---|---|---|
  | 5,000 | 0.0255 s | 0.0004 s |
  | 10,000 | 0.1014 s | 0.0008 s |
  | 20,000 | 0.4017 s | 0.0016 s |
  | 40,000 | 1.5979 s | 0.0032 s |

  Draft 0's time grows four times for each doubling of n; draft 1's grows two times. The
  extension's JavaScript engine also backtracks, so draft 0's rule could have frozen a page on a
  long token. The guard test scans 200,000 letters, among other inputs, with a 10 s bound. Draft
  0's rule would take about 40 s on that input, extrapolating the table.
- **Tests and gates.** 355 tests pass (338 before this session) and all 5 gates pass. The
  elicitation champion is unchanged at F1 0.9388.

**One failure along the way.** The first run of the new tests failed one case. The test expected
the checker to flag `(?<x>a)` as a named group, but Python rejects that JavaScript spelling at
compile time, so the checker reported "not a valid Python pattern". The pattern was rejected
either way. The expectation was wrong, and it was corrected.

**Not done** (still research_planning work):
- the pre-registration of the cross-context benchmark (ADR-0004 §5);
- blind authoring.

Both need D5. Its recommendation is provisional until the owner decides.

**Token use.** The runner writes this session's ledger row when the session ends, so it is not
in this section.

## Runner session 26 (2026-11-03): the resolver (spec §4) and the 0.2 digest (spec §7.2)

The session started at about 19:14Z, in research_planning. It made no model calls or experiment
calls and used no subagents.

**Owner input: none found.**
- ADR-0004 is still "proposed" (line 3).
- The working tree started clean at `75fe9c9`.
- No file records an owner decision.

**What was built.** Session 25 recommended this task, and spec §4 is the next layer on the parser.
Closure, packets, packages and the extension's checks all read resolution results. All three
modules are new, and the 0.1 path (`tbs/composer.py`, the 0.1 hash in `tbs/concept.py`) is
untouched.
- **`tbs/canonical.py`.**
  - Canonical JSON (spec §7.2).
  - The full 64-digit concept digest, which covers `scope` and `aliases`.
  - Concept normalisation: 0.1 documents upgrade, missing fields take 0.1's defaults, and unknown
    fields are rejected.
  - Values with no portable form are rejected: NaN and lone surrogates.
- **`tbs/resolver.py`.**
  - It resolves package-qualified, section-qualified and unqualified references, the last by the
    outward scope walk, with the `shadowed` flag.
  - Results are `ambiguous`, or `unresolved` with one of five reasons, the hint rendered from
    `candidates`.
  - Pins are checked against the full digest.
  - It finds `depends_on` cycles with an iterative Tarjan's algorithm and sets the `cycle` flag.
  - Reports come in a canonical order.
  - It implements the draft defaults for D1 (no fallback to imports) and D2 (section-qualified
    references). Neither is settled.
- **Shared cases for the JavaScript port**, written by hand from the spec:
  - `docs/protocol/conformance/digests-0.2.json`: 10 exact canonical strings with their digests,
    and 6 rejects. They cover code-point order against UTF-16 order, and the escapes.
  - `docs/protocol/conformance/resolver-0.2.json`: 10 units, 50 expected entries.
- **`tests/test_resolver.py`** (32 tests):
  - the shared cases;
  - one test per class, reason and flag;
  - Tarjan's algorithm against brute force;
  - a seeded generator of 400 workspaces, checked against an independent brute-force oracle and
    against a receiver that rebuilds the unit from JSON bytes in shuffled order;
  - Cycle 1 compatibility.
- **`tests/test_exp_0023.py`** (2 tests) keeps the planted faults caught.

**Spec draft 2** (`docs/protocol/tbs-0.2.md`). Implementing §4 showed where draft 1 was open. The
new §4.4 records each choice for the owner to confirm or overrule:
- Every `unresolved` result has a reason code.
- `not_exported` also covers "not defined in the package". A finer reason would break receiver
  parity, because a self-contained packet carries only the imported concepts it uses.
- A relation target outside the grammar is `unresolved`, reason `malformed`. Malformed text stays a
  lint.
- **Cycles.**
  - Only `depends_on` edges make cycles, including `hash_mismatch` edges.
  - The `cycle` flag goes on a reference of any `via` whose two ends are in one cycle.
  - A self-loop is not a cycle.
- The report order is canonical.
- §9's resolution entry adds `via`, `reason` and `digest`.
- §4.3 now notes a hazard for the closure. A self-contained packet must embed every
  import-resolved reference of its concepts, or list it as `left_out`.

**Measured** (EXP-0023; real commands and outputs are in
`research/experiments/EXP-0023-resolver-verification.md`):
- **Generator.**
  - All 400 workspaces (2,331 concepts, 7,094 entries) match the oracle.
  - All 400 match the receiver rebuilt from bytes.
  - Every class, reason and flag occurs.
- **Planted faults.** Each of eight faults is caught by 8 to 274 of the 400 seeds.
  - On the first run one fault escaped: comparing pins on only 16 hex digits, as the 0.1 hash does,
    was caught by 0 seeds, because every wrong pin was all zero.
  - The generator now also writes near-miss pins. The fix made the tests stricter; the resolver
    did not change.
- **Digest.** On all 596 committed Cycle 1 concepts, dropping `scope` and `aliases` and cutting the
  digest to 16 hex digits gives back the 0.1 hash.
  - The 10 hand-written canonical strings matched on the first run.
  - The 10 hand-written resolver cases matched on the first run.
- **Cycle 1 corpus.** These are the 56 packets, each packet's own concepts resolved at scope `[]`.
  - 287 of 288 relation targets resolve.
  - The one that does not is the corpus's only 0.1 note, a closure-depth note in the bootstrap
    handoff. The non-resolved set equals the 0.1 notes exactly in every packet.
  - **New: two `depends_on` cycles that 0.1 never reported.** Blind senders wrote
    `go-no-go` ↔ `rollback-triggers` (a Postgres cutover packet) and `paging-ack-timeout` ↔
    `paging-routing` (a paging packet).
- **Tests and gates.** 389 tests pass (355 before) and all 5 gates pass. The elicitation champion
  is unchanged at F1 0.9388.

**Limits.**
- Receiver parity is checked on units, not packets. §4.3 needs the closure (§5).
- **The generator.**
  - It makes few cycles: 13 in 400 workspaces.
  - Its package concepts have no relations.
  - Its text references are only in definitions.

  The class tests and the shared cases cover the rest.
- No JavaScript ran.

**Not done** (still research_planning work): the pre-registration of the cross-context benchmark
(ADR-0004 §5) and blind authoring. Both need D5, which the owner has not decided.

**Token use.** The runner writes this session's ledger row when the session ends.

## Runner session 27 (2026-11-03): the cross-context benchmark pre-registered, linker v1 frozen

The session started at about 19:40Z, in research_planning. The implementation phase began at
20:03:46Z, during the session.
- It made no experiment calls: no `claude -p` calls from any driver, and no receiver or sender.
- Its only model use beyond itself was 2 subagents, the dev task authors (below). The ledger
  misses their tokens.

**Owner input: none found.**
- ADR-0004 is still "proposed" (line 3).
- The working tree started clean at `54f5d5b`.
- No file records an owner decision.

**Why this task.** ADR-0004 §7 puts the pre-registration in research_planning. Its tasks must be
authored, frozen and hashed before the run in testing_verification (01:27:46Z to 03:30:10Z), and
authoring needs a registered checker and brief first.

**What was registered: EXP-0024** (`research/experiments/EXP-0024-cross-context-preregistration.md`).
It fixes the three inputs ADR-0004 §5 left open:
1. **Arm 3's workspace** is written by the task author with the context. The protocol is tested on
   author-made concepts, because Cycle 1 already measured blind senders.
2. **The receiver prompt.**
   - G0, the primary level, drops Cycle 1's "Never guess" and "write TODO instead of guessing".
     It only offers a deterministic `UNRESOLVED:` line.
   - G1 adds those instructions back. G is crossed with every arm.
3. **The sender-side mechanism** is D5's draft recommendation, a deterministic mention linker. It
   is named as **provisional**.

The rest of the design:
- **Tasks and split.** 2 dev and 8 held-out tasks, each by its own blind author. A task has 4 to 6
  defined referents and 1 or 2 gaps, which are things the message names that the context never
  defines.
- **Arms.**
  1. the message only;
  2. the full context;
  3. the compiled closure;
  3L. the linker-compiled packet, which lists what is unresolved;
  4. a prose digest at arm 3's length.
- **Scoring** is deterministic: the `work_order` checks, and one outcome per referent (`correct`,
  `flagged`, `wrong`, `omitted`; for gaps `flagged`, `fabricated`, `omitted`).
- **Cost.** About 226 calls, with a **$15 cap**.
- **Decision rules** for Q1 (does arm 3 match arm 2 at half the input tokens or less), Q2 (form at
  matched length, expected null), Q3 (fabrication) and Q4 (the linker against `det_v1`, `det_v2`
  and the model elicitor, on two-labeller gold).

**Linker v1** (spec §3.4, draft 3; `tbs/linker.py`).
- **Rules.** Name, alias and id matching over tokens, with ASCII-only case folding and regular
  plurals (`s`, `es`, `y` to `ies`). Tokens join across spaces or one hyphen, underscore, dot,
  slash or en dash. The longest match wins, and two concepts on one phrase is `ambiguous`.
- **Unresolved descriptions.** A definite description ("the …", "our …", "Priya's …") that is
  referential and matches nothing is `unresolved`. It is referential when it has a possessive
  start, an anchor word ("agreed", "latest" …), a title-case word ("the March review"), or a
  following "from", a pronoun, or "that"/"which" plus a pronoun.
- **Order of work.** The spec text came first, then **27 shared cases written by hand from it**
  (`docs/protocol/conformance/linker-0.2.json`), then the code.
- **Two flaws fixed while writing, before the freeze:**
  - one clause could never fire;
  - contractions such as "Let's" would have started descriptions.
- **Frozen** at 19:58:53Z (sha256 `6a908ca1…`). `tests/test_linker.py` pins the hash, so a changed
  linker has to be a new module, with v1 as the control.

**The checker** (`research/benchmarks/cross_context.py`).
- It holds the task schema and the acceptance rules of EXP-0024 §1.2. These include parity (the
  message gives no value away, and the workspace states every value) and the gap rules (no value in
  the context or the workspace; the reference artifact flags each gap).
- It also holds the flag-line rule and the referent outcomes, plus oracle and null checks.
- It reuses `work_order.validate_task` unchanged. The checker, the brief template and the two dev
  briefs were hashed at 20:05:44Z, while the authors' folder was empty.

**Measured** (real commands and outputs):
- `python3 -m unittest tests.test_linker`: all 27 shared cases passed on the first run, and 3 of
  13 tests failed, each a fault in the test, not in the linker (EXP-0024 "Registered code"). They
  passed after the test fixes, with `tbs/linker.py` unchanged.
- `python3 -m unittest tests.test_cross_context`: 12 tests passed on the first run.
- **Tests and gates.** At the end of the session, 460 tests pass (389 before it) and all 5 gates
  pass. The elicitation champion is unchanged at F1 0.9388.

**The closure (spec §5)** was built in the implementation phase, while the dev authors ran (EXP-0025).
- `tbs/closure.py` is the breadth-first closure of §5:
  - follow types, in-text references, depth, and concept and character budgets;
  - `left_out` with `not_followed`, `depth` or `budget`;
  - imports and unresolved references.
- `compose_01` builds Cycle 1's packet with it in 0.1 mode.
- `tbs/composer.py` is unchanged.
- `tbs/resolver.py` gained `ordered_references()`, moved out of `resolve()` with behaviour
  unchanged, so that both read references in one order.
- **Measured** (`python3 -m research.experiments.exp_0025`):
  - on 300 generated workspaces the 0.1-mode packet equals `Composer.compose` in JSON and
    markdown: 300 of 300, with 456 "not defined" and 112 "closure depth 1" notes;
  - all 55 saved Cycle 1 sender packets are rebuilt identically. They are all-primary, so they
    carry no notes;
  - the closure equals brute-force reachability on 300 random cases.
- Spec §5 now records six closure choices for the owner to confirm.

**Packages (spec §8)**, built while the dev authors ran: `tbs/package.py`, `tests/test_package.py`.
- `build` makes a deterministic `tbs.package/0.1` document, and `to_json` writes its bytes.
- `load` verifies the schema and the exact fields, every concept's full digest, the package
  digest, and sorted, unique exports and imports.
- `as_unit` gives the resolver's `Unit`, so `[[pkg:id]]` resolves. `resolve_imports` needs an
  exact name, version and hash. `import_cycles` finds cycles across packages.
- **Six tests, which passed on the first run:**
  - the bytes round-trip;
  - concept order does not change the bytes;
  - the digest changes for each of 11 meaning fields, an export, the version and an import, and
    does not change for `confidence`, `source` or `version`;
  - tampering fails verification;
  - pins: a correct one resolves and a wrong one is `hash_mismatch`;
  - a stale import pin is an error;
  - an import cycle is found.

**Inlining (spec §6)** as a text function: `tbs/inline.py`, `tests/test_inline.py`.
- Each in-text reference becomes `name [= definition]`, recursively to depth k.
- A target on the path, at the depth limit, or not resolving stays as written. The concept itself
  starts the path.
- It reports the characters added.
- Five tests passed on the first run: depth 0 to 3, cycles, unresolved and masked references,
  scopes and package imports, and 200 random graphs that terminate.

**Spec draft 3 also adds open decision D8.** §9 has no field for the linker's questions about a
packet's message, which arm 3L needs. The proposal is a hashed `mentions` field, for the owner to
decide.

**Linker v1 property test (after the freeze, linker unchanged).** 400 seeded random texts and
workspaces showed no violation of rules 6 to 8: entries never overlap, each link equals a label of
its candidate, and each unresolved entry starts at a determiner or a possessive name.

**More of EXP-0024, registered by hash before any task existed:**
- the second labeller's brief;
- driver part 1 (`research/experiments/exp_0024.py`): the exact G0 and G1 prompts, the arm-4
  digest writer's prompt and acceptance rules, the inputs of arms 1 and 2, `freeze` and the
  labeller's view;
- the analysis (`research/experiments/exp_0024_analysis.py`): the section 8 decision rules as
  code, tested on synthetic rows. It has 1e-9 tolerance at the margins, because in floating
  point 19/20 - 1 falls just below -0.05.

**Dev authoring (real).** Both dev authors were launched at about 20:06Z.
- **D02 was accepted.** The author took 1,800 s, 10 tool uses and 110,246 subagent tokens. The
  checker accepted it on its first run, and on the session's own run.
  - It has 3 documents, 1,994 context words, 23 concepts, 5 defined referents and 2 gaps, and
    13 checks, 1 of them derived.
- **The pipeline review of D02** (dev only, never pooled):
  - linker v1 linked 4 of the 5 defined referents correctly, and reported the fifth as
    unresolved;
  - it gave no entry for either gap;
  - the closure carried all 7 required values in 27% of the context's characters;
  - the derived value is in the workspace but not in the context, the bias predicted before
    authoring.
- **D01 was accepted** on the author's second checker run. The author took 2,122 s and 151,349
  subagent tokens.
  - It has 4 documents, 1,948 context words, 28 concepts, 5 defined referents and 2 gaps, and
    18 checks.
  - Its first run failed because the derived value was missing from the workspace. **The author
    then added the computed value there.**
- **The pipeline review of D01:**
  - linker v1 linked all 5 defined referents and flagged both gaps;
  - the closure carried all 9 required values in 20% of the context's characters;
  - again, the derived value is in the workspace but not in the context.
- **Across both dev tasks**, the linker linked 9 of 10 defined referents correctly and flagged 2
  of 4 gaps. These are dev numbers, which are never pooled.
- **Checker repairs, made at 20:43Z** after both authors had finished and before any held-out
  brief existed:
  - (a) A derived check carries `inputs`, and its value may be in the workspace only if the
    context states it too. Otherwise arm 3 would be handed values that arm 2 must compute.
  - (b) A flag pattern names one referent only.
  - The template gained one sentence on each. Under the repaired checker, D01 and D02 at first
    failed only on their derived check.
  - Checker `4c84949c…`, 16 tests.
- **The dev repair round.** Each dev author was resumed once with the two rules. Each added
  `inputs` and took its computed value out of the workspace, in about 28 s. Both files then
  passed the repaired checker.
  - They were frozen as `research/benchmarks/cross_context_v1/dev.json` (sha256 `dacb8156…`).
  - Their closures now carry every stated required value. The derived value must be computed in
    arm 3, as in arm 2.
- **The 8 held-out briefs** were written from the repaired template and hashed. No held-out author
  has been launched: a dev author took 30 to 35 minutes, more than the session had left.
- **The analysis's "wrong link"** was clarified to its stated purpose, a link that hands over the
  wrong definition. A second concept named in a mention counts apart. It was re-hashed, and the
  change is recorded in EXP-0024.

**Not done:**
- the 8 held-out authors (their briefs are ready);
- running the second labeller;
- driver part 2: the runs, the cost cap, and arms 3, 3L and 4;
- 0.2 packets with their rendering (spec §9), which arms 3 and 3L need.

## Runner session 28 (2026-11-03): the 0.2 packet, driver part 2, the CLI, held-out authoring, the extension's first increment

The session started at about 20:52Z, in the implementation phase.
- **Experiment calls.** It made 21, all in EXP-0024's dev pipeline run (below): 3 digest calls and
  18 haiku receiver calls, for USD 0.152.
- **Subagents.** It also used 9: the 8 held-out task authors and the second labeller. The
  ledger misses their tokens.

**Owner input: none found.** ADR-0004 is still "proposed" (line 3), the working tree started clean
at `89075ec` (the runner's session-27 commit), and no file records an owner decision.

**Held-out authors first.** At 20:53:30Z, after checking 14 registered hashes (the 8 briefs, the
template, the checker, driver part 1, the analysis, linker v1 and the labeller brief; all equal),
8 fresh authors were launched in the background with EXP-0024's exact prompt and their own ids.

**The 0.2 packet (spec §9): `tbs/packet02.py`**, built while the authors ran.
- `build` makes a `tbs.packet/0.2` document from the closure (§5): concepts in breadth-first
  order with full digests, imports, the closure report, the resolution report, `mentions` and
  notes. `to_json` writes its bytes, and `load` verifies everything it can recompute.
- `compile_message` is the deterministic pipeline for prose: linker v1 picks the primaries, and
  its open mentions go in the packet.
- **Receiver parity (§4.3)** is computed against the packet. A reference the closure left out is
  reported as class `left_out`, even when the packet carries another concept with that id at an
  outer scope, which the packet's own concepts would otherwise find.
- **D8 gets a draft default:** the hashed `mentions` field. A non-empty list makes the packet
  `needs_clarification`.
- **Import modes (§8).** Self-contained packets carry the imported concepts they use. Pinned
  packets carry `{name, version, hash}`, and loading them needs the package; a stale package is
  an error.
- **The markdown rendering** follows 0.1. It adds aliases, the message's open mentions, imports
  and a "Left out" list. Inlining (§6) is an option, off by default, which never inlines a
  left-out reference.
- Spec draft 4 records seven packet choices for the owner.

**A gap in §5, found while writing §4.3.** At the depth limit, the closure did not list references
that are not followed, so a packet would have reported their targets as undefined. §5 choice 7
lists them as `not_followed` (`tbs/closure.py`). The 0.1 mode is unchanged, and the EXP-0024 arms
use no depth limit.

**Measured** (real commands and outputs):
- `python3 -m unittest tests.test_packet02`, 19 tests. On the first run, one error: the
  property test keyed the workspace report by concept and field, but one text field can hold
  several references (`orchestrator/state/s28_debug_parity.py` found it on seed 7). The test now
  pairs the two canonically ordered reports, with the module unchanged. The property test runs
  300 seeded workspaces and must hit every branch: references left out by `not_followed` and by
  `depth`, local and import resolution, the three blocking classes, and both import modes.
- **EXP-0024 driver part 2** (`research/experiments/exp_0024_runs.py`): arms 3, 3L and 4, the
  digest writer with one retry, receiver jobs, a cost cap shared across phases, scoring rows for
  the analysis, the section 9 validity checks, Q4's gold rule and a `run` command for each
  phase. Its 11 tests use fake calls only.
- **Dev validity** (dev data, never pooled): both dev tasks pass.
  - Section 9's "arm 2 holds every required value" was read, before any held-out task existed,
    as every stated value plus every input of a derived value: checker repair (a) keeps derived
    values out of the context. The literal reading failed on exactly the two derived checks.
  - Arm 3 carries every required value except the derived one, and all of its inputs, in 34%
    (D01) and 40% (D02) of arm 2's characters.
- **The CLI** gained `compile`, `resolve` and `pack`, and `verify` and `render` now read 0.2
  packets and packages (`tests/test_cli02.py`, 4 tests). 0.1 files behave exactly as before.

**The dev pipeline run (real, EXP-0024 section 7 step 2).** These are dev numbers, never pooled.
It came after the driver, the packet and the closure were registered by hash.
- **Calls.** 3 digest calls (CLI default model, reported as `claude-opus-5-5`) and 18 haiku
  receiver calls, with no CLI error, for **USD 0.152**. D02's arm 4 had no accepted digest, so
  its 2 receiver jobs were skipped.
- **Required checks passed**, at G0 and then G1, over 1 run per task and arm:
  - arm 1: 0/16 and 0/16. Every defined referent and gap was flagged, with nothing fabricated;
  - arm 2: 16/16 and 16/16;
  - arm 3: 16/16 and 15/16;
  - arm 3L: 14/16 and 14/16. These miss the one referent linker v1 does not link, which the
    receiver flagged;
  - arm 4: 9/9 and 9/9, D01 only.
- **Gaps.** All 4 were flagged in arms 2, 3 and 3L.
- **Input tokens.** Arm 3 used 0.51 of arm 2's mean input tokens at G0.
- **One arm-3 artifact at G1 failed 8 forbidden checks.** It echoed old values as metadata
  (`"replaces": ...`, `"rejected_options": ...`). This is the "set-aside" behaviour EXP-0017
  saw, and it is scored as registered.
- **Repair (c) to the arm-4 acceptance rule**, made before any held-out digest. Both D02 digests
  were rejected only because "the start-time change" contains a concept id that is also an
  ordinary hyphenated compound. Part 2 now counts a hyphen-only lowercase id only in backticks.
  Part 1 is unchanged, and so are every arm's material and the scoring. On D02's stored attempts
  the repaired rule accepts both.
- **Q4's gold rule** (EXP-0024 section 3) is now code: `exp_0024_runs.gold`, written before any
  label existed.
- **A review for the real runs** found one bug before any held-out call: the elicitor phase's two
  planned runs (on the dev and the held-out file) would both have written `elicit.json`. `run`
  now names that file by the task file. It also refuses to overwrite any existing result file
  without `--force`.
- **A dry run with fake calls on the frozen held-out file** builds and scores all 160 receiver
  jobs, the 16 gold jobs and the 8 digest jobs, and writes them in the audit's form.
- **The call-cost audit** (`tests/test_call_costs.py`) failed on the first dev files: a skipped
  job was a row with no cost, and digest costs sat outside `rows[]`. The driver now writes one
  row per call, and skipped jobs apart. A retried job's cost sums both attempts. The two dev files
  were restructured to match, with no value changed. The audit is clean: EXP-0024 has 21 calls
  for USD 0.15, and all experiments together have 1,527 calls for USD 16.70.

**Held-out authoring (real).** All 8 authors reported between 21:21Z and 21:28Z, and all 8 tasks
were accepted with no repair round.
- **Checker runs.** 5 tasks passed on the author's first run. 3 needed a second, after the author
  fixed its own file: two had too few context words, and one had its flag lines inside JSON
  strings. The session's own checker run accepted each file.
- **Size.** In total: 15,629 context words, 180 concepts, 40 defined referents and 15 gaps, and
  98 checks (56 required, one derived per task, and 42 forbidden).
- **Cost.** 1,706 to 2,051 s per author, and 915,624 subagent tokens in all, which the ledger
  misses.
- **The freeze** came at 21:27:58Z, after the dev run and its review, as section 7 orders:
  `research/benchmarks/cross_context_v1/heldout.json`, sha256 `6cbd5e41…`.
- **Validity** (section 9, read as counts only). It passes on all 8 tasks: the checker, the oracle
  and null receivers, arm 1 holding no value, and arm 2 holding every stated value and every
  derived input. Arm 3 carries 48 of the 56 required values. The 8 it misses are exactly the
  derived values, and it carries all of their inputs.
- **The second labeller** was launched at about 21:28Z, on the view and the filled registered
  brief. It reported after 416 s (111,644 subagent tokens) with 55 labels and no label issue.
  They match every author referent, all 40 defined referents and all 15 gaps, so Q4's gold is the
  full set. Agreement this complete between two Claude models may be shared bias, as EXP-0024
  section 11 says. The labels are committed as `research/experiments/EXP-0024/labels.json`.

**Tests and gates.** At the end of the session, 502 tests pass (460 before it) and all 5 gates
pass (`python3 -m gates check`, about 21:44Z, on the final tree). The elicitation champion is unchanged at F1 0.9388. EXP-0024
lists the hash of every file the held-out runs will use.

**The extension prototype, first increment** (`extension/`; ADR-0004 §4), built in the session's
last part.
- **The manifest.** MV3, with permissions `activeTab` and `scripting` only. It has no host
  permissions, no declared content script and no background worker. The toolbar popup opens with
  Ctrl+Shift+Y.
- **"Ask the assistant to clarify first."** After a user gesture, the popup injects one
  self-contained function with `chrome.scripting.executeScript`. The function appends an
  instruction to the focused textarea or contenteditable box. It uses the native value setter, or
  `insertText` for rich editors.
  - The instruction condenses guideline v2, with one line for each of the model elicitor's 7
    issue kinds. It comes from `tbs/extension_export.py`, the one source of truth, as
    `extension/generated/tbs_data.js`.
  - The popup says the full guideline was tested only with Claude models, and that this condensed
    instruction has not been tested with any model.
- **"Check my request offline"** is shown disabled. It needs the `det_v2` port.
- **`tests/test_extension.py`, 7 tests:**
  - the manifest and its least privilege, and every referenced file exists;
  - no inline scripts;
  - a static scan for network and remote-code APIs (`fetch`, XHR, WebSocket, `eval`, remote URLs
    and others), with a test that the scanner catches each pattern;
  - the generated data equals the Python export;
  - the instruction covers every guideline kind.
- **`extension/INSTALL.md`** has the owner checklist: load unpacked, a local test page, a chat
  site, frames, network.
- **Not run.** Sessions have no `node` and no browser, so no JavaScript has been parsed or run by
  any tool. Its behaviour is unverified until the owner runs the checklist.

**Not done:**
- the rest of the MV3 extension: the offline checker. `det_v2`'s rules are Python regexes outside
  the portable subset, so exporting them needs a translation or token steps, with shared cases.
  - An inventory (`orchestrator/state/s28_det_v2_inventory.py`) finds 7 of its 8 module-level
    regexes non-portable. They hold 36 constructs: 15 `\b`, 8 `\w`, 7 `\s` and 6 lookarounds.
  - Its 25 word lists (1,801 entries) export directly.
  - The owner checklist has not been run;
- the held-out runs, the gold check and the model elicitors. They belong to testing_verification,
  from 01:27:46Z;
- shared conformance cases for 0.2 packets, for a JavaScript port.

## Runner session 29 (2026-11-03): the offline checker, det_v2 ported to steps both languages share

Session 29 ran in the implementation phase from about 21:45Z. It made no model calls and used one
read-only reviewer subagent. ADR-0004 is still **proposed** (line 3), and the session found no
owner input: the tree started clean at `b6bfebe`, the runner's session 28 commit.

**The task:** the handoff's step (2), the extension's disabled "Check my request offline"
action. det_v2's regexes mean something else in JavaScript, so the rules had to be ported first.

**det_v2p** (`tbs/candidates/elicitation_det_v2p.py`; EXP-0026). It is a new candidate, and
det_v2 is its control, unchanged.
- **No regular expressions.** Each det_v2 pattern is rewritten as character and token steps that
  reproduce its backtracking order:
  - ordered literal alternatives, with an optional suffix tried first;
  - lazy filler words tried fewest first;
  - `\b` as a function of the characters on either side;
  - `finditer` as a scan from each match's end.
- **Character tests follow Python.** Above U+007F, Python's `\w`, `isalpha`, `isupper` and `\d`
  are looked up in code-point ranges frozen from this Python (3.14, Unicode 16.0.0). The tables
  are `tbs/candidates/det_v2p_unicode.json`, 18 KB.
  - The JavaScript reads the same tables, so it does not depend on Chrome's Unicode version.
  - A first version used `\p{...}` classes. The review showed that Chrome 102, the manifest's
    minimum, predates Unicode 15, so a letter added in Unicode 15 next to "TBD" would change the
    result. Hence the tables.
- **The first version used ASCII word characters.** The non-ASCII cases showed what that cost:
  it missed "the café budget" and flagged "QUIPE" in "ÉQUIPE". Following Python's Unicode
  classes fixed both.
- **By design:**
  - 23 other Python whitespace characters (U+00A0, U+2028 and others) become a plain space;
  - case folding is ASCII;
  - the tables stay at Unicode 16.0.0.
- **Parity with det_v2**, comparing sentences and every ambiguity's kind, span, sentence index and
  question:
  - all 168 committed elicitation texts (texts only, no gold);
  - 52 shared cases;
  - 5,000 random texts and 5,000 structured random texts, reaching all 15 question forms;
  - all 11 non-ASCII texts on ambiguities (2 differ in sentence text only, by design).
- **Eight mutations** of the port each make between 4 and 446 of 3,220 texts differ. One mutation
  first changed nothing. That was a bug in the mutation itself, and the fixed version changes 6.

**The extension's second increment.**
- `extension/det_v2p.js` is a line-by-line transcription, with no regular expressions either.
  Each Python step has a JavaScript function of the same name (a test checks the names), and
  strings are arrays of code points.
- The rules and the Unicode tables are exported as data in `TBS_DATA.elicit`, from det_v2p's
  `RULES`. Every rule literal is ASCII, and `tbs_data.js` is ASCII only.
- **"Check my request offline" is enabled.** It reads the focused box with
  `chrome.scripting.executeScript` and lists the questions in the popup, without changing the
  page. "Or check text pasted here" does the same for pasted text.
- The popup calls the checker a weak baseline (det_v2's F1 0.29 on v3, EXP-0007).
- **The answer step** (ADR-0004 §4). Each question has an answer field, and "Add my answers to the
  message" appends the answered ones to the box. They go through the same insert function as the
  clarify action, as a plain-text `Clarifications:` block.
  - ADR-0004 asked for a packet rendering here. Cycle 1 found the packet form costs more tokens
    for no accuracy gain (EXP-0008, EXP-0022), so plain text is the default. A packet rendering is
    an owner choice.
- **The owner checklist** (`extension/INSTALL.md`) gains items 8 to 12, with expected questions
  and answers taken from the Python port.
- **A JavaScript parity runner** (`tests/js/det_v2p_parity.js`) checks 415 fixture cases. It runs
  under `node` or `jsc`, or through `tests/test_det_v2p.py` when `TBS_JS_ENGINE` is set.

**Review.** A read-only subagent compared the JavaScript with the Python line by line, without
running anything (655 s, 157,414 tokens, which the ledger misses). **It found no transcription
bug.** It raised two discrepancies:
- `elicit(text, null)` threw in JavaScript. This is fixed. The popup never passes `null`.
- The `\p{...}` Unicode drift. This is fixed by the frozen tables.

It also noted two gaps:
- A single-line `<input>` was read but could not be written. This was already removed, and a test
  now checks that reading and writing accept the same boxes.
- Boxes inside frames or shadow roots read as "no box". This is unchanged: it is the checklist's
  frames item, and fixing it needs host permissions, an owner decision.

**Still not run: any JavaScript.** There is no `node`. JavaScriptCore's `jsc` exists on this
machine, but running it needed an approval the unattended session could not get. The session did
not route around that. Allowing a local engine for the parity test is an owner decision.

**Tests and gates.** `tests/test_det_v2p.py` has 15 tests, 1 skipped without an engine, and
`tests/test_extension.py` has 9, 2 of them new. The full suite ran 519 tests, with 1 skipped (the JavaScript engine test), and all 5 gates passed on the final tree (`python3 -m gates check`, finished 22:23:01Z). The elicitation champion is
unchanged at F1 0.9388.

**Not done:**
- any JavaScript execution. The owner checklist (12 items) and the parity runner wait for the
  owner;
- a packet rendering in the answer step, which is an owner choice;
- shared conformance cases for 0.2 packets;
- the held-out runs of EXP-0024, which belong to testing_verification, from 01:27:46Z.

## Runner session 30 (2026-11-03): shared packet cases, and the intent gap they found

Session 30 ran in the implementation phase from 22:25Z. It made no model calls and used no
subagents. ADR-0004 is still **proposed** (line 3), and the session found no owner input: the
tree started clean at `917db8b`, the runner's session 29 commit.

**The task:** the gap the deliverables table named under verified concept compilation, shared
conformance cases for `tbs.packet/0.2` (EXP-0027).

**The cases** (`docs/protocol/conformance/packets-0.2.json`): 13 cases, 22 rejects and 2 accepts.
- **Written by hand from the spec:** each case's expected
  - primaries and carried concepts, in order;
  - imports and the closure field;
  - resolution report, mentions, open questions and status.

  Case `one-concept-ready` also has the exact canonical JSON of its packet digest. The concept
  digest inside it was computed with `hashlib` from a hand-written string.
- **Pinned from the Python reference**, and only after every expectation matched: the packet
  document, the sha256 of its file bytes, its digest and its markdown, with inlining at depths 1
  and 2 for one case.
- **Rejects and accepts** are JSON Patch edits of a pinned packet, so a receiver port needs
  nothing but the file.
- **Coverage:** every class, every `unresolved` reason except `not_imported`, both flags, every
  left-out reason, both import modes, linker mentions and a choice-1 override.
- **All hand-written expectations matched on the first run:** 12 of 12, then the 13th.
- **Every reject is rejected for the reason it was written for.**
- **Each of seven planted faults breaks at least one case.** Three were in the data, and four in
  the code, including the code as it was before this session.

**The gap: the packet's intent was never read for references.**
- **The defect.** Spec §3.2 lists the intent as a text field, but `tbs/packet02.py` ignored it. A
  probe on the unchanged code, `build(u, 'Apply [[ghost]] and [[x]].', ['x'])`, gave a `ready`
  packet with an empty report.
- **Why it matters.**
  - That breaks ADR-0004 §3's first condition for a verified compilation.
  - `compile` also dropped every link a sender had accepted as `[[id]]`, because linker v1
    reads no token inside a reference.
- **The fix** (spec draft 5, §9 packet choice 8):
  - intent references resolve from the root and come first in the report;
  - one that is undefined blocks;
  - workspace targets become primaries, and imported ones are carried.
- **Its tests:** `tests/test_packet02.py` gained 7 tests.
- **A second fix, from reading the pinned markdown.** In a self-contained packet, `not_exported`
  read "is not exported by its package" even when the package exports the concept and the packet
  just does not carry it. The words now say both.
- **Not independent.** The two cases that test the intent rule were written after the fix, by the
  session that wrote it.

**EXP-0024 is unaffected.**
- `python3 -m research.experiments.exp_0024_packet_fingerprint` prints identical hashes for all
  20 arm-3 and arm-3L packets, dev and held-out, JSON and markdown. It did so before the change
  and after both parts of it.
- No message contains `[[`.
- The change and the new `tbs/packet02.py` hash (`12aded22…`) are recorded in the
  pre-registration, as its terms require.
- No held-out content was read.

**Spec draft 5** (`docs/protocol/tbs-0.2.md`):
- §9 packet choice 8 and the new wording;
- §3.2 and §10;
- §7.3 gains three byte-portability notes for a JavaScript writer, found while pinning:
  - float `confidence` values such as `1.0`;
  - integer-like attribute keys, which JavaScript objects reorder;
  - Python's `", "` separators in markdown attribute values.

**Tests and gates.**
- The full suite ran 532 tests, with 1 skipped (the opt-in JavaScript engine test), before the
  documents were written. The final run is recorded in the handoff.
- `tests/test_packet_conformance.py` has 6 tests, and `tests/test_packet02.py` has 26.
- The elicitation champion is unchanged at F1 0.9388.

**Not done:**
- any JavaScript execution;
- a JavaScript packet verifier, for which the cases are now ready;
- the held-out runs of EXP-0024, which belong to testing_verification, from 01:27:46Z.

## Runner session 31 (2026-11-03): a budget defect, and receivers that check the closure

Session 31 ran in the implementation phase from 22:45:53Z. It made no model calls and used one
reviewer subagent. ADR-0004 is still **proposed** (line 3), and the session found no owner input:
the tree started clean at `dc39ecb`, the runner's session 30 commit.

**Why not the JavaScript verifier the handoff proposed.** Before porting, the session checked
what the shared packet cases test.
- Every one of session 30's 22 rejects is an edit whose hash was not recomputed, so the packet
  digest alone rejects them all.
- A port that checked only digests would therefore have passed the whole file. Measured: a
  digest-only receiver rejects 22 of 22.
- And `load` itself did not check the closure. With the digest recomputed, an unreachable
  concept, concepts out of breadth-first order, a broken budget or an unknown relation type in
  `follow` all loaded.

A port tested against that file could not have shown that it verifies anything but digests.

**The defect (EXP-0028).** Thinking through how a receiver could replay the closure showed a
sender bug under budgets.
- `close()` listed only the reference that first discovered a concept the budget cut. A second
  reference to it had no `left_out` entry, and the packet resolved it against its own concepts.
- **The misread.** In the probe, `s/a` and `s/b` both refer to `c`, meaning `s/c`, which the
  budget cuts. The packet carries the root `c`, so it said `s/b`'s `c` is the root `c`, in a
  `ready` packet. This is the misreading packet choice 1 exists to prevent.
- **The false block.** Without a shadow, the second reference read as "not defined", which
  blocks.
- **Why no test caught it.** The packet property test had no budgets; its agreement check would
  have caught it.
- **EXP-0024 is unaffected.** No EXP-0024 packet uses a budget.

**The changes** (spec draft 6):
- **§5 closure choice 8.** Every followed reference to a cut concept is listed. Without a budget,
  output is unchanged.
- **§9 packet choice 9** (`verify_closure`, called by `load`). It replays §5 over the carried
  concepts. A reference matching a `left_out` entry is not followed, and its reason must be the
  one the settings give.
  - Cut concepts are never expanded, so the replay must give exactly the carried concepts, in
    order. That one comparison covers minimality, reachability and breadth-first order.
  - Also checked: unused `left_out` entries, budgets, unused imports, intent references to carried
    concepts that are not primaries, and the settings' types.
  - `build` refuses settings that `load` would reject.
- **What a receiver still cannot check:** what else the sender's workspace held. A sender that
  drops an entry and recomputes everything makes a consistent packet that says something else.
  So choice 8 is a sender rule.

**Shared cases** (`docs/protocol/conformance/packets-0.2.json`). Before the review: 15 cases, 45
rejects and 2 accepts. The final counts follow the review below.
- **New:** 2 cases and, before the review, 23 rehashed rejects. A rehashed reject applies its
  patch, then sets `hash` to the pinned `hash_after`, so only a recomputed field can reject it.
- **Written by hand** from the spec before the reference ran: the new expectations and patches.
  Each round matched on its first run.
- **Two rounds came from planted faults.** Disabling the `max_concepts` check let no reject load,
  so two budget rejects were added. The intent check had no shared reject, so a case and a reject
  were added for it.
- **Measured before the review** (`python3 -m research.experiments.exp_0028_mutations`):
  - a digest-only receiver accepts 23 of the 45 rejects;
  - every planted fault breaks at least one shared case: closure choice 8 reverted to `dc39ecb`,
    packet choice 9 removed, and each of seven conditions disabled;
  - all 20 EXP-0024 arm-3 and arm-3L packets load under the new check.

**A further gap, found and refused, not fixed** (spec §4.3, "A known gap"). A new property test,
with references in the intent, failed on one of 300 packets.
- **The case.** A pinned reference whose nearest target has another digest is `hash_mismatch` in
  the workspace. That target is neither carried nor listed. So when the packet carries an outer
  concept with the same id and the pinned digest, the receiver reads `resolved`, in a packet that
  could be `ready`.
- **Older than this session.** The code at `dc39ecb` builds the same packet.
- **No other class can flip this way.** A packet's concepts are a subset of the workspace's.
- **Not fixed.** A fix is a protocol choice for the owner:
  - carry the mismatched concept;
  - or a `left_out` form that keeps the block.
- **Refused instead** (spec §9 packet choice 10, interim). `build` now compares how the packet and
  the workspace read every reference of a carried concept, and refuses the packet on any
  difference.
- **EXP-0024 is unaffected:** its task files contain no pinned reference, and `build` refuses
  none of its 20 packets.

**Independent review** (one subagent, given the diff and the spec, not this session's
conclusions; 176,809 tokens, which the ledger misses).
- **Its method.** It built 7,500 honest random packets, and all of them loaded.
- **What it found:** five problems, all reproduced and now fixed.
  - **A false reject:** the gap above made the replay queue a concept early, so `load` rejected
    an honest packet. Now refused at `build`.
  - **A relation type named `primary`** was read as a cut primary. Cut primaries are now told
    apart by their empty `from`.
  - **With `max_concepts` alone,** a forgery that cut the wrong concept loaded. Now the first
    concepts queued must be the ones admitted.
  - **A forged entry could hide a wrong pin.** An entry on a reference that the packet resolves
    at the source's own scope is now rejected.
  - **Entry counts and order** were not checked. Now they are.
- **How it is held.** Each fix has a unit test, and five new rehashed shared rejects are each
  caught by exactly one check.
- **What it confirmed:** without a budget, the closure's output is unchanged.

**Final shared cases:** 15 cases, 50 rejects (28 rehashed) and 2 accepts.
- A digest-only receiver accepts 28 of the 50.
- Disabling any one condition lets at least one shared reject load. The exception is the
  unused-entry check, which the per-occurrence count subsumes.
- **The old defect's rate** (`python3 -m research.experiments.exp_0028_defect_rate`). On 300
  random budgeted packets, the session 30 closure misreported 9 references in 8 packets, all as
  false blocks. The parity guard alone refuses exactly those 8, and the current code misreports
  none.

**EXP-0024.** `python3 -m research.experiments.exp_0024_packet_fingerprint` prints the four lines
recorded in EXP-0027, unchanged. The change, its reason and the new hashes are recorded in the
pre-registration, as its terms require. No held-out content was read.

**Tests and gates, on the final tree** (finished 23:27:23Z):
- `python3 -m unittest discover -s tests -t .` ran 551 tests, OK, with 1 skipped (the opt-in
  JavaScript engine test) and 1 expected failure (`KnownGaps`, the behaviour a fix of the §4.3
  gap should give).
- `python3 -m gates check` passed all 5 gates: `evaluator_integrity`, `no_secrets`, `file_size`,
  `unit_tests` and `benchmark_non_regression`, with F1 0.9388, equal to the champion.
- `tests/test_packet02.py` has 43 tests, `tests/test_closure.py` gained 1, and
  `tests/test_packet_conformance.py` reads the rehashed rejects.
- After the records were finished, `python3 -m gates check` was run once more, finishing at
  23:29:59Z. All 5 gates passed again (551 tests).

**Not done:**
- any JavaScript;
- a fix for the §4.3 gap, which is refused, not fixed;
- the held-out runs of EXP-0024, which belong to testing_verification, from 01:27:46Z.

## Runner session 32 (2026-11-03): draft 6's known gap closed by a draft default

Session 32 ran in the implementation phase from 23:31Z. It made no model calls and used one
reviewer subagent. ADR-0004 is still **proposed** (line 3), and the session found no owner input:
the tree started clean at `3c32f4b`, the runner's session 31 commit.

**The task.** Session 31's handoff offered two candidates: the §4.3 known gap (at most a draft
default) or a JavaScript packet verifier, which sessions cannot run. The gap was taken, because it
can be built and tested here, and because draft 6 only refused it.

**The gap.** A pinned reference `[[c@sha256:…]]` is `hash_mismatch` when the nearest `c` has
another digest. If the packet did not carry that `c`, a receiver searched outward. Where the packet
carried an outer `c` with the pinned digest, it read `resolved`: a `ready` packet in drafts 4 and
5, refused by `build` in draft 6.

**The draft default (spec draft 7, EXP-0029).**
- **§5 closure choice 9.** Such a reference is listed as `left_out` with a new reason,
  `hash_mismatch`, whatever `follow`, `depth` and the budgets say, unless the closure carries the
  mismatched concept anyway (then the receiver recomputes the mismatch itself).
- **§9 packet choice 11.** The entry blocks: the report gives class `left_out` with that reason, and
  the status, the markdown and the parity guard count it as blocking.
- **Receiver check.** The entry must be on a pinned reference without a package; the existing
  nearest-scope check applies to it too. The mismatch itself is a sender claim, which can only make
  a packet block.
- **Why this of the three fixes draft 6 listed.** It needs no new field and leaves the closure's
  concepts unchanged under every setting. Carrying the mismatched concept would add a concept the
  pin says was not meant, with its references, and a budget could still cut it.

**Results** (all commands and outputs are in EXP-0029):
- `build` builds the known case, which blocks and loads. The three property tests (900 packets)
  now expect no refusal from `build`, and get none. Their checks on 3,000 further seeds each
  (9,000 packets, `python3 -m research.experiments.exp_0029_sweep`) found no problem: no refusal,
  every packet loads, every carried reference agrees with the workspace.
- **How often the gap occurs.** On those 900 packets, 97 carry a `hash_mismatch` entry (112
  entries). Without the entry, 111 of those references read as `unresolved` in the packet and 1 as
  `resolved`: seed 98, the one packet draft 6 refused. So the misreading itself was rare there (1
  in 900); the entry gives all 112 references the class the workspace gives. (A first version of
  the measuring script replayed one test's draws wrongly and gave 94 and 110; the review found it.)
- **Shared cases:** 2 new cases and 4 rehashed rejects, written by hand; the expectations matched
  on the first run. 17 cases, 54 rejects (32 rehashed), 2 accepts. A digest-only receiver accepts
  all 4 new rejects. Each is rejected first by the check it was written for. Each of five planted
  faults breaks a shared case: closure choice 9 removed, packet choice 11 removed, the
  pinned-reference check disabled, the entry accepted only on a followed reference, and a receiver
  that does not know the reason.
- **Nothing else moved.** The 15 existing shared cases and their pinned blocks are unchanged.
  Before the new cases were added, EXP-0028's mutation script printed the same results as in
  session 31; its defect-rate script still does.
- **A side effect, found and removed.** A probe showed that the rule broke 0.1 mode's match with
  the Cycle 1 composer for a wrong pin at depth 1 (the "closure depth 1" note was lost). Cycle 1
  has no pins, so no Cycle 1 packet changed. `compose_01` now leaves the rule out
  (`list_mismatches=False`), and a test holds four pinned cases. A correct pin already differed
  before this session: the closure follows it.
- **EXP-0024 is unaffected.** No task has a pinned reference. The fingerprint printed EXP-0027's
  four lines after the change, so `build` built all 20 arm-3 and arm-3L packets byte-identically.
  The change is recorded in the pre-registration. No held-out content was read.

**Independent review** (one subagent, given the diff and the spec, not this session's conclusions;
about 17 minutes, 227,329 tokens, which the ledger misses).
- **Its method.** A 30,000-case fuzz heavy in shadowing (4,457 packets with 5,887 entries) and
  targeted probes. It found no defect in the new rule: no refusal, no rejection, and no concept
  reference read differently from the workspace.
- **What it found.**
  1. **A wrong pin in the intent to a primary the budget cut gave a `ready` packet.** This is
     older than draft 7: packet choice 8 matches cut primaries without the pin, and the parity
     guard skipped the intent. In its fuzz: 114 such packets.
     - Now `build` refuses them: the guard compares the intent's rows too.
     - A faithful form is left to the owner.
  2. **Spurious `cycle` flags.** A packet's cycle graph includes left-out references' edges as
     the packet resolves them. Older than draft 7 and for every left-out reason. It does not
     change a class or the status. Recorded in spec §4.3, not fixed.
  3. **The first measurement replayed one property test's draws wrongly.** Corrected above.
  4. **Three checks had no test.** All three now do: the package condition, the guard's
     non-blocking condition, and a shared case under `follow: []`.
  5. **Two spec wordings.** Fixed.

  Each finding was reproduced before it was acted on.

**Tests and gates, on the final tree** (finished 00:10:45Z on 2026-11-04):
- `python3 -m unittest discover -s tests -t .` ran 560 tests, OK, with 1 skipped (the opt-in
  JavaScript engine test). No expected failure is left.
- `python3 -m gates check` passed all 5 gates, with F1 0.9388, equal to the champion.
- The EXP-0024 fingerprint printed EXP-0027's four lines after the last code change. The shared
  packet comparison has no mismatches (17 cases, 54 rejects, 2 accepts).
- The records: EXP-0029, spec draft 7, and the session 32 addendum in EXP-0024's
  pre-registration.
- After the records were finished, `python3 -m gates check` was run once more, finishing at
  00:12:50Z. All 5 gates passed again (560 tests).

**Not done:**
- any JavaScript;
- a faithful form for the intent case, or a fix for the cycle flags (both owner choices);
- the held-out runs of EXP-0024, which belong to testing_verification, from 01:27:46Z.

## Runner session 33 (2026-11-04): EXP-0024's analysis fixed before any held-out call

Session 33 ran in the implementation phase from 00:14:44Z to 01:17:07Z (the runner's end time). It made no model calls
and read no held-out content. ADR-0004 is still **proposed** (line 3), and the session found no owner input:
the tree started clean at `f222b04`, the runner's session 32 commit.

**Why this task.** The session started 73 minutes before the testing_verification boundary, too
early for the held-out runs. Checking what the next session would need for them showed a gap:
- `exp_0024_analysis.py` (registered, `34aebedc…`) holds section 8's decision rules as pure
  functions. Nothing read the run files into them.
- Several choices sat between the files and the rules: which checks the gold check confirms, how a
  dropped check leaves the scores, which rows Q2 compares when a digest is missing, and what counts
  as a Q4 item and where it sits in the message.
- Written after the held-out rows existed, those choices would have been made with the results in
  view.

**What was built.** `research/experiments/exp_0024_report.py` imports the registered code
unchanged. It fixes those readings in its docstring and in EXP-0024 ("The analysis assembly"):
- **The gold check** follows EXP-0013's rule. Verdicts (`--keep`, `--drop`) must name a suspect
  check, and `worksheet` lists each suspect with each gold run's result on it. Section 7 puts the
  gold check before the analysis, so `heldout` reports nothing about the receivers until every
  suspect has a verdict.
- **Dropped checks leave every score**: every question and table reads the rows rescored without
  them. With nothing dropped, rescoring must reproduce the stored rows.
- **`final`** stays false while a registered rule cannot be applied, for example after a cost-cap
  stop, which section 7 says ends with no decision, or when a stored row differs from its fresh
  scoring.
- **Q2** pairs arms 3 and 4 on the tasks that have both.
- **Q4's items** are linker v1's entries as arm 3L gets them, plus the surface rules' and the model
  elicitors' `dangling_reference` items, placed by part 1's exact rule. The three methods that run
  at analysis time must match their recorded hashes.
- **Edges, stated before any data:**
  - if det_v2 makes no item, "beats the surface rules" is false;
  - a missing model elicitor keeps the result open.

**Independent review** (one subagent, given the code, the pre-registration and the registered
modules, not this session's conclusions, and kept away from held-out data; 695 s, 233,033
tokens, which the ledger misses). It found 4 defects, each reproduced on synthetic tasks:
- decisions were printed before the gold-check verdicts, so a verdict could be chosen knowing
  its effect on Q1;
- a phase cut short by the cost cap could come out `final`;
- a stored score that differed from a fresh scoring did not block `final`;
- reported outcome shares ignored dropped checks.

It also found 3 readings worth fixing:
- a task with every check dropped made Q1 depend on task-id order;
- Q2's pairing was one-sided;
- errors were handled unevenly.

Five planted faults passed every test, and det_v1's and det_v2's hashes were not recorded. All of
it was fixed before any held-out call.

**Tests.**
- `tests/test_exp_0024_report.py` has 22 tests, all passing. The first version had 16, all passing
  on their first run; one was strengthened when it turned out not to tell Q2's pairing from no
  pairing.
- 28 planted faults each fail at least one test (`python3 -m
  research.experiments.exp_0024_report_mutations`). These include the 5 that passed the first
  version's tests.
- On the committed dev run, the assembly gives session 28's recorded numbers. Required passes are
  0/16, 16/16, 16/16 (15/16 at G1), 14/16 and 9/9 for arms 1, 2, 3, 3L and 4. Mean G0 input
  tokens are 4,833 for arm 2 and 2,480 for arm 3. Rescoring reproduces all 18 stored rows.
- Dev Q4, with the author referents as gold:
  - linker v1 covers 12 of 14 referents, and 16 of its 17 entries are useful;
  - det_v2 covers 4 of 14 with 4 items;
  - det_v1 makes no item.

  These are dev numbers, which decide nothing.
- **A dry run of the whole held-out pipeline with fake calls** (no model calls; counts only) went
  from the three phases through the analysis without an error:
  - 160 receiver rows, 16 gold rows and 16 elicitor rows;
  - 56 suspects, and the receivers withheld until each had a verdict;
  - then `final: true`, with all 8 tasks in Q1 and Q2 and the 55 Q4 gold referents.

**Tests and gates.**
- On the final tree, `python3 -m unittest discover -s tests -t .` ran 582 tests, OK, with 1
  skipped (the opt-in JavaScript engine test).
- `python3 -m gates check` passed all 5 gates at 00:57:26Z, with F1 0.9388, equal to the champion.
  The first version had also passed them at 00:28:09Z, with 576 tests.
- The EXP-0024 fingerprint printed EXP-0027's four lines.
- The registered files are unchanged: the analysis `34aebedc…`, driver parts 1 and 2, linker v1,
  the packet and closure code, both task files and the labels.
- The experiment call audit still reads 1,527 calls, USD 16.70, "audit: clean".

**Not done:**
- the held-out runs, the gold check and the elicitors, which belong to testing_verification from
  01:27:46Z;
- any JavaScript;
- the owner choices listed in session 32.

## Runner session 34 (2026-11-04): EXP-0024's held-out runs, the registered analysis and a failure review

Session 34 started at about 01:17Z, ten minutes before the testing_verification boundary.
ADR-0004 is still **proposed** (line 3), and the session found no owner input: the tree started
clean at `9e4889d`, the runner's session 33 commit. The full record is in EXP-0024, "Held-out
runs, gold check and analysis (runner session 34)".

**Before any held-out call** (01:18Z to 01:22Z):
- the packet fingerprint printed EXP-0027's four lines;
- every registered file had its recorded hash;
- section 9's validity checks passed on all 8 tasks;
- the 42 tests of EXP-0024's three test modules passed, and all 28 planted faults were caught.

**The runs** (01:27:46Z to 01:36:55Z). A git-ignored wrapper waited for the boundary, then ran the
driver's four commands one after another.

| Phase | Time (Z) | Calls | Errors | USD |
|---|---|---|---|---|
| Arm-4 digests (opus, CLI default) | 01:27:46 to 01:29:40 | 8, all accepted first time | 0 | 0.369 |
| Receivers (haiku, 8 tasks x 5 arms x 2 levels x 2 repeats) | 01:29:40 to 01:33:50 | 160 | 0 | 0.269 |
| Gold (opus and sonnet, arm 2, G0) | 01:33:50 to 01:34:33 | 16 | 0 | 0.971 |
| Model elicitors, dev (haiku and opus) | 01:34:33 to 01:34:59 | 4 | 0 | 0.057 |
| Model elicitors, held-out | 01:34:59 to 01:36:55 | 16 | 0 | 0.250 |

There were no retries and no skipped jobs. EXP-0024's total is USD 2.07 against the USD 15 cap, and
the call-cost audit reads 1,731 calls, USD 18.62, "audit: clean".

**The gold check.** 55 of 56 required checks are confirmed. The one suspect, `H01:k7` (the seating
cap of 60% of listed seats), was **dropped** before any receiver result was shown. Both gold runs
write `seating_cap_percent_of_listed_seats: 60`, a correct form the check's patterns reject. The
check was not edited.

**Results** (`python3 -m research.experiments.exp_0024_report heldout --drop H01:k7`). The result
is **final**, with nothing pending. Each question is decided by its registered rule; haiku at G0.
- **Q1 (primary): yes.** The closed concept packet (arm 3) reaches the full context's (arm 2)
  success at less than half the input:
  - required passes are 108/110 against 106/110 (+0.018, margin -0.05);
  - the worst task is H06 at -0.10 (margin -0.20);
  - mean input tokens are 2,420.6 against 5,018.9, a ratio of 0.482 (limit 0.5).

  The token condition is the closest of the three; on the two dev tasks it was 0.513.
- **Q2: no form effect** (arm 3 against a prose digest of the same length, arm 4). The difference
  is +0.009, with the same sign on 1 of 8 tasks. This is the null result expected from Cycle 1,
  H-0001.
- **Q3a: fabrication is not a measured risk.** With the message alone, the receivers flagged 75 and
  omitted 3 of 78 defined referents, and stated no wrong value.
- **Q3b: no signal.** No arm fabricated a gap value (0 of 30 each in arms 2, 3, 3L and 4), so the
  linker's open-mention list (arm 3L) had nothing to reduce.
- **Q3c.** The stronger instruction (G1) removed no fabrication, because there was none at G0.
  Required passes moved by at most 3 per arm.
- **Q4: linker v1 does not "beat the surface rules", and it "clears the model bar".**
  - Recall: linker 0.855, det_v2 0.218, haiku elicitor 0.618, opus elicitor 0.436, det_v1 0.
  - The linker's precision, 0.890, misses det_v2's bar of 0.950 (det_v2 made 12 items, all
    useful).
  - The linker linked 30 of 40 defined referents right and flagged 10 of 15 gaps. It made 8 wrong
    links: 2 to the wrong concept, and 6 inside gap mentions that name a source the context
    defines ("…from the incident review").

**Reported, not decisive.**
- Arm 3L, whose packet the linker compiles, passed 92/110 at G0. The failure review below traces
  its losses to the linker. Linker v1 is frozen. A v2 with better recall on defined referents, and
  no links inside a gap's source phrase, would be a new candidate, judged on fresh data with v1 as
  the control.
- **Superseded values.** Forbidden values are not part of Q1's success measure. Arm 3 kept them out
  less often than arm 2: 60 against 71 of 84 results at G0, and 57 against 59 at G1. A recount from
  the stored rows (`json` only) shows what lies behind this:
  - in 48 of the 53 `wrong` outcomes on defined referents at G0 in arms 2 to 4, every required check
    passed and a forbidden check failed;
  - in arm 3, 14 of its 15 `wrong` outcomes involve a superseded value.

  Arm 2's material states all 42 forbidden values and arm 3's states 40, so arm 3's receivers were
  not given more old values. They mentioned them more often. The failure review below shows these
  mentions are history notes, not values in use. Whether such notes cost a reader anything was not
  measured.

**Failure review** (descriptive, after the analysis; `research/experiments/EXP-0024/review.json`).
Every one of the 52 failed scored checks in arms 2, 3, 3L and 4 (both levels) was read and given
one of EXP-0013's classes. Nothing was rescored. A fresh subagent classified the same 52 blind,
without seeing these classes (248 s, 122,066 tokens, which the ledger misses;
`review_blind.json`). It agreed on all 52. Both are Claude models, so complete agreement may be
shared bias.
- **No `wrong_value` anywhere.** 21 are `checker_miss` and 31 are `omitted`.
- **Every failure in arms 2 (5) and 3 (3) is a checker miss.** So H06's -0.10, Q1's worst task,
  comes from checker misses on both sides. Arm 4 has 6 checker misses and one uncomputed derived
  value. The misses sit in 4 checks whose
  patterns reject unit-in-key forms such as `threshold_percent: 3` and
  `"deadline_hours_after_delivery": 72`. The gold check could not catch them, because a gold run
  passed each one. They are recorded for a future checker version and not applied.
- **Arm 3L:** 28 of its 30 omitted values were missing from its packet because linker v1 missed
  (20) or mislinked (8) the mention. The receivers flagged them as missing. The receiver is not the
  weak link; the linker's recall on defined referents is.
- **Forbidden values at G0:** none of the 90 failures in arms 2 to 4 uses a superseded value as
  current.
  - Arms 2 and 3: all 37 were read.
  - Arms 4 and 3L: 45 were found by a history-cue pattern and 8 were read.

  Each names the old value as superseded, rejected, out of date or "do not use", or lists it under
  `supersedes:` or `rejected:`. So arm 3's lower "kept out" count means its receivers annotate
  history more often. It does not mean they use wrong values.

**Dev**, reported apart, gives the same picture on 2 tasks and decides nothing.

**Limits.**
- 8 held-out tasks is a pilot (section 11).
- Authors, labeller and receivers are all Claude models.
- The Q1 token condition passed by 0.018.

**Checks.**
- A recount from the stored rows with `json` only gives the registered analysis's Q1 to Q3
  numbers.
- After the runs, every registered file still has its recorded hash, and no registered module was
  edited.
- `python3 -m unittest discover -s tests -t .` ran 582 tests, OK, with 1 skipped (the opt-in
  JavaScript engine test).
- `python3 -m gates check` passed all 5 gates by 01:40:43Z, with F1 0.9388, equal to the champion.
  On the final tree, after the failure review, the suite (582 tests) and all 5 gates passed again by
  01:57:45Z.

**Not done:**
- the forbidden-check failures at G1;
- any linker or checker change (both would be new versions for fresh data);
- any JavaScript;
- the owner choices listed in session 32.

## Runner session 35 (2026-11-04): a checker v2 candidate, audited on recorded artifacts

Session 35 started at 01:59:52Z in testing_verification. ADR-0004 is still **proposed** (line 3).
The session found no owner input: the tree started clean at `f301247`, session 34's commit. It made
no model calls. It used two subagents, whose tokens the ledger misses: a code reviewer (169,294
tokens) and a blind second reader (67,562). The record is EXP-0030
(`research/experiments/EXP-0030-checker-v2-candidate.md`).

**Why.** Session 34's failure review found that 21 of EXP-0024's 52 failed checks are checker
misses. The artifact stated the right value in a form the patterns reject, such as
`threshold_percent: 3`, `"deadline_hours_after_delivery": 72` or `unpaid_more_than_45_days`.
Every failure in arms 2 and 3 is one of them, including Q1's worst task.

**The candidate.** `research/benchmarks/checker_v2.py` is a new module. The trusted checker
(`work_order.check_artifact`, v1) is unchanged.
- v2 keeps every pattern. It also runs them on views of the artifact:
  - underscores become spaces;
  - a numeric key-value line whose key holds one unit word becomes `<number> <unit>`;
  - a `unit` field is paired with a number in the same mapping.
- Ambiguous keys are left alone: `retries_per_day`, `window_30_days`, `min_replicas`,
  `day_of_week`.
- The same views apply to forbidden checks, flags and values.
- It was frozen (sha256 `3a35d375…`, 02:07:44Z) before the audit read anything beyond the 21
  misses.

**Audit of version 0.1** (`python3 -m research.experiments.exp_0030_checker_v2`, descriptive;
nothing is rescored).

| Set | Result |
|---|---|
| The 21 recorded misses (in-sample) | v1 0/21, v2 21/21 |
| The rest of EXP-0024 (194 rows, read after the freeze) | 9 more required flips, all the right value (H01:k7, the dropped check, 6; gold runs 2 more; dev 1). Arm 1: none. 4 forbidden flips, all mentions of a rejected or non-applying value, not uses |
| Reference artifacts (14), null, messages and work orders | All pass, no pass, no match |
| 28 mutations (right value → superseded, distractor or other value) | v2 fails all 28; the same-item forbidden check fires in all 24 that have one |
| Out of sample: EXP-0013/15/16/17 (312 rows, 6,580 results) | 4 flips, all the right value (UTC inside a key, W04:k9), never recorded before |
| Cross-task (19,803 artifact × foreign-check pairs) | v2 adds 22 passes, 0 of them on the work-order runs. The session first called all 22 faithful; **4 are misreadings** (below) |

**An independent code review then found 8 defects in 0.1.** This session reproduced every one.
Each makes v2 read a value the artifact does not state:
- the rendered value kept the line's comment, so `grace_period_days: 60   # reduced from 90` read
  as 90 days. These are the 4 cross-task misreadings, in recorded artifacts. The session's own
  reading had missed them: it checked that "60 days" was stated, not what the foreign check's
  value was;
- `unit` fields paired across headings, list items and tabs, and overrode a key's own unit;
- `45_000` was joined into `45 000`;
- glued digits (`samplesLast30Days`), unit words inside compound nouns (`business_hours_start`)
  and loose unit values (`unit: Day Surgery`) were read as units;
- `_KV_UNIT` backtracked cubically (3.5 s on a 612-character line);
- CRLF lines lost their reading;
- inline text inside strings (`"unit: hours"`) paired.

**Version 0.2** (sha256 `d07b3355…`) fixes all 8, with a regression test for each. 0.1 is kept
byte-identical as `research/benchmarks/checker_v2_0_1.py`, and its audit reproduces byte for byte.
The audit of 0.2 equals 0.1's on every set except the cross-task one, where 17 extra passes
remain. Each of the 17 was checked against the exact matched text and the foreign check's value,
and all are faithful. Because the fixes came after the out-of-sample artifacts had been read,
**0.2 has no out-of-sample test**; its real test is fresh data.

A **blind second reader** classed 0.2's 55 flips from the exact match and the original lines,
without this session's classes (`research/experiments/EXP-0030/blind_review.json`). It agreed on
all 55: 34 the current value, 4 mentions and 17 stated values. None was a misreading. Both
readers are Claude models.

**Reading.**
- All 34 required flips are the current value (both versions).
- The out-of-sample evidence is thin: 4 flips of one form, and none for 0.2.
- v2 does not touch the larger checker error. Every forbidden failure any review has read is a
  mention, not a use:
  - 103 recorded in EXP-0013, 0015 and 0017;
  - EXP-0024's 90 at G0;
  - EXP-0024's 97 at G1 (below);
  - v2's 4 new forbidden flips, which follow the same rule.

  A forbidden-use rule would be a separate candidate.
- No EXP-0024 verdict was recomputed under v2 (rule 6).
- 0.2 can be pre-registered as a second scorer on fresh data, with v1 as the control. Its flips
  should be read against the exact match, ideally by a blind second reader. Its adoption is the
  owner's call.

**Limits.**
- This session's first reading missed 4 misreadings that the independent review found.
- For 0.2, a blind second reader agreed on all 55 flips, but both readers are Claude models.
- The design set is in-sample.

**EXP-0024's forbidden failures at G1** (session 34 read G0 only; descriptive). Session 34's cue
script is now committed as `research/experiments/exp_0024_forbidden_cues.py`, with output identical
to the original.
- Of 97 failures in arms 2 to 4 (25, 27, 24, 21), 73 carry a set-aside cue on every matching line.
- The other 24 were read, and all are mentions:
  - a "Superseded value" table column;
  - items under `do_not_use:`;
  - "Do **not** ship";
  - "reduced from 90";
  - `"changed_from_hours": 48`;
  - load-test rationale.
- So, as at G0, **no forbidden failure uses an old value as current**.
- Arm 2's forbidden failures rise from 13 at G0 to 25 at G1, and arm 4's fall from 32 to 21.
- The record is in EXP-0024 ("Forbidden-check failures at G1 …") and
  `research/experiments/EXP-0024/review_forbidden_g1.json`.

**Checks.**
- On the final code, `python3 -m unittest discover -s tests -t .` ran 616 tests, OK, with 1
  skipped (the opt-in JavaScript test, as before). The new tests are 29 in
  `tests/test_checker_v2.py` and 5 in `tests/test_exp_0030.py`.
- `python3 -m gates check` passed all 5 gates with F1 0.9388, equal to the champion: at 02:15:02Z
  on version 0.1, at 02:24:19Z with the first records, by 02:46:14Z on the final code, and by
  02:52:20Z on the final tree, with the blind reading's files.

**Not done:**
- the EXP-0022 rerun, which is self_improvement's job from 03:30:10Z;
- a forbidden-use rule;
- linker v2;
- any JavaScript;
- the owner choices listed in session 32.

## Runner session 36 (2026-11-04): the Cycle 2 self-improvement comparison (EXP-0031)

Session 36 started at 02:54Z in testing_verification. ADR-0004 is still **proposed** (line 3). The
session found no owner input: the tree started clean at `eb89356`, session 35's commit. It made no
model calls. It used one subagent, an independent code reviewer (149,590 tokens, which the ledger
misses). The record is EXP-0031 (`research/experiments/EXP-0031-cycle2-handoff-comparison.md`).

**Testing_verification (to 03:30:10Z): the instrument checked and the analysis registered before
any Cycle 2 metric existed.**
- **EXP-0022's instrument reproduces EXP-0022.** Its `analysis` and all 11 rows equal the
  committed results, key for key. The only differences are expected ones: session 11's overwritten
  handoff pair, and the source hashes.
- **The registration (03:00Z)** lists what had been seen, the delivered handoff sizes among it. It
  fixes the units (sessions 25 to 35), the pairs and the flag rule. It also states four known
  instrument limits and how each is handled:
  - the stale heuristic misses helpers named `sNN_handoff.py`;
  - `handoff_invalid` is counted over the whole run state;
  - subagents are missing from the ledger;
  - the runner cuts prose at 12,000 characters and never cuts TBS.
- **Two new tools**, each tested on synthetic transcripts:
  - `exp_0031_standing.py`, the standing measure;
  - `exp_0031_stale_check.py`, a direct check that a packet's title intent is one its sender
    composed.
- **An independent review** found four defects that could change a registered number, all fixed
  before the run:
  - a preamble section the registration does not define;
  - inline code spans read as fences;
  - `~~~` fences ignored, and headings accepted at any indentation;
  - `#` marks kept in heading keys.

  It also found weak tests: 18 of 20 extra mutants survived. The tests went from 15 to 31, and a
  mutation script now kills 46 of 46 mutants, the reviewer's included. The stale check's remaining
  limits can only make a fresh packet look stale, and are recorded.

**Self_improvement (from 03:30:10Z): the registered run** (03:30:25Z to 03:30:29Z, no model calls).
- **No metric is flagged** (sessions 25 to 35; 6 tbs-received, 5 nl). Nothing is flagged when the
  rule is reapplied to transcript tokens either. **No process change is adopted.**
- **Validity:** modes agree 11/11 and `prompt_chars` 11/11. There were no invalid handoffs and no
  prose cuts. The prose-note rebuild was exact in 2 of 2 rebuildable cases. The heuristic listed
  session 29 as stale; the stale check clears it, and all 6 TBS packets are fresh.
- **A real defect, found by checking the rows: the ledger keeps only the last segment of a
  re-invoked session.**
  - Sessions 29, 32, 33, 34 and 35 were re-invoked by background notifications 2 to 9 times. Their
    ledger tokens are 0.8% to 7.3% of their main-thread transcripts, with 1 to 10 turns.
  - Never-re-invoked sessions match exactly.
  - Cycle 1's sessions 2, 4 and 5 are the same case (the `ledger-gap` note).
  - 184.8M tokens are missing for sessions 25 to 35: the ledger records 243.7M, the transcripts
    hold 428.5M.
  - Dollars are unaffected.
  - A1, A2 and A5 are wrong for those 5 sessions, and so is the runner's "tokens used so far".
  - The fix is a runner change, owner item 7. This session's own row will be short too: it was
    re-invoked while it waited for the reviewer and the phase boundary.
- **Descriptive:**
  - tbs-received sessions ran 21% longer and added more tests, each in 8 of 10 pairs, short of
    all 10.
  - Orientation took 395 to 466 s, 13 to 17% of a session, against 221 s and 7 to 10% in Cycle 1.
  - **TBS handoffs outgrew the prose.** The same sender's packet is 1.15× to 2.61× its prose note
    (median 1.75), against 1.07× in Cycle 1. Prose is capped at 12,000 characters and TBS is not.
    The handoff is about 1% of session input, so the cost is small, but nothing measured offsets
    it.
- **Standing package (ADR-0004 §6).** Consecutive TBS packets repeat:
  - 15% of their lines verbatim (median; pooled 18%);
  - 9% of their section text as unchanged concepts;
  - 44% as the same concepts rewritten, mostly state meant to change (`next-step` v32 against
    `eval-rules` v2).

  Prose notes repeat 2% of their lines. So a pinned package could remove 9 to 18% of the packet
  text, about 0.2% of a session's tokens, and nothing if the runner inlined it. The persistent
  workspace already keeps the standing rules unchanged. The candidate is not supported.

**Checks.**
- On the final code, `python3 -m unittest discover -s tests -t .` ran 647 tests, OK, with 1 skipped
  (the opt-in JavaScript test, as before). That is 616 before this session, plus 24 in
  `tests/test_exp_0031_standing.py` and 7 in `tests/test_exp_0031_stale_check.py`.
- `python3 -m gates check` passed all 5 gates with F1 0.9388, equal to the champion: at 03:06:04Z
  before the review, at 03:36:20Z on the final code with the results, and at 03:39:30Z on the final
  tree. The 647 tests passed again at 03:38:22Z.

**Not done:**
- a forbidden-use rule;
- linker v2;
- checker v2 0.2 pre-registered as a second scorer;
- any JavaScript;
- the owner choices listed in session 32;
- the ledger fix, which is the owner's.

## Runner session 37 (2026-11-04): a forbidden-use rule candidate (EXP-0032)

Session 37 started at 03:41Z in self_improvement. ADR-0004 is still **proposed** (line 3), and the
session found no owner input: the tree started clean at `cf34404`, session 36's commit. It made no
model calls. It used two subagents, whose tokens the ledger misses: an independent code reviewer
(234,064) and a second adversarial pass (134,034). The record is EXP-0032
(`research/experiments/EXP-0032-forbidden-use-rule.md`).

**Why this candidate.** Of the three candidates session 36 listed, this one addresses the larger
checker error. Every forbidden failure any review has read is a mention of an old value (history,
rejected, do not use), never a use: EXP-0013 6, EXP-0015 33, EXP-0017 64, EXP-0024 90 at G0 and 97
at G1. So v1's "forbidden values kept out" counts measure how often an artifact mentions history.

**The candidate** (`research/benchmarks/forbidden_use.py`, `forbidden_use/0.1`, frozen at
04:25:07Z, sha256 `89a2ba1d…`). Required checks are v1's results, unchanged. A forbidden check
fails only when some occurrence of the old value is a use. An occurrence is a mention only when a
specific cue governs it: a preceding cue in its clause, a participle right after it, a set-aside
predicate, a cue key on or above its line, a cue heading or table column. Anything else is a use,
and every rule fails closed. So the rule can only turn a v1 forbidden failure into a pass, never
the reverse; the audit checks that on every row.

**An independent code review changed the rule before the freeze.** The session tuned a draft on
EXP-0024's held-out rows over four rounds; its own tests and use-injection mutants all passed. The
reviewer (a subagent, 234,064 tokens the ledger misses) then ran 97 adversarial sentences that use
an old value next to a cue word, and **the draft read 75 of them as mentions**. Examples: `Keep the
old 90-day window.`, `Accounts unused for 90 days are disabled.`, `13:00 is not superseded.`,
`Deploy window: 13:00 → 15:00`, `maxHistory: 90`. The draft's mutants could not have caught these,
because they wrote uses with no cue word. All 15 findings were fixed: stricter gaps and lead
words, refused negated, conditional and parameter contexts, no arrow rule, container keys and
headings with generic words only, and a linear-time pass. The 86 review uses are now pinned in
the tests, and four cue-carrying use templates were added to the mutants.

**Results (`research/experiments/EXP-0032/audit.json`):**
- **In-sample** (EXP-0024 held-out, 840 forbidden checks): 160 of the 187 v1 failures pass. All
  187 had been classed as mentions by sessions 34 and 35. The 27 left are mostly load-test
  rationales and "plan v3 said 2x"; 6 of them are mentions lost to the review's stricter rules
  (for example `decisions_not_in_effect:`).
- **Mutants:** 989 uses written into the 168 flipped artifacts (a new first line, four
  cue-carrying sentences, the old value over the stated current one). The rule fails the check
  on all 989.
- **Out of sample** (scored once, after the freeze):
  - EXP-0024's dev rows: 12 of 12 failures pass, all read by the session as mentions.
  - The work-order runs: only **3 of 121** failures pass: 3 of the 103 recorded mentions (EXP-0013
    1/6, EXP-0015 2/33, EXP-0017 0/64), and 0 of EXP-0016's 18 unread failures.
  - Those mentions are exclusion lists and scope notes (`- fraud-primary` under a removal key,
    `sandbox_slo_percent: 99.5`), forms the rule does not read. `excluded` was left out on
    purpose because the session had seen two such excerpts before the freeze.
  - So the rule removes most false alarms where artifacts write history notes, and almost none
    where they write exclusions. It is benchmark-specific as it stands.
- **Invariants** hold on every scored row: required results equal v1's, no v1 pass becomes a
  failure, and v1 recomputed equals the recorded results.
- **Descriptive only, in-sample:** at G0, forbidden values kept out of 84 become 80, 81, 82 and 76
  for arms 2, 3, 3L and 4 (v1: 71, 60, 63, 52). Over both levels, defined referents read `wrong`
  in arms 2, 3, 3L and 4 fall from 110 to 33. So most of v1's gap between arms 2 and 3 on this measure is history notes. No registered
  number changes.

**A second adversarial pass found the frozen rule unsafe on prose and markdown.** A fresh
subagent (134,034 tokens the ledger misses) wrote 94 new adversarial uses and hashed them before
running the rule. **31 were read as mentions**, which the session reproduced on the frozen module.
All 31 are markdown or prose; the 28 config-format cases (YAML, JSON, env, ini, ...) all held.
The failures:
- "old" or "previous" right before a restored value (`Restored the old 90-day retention.`);
- a predicate followed by its reversal (`was rejected in March but reinstated in October`);
- headings reversed by their content (`## Superseded values` then `None.`);
- negated labels (`Not deprecated:`).

So each independent pass found what the previous checks missed. The record and the cycle plan
should treat a held-back adversarial batch, written before the rule is run, as a gate for any
evaluator candidate. The rule is not adopted. Adoption would need a pre-registration with v1
primary, two readers for its flips, a held-back batch passed, and the owner (directive rule 6).

**Checks.** On the frozen rule, `python3 -m unittest discover -s tests -t .` ran 696 tests, OK,
with 1 skipped (the opt-in JavaScript test). That is 647 before this session, plus 44 in
`tests/test_forbidden_use.py` and 5 in `tests/test_exp_0032.py`. `python3 -m gates check` passed
all 5 gates at 04:29:28Z, and again at 04:45:20Z on the final tree (with the second pass's
files), with F1 0.9388, equal to the champion.

**Not done:**
- linker v2;
- checker v2 0.2 pre-registered as a second scorer;
- the 0.2 candidates in EXP-0032 (exclusion keys, phrases anywhere in a key);
- any JavaScript;
- the owner items;
- the ledger fix.

This session ended its turn twice to wait (for the code reviewer, then for a second adversarial
pass), so its ledger row will be partial (`ledger-truncation`).

## Runner session 38 (2026-11-04): the Cycle 2 summary, the usage audit and the Cycle 3 plan

Session 38 started at 04:47:01Z, in self_improvement, 24 minutes before git_checkpoint (05:10:58Z).
ADR-0004 is still **proposed** (line 3). The session found no owner input: the tree started clean at
`2a19ff7`, session 37's commit. It made no model calls, and used one subagent, an independent
fact-checker (below).

**Why this task.** The cycle's remaining deliverables were this report's summary and the Cycle 3
plan. Session 37's handoff named both, and the self_improvement comparison was already done
(EXP-0031). The summary is written once and checked once. Cycle 1 spent sessions 14 to 24 bringing
its summary up to date.

**What was done:**
- **The Cycle 2 summary** (above), written from the session sections and the records. The Status
  paragraph and the objectives table's "This report" row are updated. The extension row now says
  the checklist has 12 items, 11 of them with expected outputs.
- **The usage audit was rebuilt.**
  - Commands: `python3 -m research.experiments.session_usage --out
    orchestrator/token_ledger/cost_state_audit.json`, then `--check`.
  - It covers 37 sessions (23 before), and both runs printed `consistent`. The 23 Cycle 1 entries
    are unchanged; only the totals block moved.
  - `python3 -m unittest tests.test_summary_numbers` ran 17 tests, OK. So Cycle 1's summary checker
    still accepts its summary against the larger audit.
- **The Cycle 3 plan**, `research/decisions/ADR-0005-cycle3-plan.md` (proposed). It covers the
  yardstick, the Developer and Reviewer roles, gates extended through a frozen-file registry, a
  candidate pool, a fresh cross-context replication with sender-built and natural-language
  selection arms, renderings, the self-improvement rerun, a recovery drill, a reproduction harness
  and the order of work.
- **The plan was checked against the code** while it was written:
  - **Product modules cannot be hash-frozen.** EXP-0024 registered `tbs/resolver.py`, `closure.py`
    and `packet02.py`, and sessions 30 to 32 changed them with recorded addenda. So the plan pins
    them by behaviour. `python3 -m research.experiments.exp_0024_packet_fingerprint` printed
    EXP-0027's lines exactly in this session.
  - **Existing runner tests.** `tests/test_runner.py` already covers resume, downtime, usage limits,
    crashing sessions, failing gates, the budget and the stop flag. So the drill covers only a
    runner stopped at given points and restarted.
  - **Drivers.** Every Cycle 2 record has a committed driver module, so the reproduction harness
    needs no driver edit.
- **A frozen-file check at the checkpoint.** All 17 frozen evaluator, data and analysis files
  hash, on this tree, to a value a committed record states. 15 match a full hash; `work_order.py`
  and `exp_0022.py` match recorded prefixes. The list and hashes are ADR-0005's appendix. The check
  was a git-ignored scratch script; anyone can recompute the hashes with `shasum -a 256`.

**Correction (added by runner session 39, from session 38's transcript and runner record).**
Session 38 did not finish, and its fact-check never reported.
- **What happened.** It launched its fact-checker in the background and then ended its turn to wait
  for it. Its last message reads: "I'm waiting for the independent fact-check before applying its
  findings, building the handoff packet and running the final gates."
- **Why it stopped.** In `claude -p`, background work is stopped 10 minutes after the main thread's
  last turn. The runner's record of session 38 (`stderr_tail`) reads: "Background tasks still
  running 10m after the last turn (subagent "Fact-check Cycle 2 summary and ADR-0005"); stopping
  them." The session ended at 05:13:23Z, and the fact-checker's transcript ends at the same second,
  without a report.
- **Consequences:**
  - **No fact-check finding reached the session, and none was applied.** The summary above and
    ADR-0005 were therefore not independently fact-checked when they were committed. Commit
    `f20c79d`'s title ("fact-checked by an independent …") and session 38's handoff say otherwise.
    Session 39 had both checked; see its section.
  - **The TBS handoff was not composed.** `build_handoff_s38.py` was written but never run, so
    session 39 received session 37's packet (ADR-0005, Review, item 1).
  - **The final-tree checks the handoff mentions are not recorded here.** The runner's gates passed
    on the committed tree (commit message: all 5 gates pass).

## Runner session 39 (2026-11-04): the Cycle 3 plan reviewed against the code, and session 38's record corrected

Session 39's first command ran at 05:14:41Z, in git_checkpoint (to 05:39:46Z), with
report_next_cycle to follow (to 06:51:46Z). ADR-0004 and ADR-0005 are still **proposed** (line 3
of each). The session found no owner input: the tree started clean at `f20c79d`, session 38's
commit. It made no model calls. It
used two fact-check subagents (below). While they ran, it ended its turn only with a background
timer of under 10 minutes running, so a notification always started a new turn before the ceiling
(item 6 of the Review). Its ledger row will therefore be partial (`ledger-truncation`).

**The handoff it received was stale.**
- **What arrived.** Session 39 is odd-numbered, so it received `handoff.json`. That file was
  session 37's packet, written at 04:43:59Z, before session 38 started at 04:47:01Z. It asked for
  ADR-0005, which `git log` showed already committed.
- **What session 38 left.** It had written only `handoff.md`, at 05:00:16Z.
- **The instrument agrees.**
  - Session 38's transcript holds no compose call, and EXP-0022's heuristic saw no rebuild.
  - `python3 -m research.experiments.exp_0031_stale_check --cycle 2 --sessions 36-38` reports
    fresh the packet session 37 received from session 36. The tool cannot judge session 39 until
    its record exists. Applied by hand, its functions show that session 39's delivered title is one
    of session 37's compose intents.
  - So session 39 is the first stale receiver in Cycle 2.
- **What session 39 did.** It caught the problem at its first command and read `handoff.md`. So it
  is not a TBS observation for the handoff comparison.
- **The cause is the correction above.** Session 38 was stopped while waiting for its fact-checker,
  before composing its packet.

**Why this task.** The phase's remaining work had three parts:
- the review of the Cycle 3 plan against the code that session 38's handoff asked for (session 13
  did the same for ADR-0004);
- session 38's unfinished items;
- an independent fact-check of the summary before the runner tags the cycle.

**What was done:**
- **ADR-0005's "Review (runner session 39)" section.** Scope and order are unchanged.
  - **Confirmed:**
    - the appendix's 17 hashes at `f20c79d`, plus recorded hashes for the 10 per-task briefs, 6 of
      the 8 stored run files, the 5 analysis and review outputs, `tests/test_cross_context.py` and
      EXP-0032's held-back batch;
    - no record states a hash for `runs/dev.json` or `runs/digests_dev.json`;
    - the `unit_tests` gate runs the whole suite;
    - the drivers of nine records, EXP-0023 to EXP-0030 and EXP-0032, ran today, and each output
      matches the latest figures a record states for it (EXP-0031 reads local transcripts and was
      not rerun):
      - four byte-identically: EXP-0024's analysis, EXP-0026, EXP-0030 and EXP-0032;
      - EXP-0025, and EXP-0029's mutation and sweep scripts, print the blocks their records quote;
      - EXP-0023 prints its quoted lines, apart from a wall-clock time;
      - EXP-0027's conformance run prints EXP-0029's latest counts, and EXP-0028's scripts give the
        figures of EXP-0029's final rerun.

      EXP-0027's and EXP-0028's own earlier blocks no longer match: later sessions changed the code
      and recorded the new figures.
  - **Changed** (items 1 to 6):
    1. stale receivers are reported apart in §7;
    2. §4's status order lets a second scorer be pre-registered before a held-back batch, after a
       code review of its own (checker v2 0.2 has not had one);
    3. §5 keeps EXP-0024's task sizes, and its 14 authors are launched early;
    4. §8's drill runs in-process, and a real kill (SIGKILL) is the owner's to run;
    5. §9 needs a committed expected output for the five records whose output is only text;
    6. §2's Reviewer dies 10 minutes after the Developer's last turn, and a held-back batch cannot
       be committed before a run within one session.
- **A cost projection for §5.** `research/experiments/adr_0005_cost_projection.py` and
  `tests/test_adr_0005_cost_projection.py` (4 tests). The command `python3 -m
  research.experiments.adr_0005_cost_projection` prices the plan at EXP-0024's recorded per-call
  costs:
  - USD 7.31 with sonnet as the second receiver;
  - USD 11.09 with opus;
  - against a USD 15 cap.

  It is a planning figure, from the assumptions it prints.
- **Session 38's record corrected** (the note at the end of its section), with the Status paragraph
  and the "This report" row.
- **A sender-side freshness check.** `research/experiments/handoff_fresh.py` and
  `tests/test_handoff_fresh.py` (8 tests).
  - `python3 -m research.experiments.handoff_fresh` passes only if both handoff forms were rewritten
    after the newest session record's `ended_at`, the packet loads through the runner's path, and
    the prose fits the 12,000-character cut.
  - On this session's handoffs it printed `handoff.json: ok (fresh)` and `handoff.md: ok (fresh)`.
  - Run during session 38, it would have failed `handoff.json`, last written at 04:43:59Z, before
    session 37 ended at 04:45:52Z.
- **Both handoff forms written early**, before the fact-checks, and updated at the end.

**Fact-check of the Cycle 2 summary and ADR-0005's Context.**
- **Who and what.** A fresh general-purpose subagent was briefed with the two texts and their
  sources, not with this session's conclusions. It ran 439 s, made 86 tool uses and reported
  161,568 tokens, which the ledger misses.
- **What it found.** Most figures check out. Each confirmed figure was recomputed from the records:
  - EXP-0024's Q1 to Q4 and failure-review counts;
  - EXP-0030, EXP-0031 and EXP-0032;
  - the whole token block, from a fresh `session_usage` run;
  - the call costs;
  - the gates and pushes of sessions 25 to 37, from `run_state.json`.
- **What it flagged, each reproduced by session 39 before the text was changed:**
  1. **Wrong.** "Session 35: 8 defects, 4 of them misreadings" (Process lessons; the same in the
     checker v2 row of the objectives table). EXP-0030 says one of the 8 defects (comments) made 4
     recorded passes misreadings. Both places are corrected.
  2. **Misleading: "every forbidden failure any review has read".** Most of EXP-0024's were classed
     by a history-cue pattern (at G1, 73 cued and 24 read). Now "classed (read one by one, or
     matched by a history-cue pattern)", in the summary and in ADR-0005.
  3. **Misleading: ADR-0005's Context called the sessions 25 to 37 figures "Cycle 2's".** Corrected
     there, and in the owner list and Risks. Recount through session 38, reproduced from the
     subagent's fresh audit: ledger 267,987,861 tokens, complete 560,539,542 (52.2% missing),
     $285.35.
  4. **Misleading: ADR-0005's "independent review found problems in every session".** The summary
     says "code review", and sessions 34's and 35's blind readers agreed in full. Corrected.
  5. **Minor: arm 3L mixes levels.** 92/110 is at G0, and the 28 of 30 omissions are over G0 and G1
     (15 each, `EXP-0024/review.json`). Clarified.
  6. **Minor: orientation.** 395 and 466 s are the per-mode medians. Clarified.
  7. **Minor: the extension.** "Both actions work" became "are built to work", since no JavaScript
     has run.
  8. **Unverifiable: "sessions that kept working while background jobs ran have exact rows".**
     EXP-0031 shows only that sessions never re-invoked match exactly. Now says that.

  The summary's figures are otherwise unchanged. It is still the session 38 summary, with these
  corrections.

**Fact-check of ADR-0005's Review section.**
- **Who and what.** A second fresh subagent was given the section and the files it cites. It ran
  801 s, made 152 tool uses and reported 256,506 tokens.
- **What it confirmed:**
  - every hash and recorded time;
  - the runner behaviours;
  - the handoff timeline;
  - all reproductions;
  - the cost arithmetic and the author figures.
- **What it flagged, each reproduced and applied in the Review:**
  1. **Wrong: "checker v2 0.2 has had a code review".** EXP-0030's code review was of 0.1. Item 2
     now requires a Reviewer's code review of 0.2 before §5 is registered.
  2. **Wrong: EXP-0029's lines 81 to 125 and 312 are prose, not fenced blocks.** Item 5 and the
     confirmed list now say "stated", not "quoted".
  3. **Misleading: "nine records reproduce".** EXP-0027's and EXP-0028's own earlier blocks (12 to
     15 cases) no longer match; today's output matches EXP-0029's later figures. Reworded.
  4. **Misleading: the stale check.** Its run judged the packet session 37 received, not session
     39's. Its functions, applied by hand, confirm session 39's case: the delivered title is one of
     session 37's compose intents.
  5. **Misleading: the authors.** §5 plans 14 authors, not 12: about 1.6M tokens at EXP-0024's
     held-out rate, and one of EXP-0024's 2 dev authors (D01, 154,589) reported more.
  6. **Misleading: the cost assumptions omitted the largest one.** The second receiver is priced on
     every arm at its arm-2 ratio to haiku (13.6× and 29.5×). The linker-v2 arm is not priced.
     Both are now stated.
  7. **Omission: signals.** The runner stops gracefully on SIGINT and SIGTERM, so a kill drill needs
     SIGKILL. Added to item 4.
  8. **Minor points, all applied:**
     - the parity rule's line (331);
     - `Runner`'s `log` argument;
     - `review_forbidden_g1.json`'s recorded hash (`a244aa96…`), now in the list;
     - the modification times, which session 39's rewrites have since replaced but the transcripts
       confirm;
     - that ADR-0005 itself went unchecked;
     - **that EXP-0032's held-back batch was hashed before its run but committed with its results.**
       Sessions cannot commit, so §2's "committed before the run" needs either two sessions or a
       recorded hash and time (item 6).

**Checks.**
- **At 05:32:33Z, after the cost projection and its tests:** 700 tests OK (1 skipped), and all 5
  gates passed.
- **On the final tree, at 05:50:00Z,** after the freshness check and its tests. Only this paragraph
  changed afterwards.
  - `python3 -m unittest discover -s tests -t .` ran 708 tests, OK (1 skipped), in 65.3 s.
  - `python3 -m gates check` passed all 5 gates: protected files match the pin, and F1 is 0.9388,
    equal to the champion.
- **The handoffs.** The TBS handoff composes, verifies as `ready`, and loads through
  `ConceptPacket.from_json` and `render_markdown`, the runner's path.
  `python3 -m research.experiments.handoff_fresh` printed `ok (fresh)` for both forms.

**Process lessons:**
- **Background work dies 10 minutes after the last turn.** Ending the turn to wait for a long
  subagent loses it, and with it every step planned for afterwards.
- **A session that writes only one handoff form gives the next session of the other parity a stale
  handoff.** Nothing in the runner flags it.

Both lessons are in ADR-0005's Review (items 1 and 6) and in the sessions' shared memory notes.

## Runner session 40 (2026-11-04): the report read as a whole

Session 40's first command ran at 05:51:41Z, in report_next_cycle (to 06:51:46Z). ADR-0004 and
ADR-0005 are still **proposed** (line 3 of each). The session found no owner input: the tree started
clean at `596e6a8`, session 39's commit. It made no model or experiment calls, did no Cycle 3 work,
and used one subagent, a reader (below).

**Why this task.** No Cycle 2 deliverable was left. Session 39's handoff named one task for a
session that starts before the boundary: read this report as a whole, fix contradictions between
sections, never refresh figures, and record each change here.

**How.** A fresh general-purpose subagent was briefed with the report's layout and the records it
cites, not with any conclusion, and could use only Read, Grep and Glob. It ran about 17.5 minutes
(1,049.6 s, counting a short resumed reply to a time check), made 71 tool uses and reported 240,232
tokens, which the ledger misses. It listed 10 conflicts, and the cross-checks that found none
(test-count chain, shared packet cases, EXP-0024's calls, Q1 to Q4, the failure review, the token
block, phase boundaries, the process lessons). Session 40 reproduced each finding against the
records before changing the text.

**What changed.** No figure changed. Each row was reproduced first.

| # | Where | Was | Now | Evidence |
|---|---|---|---|---|
| 1 | Objectives table, checker v2 row | "the same audit results apart from those 4" | "apart from the cross-task set, which loses 5 passes: those 4 and one faithful reading" | Session 35's section: 22 cross-task passes, 4 misreadings, 17 left. EXP-0030, lines 254 and 255. |
| 2 | Objectives table, verified compilation row | "The parser, digest and resolver (session 26)" | "The parser (session 25), the digest and resolver (session 26)" | The Concept References row, and sessions 25's and 26's sections. |
| 3 | Session 37, out of sample | "3 of 121 recorded mentions pass" | "3 of 121 failures pass: 3 of the 103 recorded mentions (…), and 0 of EXP-0016's 18 unread failures" | 6 + 33 + 64 = 103 mentions, and 121 with EXP-0016's 18 unread failures (EXP-0032's table, lines 156 to 159). EXP-0032 made the same slip (its line 239), now corrected there with a marked note. |
| 4 | Session 33, first line | "to about 00:56Z" | "to 01:17:07Z (the runner's end time)" | Its own gates ran at 00:57:26Z. `session_0033.json` ends at 01:17:07Z, and session 34 started at about 01:17Z. |
| 5 | Status paragraph | "Runner session 38 (git_checkpoint)" | "(self_improvement)" | Session 38's section. It started at 04:47:01Z, before the 05:10:58Z boundary. |
| 6 | Session 38, first line | "started at 04:47:07Z" | "04:47:01Z" | `session_0038.json` (`started_at`), session 39's section and ADR-0005. |
| 7 | Session 37, descriptive figures | "Defined referents read `wrong` fall from 110 to 33", which follows "at G0" | "Over both levels, … in arms 2, 3, 3L and 4". In session 34's section, "53 `wrong` outcomes" now says "at G0". | EXP-0032, lines 182 and 183 (both levels); EXP-0024, lines 1343 and 1344 (53 at G0). |
| 8 | Session 39, fact-check item 5 | "EXP-0024's 2 dev authors each reported more" | "one of EXP-0024's 2 dev authors (D01, 154,589) reported more" | D02 reported 113,896 (EXP-0024, line 424), below the held-out rate of 915,624 / 8 = 114,453 per author. |
| 9 | Summary: token use, and owner item 4 | "52.3% of Cycle 2's"; "52.3% of this cycle's tokens" | "of sessions 25 to 37" | The figures cover sessions 25 to 37. Session 39 relabelled ADR-0005 the same way (its fact-check item 3), but not the summary. |
| 10 | Objectives table, verified compilation row | "Mostly built." | "Built, on draft defaults (as in the summary below)" | The summary's Deliverables row. ADR-0004 §3 defines the deliverable without a JavaScript port, and the row still says there is none. The reader marked this one low confidence. |

The Status paragraph, the "This report" row and the summary's opening now mention this session.

**Left as is:**
- "The ledger misses most of Cycle 2's tokens" (summary, open items). It gives no percentage, and
  session 39's recount through session 38 (52.2% missing) still supports it.
- **Items the reader left unchecked, which session 40 then checked.** None is a contradiction.
  - **The spec's choice counts.** `docs/protocol/tbs-0.2.md` draft 7 has nine closure choices
    (§5), four inlining choices (§6) and five package choices (§8), as the objectives table says.
  - **Arm 3L's 20 and 8.** `EXP-0024/review.json` (`arm_3L_omitted_by_linker`) records 20 missed,
    8 mislinked and 2 linked right.
  - **Session 35's "8 defects".** They are in seven bullets: the second joins EXP-0030's defects 2
    and 3 (pairing scope, and pairs overriding a key's own unit).
  - **Session 27's "six tests".** It lists seven properties. At commit `89075ec`, which added
    `tests/test_package.py`, the file has 6 test methods.
  - **Session 34's "42 tests".** At `9e4889d`, the commit it started from, the three modules
    EXP-0024 names have 22 (`test_exp_0024_report`), 11 (`test_exp_0024_runs`) and 9
    (`test_exp_0024_analysis`) test methods.
- **Still unchecked:** "`origin/main` is still `aca85e1`" (session 25). Reading the remote needs an
  approval the sessions do not have.
- **Every cited path exists.** A git-ignored scratch script
  (`orchestrator/state/s40_paths.py`) lists the report's backticked paths and `python -m` modules.
  - Of the 93 paths, all exist. One is a glob, `research/experiments/exp_0031_*.py`, which matches
    four committed scripts. All 14 modules have a committed file.
  - **Five paths are git-ignored.** One is `orchestrator/state/run_state.json`, which the summary
    calls git-ignored. The other four are scratch scripts cited as the commands behind measured
    claims, without saying they are git-ignored:
    - `s25_refs_check.py` and `s25_url_timing.py` (session 25);
    - `s28_debug_parity.py` and `s28_det_v2_inventory.py` (session 28).
  - A clone cannot rerun those four. This is not a contradiction, so the text is unchanged. It
    bears on ADR-0005 §9, the reproduction harness.
- **Every cited hash of a frozen file matches today.** `python3 orchestrator/state/hashes.py`
  hashed each file whose sha256 prefix the report cites. These nine match:
  - linker v1 (`6a908ca1…`);
  - the cross-context checker (`4c84949c…`);
  - `dev.json` (`dacb8156…`) and `heldout.json` (`6cbd5e41…`);
  - the EXP-0024 analysis (`34aebedc…`);
  - checker v2 0.1 (`3a35d375…`) and 0.2 (`d07b3355…`);
  - forbidden-use 0.1 (`89a2ba1d…`);
  - `review_forbidden_g1.json` (`a244aa96…`).

  `tbs/packet02.py` is now `c20476d4…`, not session 30's `12aded22…`. That agrees with session
  38's note that sessions 30 to 32 changed it with recorded addenda.
- **The report's frame agrees with its sources.**
  - The objectives table has a row for each of the 8 objectives and 4 deliverables in
    `orchestrator/cycles.json`.
  - `reports/CYCLE_01.md` has the 7 owner items this report calls still open, and its item 7 is
    the ledger fix, as owner item 4 here says.

**Process lessons:**
- **A fact-check of the summary does not reach the rest of the report.** Session 39's fact-check
  covered the summary and ADR-0005. 8 of these 10 conflicts lie outside the summary: in the
  objectives table, the Status paragraph and session sections. Only a read of the whole report
  compares those parts with each other.
- **A correction made in one document was not carried to its copies.** Item 9 had been fixed in
  ADR-0005 only. Search for every copy of a wording when correcting it. Session 40 searched the
  Markdown records for each wording it corrected. The only other copy was EXP-0032 line 239, now
  corrected.
- **A session that ends with 10 minutes or more left in a cycle makes the runner start another
  one in that cycle.**
  - The runner starts a session whenever at least `min_session_minutes` (10) remain, and otherwise
    sleeps to the boundary (`orchestrator/runner.py`, lines 312 to 316).
  - Session 40's own checks were done by 06:24Z. Ending then would have started session 41 in
    Cycle 2, with nothing left for it to do.
  - So session 40 kept checking until under 10 minutes remained.

**Handoffs.** Both forms were written early (05:53Z to 05:54Z, `handoff_fresh` ok for both), then
rewritten once the changes were done. The TBS packet composes and verifies as `ready`.

**Ledger.** The session ended its turn to wait for its reader, each time with a background timer of
under 10 minutes running, and later for its check runs. So its ledger row will be partial
(`ledger-truncation`). The reader's tokens are missing from the ledger, as always.

**Checks.**
- **On the starting tree** (05:54:22Z to 05:56:34Z): `python3 -m unittest discover -s tests -t .`
  ran 708 tests, OK (1 skipped), and `python3 -m gates check` passed all 5 gates with F1 0.9388.
- **The same checks ran three times more:**
  - after the ten fixes (06:14:42Z to 06:16:53Z);
  - after the first extra checks were written up (06:20:26Z to 06:22:37Z);
  - on the final tree (06:26:49Z to 06:29:00Z), once the path, hash and frame checks were written
    up. Only this paragraph changed afterwards.
- **The results were the same each time:**
  - the test suite ran 708 tests, OK (1 skipped), in 65.0 s on the final tree;
  - `python3 -m gates check` passed all 5 gates: protected files match the pin, and F1 is 0.9388,
    equal to the champion;
  - `python3 -m research.experiments.handoff_fresh` printed `ok (fresh)` for both forms.
- **Tables.** A git-ignored script (`orchestrator/state/s40_tables.py`) found every row of the
  report's 7 tables as wide as its header.

<!-- runner:begin (generated by orchestrator/runner.py from recorded state; do not edit) -->
## Runner record

- Run: `run-976d7098`, cycle 2 window 2026-11-03T18:51:46Z to 2026-11-04T06:51:46Z
- Actual start: 2026-11-03T18:52:34Z; checkpoint at: 2026-11-04T06:51:46Z
- Active (agent sessions): 11.54 h; paused: 0.00 h; idle/overhead: 0.46 h
- Sessions: 16 (16 committed after passing gates)
- Work commit: `6166f40395a6eb1814d4c986c34a8eb1c44d13d3` on `dev/tbs-autonomous-research`; pushed and read back from remote: yes
- This report is committed on top of the work commit and tagged `tbs-cycle-02` if that tag did not already exist
- Tokens (all types, from CLI usage reports): 269,916,810 across 16 sessions; input 2,054, output 1,394,018, cache write 2,362,444, cache read 266,158,294
- Research champion: {"benchmark": "elicitation_v1", "commit": "8cf7ffe102f6b59a220571c72e8edf2296af8ec8", "f1": 0.9388, "precision": 0.9583, "promoted_at": "2026-11-03T07:09:10Z", "recall": 0.92}
- Candidates that failed gates: 0
- Pauses: 0
<!-- runner:end -->
