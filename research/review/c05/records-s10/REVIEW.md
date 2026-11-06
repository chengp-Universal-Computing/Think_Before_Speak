# Review: topic `records-s10` (runner session 10's uncommitted records), Cycle 05

## 1. Verdict

**UNKNOWN.** No finding is high and no mandatory property fails. But checks R1, R2 and R7 each found low defects (F1 to F6), so under common brief §4 not every check is PASS.
- **What holds:**
  - the six changed records, and the P02 README against the version that was reviewed, only add lines at their ends;
  - nothing proposed is called approved;
  - every finding has an answer or a stated reason why it is open;
  - every hash, count and Reviewer time I could recompute matches;
  - the corrections match their sources;
  - each matrix statement gives one outcome that the evidence supports.
- **Another reading:** if low findings do not fail a check (the `integrity` review's reading), every check is PASS. The session's own times that no committed output holds would then stay UNKNOWN.

## 2. Provenance

- **Hashes.** At 14:56:43Z, `shasum -a 256` printed `b8b31209…1c57` (common brief), `0e6b29e5…cf47` (topic brief) and `364a4b4a…16f4` (patch). All three equal the launch message.
- **Commit.** `git rev-parse HEAD` printed `ba8c39c60256d14316cce17b75717a7a9c62b83b`. The patch has 138 `diff --git` entries.
- **Tree.** `/tmp/claude-501/s10rev-rec10/tree`, used as given. I checked:
  - each of the six record files has its `ba8c39c` version as a byte prefix (`r3_append.out`);
  - `fixes4.diff` applied to `ba8c39c`'s two files gives the tree's three code files exactly (`fx4apply.out`);
  - the tree has no symbolic link, FIFO or `__pycache__`.
- **Real repository.** At 15:04Z, `find` (with `.git` pruned) found no symbolic link or FIFO.
- **Reading rule.**
  - I read no `orchestrator/state/handoff*` file and no `research/review/c05/session0*` folder.
  - Read-only: `runner.log` lines 30 to 38, a grep of `orchestrator/state/runner/agent/s0010/prompt.txt` for the phase times, and a grep of `orchestrator/state/c05/s10/extract_reply.py`.
  - In the working tree I only ran `git check-ignore` and `ls` on `research/review/c05/p02/scratch/job*.log`.
- **Writes.** All my writes are in `/tmp/claude-501/s10rev-rec10/scratch`.

## 3. Checks

| Id | What | Command / file | Observed | Outcome |
|---|---|---|---|---|
| R1 | Fidelity to the four replies | the records against `records-s09/REVIEW.md`, `vnext-infra-fixes3/REVIEW.md`, `REVIEW_FIXES4.md`, `p02/REVIEW.md` | **Match:** verdicts UNKNOWN, UNKNOWN, UNKNOWN, FAIL; every severity and finding id; the quotations ("Ran 131 tests", "summary: {'load_refused': 1028, …}", "survivors: 0 of 11", "0 of 46", "1 of 35", "3 of 33"); the Reviewers' first and last times 14:24:04Z/14:38:15Z, 14:24:09Z/14:37:10Z, 14:46:46Z/14:50:55Z, 14:38:52Z/14:48:50Z.<br>"1,641 crafted packets" is a sum, 1028 + 613. It is right: in `fixes4-check/z1_probe.py:46-64` each packet adds 1 to exactly one of load_refused, problem or EXCEPTION.<br>**Does not match:** F2. | **FAIL** (low only: F2) |
| R2 | Facts | `r2_facts.out`, `r2_evidence.out`, `r2_durations.out`, `runner.log:36-38`, `gates_check.txt`, `pyc_and_shadow_check.txt`, `mutate_check*.txt`, `clean_copy*.out` | **Reproduce:**<br>• sha256 of the 4 replies (`4dd89dc4…df91`, `db81e217…938f`, `38d61371…a120`, `c4b972ef…3727`), of `fixes4.diff` (`e3237e0a…23e8`, 272 lines), `p02.diff`, the 4 briefs, the P02 files, and the test file `9433850d…9fd8`;<br>• lengths 14,313, 11,253, 7,583 and 11,213 plus a final newline; 0 `&lt;`/`&gt;`/`&amp;`;<br>• 17,335, 14,590 and 7,367 against 17,334, 14,589 and 7,366 printed;<br>• the prereg's 4 new hashes;<br>• 1,417 files;<br>• 1590 = 1585 + 5; 136 = 131 + 5; limit 15:50:16Z; `runner.log` lines 36 to 38; phases to 16:04:01Z (prompt :65);<br>• runner blob `f64f603b` at `6103048` and `ba8c39c`; `runner.py:1008`, `:1011`, `:632`, `:656`, `:593`; 30 to 993 bytes; "Ran 11"/"FAILED (failures=7)"/"OK"; "Ran 91"/"FAILED (errors=1)" ×2;<br>• `pool_controls.out:62-80` and `b6_mutants.out` as the AUDIT-0002 note cites;<br>• the secret scan of the 138 files: 0 hits (`r2_secrets.out`).<br>**Wrong:** F1, F3.<br>**UNKNOWN** (no committed output):<br>• session 10's own times: 14:20:28Z, 14:27:49Z, 14:31Z, 14:36:05Z, 14:37:42Z, 14:42:42Z, 14:43:28Z, 14:49:21Z;<br>• the deadlines; "1.414s"; "both replies had no final newline";<br>• the Agent-tool ms, tool uses and tokens. These are consistent: each ends 4.9 to 26.0 s after that Reviewer's last printed time. | **FAIL** (low only: F1, F3) |
| R3 | Append-only | `r3_append.py` → `r3_append.out`; `p02.diff` README against the tree's (`r2_evidence.out`) | The old file is a byte prefix of the new one in all six records: CYCLE_05 600→651, INDEPENDENT 754→863, AUDIT-0002 126→142, session09 README 218→227, prereg 920→943, patch index 34→43.<br>The P02 README's reviewed 116 lines are a prefix of the tree's 172.<br>No `runner:begin` block exists in CYCLE_05. The two `.py` files are code, outside this topic. | PASS |
| R4 | Governance | `r4_gov.out` (29 hits in the added record lines) | Each hit is PENDING, a negation ("Nothing approved, pinned or promoted"), or a mutant's name.<br>New items for the founder are all "(PENDING)": P02 and a revised patch, `link(2)`, FZ1, FZ2, P01 F1 to F4.<br>Prereg: "No founder item is decided or changed". | PASS |
| R5 | Completeness | each finding against its answer | **records-s09** F1 → AUDIT-0002:127-141; F2–F4 → CYCLE_05:604-614; F5 → INDEPENDENT :771-776 and session09 README :220-227.<br>**fixes3** F1–F4 → `fixes4.diff`.<br>**FZ1 and FZ2:** open, with a reason ("so the committed code is the code the check read"). I confirmed that reason (`fx4apply.out`).<br>**p02:** F1 and F6 corrected in the addendum; F2–F5 for the founder, with a reason (README :155-157); the review's note is recorded too. | PASS |
| R6 | The corrections | sources | **records-s09:**<br>• F2: matches B5 (`session08/README.md:266-276` is its end);<br>• F3: item 27 is "(`vnext-infra` F6)" at prereg :900, item 28 is F7 at :903;<br>• F4: `vnext-infra-fixes/REVIEW.md:73` "11 of my 15 mutants survive. Six…" and :82 "O6 is not equivalent";<br>• F5: `extract_reply.py:39` and :41.<br>**P02 addendum:**<br>• F1's hash is right;<br>• F6's `sandbox.py:66` is `protected_write_paths`;<br>• the quoted docstring is in `runner.patch` (count 1). | PASS (gap: F3 under R2) |
| R7 | Wording | the records against their evidence | F4, F6 | **FAIL** (low only) |
| R8 | Matrix statements | CYCLE_05:646-649 against taskbook :948-959 | **G01:** PASS, from the `records-s09` B8.<br>**G03:** FAIL. It was already FAIL (CYCLE_05:246, runner F5 high).<br>**G08:** FAIL (CYCLE_05:251).<br>**G10:** "PASS as taskbook line 959 defines it" (line 959 is G10).<br>**G09:** PENDING.<br>Each gives one outcome that the evidence supports. | PASS (gap: F5) |

## 4. Findings

**F1 (Low). `evidence.txt` lists four files the commit will not hold.**
- **Where.** `research/experiments/C05/session10/evidence.txt:87-90`: `research/review/c05/p02/scratch/jobA.log` to `jobD.log`. Line 1 says it hashes "the files it saved or wrote for the reviews".
- **What is wrong.**
  - `git check-ignore -v` gives `.gitignore:6:*.log` for these files, and the patch does not contain them.
  - 117 of the 121 entries match the tree; these 4 are MISSING (`r2_evidence.out`).
- **Fix.** A dated note saying that the four logs are git-ignored and not committed.

**F2 (Low). The `records-s09` outcome is reported without its failed checks, and B2 is cited as holding.**
- **Where.** `reports/INDEPENDENT_REVIEW_C05.md:803`: "every hash, count and printed time the Reviewer could recompute matches (B2)".
- **What is wrong.**
  - That Reviewer marked B2 "**FAIL** (low only: F3, F5)" (`records-s09/REVIEW.md:40`), and B1 and B7 FAIL as well (:39, :45).
  - None of the three records says that three checks failed: INDEPENDENT :799-814, CYCLE_05:624-628 and session10 README :57-72.
- **Fix.** A dated note: "B1, B2 and B7 FAIL (low only); B3 to B6 and B8 PASS".

**F3 (Low). The P02 addendum's account of where the hash was printed cannot be checked.**
- **Where.** P02 README :160-162: "printed at 14:36:05Z by session 10 and by the Reviewer; section 4's `94338509…9c03` was miscopied".
- **What is wrong.**
  - No committed output shows `9433850d…` printed at 14:36:05Z. Its only committed occurrence, `evidence.txt:23`, is undated and was written after the reviews (it hashes `p02/REVIEW.md`).
  - The p02 Reviewer found neither value in `session10/` (`p02/REVIEW.md:38`).
  - The Reviewer could not have printed anything at 14:36:05Z: its first printed time is 14:38:52Z.
  - So "miscopied" rests on output that was not committed.
- **Fix.** Cite `evidence.txt:23` and the Reviewer's printed value, and say that the 14:36:05Z print is not in a committed output.

**F4 (Low). The directory case is stated as a fact about the live runner.**
- **Where.**
  - INDEPENDENT :848-849: "one `mkdir` in `orchestrator/state/` stops the live runner's loop".
  - P02 README :139-141 adds "no further dispatch, no checkpoint, no push at the window's end".
- **What is wrong.**
  - By rule, this was shown only on temporary copies of the same blob.
  - "No push at the window's end" is an inference; the probes recorded `stopped_error` and `usage_unknown` (`p02/REVIEW.md:66-72`).
  - INDEPENDENT :847-848 attaches the patched runner's mechanism ("`os.fdopen` raises…") to "patched or not". The unpatched runner raises from `read_text`.
- **Fix.** Write "would stop (shown on temporary copies of blob `f64f603b`)", and give the mechanism for the patched runner only.

**F5 (Low). The G03 statement's "now also for P02" uses criteria that G03's row does not name.**
- **Where.** CYCLE_05:646-648 and INDEPENDENT :859-861.
- **What is wrong.**
  - Taskbook :952 defines G03 as "Real crash-resume test and state validation".
  - The added reason cites §4's permissions audit (:427-431) and its P0 acceptance (:440).
  - The cycle report leaves out F3's directory case, the part that does bear on state validation, which INDEPENDENT includes.
  - The FAIL itself still stands on CYCLE_05:246.
- **Fix.** A dated note: G03 is FAIL on its existing evidence, with P02 F3 under state validation. P02's secret-read part is a §4 P0 acceptance item that no §13 row names.

**F6 (Low). A paraphrase is given in quotation marks.**
- **Where.** P02 README :57-58: ("Prohibit: secret extraction").
- **What is wrong.** The taskbook has "Prohibit:" (:427) and then the list item "Secret extraction" (:431). The other records quote it correctly as "Prohibit: ... Secret extraction".
- **Fix.** Use that form.

## 5. Commands run (exit codes)

The Bash tool reported no error for any command. For compound commands, the exit code shown is the last command's.

1. `date -u; shasum -a 256` ×3: 0.
2. `mkdir -p` scratch; `ls`: 0.
3. `git rev-parse HEAD`; `grep` of the patch: 0.
4. `r3_append.py`: 0.
5. `grep runner:begin` (no output) and `ls` of the session 10 folders. `records-s10` is absent from the tree, as the brief says. Last command 0.
6. Read of the records and the four replies: no error.
7. `r2_facts.py`: 0.
8. `cat` of the session 10 record files: 0.
9. `r2_evidence.py`: 0 (it prints the 4 MISSING files).
10. `git check-ignore -v`, `ls`, `grep`: 0.
11. `sed` of `runner.log`; `grep` of the s0010 prompt: 0.
12. `sed` of the dated notes: 0.
13. `shasum` of 4 files; reads of the prereg, `pool_controls.out` and `b6_mutants.out`: 0.
14. `sed`/`grep` of the taskbook and the sources: 0.
15. `git show` ×2, `git apply` in scratch (`apply_exit=0`), `cmp` ×3 (SAME): 0. This one command used `$?`, against the advice; its output is in `fx4apply.out`.
16. `grep` and Read of `z1_probe.py`: 0.
17. `grep` of the P02 outputs; `git ls-tree` ×2: 0.
18. `awk | grep` → `r4_gov.out`: 0.
19. `grep` of `runner.patch`, `runner.py` and the taskbook headings: 0. The `grep -ln '14:3[0-9]'` of the P02 `.out` files found nothing.
20. `grep` of `extract_reply.py` and `gates.py`: 0.
21. `r2_secrets.py`: 0.
22. `sed` of the patch index: 0.
23. `r2_durations.py`: 0.
24. `find` for links, FIFOs and `__pycache__` (repository and tree): 0, no output.

**Scratch files to copy** (`/tmp/claude-501/s10rev-rec10/scratch/`):
- R3: `r3_append.py`, `r3_append.out`.
- R2: `r2_facts.py`, `r2_facts.out`, `r2_durations.py`, `r2_durations.out`, `r2_secrets.py`, `r2_secrets.out`.
- F1 and R3 (the P02 README prefix): `r2_evidence.py`, `r2_evidence.out`.
- R4: `r4_gov.out`.
- R5: `fx4apply.out`.

**Do not copy:** `fx4apply/` (copies of committed files).

## 6. Finished

`date -u`: **Fri Nov 6 15:04:45 UTC 2026**
