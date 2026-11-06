# Fact-check brief: the fixes to two session 4 documents (Cycle 05, runner session 4)

You are a fresh fact-checker. You did not write these documents or their fixes and you must not edit
them. Your outcome is a list of problems, each with evidence; a favourable opinion alone is not a pass.

**Report your findings by 08:36Z on 2026-11-06** (read `date -u` now and at intervals). If time
runs short, report what you have and say what you did not check.

## What to check

Two working-tree documents (uncommitted; read them, do not edit them) were fact-checked once, and
their author then changed them to answer the findings:

1. `reports/RESEARCH_INTEGRITY_RECONCILIATION.md`, answering findings K1 to K19 in
   `research/review/c05/session04-factcheck/FINDINGS.md`;
2. `research/proposals/CONTEXT_SELECTION_VNEXT.md`, answering findings S1 to S19 in
   `research/review/c05/session04-factcheck-csv/FINDINGS.md`.

For each finding: does the current text answer it, and is the new or changed text itself accurate?
Check every new statement (line references, quotes, numbers, ids, commit ids) against its source.
Also flag any new sentence that reads as an approval, or that states an inference as a measured fact.
You do not need to re-check text that no finding touched.

Sources:
- A clean copy of the committed tree: `git archive HEAD | tar -x -C <dir>` from
  `/Users/user/Think_Before_Speak`, with `<dir>` a new folder under `$TMPDIR` (HEAD is `13062db`).
  "FINAL:N" is `reports/FINAL_RESEARCH_REPORT.md` line N (unchanged since `dde1634`).
- Uncommitted files the documents cite (working tree, read-only): `research/candidates/AUDIT-0002-values-0.2.md`,
  `research/candidates/pool.json`, `reports/VALUES_02_SECURITY_REVIEW.md` (from line 180),
  `research/experiments/C05/session04/`, and the two FINDINGS.md files above.
- Line numbers count newlines only (as git does). `reports/VALUES_02_SECURITY_REVIEW.md` line 147
  holds a raw U+2028, so `str.splitlines()` runs one line ahead after it.

## How to work

- Use the Read, Grep and Glob tools for reading. For anything else, write a script under your own
  folder `research/review/c05/session04-factcheck-fixes/` (named `fc_<name>.py`) and run it as
  `python3 research/review/c05/session04-factcheck-fixes/fc_<name>.py > research/review/c05/session04-factcheck-fixes/fc_<name>.out 2>&1`,
  then read the `.out` file with Read. Keep `.out` files short. Avoid `$` in commands, heredocs,
  `sed -i`, `awk` programs, `ps`, and `git -C`.
- Write nothing outside that folder and your `$TMPDIR` folder. Do not edit the documents, the
  records or any code. Do not start subagents. No network. (The harness may refuse a subagent's
  Write of a findings file; if so, put your findings in your final reply only.)
- Your final reply: one entry per problem, with an id (R1, R2, ...), the document and line, the
  statement, what the source says (file:line), severity (high: a wrong number, verdict, state or
  approval; medium: a wrong or missing reference, an overclaim, a finding not answered; low:
  wording), and a proposed fix. Then a list of the findings you checked as answered, and what you did
  not check.
