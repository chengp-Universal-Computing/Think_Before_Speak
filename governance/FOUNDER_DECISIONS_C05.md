# Founder decisions for Cycle 05, as given

**Source.** *Think Before Speak (TBS), Cycle 05: Stabilization & Research Integrity, Master
Development Taskbook v3.1* (Universal Computing). The operator gave it to an attended Claude Code
session (CLI 2.1.319, session `06973bac-e110-4601-adb4-f38e456658af`) on 2026-11-06, about
04:33Z. This file records what that text decides, so later records can cite it. Claude Code is
not making these decisions. Where this file and the taskbook differ, the taskbook holds.

The taskbook supersedes conflicting requirements in directives v2.0 and v3.0
(`docs/directives/v3.0.md`). In particular, its branch (`dev/tbs-stabilization-cycle-05`) and its
single 12-hour cycle replace v3.0's branch and four-cycle schedule for this work.

## Three kinds of record (taskbook §7)

- **Historical record:** what the first 48-hour run (`run-976d7098`, 2026-11-03T06:51:46Z to
  2026-11-05T06:51:46Z) actually did. It is kept as it is. Recording it does not endorse its
  design choices.
- **Proposed rule:** a future evaluation or protocol rule awaiting a human decision.
- **Approved rule:** a rule a human reviewed and accepted, with its provenance recorded.

A proposed rule never becomes approved by being implemented, tested, reviewed by a model, or
waiting long enough.

## The decisions (taskbook §1)

| Id | What the taskbook decides | Kind |
|---|---|---|
| D-01 | Keep developing TBS. The primary research direction is now **Context Selection + Concept Elicitation**: help a sender identify and transmit the information the recipient needs to understand and carry out the task. The system distinguishes essential information, optional background, dependencies, current values, historical or rejected values, explicit constraints, missing information and uncertain inferences. Concept representation, references, context closure and portable packages stay valid tools, but no serialization format is assumed to improve receiver performance; the format is chosen by measured utility. | Approved (founder) |
| D-02 | **Values 0.2 is not approved for promotion.** Keep its implementation and results as historical evidence. Fix and test the defect in an isolated candidate branch. Do not promote it automatically after the fix; promotion needs an independent review and a separate human decision. | Approved (founder) |
| D-03 | **Linker v2 is REJECTED FOR PROMOTION**: it failed its preregistered improvement criteria. Keep its code and evidence. Add the missing candidate state transitions (scored, rejected) without altering historical results. A future Linker v3 or other sender needs new, independently specified criteria. Previous thresholds are not relaxed. | Approved (founder) |
| D-04 | **No production release.** No stable TBS 0.2 release, no merge of an unreviewed release candidate into the default branch, no public extension, no stable release tag. Internal experimental builds and draft pull requests are allowed; any prerelease label must say it is experimental and not production-ready. | Approved (founder) |
| D-05 | **Research integrity first**, in this order: token ledger correctness; runner reliability and recovery; the Values 0.2 F1 defect; JavaScript execution and parity; trusted gate and dataset governance; independent benchmark design. These come before new features and optimization. | Approved (founder) |
| D-06 | **Human-controlled governance.** Trusted gates, frozen datasets and protocol defaults need human review. Claude Code may prepare a complete approval proposal but may not impersonate approval. Candidate agents may not silently modify frozen evaluators. | Approved (founder) |
| D-07 | **One 12-hour cycle only.** No automatic move into another cycle and no new 48-hour run. At the end of the window: stop dispatching new work, checkpoint, push valid results, report. More autonomous research needs another explicit authorization. | Approved (founder) |

## What stays unapproved

None of these has a human decision on record. They stay **proposed** (or historical) until one is
recorded:

- the protocol's draft defaults D1 to D8 and draft 7's closure, packet, package and inlining
  choices (`docs/protocol/tbs-0.2.md` §11 and the sections it cites); review package:
  `governance/PROTOCOL_D1_D8_REVIEW.md`;
- the plans ADR-0004, ADR-0005 and ADR-0006 (`research/decisions/`), and ADR-0005 §3's evaluator
  rule;
- any re-pin of the trusted manifest (`python3 -m gates pin`); proposal:
  `governance/PIN_PROPOSAL_C05.md`;
- the promotion of any candidate in `research/candidates/pool.json`, including values 0.2 and any
  values 0.3;
- merging anything into `main`, any release tag, and publishing the extension.

## How a human decision gets recorded

Add a dated entry below with: the decision, who made it, when, and where it was given (for
example a signed commit by the owner, or a message the owner sent). Claude Code may draft the
entry text for the owner, but only the owner adds it.

### Decisions recorded after this file was written

(none yet)
