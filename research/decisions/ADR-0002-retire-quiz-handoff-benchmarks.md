# ADR-0002: Retire quiz-style and menu-style handoff benchmarks

Date: 2026-11-03 (runner session 7). Status: accepted.

## Context

The paired-handoff benchmark asks a fresh receiver fixed questions about a handoff and scores the
answers deterministically. A fixed menu of clarifying questions is scored against gold. Nine
experiments have tried to make it hard enough to tell handoff forms apart:

| Experiment | Lever | Result |
|---|---|---|
| EXP-0003 | v1, 12 short tasks | opus 100% in every arm |
| EXP-0004, EXP-0008 | v2: traps, superseded chains, haiku | 1 wrong answer in 1,020; 1 in 1,530 |
| EXP-0009 | long threads (2,350 words) | haiku 3.3% (no-go at 5%) |
| EXP-0010 | 12 of 20 questions combine 4 to 8 scattered facts | haiku 0 in 120 (no-go at 10%) |
| EXP-0011 | the same, with input cues removed | haiku 1 in 120 (no-go) |
| EXP-0006, EXP-0012 | blind relabel of the clarification menus | 6 of 24 author-"required" items hold; on blind gold, required-ask recall is 1.0 on v2, and one confirmed long-thread item is too few to score |

## Decision

1. Build no more quiz-style handoff benchmarks. Answers about a handoff are at the ceiling for
   current receivers, haiku included, across every lever tried.
2. Build no clarification benchmark from authored menus unless two blind labellers confirm every
   scored item. Single-author "required" labels hold in 25% of cases.
3. The next handoff benchmark makes the receiver apply the handoff. It writes an artifact from a
   short work order with no field list, and a deterministic checker scores the artifact by
   value patterns: current values required, superseded and distractor values forbidden
   (`research/benchmarks/work_order.py`). EXP-0013 pilots it with the same pre-registered
   go rule: at least 10% haiku errors.
4. Packet arms for future benchmarks come from a blind sender who sees only the thread and the
   work order, never the questions, checks or reference artifact
   (`research/benchmarks/blind_sender.py`). Sender-side fidelity (required values a handoff
   states) is measured with the checker's own patterns.

## Consequences

- The v1 and v2 task sets and the EXP-0009 to EXP-0011 dev tasks stay in the repository as
  records and controls. Their results stand.
- H-0001 and H-0002 stay open. No result so far shows that a TBS packet helps or hurts a
  receiver: every comparison ran on a benchmark at the ceiling.
- H-0003's first half (a packet costs more tokens than equivalent prose) is supported and does
  not depend on the ceiling.
- If EXP-0013 is also no-go, the remaining lever is the sender side: whether a handoff carries
  the facts at all (fidelity), which needs no receiver.

## Addendum (same session, after EXP-0013)

EXP-0013 came back **no-go**. Receivers that apply a full thread in a free-form artifact are also
at the ceiling:
- haiku: 0 real failures in 138 check outcomes; 6 raw failures, all forbidden values mentioned
  only to set them aside;
- opus and sonnet: 0 failures in 92 each.

Decision 3 is therefore not adopted as v3's primary outcome. The work-order checker stays, as a
tool for receivers of *condensed* handoffs. The next design measures the sender side first:
blind senders condense the thread into a prose note or a TBS packet; fidelity is the required
values each handoff states, scored by the same checks. Receivers of those handoffs are run only
where fidelity differs.

EXP-0014 (same session) ran that first step at a 300-word budget and came back **no-go**:
- fidelity: note 0.962, packet 0.981, with no pair differing by more than 1 value;
- receivers on the condensed handoffs are still the right next test, at a tighter budget and on
  threads without a final content list.

## Addendum 2 (runner session 8, after EXP-0015 and EXP-0016)

Receivers on *condensed* handoffs were tested at 150, 75 and 40 words, on 2 fresh tasks whose
threads end without a content list. All three are **no-go**, with no form signal:
- carried share: 0.9546 / 0.9659 at 150 words (11 of 11 in every handoff, read literally),
  1.0 / 1.0 at 75, and 0.9659 / 0.9659 at 40;
- receiver failures sit only on values the handoff lost.

Decision: **stop building handoff-form comparisons on tasks of this size.**
- Required content of about 11 values fits in 40 words of prose for opus, so no budget a real
  user would set separates the forms.
- A further form comparison needs tasks whose required content is far larger than a sender can
  hold (for example, 50 or more values or multi-artifact work).
- Until such a benchmark exists, TBS work should go to what has evidence:
  - elicitation (H-0005);
  - cutting the packet's measured costs: 13% more receiver input tokens, renders of 1.4 to 2.75
    times its content words, and 3.6 times more set-aside trap lines copied into artifacts.
