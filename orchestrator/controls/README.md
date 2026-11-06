# Runner controls

Frozen copies of earlier runner versions, kept as experimental controls (CLAUDE.md rule 5).
Do not edit them; a change makes a new control directory.

## `runner_c04/`: the runner of the 48-hour run (`run-976d7098`)

Copied unchanged from commit `dde1634` (tag `tbs-cycle-04`) on 2026-11-06 (Cycle 05), before the
runner was repaired (`research/experiments/EXP-0051-runner-recovery.md`). The EXP-0038 drill
(`research/experiments/exp_0038_recovery_drill.py`) imports this copy, so its pins keep
documenting runner v1's defects R1 to R5, E6, E7 and E9.

| File | sha256 (identical to `git show dde1634:orchestrator/<file>`) |
|---|---|
| `runner.py` | `0161c3eef5f100e87d95129e5263064e12b4ec470f205f7288b951e2f5f9cefa` |
| `agent.py` | `e9edc961860a1115e8ebcd484dd6aae5248c57f1b055f2cbe1a66c3a6a38a40c` |
| `gitops.py` | `ac0162203fa476a084fcc2f5658d1b0e87fb08f3beb9ef8f61ebc8be6bf858f2` |
| `ledger.py` | `497e2b85f4230ccbe421a27300fff80221dd8fe1e94b927d7bd337fcee36e19e` |
| `state.py` | `a135194381d84ffe199eef8bd83d9b44d86d46d8643f9773a592ff812cb905c6` |
| `clock.py` | `9f697b9ff7ebed28bf250dde83ada16142095ce6d24a41666fafcfdad2f1f831` |

`__init__.py`, `cycles.json` and `session_prompt.md` are copied too, so the control's
`build_prompt` reads the same goals and template as the original. `tests/test_runner_controls.py`
checks every hash against git.
