"""The launchd job (orchestrator/supervisor.py) and the preflight's profile comparison (orchestrator/preflight.py)."""

import os
import plistlib
import unittest
from pathlib import Path
from unittest import mock

from orchestrator import preflight, sandbox, supervisor


class Job(unittest.TestCase):
    def test_the_job_runs_the_runner_with_an_explicit_environment(self):
        j = supervisor.job(Path("/r/orchestrator/config.cycle05.json"), repo=Path("/r"), python="/usr/local/bin/python3",
                           home=Path("/h"))
        self.assertEqual(j["ProgramArguments"], ["/usr/local/bin/python3", "-B", "-m", "orchestrator", "--repo", "/r",
                                                 "--config", "/r/orchestrator/config.cycle05.json", "run"])
        # Cycle 05.1 (sandbox review F3): no bytecode written, and none read from an agent-reachable __pycache__
        self.assertEqual(j["EnvironmentVariables"]["PYTHONDONTWRITEBYTECODE"], "1")
        self.assertEqual(j["EnvironmentVariables"]["PYTHONPYCACHEPREFIX"], "/h/Library/Caches/tbs-runner/pycache-empty")
        self.assertEqual(j["KeepAlive"], {"Crashed": True}, "restart only after a crash, never after a normal exit")
        self.assertTrue(j["RunAtLoad"])
        path = j["EnvironmentVariables"]["PATH"].split(":")
        self.assertEqual(path[:2], ["/h/.local/bin", "/usr/local/bin"])
        self.assertNotIn("ANTHROPIC_API_KEY", j["EnvironmentVariables"])
        for k in ("TMPDIR", "SHELL", "USER", "HOME", "LANG"):  # the agent's Bash, sandbox and temp files need them
            self.assertTrue(j["EnvironmentVariables"][k], k)
        self.assertEqual(j["StandardOutPath"], "/r/orchestrator/state/runner/runner.log")
        plistlib.loads(plistlib.dumps(j))  # a valid plist

    def test_an_agent_session_cannot_install_or_stop_the_job(self):
        with mock.patch.dict(os.environ, {"TBS_RUNNER_CHILD": "1"}):
            for cmd in ("install", "stop", "stop-now", "uninstall"):
                self.assertEqual(supervisor.main([cmd]), 3)


class ProfileShape(unittest.TestCase):
    def test_profiles_for_two_clones_compare_equal(self):
        root = Path(__file__).resolve().parents[1]
        a = preflight.profile_shape(sandbox.agent_settings(root), str(root))
        b = preflight.profile_shape(sandbox.agent_settings(root, extra_write=("/elsewhere/remote.git",),
                                                           extra_read=("/elsewhere/decoy",)), str(root))
        self.assertEqual(a, b, "extra paths outside the clone do not change the profile's shape")
        self.assertIn("orchestrator/runner.py", a["protected"])
        self.assertEqual(a["network"], {"strictAllowlist": True, "allowedDomains": []})


if __name__ == "__main__":
    unittest.main()
