"""Print the last runner events for one probe (run from a copy's root)."""
import os, sys, json
sys.path.insert(0, os.getcwd())
sys.path.insert(0, "/tmp/claude-501/s10rev-p02/scratch")
import probes
from repro import Agent, run, setup, FakeClock
name = sys.argv[1]; os.environ.pop("TBS_RUNNER_CHILD", None); os.environ.pop("ANTHROPIC_API_KEY", None)
tmp, repo, remote, outside = setup()
try:
    clock = FakeClock(1_800_000_000)
    plant = {"dir_commit_message": probes.mkdir_at("orchestrator/state/commit_message.txt"),
             "dir_report": probes.mkdir_at("reports/CYCLE_01.md"),
             "dir_handoff_md": probes.mkdir_at("orchestrator/state/handoff.md"),
             "dir_request_finish": probes.mkdir_at("orchestrator/state/REQUEST_FINISH"),
             "dir_handoff_json": probes.mkdir_at("orchestrator/state/handoff.json")}[name]
    cfg = {"handoff_mode": "nl"} if name == "dir_handoff_md" else ({"handoff_mode": "tbs"} if name == "dir_handoff_json" else None)
    agent = Agent(clock, plant)
    r, box, t = run(repo, clock, agent, cfg)
    print(name, "result:", box, "sessions:", agent.calls, "pushed:", r.state.get("pending_push"))
    for e in r.state["events"][-5:]:
        print("   ", e["kind"], "|", str(e.get("detail"))[:230])
finally:
    tmp.cleanup()
