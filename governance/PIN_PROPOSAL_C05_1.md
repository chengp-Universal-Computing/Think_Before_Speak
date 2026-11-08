# Gate Pin proposal, Cycle 05.1 (PENDING the founder)

- **Status: PENDING.** Prepared in the attended Cycle 05.1 session on 2026-11-08 under the founder's
  decision `governance/FOUNDER_DECISION_C05_1_RECEIVED.md` ("Do not execute `gates pin`
  automatically. Prepare the exact final protected set, hashes, provenance mechanism, and proposed
  immutable or append-only registry rules for my review").
- **Nothing was pinned.** No session ran `python3 -m gates pin`. `gates/TRUSTED_MANIFEST.json` is the
  Cycle 05 pin, byte for byte (7 files; sha256 of the manifest in §2). The values below were computed
  in memory by `research/experiments/C05_1/pin_values.py` from the commit named in §2, and nothing was
  written.
- It extends `governance/PIN_PROPOSAL_C05.md` (Cycle 05, still PENDING). That proposal's
  expanded protected set (its §4, groups A to E) and its loopholes L1 to L10 stay open choices; this
  one says which of them the Cycle 05.1 repairs closed, and adds what the repairs need.

## 1. Why a re-pin is needed now

The Cycle 05.1 repair of G08 changed the trusted gate code:

- `gates/gates.py` changed:
  - candidate code runs in a sandboxed disposable copy;
  - the benchmark is scored by the gate from trusted data;
  - `unit_tests` decides from counts a trusted driver prints with a per-run token (no failures or
    errors, at least the trusted count, exit status 0). That is a check on an honest candidate's own
    tests, not a security boundary (report §6.1);
  - files are hashed and read only if regular.
- `gates/isolation.py` is new: the copy, its bounds and the macOS Seatbelt profile.
- `gates/__main__.py` changed: `check` reads `git status -z`, so files with unusual names are still
  scanned by `no_secrets` and `file_size`. The `pin` branch is unchanged, apart from using the module's
  `os` import.

So the integrity gate fails on the remediation branch (`changed: ['gates/__main__.py', 'gates/gates.py',
'gates/isolation.py']`), and so does the pinned `tests/test_gates.py`
(`test_repo_manifest_matches_protected_files`). That is the intended state until a person re-pins:
no candidate can make the gate code it is judged by trusted.

## 2. The exact protected set and hashes (decision P1)

The protected set is `gates.gates.PROTECTED` at the remediation branch: the Cycle 05 set plus the new
`gates/isolation.py`. It has 8 files, and no file is missing (none would be pinned as `null`).

| File | sha256 | Since the Cycle 05 pin |
|---|---|---|
| `gates/__init__.py` | `dea315379f4f3dceb0eb7392e199f1fc1840484adea9219427dddd6ac97f349a` | unchanged |
| `gates/__main__.py` | `dba198b17268175c54d06e7dc9baca5170def0023f70469dd2b6b596cbe8e1cb` | changed |
| `gates/gates.py` | `ded8385bce450b0d9a2368b962e71c412515c7ae0ab295d73fb8e01e91a641f7` | changed |
| `gates/isolation.py` | `cd8e1b3d2129c769ff9be388006b223f22a0c15a070d2c92265007a98f08ec08` | changed |
| `research/benchmarks/elicitation_bench.py` | `a268096722fe3fd99953333a3c6f9adf402738e1bb758762fc284efde7c9db58` | unchanged |
| `research/benchmarks/data/elicitation_v1.jsonl` | `09f8cc010675cb92718f980cf8ae9efa2522749c524418135b2e1893e02a06a0` | unchanged |
| `research/benchmarks/data/elicitation_holdout_v1.jsonl` | `1b1d68f6213d67f65703428d3d98227e2ec5e4be185fed8a5c0da3ff07a35b63` | unchanged |
| `tests/test_gates.py` | `558afb5216d04c3812a3ab12ecbfb1c11fd834c135a540f3c37a1b043a3b7930` | unchanged |

- The manifest `pin` would write is shown in §7. Its sha256, which the runner records at `init`, is
  `c64bf11d6b72d7f1c92b4f50262b46bbed4fc324dd9d416830734e7b27dd7145`.
- The manifest committed now (the Cycle 05 pin, 7 files) has sha256 `111c36fa807db5b94126639e4541299f8d651ef198e2a6efab1f7ee16766ab68`.
- The values are from commit `4f007d1`. The gate files are unchanged from there to the final commit (report §9). If a later
  commit changes a gate file, `research/experiments/C05_1/pin_values.py` prints the new values, and
  the report (`reports/C05_1_REMEDIATION.md` §9) names the commit they were checked at.

**Not proposed here (open choices from `governance/PIN_PROPOSAL_C05.md`):** the expanded set of its §4
(groups A to E, 118 files). That proposal stays PENDING as it was; this re-pin does not depend on it.

## 3. Provenance: how the runner knows a pin is the founder's (decision P2, proposed)

Today a pin is trusted because the runner takes `trusted_ref = HEAD` at `init` and derives the
manifest hash from that commit. Anyone who could make that commit could make a pin. Proposed:

1. **Signed pin commits.** A re-pin is a commit that changes only `gates/` files and
   `gates/TRUSTED_MANIFEST.json`, signed by the founder's key (`git commit -S`, SSH or GPG).
2. **An allowed-signers file outside the repository**, owned by the founder (for example
   `~/.config/tbs/allowed_signers` for SSH signing). Agents cannot write it: the agent sandbox allows
   writes only in the working tree and the temporary directory, and the gate sandbox only in its
   private directory.
3. **`init` refuses an unsigned or unregistered pin.** At `init` (and again at every `run`, as
   `_check_trust` does now for the manifest hash), the runner finds the newest commit at or before
   `trusted_ref` that changed `gates/TRUSTED_MANIFEST.json`, runs
   `git -c gpg.ssh.allowedSignersFile=<file> verify-commit <that commit>`, and checks the pin registry
   (§4). If either fails, it refuses to start, as it now refuses uncommitted gate changes.

This is a proposal: none of it is implemented, because it changes how trust is established and the
founder asked to review it first.

## 4. Proposed append-only pin registry (decision P3, proposed)

A new file `governance/PIN_REGISTRY.jsonl`, one JSON object per line:

```
{"seq": 1, "date": "YYYY-MM-DD", "manifest_sha256": "...", "files": {"gates/gates.py": "...", ...},
 "pin_commit": null, "decision": "governance/FOUNDER_DECISIONS_C05.md, entry of YYYY-MM-DD",
 "approver": "the owner", "prev": null}
```

Rules:

- **Append-only.** A line, once committed, never changes and is never removed. Each line's `prev` is
  the sha256 of the previous line's bytes (the first line has `prev: null`), so any edit breaks the
  chain from that line on.
- **Signed appends.** A commit that adds a line is signed by an allowed signer (§3). The line's
  `pin_commit` is filled by the next line (or left `null` for the newest), because a commit cannot
  name its own hash.
- **What the runner checks** (proposed, at `init`): the chain is intact; the newest line's
  `manifest_sha256` equals the sha256 of `gates/TRUSTED_MANIFEST.json` at `trusted_ref`, and its
  `files` equal that manifest's entries; the registry at `trusted_ref` starts with every line the
  registry had at the previous run's `trusted_ref` (recorded in the run state); and the commit that
  added the newest line verifies (§3).
- **What a session cannot do:** add, change or remove a line (any change breaks the chain or the
  signature check); change a protected file (the integrity gate); change the gate code that judges
  it (the snapshot).

The same pattern answers the Cycle 05 proposal's open trade-off for `research/frozen.json` (its §4,
"A trade-off the founder should decide explicitly"): entries become append-only lines with a hash
chain, and the integrity gate checks that every entry at the trusted commit is still present and
matches its file. That is a gate change and also needs a decision.

## 5. What Cycle 05.1 closed, and what stays open

The table is against the loopholes of `governance/PIN_PROPOSAL_C05.md` §5 and the Cycle 05 sandbox
review.

| Item | Status after Cycle 05.1 |
|---|---|
| Root-level stdlib-named modules forge the gate process (sandbox F1) | Closed: `-I`, `cwd` the snapshot, stripped environment (each pinned by a test) |
| Planted `.pyc` (sandbox F3) | Closed: empty cache prefix, `-B`, no `.pyc` copied, caches protected from the agent |
| Agent code run with the runner's privileges (sandbox F2) | Closed: the gate sandbox (`gates/isolation.py`) |
| The benchmark scored by candidate code | Closed: trusted scoring from the snapshot's data |
| L2: an agent writes `gates/` through Python | Closed in Cycle 05 by the agent's OS sandbox (unchanged) |
| L4: gate code imported from the working tree | Closed in Cycle 05 by the snapshot (unchanged) |
| L5, L7: trusted hash and champion in agent reach | Closed in Cycle 05 (runner-owned state; checkpoints protected) |
| L10: `unit_tests` runs whatever is in `tests/` | Narrowed: structured, token-tagged counts and the trusted test count. Still forgeable by deliberate candidate code (report §6.1) |
| L1: `pin`'s only guard is an environment variable | Open: P2 (signed pin commits) would make an agent's pin worthless |
| L3: `gates check` compares with the manifest in the tree | Open (a gate change; not proposed here) |
| L8: a missing protected file is pinned as `null` | Open; this pin has no missing file |
| L6, L9: the registry and the pool's approval reference | Open (the Cycle 05 proposal's items) |

## 6. Procedure for the founder (nothing here was run)

1. In a shell that is not a runner session (`env | grep TBS_RUNNER_CHILD` prints nothing), check out
   the reviewed remediation commit; `git status --porcelain` prints nothing.
2. Check the values in §2: `python3 -B research/experiments/C05_1/pin_values.py` prints them, from
   the files in the tree, without writing anything; compare them with §2 and with `shasum -a 256`.
3. `python3 -m unittest discover -s tests -t .`: everything passes except
   `test_repo_manifest_matches_protected_files` (the pin itself).
4. If you approve P1, run `python3 -m gates pin`. It prints `pinned 8 files; manifest <hash>`; the hash
   must equal §2's.
5. `git diff --stat` shows only `gates/TRUSTED_MANIFEST.json`. Run the suite again: now everything
   passes, and `python3 -m gates check` passes all 5 gates.
6. Commit the manifest in one signed commit, push it, and read the remote ref back.
7. Record the decision in `governance/FOUNDER_DECISIONS_C05.md` (only the owner adds entries).

## 7. How the values were computed

- Command: `python3 -B research/experiments/C05_1/pin_values.py`, run at commit `4f007d1`. It imports
  `gates.gates` from the tree and calls `build_manifest`, which hashes each protected file. It then
  serializes the result exactly as `python3 -m gates pin` does (`json.dumps(m, indent=2,
  sort_keys=True) + "\n"`). It writes nothing.
- The manifest text a pin would write:

```
{
  "files": {
    "gates/__init__.py": "dea315379f4f3dceb0eb7392e199f1fc1840484adea9219427dddd6ac97f349a",
    "gates/__main__.py": "dba198b17268175c54d06e7dc9baca5170def0023f70469dd2b6b596cbe8e1cb",
    "gates/gates.py": "ded8385bce450b0d9a2368b962e71c412515c7ae0ab295d73fb8e01e91a641f7",
    "gates/isolation.py": "cd8e1b3d2129c769ff9be388006b223f22a0c15a070d2c92265007a98f08ec08",
    "research/benchmarks/data/elicitation_holdout_v1.jsonl": "1b1d68f6213d67f65703428d3d98227e2ec5e4be185fed8a5c0da3ff07a35b63",
    "research/benchmarks/data/elicitation_v1.jsonl": "09f8cc010675cb92718f980cf8ae9efa2522749c524418135b2e1893e02a06a0",
    "research/benchmarks/elicitation_bench.py": "a268096722fe3fd99953333a3c6f9adf402738e1bb758762fc284efde7c9db58",
    "tests/test_gates.py": "558afb5216d04c3812a3ab12ecbfb1c11fd834c135a540f3c37a1b043a3b7930"
  },
  "schema": "tbs.trusted-manifest/0.1"
}
```

- To check a value yourself: `shasum -a 256 <file>`, and for the manifest, save the text above to a
  file and `shasum -a 256` it.
