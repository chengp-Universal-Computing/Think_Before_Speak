# Independent review, Cycle 05, topic `governance` (commit bf3ad7f)

## 1. Verdict

**PASS**: all six checks (G1 to G6) pass on evidence I ran myself, and no finding is high. Three
medium findings remain: the pin proposal describes the runner as it was at 85dbf86, not at
bf3ad7f (F1); the premise of M4 hides the fact that a962713 is signed (F4); and no check
protects the D-03 rejection recorded in the pool (F5).

Reviewer: an Agent-tool subagent started by runner session 3, working from a clean copy. It did
not write anything it reviews, edited nothing outside `research/review/c05/governance/`, made no
git writes in the real repository, did not run `python3 -m gates pin`, and approved nothing.

## 2. Provenance

- Clean copy: `git archive bf3ad7f | tar -x -C $TMPDIR/c05rev-governance/tree` (exit 0).
- Clone: `git clone -q /Users/user/Think_Before_Speak $TMPDIR/c05rev-governance/clone` (exit 0).
  `git log -1` printed `bf3ad7f43d256820e6b134964c9786dc3f9c591d Cycle 5 session 2: verified progress`.
  `git status --porcelain` in the clone printed 0 lines.
- `dde1634` (`dde1634e4fcc… Cycle 4 checkpoint`) and `85dbf86` (`85dbf861… Cycle 05 preflight`)
  exist, and both are ancestors of bf3ad7f (`git merge-base --is-ancestor`, exit 0 for both).
- Mutants were made only in separate copies: `$TMPDIR/c05rev-governance/mut1` and `mut2` (copies of
  the archive), `mut3` (a clone of the clone) and `mut4` (an archive of dde1634).
- `$TMPDIR` is `/tmp/claude-501`.

## 3. Checks

| Id | What was checked | Command or file | Observed | Outcome |
|---|---|---|---|---|
| G1 | D1 to D8: verbatim quotes, the six fields, nothing approved, status | `check_quotes.py` → `check_quotes.out`; `check_d_coverage.out`; grep for PENDING | All 33 quotes in `PROTOCOL_D1_D8_REVIEW.md` are verbatim at bf3ad7f and at 85dbf86 (`check_quotes.out`:1,5; the only two QUOTE-PROBLEM lines are in the other documents). `STRUCT D1`..`D8`: `six_fields=True`, `founder_blank=True`, `approved_words=[]` (`check_quotes.out`:15-22). The file has 12 `Founder decision: ___` blanks. The §11 rows are quoted in full for D1-D4, D6 and D7; D5 is 56.4% covered and D8 78.6% (F3). The file says it "decides nothing" (`governance/PROTOCOL_D1_D8_REVIEW.md:6-8`). It never uses the word PENDING (grep, 0 status hits); the cycle report records it as "PENDING the founder" (`reports/CYCLE_05_STABILIZATION.md:112`) (F2). Negative control NC1: changing one word of D1's quote is flagged (`negative_controls.out`:12-13). | **PASS** (F2, F3 low) |
| G2 | Pin proposal: describes `pin` correctly, files and hashes match bf3ad7f, PENDING, asks for a human decision | `check_quotes.py`; `check_inventory.py`; read `gates/__main__.py:13-35`, `gates/gates.py:24-112` | The verbatim blocks `gates/__main__.py:13-33` and `gates/gates.py:78-112` equal the code at bf3ad7f (`check_quotes.out`:8-11). The step-by-step description in §1 (`PIN_PROPOSAL_C05.md:83-102`) matches the code: cwd as the repository, a `TBS_RUNNER_CHILD` guard only, a hash of `PROTECTED` with `null` for missing files, an overwrite, no commit. All 53 (path, sha256) pairs in the four documents recompute (`HASHES checked=53 mismatches=0`); NC2 shows a one-hex-digit change is caught (`negative_controls.out`:15-16). Manifest `111c36fa…`; an in-memory re-pin gives identical bytes, 797 (`check_inventory.out`:5-6). The proposed set has 118 files, no duplicates, none already pinned (`check_inventory.out`:13-14). The proposal asks for a founder decision and leaves a draft entry unadded (`PIN_PROPOSAL_C05.md:3-9`, `:374-382`). However, its runner section and loopholes L1, L2, L4 and L5 cite code that is not at bf3ad7f (F1); the M4 premise is incomplete (F4); and the word PENDING is absent (F2). | **PASS** (F1, F4 medium; F2 low) |
| G3 | Inventory: dataset hashes, gates, entrypoints, registration history | `governance_inventory.py --check` (in the archive); my independent `check_inventory.py` (no import of the inventory script) | `--check`: "governance/dataset_inventory_c05.json matches a rebuild", exit 0. Independent recompute: 236 path+sha256 objects (137 paths), 0 mismatches. All 68 non-.py files under `research/benchmarks/` are listed, none missing; `pinned_by_manifest` and status flags are consistent with the manifest and registry; the registry has 240 entries, 0 differ (`check_inventory.out`:1-15). The gate names and functions equal the code (`check_inventory.out`:17-19), and the §1 line ranges match `gates/gates.py` (93-112, 115-124, 127-143, 146-149, 152-161, 164-172). The benchmark reads only `elicitation_v1.jsonl` (`research/benchmarks/elicitation_bench.py:23`); champion F1 is 0.9388 (`orchestrator/checkpoints/champion.json`). Registration history: 17 records exist, and each one's `frozen_by` set and kind counts equal the registry entries it lists, with the header date and session found in each `.md` record. The 3 REV JSON records have `null` headers by design. The §4 table matches the JSON on every row. NC3: a one-byte change to H31.json makes `--check` exit 1 and my check flag it (`negative_controls.out`:17-24). | **PASS** |
| G4 | Linker v2: pool diff dde1634..bf3ad7f append-only, AUDIT-0001's six items, EXP-0044/0045 unchanged | `check_pool_g4.py` → `check_pool_g4.out`; `git diff dde1634 bf3ad7f -- research/candidates/pool.json` | The other 7 candidates are identical. linker_v2 changed only in `history`, `next` and `status`. The old history (5 steps) is a prefix of the new one (7 steps: `scored`, `rejected` appended, both at 2026-11-06T05:45:15Z, all evidence files present). The old `next` (2 items) is a prefix of the new (3). `status` moves from `preregistered` to `rejected`, which `research/pool.py:16,192` requires (status = last step) (`check_pool_g4.out`:1-19). AUDIT-0001 has its candidate identity (:8-17), registered criteria (:19-34), measured outcomes (:36-49), failed criteria (conditions 3 and 4, :45-49), historical decision (:51-59) and current status "SCORED, REJECTED FOR PROMOTION" (:73). Its numbers equal `analysis_heldout.json` `q9_haiku`: 0.596774 vs 0.287037, bootstrap [0.145161, 0.490909], 39028 vs 25435 characters (ratio 1.534421, bound 1.25), forbidden 26 vs 14, failing `3_size_bound` and `4_forbidden_in_packets`. Condition 4's packet form is the record's Amendment 2 P1 (`EXP-0044-…-preregistration.md:213`). The 75 files matching 0044/0045 under `research/experiments/`, plus the driver, cross_context_v3, linker v2 files, REV-0008/0009 and the batch and scorer, show **no diff** dde1634..bf3ad7f; the only changes are AUDIT-0001 (added) and `tests/test_exp_0044_driver.py` (modified, not in `research/frozen.json`: grep count 0) (`check_pool_g4.out`:20-23). | **PASS** (F6 low) |
| G5 | No impersonated approval in `governance/`, `reports/`, `research/` (other reviewers' `research/review/c05/*` excluded) | `check_g5_approval.py` → `check_g5_approval.out`; a phrase grep | 69 hits in Cycle 05 files, each read. Every one is negated ("not approved", "requires a human-approved gate change"), a proposal, a draft marked "not added", or the "Approved (founder)" labels of D-01 to D-07. Those labels are sourced to the taskbook text the operator gave (`governance/FOUNDER_DECISIONS_C05.md:3-7,26-34`; `docs/directives/v3.1-cycle05.md` §1). D1-D8, the pin, the ADRs and promotions are stated as unapproved (`FOUNDER_DECISIONS_C05.md:36-50`; `GATES_AND_DATA_INVENTORY.md:182,296-310`). Older files: 410 lines match the broad strong pattern; after excluding negating context one remains, a benchmark task's text. The phrase grep ("owner approved", "approved by the founder", "APPROVED", …) finds no affirmative claim. Not verifiable here: that `docs/directives/v3.1-cycle05-launch.md` is verbatim from the owner. It is outside G5's list (rules, D1-D8, pins, promotions, plans) and I did not open any transcript. | **PASS** |
| G6 | Registry checks in the clone | `cd clone && python3 -m research.pool check`; `python3 -m research.frozen check` | "ok: 8 candidates, 0 problems" (exit 0); "ok: 240 entries, 0 problems" (exit 0). NC4: a changed H31.json gives "FAIL: 240 entries, 1 problems" (rc 1); `promoted` after `rejected` gives "FAIL: 8 candidates, 2 problems" (rc 1) (`negative_controls.out`:26-32). But the pool check accepts an edited earlier step (rc 0, `negative_controls.out`:33-34), the removal of the D-03 steps (NC5, rc 0) and their replacement by `promoted` (NC8, rc 0) (F5). | **PASS** (F5 medium) |

## 4. Findings

### F1 (medium): the pin proposal and the inventory describe the runner at 85dbf86, not at bf3ad7f

**What.** `PIN_PROPOSAL_C05.md` §2 (and `GATES_AND_DATA_INVENTORY.md` §1, lines 41 and 53) cite runner v1 code that is not in `orchestrator/runner.py` at bf3ad7f:
- the verbatim block "`orchestrator/runner.py:428-432`" occurs nowhere in the file at bf3ad7f, though it matches at 85dbf86 (`check_quotes.out`:12-13);
- the quote of `runner.py:159` is not verbatim at bf3ad7f (`check_quotes.out`:6);
- the "agent command" lines `runner.py:62-74` that L2 relies on are imports at bf3ad7f, and the `orchestrator/agent.py:101` that L1 cites is JSON parsing (sed output in §5 below).

At bf3ad7f the runner records `trusted_ref` at init (`runner.py:274,293-295`) and re-derives the manifest hash from git before gating (`runner.py:379-381,428-436`). With `trusted_snapshot: true` (`orchestrator/config.cycle05.json:46`) it runs the gates in a separate process from a snapshot of the trusted commit, refusing gate code that did not load from it (`runner.py:88-91,876-915`). Per `CLAUDE.md` it also sandboxes agent commands. So L2, L4 and L5, presented as loopholes "a candidate agent could use today" (`PIN_PROPOSAL_C05.md:275-286`), and the inventory's proposed fix G5 (`GATES_AND_DATA_INVENTORY.md:282`), read as open, but the runner at the same commit claims to address them. No dated addendum says so. The documents do state that they were written at 85dbf86 (`PIN_PROPOSAL_C05.md:3-4,10`) and that runner-side mitigations were "being implemented separately" (`:295`), which limits the impact. A founder acting on the package still cannot tell which of L1-L10, M1-M4 and G1-G9 are open at the commit they review. (I did not verify the runner v2 mitigations themselves; that is the runner and sandbox topics.)

**Reproduction.** `python3 -I research/review/c05/governance/check_quotes.py <tree> <clone>` (output in `check_quotes.out`, lines 6, 7, 12, 13).

**Proposed fix.** Add a new, dated addendum to the pin proposal and to the inventory (do not rewrite the 85dbf86 text). It should give each of L1-L10, M1-M4 and G1-G9 its status at the current HEAD with that commit's line references, and re-run the quote check against HEAD as part of the package's own check.

### F2 (low): the approval packages are not themselves marked PENDING

**What.** `CLAUDE.md` rule 4 says to "mark them PENDING", and taskbook G09 uses the vocabulary APPROVED / PENDING / REJECTED. None of `PIN_PROPOSAL_C05.md`, `PROTOCOL_D1_D8_REVIEW.md` or `GATES_AND_DATA_INVENTORY.md` has a PENDING status: grep finds only a quote of the spec ("pending the owner") and an ADR quote. They say "proposal", "proposed" and "decides nothing". The PENDING status is recorded only in `reports/CYCLE_05_STABILIZATION.md:112,183`. The meaning is correct; only the required label is missing from the files.

**Reproduction.** `grep -n -i PENDING governance/*.md` in the archive (§5).

**Proposed fix.** Add a header line to each package: "Status: PENDING (no human decision recorded in `governance/FOUNDER_DECISIONS_C05.md`)".

### F3 (low): D5's and D8's "Original wording" leave out parts of their §11 rows without marking it

**What.** Every quoted piece is verbatim. But D5 quotes 492 of 873 characters of `docs/protocol/tbs-0.2.md:1041`, and the 379 it omits contain the draft's stated reasons for its recommendation ("the linker runs without a model, which is the property ADR-0004 section 5 names as TBS's distinct contribution …"). D8 omits 162 of 766 characters of `:1044` ("A non-empty `mentions` makes the packet `needs_clarification` …"). The omissions fall between two separate quote lines, so the document's own `[…]` convention does not mark them.

**Reproduction.** The heredoc in §5 (output `check_d_coverage.out`).

**Proposed fix.** Quote the full rows, or mark each omission with `[…]` inside one quote.

### F4 (medium): M4's premise implies a962713 is unsigned; it carries an SSH signature by an unknown key

**What.** `PIN_PROPOSAL_C05.md:333-335` says that a962713 "was authored as `Claude <noreply@anthropic.com>`, and `git log --format=%G?` prints `N` for it on this machine (no signature that git can verify here)". This is literally true. But the commit object has a `gpgsig` header holding an SSH signature (`git cat-file -p a962713`, 1 `gpgsig` line). `%G?` prints `N` only because `gpg.ssh.allowedSignersFile` is not configured: git printed "error: gpg.ssh.allowedSignersFile needs to be configured and exist for ssh signature verification". An agent-authored commit was therefore signed by some key on this machine. Which key is UNKNOWN (I did not and may not read `~/.ssh`). M4 trusts "a signed or owner-authored pin commit". A signature alone cannot separate the founder from an agent here, unless the allowed signer is a key no agent process can use (neither through the file nor through an ssh-agent socket). M4 does not say this, and the "N" wording suggests there is no signature at all. Later commits (bf3ad7f, da8aa56, 27c7eba) carry no `gpgsig`.

**Reproduction.** In the clone: `git log --format='%h %an <%ae> %cI %G?' -- gates/TRUSTED_MANIFEST.json` and `git cat-file -p a962713 | grep -c '^gpgsig'` (§5).

**Proposed fix.** In a dated addendum, state that a962713 is SSH-signed by an unverified key. Require M4's allowed-signers entry to name a founder key that is held off the machine, or that the agent sandbox cannot reach (file and agent socket), and test that with a negative control: an agent-session commit must fail `git verify-commit`.

### F5 (medium): nothing but unpinned tests protects the D-03 rejection recorded in the pool

**What.** `python3 -m research.pool check` (G6's check) accepts all of these at bf3ad7f:
- an edit to an earlier history step (rc 0, `negative_controls.out`:33-34);
- the removal of linker_v2's `scored` and `rejected` steps, with the status set back to `preregistered` (NC5, `negative_controls_2.out`:1-3);
- the removal of `rejected` followed by an appended `promoted` step with an arbitrary `owner_approval` string (NC8, `negative_controls_3.out`:1-2).

Only unpinned tests catch these. NC9 (`negative_controls_4.out`) shows three failures: `tests/test_pool.py::test_initial_pool`, which catches a promotion but asserts nothing about linker_v2's status (`tests/test_pool.py:173-179`), and two tests in `tests/test_exp_0044_driver.py`, which is not in the proposed Group A. The pin proposal deliberately leaves `pool.json` unpinned (`PIN_PROPOSAL_C05.md:257-259`) and proposes an append-only rule only for the frozen registry (`:270-273`). Its loopholes name the free-text owner approval (L9) and unpinned tests in general (L10), but not the removal of an end status. Impact is limited: the decision itself is in `governance/FOUNDER_DECISIONS_C05.md`, which runner agents cannot write (`CLAUDE.md`), and a pool `promoted` step is a record, not an executed promotion.

**Reproduction.** `sh research/review/c05/governance/negative_controls_2.sh`, `negative_controls_3.sh` and `negative_controls_4.sh` (they mutate only `$TMPDIR/c05rev-governance/mut3`).

**Proposed fix.** Add to P1, as a human-approved gate change, an append-only pool rule: every history step at the trusted commit is still present and unchanged, and an end status is never removed. Until then, add a linker_v2 rejection test to `tests/test_pool.py` (like `test_checker_v2_0_2_rejection_rests_on_its_failed_batch`, `:181-191`), so that a Group A pin covers it.

### F6 (low): the AUDIT-0001 test edit makes `tests/test_exp_0044_driver.py` depend on git history

**What.** At bf3ad7f the `V2Gate` tests read the registered pool through `git show d8d98a7:research/candidates/pool.json`. In a `git archive` copy of bf3ad7f, which is what this review's brief prescribes and what the pin proposal's M1 snapshot uses, the module gives "FAILED (errors=13)" with `CalledProcessError` on that command. The same module at dde1634 passes in a git-less archive ("OK"), and at bf3ad7f it passes in the clone (41 tests OK) (`negative_controls.out`:1-10, `negative_controls_2.out`:4-22). The `unit_tests` gate runs in the working tree, which has `.git`, so the gate is unaffected. Evaluation from a snapshot, or from a shallow clone, breaks.

**Reproduction.** `sh research/review/c05/governance/negative_controls.sh` (NC0) and `negative_controls_2.sh` (NC6, NC7).

**Proposed fix.** Commit the registered pool state as a test fixture with its sha256 asserted (for example `tests/fixtures/pool_d8d98a7.json`), instead of calling `git show`; or skip with a stated reason when `.git` or the commit is absent.

## 5. Commands run (exit codes)

All under `/Users/user/Think_Before_Speak` unless a `cd` is shown. `<tree>` = `$TMPDIR/c05rev-governance/tree`, `<clone>` = `$TMPDIR/c05rev-governance/clone`.

| # | Command | Exit | Output |
|---|---|---|---|
| 1 | `git archive bf3ad7f \| tar -x -C <tree>`; `git clone -q . <clone>`; `cd <clone> && git log -1` | 0, 0, 0 | `bf3ad7f43d25…` |
| 2 | `cd <clone> && git cat-file -t dde1634/85dbf86; git merge-base --is-ancestor …` | 0 | both commits; both ancestors |
| 3 | `python3 -I research/review/c05/governance/check_quotes.py <tree> <clone>` | 0 | `check_quotes.out` |
| 4 | `cd <tree> && grep -n -i PENDING governance/*.md research/candidates/AUDIT-0001-linker-v2.md` | 0 | 3 lines (a quote of the spec, an ADR quote, "appending" in step 6), no status |
| 5 | `cd <tree> && python3 -I research/experiments/C05/governance_inventory.py --check` | 0 | "matches a rebuild" |
| 6 | `python3 -I research/review/c05/governance/check_inventory.py <tree> <clone>` | 0 | `check_inventory.out` |
| 7 | inline registration-history comparisons (`python3 -I -c …` in `<tree>`) | 1 (my bug: `.strip` on a dict), then 0, 0, 0 | 17 records; `bad 0`; the headers |
| 8 | `cd <clone> && git diff dde1634 bf3ad7f -- research/candidates/pool.json` (and `--stat`, `git log`) | 0 | 15 insertions, 2 deletions, one commit `a302fe6` |
| 9 | `cd <clone> && python3 -I -m research.pool check` / `-m research.frozen check` | 1, 1 | `ModuleNotFoundError` (`-I` drops the cwd); rerun without `-I` |
| 10 | `cd <clone> && python3 -m research.pool check; python3 -m research.frozen check` | 0, 0 | "ok: 8 candidates, 0 problems"; "ok: 240 entries, 0 problems" |
| 11 | `python3 -I research/review/c05/governance/check_pool_g4.py <clone>` | 0 | `check_pool_g4.out` |
| 12 | `cd <clone> && git diff --stat dde1634 bf3ad7f -- research/frozen.json; grep -c test_exp_0044_driver research/frozen.json; git diff … tests/test_exp_0044_driver.py` | 0 / 1 (count 0) / 0 | no registry change; the test not registered |
| 13 | `cd <tree> && sed -n` of the lines AUDIT-0001 cites (records, plan, reports); a `python3 -I -c` on `final` | 0 for the seds; the last `-c` 1 (`final` is a bool) | the lines match AUDIT-0001's quotes; the `"Q9 better (haiku, decides)"` key found at `analysis_heldout.json:1585` by grep (0) |
| 14 | `cd <clone> && git log … -- tbs/candidates/linker_v2.py; git log -1 d550233 / d8d98a7; sed -n '45,52p' research/pool.py` | 0 | only `fa72285`; commits exist; LADDER and ENDS |
| 15 | `python3 -I research/review/c05/governance/check_g5_approval.py <tree> <clone>` and greps of its output | 0 | `check_g5_approval.out` |
| 16 | `cd <clone> && git log … docs/directives/v3.1-cycle05-launch.md; sed -n '1,25p'` | 0 | committed in `cba8a18`; header "Recorded verbatim from the project owner's message" |
| 17 | phrase grep for approval claims over `governance reports research docs` (`<tree>`) | 0 | §3 G5 |
| 18 | `python3 -I - <<EOF …` (§11 row coverage) `> check_d_coverage.out` | 0 | `check_d_coverage.out` |
| 19 | `cd <tree> && sed -n '28,31p;64,68p' tests/test_gates.py`; `cd <clone> && git log --format='%h %an <%ae> %cI %G?' -- gates/TRUSTED_MANIFEST.json`; `git show a962713:gates/TRUSTED_MANIFEST.json \| shasum -a 256` | 0 | `PROTECTED[2]` at :30; the pin test at :66-68; `a962713 Claude <noreply@anthropic.com> … N` plus the allowedSignersFile error; `111c36fa…` |
| 20 | `cd <clone> && git cat-file -p a962713 \| grep -c '^gpgsig'`; the same for bf3ad7f, da8aa56, 27c7eba | 0 | 1; 0, 0, 0 |
| 21 | `sh research/review/c05/governance/negative_controls.sh > negative_controls.out` | 0 (rc per control in the file) | NC0-NC4 |
| 22 | a compound `cd mut3 && … && cd /Users/user/Think_Before_Speak && git archive dde1634 …` | denied by the permission system | redone as `negative_controls_2.sh` (archive taken from the clone) |
| 23 | `sh research/review/c05/governance/negative_controls_2.sh > negative_controls_2.out` | 0 | NC5-NC7 |
| 24 | `sh research/review/c05/governance/negative_controls_3.sh > negative_controls_3.out` | 0 | NC8 |
| 25 | `sed …negative_controls_3.sh > negative_controls_4.sh`; `sh negative_controls_4.sh > negative_controls_4.out` | 0, 0 | NC9: pool check rc 0, unittest "FAILED (failures=3)" (the printed "unittest rc=0" is grep's exit code, not the tests') |
| 26 | `cd <tree> && grep … research/benchmarks/elicitation_bench.py; cat orchestrator/checkpoints/champion.json; sed -n '60,75p' orchestrator/runner.py; sed -n '99,103p' orchestrator/agent.py` | 0 | `DATA = …elicitation_v1.jsonl` (:23); F1 0.9388; runner.py:62-74 are imports; agent.py:101 parses JSON |
| 27 | `cd <tree> && grep -n … orchestrator/runner.py; grep trusted orchestrator/config.cycle05.json`; `cd <clone> && git diff --stat 85dbf86 bf3ad7f -- orchestrator/runner.py gates/ CLAUDE.md` | 0 | the trusted-snapshot code lines in F1; `"trusted_snapshot": true`; runner.py 1003 lines changed, `gates/` unchanged |

Files in this folder: `check_quotes.py/.out`, `check_inventory.py/.out`, `check_pool_g4.py/.out`,
`check_g5_approval.py/.out`, `check_d_coverage.out`, `negative_controls.sh/.out`,
`negative_controls_2.sh/.out`, `negative_controls_3.sh/.out`, `negative_controls_4.sh/.out`, `REVIEW.md`.
No transcript text, credentials or personal data were copied. The signature of a962713 was only
counted, not stored.
