# Cycle 05.1 final evidence (commit 4f007d1)

All runs used commit `4f007d19c2353945190c3c9ecf4b395532d4126d` (`code.txt`: `rev-parse` and a clean
`git status` of the `--no-hardlinks` clone), on 2026-11-08 between 10:50:29Z and 11:14:37Z (`times.txt`).
No model calls were made, and only temporary repositories were written.

| File | What | Result |
|---|---|---|
| `sigkill.json`, `sigkill.stdout` | `python3 -B -m research.experiments.exp_0051_sigkill`, run in the clone | 14 of 14 verdicts PASS; exits -9, 4, 0; active 206.5 s, paused 0, wall 234.0 s |
| `reproduce/`, `reproduce.stdout` | `research/experiments/C05_1/reproduce.py --candidate 4f007d1`: the candidate's `tests/test_c05_1_*.py`, unchanged, on clean archives of `35a144b` and `4f007d1` | 152 tests fail on the base and pass on the candidate; 23 pass on both (controls); 0 fail on the candidate. Per test: `reproduce/summary.json` |
| `negative_controls.json`, `.stdout` | `research/experiments/C05_1/negative_controls.py --commit 4f007d1`: the real gates, through the runner's trusted gate process, in a disposable clone whose manifest is re-pinned there only | C0 to C10 PASS; C11 RESIDUAL (the documented `unit_tests` limit, report §6.1) |
| `full_plain_tail.txt` | `python3 -B -m unittest discover -s tests -t .`, in the clone | 1765 tests; 1 failure, `test_repo_manifest_matches_protected_files` (the pin, PENDING the founder) |
| `full_sandboxed_tail.txt` | the same suite inside the gate sandbox (`gates.isolation.workspace`) | 1765 tests; the same single failure; 26 skipped (probes that need their own sandbox or a second Seatbelt layer) |
