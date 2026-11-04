# EXP-0036: alternative renderings of the same closure, measured deterministically (ADR-0005 §6)

- Runner session 42, Cycle 3 research_planning, 2026-11-04, from 08:04Z, while EXP-0034's authors
  ran. No model calls. Frozen data only: EXP-0024's task sets
  `research/benchmarks/cross_context_v1/dev.json` (`dacb8156c9fd…`) and `heldout.json`
  (`6cbd5e41e99c…`), 10 tasks.
- **Question (ADR-0005 §6, "deterministic first").** For each rendering of the same closure: how
  many characters and estimated tokens does a receiver read, and does every required value
  survive? A receiver test follows only for the smallest rendering that keeps every required value.

## What was measured

- **Packets:** arm 3 (the author's primaries) and arm 3L (linker v1) for each task, built by the
  frozen `exp_0024_runs.packet_for`.
- **Renderings:** the four that exist for `tbs.packet/0.2` packets (ADR-0005 Review, §6):
  - `md`, `tbs.packet02.render_markdown(doc)`: the 0.2 markdown, EXP-0024's arms 3 and 3L, and
    the **control**;
  - `md_inline1` and `md_inline2`: the same with in-text references inlined to depth 1 and 2;
  - `json`: `tbs.canonical.canonical_json(doc)`.
- **Not measured:** the compact and values-only renderings. They do not exist for 0.2 packets.
  Each is new code, which enters the candidate pool with `md` as its control (ADR-0005 §4).
- **"Survives"** means no loss against the control. The rendering's required checks matched
  (`exp_0024_runs.carried`) include all of the control's, and no derived check's inputs are newly
  missing (`inputs_missing`). Extra matches are reported apart. Tokens are estimated as
  characters / 4, EXP-0024's estimate.
- **The measure was changed once, after the first run, and the change is stated here.** The
  first run counted a rendering as surviving only if its matched set *equalled* the control's.
  JSON then failed on H02, in both arms. The reason (below) was an extra match, not a loss, so
  the rule became "no loss", with extras reported. ADR-0005 asks whether every value *survives*.

## Commands and output

```
python3 -m research.experiments.exp_0036_renderings --json research/experiments/EXP-0036/sizes.json
research/benchmarks/cross_context_v1/dev.json dacb8156c9fd
research/benchmarks/cross_context_v1/heldout.json 6cbd5e41e99c
arm 3  md         chars  39252 est_tokens  9813 x1.000  values survive 10/10  differs from control 0/10  extra matches none
arm 3  md_inline1 chars  39252 est_tokens  9813 x1.000  values survive 10/10  differs from control 0/10  extra matches none
arm 3  md_inline2 chars  39252 est_tokens  9813 x1.000  values survive 10/10  differs from control 0/10  extra matches none
arm 3  json       chars  79652 est_tokens 19913 x2.029  values survive 10/10  differs from control 10/10  extra matches H02:k6
arm 3L md         chars  43504 est_tokens 10876 x1.000  values survive 10/10  differs from control 0/10  extra matches none
arm 3L md_inline1 chars  43504 est_tokens 10876 x1.000  values survive 10/10  differs from control 0/10  extra matches none
arm 3L md_inline2 chars  43504 est_tokens 10876 x1.000  values survive 10/10  differs from control 0/10  extra matches none
arm 3L json       chars  88217 est_tokens 22054 x2.028  values survive 10/10  differs from control 10/10  extra matches H02:k6
```

```
python3 -m research.experiments.exp_0036_h02_k6
k6 required ['derived'] item head_of_quality_step_minutes
  pattern (?<![\d.])35(?!\.?\d)
  pattern [:=]\s*2100\b
arm 3: markdown match False
  json .concepts[0].hash: ...'sha256:71b8b7abb7a1707b810fa71cd2d0da5491b45d42c35c6ea4bb274376a1764772'... (pattern '(?<![\\d.])35(?!\\.?\\d)'; string in markdown: False)
arm 3L: markdown match False
  json .concepts[3].hash: ...'sha256:71b8b7abb7a1707b810fa71cd2d0da5491b45d42c35c6ea4bb274376a1764772'... (pattern '(?<![\\d.])35(?!\\.?\\d)'; string in markdown: False)
```

**Checks on the measurement.** Arm 3's markdown word counts per held-out task are 541, 647, 760,
615, 625, 488, 827 and 481 (H01 to H08). These equal the budgets EXP-0024 recorded for its arm-4
digests, so the closures and the rendering are EXP-0024's arm 3, rebuilt. `tests/test_exp_0036_renderings.py`
(4 tests) pins the results.

## Results

1. **Inlining does nothing on these tasks.** At depths 1 and 2 the rendering is byte-identical to
   the control on all 10 tasks, in both arms. No author's workspace uses an in-text reference.
   Inlining's cost on real packets still cannot be measured, as ADR-0005 noted for Cycle 1's
   packets. It needs workspaces that use references.
2. **Canonical JSON is about twice as large** (×2.03 in characters for arm 3, ×2.03 for 3L) and
   loses no required value. Its one extra match is spurious: H02:k6 is a derived value (35
   minutes) that no rendering states by design. Its pattern `(?<![\d.])35(?!\.?\d)` matches the
   digits `35` inside a concept's sha256 hash (`…c35c…`). That is a hazard for any check run on
   JSON packets: hex hashes can satisfy numeric patterns.
3. **So the 0.2 markdown stays the smallest existing rendering** that keeps every required value.
   No existing alternative is a candidate for a receiver test. A smaller rendering would have to
   be new code: compact or values-only (ADR-0005 §6), each entering the pool with `md` as its
   control.
4. **What a values-only rendering could save, estimated by cutting the markdown.** This is not a
   rendering candidate. `values_view` keeps:
   - the concept names (each heading without its id and kind);
   - the definition text;
   - list lines other than aliases and relations.

   It drops the intent, the status and hash lines, the ids and kinds, the "also called" lines and
   the relation lines. The second run printed:

   ```
   arm 3  md composition (share of characters): text 0.477, relations 0.117, concept_heading 0.115, intent 0.110, other_list 0.100, aliases 0.046, packet_meta 0.026, section_heading 0.006, blank 0.003
   arm 3  values-only ESTIMATE (cut from md): chars 24843 x0.633  values survive 10/10
   arm 3L md composition (share of characters): text 0.481, concept_heading 0.117, relations 0.114, other_list 0.103, intent 0.099, aliases 0.046, packet_meta 0.027, section_heading 0.010, blank 0.003
   arm 3L values-only ESTIMATE (cut from md): chars 28187 x0.648  values survive 10/10
   ```

   - **About a third of the control is not values,** and every required value survives without
     it, on all 10 tasks and in both arms.
   - **11% of arm 3's characters is the intent header** (`# TBS Packet: <message>`), which
     repeats the message the receiver already gets in its prompt.
   - Relation lines are 11.7% and aliases 4.6%. Their notes can carry meaning that no check
     tests, so "values survive" does not mean "nothing is lost".
   - **Next, if pursued:** a values-only rendering as new code (a pool candidate of kind
     `representation`, control `md`), frozen and reviewed. If it is ready before EXP-0034's first
     held-out receiver call, it can be added as an extra arm by a dated amendment (ADR-0005 §6:
     "pre-registered as an extra arm in §5, or as a small add-on"). Form has shown no effect at
     matched length (H-0001, EXP-0024 Q2), so the expected gain is size: about 35% of the packet,
     less of the receiver's whole input.

## Files

- `research/experiments/exp_0036_renderings.py`, `research/experiments/exp_0036_h02_k6.py`,
  `research/experiments/EXP-0036/sizes.json`, `tests/test_exp_0036_renderings.py`.
