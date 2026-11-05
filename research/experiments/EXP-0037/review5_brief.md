# EXP-0037 fifth review: brief (runner session 60, 2026-11-04)

You are a fresh Reviewer of the TBS reproduction harness. Report by **23:12Z** (read `date -u`
first). Work read-only on tracked files: write only scratch files named
`orchestrator/state/s60_rev_<name>.py` and `.txt` (git-ignored), and run each as
`python3 orchestrator/state/s60_rev_<name>.py > orchestrator/state/s60_rev_<name>.txt 2>&1`, then
read the `.txt` with the Read tool. No `$` in commands, no heredocs, no pipes from `ps`. Do not
start subagents. Make no model calls.

## Scope

Two changes, neither reviewed yet:
1. **R4 (session 59, committed):** `git diff d8d98a7 51d1894 -- research/reproduce/__init__.py tests/test_reproduce.py research/experiments/exp_0037_mutations.py`.
   A sandboxed driver's changes to other files of its copy must make the case `differs`.
2. **The loose links of W1, W2, W3 and W11 (session 60, uncommitted):** `git diff 51d1894 -- research/reproduce/__init__.py tests/test_reproduce.py research/experiments/exp_0037_mutations.py tests/test_frozen_registry.py research/frozen.json`.
   - W11's last probe and W2: `EXP27_NOW` (a fact on `research/experiments/EXP-0037/review.md`
     line 280) and `EXP27_REJECTS` (a count on EXP-0029 line 312) for EXP-0027/mutations, and
     `reject_lines_hold` in the tests.
   - W1: `call_costs_hold` in the tests (call-costs' rows, total, and EXP-0024 line 1275).
   - W3: `writer_names_missing` in the tests (the case writers' `"added": []`).
   - Nine captures added to `research/frozen.json`.

The findings these answer are in `research/experiments/EXP-0037/review.md`: the second review's
W1, W2, W3 and W11, and the third review's W1 to W3 and W11 verdicts. Read them. **Do not read**
that file's two sections "R4 fixed (runner session 59 ...)" and "W1 to W3 and W11 linked; the last
captures frozen (runner session 60 ...)" until you have formed your own view; then check the
claims there.

## Questions

1. Does each new link fail for every wrong capture it is meant to catch? Build wrong captures in
   memory and call the tests' `links_hold`, `call_costs_hold`, `reject_lines_hold` and
   `writer_names_missing`. Which plausible wrong captures still pass? Rank by how likely a real
   re-capture or driver change would produce them.
2. Is each cited record line a real statement of the figure, made independently of the capture
   (not copied from it)? Check `review.md` line 280 against `research/experiments/EXP-0037/w2_history.py`
   and the git history it names, as far as you can without `git archive`.
3. Can any new check fail on a correct tree (a false failure), for example from rounding, row
   order, or a later edit of a cited record? Would that break the unit_tests gate?
4. R4: can a sandboxed driver still change its copy unseen (timing, symlinks, directories, the
   files the hook writes)? Does the fix change any other case's result?
5. Is each new mutant caught for the right reason, and is any fix left without a mutant?
6. Are the freeze entries right (path, sha256, the record line that states it)? Should any of
   the nine not be frozen?

## Rules

- **Do not run `python3 -m research.reproduce` or `tests.test_reproduce` on the live tree**: the
  Developer is editing files, and the harness fails any case during which a tracked file changes.
  Copy what you need to a temporary directory (`tempfile`) and run there.
- **Never open, list or search `research/benchmarks/cross_context_v3/`** or any file under it.
  Every Grep you run over the repository or `research/` passes the glob `!**/cross_context_v3/**`.
  Do not open `research/experiments/exp_0044_briefs.py`, `research/experiments/EXP-0044/author_brief_*.md`
  or `orchestrator/state/s55/`.
- Keep the ids of findings already written (add new ones at the end), as `F1`, `F2`, ...

## Output

Write your running findings to `orchestrator/state/s60_rev_findings.md` as you go: id, severity
(high, medium, low), where, what, and the evidence (the probe and what it printed). Your final
reply is that table, followed by a short verdict on each scope item and what you did not check.
