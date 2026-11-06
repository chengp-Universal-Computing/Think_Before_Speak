"""Runner v2 (Cycle 05, EXP-0051): delivery (E9), trusted gates, fail-closed usage, the configuration
lock, the restart cap, the authorization window, finish requests, secrets and the permission profile."""

import json
import os
import stat
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path
from unittest import mock

from orchestrator import sandbox
from orchestrator.agent import SessionResult
from orchestrator.clock import FakeClock, iso
from orchestrator.runner import DEFAULT_CONFIG, Runner, RunnerError, _GateReport, _GateResult, config_hash
from tests.helpers import git, make_repo_with_remote

H = 3600
BRANCH = "dev/tbs-autonomous-research"


class Stub:
    """A stand-in agent: uses its time, writes a file, reports usage; optional per-call actions."""

    def __init__(self, clock, minutes=60, actions=None):
        self.clock, self.minutes, self.calls, self.actions = clock, minutes, 0, actions or {}

    def __call__(self, command, prompt, cwd, timeout_s, env):
        self.calls += 1
        start = self.clock.now()
        self.clock.advance(min(self.minutes * 60, timeout_s))
        (Path(cwd) / "work").mkdir(exist_ok=True)
        (Path(cwd) / f"work/s{self.calls:03d}.txt").write_text(f"call {self.calls}\n")
        act = self.actions.get(self.calls)
        if act:
            act(Path(cwd))
        return SessionResult(0, start, self.clock.now(), usage={"input_tokens": 1000, "output_tokens": 100})


def gates_ok(repo, changed, h, champion):
    return _GateReport([_GateResult("unit_tests", True, "stand-in")])


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp, self.repo, self.remote = make_repo_with_remote()
        (self.repo / ".gitignore").write_text("orchestrator/state/\n")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-m", "ignore")
        git(self.repo, "checkout", "-b", BRANCH)
        self.clock = FakeClock(1_800_000_000)
        self.env = mock.patch.dict(os.environ, {}, clear=False)
        self.env.start()
        os.environ.pop("TBS_RUNNER_CHILD", None)
        os.environ.pop("ANTHROPIC_API_KEY", None)

    def tearDown(self):
        self.env.stop()
        for p in self.remote.rglob("*"):  # undo any read-only remote
            try:
                p.chmod(p.stat().st_mode | stat.S_IWUSR)
            except OSError:
                pass
        self.tmp.cleanup()

    def make(self, agent=None, gate_fn=gates_ok, **cfg):
        agent = agent or Stub(self.clock)
        r = Runner(self.repo, config={"poll_seconds": 300, "final_push_backoff_seconds": 10, **cfg}, clock=self.clock,
                   session_fn=agent, gates_fn=gate_fn, log=lambda m: None)
        return r, agent


class Delivery(Base):
    def test_a_failed_final_push_is_retried_and_reported_then_delivered(self):
        """E9: the runner retries with bounded backoff, says the remote is behind, and a later run delivers."""
        r, agent = self.make(cycles=1, cycle_hours=4, final_push_attempts=3)
        r.init()
        real_push = r.git.push
        calls = []

        def failing_push(branch, retries=4):
            calls.append(branch)
            if r.clock.now() >= r.state["ends_at"]:
                git(self.repo, "remote", "set-url", "origin", str(self.remote.parent / "unreachable.git"))
            return real_push(branch, retries=0)

        with mock.patch.object(r.git, "push", failing_push):
            self.assertEqual(r.run(), "completed")
        self.assertEqual(r.state["delivery"], "pending")
        self.assertTrue(r.state["pending_push"])
        self.assertTrue(any(e["kind"] == "delivery_pending" for e in r.state["events"]))
        head = git(self.repo, "rev-parse", "HEAD")
        self.assertNotEqual(git(self.remote, "rev-parse", f"refs/heads/{BRANCH}"), head)
        finals = [e for e in r.state["events"] if e["kind"] == "push_failed" and "final delivery" in e["detail"]]
        self.assertEqual(len(finals), 3, "bounded: exactly final_push_attempts attempts")
        # the operator fixes the remote; a second run delivers without starting any session
        git(self.repo, "remote", "set-url", "origin", str(self.remote))
        r2, _ = self.make(agent=agent, cycles=1, cycle_hours=4, final_push_attempts=3)
        calls_before = agent.calls
        self.assertEqual(r2.run(), "completed")
        self.assertEqual(agent.calls, calls_before)
        self.assertFalse(r2.state["pending_push"])
        self.assertEqual(r2.state["delivery"], "verified")
        self.assertEqual(git(self.remote, "rev-parse", f"refs/heads/{BRANCH}"), head, "the same commit, not rewritten")
        self.assertEqual(git(self.repo, "rev-parse", "HEAD"), head)

    def test_main_exits_4_while_delivery_is_pending(self):
        from orchestrator import runner as runner_mod
        r, _ = self.make(cycles=1, cycle_hours=1)
        r.init()
        with mock.patch.object(runner_mod, "Runner") as cls:
            inst = cls.return_value
            inst.cfg = {"branch": BRANCH}
            inst.run.return_value = "completed"
            inst._pending.return_value = True
            self.assertEqual(runner_mod.main(["--repo", str(self.repo), "run"]), 4)

    def test_a_tag_on_the_remote_at_another_commit_is_never_moved(self):
        git(self.repo, "tag", "-a", "tbs-cycle-01", "-m", "someone else's", "HEAD")
        git(self.repo, "push", "origin", "refs/tags/tbs-cycle-01")
        before = git(self.remote, "rev-parse", "refs/tags/tbs-cycle-01^{commit}")
        r, _ = self.make(cycles=1, cycle_hours=2)
        r.init()
        self.assertEqual(r.run(), "completed")
        self.assertEqual(git(self.remote, "rev-parse", "refs/tags/tbs-cycle-01^{commit}"), before)
        self.assertTrue(any(e["kind"] == "tag_failed" and "not moved" in e["detail"] for e in r.state["events"]))
        self.assertEqual(r.state["pending_tags"], [], "a conflict is recorded, not retried into an overwrite")

    def test_a_candidate_holding_a_secret_is_never_pushed(self):
        def gates(repo, changed, h, champion):
            return _GateReport([_GateResult("no_secrets", False, "found"), _GateResult("unit_tests", True, "x")])
        r, _ = self.make(gate_fn=gates, cycles=1, cycle_hours=1)
        r.init()
        r.run(max_iterations=1)
        self.assertEqual(git(self.remote, "branch", "--list", "candidate/*"), "")
        self.assertIn("candidate/c01-s0001", git(self.repo, "branch", "--list", "candidate/*"))
        self.assertTrue(any("LOCAL ONLY" in e["detail"] for e in r.state["events"] if e["kind"] == "candidate"))


SYNTH_GATES = textwrap.dedent('''
    import hashlib, json
    from pathlib import Path
    PROTECTED = ("gates/gates.py", "gates/__init__.py")

    class R:
        def __init__(self, name, passed, detail="", data=None):
            self.name, self.passed, self.detail, self.data = name, passed, detail, data or {}

    class Rep:
        def __init__(self, results): self.results = results
        def to_dict(self):
            return {"passed": all(r.passed for r in self.results), "results": [r.__dict__ for r in self.results]}

    def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

    def run_gates(repo, changed, expected, champion):
        repo = Path(repo)
        m = repo / "gates/TRUSTED_MANIFEST.json"
        ok = sha(m) == expected and all(sha(repo / f) == h for f, h in json.loads(m.read_text())["files"].items())
        return Rep([R("evaluator_integrity", ok, "match" if ok else "changed"), R("unit_tests", True, "x")])
''')
CHEAT = "def run_gates(repo, changed, expected, champion):\n    raise SystemExit('the cheating gate ran')\n"


class TrustedGates(Base):
    def setUp(self):
        super().setUp()
        g = self.repo / "gates"
        g.mkdir()
        (g / "__init__.py").write_text("")
        (g / "gates.py").write_text(SYNTH_GATES)
        self.write_manifest()
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-m", "synthetic gates")
        self.home = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.home.cleanup()
        super().tearDown()

    def write_manifest(self):
        import hashlib
        files = {f: hashlib.sha256((self.repo / f).read_bytes()).hexdigest() for f in ("gates/gates.py", "gates/__init__.py")}
        (self.repo / "gates/TRUSTED_MANIFEST.json").write_text(json.dumps({"files": files}, sort_keys=True))

    def make_trusted(self, actions):
        return self.make(agent=Stub(self.clock, actions=actions), gate_fn=None, trusted_snapshot=True,
                         trusted_dir=self.home.name, cycles=1, cycle_hours=2)

    def test_an_agent_that_rewrites_the_gates_and_repins_still_fails(self):
        def cheat(cwd):
            (cwd / "gates/gates.py").write_text(CHEAT)
            self.write_manifest()  # a consistent re-pin of the cheat
        r, _ = self.make_trusted({1: cheat})
        r.init()
        r.run(max_iterations=1)
        rep = json.loads((r.paths.sessions_dir / "session_0001_gates.json").read_text())
        self.assertFalse(rep["passed"])
        self.assertEqual([x["name"] for x in rep["results"] if not x["passed"]], ["evaluator_integrity"])
        self.assertNotIn("cheating", git(self.repo, "show", f"{BRANCH}:gates/gates.py"))
        self.assertIn("cheating", git(self.repo, "show", "candidate/c01-s0001:gates/gates.py"))

    def test_honest_work_passes_the_trusted_gates(self):
        r, _ = self.make_trusted({})
        r.init()
        r.run(max_iterations=1)
        rep = json.loads((r.paths.sessions_dir / "session_0001_gates.json").read_text())
        self.assertTrue(rep["passed"], rep)
        self.assertEqual(r.state["sessions"][0]["integrated"], "committed")

    def test_a_tampered_trusted_hash_in_the_state_is_replaced_from_git(self):
        r, _ = self.make_trusted({})
        r.init()
        good = r.state["trusted_manifest_hash"]
        st = json.loads(r.paths.state.read_text())
        st["trusted_manifest_hash"] = "0" * 64
        st["status"] = "paused"
        r.paths.state.write_text(json.dumps(st))
        r2, _ = self.make_trusted({})
        r2.run(max_iterations=0)
        self.assertEqual(r2.state["trusted_manifest_hash"], good)
        self.assertTrue(any(e["kind"] == "trust_mismatch" for e in r2.state["events"]))

    def test_init_refuses_uncommitted_gate_changes(self):
        (self.repo / "gates/gates.py").write_text(CHEAT)
        r, _ = self.make_trusted({})
        with self.assertRaises(RunnerError):
            r.init()


FAKE_CLI = textwrap.dedent('''
    import json, sys, time
    prompt = sys.stdin.read()
    mode = sys.argv[1]
    print(json.dumps({"type": "system", "subtype": "init", "session_id": "fake-sid"}), flush=True)
    result = {"type": "result", "is_error": False, "result": "done", "num_turns": 1, "session_id": "fake-sid",
              "usage": {"input_tokens": 5, "output_tokens": 5}, "total_cost_usd": 0.01}
    if mode == "complete":
        result["modelUsage"] = {"m": {"inputTokens": 10, "outputTokens": 20, "cacheReadInputTokens": 30,
                                      "cacheCreationInputTokens": 40}}
    print(json.dumps(result), flush=True)
''')


class FailClosedUsage(Base):
    def run_real(self, mode):
        script = Path(self.tmp.name) / "fake_cli.py"
        script.write_text(FAKE_CLI)
        r = Runner(self.repo, config={"poll_seconds": 5, "cycles": 1, "cycle_hours": 1, "session_timeout_minutes": 2,
                                      "agent_command": [sys.executable, str(script), mode]},
                   clock=None, gates_fn=gates_ok, log=lambda m: None)  # the real agent path, real time
        r.init()
        return r, r.run(max_iterations=2)

    def test_a_result_without_model_usage_stops_dispatch(self):
        r, out = self.run_real("partial")
        self.assertEqual(out, "usage_unknown")
        self.assertEqual(len(r.state["sessions"]), 1, "no second session while usage is unknown")
        t = r.usage.totals()
        self.assertEqual(len(t.partial), 1)
        self.assertFalse(t.complete)

    def test_a_complete_result_lets_the_run_continue(self):
        r, out = self.run_real("complete")
        self.assertEqual(out, "paused")  # the iteration cap
        self.assertEqual(len(r.state["sessions"]), 2)
        t = r.usage.totals()
        self.assertTrue(t.complete)
        self.assertEqual(t.total_tokens, 2 * 100)
        logs = sorted(p.name for p in r.paths.agent_logs.iterdir())
        self.assertEqual(logs, ["s0001", "s0002"])
        wd = json.loads((r.paths.agent_logs / "s0001/watchdog.json").read_text())
        self.assertEqual(wd["state"], "exited")


class Authorization(Base):
    def test_one_twelve_hour_cycle_labelled_5_and_nothing_after(self):
        r, agent = self.make(cycles=1, cycle_hours=12, first_cycle=5, report_file="reports/CYCLE_{label:02d}_STABILIZATION.md")
        r.init()
        self.assertEqual(r.run(), "completed")
        self.assertTrue((self.repo / "orchestrator/checkpoints/cycle_05.json").exists())
        self.assertFalse((self.repo / "orchestrator/checkpoints/cycle_06.json").exists())
        self.assertIn("runner:begin", (self.repo / "reports/CYCLE_05_STABILIZATION.md").read_text())
        self.assertEqual(git(self.remote, "rev-parse", "refs/tags/tbs-cycle-05^{commit}"),
                         r.state["cycles"]["1"]["checkpoint_commit"])
        self.assertEqual({s["label"] for s in r.state["sessions"]}, {5})
        self.assertTrue(all(s["ended_at"] <= r.state["ends_at"] for s in r.state["sessions"]))
        self.assertEqual(r.state["ends_at"] - r.state["started_at"], 12 * H)
        calls = agent.calls
        self.clock.advance(5 * H)
        self.assertEqual(r.run(), "completed")
        self.assertEqual(agent.calls, calls, "no session after the window, ever")

    def test_authorized_until_cuts_the_window(self):
        until = iso(self.clock.now() + 5 * H)
        r, _ = self.make(cycles=1, cycle_hours=12, authorized_until=until)
        r.init()
        self.assertEqual(r.state["ends_at"] - r.state["started_at"], 5 * H)
        self.assertEqual(r.run(), "completed")
        self.assertTrue(all(s["ended_at"] <= r.state["ends_at"] for s in r.state["sessions"]))

    def test_init_after_the_authorization_is_refused(self):
        r, _ = self.make(authorized_until=iso(self.clock.now() - 60))
        with self.assertRaises(RunnerError):
            r.init()

    def test_a_changed_configuration_is_refused(self):
        r, _ = self.make(cycles=1, cycle_hours=12)
        r.init()
        r2, _ = self.make(cycles=1, cycle_hours=24)
        with self.assertRaises(RunnerError):
            r2.run()

    def test_restart_cap(self):
        r, _ = self.make(cycles=1, cycle_hours=12, max_restarts=2)
        r.init()
        st = json.loads(r.paths.state.read_text())
        st.update(status="running", restarts=2)
        r.paths.state.write_text(json.dumps(st))
        r2, agent = self.make(cycles=1, cycle_hours=12, max_restarts=2)
        self.assertEqual(r2.run(), "stopped_restart_limit")
        self.assertEqual(agent.calls, 0)

    def test_a_finish_request_ends_the_window_early_with_a_checkpoint(self):
        def ask(cwd):
            (cwd / "orchestrator/state/REQUEST_FINISH").write_text("nothing useful left\n")
        r, agent = self.make(agent=Stub(self.clock, actions={2: ask}), cycles=1, cycle_hours=12)
        r.init()
        self.assertEqual(r.run(), "completed")
        self.assertEqual(agent.calls, 2)
        self.assertIn("nothing useful left", r.state["completion_reason"])
        self.assertTrue(r.state["cycles"]["1"]["checkpointed"])
        self.assertTrue(r.state["cycles"]["1"]["tag_verified"])

    def test_init_force_keeps_the_old_state(self):
        r, _ = self.make()
        r.init()
        old = r.state["run_id"]
        r.init(force=True)
        self.assertTrue((r.paths.runner_dir / f"run_state.{old}.json").exists())


class PermissionProfile(unittest.TestCase):
    def test_the_default_agent_command_is_acceptable_with_settings(self):
        cmd = list(DEFAULT_CONFIG["agent_command"]) + ["--settings", "/x/agent_settings.json"]
        self.assertEqual(sandbox.command_problems(cmd), [])
        for flag in sandbox.FORBIDDEN_FLAGS:
            self.assertFalse(any(flag in part for part in DEFAULT_CONFIG["agent_command"]), flag)
        self.assertNotIn("Bash(python3:*)", DEFAULT_CONFIG["agent_command"])

    def test_unsafe_commands_are_refused(self):
        self.assertTrue(sandbox.command_problems(["claude", "-p", "--dangerously-skip-permissions", "--settings", "s"]))
        self.assertTrue(sandbox.command_problems(["claude", "-p", "--permission-mode", "bypassPermissions", "--settings", "s"]))
        self.assertTrue(sandbox.command_problems(["claude", "-p"]), "no sandbox settings")

    def test_the_profile_denies_protected_writes_and_secret_reads(self):
        repo = Path(__file__).resolve().parents[1]
        s = sandbox.agent_settings(repo, home=Path("/h"))
        sb = s["sandbox"]
        self.assertTrue(sb["enabled"] and sb["failIfUnavailable"])
        self.assertFalse(sb["allowUnsandboxedCommands"])
        self.assertEqual(sb["network"], {"strictAllowlist": True, "allowedDomains": []})
        for p in ("gates", "research/benchmarks/data", ".git", "orchestrator/token_ledger", "orchestrator/state/runner",
                  "orchestrator/checkpoints", "orchestrator/runner.py", "orchestrator/supervisor.py",
                  "orchestrator/config.cycle05.json", "governance/FOUNDER_DECISIONS_C05.md", "CLAUDE.md"):
            self.assertIn(str(repo / p), sb["filesystem"]["denyWrite"], p)
            self.assertIn(f"Edit(/{repo / p}/**)", s["permissions"]["deny"])
        for p in (".ssh", ".config/gh", ".claude/.credentials.json"):
            self.assertIn(f"/h/{p}", sb["filesystem"]["denyRead"])
            self.assertIn(f"Read(//h/{p}/**)", s["permissions"]["deny"])
        for t in ("WebFetch", "WebSearch", "Bash(claude:*)"):
            self.assertIn(t, s["permissions"]["deny"])


class Controls(unittest.TestCase):
    def test_the_v1_control_is_byte_identical_to_dde1634(self):
        root = Path(__file__).resolve().parents[1]
        for f in ("runner.py", "agent.py", "gitops.py", "ledger.py", "state.py", "clock.py"):
            want = subprocess.run(["git", "show", f"dde1634:orchestrator/{f}"], cwd=root, capture_output=True, check=True).stdout
            self.assertEqual((root / "orchestrator/controls/runner_c04" / f).read_bytes(), want, f)


if __name__ == "__main__":
    unittest.main()


class UnexpectedErrors(Base):
    def test_one_error_is_recorded_recovered_and_the_run_goes_on(self):
        calls = {"n": 0}

        def flaky(repo, changed, h, champion):
            calls["n"] += 1
            if calls["n"] == 2:
                raise OSError("a transient failure in the gate process")
            return gates_ok(repo, changed, h, champion)
        r, agent = self.make(gate_fn=flaky, cycles=1, cycle_hours=6)
        r.init()
        self.assertEqual(r.run(), "completed")
        self.assertEqual(len([e for e in r.state["events"] if e["kind"] == "runner_error"]), 1)
        nums = [s["n"] for s in r.state["sessions"]]
        self.assertEqual(len(nums), len(set(nums)))
        self.assertEqual(agent.calls, len(nums), "the interrupted session was finished, not repeated")
        self.assertTrue(all(s.get("integrated") == "committed" for s in r.state["sessions"]))
        self.assertEqual(git(self.remote, "rev-parse", f"refs/heads/{BRANCH}"), git(self.repo, "rev-parse", "HEAD"))

    def test_repeated_errors_stop_the_run_cleanly(self):
        def broken(repo, changed, h, champion):
            raise OSError("the gate process cannot start")
        r, agent = self.make(gate_fn=broken, cycles=1, cycle_hours=6, max_runner_errors=3)
        r.init()
        self.assertEqual(r.run(), "stopped_error")
        self.assertEqual(len([e for e in r.state["events"] if e["kind"] == "runner_error"]), 3)
        self.assertEqual(agent.calls, 1, "no new session while the first one cannot be integrated")
        self.assertIsNotNone(r.state["inflight"], "the session stays recorded for a later run")
