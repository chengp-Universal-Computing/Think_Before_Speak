"""S2: compare the live run's agent_settings.json with what bf3ad7f's sandbox.py generates.

Reads only. Imports sandbox.py from the clean archive copy (argv[1]); the live repo path (argv[2])
is used only as the `repo` argument (sandbox.protected_write_paths lists its orchestrator/ files).
"""
import hashlib
import json
import sys
from pathlib import Path

tree, repo, live = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
sys.path.insert(0, str(tree))
from orchestrator import sandbox  # noqa: E402

print("sandbox.py loaded from:", sandbox.__file__)
gen = sandbox.agent_settings(repo, home=Path("/Users/user"))
gen_text = json.dumps(gen, indent=2, sort_keys=True) + "\n"
live_text = live.read_text(encoding="utf-8")
print("live file:", live, "bytes", len(live_text.encode()))
print("live sha256     :", hashlib.sha256(live_text.encode()).hexdigest())
print("generated sha256:", hashlib.sha256(gen_text.encode()).hexdigest())
print("byte-identical  :", live_text == gen_text)
lv = json.loads(live_text)
print("top-level keys live:", sorted(lv), "generated:", sorted(gen))
sb = lv["sandbox"]
print("sandbox.enabled/failIfUnavailable/allowUnsandboxedCommands/autoAllowBashIfSandboxed:",
      sb.get("enabled"), sb.get("failIfUnavailable"), sb.get("allowUnsandboxedCommands"), sb.get("autoAllowBashIfSandboxed"))
print("sandbox.network:", json.dumps(sb.get("network")))
print("sandbox.filesystem keys:", sorted(sb.get("filesystem", {})))
dw = sb["filesystem"]["denyWrite"]
dr = sb["filesystem"]["denyRead"]
print(f"denyWrite ({len(dw)}):")
for p in dw:
    print("   ", p)
print(f"denyRead ({len(dr)}):")
for p in dr:
    print("   ", p)
deny = lv["permissions"]["deny"]
print("permissions keys:", sorted(lv["permissions"]))
print("permissions.deny count:", len(deny))
tool_kinds = {}
for d in deny:
    tool_kinds[d.split("(")[0]] = tool_kinds.get(d.split("(")[0], 0) + 1
print("permissions.deny by tool:", tool_kinds)
print("non-path deny rules:", [d for d in deny if not d.startswith(("Edit(", "Write(", "Read("))])
print("any allowWrite / allow rules:", "allowWrite" in sb["filesystem"], "allow" in lv["permissions"])
# which repo paths are protected: everything else under the repo is writable by Bash
rel = sorted(str(Path(p).relative_to(repo)) for p in dw if p.startswith(str(repo) + "/"))
print("protected repo-relative paths:", rel)
print("trusted_dir (~/Library/Caches/tbs-runner) in denyWrite or deny rules:",
      any("Library/Caches/tbs-runner" in p for p in dw), any("Library/Caches/tbs-runner" in d for d in deny))
for probe in ("tests", "tbs", "research/benchmarks/elicitation_bench.py", "tests/test_gates.py", "json.py",
              "orchestrator/state", "orchestrator/state/handoff.json", "orchestrator/state/runner", "reports",
              "governance/PIN_PROPOSAL_C05.md"):
    full = str(repo / probe)
    covered = any(full == p or full.startswith(p + "/") for p in dw)
    print(f"Bash-write protected? {probe:45s} {covered}")
