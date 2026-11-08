# Founder decision for Cycle 05.1, as received (2026-11-08)

**What this file is.** The text below is the founder's message as it was pasted into an attended
Claude Code session on 2026-11-08, at about 06:20Z (`date -u` at 06:23:05Z in the same session). It
is reproduced verbatim between the two rules. Claude Code recorded it; this file is **not** an
entry in `governance/FOUNDER_DECISIONS_C05.md`, because that file says only the owner adds entries.
A draft entry for the owner is at the end.

---

# TBS Founder Decision — Cycle 05.1 Infrastructure Remediation

I have reviewed the Cycle 05 final report and its CONDITIONAL GO recommendation.

I authorize a supervised infrastructure repair phase, but I do NOT yet authorize Cycle 06 or another unattended 12-hour research run.

## Approved for implementation

1. Repair G08 trusted evaluation isolation, including Python module/cache shadowing and the execution of agent-written tests with Runner privileges.
2. Redesign and repair P02 agent-controlled file handling. The existing P02 patch is NOT approved as sufficient. Address symlinks, hard links, directories, FIFOs, bounded reads, filesystem races, and failure behavior.
3. Repair G03 recovery and elapsed-time accounting, including overlapping pause intervals and untested recovery paths.
4. Repair G02 lineage-span usage accounting and missing-event handling, maintaining fail-closed budget control.
5. Correct P01 and misleading failed-session reporting. Preserve historical records.

These changes may modify previously protected Runner, ledger, and trusted Gate implementation code, but only within isolated development branches and under a separately controlled review process.

Do not silently change historical benchmarks, registered results, acceptance thresholds, or frozen evidence.

## Required verification

- Preserve the Cycle 05 historical checkpoint.
- Use clean, isolated development and review environments.
- Reproduce each defect before patching.
- Run adversarial negative controls after patching.
- Use a trusted evaluator whose code and execution environment are independent of the candidate under review.
- Re-run real crash and recovery exercises.
- Verify GitHub delivery and SHA.
- Produce a complete acceptance matrix with reproducible evidence.
- Commit and push validated changes to a dedicated remediation branch.

## Governance

Do not execute `gates pin` automatically.

Prepare the exact final protected set, hashes, provenance mechanism, and proposed immutable or append-only registry rules for my review.

Do not approve protocol D1–D8 as stable standards or promote Values 0.3.

Retain Context Selection + Concept Elicitation as the next research direction, with the benchmark preregistration still pending.

## Stop boundary

Do not launch Cycle 06, an unattended long run, or the confirmatory benchmark.

When all infrastructure blockers are repaired and independently verified, present the final evidence, exact commit SHA, Gate Pin proposal, and remaining decisions for my approval.

Begin the controlled repairs now. Do not stop at producing another plan.

---

## Draft entry for `governance/FOUNDER_DECISIONS_C05.md` (for the owner to add, if they agree)

> **2026-11-08, Cycle 05.1 infrastructure remediation (the owner).** Authorizes a supervised repair of
> G08, P02 (redesigned; the session-10 patch is not sufficient), G03, G02 and P01 / runner F3, on an
> isolated branch with separate review. Protected runner, ledger and gate code may change there.
> Not authorized: Cycle 06, any unattended long run, the confirmatory benchmark, `gates pin`,
> D1 to D8, promoting Values 0.3. Given as a message in an attended Claude Code session; recorded
> verbatim in `governance/FOUNDER_DECISION_C05_1_RECEIVED.md`.

## Where the work is

Branch `dev/tbs-remediation-c05-1`, cut from the Cycle 05 checkpoint `35a144b` (tag `tbs-cycle-05`,
unchanged). Evidence: `research/experiments/C05_1/`. Report: `reports/C05_1_REMEDIATION.md`.
