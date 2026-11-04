# ADR-0006: Cycle 4 plan: a verified release candidate, the final report, and the linker bottleneck

- Status: **proposed** (runner session 53, 2026-11-04), for the owner to review. Nothing in it has
  been built yet.
- Scope: Cycle 4, the last cycle of the 48-hour run, from 18:51:46Z on 2026-11-04 to 06:51:46Z on
  2026-11-05 ("Intensive Research, Stabilization & Delivery", directive v3.0;
  `orchestrator/cycles.json` "4"). The run ends at 06:51:46Z, and no session runs past it.
- Follows ADR-0005 (Cycle 3, still proposed) and the Cycle 3 summary in `reports/CYCLE_03.md`.
- A fresh Reviewer checked the first draft (22 findings, A1 to A22). This text has them applied;
  the "Review" section at the end lists each one and how it was handled.

## Context

**What Cycle 3 established** (`reports/CYCLE_03.md`, "Cycle 3 summary"):
- **The research loop works on deterministic candidates.** Developer and Reviewer roles, the
  candidate pool, the frozen registry (156 entries) and committed-tier held-back batches all
  exist. Three committed batches ran: two rejected their candidate (checker v2 0.2, values-only
  0.1) and one passed (values 0.2). Fresh Reviewers found defects in every code, plan, harness
  and drill review, and the code reviews found them after the Developer's own tests had passed.
- **Fresh tasks (EXP-0034, 12 held-out tasks).**
  - The author's closure kept full-context success at 0.531 of the input tokens. That narrowly
    misses the registered 0.5, so Q1 is not replicated; net of the prompt overhead the ratio is
    0.42.
  - The automated sender path failed. A blind sender's workspace compiled by linker v1 (arm 3S)
    succeeded 0.378. Its packets carry 31 of the 82 counted values, and the receivers pass what
    the packets carry (haiku 62 of the 62 carried results).
  - A natural-language digest succeeded 0.982, but kept out fewer superseded or distractor values
    (80 against the closure's 111 of 144, on haiku).
- **The bottleneck is the link between the message's words and the workspace's names.** Linker v1
  linked none of H12's mentions over the sender's workspace. Over the authors' own workspaces
  (arm 3L) its packets carry 51 of the 82 counted values, against 70 with the authors' links
  (EXP-0034's carried split).
- **A smaller rendering at no measured loss.** Values 0.2 passed its committed batch (REV-0007).
  Sent to receivers (EXP-0042), it answered yes to Q7, Q7s, Q8 and Q8s. On the author packets it
  read x0.7773 (haiku) and x0.7756 (sonnet) of the control's input tokens, with no task worse.
  It is proposed for promotion, which needs the owner. REV-0006's 10 findings are unfixed (F1
  high: a line separator inside a marked key or a JSON value forges a line).
- **Reproducibility and recovery.**
  - The harness runs 41 cases: 33 match, 6 need local transcripts and 2 are not reproducible.
  - Session 53 fixed the fourth review's Q1, Q3, Q5 and Q6, each with a test and a mutant, and
    the mutation check caught 50 of 50 mutants (`research/experiments/EXP-0037/review.md`).
  - Open: R4, the loose links of W1 to W3 and W11's last one, the freeze of the captures not yet
    frozen, and Q2, Q4 and Q7, which are stated limits.
  - The recovery drill resumes from every kill point. It leaves runner defects for the owner: R1,
    R2, R4, R5, E6, E7, E9 and what remains of R3 (EXP-0038).
- **Self-improvement (EXP-0043).** Only handoff size is flagged. The delivered TBS packet was a
  median 2.8 times the delivered prose (21,283 against 7,642 characters, 9 of 9 pairs longer);
  in Cycle 2 the same sender's packet was a median 1.75 times its prose (EXP-0031). No session
  outcome is flagged, and no process change was adopted.
- **Cost.** The sessions' complete count through session 52 is 1,968,080,714 tokens (32.8% of the
  soft ceiling) and $938.38, of which Cycle 3's sessions 41 to 52 used 1,000,860,441. The ledger
  misses 56.4% of sessions 41 to 52's tokens. Experiment calls: USD 29.26 in all, USD 10.64 in
  Cycle 3.

**Constraints** (as in ADR-0005, plus what Cycle 3 added):
- Sessions do not edit `gates/`, `research/benchmarks/data/` or the trusted manifest. Re-pinning
  is a human action.
- **Runner changes are owner decisions.** Sessions do not commit, push or tag; the runner does,
  after each session ends.
- No uncontrolled recursive Claude processes. Roles inside a session are subagents, bounded by the
  session; background work stops 10 minutes after a session's last turn.
- **Files in `research/frozen.json` are never edited in place.** A new version is a new file, and
  its predecessor stays byte-identical as the control. Never rerun EXP-0042, and never re-capture
  an expected output to make a harness case pass.
- **A `promoted` pool step needs an owner approval reference.** Nothing is merged into `main`
  without the owner.
- Sessions cannot run JavaScript (no `node`; `jsc` needs an approval). No paid API credentials.

## Decision

### 1. The yardstick (unchanged)

ADR-0005 §1 stands. A result counts as **verified** only when three things hold:
1. a committed command reproduces it from committed files, and the harness has a case for it;
2. every evaluator it uses was frozen, by recorded sha256, before the data it scores was read;
3. a Reviewer who was not given the Developer's conclusions reproduced it or found no problem.

The recovery drill is outside the harness. Its evidence is its own tests and mutants (EXP-0038),
and the final report says so.

### 2. The release candidate and the final verified candidate (deliverables)

**Sessions cannot check the commit their own work becomes.** The runner commits after a session
ends, and the last session's commit and the cycle checkpoint have no session after them. So the
release candidate is defined as a commit a session can see:
- **The code freeze is at 03:30:10Z, the start of self_improvement.** The first session in that
  phase runs the release checks on HEAD as it finds it, which is the previous session's commit.
  It records that commit's SHA and the outputs in `reports/CYCLE_04.md`. **That commit is the
  release candidate.**
- **The release checks:**
  - all 5 gates, with the full suite;
  - `python3 -m research.reproduce --require-committed` with exit status 0, so no case `differs`,
    `error` or `no expected output`, and `uncommitted inputs: 0`;
  - `python3 -m research.frozen check`, `research.pool check` and `research.review check --git`;
  - the installation check (§6);
  - the drill rerun (§6).
- **After the freeze, only records, reports and release notes change.** One kind of code change is
  allowed: new harness cases (a `Case` entry and its capture) for records written after the
  freeze, such as §9's rerun. Each is followed by the harness and the gates. Every later session
  runs `git diff --name-only <release candidate> HEAD` and lists in its section every changed file
  outside `reports/`, `research/experiments/`, `research/review/records/`, `RELEASE_NOTES.md` and
  that one allowance.
- **Before the freeze** (implementation): `tbs.__version__` moves from `0.1.0` to `0.2.0rc1`, and
  the release notes (`RELEASE_NOTES.md`) are drafted. The notes say what is verified and what runs
  on draft defaults. `extension/manifest.json` stays at `0.1.0`: Chrome takes integer versions
  only (`tests/test_extension.py`), and its checklist has not been run.
- The final report names the release candidate. **Merging it into `main`, and any release tag,
  are the owner's.**

**The final verified candidate** is the release's content, component by component, each with its
evidence:
- the protocol (`tbs.packet/0.2`, the closure, the receiver's replay), verified deterministically
  on draft defaults (D1 to D8 unreviewed);
- **the rendering.** The markdown rendering stays the default unless the owner approves values
  0.2's promotion (EXP-0042). Values 0.2 ships as a named candidate. A values 0.3 ships as a named
  candidate once it reaches `batch_passed`; it gets no receiver test in Cycle 4 unless time
  allows one under its own pre-registration;
- **the linker.** Linker v1, unless linker v2 passes §3's steps. Even then, promotion is the
  owner's;
- the research champion stays `elicitation_v1` (F1 0.9388), unless a candidate beats it through
  the benchmark gate.

### 3. The demonstrated bottleneck: linker v2 (objective "Optimize demonstrated bottlenecks")

EXP-0034 located the loss: arm 3S's receivers pass what the packet carries, but the packet
carries too little.

- **Deterministic first.** The carried-value count (`exp_0024_runs.carried`, used by EXP-0034's
  plan §9 and P22) needs no model call. It counts the required checks whose patterns match a
  compiled packet's text. Linker v2 is built against it on material that has already been read:
  - EXP-0024's 10 tasks;
  - EXP-0034's 14 tasks, with their 14 sender workspaces.

  The Developer has read EXP-0034's results, its dev material, H17's check, H13's flips and the
  authors' notes, so these tasks are development data now, not a held-out test.
- **The count rewards linking everything**, because it has no size or precision term. So linker
  v2 is also measured on packet size and on mislinks, against EXP-0024 Q4's labels. It is better
  only if the carried count rises without a larger packet beyond a bound, and without more
  mislinks, than linker v1. The bound is fixed before the first measurement.
- **The candidate.** Linker v2 is a new file, with linker v1 (frozen) as its control. It aims at
  recall on descriptions such as "the paging threshold" against names and aliases, and at no links
  inside a gap's source phrase (EXP-0024 Q4: 20 misses and 8 mislinks). It is frozen and gets a
  code review. A fresh Reviewer writes its held-back batch; the batch is committed in one session
  and run in a later one.
- **A fresh test, `cross_context_v3`, only if its authors start in time.** The session in
  research_planning decides; if the 8 blind authors are not launched by 19:45Z, the test is
  dropped and recorded as not run.
  - 8 held-out tasks, with EXP-0034's template and task check unchanged. The tasks are frozen
    before linker v2 is frozen, and are not read before the registered run.
  - Arms 2, 3, 3L and 3S with linker v1, the same two arms with linker v2, and arm 5. Haiku
    decides, sonnet is second, and checker v1 is primary. Cap: USD 10.
  - Pre-registered with its analysis code, as EXP-0034 was. An addendum states linker v2's hash
    once its batch has passed, before any v3 run, as the pool's `preregistered` step needs
    (`research/pool.py`). If v2 fails its batch, v3 runs without the v2 arms, as a second
    replication of EXP-0034's Q1, Q5 and Q6.
  - **Decision rule, fixed in the pre-registration:** linker v2 is better if arm 3S with v2 beats
    arm 3S with v1 on pooled success, with no task worse by more than 0.20. Its packets must stay
    within the size bound, and must keep out no fewer superseded or distractor values. EXP-0034's
    Q5 and Q6 rules are rerun unchanged, with v2 in place of v1.
  - EXP-0034's 14 authors took about 13 to 30 minutes each and reported 2,016,269 tokens. Its
    registration, run and analysis took three sessions (42 to 44).

### 4. The final benchmark comparison (objective "Final benchmark comparison")

1. **Reproduce everything on the release candidate:** every harness case, and the champion
   benchmark through the gates (§2's release checks).
2. **One comparison table, written from committed results only.** For each line of evidence, the
   table gives the TBS arm, the natural-language arm, the numbers, the registered verdict and the
   harness case that reproduces it. The lines are:
   - EXP-0024 (Q1 and Q2);
   - EXP-0034 (Q1, Q5 and Q6);
   - EXP-0042 (Q7 and Q8);
   - the handoff comparisons EXP-0022, EXP-0031, EXP-0043 and Cycle 4's rerun (§9);
   - and `cross_context_v3`, if §3's fresh test runs.

   A line without a matching harness case is marked unverified. EXP-0022 has none, and EXP-0031's
   and EXP-0043's main results are not reproducible.

### 5. Search for semantic fidelity failures (objective)

A fidelity failure is a receiver reading a value the sender's concepts do not state, or a
rendering that drops or forges meaning. The search goes in three steps, cheapest first:
1. **Recorded data, no model calls.** Arm 3S's wrong values in EXP-0034 are 16 of 120
   defined-referent outcomes on each receiver. Read each one against the packet and the context,
   with a blind second reader, and class it: a guess, a copied distractor, a superseded value, or
   a checker miss.
2. **Deterministic properties of the renderings.** For each rendering, the fields it keeps are
   listed before the properties first run; a values rendering drops packet metadata by design.
   Over seeded 0.2 packets, including REV-0006's inputs (line separators, format characters,
   reserved keys), two properties are checked:
   - every value of a kept field appears in the rendering;
   - no rendered line reads as a field or heading of another concept.

   These are pool tests for **values 0.3**, the new file that answers REV-0006 (F1 first), with
   values 0.2 as its control. Values 0.3 then gets a code review and a committed held-back batch,
   as values 0.2 did.
3. **A held-back adversarial batch against the release pipeline** (compile, render, load), written
   by a fresh Reviewer and run in a later session.

### 6. Installation, browser compatibility and recovery (objectives; "installation guide")

- **The installation guide, `docs/INSTALL.md`:**
  - Python 3.11+, standard library only;
  - the `python3 -m tbs` commands, the tests and the gates;
  - the extension's unpacked install, from `extension/INSTALL.md`;
  - a runbook for the owner's SIGKILL drill: a stub agent, a short `cycle_hours` and a temporary
    repository, run outside any session.

  The README's status line ("Cycle 1 prototype") is updated.
- **The installation check** is a committed script with tests. It exports the release candidate
  with `git archive` into a temporary folder. There it runs the guide's `python3 -m tbs` commands
  and the test suite, and compares the outputs with the guide.
  - It does not run the SIGKILL runbook (`python3 -m orchestrator run` refuses to start inside a
    session) or the manual extension install.
  - An export has no `.git`, so the secrets and file-size gates would check no files there. The
    check says so, rather than reporting them as passed, and names any test that needs git
    history.
  - Its own unit tests use stub commands, so the suite does not run inside itself.
- **Browser compatibility cannot be verified by a session.** No JavaScript has been parsed or run.
  Sessions keep the static checks (`tests/test_extension.py`). The owner runs
  `extension/INSTALL.md`'s checklist in Chrome, or allows a local engine for
  `tests/js/det_v2p_parity.js`. The release notes say the extension is unverified.
- **Recovery.** The drill (EXP-0038) is rerun on the release candidate, as one of §2's checks; the
  runner code is unchanged.

### 7. Fix regressions and known defects (objective "Fix regressions")

- **A regression** is a harness case that leaves `match`, a failing gate or test, or a frozen hash
  that changes. Each session starts with `python3 -m research.reproduce --require-committed`, as
  in Cycle 3, and fixes a regression before anything else.
- **Known defects, each fixed with a test and a mutant:** R4 (a sandboxed driver may change other
  files of its copy), the loose links of W1 to W3 and W11's last one (EXP-0027/mutations' row),
  and the freeze of the captures not yet frozen. Q2, Q4 and Q7 stay stated limits.
- **One mutation run on the final harness code**, in testing_verification, before the freeze. A
  harness case added after the freeze (§2's allowance) reruns it.
- **Not fixed by sessions:** the runner defects (owner), and `packet02.load` accepting a
  non-object `attributes` value. `tbs/packet02.py` is pinned by EXP-0034, so that fix is the
  owner's call; the release notes list it.

### 8. Negative results and limitations: `reports/FINAL_RESEARCH_REPORT.md` (objective; deliverable)

- **Written in two steps, each checked.**
  - Cycles 1 to 3 are final now, so their part is written in implementation. A fresh
    fact-checker checks it in testing_verification.
  - **A script checks its token and cost figures.** `research/experiments/summary_numbers.py`
    holds Cycle 1's claims only, so this is a new claims list or script, written and tested
    before the freeze.
  - Cycle 4's results are added in self_improvement. **The full draft is due by 05:10:58Z** (the
    end of self_improvement), because the last session may get as little as 10 minutes
    (`orchestrator/runner.py`, `min_session_minutes`). git_checkpoint and report_next_cycle
    finish its check by a fresh fact-checker.
- **Contents:**
  - the question;
  - what TBS is;
  - what was verified, each item with its reproduction case;
  - every negative and null result;
  - the limitations;
  - the costs;
  - the owner decisions;
  - how to reproduce.

  It keeps **verified improvements apart from unproven hypotheses**, as the directive requires.
- **Negative and null results it must state**, at least:
  - form had no effect at matched length (H-0001, EXP-0024 Q2);
  - EXP-0034's Q1 missed on tokens, and Q5 and Q6 failed;
  - checker v2 0.2, forbidden-use 0.1 and values-only 0.1 were rejected on their batches;
  - compact is not the smallest rendering;
  - no measured improvement in the sessions' own handoffs (EXP-0022, EXP-0031, EXP-0043). The TBS
    packets grew from 1.07 times the same sender's prose in Cycle 1 (EXP-0022) to 1.75 in Cycle 2
    (EXP-0031). In Cycle 3 the delivered packet was a median 2.8 times the delivered prose
    (EXP-0043);
  - EXP-0031's and EXP-0043's main results are not reproducible.
- **Limitations it must state:**
  - every author, labeller, sender and receiver was a Claude model;
  - pilots of 8 and 12 tasks;
  - draft protocol defaults;
  - no JavaScript run;
  - observational, alternating handoff modes;
  - a ledger that misses more than half of the tokens (56.4% of sessions 41 to 52's, 58.3% of
    sessions 25 to 40's).
- **`reports/CYCLE_04.md` covers directive §5's ten items.** The runner's block gives the
  timestamps, active and paused time, and the commits and push confirmation (items 1 to 3). The
  summary gives the features, tests, experiments, verified improvements, failed hypotheses and
  token use (items 4 to 9). Item 10, "next-cycle priorities", becomes the work that remains after
  the run.

### 9. Self-improvement in Cycle 4 (directive rule 5)

- Rerun the EXP-0031 instrument, unchanged, on Cycle 4's sessions. It is registered at the start of
  self_improvement, before any metric is computed.
- Copy the last sender's two handoff files, with their sha256, when it runs (EXP-0043's practice),
  and add a c3-last style case so the last pair is reproducible (§2's allowance).
- Without seeded random modes and a TBS size cap (owner options), the result stays descriptive,
  and no process change is adopted on it.

### 10. Preserve the research records (directive, "Preserve all research records")

Some evidence lives only in git-ignored files: the runner's session records and run state,
`orchestrator/state/handoff.*`, and this machine's transcripts. Six harness cases need the
transcripts, and EXP-0031's and EXP-0043's main results were lost when handoff files were
overwritten.
- A committed manifest lists each such file the results rest on: its path, size and sha256, and
  no content. `orchestrator/token_ledger/cost_state_audit.json` already does this for the
  transcripts.
- The hashed copies of the last handoff pair are committed (§9).
- Nothing private is committed (CLAUDE.md, hygiene).

### 11. Order of work

The last cycle has no next cycle to fix a late defect. So the deliverables come first, and the
release candidate's code is frozen at 03:30:10Z.

| Phase (Cycle 4 clock) | Work |
|---|---|
| research_planning (18:51:46Z to 20:03:46Z) | Owner input. The start check. Go or no-go for `cross_context_v3`: if go, pre-register it and launch its 8 blind authors by 19:45Z. |
| implementation (to 01:27:46Z) | The known harness defects (§7). Linker v2 (§3): built against the carried count with its size and mislink terms, frozen, reviewed, and its batch committed. Values 0.3 (§5): built, frozen, reviewed, and its batch committed. `docs/INSTALL.md` and the installation check (§6). The fidelity properties (§5, step 2). The final report's Cycles 1 to 3 part and its figures check (§8). The version and the release-notes draft (§2). The records manifest (§10). |
| testing_verification (to 03:30:10Z) | Committed batches run. `cross_context_v3`'s senders, receivers and registered analysis, if it was registered. The wrong-value review with a blind second reader (§5, step 1). The fact-check of the final report's first part. One mutation run on the final harness code (§7). |
| self_improvement (03:30:10Z to 05:10:58Z) | The freeze at the start, and the release checks on HEAD, recorded with its SHA (§2). The EXP-0031 instrument on Cycle 4 (§9). The final comparison table (§4). The release notes. The final report's full draft, by 05:10:58Z. |
| git_checkpoint (to 05:39:46Z), report_next_cycle (to 06:51:46Z) | `reports/CYCLE_04.md`'s summary, written once and checked. The final report's fact-check and fixes. `git diff --name-only <release candidate> HEAD`, listed. No session runs past 06:51:46Z. |

**If time runs short, priorities in order:**
1. The release checks, `docs/INSTALL.md` and its check (§2, §6).
2. `reports/FINAL_RESEARCH_REPORT.md` and `reports/CYCLE_04.md` (§8).
3. The self-improvement rerun (§9) and the final comparison table (§4).
4. Regressions, the known harness defects (§7) and the records manifest (§10).
5. The fidelity search, steps 1 and 2, with values 0.3's build, review and batch (§5).
6. Linker v2 against the carried count (§3).
7. `cross_context_v3` (§3) and the release-pipeline batch (§5, step 3).

## Not in Cycle 4

- Editing frozen files in place, rerunning EXP-0042, or re-capturing an expected output to make a
  case pass.
- Changes to `gates/`, `research/benchmarks/data/` or the manifest, or runner changes, without the
  owner.
- Promotion on favourable model judgments alone, a `promoted` step without an owner approval
  reference, or a merge into `main`.
- Sessions past the run's end at 06:51:46Z, paid credentials, or nested runners.

## Owner decisions this plan needs

The earlier lists stay open: Cycle 1's items 1 to 7, Cycle 2's items 1 to 9, and ADR-0005's
items 1 to 7, as `reports/CYCLE_03.md`'s "Owner decisions pending" carries them. This plan adds or
sharpens:
1. **The plans.** Approve or adjust ADR-0004, ADR-0005 and this ADR (all proposed).
2. **Promotions:** values 0.2 (EXP-0042), or values 0.3 later; and linker v2 if it passes §3's
   steps.
3. **The release.** Merging the release candidate into `main`, and a release tag.
4. **The final push.** Runner defect E9 means a push that fails at the end of the run is never
   retried, and no session follows it. After the run, check the remote against `CYCLE_04.md`'s
   "pushed and read back" line.
5. **Handoff measurement and the ledger:** the ledger fix (Cycle 1 item 7), seeded random handoff
   modes and a TBS size cap.
6. **Runner defects** (EXP-0038): R1, R2, R4, R5, E6, E7, E9 and what remains of R3. Also, a
   SIGKILL drill outside any session (§6's runbook).
7. **The gates:** pin the frozen registry and adopt or reject the evaluator rule (ADR-0005 §3).
8. **JavaScript:** allow a local engine, or run the extension checklist. Browser compatibility
   depends on it.
9. **The spec:** settle D1 to D8 and the draft choices, or confirm the draft defaults.
10. **Carried from Cycle 3:** checker v2 0.3's batch rule, the pool's second-score step, and
    `packet02.load` accepting a non-object `attributes` value.

`cross_context_v3`'s go or no-go is not an owner decision: the research_planning session makes it
by 19:45Z (§3).

## Risks

- **Time.** Cycle 3 ran at least 13 sessions (41 to 53) in its twelve hours, each limited to 90
  minutes. A candidate's path from built to batch run took two sessions (values 0.2: sessions 47
  and 48), and EXP-0034's registration, run and analysis took three. §11's priorities say what to
  drop.
- **No later cycle.** A defect found after the freeze is recorded in the final report, not fixed.
- **The last session may be short** (as little as 10 minutes), so the final report's draft is due
  by 05:10:58Z (§8).
- **Reviewer independence is partial.** The Developer and the Reviewers share a model family.
- **`cross_context_v3` is small** (8 tasks). Its verdicts are a pilot, like EXP-0024's.
- **The ledger.** The runner's ceiling check reads a ledger that under-counts. At Cycle 3's pace
  (about 1.0B complete tokens per cycle), the complete count would reach about 3.0B, under the 6B
  soft ceiling.

## Consequences

- If adopted, Cycle 4 ends with a named release-candidate commit whose every verified result has a
  reproduction case. It also leaves an installation guide checked from a clean export, and a final
  report that states the negative results beside the positive ones.
- The owner decides promotion, the merge into `main`, and the runner changes.

## Review (runner session 53, 2026-11-04)

A fresh Reviewer (a general-purpose subagent, from about 17:06Z, 760 s, 187,575 tokens, 95 tool
uses; the ledger misses them) checked the first draft. It was given only the draft, the rules, the
directive, ADR-0005 and the records, with four questions: the Context's claims, feasibility against
the code, rule conflicts, and internal consistency. It found **22 findings: 1 high, 11 medium and
10 low**. It ran no harness, tests, gates or model calls. It used one read-only subagent of its own
to look up figures, and it re-read each line it cites. Its findings file is
`orchestrator/state/s53/adr_findings.md` (git-ignored).

| Id | Finding | Applied |
|---|---|---|
| A1 (high) | "The last commit of Cycle 4 whose checks pass" cannot be named or checked: no session runs after the last two commits | §2: the release candidate is HEAD as verified at the freeze, with its SHA recorded; later changes are listed with `git diff --name-only` |
| A2 | The freeze was given as "before self_improvement (05:10:58Z)", but 05:10:58Z is when that phase ends | §2, §11: 03:30:10Z |
| A3 | Code changes (version, a harness case, a report checker, the mutation run) were scheduled after the freeze | §2: the version is set before the freeze, and one kind of change is allowed after it; §8: the checker is written before it; §7: the mutation run is before it |
| A4 | The release checks and the drill rerun had no slot after the freeze | §2's check list; §11's self_improvement row |
| A5 | research_planning and testing_verification were overloaded | §11: the harness defects move to implementation; `cross_context_v3` has a go or no-go time (§3) |
| A6 | "about 1.8 times the prose" was wrong | Context and §8: 2.8 times in Cycle 3 (EXP-0043), 1.75 in Cycle 2 (EXP-0031) |
| A7 | The carried count and the decision rule reward over-linking | §3: size and mislink terms, and the forbidden-value condition |
| A8 | "56.4% of Cycle 3's tokens" and "about half" were loose | Context and §8: sessions 41 to 52; 56.4% and 58.3% |
| A9 | The owner list dropped earlier open items and the plan's own new decisions | The owner section carries the earlier lists, adds the promotions, and says who decides `cross_context_v3` |
| A10 | The priorities left out §4 and §9, and misreferenced values 0.3 | §11's priorities 3 and 5 |
| A11 | The directive's "Preserve all research records" had no step | §10 (new) |
| A12 | How `CYCLE_04.md` covers directive §5's ten items was not planned | §8's last bullet |
| A13 | Values 0.3 could not pass "the same steps" without a receiver test | §2: it ships at `batch_passed`, as a named candidate |
| A14 | The installation check's commands included the runbook and manual steps, and the gates are vacuous without `.git` | §6: the command list, the exclusions and the stubs |
| A15 | The extension's version was left open, and Chrome takes x.y.z only | §2: the manifest stays at `0.1.0` |
| A16 | "every result has a reproduction case" overclaimed | Consequences: every verified result; §1 and §4 name the drill and the cases without one |
| A17 | Linker v2's pre-registration and pool path were not stated | §3: the hash addendum after `batch_passed`, and what v3 runs if v2 fails |
| A18 | The author times, and what the Developer had read of EXP-0034 | §3 |
| A19 | "one or two sessions" was low, and the last session may be short | Risks; §8's 05:10:58Z deadline |
| A20 | "every carried field value appears" fails values renderings by design | §5: properties over each rendering's kept fields, listed before the first run |
| A21 | E9 could lose the final push unnoticed | Owner item 4 |
| A22 | The harness criterion let `no expected output` through | §2: exit status 0 with `--require-committed` |
