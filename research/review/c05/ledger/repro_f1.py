"""F1: an empty modelUsage is booked as a complete zero even when the result says API calls happened.

    python3 research/review/c05/ledger/repro_f1.py > research/review/c05/ledger/repro_f1.out 2>&1
"""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(os.environ.get("TMPDIR", "/tmp")) / "c05rev-ledger/tree"))
from orchestrator import usage_sources as us  # noqa: E402

print("module under test:", us.__file__)
for label, extra in (("as in live sessions 1-2 (no API time)", {"duration_api_ms": 0, "num_turns": 1}),
                     ("API time and turns reported", {"duration_api_ms": 41000, "num_turns": 6})):
    res = {"type": "result", "is_error": True, "modelUsage": {}, "total_cost_usd": 0,
           "usage": {"input_tokens": 0, "output_tokens": 0}, "result": "x", **extra}
    r = us.usage_from_results(us.results(json.dumps(res)))
    print(f"{label}: usage={r.usage} complete={r.complete} source={r.source}")
