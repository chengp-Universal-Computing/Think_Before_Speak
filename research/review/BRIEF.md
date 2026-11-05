# Reviewer brief template (`tbs.review-brief/0.1`)

ADR-0005 §2 (as amended by its Review, items 2 and 6). One fresh subagent reviews one frozen
candidate. A filled copy of this template goes to `research/review/briefs/REV-NNNN.md`; the
Reviewer's prompt only names that file, so the brief it read is exactly the committed file, and
the review record (`tbs.review/0.1`, `research/review/records/`) holds its sha256. Changing this
template makes a new version (0.2); records name the version they used.

## Roles

- **Developer:** the session's main thread. It froze the candidate (sha256 recorded) before
  reading data the candidate will be scored on, reproduces each finding before acting on it, and
  writes the record.
- **Reviewer:** a fresh subagent, one per duty. It is given the items under "Given" and nothing
  else, and it reports in the format below.

## Given

- the candidate's file and its frozen sha256, and the modules it imports;
- the spec: the candidate's own docstring and, if one exists, the pre-registration text that
  covers it;
- example inputs in the formats the candidate reads;
- this brief.

## Not given

- the Developer's conclusions, audit numbers, classifications or results on any data;
- the candidate's experiment record, earlier reviews' findings, and tests that encode them
  (fixes the docstring states are part of the spec);
- another Reviewer's held-back batch.

The filled brief lists these as paths the Reviewer must not open.

## Duty 1: code review

Find inputs on which the candidate's output is wrong under its spec. Report each finding with a
minimal input, the call, the output observed, the output the spec requires, and one class:

- `false_reading`: the candidate reports something its input does not state;
- `contract`: it breaks a property its spec states;
- `robustness`: an exception, a run over 1 s on an input under 2,000 characters, or wrong
  handling of an encoding or line ending;
- `miss`: it fails to read something its spec says it reads;
- `other`.

## Duty 2: a held-back adversarial batch

A different subagent from the code reviewer writes the batch, from the spec and the meaning of
each input. **It never runs the candidate, or anything that imports it, on the batch.** The
Developer does not open the batch before the candidate's first run on it; it only hashes it and
counts its items. The filled brief states the item format, the minimum size and the pass rule.
The pass rule is fixed by the filled brief before the batch is written, and neither the Reviewer
nor the Developer changes it afterwards. A fix made after the batch is read is a new version, and
it needs a new batch.

## How a batch is fixed before the run (sessions cannot commit)

Sessions do not commit; the runner commits and pushes when a session ends. Two tiers:

1. **`committed`, the only tier that counts toward `batch_passed`.** The batch is written in
   session N. The runner commits and pushes it when session N ends. The candidate first runs on
   it in session N+1 or later. The record names the commit that added the batch, and
   `python3 -m research.review check --git` verifies that the commit is an ancestor of `HEAD`,
   holds the batch at the recorded sha256, and was committed before `first_run_at`.
2. **`hash_and_time`, recorded but not counted.** The batch's sha256 and the time are recorded
   before the first run in the same session, as EXP-0032 did. The result is recorded as it is,
   but the candidate's status cannot become `batch_passed` on it.

**Why:** in one session, the process that runs the candidate also writes the times and the
hashes, so nothing outside it attests the order. A pushed commit is attested by the remote.

## Lifetime

Background work is stopped 10 minutes after the Developer's last turn, so every filled brief
gives a wall-clock deadline. A Reviewer whose report never arrived is recorded as
`not_reported`: it does not make the candidate `reviewed`.

## Report format

Write the report to the scratch file the filled brief names, rewriting the whole file each time
something is added, and end with the same JSON as the final reply:

```json
{"review": "REV-NNNN", "status": "reported", "findings": [
  {"id": "F1", "class": "false_reading", "summary": "...", "input": "...", "call": "...",
   "observed": "...", "required": "...", "severity": "high|medium|low"}],
 "notes": ["..."], "not_checked": ["..."]}
```

## Independence is partial

The Developer and the Reviewer are the same model family with different prompts and inputs. A
record says so, and no promotion rests on a Reviewer's opinion alone (directive rule 6).
