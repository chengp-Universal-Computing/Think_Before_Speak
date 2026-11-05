# Code review of the research loop's validators (EXP-0033; a Reviewer brief in the form of `research/review/BRIEF.md`)

You are an independent code reviewer. Four new deterministic validators decide what the research
loop of this repository may claim. Find inputs on which they give a wrong answer: they **accept**
something their spec forbids, or **reject** something their spec allows, or crash.

## The code under review

- `research/pool.py`: validates `research/candidates/pool.json` (`tbs.pool/0.1`), the candidate pool.
- `research/review/__init__.py` and `research/review/__main__.py`: validate review records
  (`tbs.review/0.1`) in `research/review/records/`.
- `research/frozen.py`: validates `research/frozen.json` (`tbs.frozen/0.1`), the frozen-file registry.
- `research/review/batch_score.py`: scores a checker on a held-back batch by a fixed pass rule.

## The spec

- Each module's docstring.
- `research/decisions/ADR-0005-cycle3-plan.md`: §2 (roles), §3 (registry), §4 (pool), and in
  its "Review" section items 2 and 6. Read only those parts.
- `research/review/BRIEF.md` (the rules a review record must follow, including the two batch
  tiers) and `research/review/briefs/REV-0002.md`, section "The pass rule" (what
  `batch_score.py` must implement).
- The two data files the validators run on: `research/candidates/pool.json` and
  `research/frozen.json`.

The most important properties: a candidate can never reach `promoted` without a passed batch in
the `committed` tier, a pre-registration that states its hash, and an owner approval; a frozen
file or a control cannot change without a check failing; a review whose report never arrived
never counts; a `hash_and_time` batch never counts as passed; and a batch result's outcome follows
the pass rule exactly.

## What you may open

Only the files named above, plus files the validators themselves read when you run them, and
your own scratch files. Do not open `tests/`, `research/experiments/` (apart from this brief),
`reports/`, `orchestrator/state/` (apart from your own files), and do not run git.
**Do not open or run anything on `research/review/batches/`**: it holds a held-back batch that must
stay unread until a later session.

## How to run code (the session is unattended: other command shapes stall)

- Write `orchestrator/state/s41_rev3_<name>.py`, starting with `import sys` and
  `sys.path.insert(0, "/Users/user/Think_Before_Speak")`. Build test inputs in a temporary
  directory (`tempfile`), never by editing repository files.
- Run it with exactly `python3 orchestrator/state/s41_rev3_<name>.py > orchestrator/state/s41_rev3_<name>.txt 2>&1`
  and read the `.txt` with the Read tool. No `$`, heredocs, pipes, `cd`, `echo` or `;` chains.
- Check the time with `date -u +%H:%M:%SZ`.

## Report

Rewrite `orchestrator/state/s41_rev3_findings.json` each time you add a finding:
`{"review": "EXP-0033 validators", "status": "reported", "findings": [{"id": "V1", "module": "...",
"class": "accepts_invalid|rejects_valid|crash|other", "summary": "...", "input": "...",
"observed": "...", "required": "...", "severity": "high|medium|low"}], "not_checked": ["..."]}`.
**Deadline: send your final reply, that JSON, by 07:55Z**, even if unfinished.
