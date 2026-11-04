# Think Before Speak (TBS)

Communicate concepts, not just words.

TBS sits between a thought and a message. It elicits what the speaker has not
pinned down yet, records the meaning as explicit **Concepts** in a
**Workspace**, and composes a verifiable **Concept Packet** that the receiver
(a person or another agent) can check by hash. A packet whose concepts still
have open questions is marked `needs_clarification`: think first, then speak.

Status: research prototype, in Cycle 4 (the last) of a 48-hour autonomous research run; see
`reports/CYCLE_01.md` to `reports/CYCLE_04.md` and the plan, `research/decisions/ADR-0006-cycle4-plan.md`.
Python 3.11+, standard library only. Installation and checks: [`docs/INSTALL.md`](docs/INSTALL.md).

## Try it

```bash
python3 -m tbs elicit "It should be fast and handle a few users. Keep costs under budget."
python3 -m tbs add "Latency budget" --kind constraint --definition "p95 render < 200 ms on 4G"
python3 -m tbs add "Login page" --kind entity --definition "The /login route" --depends-on latency-budget
python3 -m tbs compose "Speed up login" login-page          # markdown packet
python3 -m tbs compose "Speed up login" login-page --json > packet.json
python3 -m tbs verify packet.json
```

## Layout

- `tbs/` the product (concept, elicitation, workspace, composer, cli)
- `orchestrator/` the 48-hour, 4-cycle autonomous research runner ([how to launch](orchestrator/README.md))
- `gates/` trusted evaluation gates
- `research/` benchmarks, experiments, hypotheses, decisions
- `reports/` cycle reports
- `docs/directives/v3.0.md` the governing development directive

## Tests

```bash
python3 -m unittest discover -s tests -t .
python3 -m gates check
```
