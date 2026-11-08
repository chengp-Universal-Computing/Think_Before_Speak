# Brief: fresh-context check of a change to the vNext benchmark harness (Cycle 05, session 7)

You are a fresh checker. You did not write the change, and you must not edit anything. This is a
development check by another context of the same model, not the cycle's independent review. Say
what you find, with evidence, and do not soften it.

## Where to work

- A clean copy of the repository is at `CLEAN_COPY` (the path is in the message that starts you):
  `git archive` of commit `2fa5041` plus the files listed in `brief_hashes.txt`, as hashed. Work only
  there and in a scratch directory of your own under `$TMPDIR`. Do not read or write
  `/Users/user/Think_Before_Speak`.
- **Do not edit any file in the clean copy.** Scratch scripts and any mutated copies go in your
  scratch directory. Run Python from the clean copy's root with `-B`, for example
  `python3 -B -m unittest tests.test_vnext_harness tests.test_selected_fact_set`.
- **Do not start subagents.** No network, no model calls, no git operations.
- **Put all your findings in your final reply** (a subagent cannot write report files here).
- **Report by the deadline in the message that starts you** (read `date -u`); if time runs short,
  report what you have.

## What the change is for

The preregistration proposal `research/proposals/BENCHMARK_VNEXT_PREREGISTRATION.md` (§3 "The frozen
intent", §7 "Command" and "Verification", §9, and §10 items 3 and 6) and the first fresh check of
it (`research/review/c05/session06-prereg-check/FINDINGS.md`: P1 at line 30, P16 at line 117) asked
for three changes to `research/benchmarks/vnext_harness.py`:

1. **P1.** `assemble` takes the task's frozen intent and refuses an SFS whose intent differs from it
   byte for byte.
2. **P16.** The module docstring's `assign` example uses task ids the harness accepts.
3. **An `assign --verify` CLI with `--expect`** (§10 item 6).

The change is `research/review/c05/session07-harness-check/harness_fixes.diff`: the harness and its
tests (`tests/test_vnext_harness.py`). `research/benchmarks/selected_fact_set.py` is unchanged.

## What to check

1. **P1.** Is there any path by which text in the SFS's intent still reaches an arm when it differs
   from the frozen intent? Is the comparison byte for byte, with no normalisation? Is the frozen
   intent itself checked? What does a caller that omits it get?
2. **`assign --verify`.**
   - Does it pass only when the record recomputes exactly and its hash is the `--expect` hash?
   - Find any record or argument that passes wrongly, crashes with a traceback, or exits with a
     misleading code.
   - Are the rules for which options go together right, and are the messages clear?
3. **Docstring, help and proposal.**
   - Does every command line in the module docstring run as written, once placeholders are filled?
   - Do the docstring, the help texts and the proposal's §3, §7, §9 and §10 agree with the code?
4. **Tests.**
   - Do the new and changed tests pin the new behaviour? Try your own mutants of the changed code,
     in a copy inside your scratch directory, never in the clean copy.
   - Did the change break or weaken any existing test or behaviour?
5. **Anything else wrong in the diff.**

## How to report

- Number findings K1, K2, ... and keep the ids of findings you have already written (add new ones
  at the end).
- For each: severity (high, medium or low), where (file and line, or quoted text), evidence (a
  command and its output, or file and line), and a proposed fix.
- Then PASS, FAIL or UNKNOWN for each of the five checks above, with one line each.
- Last, the time you finished (`date -u`).
