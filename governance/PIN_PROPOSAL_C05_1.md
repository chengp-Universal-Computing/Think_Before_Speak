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

- `gates/gates.py` changed: candidate code runs in a sandboxed disposable copy; the benchmark is
  scored by the gate from trusted data; `unit_tests` needs a "Ran N" line, an OK line and the
  trusted count; files are hashed only if regular.
- `gates/isolation.py` is new: the copy and the macOS Seatbelt profile.

So the integrity gate fails on the remediation branch (`changed: ['gates/gates.py',
'gates/isolation.py']`), and so does the pinned `tests/test_gates.py`
(`test_repo_manifest_matches_protected_files`). That is the intended state until a person re-pins:
no candidate can make the gate code it is judged by trusted.

## 2. The exact protected set and hashes (decision P1)

(Filled in from the final commit; see §7 for how to check every value yourself.)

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

(Filled in after the independent reviews.)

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

(Filled in from the final commit.)
