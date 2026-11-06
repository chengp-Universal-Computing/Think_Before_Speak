# Brief: narrow fresh check of `fixes4.diff`, the answers to `vnext-infra-fixes3` F1 to F4

**Kind:** a development check by another context, launched by runner session 10 of Cycle 05
(2026-11-06), of a small uncommitted change that session wrote. Hashed before you started
(`research/experiments/C05/session10/brief_hashes.txt`).

**How to work:** follow `research/review/c05/BRIEF_COMMON_REVIEW_PHASE.md` §2 to §7 (the message gives
its sha256; check it first). Your tree is the message's directory: `git archive` of `ba8c39c6…` with
`research/review/c05/vnext-infra-fixes3/fixes4.diff` applied (in the working tree of
`/Users/user/Think_Before_Speak`; check its sha256 from the message). Do not read
`orchestrator/state/handoff*`. You may read anything in `research/review/c05/vnext-infra-fixes3/`,
`research/review/c05/vnext-infra-fixes/` and `research/review/c05/vnext-infra/`. Run Python only in a
copy of your tree, with `-B`.

**What to check.** `fixes4.diff` answers F1 to F4 of `research/review/c05/vnext-infra-fixes3/REVIEW.md`
(changes to `research/benchmarks/selected_fact_set.py` and `tests/test_selected_fact_set.py`, and a new
`research/experiments/C05/session10/mutate_check.py`). For each:
- **Z1 F1:** are `parse_packet` and `identity` now total through the packet JSON? Try the review's
  cases and others (other field types, other places in the packet). Is anything sound now refused?
- **Z2 F2:** does the new deep-attribute test catch the review's X1?
- **Z3 F3:** are non-text keys and non-text arm texts now problems rather than exceptions, everywhere
  the review named?
- **Z4 F4:** is the reworded `parse_packet` docstring right?
- **Z5:** in a copy of your tree run `python3 -B -m unittest tests.test_selected_fact_set
  tests.test_vnext_harness`, `python3 -B research/experiments/C05/session10/mutate_check.py`, and
  `python3 -B research/experiments/C05/session09/mutate_check.py` (about 1 to 2 minutes each). Did
  `fixes4.diff` change anything beyond F1 to F4?

**Report.** Your whole report in your final reply; the launching session saves it as
`research/review/c05/vnext-infra-fixes3/REVIEW_FIXES4.md`. Findings numbered FZ1, FZ2, ... in the
order found, never renumbered. Verdict PASS, FAIL or UNKNOWN as in common brief §4. Do not start
subagents. Keep it short (about 6,000 characters).
