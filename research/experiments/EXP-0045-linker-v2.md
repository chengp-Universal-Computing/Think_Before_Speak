# EXP-0045: linker v2, built on development data against the carried count, packet size and wrong links

- Date: 2026-11-04, runner session 57, Cycle 4 implementation. Plan: ADR-0006 §3 (still
  **proposed**), and EXP-0044's analysis plan §3 and §6 (Q9) with its Amendment 2.
- **Status (end of session 57):** linker v2 is built, measured on development data (better by
  §1's rule), frozen and `reviewed` in the pool (REV-0008: 11 findings, all reproduced, none
  fixed). Its held-back batch (REV-0009, committed tier) is written and hashed, and has not been
  run or opened. **Not yet done:** the batch's first run (session 58 or later), `batch_passed`,
  and EXP-0044's addendum, due by 02:30:00Z.
- **Status (session 58):** the batch passed on its first run (20:51:02Z, §6). In the pool,
  linker v2 reached `batch_passed`, and then `preregistered` through EXP-0044's addendum
  (Amendment 4).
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

`research/experiments/EXP-0045/record_at_bound.md` is a byte copy of this record as it stood
when the bound was fixed: sha256
`79f939b2d90ff9e4a4faf79fa9c7ebbbb91eacf320d63f961061b67fc9d4ba01`, hashed at 20:14:29Z, before
the first line of `tbs/candidates/linker_v2.py` was written.

## 2. The candidate, as frozen

- **`tbs/candidates/linker_v2.py`**, version `linker-v2`, pool id `linker_v2`: sha256
  `1b2dfc92bc384a11522b5fdcd31921a7b892fcb77973ab26dd47c1ec2f20851d`. Its spec is its
  docstring (items 1 to 6 and the known limits). It imports linker v1's masking, tokens, joins,
  labels and `Entry`, and adds descriptions (a head matched on shared words, a tail never linked).
- **`tbs/candidates/packet02_linker_v2.py`**: sha256
  `91718f184b4b33b3ff85de448a49579e26d98ce2be398a1979c29e5de022f32d`. `compile_message` as
  `tbs.packet02.compile_message`, with linker v2 in place of v1; it calls the frozen
  `packet02.build` with the caller's options.
- **The control: linker v1**, `tbs/linker.py`, sha256
  `6a908ca13fc337e4448c5e0b51a0739fad0f68fd6038994aef4fd9e66e4e7f2d`, unchanged (EXP-0034's pin).
- Tests: `tests/test_linker_v2.py` (12 tests, OK at 20:23:31Z).
- **Frozen at 20:23:31Z,** after the development measurements of §3 and before any review. Both
  files are listed in `research/frozen.json`; the pool entry `linker_v2` is at `frozen`.
- **The blindness at the freeze.** `research/benchmarks/cross_context_v3/merged/heldout.json`
  (sha256 `915f30f9aa0cd70d01f38f0385d5e3c3394166166337d98ffa2d08a4f35696d0`, as the registry
  lists it) was merged by session 55 before this freeze. No session has read a v3 task's text;
  this session opened no file under `research/benchmarks/cross_context_v3/` or
  `orchestrator/state/cc_v3/` and no author reply, ran nothing over them, and every search
  skipped the v3 folder. It did not open `research/experiments/exp_0044_briefs.py`, so it built
  linker v2 without the 8 v3 domains in view; the code review checks the source for their words.

## 3. Development measurements (no model calls)

`python3 -m research.experiments.exp_0045_linker_v2 --out research/experiments/EXP-0045/measure.json`
(the frozen version; `measure.json` sha256
`bcd3923dad2f4483a7277ebd719cff0d5526cab57e09e214afea0428cf031fbf`):

| Group | Carried, v1 | Carried, v2 | Characters, v1 | Characters, v2 | Ratio (bound 1.25) | Concepts v1 / v2 | Mentions v1 / v2 |
|---|---|---|---|---|---|---|---|
| EXP-0024, 10 tasks, authors' workspaces | 55 | 58 | 43,504 | 41,303 | 0.9494 | 96 / 85 | 23 / 19 |
| EXP-0034, 14 tasks, authors' workspaces | 57 | 65 | 57,317 | 58,002 | 1.0120 | 114 / 109 | 42 / 33 |
| EXP-0034, 14 tasks, senders' workspaces | 44 | 65 | 70,640 | 87,803 | 1.2430 | 82 / 112 | 66 / 34 |

On the 24 labelled tasks (authors' workspaces; 120 defined referents and 46 gaps):

| Linker | Defined linked to the gold concept | Gaps flagged unresolved | Wrong links | Extra links |
|---|---|---|---|---|
| v1 | 87 | 28 | 23 | 23 |
| v2 | 96 | 30 | 9 | 1 |

- Linker v1's rows reproduce the registered Q4 details: EXP-0024's 30 correct, 10 gaps flagged and
  8 wrong links, plus EXP-0034's 41, 15 and 13, plus the 4 dev tasks' 16, 3 and 2.
- **Better on development data: yes,** by §1's rule: the carried count rises on all three groups,
  each within the bound, and the wrong links fall from 23 to 9.
- **The margin on the senders' workspaces is small:** 1.2430 against 1.25. Most of the growth is
  where linker v1 linked almost nothing. On H12 it linked no concept (1,259 characters, 0 carried);
  linker v2 links 3 there (9,416 characters, 7 carried).
- **How much was tuned: three measured versions.**
  1. The first version measured 1.2992 on the senders' workspaces, over the bound. (The measure
     script first ran with a defect, the labels read one level too high, which left only the dev
     tasks' gold. It was fixed before any number was used.)
  2. The second also stopped rule 6 from linking a label inside a head that linked nothing,
     unless the label ended on the head's last word. It lost carried values (EXP-0024 55 to 54,
     below v1; H14 5 to 3), so it was reverted.
  3. The third, frozen, covers a linked description's tail whether or not the description is
     referential. On H11 that stops the link to the scheduler named after "for" ("the
     maintenance window rules for WindowPlan"), which added 2,709 characters and no carried
     value. After the measurement, only the docstring and one line that could no longer change
     the result were edited, and the measurement was rerun with the same output.
- **The 9 remaining wrong links** (`orchestrator/state/s57/probe_wrong.py`, read on the authors'
  workspaces):
  - 4 are gaps linked: H06 "window" (rule 6 inside a head that linked nothing); H07 "the March
    review" ("per" in "per-team" is a stop word, so the gap's own description has no head and
    the source phrase is read as a description of its own); D12 "the Fenwick Room deposit
    finance" (only a name ends a head before a past verb); H14 "robocall" (rule 6 inside a head
    that linked nothing).
  - 5 are defined referents linked to another concept: H12 "the SDV sample" (a sibling concept
    shares the same two words), H13 "holdback" (rule 6 inside "reservable stock net of the
    warehouse holdback", which has no determiner at its start), H17 "the transfer limits
    compliance asked" (a common noun before a past verb does not end the head), H18 "the new rate
    agreement" ("&" in "the F&A rate" breaks the description), and H20 "the support review"
    ("only" in "read-only" is a stop word, as H07's "per").
  - The docstring lists these causes as known limits. v1 made 23 wrong links on the same tasks.
- Per task, v2 makes more wrong links than v1 on one task of 24 (H17: 0 to 1), fewer on 12 and
  as many on 11.
  This is why REV-0009's pass rule (§4) pools its meaning items rather than asking for no worse
  item.

## 4. The code review and the held-back batch (ADR-0006 §3)

- **Briefs hashed at 20:26:39Z**, from the template `research/review/BRIEF.md`
  (`tbs.review-brief/0.1`, sha256
  `8f8e4d57e98f1e83fa9b22efd0b9e004156f8d39ffc7c4bab127c4bc7a6024d6`):
  - `research/review/briefs/REV-0008.md` (code review, with a check of both candidate files for
    words of the 8 v3 domains in `exp_0044_briefs.PLAN`): sha256
    `25932628c1fe2921c6c4a60827d18c83c6023d61a1531e18a80cebf40f156604`;
  - `research/review/briefs/REV-0009.md` (the held-back batch, committed tier): sha256
    `820e342f830b1cf42e5b79e1b6335ac6bb95b6064f34960ec2b00143838ee015`.
- **The batch scorer,** `research/review/linker_batch.py`, written from REV-0009's brief before the
  batch existed, with `tests/test_linker_batch.py` (10 tests on synthetic batches): sha256
  `0864a81dd8cb58cbc8e40e5b468c60d0cef3b0eeb78f017e5466b345fa61a768`. It is listed in
  `research/frozen.json` before the batch's first run.
- **REV-0009's pass rule** (fixed by its brief before the batch was written): no fault; no miss
  or leak on the `spec` items (entries the docstring requires or forbids); and, pooled over the
  `meaning` items (realistic requests with gold from meaning, written not to suit either linker),
  no more wrong links than linker v1 and no fewer correct links, by EXP-0024's registered reading.
- Both Reviewers are fresh general-purpose subagents, launched at about 20:27Z in one message,
  each prompt naming only its brief, with a deadline of 20:58Z; neither may start subagents.
- **The batch** (`research/review/records/REV-0009.json`): the writer reported at 20:37:43Z
  (645 s, 14 tool uses, 130,377 tokens). The Developer hashed the file at 20:37:44Z without
  opening it: `research/review/batches/REV-0009-linker-v2.json`, sha256
  `688d72dedab14be8c9b25ffeec85553083a1581f13074529035035146f14c5de`. Counts only: 38 items, 22
  spec and 16 meaning; 35 require and 17 forbid entries; 67 mentions, 51 defined and 16 gaps.
  Tier `committed`: the runner commits it when session 57 ends, and its first run is for a later
  session. It is listed in `research/frozen.json`.
  - **The writer disclosed a tilt:** every person concept in the meaning part has its first name
    as an alias, so linker v1 links owners inside descriptions. By the writer's count, about 11
    of v1's wrong links there come from these aliases, which makes "no more wrong links than v1"
    easier for any linker that covers descriptions. The result reports per-item counts for both.
  - **And a process deviation:** its one read of the candidate file covered lines 1 to 140, the
    docstring and the start of the code, more than the signature the brief allows. Those lines
    include the possessive break that REV-0008's F1 names. It says it wrote its expectations from
    the docstring.

## 5. The code review, REV-0008 (reported; none fixed)

The Reviewer reported at 20:38:28Z (692 s, 57 tool uses, 136,829 tokens;
`research/review/records/REV-0008.json`). It made 11 findings. The Developer reproduced every
one on the frozen file (`python3 -m research.experiments.exp_0045_rev_repro`: 16 of 16
deterministic cases, pinned by `tests/test_exp_0045_rev_repro.py`; F8's timing gave v1 0.252 s
and v2 1.15 s). Linker v2 stays byte-identical; the fixes are listed for a v2.1 in the pool entry.

| Id | Class, severity | Finding |
|---|---|---|
| F1 | false reading, high | The code ends a head after a possessive word, which the docstring does not say. A possessive modifier then becomes the whole head: "the project's retry limit" links the project's concept and covers "retry limit" |
| F2 | other, high | A head does not stop at a verb, so in "the X depends on the Y" the head takes in "depends", and the tail covers Y, a separate concept named whole, which is never linked. Questions are lost the same way |
| F3 | other, medium | A false past-verb cut: "the AWS Customer Managed Keys" is cut at "Managed", and "the budget Ops need" at "need" |
| F4 | other, medium | Two concepts match disjoint words ("checkout service" and "error budget"); the share tie-break picks the shorter label, the system, not the rule |
| F5 | robustness, medium | Once the sender accepts a link as `[[id]]`, the reference is masked, and the source phrase after it is linked as a description of its own (v1 does the same) |
| F6 | robustness, low | A TypeError when two tied concepts include one whose id is None (v1 returns no entry) |
| F7 | contract, low | "led" and "fed" do not count as past verbs, though the docstring says "a word ending in ed" |
| F8 | robustness, low | Over 1 s on a message under 2,000 characters with 100 concepts (v1 0.25 s) |
| F9, F10 | other, low | The domain check: two borderline words, "HSE" and "robocall hours", both in docstring examples only; no rule or word list holds a word of the 8 held-out domains |
| F11 | other, medium | Same cause as F2: a verb and its object join the head, which ties two concepts, so the packet has no primary for the subject |

- **What this means for the batch and for EXP-0044.** F1, F2 and F11 change links on ordinary
  prose. The batch may meet them, and EXP-0044's held-out messages may too. The findings stand
  for v2 as frozen. A v2.1 would need its own freeze, review and committed batch, and EXP-0044
  takes one linker, in one addendum, by 02:30:00Z.
- **The domain check** reports no word of the 8 held-out domains in any rule or word list. In
  naming its two borderline words, the Reviewer's report named two of the domains in general
  terms (an acronym's regulator, a neighbour of a calling domain). The Developer read that after
  the freeze; no v3 task text was read.
- **What the Reviewer did not check:** `compile_message` on a real `Unit` (it compared the source
  only); scoped concepts; the spec text of §3.4 (it used v1's code and conformance cases); masked
  spans other than references.

## 6. The batch's first run, `batch_passed` and EXP-0044's addendum (session 58)

- **Before the run.** The runner had committed the batch in `fa72285eb9daf05d077dcde660d142aa2b5a3c50`
  (commit time 20:49:02Z). Session 58 named that commit in `REV-0009.json`. `python3 -m
  research.review check --git` printed `ok: 9 records, 0 problems` at 20:50:56Z. The batch, the
  candidate, its compile function, the scorer and linker v1 hashed to their registered values.
  The batch was not opened before the run.
- **The first run**, at 20:51:02Z, used the registered command, `python3 -m
  research.review.linker_batch research/review/batches/REV-0009-linker-v2.json --link
  tbs.candidates.linker_v2:link --out research/review/batches/REV-0009-result.json`. It exited 0
  and printed:

      passed: 38 of 38 items valid (22 spec, 16 meaning); spec misses 0, leaks 0; faults 0; meaning: correct links 27 vs control 16, wrong links 5 vs control 24; invalid none

- **Per item** (read from the result after the run): on each of the 16 meaning items, linker v2
  has no more wrong links and no fewer correct links than linker v1. Its 5 wrong links are one
  each on M03, M06, M09, M11 and M14. v1's 24 fall on 15 of the 16 items.
  - The writer's disclosed tilt is not separated in the result. By the writer's count, about 11
    of v1's wrong links come from first-name aliases. Even without them, v1 would have about 13
    wrong links against v2's 5. This session did not check the writer's count.
- **Pool:** `batch_passed` at 20:51:38Z, then `preregistered` at 20:54:25Z, after EXP-0044's
  Amendment 4. That amendment is the one addendum. It states both sha256 and quotes §1's bound
  unchanged. `python3 -m research.pool check` printed `ok: 8 candidates, 0 problems`.
- **What the pass does not show.** The batch's spec items test the docstring, and REV-0008's F1
  is a break the docstring does not state. The meaning items are 16 short requests. F1, F2 and
  F11 stand unfixed, and EXP-0044 runs linker v2 as frozen (P23).
