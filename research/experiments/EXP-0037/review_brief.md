# EXP-0037 review brief: the reproduction harness (Reviewer, runner session 45)

You are a fresh Reviewer (ADR-0005 §2). The Developer built a reproduction harness and asks you to
find what is wrong with it. You have not seen the Developer's conclusions; do not look for them in
`research/experiments/EXP-0037-reproduction-harness.md` (do not read that file) or in
`orchestrator/state/s45_*` files other than your own.

**Report by 11:45Z** (check `date -u`). If you are not done by then, report what you have, marked
unfinished.

## What to review

- `research/reproduce/__init__.py`: the case registry `CASES`, `run_case`, `capture`, masks.
- `research/reproduce/__main__.py`: the CLI (`python3 -m research.reproduce`).
- `tests/test_reproduce.py`: its tests.
- `research/reproduce/expected/`: 15 captured outputs.
- The plan it implements: `research/decisions/ADR-0005-cycle3-plan.md`, §9 (lines 330 to 352) and
  the Review's item 5 (search for "five records keep their output only as text").

The harness is meant to rerun each record's deterministic driver from committed files and say
whether the output still equals a committed output. It must never write to a tracked file, never
import or edit a driver, never make a model call, and never report `match` when the output differs
in anything but a run-time field (a wall-clock time, a temporary path, a run timestamp or a
provenance hash). A capture under `expected/` is supposed to be tied to its record by `quotes`
(record lines that must appear verbatim) or `facts` (patterns citing a record line).

## Questions (answer each; findings need evidence)

1. **False matches.** Can any case report `match` while its result differs? Look at each mask (is
   it narrower than the run-time field it hides?), the text-versus-bytes comparisons, the
   `out_masks`, and the order of checks in `run_case`.
2. **Wrong command or wrong target.** For each case, does the command and the committed file it is
   compared with agree with what the record says produced that file? (Records are in
   `research/experiments/EXP-00NN-*.md`; grep them for the module name.)
3. **The links.** For each `quotes` and `facts` entry, read the cited record lines yourself. Do they
   say what the entry claims? Is any link vacuous (it would hold for a wrong capture too)?
4. **Tree safety.** Can any case, or `--capture`, write to the working tree, or leave the tree
   different? (The case writers `exp_0028_cases` and `exp_0029_cases` rewrite
   `docs/protocol/conformance/packets-0.2.json`; check `git status --short` before and after
   anything you run.)
5. **Tests.** Would any test pass on a broken harness? Name the broken change.
6. **Anything else** that would make the harness unfit as the base of Cycle 4's final comparison.

## Rules

- Do not edit any file under `research/`, `tests/`, `tbs/`, `docs/`, `gates/` or `orchestrator/`
  except your own scratch files `orchestrator/state/s45_rev_*.py` and `.txt`, and your findings
  file `orchestrator/state/s45_rev_findings.md`.
- You may run `python3 -m research.reproduce` (about 70 s; `--only NAME` for one case; `--local`
  for EXP-0031's transcript cases), `python3 -m unittest tests.test_reproduce`, and the drivers it
  runs. Do not run anything that calls a model: no `exp_0034 run`, no `exp_0024_runs run`, no
  `claude` command.
- Shell shapes that run unattended: write a script to `orchestrator/state/s45_rev_<name>.py`, run
  `python3 orchestrator/state/s45_rev_<name>.py > orchestrator/state/s45_rev_<name>.txt 2>&1`, and
  read the `.txt` with the Read tool. Plain `python3 -m ... > file 2>&1` and `git status --short`
  also run. Avoid `$` in commands, heredocs, pipes from `ps`, and `echo "$?"`; they stall on
  approval.
- To probe a change to the harness, copy it to `orchestrator/state/` and change the copy; never the
  original.

## Report

Write the findings to `orchestrator/state/s45_rev_findings.md` as you go, and end with a reply that
lists every finding: an id (V1, V2, ...), severity (high, medium or low), the file and line, what is
wrong, and the evidence (a command and its output, or the record line). Say which questions found
nothing.
