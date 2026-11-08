# Fact-check brief: research/proposals/CONTEXT_SELECTION_VNEXT.md (Cycle 05, runner session 4)

You are a fresh fact-checker. You did not write the proposal and you must not edit it. Your outcome
is a list of problems, each with evidence; a favourable opinion alone is not a pass.

**Report your findings by 08:38Z on 2026-11-06** (read `date -u` now and at intervals). If time
runs short, report what you have and say what you did not check.

## What to check

The document under check is the working-tree file
`/Users/user/Think_Before_Speak/research/proposals/CONTEXT_SELECTION_VNEXT.md` (not yet committed).
It is a design proposal: its design choices are not facts to check, but every statement about what
an earlier record, report or file says or measured is. Check each one: line references, quotes,
numbers, arm names, experiment and finding ids, and statements of what exists in the code.

Sources:
- A clean copy of the committed tree: run `git archive HEAD | tar -x -C <dir>` from
  `/Users/user/Think_Before_Speak`, with `<dir>` a new folder under `$TMPDIR` (HEAD is `13062db`).
- "FINAL:N" citations are to `reports/FINAL_RESEARCH_REPORT.md` at `dde1634`; that file is unchanged
  at HEAD, so the clean copy serves (check this with `git diff --stat dde1634 HEAD -- reports/FINAL_RESEARCH_REPORT.md`,
  read-only, from `/Users/user/Think_Before_Speak`).
- Two cited files are uncommitted; read them in the working tree, read-only:
  `reports/RESEARCH_INTEGRITY_RECONCILIATION.md` and `research/candidates/AUDIT-0002-values-0.2.md`.
- The taskbook is `docs/directives/v3.1-cycle05.md`; the founder's decisions are
  `governance/FOUNDER_DECISIONS_C05.md`.

Check in particular:
1. Each cited line or range: does it hold what the proposal says?
2. Each number: is it printed in the cited source?
3. The diagnosis (§3): is each cause supported by the cited records, or stated more strongly than
   they support? Is the "not supported as a cause" paragraph fair to the records?
4. Status: the proposal must not read as approved, built or measured anywhere. Flag any sentence
   that does.
5. Statements about existing modules (§4.3): do the named files exist, and is each description
   consistent with the file's own docstring?

## How to work

- Use the Read, Grep and Glob tools for reading. For anything else, write a script under your own
  folder `research/review/c05/session04-factcheck-csv/` (named `fc_<name>.py`) and run it as
  `python3 research/review/c05/session04-factcheck-csv/fc_<name>.py > research/review/c05/session04-factcheck-csv/fc_<name>.out 2>&1`,
  then read the `.out` file with Read. Keep `.out` files short: print the lines you need, not whole
  files. Avoid `$` in commands, heredocs, `sed -i`, `awk` programs, `ps`, and `git -C`.
- Write nothing outside `research/review/c05/session04-factcheck-csv/` and your `$TMPDIR` folder. Do
  not edit the proposal, the records or any code. Do not start subagents. No network.
- Keep a running file `research/review/c05/session04-factcheck-csv/FINDINGS.md` as you go, one entry
  per problem: id (S1, S2, ... keep ids stable; add new ones at the end), the proposal's line, the
  statement, what the source says (file:line), severity (high: a wrong number, finding or status;
  medium: a wrong or missing reference, an overclaim; low: wording), and a proposed fix. End it with
  a list of what you checked and found correct, and what you did not check.
- Your final reply: the same list, plus the number of statements checked.
