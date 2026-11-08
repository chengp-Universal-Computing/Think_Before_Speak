# Brief: fresh check of runner session 9's fixes for the vnext-infra review (topic `vnext-infra-fixes`)

**Kind:** a fresh check, by another context, of a code change that runner session 9 wrote in Cycle
05's review phase (taskbook `docs/directives/v3.1-cycle05.md` §8). You did not write it. The change
is not committed yet: you review it as a patch on top of the commit, so what you review is fixed by
the patch's hash, and a later session compares the committed files with it. Hashed before you
started (`research/experiments/C05/session09/brief_hashes.txt`).

**How to work:** follow `research/review/c05/BRIEF_COMMON_REVIEW_PHASE.md` §1 to §7 (the message
that starts you gives its sha256; check it first), with these changes:

- The commit is `ec49e32c0d…` (full id in the message), HEAD of `dev/tbs-stabilization-cycle-05`.
  The common brief's header names `1087174`; ignore that.
- Your tree is the message's directory: `git archive` of that commit with the patch
  `research/review/c05/vnext-infra-fixes/fixes.diff` applied (`git apply`). Check the patch's sha256
  (in the message), and check that the tree is the commit plus exactly the patch (for example:
  archive the commit yourself into your scratch directory, apply the patch there, and compare).
- This brief and the patch are in the working tree of `/Users/user/Think_Before_Speak`, not in the
  commit. Read them there. Do not read the session's handoffs (`orchestrator/state/handoff*`).
  You may read `research/review/c05/vnext-infra/` (the review the change answers) at any time.

## What the change is meant to do

It answers `research/review/c05/vnext-infra/REVIEW.md` (FAIL; findings F1 to F8). The session's
own account, which you should test rather than trust:

- **F1:** `selected_fact_set.identity` now also reads arm D's markdown back with a new strict,
  total parser, `parse_markdown`, and compares the facts with `rendered_facts(sfs)`; the hash line
  must show the packet's hash.
- **F2:** not decided. The parser reads each field by its position, so a statement shaped like a
  heading or an attribute line is read back as the statement and identity still passes, as at
  `ec49e32`. Whether to refuse such statements or render them otherwise is preregistration §12
  items 18 and 19, for the founder. A test pins the current behaviour and its evidence.
- **F3:** `vnext_harness.assemble` raises `HarnessDefect` for a task id that is not a slug, first.
- **F4:** `manifest DIR --expect HASH` without `--verify` is a usage error (exit 2); make mode prints
  a JSON FAIL (exit 1) instead of a traceback.
- **F5:** tests for the review's surviving mutants M8, M18 (a FIFO, with a thread and timeout guard)
  and R2 (through a faked `packet02.render_markdown`).
- **F6:** `assemble` refuses a context whose document ids are outside the SFS text domain (new
  `context_problem`), and `load_context` refuses such file names; arm A's dropping of trailing
  newlines is documented and pinned by a test, not changed (for the founder).
- **F7:** not changed (a founder choice: refuse unassigned code points, or record and pin the
  Python and Unicode versions).
- **F8:** `occurs` treats letters, combining marks and numbers (categories L, M, N) as word
  characters.
- `research/experiments/C05/session09/mutate_check.py`: 31 in-memory mutants of the new code; the
  session says all 31 are caught.

## Checks

- **X1 Tests.** `python3 -B -m unittest tests.test_selected_fact_set tests.test_vnext_harness` in
  your tree, and the product's packet tests (`tests/test_packet02*.py`, if present). Report counts.
- **X2 F1.** Rerun the review's attack (`research/review/c05/vnext-infra/attack_identity.py`
  section V2, adapted to your tree): every one of its renderer faults must now fail identity. Then
  try to break `parse_markdown`: a faulty `render_markdown`, or a delivered markdown, that changes
  what a receiver reads (a fact, a key, a status, a role, the uncertainty, a question, the intent)
  and still passes `identity`. Is the parser total (no exception on any string)?
- **X3 F2.** Is F2 left undecided, as the session says? Does any code, test or docstring decide
  item 18 or 19, or claim more than the parser does?
- **X4 F3, F4, F6, F8.** Is each fixed as the review proposed, without breaking legal input? Any
  change in behaviour beyond the finding? Do the pinned values still hold (the example digest
  `sha256:0b62a46d…c2c0`, the assignment hash `sha256:d1546a9d…b91d`), and are the arms of the
  test example byte for byte the same as at `ec49e32`?
- **X5 Mutants.** Run `python3 -B research/experiments/C05/session09/mutate_check.py`, and make at
  least five mutants of your own of the changed code, in a copy. Which survive? Is any session
  mutant equivalent or mis-aimed?
- **X6 Gate safety.** The gates run `tests/` unsandboxed with the runner's privileges. Does the
  change add a root-level `.py` file, anything under `__pycache__`, a test that touches the network,
  git or credentials, or a test that can hang (the FIFO test) or write outside a temporary directory?
- **X7 Claims.** Do the changed docstrings and comments say exactly what the code does?

## Report

Your whole report goes in your final reply (common brief §3 and §7); the launching session saves it
as `research/review/c05/vnext-infra-fixes/REVIEW.md`. Number your findings FX1, FX2, ... in the
order found, never renumber, and add new ones at the end (the ids F1 to F8 belong to the review
the change answers). Overall verdict as in common brief §4. Do not start subagents.
