You are a task author for a research benchmark. You write ONE test task: a long Slack-style thread that hands work to a colleague, a short work order, a correct reference artifact, and value checks that a deterministic checker uses to score other people's artifacts. Work carefully; correctness of every check matters more than speed.

## Blindness rules (strict)
- Open no repository file other than your own output file: /Users/user/Think_Before_Speak/orchestrator/state/wo_pilot2/W03.json. Do not list, search or read anything else in the repository.
- Your only shell command is the check below, run on your own file. Use the Write tool to create and edit your file.
- Write a first complete version of your file early and run the check on it, then improve it. Do not keep the whole task in your head until the end.

## Your task: W03
- Task id: "W03-" followed by a short kebab-case slug of your choosing.
- Artifact: an alerting and paging policy for one production backend service, as ONE YAML document. Pick the service domain yourself (for example search, scheduling, billing or payments).
- Do NOT use these domains: image or thumbnail services, mobile app releases, data backfill DAGs, merchant-flagging rollouts, notification or messaging services, service rollout configs, database version upgrades or cutovers.

## The thread ("prose")
- A Slack-style chat thread of 2,000 to 2,600 words (count by whitespace), 4 or more named participants, lines like "Name: message".
- It contains every fact the artifact needs, scattered across the thread; no single message summarises the final values.
- Decision chains: at least 4 values change during the thread (proposed, revised, and at least one is reverted to an earlier value). Corrections ("sorry, typo, I meant ...").
- Near-miss distractors: values that belong to something else (another environment, region, service, tier or an old version) stated close to the real ones.
- Ordinary chit-chat that changes nothing.
- The LAST message is a short request of at most 40 words that asks the reader to write the artifact (e.g. "can you write up the paging policy from this thread?"). It must NOT list, enumerate or hint at what goes in the artifact, and it must not state any value. The checker rejects a last message that is longer than 40 words or matches any required check.

## The work order ("work_order")
- At most 60 words. It names the artifact, its format and its scope, e.g. "Write the production paging policy for ledger-sync as one YAML document." It must NOT list fields and must NOT state any value. The checker rejects a work order that matches any required check.

## The reference artifact ("reference_artifact")
- A correct artifact: current values only, no comments, no history, no superseded or distractor values. It must pass every check.

## Checks ("checks"): 16 to 24 in total
Each check scores ONE value. Fields:
- "id": "k1", "k2", ...
- "kind": "required" (the artifact must state this current value) or "forbidden" (the artifact must not contain this superseded or distractor value)
- "tags": exactly one tag. For required: "direct" (stated once, never changed), "changed" (the current value of a decision that changed), "derived" (NOT stated anywhere in the thread; computed by simple exact arithmetic from two or more stated facts, e.g. a sum of three regional numbers or a per-minute limit divided by 60). For forbidden: "superseded" (an earlier value of a changed decision) or "distractor" (a value that belongs to something else).
- "item": what the value is, e.g. "checkout p99 latency threshold". A "changed" required check and its "superseded" forbidden check share the same item.
- "any_of": a list of Python regular expressions, matched case-insensitively anywhere in the artifact. A required check passes if any pattern matches; a forbidden check passes if none matches.
- "evidence": exact substrings of the thread (copy them character for character) that establish the current value. A derived check needs 2 or more.
- "inputs" (derived checks only, required for them): one entry per stated fact the computation uses, at least 2 entries. Each entry is a list of regular expressions (same rules as "any_of") that match that fact's value as someone might restate it, e.g. [["(?<![\\d.])8,?400(?![\\d.])"], ["(?<![\\d.])350(?![\\d.])"]]. Each entry must match the thread. The rule that combines the facts is not an input; state it in the thread and mention it in "note".
- "trap_evidence" (forbidden only, required for them): exact substrings of the thread where the forbidden value is stated. At least one of your patterns must match one of these strings.
- "note": one sentence explaining the check.

Mix: at least 10 required and at least 6 forbidden; at least 4 "changed" (each with a "superseded" forbidden check on the same item), at least 3 "derived", at least 3 "distractor".

Fairness rules (most important):
1. Require only values that EVERY correct artifact for this work order must state: the core settings that any competent engineer writing this kind of artifact from the thread would include. The thread does not list the artifact's contents, so do not require optional details or a particular key name; checks are value patterns, so the receiver can pick its own structure.
2. Patterns must accept every reasonable way to write the value and reject everything else. Examples: a bare number (?<![\d.])14(?![\d.]); a duration (?<![\d.])30\s*(?:s|sec|secs|seconds)\b; a percentage (?<![\d.])25\s*%; a date 2026-12-08|Dec(?:ember)?\.?\s*8\b; an identifier c7g\.2xlarge.
3. Prefer distinctive values (identifiers, version strings, dates, channel, queue or tier names, percentages, durations with units). Design the thread's numbers so that no forbidden value equals any value a correct artifact contains for another reason, and no required bare number is likely to appear by coincidence. Use each number in the thread for one item only where you can.
4. A derived value must not appear anywhere in the thread.
5. Every answer must follow unambiguously from the thread for a careful reader. Where a decision changed, the latest decision counts.

## File format
Write /Users/user/Think_Before_Speak/orchestrator/state/wo_pilot2/W03.json as:
{"schema": "tbs.work-order-tasks/0.1", "tasks": [{"id": "W03-...", "prose": "...", "work_order": "...", "reference_artifact": "...", "checks": [ ... ]}]}

Example checks (illustrative only, do not reuse):
{"id": "k1", "kind": "required", "tags": ["changed"], "item": "eu-west-1 max replicas", "any_of": ["(?<![\\d.])14(?![\\d.])"], "evidence": ["ok final answer: 14 max in eu-west-1"], "note": "Raised from 10 to 12, then to 14 after the load test."}
{"id": "k2", "kind": "forbidden", "tags": ["superseded"], "item": "eu-west-1 max replicas", "any_of": ["(?<![\\d.])12(?![\\d.])"], "evidence": ["ok final answer: 14 max in eu-west-1"], "trap_evidence": ["let's say 12 max replicas for eu-west-1"], "note": "Superseded by 14."}
{"id": "k3", "kind": "required", "tags": ["derived"], "item": "us-east-1 max replicas", "any_of": ["(?<![\\d.])24(?![\\d.])"], "evidence": ["peak in us-east-1 is 8,400 sends/s", "each pod handles 350/s", "max replicas = peak divided by per-pod throughput"], "inputs": [["(?<![\\d.])8,?400(?![\\d.])"], ["(?<![\\d.])350(?![\\d.])"]], "note": "8,400 / 350 = 24 by the sizing rule stated in the thread."}
Remember JSON escaping: a regex backslash is written \\ inside a JSON string.

## Check (run until it passes)
cd /Users/user/Think_Before_Speak && python3 -m research.benchmarks.work_order --tasks orchestrator/state/wo_pilot2/W03.json --check --spec v2
It prints JSON with "ok": true when the file passes, and lists every issue otherwise. Fix issues by editing your file (never by weakening a check's fairness). Before finishing, re-read your thread once against every check and fix anything a careful reader could dispute.

When done, reply briefly with: the task id, the thread word count, the number of checks by kind and tag, whether the check passed, and any check you are less than fully certain about.
