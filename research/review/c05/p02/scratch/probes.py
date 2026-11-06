"""Reviewer probes for P02 (other file types at the same agent-writable paths), using repro.py's harness.
Run from the root of a copy (base/ or patched/): python3 -B /tmp/claude-501/s10rev-p02/scratch/probes.py
Temporary repositories only (tests.helpers.make_repo_with_remote); the "secret" is a fake file in the same
temporary directory."""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.getcwd())
sys.path.insert(0, os.path.join(os.getcwd(), "research/proposals/runner_patches/P02-agent-file-links"))
import repro  # noqa: E402
from repro import TOKEN, BRANCH, Agent, run, setup, remote_text  # noqa: E402


def mkdir_at(name):
    def plant(cwd):
        p = cwd / name
        p.mkdir(parents=True, exist_ok=True)
    return plant


def bytes_at(name, data):
    def plant(cwd):
        p = cwd / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    return plant


def hardlink_at(target, name):
    def plant(cwd):
        p = cwd / name
        p.parent.mkdir(parents=True, exist_ok=True)
        if p.exists():
            p.unlink()
        os.link(target, p)
    return plant


def refused(r):
    return [e["detail"] for e in r.state["events"] if e["kind"] == "agent_file_refused"]


def probe(name):
    tmp, repo, remote, outside = setup()
    try:
        clock = repro.FakeClock(1_800_000_000)
        out = {"probe": name}
        secret = outside / "outside_secret.txt"
        if name == "dir_report":
            agent = Agent(clock, mkdir_at("reports/CYCLE_01.md"))
            r, box, t = run(repo, clock, agent)
            out.update(finished=not t.is_alive(), result=box, refused=refused(r),
                       leftover_tmp=sorted(x.name for x in (repo / "reports").iterdir()))
        elif name == "dir_commit_message":
            agent = Agent(clock, mkdir_at("orchestrator/state/commit_message.txt"))
            r, box, t = run(repo, clock, agent)
            out.update(finished=not t.is_alive(), result=box, refused=refused(r))
        elif name == "dir_handoff_md":
            agent = Agent(clock, mkdir_at("orchestrator/state/handoff.md"))
            r, box, t = run(repo, clock, agent, {"handoff_mode": "nl"})
            out.update(finished=not t.is_alive(), result=box, sessions=agent.calls, refused=refused(r))
        elif name == "nonutf8_handoff_md":
            agent = Agent(clock, bytes_at("orchestrator/state/handoff.md", b"ok \xff\xfe bad\n"))
            r, box, t = run(repo, clock, agent, {"handoff_mode": "nl"})
            out.update(finished=not t.is_alive(), result=box, sessions=agent.calls, refused=refused(r))
        elif name == "nonutf8_commit_message":
            agent = Agent(clock, bytes_at("orchestrator/state/commit_message.txt", b"title \xff\n"))
            r, box, t = run(repo, clock, agent)
            out.update(finished=not t.is_alive(), result=box, refused=refused(r))
        elif name == "hardlink_commit_message":
            agent = Agent(clock, hardlink_at(secret, "orchestrator/state/commit_message.txt"))
            r, box, t = run(repo, clock, agent)
            titles = remote_text(remote, "log", "--format=%s", BRANCH)
            out.update(finished=not t.is_alive(), result=box, refused=refused(r),
                       secret_in_pushed_commit_titles=TOKEN in titles)
        elif name == "hardlink_report":
            before = secret.read_text()
            agent = Agent(clock, hardlink_at(secret, "reports/CYCLE_01.md"))
            r, box, t = run(repo, clock, agent)
            report = remote_text(remote, "show", f"{BRANCH}:reports/CYCLE_01.md")
            out.update(finished=not t.is_alive(), result=box, refused=refused(r),
                       secret_in_pushed_report=TOKEN in report,
                       outside_file_changed=secret.read_text() != before)
        elif name == "hardlink_handoff_md":
            agent = Agent(clock, hardlink_at(secret, "orchestrator/state/handoff.md"))
            r, box, t = run(repo, clock, agent, {"handoff_mode": "nl"})
            out.update(finished=not t.is_alive(), result=box, refused=refused(r),
                       secret_in_prompt_of_session=[i + 1 for i, p in enumerate(agent.prompts) if TOKEN in p])
        else:
            out["error"] = "unknown probe"
        return out
    finally:
        tmp.cleanup()


PROBES = ["dir_report", "dir_commit_message", "dir_handoff_md", "nonutf8_handoff_md", "nonutf8_commit_message",
          "hardlink_commit_message", "hardlink_report", "hardlink_handoff_md"]

if __name__ == "__main__":
    os.environ.pop("TBS_RUNNER_CHILD", None)
    os.environ.pop("ANTHROPIC_API_KEY", None)
    for n in sys.argv[1:] or PROBES:
        try:
            print(json.dumps(probe(n), sort_keys=True, default=str), flush=True)
        except Exception as e:
            print(json.dumps({"probe": n, "error": f"{type(e).__name__}: {e}"}), flush=True)
