# EXP-0045: linker v2, built on development data against the carried count, packet size and wrong links

- Date: 2026-11-04, runner session 57, Cycle 4 implementation. Plan: ADR-0006 §3 (still
  **proposed**), and EXP-0044's analysis plan §3 and §6 (Q9) with its Amendment 2.
- **Blindness (EXP-0044 Amendments 1 to 3).** Linker v2 is built and measured only on EXP-0024's
  10 tasks (`research/benchmarks/cross_context_v1/dev.json` and `heldout.json`) and EXP-0034's 14
  tasks (`research/benchmarks/cross_context_v2/dev.json` and `heldout.json`, with the 14 sender
  workspaces in `research/experiments/EXP-0034/runs/senders/`). These have all been read, so they
  are development data. No v3 task (`research/benchmarks/cross_context_v3/`,
  `orchestrator/state/cc_v3/`) and no author reply (`orchestrator/state/s55/`) was opened by this
  session; every search skipped the v3 folder (Grep with no glob, file-name globs, or the negated
  glob `!**/cross_context_v3/**`). `heldout.json` has sha256
  `915f30f9aa0cd70d01f38f0385d5e3c3394166166337d98ffa2d08a4f35696d0`, as `research/frozen.json`
  lists it; this session read that value from the registry, not from the file.

## 1. The measures and the size bound (fixed before linker v2's first measurement)

Written before any linker v2 code existed. Before writing it, the session measured only the
controls (linker v1, arm 3, arm 2 and a packet of every concept), with
`orchestrator/state/s57/probe_sizes.py` (git-ignored; its output is quoted in §3).

**The pipeline.** For a linker L, a message m and a workspace W, the packet is what
`packet02.compile_message` builds, with L in place of linker v1: L's `linked` concepts, in order
of first mention, are the primaries, and its `ambiguous` and `unresolved` entries are the
mentions, passed to the frozen `packet02.build` with its default options. Nothing else changes:
the closure, the resolver, the canonical form and the 0.2 markdown rendering are EXP-0034's
pinned files (EXP-0044 §3).

**The size bound, in rendered characters.** `chars(L, W)` is `len(packet02.render_markdown(doc))`
for that packet, in code points. For a set of tasks, the pooled size is the sum of `chars` over
its tasks. **Linker v2 is within the bound on a set of tasks when its pooled size is at most 1.25
times linker v1's pooled size over the same tasks and the same workspaces:**

    sum over tasks of chars(v2, W_t)  <=  1.25 x  sum over tasks of chars(v1, W_t)

- It is pooled, not per packet: linker v1 builds a packet of no concept on some tasks (EXP-0034's
  H12 over its sender workspace: 1,259 characters), where any useful packet would be many times
  larger.
- The factor 1.25 lets linker v2 add about a quarter to the material while it swaps wrong links
  for right ones. It is not derived from any linker v2 measurement; none existed.
- **On EXP-0044's packets (for the addendum to restate):** Q9's condition 3 holds when arm 3S2's
  pooled rendered characters over the 8 held-out tasks are at most 1.25 times arm 3S's, both over
  the same sender workspaces (one per task); Q9L uses arms 3L2 and 3L over the authors'
  workspaces. Each packet is rendered once per task (the material is the same for every receiver
  and repeat), so repeats do not weight the sum.

**The carried count.** `exp_0024_runs.carried(task, text)`: the required checks whose patterns
match the rendered packet (EXP-0034's P22), summed over the tasks of a set.

**Wrong links.** `exp_0024_analysis.linker_detail`'s `wrong_links` (EXP-0024's registered
reading: a gap linked to any concept, or a defined referent whose overlapping links include no
link to its gold concept), with linker v2's entries in place of linker v1's, on the authors'
workspaces. The gold is the labellers' (`research/experiments/EXP-0024/labels.json` for EXP-0024's
8 held-out tasks and `research/experiments/EXP-0034/labels.json` for EXP-0034's 12, through
`exp_0024_report.gold_from_labels`) and the authors' referents for the 4 dev tasks
(`exp_0024_report.gold_from_authors`). The sender workspaces have no labels (their concept ids
are the sender's), so wrong links are measured on the authors' workspaces only.

**Better on development data** (which decides only whether linker v2 goes on to its freeze,
review and batch; it is not a test): on each of three task groups (EXP-0024's 10 tasks over the
authors' workspaces, EXP-0034's 14 over the authors' workspaces, and EXP-0034's 14 over the sender
workspaces), linker v2's carried count is greater than linker v1's and its pooled size is within
the bound; and on the 24 labelled tasks together its wrong links are no more than linker v1's.

**Development may iterate.** These tasks are not held out, so linker v2 may be changed and
measured again before it is frozen. Every measured version is counted in §3, so the reader knows
how much it was tuned on these tasks. The measures and the bound above do not change.
