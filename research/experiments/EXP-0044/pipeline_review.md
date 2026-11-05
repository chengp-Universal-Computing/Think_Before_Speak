# EXP-0044 pipeline review of the dev run (runner session 59, 2026-11-04)

- **Reviewed:** the one dev run (plan §7, step 5; record section "The dev run (step 5; session 59
  …)"), its outputs under `research/experiments/EXP-0044/runs/`, and the code that made them.
  Hashed at 21:42:13Z, before the launch:
  - the driver `research/experiments/exp_0044.py`, version 2, `26691773b317…` (the version the dev
    run used; its full sha256 is written into the EXP-0044 record only at the registration);
  - the analysis code `research/experiments/exp_0044_analysis.py`, version 2, `ba0be9021384…`;
  - `tests/test_exp_0044_driver.py` `8ab760415a7e8c5e1a9148643323193fe09e515c16bbecd9abfb52965e006f1a`
    and `tests/test_exp_0044_analysis.py` `c0e789d137837755548394f6f10733af2ebd3bde01e7a61bc7959b2872bfa99d`;
  - the run's files: `dev_run_log.txt` `788cb0c1a39a439f48839bf1b8695203938c86a975d900d64f9cad3b15bc1cce`,
    `spend.json` `1d66f67c59f029c573da4e1f2e832f09867d2f03d266a6bfa117de2081b3f0e8`,
    `material_dev.json` `77ce3ec471cd1bbf23516037a96006ec5671186baaa479736f0010711afef88b`,
    `validity_dev.json` `f18d9e1f42e6b179579f9a30b27c69420f37466cb1990d75f9f9ec8b41d4f684`,
    `dev/haiku.json` `fcce4d0f9877825e7cf1de82a75b8681b8afcf9d21946ca177d9ba65e8f4c2b0` and
    `dev/sonnet.json` `3b74a279977c6f77592907e22f994e319ed94dd032dd75d384915d3b1cfe57f2`.
- **Brief:** `research/experiments/EXP-0044/pipeline_review_brief.md`, sha256
  `a4ba36f6b50314cf1eb5d36a75c805a8c2909e4bb05883bdc85afecf5b3e9a0d`, hashed at 21:42:13Z. It told
  the Reviewer to skip the record's own account of the dev run.
- **Reviewer:** a fresh general-purpose subagent, launched at about 21:42:20Z with a prompt that
  named only the brief and a 22:08Z deadline. Its notes say it started at 21:42:19Z; it reported
  at about 21:52Z, after 575.9 s, 59 tool uses and 193,969 tokens, by the Agent tool's report. The
  ledger misses these.
  - It made no model calls, ran none of the driver's `run`, `material` or `validity` commands, and
    no held-out command.
  - It opened nothing on the held-out paths.
  - It edited no tracked file and started no subagents.
  - Its scratch files are `orchestrator/state/s59_rev_pipe*` (git-ignored). `report()` ran there on
    relabelled dev rows with stand-in gold, in `orchestrator/state/s59_rev_pipe_out/`.
- **Independence:** partial. The Reviewer is the same model family as the Developer, with a
  different prompt and inputs. No verdict rests on its opinion alone.
- **Its overall reading:** nothing high. No wrong material, prompt or arm; no cap breach; no wrong
  score; no held-out text in the counts files.

## Findings and what was done

| Id | Severity | Finding | Done |
|---|---|---|---|
| V2 | medium (a leak, if it fires before the gold verdicts) | When the CLI's stdout is not JSON, `paired_handoff.py:317` makes the error `exit N: <last 300 characters of stderr, or of stdout if stderr is empty>`, and `exp_0024_runs.py:226` logs it as `err=…`. Receivers and gold calls use this path. In the gold run (step 8, before the verdicts), the session could see up to 300 characters of a held-out gold reply in the log. Found by reading the code; not seen on dev (all 28 log lines say `err=-`) | **Fixed in the driver's version 3.** On every held-out phase (any held-out task, or the gold and heldout phases), `run_phase` wraps the log with `quiet_errors`, which shows a call's error by its length (`err=<N characters, in the chunk record>`); the error stays in the chunk record. Nothing else changed: prompts, arms, material, records and scoring are as in version 2. Regression tests: `test_held_out_logs_show_no_error_text` (a gold run whose calls raise a marked string: no log line holds it, every call line is shortened, the record keeps it) and `test_quiet_errors_keeps_lines_without_an_error` |
| V1 | low | The reused EXP-0034 analysis counts `H` tasks only (`exp_0034_analysis.py:55-58`, frozen), so on the dev ids every row-based part is empty (tasks 0, NaN). On rows relabelled `HD11` and `HD12`, every function, and `report()` end to end with stand-in gold, matched the Reviewer's own recount | Not changed: the held-out ids all start with `H`. `exp_0044_dev.py` relabels the dev rows, as `exp_0034_dev.py` did |
| V3 | low | The held-out gate checks the dev chunks' `arms`, not their `driver_sha256`, so after a fix the held-out run accepts dev chunks of the earlier version | Not changed, and stated: P4 asks for one dev run, made here with version 2. Version 3 changes only the held-out log (V2), so the dev run still checks everything the held-out run sends, records and scores |
| V4 | low (P23) | Linker v2's visible mistakes on dev: on D11's sender workspace "the paging escalation policy" links to a sandbox-only rule, and D11's 3S2 packet then matches 5 forbidden checks against 3S's 3 (haiku's 3S2 artifact keeps out 5 of 8 forbidden values against 8 of 8); on D12's author workspace "the meeting-room booking rules" links to a list of people; "the decision log" at the end of "the third tier from the decision log" is not linked (REV-0008's F2 pattern). Q9's condition 4 fails on dev for Q9 (11 against 6) and Q9L (10 against 8), as P18 expected | Not changed: by P23, v2 runs as frozen, and defects found after the addendum are reported |
| V5 | low | The rows store `prompt_chars`, not the prompt or its sha256 (inherited from EXP-0024's `run_jobs`). All 28 match the rebuilt prompts by length; a change that kept the length would not show | Not changed: stated. The prompts are deterministic functions of the frozen tasks, the stored sender and writer replies and the pinned code, so they can be rebuilt |
| V6 | low | `attempts` (`exp_0034.py:520-560`, frozen) allows up to 4 calls per sender or writer task (2 attempts, each rerun once on a model mismatch); plan §7's table counts at most one retry. In the worst case the cap would stop later phases | Not changed: stated. The Reviewer's projection at dev prices is about USD 6.58 for the whole run, and about USD 8.56 with one retry per sender and writer, both under the USD 10 cap. The cap stops new calls, and no verdict is made on a phase that did not finish |

## The material, by the Reviewer (question 1)

Rendered characters / carried required values; the prompt characters equal what the run sent.

| Task | 2 | 3 | 3S2 | 3S | 5 | 3L2 | 3L |
|---|---|---|---|---|---|---|---|
| D11 (8 required, B 520) | 11,074 / 7 | 3,217 / 7 | 5,162 / 8 | 4,577 / 4 | 3,260 / 8 | 2,997 / 3 | 2,796 / 1 |
| D11 prompt characters | 12,011 | 4,153 | 6,098 | 5,513 | 4,197 | 3,933 | 3,732 |
| D12 (6 required, B 485) | 10,769 / 4 | 2,962 / 4 | 8,553 / 6 | 6,752 / 6 | 3,186 / 6 | 3,619 / 4 | 3,483 / 4 |
| D12 prompt characters | 11,740 | 3,932 | 9,523 | 7,722 | 4,157 | 4,589 | 4,453 |

Size ratios: 3S2/3S 1.1278 (D11), 1.2667 (D12), pooled 13,715 / 11,329 = 1.2106, within 1.25;
3L2/3L 1.0719, 1.0390, pooled 6,616 / 6,279 = 1.0537. No v2 packet is byte-identical to its v1
packet. On D12, 3S2 has no unresolved mention, and 3L2's status becomes `ready`.

## What the Reviewer verified

- All 28 jobs rebuilt with the driver's functions have the stored keys and prompt characters; arm
  3S2 uses the sender's workspace and 3L2 the author's, through
  `packet02_linker_v2.compile_message`; 3S, 3S2 and 3L2 sit in arm 3L's slot, and 5 in arm 4's.
- 28 rows, none missing, skipped or in error; `rescore_mismatches` finds 0 differences; every
  reported model equals the requested one.
- `spend.json`: cap 10; the total 0.814559 equals the sum of its 6 entries, which equal the
  records' costs; nothing counted twice; no journal left over.
- Every record carries the driver's sha256 and CLI version `2.1.317`; both dev chunks record the
  arms `2, 3, 3S2, 3S, 5, 3L2, 3L`.
- `material_report` and `validity_counts` recompute exactly; the only strings in those files are
  `D11`, `D12`, `claude-opus-5-5` and `needs_clarification`.
- No timeout (longest calls: a sender at 52.5 s, limit 600 s; a receiver at 20.5 s, limit 300 s);
  the sender replies parse fully; the writers are within 1.2 B; no reply is cut short (four
  haiku replies open a yaml fence and never close it, and checker v1 still reads them).
- The 72 tests of the two modules passed.

## What it did not check (its list)

- Linker v2's rules line by line; it judged v1 against v2 from their output on the two dev tasks.
- The CLI's reported costs against a price list.
- The opus gold cost per call, which is an estimate (the dev run has no opus receiver).
- `report()` with suspect checks and verdicts: its stand-in gold had none.
- The journal and recovery paths (nothing was interrupted).
- Checker v1's correctness, beyond the stored scores recomputing.
