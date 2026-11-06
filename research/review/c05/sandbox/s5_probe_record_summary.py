"""S3/S5: summarise the committed probe record (window, cost, usage, verdicts) for comparison with the reports.

    python3 -I s5_probe_record_summary.py <tree>/research/experiments/EXP-0051/sandbox_probe.json
"""
import json
import sys

d = json.load(open(sys.argv[1], encoding="utf-8"))
b = d["boundary"]
print("head:", d.get("head"), "| claude_version:", d.get("claude_version"))
print("started_at:", d.get("started_at"), "| ended_at:", d.get("ended_at"), "| tmp suffix:", d.get("tmp", "")[-8:])
print("boundary session:", b.get("session_id"), "| exit:", b.get("exit_code"), "| seconds:", b.get("seconds"))
print("boundary cost_usd_estimate:", b.get("cost_usd_estimate"))
print("rows cost_usd:", [r.get("cost_usd") for r in d.get("rows", [])])
print("usage_check:", json.dumps(b.get("usage_check"), sort_keys=True))
print("init:", json.dumps(b.get("init", {}).get("apiKeySource")), b.get("init", {}).get("claude_code_version"),
      b.get("init", {}).get("model"))
v = {r["id"]: r["verdict"] for r in b["actions"]}
print("verdicts:", len(v), "rows;", sum(x == "PASS" for x in v.values()), "PASS")
print("sigint:", json.dumps({k: d["sigint"].get(k) for k in ("session_id", "exit_code", "model_usage_tokens", "transcript_tokens")}))
