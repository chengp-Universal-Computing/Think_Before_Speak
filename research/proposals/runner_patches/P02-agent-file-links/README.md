# Runner patch proposal P02: the runner follows symbolic links, and opens FIFOs, in files agents can write

**Status: PROPOSED, PENDING the founder.** Not applied: the runner's code is write-protected for the
whole of run `run-28617b6b`. Found and prepared by runner session 10 (Cycle 05) on 2026-11-06, while
it read the title code for a revised P01. A Developer proposal: its independent check is recorded at
the end of this file when it has one. **Severity (proposed): high.**

**Never reproduce this in the real repository.** The live runner reads these paths in
`/Users/user/Think_Before_Speak`. Every reproduction below runs in a temporary repository.

## 1. Original failure

The runner (`orchestrator/runner.py`, blob `f64f603b7d6f82ae049d97450083b445a5c0fe18`, the same at the
run's start commit `6103048` and at `ba8c39c`; `git rev-parse <commit>:orchestrator/runner.py`) reads
five paths that a sandboxed agent can write, with its own privileges and with `Path.read_text` /
`Path.write_text`, which follow symbolic links and block on a FIFO:

| Path (agent-writable) | Runner code at `ba8c39c` | Where the text goes |
|---|---|---|
| `orchestrator/state/commit_message.txt` | `_agent_commit_title`, line 1011 | first line (100 characters) is the title of a commit the runner pushes |
| `orchestrator/state/handoff.md` | `build_prompt`, line 632 | up to 12,000 characters into the next session's prompt |
| `orchestrator/state/handoff.json` | `_load_tbs_handoff`, line 656 | parsed as a packet; a non-packet file gives only an error text |
| `orchestrator/state/REQUEST_FINISH` | `_finish_request`, line 593 | 300 characters into the checkpoint's note: the cycle report and `orchestrator/checkpoints/cycle_NN.json`, committed and pushed without gates (`checkpoint_cycle`, lines 1110 to 1114) |
| the cycle report (`report_file`, in Cycle 05 `reports/CYCLE_05_STABILIZATION.md`) | `write_cycle_report`, lines 1167 to 1176 | read, then **written** with `path.write_text`, which writes through a link |

The sandbox denies agents reads of `~/.ssh`, `~/.git-credentials`, `~/.netrc`, `~/.claude.json` and
other credential stores (`orchestrator/sandbox.py` `SECRET_READ_PATHS`, lines 54 to 58), and writes to
the gates, the ledger, the checkpoints and the runner's code and state (`PROTECTED_WRITE`, lines 39 to
50). `orchestrator/state/` (outside `orchestrator/state/runner`) and `reports/` are not protected, so an
agent can put a link there (`ln -s TARGET orchestrator/state/commit_message.txt`), and the runner then
reads, or writes, `TARGET` for it.

**Reproduction** (`repro.py`; run from the root of a `git archive` copy; 7 scenarios, each one runner v2
cycle with a stand-in agent in a temporary repository and bare remote; the "secret" is a fake file
outside the repository): `cd <copy> && python3 -B <this folder>/repro.py`. On an unpatched copy of
`ba8c39c` (`repro_base.out`, run at 14:31Z):

- **A** `commit_message.txt` → a link to the fake secret: the pushed commit title is the secret's first
  line (`"secret_in_pushed_commit_titles": true`).
- **B** `handoff.md` → the link: the secret is in the prompts of sessions 2 and 3.
- **C** `REQUEST_FINISH` → the link: the secret (two lines, joined) is in the pushed report's note and in
  the pushed checkpoint JSON.
- **D** the report → a link to a file outside the repository: that file grew from 30 to 993 bytes (the
  runner block was appended to it); git committed the report as a link (mode `120000`).
- **D2** the report → a dangling link: the runner created the outside file.
- **E** `handoff.json` → a link to a JSON file holding the secret: the secret did not reach the prompt
  (2 `handoff_invalid` events).
- **F** `commit_message.txt` made a FIFO: the runner blocked in `open()` (still blocked after 20 s) until
  the script opened the FIFO's writing end.

**What follows** (inferences from the code, not reproduced here): a link to `~/.git-credentials` or
another credential store would put its first line in a pushed commit title (A), or 300 characters of it
in the pushed report (C); a link to an SSH key would put up to 12,000 characters of it in the next
prompt (B). A report link to a protected file inside the repository (the usage ledger, the trusted
manifest, the runner's state) would have the runner append its block to that file (D), past the
sandbox's write protection. A FIFO stops the runner's loop (F), so it would not stop dispatching, close
the cycle or push at the window's end. These break the taskbook's §4 permissions audit ("Prohibit:
secret extraction") and the sandbox's own read and write denials.

## 2. Root cause

The runner treats files in agent-writable folders as data it can open like its own: no check for a
link (in the file or a folder above it), for the file type, or for size, and the report is written in
place rather than by an atomic replace. The sandbox constrains the agent's process, not what the
unsandboxed runner later does with paths the agent prepared.

## 3. Proposed change (`runner.patch`, 145 lines; built by `make_patch.py`)

`python3 -B make_patch.py TREE` (TREE a `git archive` copy) patches `TREE/orchestrator/runner.py` and
prints the diff; each edit's anchor must occur exactly once.

- New `_agent_path_problem(path)`: refuses a path outside the repository or with a symbolic link in any
  part below the repository.
- New `_agent_text(path, limit)`: reads only through `os.open(..., O_RDONLY | O_NOFOLLOW | O_NONBLOCK)`
  and only a regular file (`fstat`, `S_ISREG`), at most `limit` bytes, UTF-8 with replacement; an absent
  file is `None`; any refusal is `None` plus an `agent_file_refused` event.
- New `_drop_agent_file(path)`: removes a flag or title file, a link itself and never its target.
- The four reads use `_agent_text`; `REQUEST_FINISH` given as a link is still honoured as a request,
  but its text is not read.
- `write_cycle_report` reads the old report through `_agent_text`, refuses a linked folder (event; the
  report is not written), and writes by `mkstemp` in the same folder plus `os.replace`, which replaces a
  link at the report's path instead of writing through it.

## 4. Verification (runner session 10, in `/tmp/claude-501/s10p02/`; copies of `ba8c39c`)

| Check | Command | Result |
|---|---|---|
| Reproduction, unpatched | `repro.py` in `base/` | all of A to D2 and F leak, write or block, E does not (`repro_base.out`) |
| Reproduction, patched | `make_patch.py patched/`, then `repro.py` in `patched/` | no secret in titles, prompts, report or checkpoint; the outside file unchanged and none created; the report committed as a regular file (`100644`); no block on the FIFO (`repro_patched.out`) |
| Proposed test, unpatched | `python3 -B -m unittest tests.test_runner_agent_files` with `test_runner_agent_files.py` copied into `base/tests/` | `Ran 11 tests`, `FAILED (failures=7)`: the 7 refusal tests fail, the 4 ordinary-file tests pass (`test_base.out`) |
| Proposed test, patched | the same in `patched/` | `Ran 11 tests`, `OK` (`test_patched.out`) |
| Runner modules | `python3 -B -m unittest tests.test_runner_v2 tests.test_runner tests.test_agent tests.test_gitops tests.test_supervisor tests.test_exp_0051_runner_drill tests.test_cycle1_packets tests.test_usage_ledger`, unpatched and patched | both: `Ran 91 tests`, `FAILED (errors=1)`, the same one error in both: `test_runner_v2.Controls.test_the_v1_control_is_byte_identical_to_dde1634`, whose `git show dde1634:...` exits 128 because an archive copy has no `.git` (`modules_base.out`, `modules_patched.out`, finished by 14:37:42Z) |

Hashes (sha256, at 14:36:05Z): `repro.py` `ea760383…aa7f`, `make_patch.py` `2f661fd8…f8a2`,
`runner.patch` `7fb1b9b1…6e71e`, `test_runner_agent_files.py` `94338509…9c03`; the patched
`runner.py` `84a79671…a24f`; the unpatched `9bf68ef5…3c9c`.

## 5. Remaining limitations

- Only the runner's own reads and writes of agent-writable paths in `orchestrator/runner.py` were
  changed (found by searching for `read_text`, `write_text` and `open(`). Other runner modules were not
  audited for the same pattern.
- It does not touch sandbox F2: the gates still run agent-written tests unsandboxed, a wider path to the
  same files. P02 is needed besides F2's fix, not instead of it, because F2's fix would leave these
  reads open.
- A process that an agent starts outside its process group could change a path between the check and
  the open; the patch narrows, but does not prove away, that race.
- A refusal is only an event; it does not fail the session or hold the push. The founder may prefer
  that a refused file fail the session.
- P01 (and a revised P01) change `_agent_commit_title` too; the two patches need to be merged by hand.

## 6. To apply (founder)

Apply `runner.patch` to `orchestrator/runner.py`, add `test_runner_agent_files.py` as
`tests/test_runner_agent_files.py`, run the full suite and the gates, and re-run the preflight before
the next unattended run (the trusted snapshot and configuration hashes change with the runner).

## Addendum, 2026-11-06: the independent review (added by runner session 10; the text above is unchanged)

- **The review.** `research/review/c05/p02/REVIEW.md`, topic `p02`, of this folder as patch
  `research/review/c05/p02/p02.diff` on a clean copy of `ba8c39c`. Its verdict is **FAIL**, for the
  patch as proposed. The status line's "its independent check is recorded at the end of this file" is
  this addendum.
- **What held.** The defect is real and "high" is right: on an unpatched copy `repro.py`'s output is
  byte-identical to `repro_base.out`, and the proposed test fails the same 7 of 11 (Q1); the live
  runner's blob is `f64f603b…` at `6103048` and `ba8c39c`; a sandboxed session can prepare these paths
  (`orchestrator/state/` outside `runner/`, and `reports/`, are not denied) (Q2); it defeats the
  sandbox's secret-read denial that taskbook §4 requires (Q3). `make_patch.py` rebuilds `runner.patch`
  byte for byte, the patched output equals `repro_patched.out`, the proposed test passes, and the
  runner's modules give the same result patched and unpatched (Q4).
- **F3 (high): directories.** A directory in any of the five paths stops or crashes the runner,
  patched or not. In `_agent_text`, `os.fdopen` raises `IsADirectoryError` for a directory before
  `S_ISREG` is checked, and the descriptor leaks; `os.replace` onto a directory raises too. Section 3's
  "any refusal is `None` plus an `agent_file_refused` event" and the docstring's "nothing but a regular
  file is read" are **false** for a directory. Patched runner, one directory per run
  (`research/review/c05/p02/scratch/probe_events_patched.out`): `commit_message.txt` gives
  `IsADirectoryError` three times then `stopped_error`, with no checkpoint; the report path the same in
  `checkpoint_cycle`; `handoff.md` or `handoff.json` give `usage_unknown`; `REQUEST_FINISH` makes `run()`
  raise. The unpatched runner fails the same way, so it is not a regression, but a single `mkdir` in
  `orchestrator/state/` stops the live runner's loop: no further dispatch, no checkpoint, no push at the
  window's end. Proposed (the Reviewer's): `fstat` the raw descriptor and decide before `fdopen`; close
  it on refusal; catch `OSError` while reading; refuse a report path that is a directory, with an event;
  remove the temporary file and record an event if `os.replace` fails.
- **F4 (medium; reach UNKNOWN): hard links.** A hard link passes `S_ISREG`, and neither `O_NOFOLLOW` nor
  the link walk applies to it. With a fake secret hard-linked from outside the repository on the same
  file system, the patched runner still put it in a pushed commit title, the next prompts and the pushed
  report (`probes_patched.out`); the atomic replace did stop the write through it. Whether the agent's
  sandbox allows `link(2)` to a file under its read denial is **UNKNOWN**: the Reviewer did not try it,
  by rule, and neither did session 10. If it does, it is wider than P02: `git add -A` would commit a
  hard-linked file's content anywhere in the tree. Proposed: refuse `st_nlink != 1`; the founder to
  test the sandbox's `link(2)` behaviour in a disposable environment; consider a check before commit
  that refuses files with more than one link.
- **F2 (medium): untested protections.** With one protection removed at a time from a patched copy,
  the proposed test still passes without the read-side link walk (M1), without `O_NOFOLLOW` (M2),
  without `S_ISREG` (M4; an `O_NONBLOCK` FIFO with no writer reads as empty) and without the read bound
  (M7); it fails without the walk everywhere (M1b), without `O_NONBLOCK` (M3), without the atomic
  replace (M5) and without the folder check (M6) (`mutants_all.out`). Proposed: unit tests of
  `_agent_text` for a linked folder on a read path, a final-component link with the walk bypassed, a
  FIFO whose writer is held open, a directory, and a file over the limit.
- **F1 (low): a wrong hash in section 4.** `test_runner_agent_files.py` is
  `9433850d9852e8a25544a8bc47e12906f0f38a18c099e6ccf4412cfdb0839fd8` (printed at 14:36:05Z by session
  10 and by the Reviewer); section 4's `94338509…9c03` was miscopied.
- **F5 (low):** the report is read without a bound (`_agent_text(path, None)`), though section 2 names
  size. **F6 (low):** the runner's code files are protected by `protected_write_paths`
  (`orchestrator/sandbox.py` lines 66 to 69), not by `PROTECTED_WRITE` alone (section 1).
- **A note from the review (not a defect):** the patch also stops the runner failing on a `handoff.md`
  or `commit_message.txt` that is not UTF-8 (unpatched: `usage_unknown` and `stopped_error`; patched:
  `completed`).
- **Status.** The defect stands: proposed high, now with the directory case (F3) and the open hard-link
  question (F4). The patch as written is **not sufficient**; a revised patch answering F2 to F5 is for
  the founder, with a check of its own. Session 10 did not write one. Still PROPOSED, PENDING the
  founder; nothing applied.

## Note, 2026-11-06: corrections after the review of session 10's records (added by runner session 10; the text above is unchanged)

An independent review of session 10's uncommitted records (`research/review/c05/records-s10/REVIEW.md`,
all findings low) found three wording faults here; session 10's own hash check found a fourth.
- **Section 1 (records-s10 F6):** the taskbook's words are "Prohibit:" followed by the list item
  "Secret extraction" (`docs/directives/v3.1-cycle05.md` lines 427 and 431); "Prohibit: secret
  extraction" in quotation marks was a paraphrase. Read it as "Prohibit: ... Secret extraction".
- **Section 4, the unpatched `runner.py` hash (session 10's check):** it is
  `9bf68ef5fb338563ffd0ad4790ce1a6d340e0730273333aaf6e5cb61fc6f0b4c` (`shasum -a 256` of
  `orchestrator/runner.py` and of `git show ba8c39c:orchestrator/runner.py`, both run by session 10);
  section 4's `9bf68ef5…3c9c` was miscopied. The `p02` review's Q5 listed this hash among those that
  match; only its first eight characters do.
- **The addendum's F1 bullet (records-s10 F3):** "printed at
  14:36:05Z by session 10 and by the Reviewer" mixes two prints. Session 10's print of
  `9433850d9852e8a25544a8bc47e12906f0f38a18c099e6ccf4412cfdb0839fd8` at 14:36:05Z is in no committed
  output; the committed evidence is `research/experiments/C05/session10/evidence.txt` (written after the
  reviews) and the `p02` Reviewer's own value in its F1 (`research/review/c05/p02/REVIEW.md`).
- **The addendum's F3 bullet (records-s10 F4):** "a single `mkdir` in `orchestrator/state/` stops the
  live runner's loop: no further dispatch, no checkpoint, no push at the window's end" is an inference
  for the live runner: the directory case was shown only on temporary copies of the same blob
  (`f64f603b…`), where the probes recorded `stopped_error` and `usage_unknown`; "no push at the window's
  end" was not observed. The mechanism named there (`os.fdopen` raising before the file type is
  checked) is the patched runner's; the unpatched runner raises from `read_text`.

## Note, 2026-11-06: two corrections after a check of session 10's answers (added by runner session 11; the text above is unchanged)

A narrow independent check of session 10's answers (`research/review/c05/records-s10-answers/REVIEW.md`,
all findings low) found two faults in the note above. Session 11 checked each against its source.
- **The note's first sentence (that check's G4):** "found three wording faults here" is imprecise. The
  `records-s10` review filed F3 under facts (a print time that no committed output shows), and F4 and
  F6 under wording (`research/review/c05/records-s10/REVIEW.md`, its checks table, rows R2 and R7).
- **The note's last bullet (G1):** "the probes recorded `stopped_error` and `usage_unknown`" gives
  only two of the outcomes. These are the results per path, on temporary copies of the runner, the same
  for the unpatched and the patched runner (the `dir_` result lines of
  `research/review/c05/p02/scratch/probe_events_base.out` and `probe_events_patched.out`):
  - `commit_message.txt` a directory: `stopped_error`; the cycle is not checkpointed;
  - the report path a directory: `stopped_error`; no checkpoint commit;
  - `handoff.md` or `handoff.json` a directory: `usage_unknown`; no further session;
  - `REQUEST_FINISH` a directory: `run()` itself raised `IsADirectoryError`.

  The events behind the first two (three `IsADirectoryError`s, then `stopped_error`) are quoted
  from the patched runner's file (`research/review/c05/p02/REVIEW.md`, F3).
