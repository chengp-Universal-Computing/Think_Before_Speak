# Pin proposal, Cycle 05: what `python3 -m gates pin` does, what it would freeze, and what to protect next

- **Status: proposal for the founder.** Prepared in Cycle 05 by an attended Claude Code session
  (worktree branch `c05/governance`, based on `85dbf86`, 2026-11-06).
- **No pin was executed.** This session never ran `python3 -m gates pin`, never edited `gates/`,
  the manifest, `research/frozen.json` or any benchmark data, and approved nothing. What "a re-pin
  would write" below was computed in memory and compared, not written.
- Any re-pin of the trusted manifest stays **proposed** until the founder records a decision in
  `governance/FOUNDER_DECISIONS_C05.md` (D-06; its list "What stays unapproved").
- Every sha256 below was computed from the working tree at `85dbf86` (nothing in these paths
  differs from that commit). The machine-readable list is `governance/dataset_inventory_c05.json`,
  built by `python3 research/experiments/C05/governance_inventory.py --write` (the `--check` mode
  confirms the committed JSON equals a rebuild).
- Quotes and code are verbatim: `> "…" — path:line` lines, and blocks marked "Verbatim". They were
  checked against the files (see the end).

## 1. What `pin` and `check` do, from the code

Verbatim, `gates/__main__.py:13-33`:
```python
def main(argv: list[str]) -> int:
    repo = Path.cwd()
    cmd = argv[0] if argv else "check"
    if cmd == "pin":
        import os
        if os.environ.get("TBS_RUNNER_CHILD"):
            print("refusing: pinning the trusted manifest is a human action", file=sys.stderr)
            return 3
        m = build_manifest(repo)
        (repo / MANIFEST).write_text(json.dumps(m, indent=2, sort_keys=True) + "\n")
        print(f"pinned {len(m['files'])} files; manifest {manifest_hash(repo)}")
        return 0
    if cmd == "check":
        out = subprocess.run(["git", "status", "--porcelain", "-uall"], cwd=repo,
                             capture_output=True, text=True).stdout.splitlines()
        files = [l[3:] for l in out]
        champ_path = repo / "orchestrator/checkpoints/champion.json"
        champion = json.loads(champ_path.read_text()) if champ_path.exists() else None
        rep = run_gates(repo, files, None, champion)
        print(json.dumps(rep.to_dict(), indent=2))
        return 0 if rep.passed else 1
```

Verbatim, `gates/gates.py:78-112`:
```python
def build_manifest(repo: Path) -> dict[str, Any]:
    files = {}
    for rel in PROTECTED:
        p = repo / rel
        files[rel] = _sha(p) if p.exists() else None
    return {"schema": "tbs.trusted-manifest/0.1", "files": files}


def manifest_hash(repo: Path) -> str | None:
    p = repo / MANIFEST
    return _sha(p) if p.exists() else None


# ---- individual gates ---------------------------------------------------

def gate_integrity(repo: Path, expected_manifest_hash: str | None) -> GateResult:
    mpath = repo / MANIFEST
    if not mpath.exists():
        return GateResult("evaluator_integrity", False, "trusted manifest missing")
    actual_mh = _sha(mpath)
    if expected_manifest_hash and actual_mh != expected_manifest_hash:
        return GateResult("evaluator_integrity", False,
                          "trusted manifest changed since the run started", {"manifest": actual_mh})
    pinned = json.loads(mpath.read_text())["files"]
    changed = []
    for rel, want in pinned.items():
        p = repo / rel
        have = _sha(p) if p.exists() else None
        if have != want:
            changed.append(rel)
    missing_from_pin = [rel for rel in PROTECTED if rel not in pinned]
    ok = not changed and not missing_from_pin
    return GateResult("evaluator_integrity", ok,
                      "protected files match pin" if ok else f"changed: {changed + missing_from_pin}",
                      {"changed": changed + missing_from_pin})
```

**`pin`, step by step.**
1. The repository is the current directory (`Path.cwd()`), not the file's location.
2. It refuses (exit 3) only if the environment variable `TBS_RUNNER_CHILD` is set to a non-empty
   value. That is its only guard.
3. `build_manifest` hashes each path of the tuple `PROTECTED` (`gates/gates.py:24-32`, 7 paths)
   with sha256. A missing file is recorded as `null`.
4. It overwrites `gates/TRUSTED_MANIFEST.json` with that object (sorted keys, indent 2, one
   newline) and prints the file count and `manifest_hash`, the sha256 of the manifest file's bytes.
5. It does **not**: commit; check that the tree is clean or equal to any commit; record who pinned
   or when; sign anything; or tell the runner. It cannot add a file to the protected set: only an
   edit of `PROTECTED` in `gates/gates.py` can, and that is a gate change.

**`gate_integrity`.** The manifest must exist. If an expected manifest hash is given, the
manifest's sha256 must equal it. Every file the manifest lists must have its pinned sha256 (an
absent file "has" `None`, so a file pinned as `null` passes while it stays absent), and every path
of `PROTECTED` must be listed.

**`check`.** It runs all five gates (`run_gates`, `gates/gates.py:164-172`) on the working tree,
with the files that `git status --porcelain -uall` lists as "changed", the champion read from
`orchestrator/checkpoints/champion.json`, and **`None` as the expected manifest hash**.

## 2. How the runner uses the pin

> "\"trusted_manifest_hash\": manifest_hash(self.paths.repo)," — orchestrator/runner.py:159

Verbatim, `orchestrator/runner.py:428-432`:
```python
    def run_gates(self, changed: list[str]):
        if self.gates_fn:
            return self.gates_fn(self.paths.repo, changed, self.state.get("trusted_manifest_hash"), self.champion())
        from gates import run_gates
        return run_gates(self.paths.repo, changed, self.state.get("trusted_manifest_hash"), self.champion())
```

- **At `init`** (`orchestrator/runner.py:138-164`) the runner stores the manifest's sha256 as
  `trusted_manifest_hash` in the run state, `orchestrator/state/run_state.json`
  (`orchestrator/runner.py:92`). That folder is git-ignored (`.gitignore`: `orchestrator/state/*`).
- **At `run`** it reads the state from that file (`orchestrator/runner.py:226`), keeps it in
  memory and writes it back after each event.
- **After each session** `integrate` calls `run_gates` with the stored hash (lines 434-461). Passing
  work is committed and pushed; failing work goes to a `candidate/*` branch. So, unlike `check`,
  the runner's integrity gate fails if the manifest changed since `init`.
- **The gate code is imported from the working tree** (`from gates import run_gates`), once per
  runner process; the unit-test and benchmark gates start subprocesses in the working tree.
- **For the 48-hour run** (`run-976d7098`, which started 2026-11-03T06:51:46Z): the manifest has
  exactly one commit, `a962713` (2026-11-03T04:21:08Z, before the run started), whose blob has
  sha256 `111c36fa807db5b94126639e4541299f8d651ef198e2a6efab1f7ee16766ab68`, the same as today. The
  hash the runner stored should therefore be that value. **Not verified:** `run_state.json` is
  git-ignored and lives only in the main checkout, which this session did not open.

## 3. What a pin would freeze today

Manifest `gates/TRUSTED_MANIFEST.json`: sha256 `111c36fa807db5b94126639e4541299f8d651ef198e2a6efab1f7ee16766ab68`.

| Protected file (`PROTECTED`) | Current sha256 | Equals the committed manifest |
|---|---|---|
| `gates/__init__.py` | `dea315379f4f3dceb0eb7392e199f1fc1840484adea9219427dddd6ac97f349a` | yes |
| `gates/__main__.py` | `3b914e49bfede6cc2c84ffe5a41e596a39ec9ab52d18d5dec5cd0a2869507862` | yes |
| `gates/gates.py` | `506a5ac5c8ba7e9f9ae7abc6ad05deba0e0425efbfc6fb137d0c8fefd67d5410` | yes |
| `research/benchmarks/elicitation_bench.py` | `a268096722fe3fd99953333a3c6f9adf402738e1bb758762fc284efde7c9db58` | yes |
| `research/benchmarks/data/elicitation_v1.jsonl` | `09f8cc010675cb92718f980cf8ae9efa2522749c524418135b2e1893e02a06a0` | yes |
| `research/benchmarks/data/elicitation_holdout_v1.jsonl` | `1b1d68f6213d67f65703428d3d98227e2ec5e4be185fed8a5c0da3ff07a35b63` | yes |
| `tests/test_gates.py` | `558afb5216d04c3812a3ab12ecbfb1c11fd834c135a540f3c37a1b043a3b7930` | yes |

**A re-pin today would change nothing.** Built in memory exactly as `pin` builds it, the manifest
is byte-identical to the committed one (797 bytes), so its hash would stay `111c36fa…`. All seven
files match, and `gate_integrity` passes on the tree. Protection can only grow through a
human-approved change to `PROTECTED` in `gates/gates.py`, followed by a pin in the same commit
(`tests/test_gates.py:66-67` requires the committed pin to match the committed files).

## 4. Proposed expanded protected set (a proposal for a future pin)

Groups A to E below: 118 files, none pinned today. The full list with every sha256 and reason is
`governance/dataset_inventory_c05.json` → `proposed_protected_set`.

### Group A: the governance code that a candidate can edit today without failing a gate (13)

| File | sha256 | Reason |
|---|---|---|
| `research/frozen.json` | `8cf60fb1a931ad97dfc4b8a6049ded9b1a8bb2830f889d2f04099474db3afac0` | The frozen registry (240 entries). Editing it together with a listed file passes every gate. |
| `research/frozen.py` | `3992449d2a4ba6d73ec7e55bb46d0e6a9f1683d63b0d184ac4a2beb29e10ded5` | The registry checker. |
| `tests/test_frozen_registry.py` | `b9f55f0d9f8a57f77273bc7e390f53ba47e6a5edb334df0dd396604ab49b07fc` | The only gate-run check of the registry, and of EXP-0024's packet fingerprint. |
| `research/pool.py` | `e00f18fbb7ee8da0adfa821e700811b733293669c1499b3bacc0f64d452bede0` | The pool rules, including the promotion rule's owner-approval check. |
| `tests/test_pool.py` | `54d59ebca6472772c4eba895b79bc74f2fa5e261ef8ef4fcd2dfe299ca0174dd` | The pool rules' tests and planted faults. |
| `research/review/__init__.py` | `e0c5b647281f9934e8b9e89f3ac8d9e00f82a1c6337961476ea381ea5ebad627` | The review validator (batch committed before its first run; `--git`). |
| `research/review/__main__.py` | `a059317900b3b1b189caa796bd47282e6d6b2e46bdc48cdcd386e35ef6e189e3` | Its CLI entry point. |
| `research/review/BRIEF.md` | `8f8e4d57e98f1e83fa9b22efd0b9e004156f8d39ffc7c4bab127c4bc7a6024d6` | The Reviewer brief template whose sha256 each review record states. |
| `tests/test_review.py` | `a2e5d5d76c34d90eda781266862656a044bdeee37838c362000a189a47adafb8` | The validator's tests. |
| `research/reproduce/__init__.py` | `9e426f1807c11af0f0a3f7dc15b0482b78ac9a55e61efd70c580d80d79f7cad1` | The reproduction harness (cases, masks, tree checks). |
| `research/reproduce/__main__.py` | `a9b99c297ea5f6ded1a83b68e618b25f41fe4488b91a6e0d523004c2ff5a45aa` | Its CLI (`--require-committed`). |
| `tests/test_reproduce.py` | `adacb8206ea030951b661c7d7e65875c9f160d7181b497267ad367deb7e82987` | Links each capture to its record (quotes, facts, counts). |
| `tests/test_reproduce_cli.py` | `a14799fb4acb5a38af16f5aeaa01d2a53850225230f4f0b0be4e53dd1d75c68b` | The harness CLI's tests. |

The harness's 21 captures under `research/reproduce/expected/` are already registry `data`
entries, so they are in group B.

### Group B: what `research/frozen.json` marks as evaluator, data, batch or test (66)

**Evaluators (9):**

| File | sha256 | Frozen by (registry) |
|---|---|---|
| `research/benchmarks/checker_v2.py` | `d07b335560b21d88a814afb74b3b7777f65af6714574199b6e6a2cea7c9b2b28` | checker v2 0.2, EXP-0030 |
| `research/benchmarks/checker_v2_0_1.py` | `3a35d375159093d8a91e6aa5caa5877b6d630afd3f5a5c76aaec2fbc0b315ec0` | checker v2 0.1, EXP-0030 |
| `research/benchmarks/cross_context.py` | `4c84949ca15db7b1e7535ea85fe88c36888cb41209cddac2d6a59e55869fa8c5` | EXP-0024, after repairs a and b |
| `research/benchmarks/cross_context_v2.py` | `273dfbe64bb071f74dcf9a6310090cd42c6449d78eedfb2ad9f2f66156f3c886` | EXP-0034's task check |
| `research/benchmarks/forbidden_use.py` | `89a2ba1d0cd9e06817459094eeabf61c7f0733d1f25d266c20f2f5ceeb2910a9` | forbidden-use 0.1, EXP-0032 |
| `research/benchmarks/work_order.py` | `7f16f70556bc3478358e2a5221fe8591f5d0e21a46e2706f3300913824d1615b` | EXP-0015 to EXP-0018, EXP-0024 (checker v1) |
| `research/review/linker_batch.py` | `0864a81dd8cb58cbc8e40e5b468c60d0cef3b0eeb78f017e5466b345fa61a768` | the linker batch scorer (EXP-0045) |
| `research/review/render_batch.py` | `80eee7f27ac41e3fe214eb1b92de286f6f4540a330ff57c353f8357b0bf4e2d2` | REV-0005's batch scorer, version 2 |
| `research/review/render_batch_v3.py` | `7177a25de004b901ced665b4c9a2f7293235f541c6274d4ba478c52056831dea` | the batch scorer, version 3 (EXP-0041) |

**Held-back batches (5):**

| File | sha256 |
|---|---|
| `research/experiments/EXP-0032/adversarial_pass2_inputs.json` | `0c9bb8648ab099f1c842e28ebb4535407c734f6b917aceb3a4d07826f6687ae2` |
| `research/review/batches/REV-0002-checker-v2-0.2.json` | `e8bed8870892109708acb8bd0085d8b15c3ba6ffe7a60555e61b57e1cdd0fb49` |
| `research/review/batches/REV-0005-render02-values-0.1.json` | `ae699cb9693abc26fab6bfea640c12c41339a53ed638ef434bddff0487f24458` |
| `research/review/batches/REV-0007-render02-values-0.2.json` | `d1f9edb96570b5ec689c0cae8f03c12d3939cfbe8f344787a8e2e8f90abeb515` |
| `research/review/batches/REV-0009-linker-v2.json` | `688d72dedab14be8c9b25ffeec85553083a1581f13074529035035146f14c5de` |

**Test (1):** `tests/test_cross_context.py` `92b2abd487907e589cc078fb3057b4f5c83f85378727277e25075e1280dce190`.

**Data (51), by location** (each file's sha256 is in the JSON list; all 51 equal their registered
sha256 today):
- `research/benchmarks/cross_context_v1/`: 2 (EXP-0024's dev and held-out tasks);
- `research/benchmarks/cross_context_v2/`: 16 (EXP-0034's 14 frozen tasks and 2 merged files);
- `research/benchmarks/cross_context_v3/`: 9 (EXP-0044's 8 frozen tasks and the merged held-out file);
- `research/reproduce/expected/`: 21 harness captures;
- `research/experiments/EXP-0024/labels.json`, `research/experiments/EXP-0034/labels.json`: 2;
- `docs/protocol/conformance/linker-0.2.json`: 1.

### Group C: behaviour pins for product code (6)

ADR-0005 §3 chose to pin product modules "by behaviour, not by file hash"; these files are that
behaviour pin.

| File | sha256 | Reason |
|---|---|---|
| `tests/test_cycle1_packets.py` | `0873f95682c2e622da87cdd4b60cba70ca0ceb806bb2066af7bff3686b011ff3` | Pins the 0.1 path the runner reads handoffs with. |
| `research/experiments/exp_0024_packet_fingerprint.py` | `4c9d0194d106d6b08f04c9cafcdff29d48a6f52237a742b1e9dd5a4b63c444f9` | Prints the fingerprint of EXP-0024's 20 arm-3 and arm-3L packets. |
| `docs/protocol/conformance/digests-0.2.json` | `519d18d2c4986963562b5fb228920272d6a5e068d1bb0fb634abc066c692fda9` | Shared digest cases. |
| `docs/protocol/conformance/references-0.2.json` | `3e632118a56c3fd2673ed24188c61c8ce0650844dcd4718fcb9231b46d15839e` | Shared parser cases. |
| `docs/protocol/conformance/resolver-0.2.json` | `f8a3679f502058e242afc4d327803e07dfb411ac36ff29dffe22afa4cf50e4ec` | Shared resolver cases (D1, D2). |
| `docs/protocol/conformance/packets-0.2.json` | `5eead81f7f73d2b30179667ce2060aeca6673e41ef67a0dc256ffaeb3b1b6d28` | Shared packet cases. |

Pinning the conformance files freezes the draft defaults in the shared cases. Do it only after the
founder decides D1 to D8 (`governance/PROTOCOL_D1_D8_REVIEW.md`), or label the pin "draft 7, unreviewed".

### Group D: benchmark data that nothing covers (25)

The Cycle 1 and Cycle 2 data under `research/benchmarks/` that is neither in the manifest nor in
the registry (the final report's owner decision 8, "pin the unpinned Cycle 1 and Cycle 2 data"):
`elicitation_v2/` (4), `elicitation_v3/` (4), `paired_handoff_tasks_v1.json`,
`paired_handoff_tasks_v2.json`, `paired_handoff_prose_digest_v2.json`, the two `*_clar_relabel/`
sets (4 each), and seven pilot task files. Each is listed with size and sha256 in
`governance/GATES_AND_DATA_INVENTORY.md` §3.

### Group E: evaluators of recorded results that nothing covers (8)

| File | sha256 |
|---|---|
| `research/benchmarks/blind_sender.py` | `4d00afd4190d38ae01687dbd4cb9d982eee822ded18f150c7bfb308b3cab5a62` |
| `research/benchmarks/clar_relabel.py` | `09f0cdc4b1fdf14c6bb756e372fc415d67c0627734e41024a824fcc1cfeebcb9` |
| `research/benchmarks/combine_check.py` | `1aa6567b59164ba382fd78be1e9b59cc480c637a27baf42961f77285c1432d94` |
| `research/benchmarks/cue_ablation.py` | `252910dcff70afd6c917627433280dbac97146c25838a799bee89d33e73aa278` |
| `research/benchmarks/elicitation_v2_bench.py` | `9280aa0d928ab57d9b30d535769681ffc50ee6df95d6364d79cc2e94c0ae0241` |
| `research/benchmarks/multi_artifact.py` | `f1d202944724dc2157dd07ab4ceb9897ec3cbe95ae7ad5a7df20167ee8a968f8` |
| `research/benchmarks/prose_digest.py` | `276ddb02572304a83decade8040cf95a06c5eb55ce3af5e0c70a7a4a4e09414a` |
| `research/review/batch_score.py` | `4ca0299cfc902c472c52888e457c2dc403782441aca786871c880bdcdafc2257` (REV-0002's scorer) |

### Deliberately not proposed

- **`research/candidates/pool.json`**: live state. Sessions must still record `scored` and
  `rejected` steps (D-03); a byte pin would make every step a founder re-pin. Protect the rules
  (`research/pool.py`) instead, and see loophole L9.
- **`orchestrator/checkpoints/champion.json`**: the runner writes it on promotion; a manifest pin
  would fail the gate after every promotion. See loophole L7 for a runner-side check.
- **`orchestrator/state/run_state.json`**: git-ignored; see loophole L5.

### A trade-off the founder should decide explicitly

A byte pin of `research/frozen.json` makes **every new freeze a founder action**: a session that
freezes a new candidate adds an entry, which changes the file and fails the integrity gate. Two
options:
1. Pin it byte for byte, and re-pin at each freeze (strict; slow).
2. *(Proposed gate change.)* Pin `research/frozen.py` and its test, and give the integrity gate an
   append-only rule: every entry of the registry at the trusted commit must still be present,
   unchanged, and match its file. New entries are allowed. This **requires a human-approved gate
   change**.

## 5. Trust loopholes a candidate agent could use today, and proposed mitigations

None of these was exercised. They follow from the code quoted above and the runner's agent
command (`orchestrator/runner.py:62-74`).

| # | Loophole | Evidence | Proposed mitigation |
|---|---|---|---|
| L1 | `pin`'s only guard is `TBS_RUNNER_CHILD`. A child process can unset it in its own environment (for example inside `python3 -c`) and then run the pin code. | `gates/__main__.py:18`; `orchestrator/agent.py:101` | Treat the variable as an accident guard only. Trust comes from M2 and M4: a pin counts only at a founder-signed commit the runner recorded. |
| L2 | The agent may run any `python3` command (`Bash(python3:*)`), so it can write `gates/`, the manifest or `research/benchmarks/data/` through Python although the Edit and Write tools are denied there. The same route runs `git commit`, `push`, `tag` or `reset` through `subprocess` despite the Bash deny rules, with the git credentials of the user the runner runs as (the runner pushes as that user; which credential files exist on this machine was not checked). | `orchestrator/runner.py:67-73` | M3: an OS-level sandbox for every agent command. |
| L3 | `python3 -m gates check` passes `None` as the expected manifest hash, so it only compares files with whatever manifest is in the tree. Editing a protected file and the manifest together passes. | `gates/__main__.py:31`; `gates/gates.py:98` | M2: `check` compares the manifest with its content at a recorded trusted commit. |
| L4 | The runner imports the gate code from the agent-writable working tree, at the first gate run of each runner process, which comes after a session has ended. A session that rewrites `gates/gates.py` before that first gate run has its own code judge it, and the integrity gate checks itself. | `orchestrator/runner.py:431` | M1: run gates from a snapshot of a trusted commit, outside the working tree. |
| L5 | `orchestrator/state/run_state.json`, which holds `trusted_manifest_hash`, is in the agent's tree. The live runner overwrites the file at its next save, so an edit counts only if the runner later starts from the file (a crash, or a process that outlives the session). Narrow, but the anchor is in agent reach. | `orchestrator/runner.py:92`, `:159`, `:226` | Keep the trusted hash and commit outside the repository (or recompute them from M2's commit at each gate run). |
| L6 | The frozen registry is checked only by a unit test that is itself unpinned. Editing a frozen file together with its entry, or with the test, passes every gate. | `research/frozen.py:17-18`; final report, Limitations | Group A pins, or the append-only rule above (a gate change). |
| L7 | *(additional)* The benchmark gate compares with `orchestrator/checkpoints/champion.json`, a file in the tree. Lowering its `f1` makes a regression pass. | `gates/gates.py:158-159`; `orchestrator/runner.py:216-217` | The runner checks that the file at HEAD equals the version its own last promotion commit wrote, or keeps the champion outside the tree. |
| L8 | *(additional)* A protected file missing at pin time is pinned as `null`, and its absence then "matches". | `gates/gates.py:82`, `:105-106` | `pin` refuses if any protected file is missing (a gate change). |
| L9 | *(additional)* The pool's `promoted` step accepts any non-empty string as the owner approval reference. An agent can write one. | `research/pool.py:270-271` | Require the reference to name a dated entry in `governance/FOUNDER_DECISIONS_C05.md` present at a founder-signed commit; pin `research/pool.py`. |
| L10 | *(additional)* The `unit_tests` gate runs whatever is in `tests/`; only `tests/test_gates.py` is pinned. Deleting or weakening another test (the linker v1 hash test, the fingerprint test) passes. | `gates/gates.py:115-124` | Group A and C pins; M1 runs the pinned tests from the snapshot. |

> "Limit: an edit of a listed file together with this list still passes. Until the owner pins the registry in the trusted manifest, the Reviewer checks for that (ADR-0005 §3)." — research/frozen.py:17-18

### Proposed mitigations (proposals; the coordinating session is implementing runner-side ones separately)

- **M1. Run the gates from a trusted snapshot.** Before each gate run, extract the protected
  files from the recorded trusted commit into a directory outside the working tree (for example
  `git archive <trusted_sha> gates tests/test_gates.py research/benchmarks/elicitation_bench.py
  research/benchmarks/data | tar -x -C <dir>`), and run the gate code from there in isolated mode (`python3 -I`, through a small launcher that
  puts the snapshot first on `sys.path`, because `-I` ignores `PYTHONPATH`), passing the working tree
  only as the thing to check. The benchmark then runs the snapshot's `elicitation_bench.py` and data
  against the working tree's `tbs/`, the code under test. Never `import gates` from the tree.
- **M2. Compare the manifest with its content at a recorded trusted commit.** Record the trusted
  commit's SHA outside the repository when the founder approves a pin. At each gate run, compare
  the tree's manifest bytes with `git show <trusted_sha>:gates/TRUSTED_MANIFEST.json`, and hash the
  protected files against **that** manifest. Give `check` the same option (for example
  `--trusted <sha>`), so a session's own check stops passing `None`.
- **M3. An OS-level sandbox for the agent's commands.** Start the agent with `claude --settings
  <file>` and a sandbox that denies writes to `gates/`, `research/benchmarks/data/` and `.git/`
  (so refs and hooks cannot be rewritten) and denies reads of `~/.ssh` and `~/.config/gh` (so the
  agent cannot push with the owner's credentials). A sketch, with the key names the coordinating
  brief gives; **check them against the installed Claude Code version's settings documentation
  before use** (this session did not verify them, and some versions express file rules as Edit
  and Read permission rules that the sandbox enforces):

  ```json
  {
    "sandbox": {
      "enabled": true,
      "filesystem": {
        "denyWrite": ["gates/", "research/benchmarks/data/", ".git/"],
        "denyRead": ["~/.ssh", "~/.config/gh"]
      }
    }
  }
  ```
  Add `orchestrator/state/run_state.json` and `orchestrator/checkpoints/champion.json` to the write
  denials if they stay in the tree, and test the sandbox by trying (outside any real run) each
  loophole above.
- **M4. A signed or owner-authored pin commit.** The founder makes the pin commit, signed (`git
  commit -S`), with the allowed-signers file kept outside the repository; the runner refuses to
  start unless `git verify-commit <trusted_sha>` succeeds. Today the manifest's only commit,
  `a962713`, was authored as `Claude <noreply@anthropic.com>`, and `git log --format=%G?` prints
  `N` for it on this machine (no signature that git can verify here). No owner-authored pin exists.

## 6. The approval procedure (for the founder to run; nothing here was run)

Two decisions, which can be taken separately:
- **P1, the gate change:** whether to expand `PROTECTED` (which groups of §4), and whether to adopt
  any gate rule change (the append-only registry rule, L7, L8, M2's `check` option). Each
  **requires a human-approved gate change**.
- **P2, the pin:** pinning the result.

**Before.**
1. Stop the runner, and work in a clean checkout of the commit you reviewed, in a shell that is
   not a runner session: `env | grep TBS_RUNNER_CHILD` prints nothing.
2. `git status --porcelain` prints nothing; `git rev-parse HEAD` is the commit you reviewed.
3. `python3 -m research.frozen check` prints `ok: 240 entries, 0 problems` (or the count at that commit).
4. `python3 research/experiments/C05/governance_inventory.py --check` passes, and the sha256 values
   in §3 and §4 match `shasum -a 256 <file>` for the files you are about to pin. (`--check` holds at
   the commit this proposal was written on; if later commits changed listed files, rebuild with
   `--write` and review the diff first.)
5. `python3 -m unittest discover -s tests -t .` and `python3 -m research.reproduce --require-committed`
   pass (exit 0), then `python3 -m gates check` passes.

**The change and the pin.**
6. Apply the reviewed edit of `PROTECTED` in `gates/gates.py`, appending new paths at the end
   (`tests/test_gates.py:30` uses `PROTECTED[2]`, which must stay `gates/gates.py`).
7. Run `python3 -m gates pin` from the repository root. It prints `pinned N files; manifest <hash>`.
   Write down `<hash>`.

**After.**
8. `git diff --stat` shows only `gates/gates.py`, `gates/TRUSTED_MANIFEST.json` and any other gate
   file whose change you approved in P1.
9. Every entry of the new manifest equals the sha256 in this proposal (or, for a file that changed
   since, a value you reviewed); no entry is `null`.
10. `python3 -m gates check` passes (all 5 gates; `tests/test_gates.py:66-67` checks the pin).
11. Commit both files in one signed commit (`git commit -S`), push it, and read the remote ref back.
12. If a future run is ever authorized (D-07 allows none now), start it with `python3 -m
    orchestrator init`, which records the new manifest hash; and record the trusted commit SHA
    where M2 expects it.

**Recording the decision (by the founder only).** Add an entry under "Decisions recorded after this
file was written" in `governance/FOUNDER_DECISIONS_C05.md`, as that file's section "How a human
decision gets recorded" says. A draft the founder may use or discard (Claude Code has **not**
added it):

> *Draft, not added:* "YYYY-MM-DD — Trusted manifest re-pin. Decision: [approved / rejected / approved with changes] the expanded protected set [groups …] of `governance/PIN_PROPOSAL_C05.md`, and the gate rule changes [list or none]. Made by: [name]. Given in: signed commit [SHA] (manifest sha256 [hash])."

Until such an entry exists, the expanded set and every rule change above are **proposed rules**,
and the trusted manifest stays as it is (7 files, `111c36fa…`).

## How the quotes and code were checked

A throwaway stdlib script in the session's scratchpad compared every `> "…" — path:line` line
(whitespace collapsed, `\"` read as `"`) and every "Verbatim" block (line for line) with the cited
lines at `85dbf86`. The hashes were recomputed by `research/experiments/C05/governance_inventory.py`
and by `shasum -a 256`.

**Gates on the package's own commit.** On `2cd8e19`, the commit that added this package,
`python3 -m gates check` passed all five gates (`unit_tests`: 1,385 tests, OK, 1 skipped;
`benchmark_non_regression`: F1 0.9388, equal to the champion; 3 min 59 s). On a clean tree `check`
scans no file for secrets or size, so those two gate functions were also run directly on the five
added files; both passed. Later commits of this package change only its text.

---

## Addendum, 2026-11-06: status at `bf3ad7f` (added by runner session 3; the text above, written at `85dbf86`, is unchanged)

**Status: PENDING.** No human decision is recorded in `governance/FOUNDER_DECISIONS_C05.md`. Nothing
here is approved, and the pin has not been run.

**Why this addendum.** The independent governance review (`research/review/c05/governance/REVIEW.md`,
F1) found that §2 and the loophole table describe runner v1 as it was at `85dbf86`; runner v2 at
`bf3ad7f` changed several of the cited lines. The sandbox review (`research/review/c05/sandbox/REVIEW.md`)
then found new ways around the mitigations runner v2 added. Below is each loophole's status at
`bf3ad7f`. `gates/`, `research/pool.py` and `research/frozen.py` are unchanged between `85dbf86` and
`bf3ad7f` (`git diff --stat 85dbf86 bf3ad7f -- gates/ research/pool.py research/frozen.py` printed
nothing), so their line references above still hold.

| Loophole | Status at `bf3ad7f` | Evidence |
|---|---|---|
| L1 `pin` guarded only by `TBS_RUNNER_CHILD` | **Open in the gates code.** For the agent's own commands the OS sandbox denies writes to `gates/` (so a pin cannot write the manifest) and a deny rule refuses `python3 -m gates pin`; code the runner runs unsandboxed while gating could still run the pin code | sandbox review S2 (EPERM in all 5 protected directories) and F2 |
| L2 agent `python3` can write protected paths and run git through `subprocess` | **Closed for the agent's own commands** by the OS sandbox (no writes to protected paths, no network); **reopened after the session** by sandbox F2: the gates run agent-written tests and `tbs/` code unsandboxed with the runner's privileges | sandbox review S2, F2 |
| L3 `gates check` passes no expected manifest hash | **Open for a manual `python3 -m gates check`** (unchanged gates code). The runner's own gating passes the trusted hash, which it re-derives from git at the recorded trusted commit (`orchestrator/runner.py:379-381`, `:427-436`, recorded at init `:293-294`) | read by session 3 |
| L4 the runner imports gate code from the working tree | **Closed as written**: the runner runs the gates in a separate process from a snapshot of the trusted commit and refuses gate code that did not load from it (`runner.py:84-92`, `:903-919`). **A variant is open**: the snippet runs `import json` before it puts the snapshot on `sys.path`, with `cwd` the repository and without `-I`, so a root-level `json.py` forges every gate (sandbox F1, reproduced by session 3); and a planted `.pyc` in a writable `__pycache__` folder passes integrity (sandbox F3). The inventory's G5 proposed the snapshot *with* `python3 -I`; runner v2 implemented it without | `research/experiments/C05/session03/verify_sandbox_F1_F3.out` |
| L5 the trusted hash lives in agent-writable state | **Closed for the agent's own commands**: the runner's state is `orchestrator/state/runner/`, which the sandbox makes read-only for agents, and the runner re-derives the hash from git before gating (`_check_trust`, `runner.py:427-436`). Code run unsandboxed while gating could still write it (sandbox F2) | read by session 3 |
| L6 the frozen registry is checked only by an unpinned test | **Open** (unchanged code) | governance review G6, F5 |
| L7 the champion file is in the tree | **Closed for the agent's own commands** (the sandbox denies writes to `orchestrator/checkpoints/`); open to code run while gating (sandbox F2) | `runner.py:204`, `:376-377` |
| L8 a protected file missing at pin time pins as `null` | **Open** (unchanged code) | |
| L9 the pool's `promoted` step accepts any approval text | **Open**: the governance review's F5 shows `research.pool check` still passes when linker v2's rejection is removed or replaced by `promoted` | governance review F5 |
| L10 `unit_tests` runs whatever is in `tests/` | **Open, and wider than stated**: the gate also passes on exit status alone, so `os._exit(0)` in `tests/__init__.py` passes it with no tests run (sandbox F4), and the tests run unsandboxed (F2) | sandbox review F2, F4 |

**M1 to M4 at `bf3ad7f`.** M1 (trusted snapshot) and M2 (manifest compared at a recorded trusted
commit) are implemented in runner v2 for the runner's gating, with the gaps in L4 above. M3 (an OS
sandbox for the agent's commands) is implemented and held in every live probe (sandbox review S2),
but covers only the agent's own commands, not the code the runner runs for it (F2). M4's premise is
qualified by governance F4: the manifest's commit `a962713` carries an SSH signature by a key git
cannot verify here, so a signature alone does not show who made a pin commit; the founder has to
name the key (for example in an allowed-signers file) for M4 to work. The inventory's G1 to G9 are
not re-assessed here.

The fixes are runner and gate changes and need the founder: `research/proposals/runner_patches/README.md`.
