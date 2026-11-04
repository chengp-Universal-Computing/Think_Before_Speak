# Review of `research/experiments/EXP-0044/analysis_plan.md` (runner session 55, fresh Reviewer)

Started 19:01Z on 2026-11-04. Brief: `research/experiments/EXP-0044/plan_review_brief.md`.
Nothing under `orchestrator/state/cc_v3/` or `research/benchmarks/cross_context_v3/` was read. No
model calls, harness, gates or subagents; no tracked file edited. Line numbers are the plan's.

Findings are added in the order found; ids are kept.

**Index (by brief question).** Departures from ADR-0006 §3/§11: P1, P14. Decision rules not
computable or open to judgment: P2, P3, P13, P15, P16, P17, P18, P19. Import conflicts and gaps:
P4, P5, P11, P12, P19, P20 (P10 withdrawn). Blindness and leak paths: P6, P7, P8, P9, P21, P22,
P23. Clock and cap: P14 (cap feasible, about USD 6.4; clock not, without a cut-off). High: P1,
P3, P6, P8, P13, P14, P22. Finished 19:15Z.

## P1 (high) §6 Q9 condition 4: the ADR's rule is on packets; the plan's is on haiku's artifacts

- **Rests on:** ADR-0006 §3, "Its packets must stay within the size bound, and must keep out no
  fewer superseded or distractor values." Plan lines 101-103: "haiku's arm 3S2 artifacts keep out
  no fewer superseded or distractor values than its arm 3S artifacts".
- **Problem:** the ADR's subject for both clauses is "its packets". The plan moves condition 4
  from the packet (deterministic, receiver-free) to receiver artifacts, without saying it departs
  or why. It is a departure in the deciding rule.
- **Amendment:** either (a) decide condition 4 on the packets: per task, the forbidden checks
  whose `any_of` patterns match the rendered 3S2 packet, pooled over tasks, must be no more than
  for the 3S packet over the same workspace (`work_order.first_match`, as `exp_0024_runs.carried`
  does for required checks); report the artifact count beside it; or (b) keep the artifact count and list
  it as a dated departure from ADR-0006 §3 with its reason.

## P2 (medium) §6 Q9 condition 4: a raw count, with no registered code and no rule for errors or missing rows

- **Rests on:** plan line 102, "the count of forbidden checks not matched, pooled over tasks and
  repeats, as in EXP-0034's table". EXP-0034's record (preregistration, lines 1094-1097) says
  those counts "were computed ... by a `python3 -c` ... They are not in either analysis file."
  `exp_0024_report.by_arm_level` counts over non-error rows only (`ok`).
- **Problem:** (1) there is no registered function to import; the EXP-0044 analysis must write
  one, and the plan does not fix its inputs. (2) A raw count over non-error rows falls when an arm
  has more errored rows (P2 of EXP-0034: a row still in error "is left out and counted"), so one
  receiver error can fail or pass condition 4 by itself. (3) The plan does not say how a
  missing-material row (EXP-0034 P4, "scored as every required check failed"; `exp_0034.py`
  lines 153-155 score it "on an empty artifact", which keeps out every forbidden value) counts for
  forbidden checks: as kept out, failed, or left out. (4) It is not said whether the gold
  `keep`/`drop` applies to forbidden checks (EXP-0034's success uses only required ones).
- **Amendment:** compare over the (task, repeat) pairs where both arms have a called, non-error
  row; state that missing-material rows are left out of condition 4 (they are symmetric for 3S
  and 3S2, which share the sender); all forbidden checks count (no gold filter); use `at_least`
  on the count difference (3S2 minus 3S at least 0). Name the function in the registered code.

## P3 (high) §6 Q9 condition 3: the size bound's measurement is left to a later addendum

- **Rests on:** plan lines 98-100, "the size bound fixed in linker v2's record ... The addendum
  restates it, with how it is measured on these packets". ADR-0006 §3: "better only if the
  carried count rises without a larger packet beyond a bound ... The bound is fixed before the
  first measurement."
- **Problem:** the hashed plan does not fix the unit (rendered characters, words, tokens or
  concepts), the aggregation (every packet, pooled sum, mean ratio), or the comparison (absolute,
  or relative to the 3S packet over the same workspace). That choice is made later by a session
  that has seen linker v2's development measurements, so condition 3 is not computable from this
  plan and leaves judgment open. Nor does it say what happens if linker v2's record fixes no bound,
  or a bound that cannot be computed on v3 packets (for example one tied to EXP-0024 Q4's labels).
- **Amendment:** fix now: "rendered 0.2 markdown characters (`len` of the text the receiver
  gets after the message), per task, for 3S2 against 3S over the same sender workspace; condition
  3 holds if the bound in linker v2's record, applied in its own form (per packet or pooled), holds
  on all 8 pairs (per packet) or on the pooled sums (pooled). If the record has no bound fixed
  before linker v2's first measurement, condition 3 fails." The addendum may only quote the bound,
  not choose how it is measured.

## P4 (medium) §7 order: the dev run is both before and after the driver's registration and the addendum

- **Rests on:** step 3, the driver "tested on synthetic rows and the dev run ... and registered ...
  before any held-out call"; step 5, "the dev run and a pipeline review"; §3 lines 68-70, v2's
  arms run only if the addendum comes "before any v3 model call".
- **Problem:** a dev run inside step 3 comes before step 4's addendum. Dev receiver calls are v3
  model calls, so either the dev v2 arms (3L2, 3S2) run before the addendum, against §3, or the
  dev run has no v2 arms and the 28 calls in §7's table are wrong and the v2 pipeline is never
  checked on dev material. Running it twice is not in the table.
- **Amendment:** one dev run, after the addendum (or the dated no-v2 note): order 3 = driver and
  analysis code written and tested on synthetic rows; 4 = addendum; 5 = dev run and pipeline
  review; 5a = the driver and analysis code registered by sha256 (after any dev fix), before step
  6. If the v2 arms will not run, the dev run has 5 arms and 20 calls.

## P5 (medium) §7 order and §8: validity checks on senders and writers come before the senders and writers run

- **Rests on:** step 6, "the validity checks (§8)", before step 7, "the held-out senders and
  writers"; §8 lines 181-183, arm 3S's "workspace acceptance, concept counts and carried share"
  and arm 5's "acceptance and word counts are recorded per task". (Inherited from EXP-0034 P14's
  order, items 5 and 6.)
- **Problem:** those records cannot exist at step 6.
- **Amendment:** split §8: the task check, oracle/null and arm 2/arm 3 checks at step 6; the 3S,
  3S2 and arm 5 records after step 7 and before step 8.

## P6 (high) §2: repository-wide searches return held-out text; the commonest leak path is not closed

- **Rests on:** plan lines 37-41, "No session reads a v3 task's text before the registered run
  ... A session that reads a v3 task early records it". Per-task files and `heldout.json` are
  committed under `research/benchmarks/cross_context_v3/`, so they are in every later session's
  tree while linker v2 is built (tasks are frozen *before* linker v2, ADR-0006 §3).
- **Problem:** a Grep or Explore search over `research/` returns matching lines of committed task
  files. This review's own search for "kept out" over `research/` returned lines of
  `cross_context_v2/heldout.json` and `tasks/H18.json`. A linker v2 Developer searching for
  "threshold" or "alias" would see v3 text without meaning to, and may not notice it to record it.
  The orchestrator copy is git-ignored, so ripgrep skips it by default; the committed copy is not.
- **Amendment:** (1) before the first freeze, commit `research/benchmarks/cross_context_v3/.ignore`
  holding `*` (ripgrep, and so Grep, skips the folder by default; it is not a task file, so the
  per-task hashes are unaffected); (2) every session until the gold verdicts states in its handoff
  that its searches excluded the folder; (3) linker v2's freeze record states it, beside "has
  read no v3 task".

## P7 (medium) §2: the authors' replies carry check content into session 55 and its handoff

- **Rests on:** the frozen brief (e.g. `author_brief_H31.md` line 14): "reply with a short summary:
  the counts, and any check you are unsure of." EXP-0034's Amendment 2 records that the Developer
  "had seen ... its author's notes on the checks it was unsure of", and Amendment 3 came from
  three authors' replies. Plan line 37-38 lists what counts as task text: "context, workspace,
  message, work order, referents, checks and reference artifact"; the replies are not in it.
- **Problem:** the replies reach session 55's context through the Agent tool. If any part is
  copied into the record, the handoff or a commit, a later linker v2 Developer reads held-out
  check content, and the plan would not count it as an early reading.
- **Amendment:** count the authors' replies as held-out text: kept only in a git-ignored file,
  never quoted in the record, handoff or commit message (counts and accepted/rejected only), and
  linker v2's freeze record states its Developer read no reply. A generic issue an author raises
  may be recorded only as EXP-0034's Amendment 3 was, without task text.

## P8 (high; raised from medium at 19:12Z) §2: checker issue lines quote task text, and the freeze script prints them for authors still at work

- **Rests on:** plan line 39-40, "tasks are seen only through the checker's output and counts".
  `exp_0044_freeze.main` inspects **every** planned task on each run (`rows = [inspect(tid, src)
  for tid in planned]`, line 93), even with `--write --only ID`, and prints `issue: {i}` for each
  non-accepted file (lines 99-100). The issue lines quote task text: `work_order.py` lines
  163-164 print `evidence not in thread: {s!r}` (verbatim evidence strings), and
  `cross_context.py` quotes concept ids, referent ids, item names, matched placeholders and
  relation targets (lines 231, 236, 266-267, 329-344).
- **Problem:** the authors are told to "write a first complete version early, run the checker,
  and fix what it reports" (brief line 13), so unaccepted drafts exist while others report. Each
  time session 55 freezes a finished task, it is shown the issue lines, including verbatim
  evidence strings, of every draft in progress.
- **Amendment:** before the next run of `exp_0044_freeze`, change it (it is untracked and not
  frozen) to print only the state and the number of issues for a non-accepted task, never the
  issue text, and to inspect only the `--only` ids when given; the plan's "checker's output"
  becomes "the checker's accept/reject state and counts". Any issue text already seen is recorded
  as an early reading of that task (plan line 41).

## P9 (medium) §2 and §7: a relaunched author can deliver after linker v2's freeze

- **Rests on:** plan lines 35-36, "The tasks are frozen before linker v2 is frozen ... Linker v2's
  freeze record states `heldout.json`'s sha256"; lines 42-43, a missing author is "relaunched
  once, by a later session"; `exp_0044_freeze.merge` never overwrites `heldout.json`.
- **Problem:** the plan does not say whether linker v2's freeze waits for a relaunch, or whether a
  task accepted after `heldout.json` is merged is left out. `merge` refuses to rebuild, so a late
  task cannot join without a second file, which the plan does not name.
- **Amendment:** fix a merge time (for example, the end of the first implementation session, or
  a stated clock time). Tasks accepted after it are left out and recorded; linker v2 may be
  frozen only after the merge, and its record states the merged hash and task count.

## P10 (withdrawn) §3 lines 62-65: the task check and the work order

- **Withdrawn by the Reviewer.** The plan's claim holds: `cross_context.py` line 273 tests the
  message, and `validate_task_checks` (line 192) applies `work_order.py` lines 169-170, "work order
  gives this value away". The G0 frame is fixed text. No amendment.

## P11 (medium) §11 and §3: importing EXP-0034's P6 pins unchanged ties v3 to Q4's files, and four pinned files are not in the frozen registry

- **Rests on:** plan line 11-12 ("They apply unchanged") and lines 66-67; EXP-0034 Amendment 2
  item 6 pins `tbs/model_elicitor.py`, `tbs/elicitation.py` and `elicitation_det_v2.py` for Q4,
  and `exp_0034.pin_problems` refuses every call if any pin differs. `research/frozen.json` lists
  `tbs/linker.py` and `exp_0024_analysis.py` but not `tbs/packet02.py`, `tbs/resolver.py`,
  `tbs/canonical.py` or `research/benchmarks/paired_handoff.py`. (All ten still match their pins
  at about 19:07Z: `orchestrator/state/s55_planrev_hash.txt`.)
- **Problem:** Q4 is not run, but a Cycle 4 change to `tbs/elicitation.py` (a product file ADR-0006
  §5 and §7 may touch) would stop the v3 driver if it reuses the pin list. And nothing protects
  `packet02.py`, `resolver.py`, `canonical.py` or `paired_handoff.py` until the v3 receivers run
  (ADR-0006's owner decision 10 carries "`packet02.load` accepting a non-object `attributes`
  value", and §7 plans regression fixes).
- **Amendment:** for EXP-0044, the pins are EXP-0034's P6 list minus Q4's three files, plus
  linker v2 at the addendum's hash; add the four unregistered files to `research/frozen.json` (or
  state that no Cycle 4 change may touch them before the analysis), and say so in the handoff.

## P12 (medium) §3 and §7: how the registered driver pins linker v2 is not said

- **Rests on:** EXP-0034 P6, "The driver checks these hashes before any call, and refuses to run
  if one differs"; plan step 3 registers the driver before step 4's addendum states linker v2's
  sha256; lines 68-69, "at `batch_passed`". `research/pool.py` LADDER: `batch_passed` then
  `preregistered`.
- **Problem:** (1) the driver's hash cannot contain linker v2's hash if it is registered first,
  so either it reads the hash from somewhere unregistered, or it must be re-registered. (2) "at
  `batch_passed`" is false once the addendum lets the pool record `preregistered`, so a literal
  check would refuse the v2 arms after the step it requires.
- **Amendment:** the driver reads the expected hash from the addendum's committed entry (for
  example the pool entry at `preregistered`, citing the EXP-0044 record), and refuses the v2
  arms unless linker v2's file has that hash and its history contains `batch_passed` at it.
  Write "has reached `batch_passed`" for "is at".

## P13 (high) §6 Q9 condition 1: with `at_least`, "at least `EPS`" passes a tie

- **Rests on:** plan line 92, "`exp_0024_analysis.at_least` and `EPS = 1e-9` for every
  threshold", and line 96, "greater than arm 3S's (the difference is at least `EPS`)".
  `exp_0024_analysis.at_least(x, bound)` is `x >= bound - EPS`.
- **Problem:** `at_least(diff, EPS)` is `diff >= 0`, so equal pooled success counts as
  "greater", against the plan's own "greater than" and ADR-0006 §3's "beats". A tie is plausible
  here: linker v2 replaces only the linker, so on some tasks the 3S2 and 3S packets may be
  byte-identical and differ only by receiver noise.
- **Amendment:** condition 1 holds iff `not at_least(success_3S, success_3S2)`, that is
  `success_3S2 - success_3S > EPS`; a difference within `EPS` is "not better". Also report, not
  deciding, the number of tasks whose 3S2 and 3S packets are byte-identical, and Q9's conditions
  1 and 2 on the tasks where they differ.

## P14 (high) §7 time limits: they depart from ADR-0006 §11, and the v2 path is not feasible as ordered without a cut-off

- **Rests on:** plan lines 169-171, "The held-out model calls must finish by 05:10:58Z", cited as
  "ADR-0006 §2 and §11". ADR-0006 §11 puts "`cross_context_v3`'s senders, receivers and
  registered analysis" in testing_verification (to 03:30:10Z), and 05:10:58Z is the final report's
  draft deadline in self_improvement, which also holds the freeze's release checks, the §9 rerun
  and the §4 comparison table (priorities 1 to 3; v3 is priority 7). ADR-0006 §3: linker v2's
  batch "is committed in one session and run in a later one", so it can pass no earlier than
  testing_verification (from 01:27:46Z).
- **Problem:** (1) a departure from §11 that the plan presents as following it. (2) If held-out
  calls end near 05:10:58Z, v3 cannot be in the final report's draft or the §4 table. (3) After
  linker v2 passes (at best about 01:30Z to 02:30Z), steps 4 to 10 need the addendum, the dev run
  and its review, a fresh Reviewer of the driver and analysis code, registration before
  03:30:10Z, the validity checks, senders and writers, the gold check with a session's
  kept/dropped reading, and the receivers. No time is fixed after which v3 drops the v2 arms
  rather than waiting.
- **Amendment:** (a) state the departure with its reason, or keep the held-out calls inside
  testing_verification; (b) fix a cut-off (for example 02:30Z): if the addendum is not recorded by
  then, the dated no-v2 note is written and v3 runs without 3L2 and 3S2; (c) the driver and
  analysis code are written, reviewed and registered during implementation with the v2 arms
  switchable, so step 3 does not wait for linker v2. Cost is not the constraint: scaling
  EXP-0034's actual spend (USD 8.91 for 12 tasks: dev 0.77, senders and writers 3.16, gold 1.48,
  receivers 3.08) gives about USD 6.4 for v3 with the v2 arms, and its 288 receiver calls took
  9.5 minutes (10:18:52Z to 10:28:21Z).

## P15 (medium) §6 Q5r and Q6r: "when the v2 arms run" is not fixed to a pre-data event

- **Rests on:** plan lines 119-121, decided "on **arm 3S2** when the v2 arms run, and on **arm
  3S** otherwise"; §1 item 2, "A second replication of EXP-0034's Q1, Q5 and Q6".
- **Problem:** (1) "run" could mean the addendum exists, or that 3S2's rows exist. If the v2 arms
  start but 3S2's haiku chunk does not finish (cap, time, error), falling back to 3S would choose
  the deciding arm after data exist. (2) EXP-0034 P4 (a missing arm scored as all failed) names
  arms 3S and 5 only; §11's substitution adds arms "wherever EXP-0034 lists the arms", which may
  or may not cover P4. (3) On 3S2, Q5r and Q6r are a new test, not a replication of EXP-0034's
  Q5 and Q6 (which were on linker v1).
- **Amendment:** "Q5r and Q6r are decided on 3S2 if and only if the addendum is recorded; then,
  if 3S2's haiku rows are incomplete, Q5r and Q6r are not decided (no fallback). P4 applies to
  3S2 as to 3S (they share the sender)." Call the 3S2 versions Q5v2 and Q6v2 in §1 and the
  verdicts, and keep the 3S result as the replication, reported beside them.

## P16 (medium) §7: "no verdict on a phase that did not finish" conflicts with EXP-0034 P14's per-question rule

- **Rests on:** plan lines 151-152 and 171, "no verdict is made on a phase that did not finish";
  "A phase not finished by then is reported as not run". EXP-0034 P14: "Each question is decided
  when all its rows exist."
- **Problem:** "phase" is undefined. If the haiku receiver phase is one phase, a cap or clock stop
  during 3L2 or 3L (last in the order) would void Q9, Q1r, Q5r and Q6r, whose rows all exist.
- **Amendment:** per question: Q9 needs haiku 3S2 and 3S complete; Q1r haiku 2 and 3; Q5r haiku 2,
  the deciding 3S arm and the sender records; Q6r the deciding 3S arm, 5 and the writer records;
  Q9L haiku 3L2 and 3L; Q1s sonnet 2 and 3. All need the gold verdicts. "Phase" means these sets.

## P17 (medium) §7 order: the gold kept/dropped reading comes after per-check carried results for each linker exist

- **Rests on:** step 6/7 record arm 3S's carried share "for both linkers" (§8 lines 181-182) before
  step 8, where a check both gold runs fail "is read by the session and recorded `kept` or
  `dropped`" (EXP-0034 §6, imported).
- **Problem:** the reader can know which kept-or-dropped candidate checks 3S2 carries and 3S does
  not. Since haiku passes nearly every carried value (EXP-0034: 62 of 62), keeping or dropping
  such a check moves Q9's conditions 1 and 2. That is a judgment made with relevant data in view.
- **Amendment:** at step 6/7 record carried counts only as per-task totals by a script that prints
  no check ids; the kept/dropped reader sees the check, the gold artifacts and the reference only,
  and states that it saw no per-check carried list.

## P18 (medium) §6 Q9 condition 4 measures mentions, which a higher-recall linker will raise; the plan states no expectation

- **Rests on:** EXP-0032 lines 22-28: every forbidden failure read so far "is a **mention**", so
  v1's "forbidden values kept out" counts "measure how often an artifact mentions history, not how
  often it uses an old value." EXP-0034's table: arm 1 (message only) kept out 144 of 144, and arm
  3S, which carried 31 of 82 values, kept out 119, more than arms 2 (107), 3 (111) or 5 (80).
- **Problem:** the condition comes from ADR-0006 §3 and stays, but as measured it rewards carrying
  less. Linker v2 aims at recall, so condition 4 may fail through history mentions, not through
  mislinks. The plan's "Stated before any data" says nothing about it, and with no labeller, v3
  has no held-out mislink measure.
- **Amendment:** add to "Stated before any data": condition 4 is expected to be the binding one if
  linker v2 carries more, and it counts mentions (EXP-0032). Report beside it, not deciding, the
  forbidden failures on rows where the same item's required check passed, and add "no held-out
  mislink measure" to §10.

## P19 (low) §2 and §11: what "7 of the 8 tasks" counts, and constants in EXP-0034's code

- **Rests on:** plan lines 44-45 and 208; `exp_0034_analysis.MIN_TASKS = 10`, `BOOTSTRAP` seed 34,
  `exp_0034.ORDER = ("2", "3", "3S", "5", "3L", "1")`, `exp_0034_report.MAT_ARMS`; `compare`
  counts `tasks` as those where both arms have scored rows with at least one kept check.
- **Problem:** "7 of 8 tasks" could mean accepted files or compared tasks. The imported functions
  carry EXP-0034's constants, so "unchanged" use by import gives the wrong minimum, seed and arms.
- **Amendment:** "a verdict decides if `compare(...)['tasks'] >= 7`" for its two arms; the v3
  analysis sets its own MIN_TASKS, seed, ORDER and arm lists, with tests for 7 and 6 tasks.

## P20 (low) §11: imported amendment items that do not fit are not listed

- **Rests on:** plan line 12, "They apply unchanged ... Where this plan and that text differ,
  this plan holds."
- **Problem:** several EXP-0034 items contradict or have no object here, leaving the reader to
  decide: P18's "Linker v2 does not run: it is not built"; P20's dev-stage prompt changes (against
  §3's "unchanged" strings); P19's net ratio (needs arm 1); P12's reading of Q1s; P14's order with
  the elicitors and labeller; P6's Q4 pins (P11 above); P24's projection (USD 7.8 of 15); §8's
  labeller; Q4's "carried share for arms 3, 3L and 3S".
- **Amendment:** one list of EXP-0034 items that do not carry over (P6's Q4 part, P12 as worded,
  P14's order, P18, P19's net ratio, P20, P24, §8, Q4) and of those that carry with 3L2/3S2 added
  (P4, P9's bootstrap, P10, P16, P17, P22).

## P21 (low) §2: the domain list is readable by linker v2's Developer

- **Rests on:** `exp_0044_briefs.PLAN` names the 8 domains and artifact formats (for example H31,
  "milk-quality payments at a dairy cooperative"); plan line 40, "Linker v2 is built and measured
  only on EXP-0024's and EXP-0034's tasks."
- **Problem:** not task text, but a linker built for "descriptions ... against names and aliases"
  could gain domain vocabulary from the list.
- **Amendment:** linker v2's code review checks that its source has no word specific to the 8
  domains, and §10 states that the domains were known to the Developer.

## P22 (high) §2 and §6 Q9c: "counts" lets linker v2's Developer run linkers over the frozen v3 tasks

- **Rests on:** plan line 39-40, "tasks are seen only through the checker's output and counts";
  line 40, "Linker v2 is built and measured only on EXP-0024's and EXP-0034's tasks"; lines
  112-113, Q9c "Computed only after the addendum". The tasks are committed before linker v2 is
  frozen (line 35), and arms 3L and 3L2 over the author's workspace need no model call.
- **Problem:** nothing stops a development session from running linker v1 or a draft linker v2
  over `heldout.json` and reading carried counts or packet sizes per task. Those are "counts",
  which line 39 permits, yet they are exactly the quantity linker v2 is tuned on (ADR-0006 §3).
  Q9c's "only after the addendum" binds the registered analysis, not ad hoc runs. (No current test
  or gate globs benchmark folders, so the risk is deliberate or casual runs, not the suite.)
- **Amendment:** until the addendum, the only code that may open v3 task files is
  `exp_0044_freeze` (check, freeze, merge), `research.frozen check` and the task check; no linker,
  closure or rendering runs on them, and no counts other than `task_stats` and accept/reject are
  read. Linker v2's freeze record states that its Developer ran no code over v3 files. The v3
  driver refuses to build 3L2 or 3S2 material before the addendum's hash is committed.

## P23 (medium) §3 and §11: a second linker v2 addendum after v3 counts are seen is not ruled out

- **Rests on:** plan line 211-212, "Linker v2 joins through the addendum of §3 ... ('by an
  amendment made before P1's close')"; EXP-0034 P1: amendments are allowed until the first
  held-out reading (here the gold verdicts, step 8). Steps 6 and 7 compute 3S2's and 3L2's carried
  shares on v3 tasks before that.
- **Problem:** if the dev run or the validity checks expose a linker v2 defect, the rules allow a
  fixed linker v2 (new hash, new batch) and a new addendum before step 8, chosen with v3's
  per-task carried counts in view. That would be tuning on held-out data within the letter of P1.
- **Amendment:** one addendum only. Once it is recorded, the linker v2 hash for EXP-0044 is fixed;
  a defect found later is reported, and the v2 arms then run as frozen or are dropped by a dated
  note made before any v3 count involving linker v2 is computed, never replaced.

