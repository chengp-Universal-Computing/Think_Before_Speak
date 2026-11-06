"""Reproductions for the review topic `ledger` (run against the clean copy of bf3ad7f).

    python3 research/review/c05/ledger/repro_reduce.py > research/review/c05/ledger/repro_reduce.out 2>&1

R1  a lineage-span report hides a later resume of the same lineage that is still open (started only):
    totals say complete and budget_decision says may_dispatch.
R2  the same, with a later resume that reported its own (per-invocation) usage: its tokens vanish.
R3  two different final reports carrying the same event_id: the second is dropped as a duplicate,
    with no conflict (the runner's ids are f"{inv}/final", fixed per invocation).
R4  the live ledger's first five lines (sessions 1 to 3, read from the real repository) reduce to the
    numbers the session 3 prompt printed; the one open item is session 3 itself.
"""
import json
import os
import sys
import tempfile
from pathlib import Path

TREE = Path(os.environ.get("TMPDIR", "/tmp")) / "c05rev-ledger/tree"
sys.path.insert(0, str(TREE))
from orchestrator import usage_ledger as ul  # noqa: E402

LIVE = Path("/Users/user/Think_Before_Speak/orchestrator/token_ledger/usage-run-28617b6b.jsonl")
print("module under test:", ul.__file__)


def u(i=0, o=0):
    return {"input_tokens": i, "output_tokens": o}


def show(label, led):
    t = led.totals()
    d = ul.budget_decision(t, 10**9)
    print(f"{label}: total_tokens={t.total_tokens} complete={t.complete} open_items={t.open_items} "
          f"unknown={[x['invocation_id'] for x in t.unknown]} partial={[x['invocation_id'] for x in t.partial]} "
          f"conflicts={len(t.conflicts)} duplicates={t.duplicates} may_dispatch={d['may_dispatch']}")
    return t


with tempfile.TemporaryDirectory() as tmp:
    # control: an open resume without any lineage-span report stays open
    led = ul.UsageLedger(Path(tmp) / "c.jsonl")
    led.record("r/s0001", "final", usage=u(100, 10), lineage_id="L")
    led.record("r/s0002", "started", lineage_id="L", resume_of="r/s0001")
    show("control (span=invocation, resume open)", led)

    led = ul.UsageLedger(Path(tmp) / "r1.jsonl")
    led.record("r/s0001", "final", usage=u(100, 10), lineage_id="L", usage_span="lineage")
    led.record("r/s0002", "started", lineage_id="L", resume_of="r/s0001")
    show("R1 (span=lineage report by s0001, resume s0002 open)", led)

    led = ul.UsageLedger(Path(tmp) / "r1b.jsonl")
    led.record("r/s0001", "final", usage=u(100, 10), lineage_id="L", usage_span="lineage")
    led.record("r/s0002", "partial", usage=u(500, 50), lineage_id="L", resume_of="r/s0001",
               reason="killed; transcripts only")
    show("R1b (span=lineage report by s0001, resume s0002 partial 550)", led)

    led = ul.UsageLedger(Path(tmp) / "r2.jsonl")
    led.record("r/s0001", "final", usage=u(100, 10), lineage_id="L", usage_span="lineage")
    led.record("r/s0002", "final", usage=u(40, 5), lineage_id="L", resume_of="r/s0001")  # per-run report
    show("R2 (span=lineage 110, later per-run final 45; expected 155)", led)

    led = ul.UsageLedger(Path(tmp) / "r3.jsonl")
    led.append(ul.make_event("r/s0001", "final", usage=u(10, 1), event_id="r/s0001/final", source="first"))
    led.append(ul.make_event("r/s0001", "final", usage=u(900, 90), event_id="r/s0001/final", source="second"))
    show("R3 (two different finals, same event_id)", led)
    ev, cor = led.read()
    print("   lines stored:", len(ev), "corrupt:", len(cor))

events = []
for n, line in enumerate(LIVE.read_text().splitlines()[:5], 1):
    events.append(json.loads(line))
problems = [ul.validate_event(e) for e in events]
t = ul.reduce(events)
tokens = f"{t.total_tokens:,}" + ("" if t.complete else f" (a lower bound: {t.open_items} open item(s))")
print("R4 live ledger lines 1-5: validate problems:", problems)
print("R4 reduce:", "tokens_used =", tokens, "| unknown =", t.unknown)
print("R4 per invocation phases:", [(e["invocation_id"], e["phase"], ul.total(e["usage"])) for e in events])
