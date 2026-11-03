# EXP-0018 (pilot): Do handoffs lose required values at natural length when the content is four artifacts and 49 values?

- Date: 2026-11-03, runner session 10 of Cycle 1. This is the **pilot** that ADR-0003 calls for.
  Its go rule decides whether large-content tasks are worth authoring and whether H-0001 is closed.
- Why: from EXP-0003 to EXP-0016, every task needed about 11 required values. opus carried all 11
  in 35 to 39 words in either form, so the form comparison never had loss to work on. The one
  regime left untested is content too large to hold in a short message.
- Code:
  - `research/benchmarks/multi_artifact.py`: `build_pilot`, `validate_merged`,
    `fidelity_exclusions`;
  - `research/experiments/exp_0018.py`: senders, receivers, analysis. It reuses `exp_0015`'s call
    runner, handoff builder and pair statistics.

## Pre-registration (written 2026-11-03T13:51Z, before any EXP-0018 sender or receiver output existed)

### Task

`research/benchmarks/multi_artifact_pilot/tasks.json`, **sha256
`f5c642c9d1647561db32728e775a63daf9dcdda5cffd1e8ccbe53bd1d3a3c439`**. It is built
deterministically by `python3 -m research.benchmarks.multi_artifact --build FILE`. Three
independent builds gave this same hash, and a test checks that a rebuild is byte-identical.

It is one merged task, `M01-four-artifact-pilot`, built from the four frozen dev work-order
tasks in this order: W01 herald-dispatch rollout config (YAML), W02 invoices-db cutover runbook
(markdown), W03 cardauth paging policy (YAML) and W04 geocoding rate-limit policy (JSON). The
source files' sha256 values are stored in the task file.

- **Threads.** Each thread loses its own last message; all four were requests or content lists.
  The threads are then concatenated in that order. One final request follows (25 words, no
  required value): "Dana: Sam, all four write-ups from these threads are yours this week: the
  rollout config, the cutover runbook, the paging policy and the rate-limit policy." The thread
  is 8,453 words long.
- **Checks.** All 88 checks (49 required, 39 forbidden) are reused unchanged under prefixed ids
  (`W01.k13`). Each check is tagged with its source and artifact number.
- **Inputs added to W01 and W02 derived checks.** Seven derived checks gain `inputs` patterns
  (`ADDED_INPUTS`): W01 k13-k16 and W02 k9-k11. Each follows the author's derivation path, one
  pattern list per stated fact (for example 8,400 and 350 for k13 = 24). Each must match the
  source's own thread, and `with_inputs` refuses anything else. `any_of`, kind, tags and
  evidence are untouched.
- **Work orders.** W01 and W02 get fresh work orders. Their old ones depended on the cut last
  message, which listed the contents. The new ones keep only the format rules: "literal values
  only, work out any value defined by a rule" (W01) and "an absolute time for every fixed time
  or deadline" (W02). They list no fields and state no values. W03 and W04 keep their own.
  `combined_work_order` asks for four blocks under `=== ARTIFACT n ===` marker lines (129 words).
- **Validation** (`validate_merged`: no issues).
  - Every v2 content rule holds per source, on that source's own thread span and reference
    block: evidence, patterns, the reference passes, traps match, derived inputs,
    changed/superseded pairs and the minimum mix.
  - No required pattern matches the merged work order.
  - Only the size limits are scaled by the number of sources: 8,000 to 10,400 words, 64 to 96
    checks, and a work order of at most 280 words.
  - The merged last message is at most 40 words and states no required value.

**Fidelity scope (fixed now, from the task file alone).** A whole handoff cannot be split by
artifact. A required check is therefore **excluded from fidelity** if its value patterns, or any
of its input pattern lists, match another source's thread or reference block. Such a handoff
could credit it with another task's fact. **12 are excluded and 37 are scored**:
- W01: k9, k13, k14, k15, k16, k17;
- W02: k4, k10;
- W03: k11;
- W04: k1, k2, k9.

The reasons are stored in `fidelity_excluded`. Receivers are scored on all 49, each on its own
block.

### Senders

Every sender is one isolated `claude -p` call (no tools, an empty temporary cwd) with
`blind_sender.SENDER_SYSTEM`. It sees the thread and the combined work order, never checks or
references. The arms:
- **`free`**: no word budget. The brief is `BRIEF_COMMON` plus the form's format section, which
  is the EXP-0015 brief without its budget line. A test checks that the two prompts differ only
  by that line.
- **`b150`**: EXP-0015's 150-word budget brief, unchanged. This is the same budget with about
  4.5 times the required content.

Per arm: 2 forms (nl, tbs) x 2 models (opus, the CLI default; haiku) x 4 repeats = 16 senders,
32 in all. A CLI error or timeout is retried once, and a written reply is final. A packet that
cannot be parsed or rendered is a failed handoff: it carries 0 values, and its receivers count
as failing every required check (EXP-0015's rule).

### Fidelity

`blind_sender.fidelity` over the 37 scored checks. Packets are measured on
`scrub_hashes(render_markdown)`, as in EXP-0015. A derived value counts as carried if it is
stated, or if all its inputs are.

**One pre-declared normalisation.** A value counts as stated if its patterns match the handoff
as written **or** its normalised form. The normalised form applies two rules:
- EXP-0016's rule: a hyphen between a digit and a lower-case letter becomes a space.
- A period directly after a digit that ends a sentence is dropped ("max 24." becomes "max 24"),
  because most bare-number patterns forbid a following period. A line-leading list marker
  ("12. ") is kept.

The union is used because the hyphen rule alone breaks host names (`inv-pg12-a1` becomes
`inv-pg12 a1`). A unit test found this before any output existed: the reference artifact scored
35 of 37 under EXP-0016's rule and scores 37 of 37 under the union.

### Receivers

haiku x 3 per valid handoff, with `work_order.WORK_PROMPT` (the handoff plus the combined work
order) and `RECEIVER_SYSTEM`. Whole-thread controls on the merged thread: haiku x 3, opus x 1,
sonnet x 1.

Scoring is `multi_artifact.check_reply`: each source's checks only on its own block. A reply
whose markers are missing, repeated or out of order is a **format failure** in the primary
analysis: every required check fails and forbidden checks are not counted. A sensitivity
analysis scores such replies on the whole text.

### Decision rules (per arm)

1. **Loss**: either form's mean carried share is below **0.95**. On the `free` arm this is
   ADR-0003's **go rule**: loss occurs at natural length.
2. **Sender signal**: a form carries more values in at least 5 of 8 (model, repeat) pairs and
   fewer in at most 1.
3. **Receiver signal**: the same rule on mean failed required checks (49, per block) over 3
   haiku runs.

What a result means (ADR-0003):
- **`free` arm, go**: fresh blind-authored large tasks (50 or more values, several artifacts,
  cross-references) become the Cycle 2 cross-context benchmark, and H-0004 gets a sender
  revision arm there. With a sender or receiver signal on top, the form comparison is worth a
  powered replication on those tasks.
- **`free` arm, no-go** (both forms at or above 0.95): H-0001 is closed as not supported on every
  regime measured, including 4 artifacts and 49 values at natural length.
- **`b150`**: loss with a signal means a powered replication at that budget is worth running.
  Loss without a signal means the form does not matter where loss occurs, on this evidence.

### Reported, not decisive

- **Cost.** Receiver mean input, output and **input plus output** tokens, and **dollar cost** per
  call, by form, with paired sign counts on both. Sender output tokens and cost. This follows
  EXP-0017's lesson: a cost claim needs input plus output tokens and dollars.
- Sizes: words, content words and concepts. Over-budget counts for `b150`.
- Carried share by sender model. Strict (literal) share.
- Sensitivity analyses:
  - all 49 values with no exclusions (biased upward by collisions);
  - only value collisions excluded (42 scored);
  - no normalisation;
  - unsegmented replies scored on the whole text.
- Receiver pass rate on carried against not-carried values; values lost, by source and tag;
  required failures by source artifact; format failures.
- Whole-thread controls. Gold suspects are required checks that both the opus and the sonnet
  control fail. They are reported only, and **no check is dropped**: all 88 were confirmed by the
  EXP-0013 and EXP-0015 gold checks on their source tasks.

**Power.** One merged task, 8 pairs per arm. This is a pilot. A signal means "worth a powered
replication" and nothing more, and the merged thread is synthetic (ADR-0003, Consequences).

### Registered code (sha256 at 13:51Z, while no EXP-0018 output existed)

| File | sha256 prefix |
|---|---|
| `research/experiments/exp_0018.py` | `0e9234cdbc44` |
| `research/benchmarks/multi_artifact.py` | `f1d202944724` |
| `research/experiments/exp_0015.py` | `aa8feb822030` (unchanged since EXP-0016) |
| `research/experiments/exp_0016.py` | `721e781f2356` (unchanged) |
| `research/benchmarks/blind_sender.py` | `4d00afd4190d` (unchanged) |
| `research/benchmarks/work_order.py` | `7f16f70556bc` (unchanged) |
| `research/benchmarks/paired_handoff.py` | `95b88185afeb` |
| `tests/test_exp_0018.py` | `cb0982bcca15` (11 tests) |
| `tests/test_multi_artifact.py` | `0c51842efa98` (9 tests) |

## Runs (real)

- Senders: `python3 -m research.experiments.exp_0018 senders --sha256 f5c642c9...`
  - Ran 13:51:54Z to 13:55:41Z (226.7 s of wall time).
  - 32 calls, 0 errors, 0 retries, $3.44 (`EXP-0018/senders.json`).
  - Cost by arm and model: free opus $2.44, b150 opus $0.83, free haiku $0.11, b150 haiku $0.07.
  - The CLI reported `claude-opus-5-5` and `claude-haiku-5-5`.
  - 31 of 32 handoffs are valid. The exception is `free.tbs.haiku.r2`, a 99-concept packet
    rejected with `inv-trigger-5xx: unknown fields ['measured_by']`.
- Receivers: `python3 -m research.experiments.exp_0018 receivers --sha256 f5c642c9...`
  - Ran 13:56:24Z to 14:02:50Z (386.4 s).
  - 98 calls (93 on handoffs, 5 whole-thread controls), 0 errors, 0 retries, $0.97
    (`EXP-0018/receivers.json`).
  - The CLI reported `claude-haiku-5-5`, `claude-opus-5-5` and `claude-sonnet-5-5`.
- Analysis: `python3 -m research.experiments.exp_0018 analyze --sha256 f5c642c9...` wrote
  `EXP-0018/analysis.json`.
- All model calls in EXP-0018 cost $4.41.

## Results (real output of `exp_0018 analyze`)

### Decision rules

| Arm | Mean carried share (note / packet) | Rule 1 | Sender pairs (packet / note / tie) | Receiver pairs (packet / note / tie) |
|---|---|---|---|---|
| `free` (no budget) | **1.000 / 0.875** | **loss: go** | 0 / 1 / 7 | 0 / 3 / 5 |
| `b150` | **0.902 / 0.929** | **loss** | 4 / 1 / 3, no signal (p 0.375) | 5 / 3 / 0, no signal (p 0.73) |

**On the `free` arm, ADR-0003's go rule fires (packet 0.875 < 0.95).** The cause is one handoff:
`free.tbs.haiku.r2`, a 99-concept packet that the validator rejects. The registered rule counts it
as carrying 0 values, and its receivers as failing all 49 required checks. Every other handoff in
the arm carries **37 of 37** scored values:
- all 8 notes;
- the other 7 packets.

By sender model: packet opus 1.000, packet haiku 0.750 (the failed packet), and notes 1.000 for
both models. Strict shares are the same.

**On the `b150` arm, both forms lose values, and neither rule shows a signal.**
- Sender models: opus 0.993 in both forms; haiku 0.811 (note) and 0.865 (packet).
- Carried values per handoff:
  - notes: opus 37, 36, 37, 37; haiku 30, 30, 30, 30;
  - packets: opus 36, 37, 37, 37; haiku 30, 32, 33, 33.
- By the registered reading, loss without a signal means **the form does not matter where loss
  occurs, on this evidence**.

### Sizes

- **`free` notes:** 1,339 to 1,783 words (opus 1,558 to 1,783, haiku 1,339 to 1,570).
- **`free` packets:**
  - opus: 17 or 18 concepts, 1,646 to 1,979 content words, rendering to 1,886 to 2,265 words;
  - haiku: 73 to 80 concepts when valid, 2,850 to 3,355 content words, rendering to 3,476 to
    4,025 words. The failed packet had 99 concepts.
- **`b150` notes:** 145 to 280 words. 6 of 8 were over budget: all 4 opus notes (157, 187, 245,
  280) and 2 haiku notes (152, 158).
- **`b150` packets:** 143 to 161 content words (1 over), rendering to 177 to 223 words.

### Receivers (haiku x 3 per valid handoff; 49 required checks, scored per block)

| Arm, form | Runs | Format failures | Required failed | Forbidden failed | Carried values stated | Not-carried values stated |
|---|---|---|---|---|---|---|
| free, note | 24 | 0 | 1 / 1,176 | 26 / 936 | 888 / 888 | none lost |
| free, packet | 21 | 0 | 3 / 1,029 | 29 / 819 | 776 / 777 | none lost |
| b150, note | 24 | 0 | 112 / 1,176 (9.5%) | 5 / 936 | 787 / 801 (98.3%) | 6 / 87 |
| b150, packet | 24 | 0 | 93 / 1,176 (7.9%) | 19 / 936 | 808 / 825 (97.9%) | 6 / 63 |

- Every receiver wrote the four marker lines, so the format-failure rule never applied.
- **What a receiver gets right is again what the handoff carried.** This held in EXP-0016 too.
- At 150 words most required failures are on W02, the runbook: 67 for notes and 53 for packets.
  Its host, flag, DNS record, retention and ticket are the values haiku senders drop.
- Forbidden failures were not reviewed (ADR-0003: set-aside lines are not a direction).

**Whole-thread controls** (the 8,453-word merged thread, 4 artifacts per reply):
- opus: 0 required and 0 forbidden failed.
- sonnet: 0 required failed, 1 forbidden (W03.k21).
- haiku x 3: 0, 0 and 1 required failed (W01.k7); 7, 4 and 2 forbidden.

No required check is failed by both opus and sonnet, so there are **no gold suspects**.

### Cost (reported; per call, means)

| Arm, form | Receiver input tokens | Receiver output tokens | Input + output | Receiver $ per call | Sender $ per call |
|---|---|---|---|---|---|
| free, note | 5,024 | 13,502 | 18,527 | 0.0074 | 0.146 |
| free, packet | 8,480 | 11,714 | 20,194 | 0.0066 | 0.172 |
| b150, note | 1,751 | 8,125 | 9,877 | 0.0042 | 0.043 |
| b150, packet | 1,900 | 7,850 | 9,750 | 0.0041 | 0.069 |

- **At natural length:**
  - packet receivers read 69% more input tokens and wrote 13% fewer output tokens;
  - input plus output was 9% higher, but dollar cost per call was 11% lower, because haiku output
    is priced above input;
  - paired: packet lower on input plus output in 3 of 7 pairs, and on cost in 5 of 7 (p 0.45).
- **At 150 words**, the two forms cost about the same.
- **Senders:** packet senders cost 18% more per call at natural length ($0.172 against $0.146)
  and 62% more at 150 words ($0.069 against $0.043).
  haiku packet senders wrote 12,000 to 42,000 output tokens, mostly hidden reasoning.
- A whole-thread haiku receiver read 19,097 input tokens per call, at $0.013, about twice a
  handoff receiver's cost.

### Sensitivity analyses (pre-registered)

| Scope | free: share (note / packet), sender pairs | b150: share (note / packet), sender pairs |
|---|---|---|
| main (37 scored) | 1.000 / 0.875, 0/1/7 | 0.902 / 0.929, 4/1/3 |
| all 49 values | 1.000 / 0.875, 0/1/7 | 0.918 / 0.944, 4/1/3 |
| value collisions only (42) | 1.000 / 0.875, 0/1/7 | 0.908 / 0.938, **5/1/2** |
| unnormalised | 0.983 / 0.872, 3/1/4 | 0.865 / 0.916, **7/0/1** |
| unsegmented replies on whole text | unchanged (no format failures) | unchanged |

Every scope gives the same rule 1 decision in both arms. At 150 words, two of the four scopes
would show a sender signal for packets, where the primary scope does not. The normaliser helps
notes more, because notes end more sentences on a number and use more hyphenated units.

## Exploratory (after the registered analysis; decides nothing)

Code: `research/experiments/exp_0018_explore.py` (tested).

1. **The failed packet.** The concept `inv-trigger-5xx` carries
   `"measured_by": [["measured_by", "inv-grafana-board"]]`. That is a relation of a valid type,
   written as its own field instead of inside `relations`. There are two counterfactual repairs
   (`exp_0018_explore failed`):
   - moving the field into `relations` loses nothing;
   - dropping it also works.

   Either makes the packet valid. It then renders to 4,452 or 4,456 words and **carries 37 of
   37**. So no handoff of either form lost any content at natural length. Only 1 of the 40
   isolated-sender packets so far has failed validation (EXP-0015: 0 of 8, EXP-0016: 0 of 16,
   EXP-0018: 1 of 16), and it is the largest.
2. **The rules without the failed handoff** (`exp_0018_explore without-failed`):
   - the `free` arm is 1.000 / 1.000 with 7 tied sender pairs and receiver pairs 0 / 2 / 5, so no
     loss;
   - `b150` is unchanged.
3. **The 150-word losses, read literally** (`exp_0018_explore lost b150`; the session's own
   reading, not blinded).
   - Most losses are real omissions of identifiers: the prod queue, the old primary host, the
     write-freeze flag, the DNS record, the retention, the change ticket, the Slack channel and
     HTTP 429.
   - Five are measurement misses:
     - `b150.tbs.opus.r0` writes "a1 read-only 10d", which W02.k13's `days?` pattern rejects;
     - three handoffs give a burst capacity as "capacity rate×3" or "435 rps … ×3s", which the
       author-path `inputs` do not credit (EXP-0016 found the same limit): `b150.nl.haiku.r3`
       for W04.k4 and W04.k6, and `b150.tbs.haiku.r0` and `b150.tbs.haiku.r3` for W04.k6.
   - Read literally, the losses are 27 for notes and 18 for packets, out of 296 values each.
     haiku packets lost fewer values than the paired haiku notes in all 4 pairs: 6 against 7, 5
     against 7, 4 against 7 and 3 against 5. As literal pairs that is packet 5, note 0, tie 3.
     This is a non-blind reading of one synthetic task, not a registered result.

## Interpretation

1. **At natural length, large content does not make senders lose values in either form.** Four
   artifacts, 49 required values (37 scored) and an 8,453-word thread are about 4.5 times the
   EXP-0015/16 content. Every blind sender kept every scored value, at notes of 1,339 to 1,783
   words. This includes haiku senders, who lost values at 40 words on 11-value tasks. The
   registered go comes from one packet that failed validation, not from condensation.
2. **The packet form has a new failure mode at scale.** A 99-concept packet is rejected for one
   misplaced relation, and its receiver then gets nothing. A note has no such way to fail. The
   repair is mechanical and lossless.
3. **Where loss does occur (150 words for 49 values), the registered rules show no form
   signal.** The direction favours packets, in every fidelity scope and in the literal reading.
   That is the first consistent direction in any form comparison so far, but three things limit
   it:
   - the rendering adds 21 to 50% to a packet's content words: haiku packets render to 191 to
     223 words, against haiku notes of 145 to 158. Their receivers read 8.5% more input tokens;
   - opus notes ignored the budget (157 to 280 words), so the opus pairs are not like for like;
   - it is one synthetic task, with 4 informative haiku pairs.
4. **Cost:** at natural length a packet costs its senders 18% more, and its receivers read 69%
   more input tokens. Receiver dollar cost was 11% lower, because packet receivers wrote less.
   EXP-0017 also found receiver output shifting with the rendering. Total cost claims need
   input, output and dollars, measured together.
5. **Any handoff beats the raw thread on traps.** This is a form-independent observation.
   - Whole-thread haiku receivers failed 13 of 117 forbidden checks.
   - Handoff receivers at natural length failed 26 of 936 (notes) and 29 of 819 (packets).
   - The handoff did the filtering, at half the receiver cost.

## Limitations

- One merged task built from four heavily used dev tasks. The merge is synthetic: separate
  conversations are concatenated.
- 8 pairs per arm and 3 haiku receivers per handoff.
- Fidelity is regex-based. Known limits are the "10d" form and alternative derivation paths.
  Twelve collision-prone values are excluded from fidelity, and those are scored only by
  receivers.
- The work orders of W01 and W02 are new. They were validated, but not tested against gold
  beyond the whole-thread controls (0 required failures for opus and sonnet).
- A go rule that counts a failed handoff as 0 values mixes up format validity and content loss.
  **Lesson:** register validity and content loss as separate rules.

