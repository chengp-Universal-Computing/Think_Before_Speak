# ADR-0001: Cycle 1 architecture

Date: 2026-11-03. Status: accepted.

## Decisions

1. **Concept as the unit of communication.** A concept has id, name, kind, definition,
   attributes, constraints, examples, counterexamples, typed relations, open questions,
   confidence, source and version. Its content hash covers meaning only (not version,
   source or confidence), so two agents can confirm they hold the same meaning.
2. **Deterministic elicitation first.** The Cycle 1 elicitor uses rules, not a model. It
   is cheap, reproducible, usable inside gates, and serves as the baseline any
   model-backed elicitor must beat.
3. **"Think before speak" is enforced in the Composer.** A packet with open questions or
   missing definitions is `needs_clarification`, and the clarifying questions come first.
4. **One-hop context in Cycle 1.** The Composer includes direct relation targets and
   reports deeper dependencies it left out. Full closure, scope and inlining are Cycle 2.
5. **Standard library only.** No installs needed to run, test or gate.
6. **Wall-clock time model** (see orchestrator/runner.py docstring): cycle windows are fixed
   from the recorded run start; downtime counts as paused time; the run ends at 48 h.
7. **Gates are deterministic and self-protecting.** Evaluator files are hash-pinned; the
   runner records the manifest hash at run start; only a human re-pins.
8. **Runner owns git.** Agent sessions do not commit or push; the runner gates, commits,
   pushes with read-back, and moves failing work to candidate branches.
