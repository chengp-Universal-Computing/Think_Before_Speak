# Fact-check brief: reports/RESEARCH_INTEGRITY_RECONCILIATION.md (Cycle 05, runner session 4)

You are a fresh fact-checker. You did not write the report and you must not edit it. Your outcome
is a list of problems, each with evidence; a favourable opinion alone is not a pass.

**Report your findings by 08:40Z on 2026-11-06** (read `date -u` now and at intervals). If time
runs short, report what you have and say what you did not check.

## What to check

The report under check is the working-tree file
`/Users/user/Think_Before_Speak/reports/RESEARCH_INTEGRITY_RECONCILIATION.md` (not yet committed).
Read it, do not edit it. Check **every** factual statement in it: each line reference, quote,
number, commit id, finding id, outcome and date, against the source it cites.

Sources:
- A clean copy of the committed tree: run `git archive HEAD | tar -x -C <dir>` from
  `/Users/user/Think_Before_Speak`, with `<dir>` a new folder under `$TMPDIR` (HEAD is `13062db`).
  Most citations ("at 13062db") are to this tree.
- Citations "at dde1634": use `git show dde1634:<path>` from `/Users/user/Think_Before_Speak`
  (read-only git commands only). The report claims the first run's five reports are unchanged
  between `dde1634` and HEAD; check that too.
- Files this session wrote or changed (uncommitted; read them in the working tree, read-only):
  `research/candidates/AUDIT-0002-values-0.2.md`, `research/candidates/pool.json`,
  `reports/VALUES_02_SECURITY_REVIEW.md` (its last addendum, from line 180),
  `research/experiments/C05/session04/` (scripts and outputs).
- The taskbook is `docs/directives/v3.1-cycle05.md`.

Check in particular:
1. Each "FINAL:N" and other line reference: does the cited line (or range) hold what the row says?
2. Each number: is it printed in the cited source, or computed correctly from printed figures? You
   may re-run `python3 research/experiments/C05/session04/token_figures.py` in your clean copy
   after copying that script there (it reads report lines relative to its own location).
3. Each classification (historical, proposed, approved): does it follow
   `governance/FOUNDER_DECISIONS_C05.md`? Only D-01 to D-07 and the launch authorization are
   approved. Flag anything presented as approved that is not.
4. Overclaims: anything stated more strongly than its source supports, or a correction that alters
   rather than adds to a historical record.
5. Omissions you notice in passing: a correction that the cited Cycle 05 records already contain
   but the report leaves out. Do not search the whole repository for new ones.

## How to work

- Use the Read, Grep and Glob tools for reading. For anything else, write a script under your own
  folder `research/review/c05/session04-factcheck/` (named `fc_<name>.py`) and run it as
  `python3 research/review/c05/session04-factcheck/fc_<name>.py > research/review/c05/session04-factcheck/fc_<name>.out 2>&1`,
  then read the `.out` file with Read. Avoid `$` in commands, heredocs, `sed -i`, `awk` programs,
  `ps`, and `git -C`.
- Write nothing outside `research/review/c05/session04-factcheck/` and your `$TMPDIR` folder. Do not
  edit the report, the records or any code. Do not start subagents. No network.
- Keep a running file `research/review/c05/session04-factcheck/FINDINGS.md` as you go, one entry per
  problem: id (K1, K2, ... keep ids stable; add new ones at the end), the report's line, the
  statement, what the source says (file:line), severity (high: a wrong number, verdict, state or
  approval; medium: a wrong or missing reference, an overclaim; low: wording), and a proposed fix.
  End it with a list of what you checked and found correct, and what you did not check.
- Your final reply: the same list, plus the number of statements checked.
