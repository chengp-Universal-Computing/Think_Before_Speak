# Brief: fresh-context check of the vNext benchmark infrastructure (Cycle 05, session 5)

You are a fresh reviewing context. You did not write the code below and you must not edit it.
This is a development-time check, not the cycle's formal independent review (that comes later,
from 13:04Z, by other contexts); still, report only what you can show.

## Where to work

- A clean copy is at `/tmp/claude-501/c05s05-review`: `git archive` of commit `dad4d48` plus the
  four new files below. Work **only** in that copy. Do not read or write anything under
  `/Users/user/Think_Before_Speak` except this brief.
- Put scratch scripts and their outputs inside the copy (for example
  `/tmp/claude-501/c05s05-review/scratch/`). Run them as `python3 scratch/NAME.py > scratch/NAME.txt
  2>&1` from the copy's root and read the `.txt` with the Read tool. Avoid `$` characters, heredocs
  and pipes into `ps`; a refused command is information, not something to route around.
- No network, no git commands, no model calls, and do not start subagents.
- Your findings go in your **final reply** (the harness refuses a subagent's Write of a findings
  file). Number them F1, F2, ... and keep the numbers stable if you revise.

## What to check

The four new files:

- `research/benchmarks/selected_fact_set.py`
- `research/benchmarks/vnext_harness.py`
- `tests/test_selected_fact_set.py`
- `tests/test_vnext_harness.py`

What they are meant to implement: `research/proposals/CONTEXT_SELECTION_VNEXT.md` §4.1 (the
Selected Fact Set fields and the mapping of D-01's categories) and §4.2 (Coverage Verification's
deterministic checks; selection and rendering as separate functions of one SFS; the C/D
fact-identity check), and taskbook `docs/directives/v3.1-cycle05.md` §11 (arms A to D; "Do not
compare packages containing different facts"; seeded randomized assignment; hash-verified
datasets; no confirmatory run in Cycle 05). The modules' docstrings state the choices they make
where the proposal is open; check the code against those claims too.

Questions (answer each PASS, FAIL or UNKNOWN, with the evidence you ran):

1. **Identity soundness.** Can two renderings that do not carry exactly the same facts (a fact
   missing, added, or changed in any rendered field, or extra free text) pass
   `selected_fact_set.identity`? Try to construct one: a prose text or a packet (with a valid
   digest, built with `tbs.packet02.build`) that passes against an SFS it does not match. Also:
   can a **valid** SFS (one that `problems` accepts) fail to render, or fail its own identity
   check (a parse ambiguity in the prose lines, the packet names, keys, statements or questions)?
2. **Validation against the proposal.** Do `problems` and `span_problems` enforce what §4.1 and
   §4.2 say, and what the module's choices 1 to 5 say? Holes or over-strict rules that refuse
   legal input the proposal allows (taskbook §5: "Do not solve the issue by silently discarding
   legal input data")?
3. **Canonical hash.** Is `sfs_digest` independent of the order the sender wrote facts, sources and
   derived ids in, and sensitive to every field? Anything non-deterministic or platform-dependent?
4. **Seeded assignment.** Is `vnext_harness.assignment` deterministic, independent of the Python
   version, balanced as its docstring claims, and is `verify_assignment` able to detect a changed
   record?
5. **Dataset manifests.** Does `dataset_manifest` / `verify_manifest` detect every added, missing or
   changed file? Gaps (symbolic links, special files, empty directories, case, file names that
   are not valid UTF-8)?
6. **Tests.** Run `python3 -m unittest tests.test_selected_fact_set tests.test_vnext_harness` in the
   copy and report the result line. Does each negative control test what its name says (would
   it still pass if the check it targets were removed)? Do any tests do network, git or credential
   work, write outside temporary directories, or depend on the time or the machine?
7. **Anything else** that would make this infrastructure unfit as the basis of a preregistered
   benchmark (for example a way for arm C or D to carry information the other lacks that the
   check cannot see).

For each finding: severity (high, medium, low), the file and line, a reproduction you ran (command
and output), and a proposed fix. Report by **09:20Z** (read `date -u`); if time runs short, report
what you have and mark the rest UNKNOWN.
