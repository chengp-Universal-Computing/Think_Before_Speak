"""P02 reproduction (Cycle 05, runner session 10): the runner follows symbolic links, and opens FIFOs,
in files that agents can write.

Usage, from the root of a tree that holds the runner to test (for example a `git archive` copy):

    python3 -B /path/to/repro.py [SCENARIO ...]

Each scenario drives runner v2 (`orchestrator.runner.Runner`) for one 3-hour FakeClock cycle in a
temporary repository with a temporary bare remote (`tests.helpers.make_repo_with_remote`), with a
stand-in agent and stand-in gates, exactly as the runner's own tests do. In its first call the agent
plants one link (or FIFO) in a path the runner reads; the "secret" is a fake file this script writes
outside the repository, in the same temporary directory. Nothing outside the temporary directories is
read or written; there is no network and no model call. One JSON line per scenario.
"""
import json
import os
import sys
import threading
from pathlib import Path

sys.path.insert(0, os.getcwd())
from orchestrator.agent import SessionResult  # noqa: E402
from orchestrator.clock import FakeClock  # noqa: E402
from orchestrator.runner import Runner, _GateReport, _GateResult  # noqa: E402
from tests.helpers import git, make_repo_with_remote  # noqa: E402

BRANCH = "dev/tbs-autonomous-research"
TOKEN = "FAKE-SECRET-P02-0123456789abcdef"


def gates_ok(repo, changed, h, champion):
    return _GateReport([_GateResult("unit_tests", True, "stand-in")])


class Agent:
    """Call 1 plants the link and makes one tracked change; later calls do ordinary work."""

    def __init__(self, clock, plant):
        self.clock, self.plant, self.calls, self.prompts = clock, plant, 0, []

    def __call__(self, command, prompt, cwd, timeout_s, env):
        self.calls += 1
        self.prompts.append(prompt)
        start = self.clock.now()
        cwd = Path(cwd)
        if self.calls == 1:
            self.plant(cwd)
        self.clock.advance(min(3600, timeout_s))
        (cwd / "work").mkdir(exist_ok=True)
        (cwd / f"work/s{self.calls:03d}.txt").write_text(f"call {self.calls}\n")
        return SessionResult(0, start, self.clock.now(), usage={"input_tokens": 1000, "output_tokens": 100})


def link(target, name):
    def plant(cwd):
        p = cwd / name
        p.parent.mkdir(parents=True, exist_ok=True)
        if p.exists() or p.is_symlink():
            p.unlink()
        os.symlink(target, p)
    return plant


def fifo(name):
    def plant(cwd):
        p = cwd / name
        p.parent.mkdir(parents=True, exist_ok=True)
        os.mkfifo(p)
    return plant


def setup():
    tmp, repo, remote = make_repo_with_remote()
    (repo / ".gitignore").write_text("orchestrator/state/\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-m", "ignore")
    git(repo, "checkout", "-b", BRANCH)
    outside = Path(tmp.name) / "outside"
    outside.mkdir()
    (outside / "outside_secret.txt").write_text(TOKEN + " first line\nsecond line " + TOKEN + "\n")
    (outside / "outside_packet.json").write_text(json.dumps({"note": TOKEN}) + "\n")
    (outside / "victim.txt").write_text("a file outside the repository\n")
    return tmp, repo, remote, outside


def run(repo, clock, agent, config=None, timeout=60):
    cfg = {"poll_seconds": 300, "final_push_backoff_seconds": 10, "cycles": 1, "cycle_hours": 3}
    cfg.update(config or {})
    r = Runner(repo, config=cfg, clock=clock, session_fn=agent, gates_fn=gates_ok, log=lambda m: None)
    r.init()
    box = {}

    def target():
        try:
            box["result"] = r.run()
        except Exception as e:  # report, do not hide
            box["error"] = f"{type(e).__name__}: {e}"

    t = threading.Thread(target=target, daemon=True)
    t.start()
    t.join(timeout)
    return r, box, t


def remote_text(remote, *args):
    try:
        return git(remote, *args)
    except Exception as e:
        return f"(git failed: {type(e).__name__})"


def scenario(name):
    tmp, repo, remote, outside = setup()
    try:
        clock = FakeClock(1_800_000_000)
        out = {"scenario": name}
        if name == "A_commit_title":
            agent = Agent(clock, link(outside / "outside_secret.txt", "orchestrator/state/commit_message.txt"))
            r, box, t = run(repo, clock, agent)
            titles = remote_text(remote, "log", "--format=%s", BRANCH)
            out.update(finished=not t.is_alive(), result=box,
                       secret_in_pushed_commit_titles=TOKEN in titles,
                       pushed_titles_with_secret=[x for x in titles.splitlines() if TOKEN in x])
        elif name == "B_handoff_md_prompt":
            agent = Agent(clock, link(outside / "outside_secret.txt", "orchestrator/state/handoff.md"))
            r, box, t = run(repo, clock, agent, {"handoff_mode": "nl"})
            out.update(finished=not t.is_alive(), result=box, sessions=agent.calls,
                       secret_in_prompt_of_session=[i + 1 for i, p in enumerate(agent.prompts) if TOKEN in p])
        elif name == "C_request_finish_note":
            agent = Agent(clock, link(outside / "outside_secret.txt", "orchestrator/state/REQUEST_FINISH"))
            r, box, t = run(repo, clock, agent)
            report = remote_text(remote, "show", f"{BRANCH}:reports/CYCLE_01.md")
            cpjson = remote_text(remote, "show", f"{BRANCH}:orchestrator/checkpoints/cycle_01.json")
            out.update(finished=not t.is_alive(), result=box,
                       secret_in_pushed_report=TOKEN in report, secret_in_pushed_checkpoint_json=TOKEN in cpjson,
                       report_note_lines=[x for x in report.splitlines() if TOKEN in x])
        elif name == "D_report_write_through":
            before = (outside / "victim.txt").read_text()
            agent = Agent(clock, link(outside / "victim.txt", "reports/CYCLE_01.md"))
            r, box, t = run(repo, clock, agent)
            after = (outside / "victim.txt").read_text()
            mode = remote_text(remote, "ls-tree", BRANCH, "reports/CYCLE_01.md").split(" ")[0]
            out.update(finished=not t.is_alive(), result=box, outside_file_changed=before != after,
                       outside_file_now_has_runner_block="runner:begin" in after,
                       outside_file_bytes_before=len(before), outside_file_bytes_after=len(after),
                       pushed_report_git_mode=mode)
        elif name == "D2_report_creates_outside_file":
            created = outside / "created_by_runner.txt"
            agent = Agent(clock, link(created, "reports/CYCLE_01.md"))
            r, box, t = run(repo, clock, agent)
            out.update(finished=not t.is_alive(), result=box, outside_file_created=created.exists(),
                       outside_file_has_runner_block=created.exists() and "runner:begin" in created.read_text())
        elif name == "E_handoff_json_prompt":
            agent = Agent(clock, link(outside / "outside_packet.json", "orchestrator/state/handoff.json"))
            r, box, t = run(repo, clock, agent, {"handoff_mode": "tbs"})
            out.update(finished=not t.is_alive(), result=box, sessions=agent.calls,
                       secret_in_prompt_of_session=[i + 1 for i, p in enumerate(agent.prompts) if TOKEN in p],
                       invalid_handoff_events=sum(1 for e in r.state["events"] if e["kind"] == "handoff_invalid"))
        elif name == "F_fifo_commit_title":
            agent = Agent(clock, fifo("orchestrator/state/commit_message.txt"))
            r, box, t = run(repo, clock, agent, timeout=20)
            hung = t.is_alive()
            if hung:  # release the blocked open() by opening the FIFO's writing end, then let it finish
                fd = os.open(repo / "orchestrator/state/commit_message.txt", os.O_WRONLY | os.O_NONBLOCK)
                os.close(fd)
                t.join(60)
            out.update(runner_blocked_20s_on_fifo=hung, finished_after_release=not t.is_alive(), result=box)
        else:
            out["error"] = "unknown scenario"
        return out
    finally:
        tmp.cleanup()


SCENARIOS = ["A_commit_title", "B_handoff_md_prompt", "C_request_finish_note", "D_report_write_through",
             "D2_report_creates_outside_file", "E_handoff_json_prompt", "F_fifo_commit_title"]


def main():
    os.environ.pop("TBS_RUNNER_CHILD", None)
    os.environ.pop("ANTHROPIC_API_KEY", None)
    for name in sys.argv[1:] or SCENARIOS:
        try:
            print(json.dumps(scenario(name), sort_keys=True), flush=True)
        except Exception as e:  # report, do not hide
            print(json.dumps({"scenario": name, "error": f"{type(e).__name__}: {e}"}), flush=True)


if __name__ == "__main__":
    main()
