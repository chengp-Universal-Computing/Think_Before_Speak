# EXP-0046 instrument review: brief for a fresh Reviewer (runner session 61, 2026-11-04)

You are a fresh Reviewer. You have no context beyond this brief and the files it names. Your job is
to find defects in a **deterministic measuring instrument**. You are not reviewing the renderings it
measures.

## What to review

`research/experiments/exp_0046_fidelity.py` checks two fidelity properties of four renderings of
`tbs.packet/0.2` documents (its module docstring states them in full):
- **P1**: every value of a kept field appears.
- **P2**: no rendered line reads as a heading or field line that the packet does not have there,
  and labels read as the right concept. P2 uses a strict reader (rules R1 to R7).

The renderings it checks:
- `tbs.packet02.render_markdown` in `tbs/packet02.py`;
- `tbs/candidates/render02_values.py` (values 0.1);
- `tbs/candidates/render02_values_0_2.py` (values 0.2);
- `tbs/candidates/render02_compact.py` (compact; P1 only).

Other inputs:
- `research/experiments/EXP-0046/kept_fields.json`, the fields each rendering keeps, fixed before
  the first run;
- the committed output, `research/experiments/EXP-0046/results.json`;
- the tests, `tests/test_exp_0046_fidelity.py`;
- the record, `research/experiments/EXP-0046-fidelity-properties.md`;
- REV-0006's findings on values 0.2, `research/review/records/REV-0006.json`, with their inputs in
  `research/experiments/exp_0040_rev_repro.py`.

Look for, in this order:
1. **False failures.** The check reports a line as forged or lost, or a label as misread, when a
   careful reader would read the rendering correctly. A common cause would be an expected
   structure (`expected_items`, `field_items`, `clarify_sources`, `label_mentions`) that does not
   match what the rendering's docstring says it writes. Check each rendering separately.
2. **Missed failures.** A rendering drops a kept value, or forges or loses a heading or field line,
   and the check reports nothing. Include P1 weaknesses (presence by accident, the whitespace
   normalisation, the `\#` handling, JSON forms) and reader rules that are too lenient.
3. **Errors in the generator** (`seeded_case`):
   - an ingredient that is not put where its tag says;
   - a tag that does not match the packet;
   - a packet a rendering cannot be blamed for.
4. **The record's claims.** Check every number and claim in
   `research/experiments/EXP-0046-fidelity-properties.md` against `results.json` and the code.
   Recompute them with your own script.
5. **The tests.** Find any test that would pass with a broken instrument.

## Rules

- **Read-only.** Do not edit, create or delete any file except your own scratch files, named
  `orchestrator/state/s61_rev_<name>.py`, `orchestrator/state/s61_rev_<name>.txt` and
  `orchestrator/state/s61_rev_findings.md`.
- Do not run git. Do not start subagents. Make no model calls. Do not run
  `python3 -m research.reproduce`, `python3 -m gates`, the mutation checks or the full test
  suite. You may run `python3 -m unittest tests.test_exp_0046_fidelity` and
  `python3 -m research.experiments.exp_0046_fidelity` (with `--check FILE`), which write nothing
  unless given `--out`. Never pass `--out`.
- **Command shapes**, because this session runs unattended and other shapes stall:
  - write a script to `orchestrator/state/s61_rev_<name>.py`;
  - give it `import sys; sys.path.insert(0, "/Users/user/Think_Before_Speak")` at the top;
  - run it as `python3 orchestrator/state/s61_rev_<name>.py > orchestrator/state/s61_rev_<name>.txt 2>&1`;
  - read the `.txt` with the Read tool.

  No `$` anywhere in a command, no heredocs, no pipes into `grep`, `head` or `ps`, and no `cd`.
  Prefer the Read and Grep tools for reading files.
- **Blindness (binding).** Never open, list or search:
  - `research/benchmarks/cross_context_v3/`, `orchestrator/state/cc_v3/` or `orchestrator/state/s55/`;
  - `research/experiments/exp_0044_briefs.py`;
  - `research/experiments/EXP-0044/author_brief_*.md`.

  When you Grep under `research/`, pass the glob `!**/cross_context_v3/**`, or name the files.
  Never use a glob that matches folder names (such as `*`).
- **Keep running notes** in `orchestrator/state/s61_rev_findings.md` as you go, one finding per
  entry. Keep the ids of findings already written (F1, F2, ...) and add new ones at the end.
- **Report by 00:15Z on 2026-11-05** (check `date -u`), even if unfinished. Say what you did not
  check.

## Your final reply

For each finding give:
- an id (F1, F2, ...);
- a severity (high: the record's main result changes; medium: a count changes; low: wording,
  robustness or a test gap);
- a one-sentence summary;
- the minimal input;
- the call;
- observed against required;
- the script that reproduced it.

Then list what you checked and found sound, and what you did not check. State the number of tool
uses and any deviation from these rules.
