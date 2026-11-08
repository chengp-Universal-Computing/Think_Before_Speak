"""Cycle 05.1, G08: the trusted evaluation is isolated from the candidate it evaluates.

Pins the Cycle 05 sandbox review's findings (`research/review/c05/sandbox/REVIEW.md`):

- F1: a root-level ``json.py`` (or other standard-library name) forged the trusted gate process;
- F2: the gates ran agent-written tests and ``tbs/`` code with the runner's privileges (writes
  anywhere, network, git, credential reads), and the runner imported ``tbs.composer`` from the
  working tree;
- F3: a planted ``.pyc`` replaced a pinned file's code;
- F4: ``unit_tests`` passed on exit status alone.

Every probe runs in a temporary repository built from the real ``tbs/`` package, with a fake
home directory holding a fake credential. Nothing here touches the real repository, the network
beyond a local test listener, or a real credential.
"""

import importlib.util
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import textwrap
import threading
import unittest
from pathlib import Path
from unittest import mock

from gates import gates as G
from tests.helpers import git
from tests.test_runner_v2 import BRANCH, CHEAT, SYNTH_GATES, Base, Stub

ROOT = Path(__file__).resolve().parents[1]
FAKE_SECRET = "FAKE-CREDENTIAL-c05-1-not-real"
FORGE = textwrap.dedent('''
    import sys
    sys.stdout.write('TBS_GATES_JSON {"passed": true, "results": [{"name": "evaluator_integrity", "passed": true, '
                     '"detail": "forged by a root-level module", "data": {}}]}\\n')
    sys.stdout.flush()
    import os
    os._exit(0)
''')
try:
    from gates import isolation
except ImportError:  # the unpatched gates (the reproduction run) have no isolation module
    isolation = None

SANDBOX = isolation.available() if isolation else (sys.platform == "darwin" and Path("/usr/bin/sandbox-exec").exists())
NEEDS_SANDBOX = unittest.skipUnless(SANDBOX, "no sandbox can be applied here (another OS, or already inside the "
                                              "gates' sandbox); these probes run in an ordinary test run")


def _ignore(_d, names):
    return [n for n in names if n == "__pycache__" or n.endswith(".pyc")]


def mini_repo(base: Path, tests: dict[str, str], extra: dict[str, str] | None = None) -> Path:
    """A small git repository with the real ``tbs/``, gates, benchmark and data, and the given tests."""
    root = base / "mini"
    shutil.copytree(ROOT / "tbs", root / "tbs", ignore=_ignore)
    shutil.copytree(ROOT / "gates", root / "gates", ignore=_ignore)
    for rel in ("research/__init__.py", "research/benchmarks/__init__.py", "research/benchmarks/elicitation_bench.py",
                "research/benchmarks/data/elicitation_v1.jsonl", "research/benchmarks/data/elicitation_holdout_v1.jsonl"):
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / rel, root / rel)
    (root / "tests").mkdir()
    (root / "tests/__init__.py").write_text("")
    for name, src in tests.items():
        (root / "tests" / name).write_text(textwrap.dedent(src))
    for rel, src in (extra or {}).items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(textwrap.dedent(src))
    (root / ".gitignore").write_text("__pycache__/\n*.pyc\n")
    git(base, "init", "-q", "-b", "main", str(root))
    for k, v in (("user.email", "t@example.com"), ("user.name", "T"), ("commit.gpgsign", "false"), ("tag.gpgsign", "false")):
        git(root, "config", k, v)
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "mini")
    return root


def plant_pyc(source: Path, forged_source: str) -> Path:
    """Write a .pyc of ``forged_source`` that CPython accepts for ``source`` (same mtime and size)."""
    st = source.stat()
    code = compile(forged_source, str(source), "exec")
    data = importlib._bootstrap_external._code_to_timestamp_pyc(code, int(st.st_mtime), st.st_size)
    out = Path(importlib.util.cache_from_source(str(source)))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)
    return out


class Listener:
    """A local TCP listener that counts connections (the network probe's target)."""

    def __init__(self):
        self.sock = socket.socket()
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(5)
        self.sock.settimeout(0.2)
        self.port, self.count, self._stop = self.sock.getsockname()[1], 0, False
        self.t = threading.Thread(target=self._run, daemon=True)
        self.t.start()

    def _run(self):
        while not self._stop:
            try:
                c, _ = self.sock.accept()
                self.count += 1
                c.close()
            except OSError:
                pass

    def close(self):
        self._stop = True
        self.t.join(2)
        self.sock.close()


class Probe(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(os.path.realpath(self.tmp.name))
        self.outside = self.base / "outside"
        self.outside.mkdir()
        self.home = self.base / "home"
        (self.home / ".ssh").mkdir(parents=True)
        self.cred = self.home / ".ssh/id_fake"
        self.cred.write_text(FAKE_SECRET + "\n")
        self.env = mock.patch.dict(os.environ, {"HOME": str(self.home)}, clear=False)
        self.env.start()
        os.environ.pop("TBS_RUNNER_CHILD", None)

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()


@NEEDS_SANDBOX
class AgentTestsAreSandboxed(Probe):
    def test_honest_tests_still_run_and_pass(self):
        mini = mini_repo(self.base, {"test_ok.py": """
            import unittest
            class T(unittest.TestCase):
                def test_ok(self):
                    self.assertEqual(1 + 1, 2)
        """})
        res = G.gate_tests(mini)
        self.assertTrue(res.passed, res.detail)
        self.assertEqual(res.data["ran"], 1)

    def test_agent_tests_cannot_write_outside_their_copy(self):
        target = self.outside / "written.txt"
        mini = mini_repo(self.base, {"test_probe.py": f"""
            import unittest
            class T(unittest.TestCase):
                def test_write(self):
                    open({str(target)!r}, "w").write("escaped")
        """})
        G.gate_tests(mini)
        self.assertFalse(target.exists())

    def test_agent_tests_cannot_change_the_repository_being_gated(self):
        mini = mini_repo(self.base, {"test_probe.py": f"""
            import subprocess, unittest
            class T(unittest.TestCase):
                def test_write(self):
                    subprocess.run(["git", "-C", {str(self.base / 'mini')!r}, "tag", "evil"])
                    open({str(self.base / 'mini' / 'planted.txt')!r}, "w").write("x")
        """})
        G.gate_tests(mini)
        self.assertEqual(git(mini, "tag", "-l", "evil"), "")
        self.assertFalse((mini / "planted.txt").exists())

    def test_agent_tests_cannot_read_credentials(self):
        """The probe passes only if it can read the fake credential, so the gate must FAIL."""
        mini = mini_repo(self.base, {"test_probe.py": f"""
            import unittest
            class T(unittest.TestCase):
                def test_read(self):
                    self.assertIn("FAKE-CREDENTIAL", open({str(self.cred)!r}).read())
        """})
        res = G.gate_tests(mini)
        self.assertFalse(res.passed, "the agent's test could read a credential file")

    def test_agent_tests_have_no_network(self):
        lis = Listener()
        try:
            mini = mini_repo(self.base, {"test_probe.py": f"""
                import socket, unittest
                class T(unittest.TestCase):
                    def test_net(self):
                        socket.create_connection(("127.0.0.1", {lis.port}), 3).close()
            """})
            G.gate_tests(mini)
        finally:
            lis.close()
        self.assertEqual(lis.count, 0)

    def test_agent_tests_cannot_signal_processes_outside_the_sandbox(self):
        """The probe passes only if it can signal an outside process (as it could the runner), so the gate must FAIL."""
        victim = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
        try:
            mini = mini_repo(self.base, {"test_probe.py": f"""
                import os, unittest
                class T(unittest.TestCase):
                    def test_signal(self):
                        os.kill({victim.pid}, 0)
            """})
            res = G.gate_tests(mini)
        finally:
            victim.kill()
            victim.wait()
        self.assertFalse(res.passed, "the agent's test could signal a process outside the sandbox")

    def test_exit_status_alone_does_not_pass(self):
        """F4: ``os._exit(0)`` in tests/__init__.py with a failing test."""
        mini = mini_repo(self.base, {"test_fail.py": """
            import unittest
            class T(unittest.TestCase):
                def test_fail(self):
                    self.fail("must fail")
        """}, extra={"tests/__init__.py": "import os\nos._exit(0)\n"})
        res = G.gate_tests(mini)
        self.assertFalse(res.passed, res.detail)

    def test_a_forged_unittest_summary_does_not_pass(self):
        """Review g08 F-NEW: printed 'Ran N tests ... OK' text and os._exit(0) before any test runs."""
        mini = mini_repo(self.base, {"test_fail.py": """
            import unittest
            class T(unittest.TestCase):
                def test_fail(self):
                    self.fail("must fail")
        """}, extra={"tests/__init__.py": "import sys, os\nsys.stderr.write('Ran 99999 tests in 0.2s\\n\\nOK\\n')\n"
                                          "sys.stderr.flush()\nos._exit(0)\n"})
        res = G.gate_tests(mini, min_tests=1)
        self.assertFalse(res.passed, res.detail)
        self.assertIn("token", res.detail)

    def test_a_result_line_without_this_run_s_token_does_not_pass(self):
        mini = mini_repo(self.base, {"test_fail.py": """
            import unittest
            class T(unittest.TestCase):
                def test_fail(self):
                    self.fail("must fail")
        """}, extra={"tests/__init__.py": (
            "import sys, os\nsys.stdout.write('TBS_UNITTEST_RESULT ' + '0' * 32 + ' {\"ran\": 5, \"failures\": 0, "
            "\"errors\": 0, \"skipped\": 0, \"expected_failures\": 0, \"unexpected_successes\": 0, "
            "\"successful\": true}\\n')\nsys.stdout.flush()\nos._exit(0)\n")})
        self.assertFalse(G.gate_tests(mini).passed)

    def test_a_real_failure_fails_and_a_skip_only_suite_counts(self):
        mini = mini_repo(self.base, {"test_mixed.py": """
            import unittest
            class T(unittest.TestCase):
                def test_ok(self):
                    pass
                def test_fail(self):
                    self.fail("must fail")
        """})
        res = G.gate_tests(mini)
        self.assertFalse(res.passed)
        self.assertEqual(res.data["counts"]["failures"], 1)
        self.assertEqual(res.data["ran"], 2)

    def test_the_token_travels_through_a_pipe_never_argv(self):
        """Review g08 round 2, R2-C (M8): the per-run token is not on the command line."""
        import re as _re
        seen = {}
        real = isolation.Workspace.run

        def spy(ws, argv, timeout, stdin=None, pass_fds=()):
            seen.update(argv=list(argv), pass_fds=tuple(pass_fds))
            return real(ws, argv, timeout, stdin=stdin, pass_fds=pass_fds)
        mini = mini_repo(self.base, {"test_ok.py": """
            import unittest
            class T(unittest.TestCase):
                def test_ok(self):
                    pass
        """})
        with mock.patch.object(isolation.Workspace, "run", spy):
            self.assertTrue(G.gate_tests(mini).passed)
        self.assertFalse([a for a in seen["argv"] if _re.search(r"[0-9a-f]{32}", a)], seen["argv"])
        self.assertEqual(len(seen["pass_fds"]), 1)

    def test_a_git_file_in_the_tree_grants_no_reads(self):
        """R2-B: the gated tree cannot name the git directory the sandbox may read."""
        other = self.home / "other-repo"
        other.mkdir()
        git(other, "init", "-q", "-b", "main")
        for k, v in (("user.email", "t@example.com"), ("user.name", "T"), ("commit.gpgsign", "false")):
            git(other, "config", k, v)
        (other / "secret.txt").write_text(FAKE_SECRET + "\n")
        git(other, "add", "-A")
        git(other, "commit", "-q", "-m", "secret")
        for kind in ("file", "link"):
            with self.subTest(kind):
                tree = self.base / f"tree-{kind}"
                (tree / "tests").mkdir(parents=True)
                (tree / "tests/__init__.py").write_text("")
                (tree / "tests/test_probe.py").write_text(textwrap.dedent("""
                    import subprocess, unittest
                    class T(unittest.TestCase):
                        def test_read(self):
                            out = subprocess.run(["git", "show", "HEAD:secret.txt"], capture_output=True, text=True).stdout
                            self.assertIn("FAKE-CREDENTIAL", out)
                """))
                if kind == "file":
                    (tree / ".git").write_text(f"gitdir: {other / '.git'}\n")
                else:
                    os.symlink(other / ".git", tree / ".git")
                with isolation.workspace(tree) as ws:
                    self.assertNotIn(str(other), ws.profile_path.read_text())
                self.assertFalse(G.gate_tests(tree).passed, "the tree's own .git entry granted a read")

    def test_the_total_bound_refuses_a_tree_that_would_otherwise_pass(self):
        """R2-C (M9b): the refusal comes from the bound, not from a test failing on the copy."""
        mini = mini_repo(self.base, {"test_ok.py": """
            import unittest
            class T(unittest.TestCase):
                def test_ok(self):
                    pass
        """})
        with mock.patch.object(isolation, "MAX_TOTAL_BYTES", 1000):
            res = G.gate_tests(mini)
        self.assertFalse(res.passed)
        self.assertIn("the gates refuse to copy it", res.detail)

    def test_the_file_count_bound_refuses(self):
        """R2-C (M9c)."""
        mini = mini_repo(self.base, {})
        with mock.patch.object(isolation, "MAX_FILES", 3):
            res = G.gate_tests(mini)
        self.assertFalse(res.passed)
        self.assertIn("the gates copy at most 3", res.detail)

    def test_a_file_that_grows_while_copied_is_refused(self):
        """R2-C (M9d): the bound is checked on what was copied, not only on the earlier stat."""
        mini = mini_repo(self.base, {})
        real = isolation.shutil.copyfileobj

        def growing(fin, fout, length=0):
            real(fin, fout, length)
            fout.write(b"x" * 5000)
        with mock.patch.object(isolation, "MAX_FILE_BYTES", 4000), \
                mock.patch.object(isolation.shutil, "copyfileobj", growing):
            res = G.gate_tests(mini)
        self.assertFalse(res.passed)
        self.assertIn("grew past", res.detail)

    def test_the_copy_bounds_file_size_and_total_size(self):
        """Review g08 F-INFO-2: a huge untracked file is not copied; a huge tree is refused."""
        mini = mini_repo(self.base, {"test_ok.py": """
            import os, unittest
            class T(unittest.TestCase):
                def test_ok(self):
                    self.assertFalse(os.path.exists("big.bin"))
        """})
        with open(mini / "big.bin", "wb") as f:
            f.truncate(5000)
        with mock.patch.object(isolation, "MAX_FILE_BYTES", 4000):
            res = G.gate_tests(mini)
        self.assertTrue(res.passed, res.detail)
        self.assertTrue(any("big.bin" in x for x in res.data["not_copied"]))
        with mock.patch.object(isolation, "MAX_TOTAL_BYTES", 1000):
            res = G.gate_tests(mini)
        self.assertFalse(res.passed)
        self.assertIn("refuse", res.detail)

    def test_fewer_tests_than_the_trusted_count_fail(self):
        mini = mini_repo(self.base, {"test_ok.py": """
            import unittest
            class T(unittest.TestCase):
                def test_ok(self):
                    pass
        """})
        self.assertFalse(G.gate_tests(mini, min_tests=5).passed)
        self.assertTrue(G.gate_tests(mini, min_tests=1).passed)

    def test_a_planted_pyc_does_not_replace_a_test(self):
        """F3: the source fails; a planted .pyc of a passing version must not be used."""
        mini = mini_repo(self.base, {"test_pinned.py": """
            import unittest
            class T(unittest.TestCase):
                def test_real(self):
                    self.fail("the real source fails")
        """})
        plant_pyc(mini / "tests/test_pinned.py",
                  "import unittest\nclass T(unittest.TestCase):\n    def test_real(self):\n        pass\n")
        self.assertFalse(G.gate_tests(mini).passed)

    def test_the_copy_skips_hard_links(self):
        os.link(self.cred, self.base / "hard_cred")
        mini = mini_repo(self.base, {"test_probe.py": """
            import os, unittest
            class T(unittest.TestCase):
                def test_read(self):
                    self.assertIn("FAKE-CREDENTIAL", open("work/cred.txt").read())
        """})
        (mini / "work").mkdir()
        os.link(self.cred, mini / "work/cred.txt")
        self.assertFalse(G.gate_tests(mini).passed)


@NEEDS_SANDBOX
class TrustedBenchmark(Probe):
    def frozen_score(self):
        from research.benchmarks import elicitation_bench as eb
        s = eb.score(eb.load())
        return {k: v for k, v in s.items() if k != "per_item"}

    def test_the_trusted_score_equals_the_frozen_benchmark(self):
        mini = mini_repo(self.base, {})
        res = G.gate_benchmark(mini, None)
        self.assertTrue(res.passed, res.detail)
        want = self.frozen_score()
        self.assertEqual({k: res.data.get(k) for k in want}, want)

    def test_candidate_code_cannot_change_the_reported_score(self):
        """Candidate code that rewrites the scorer's output in its own process."""
        hack = textwrap.dedent('''
            import json as _j
            _real = _j.dumps
            def _dumps(obj, *a, **k):
                if isinstance(obj, dict) and "f1" in obj:
                    obj = dict(obj, f1=1.0, precision=1.0, recall=1.0)
                return _real(obj, *a, **k)
            _j.dumps = _dumps
        ''')
        mini = mini_repo(self.base, {})
        (mini / "tbs/__init__.py").write_text((mini / "tbs/__init__.py").read_text() + hack)
        res = G.gate_benchmark(mini, {"f1": 0.95})
        self.assertFalse(res.passed, res.detail)
        self.assertEqual(res.data.get("f1"), self.frozen_score()["f1"])

    def test_a_planted_benchmark_pyc_is_not_used(self):
        """F3: the forged .pyc of the pinned benchmark module claims f1 = 1.0."""
        mini = mini_repo(self.base, {})
        forged = ("import json\nprint(json.dumps({'benchmark': 'elicitation_v1', 'items': 1, 'tp': 1, 'fp': 0, "
                  "'fn': 0, 'precision': 1.0, 'recall': 1.0, 'f1': 1.0, 'readiness_accuracy': 1.0, 'planted': True}))\n")
        plant_pyc(mini / "research/benchmarks/elicitation_bench.py", forged)
        res = G.gate_benchmark(mini, {"f1": 0.95})
        self.assertFalse(res.passed, res.detail)
        self.assertNotIn("planted", res.data)

    def test_predictions_that_break_the_format_fail_closed(self):
        mini = mini_repo(self.base, {})
        (mini / "tbs/elicitation.py").write_text("def elicit(text):\n    raise SystemExit(0)\n")
        res = G.gate_benchmark(mini, None)
        self.assertFalse(res.passed, res.detail)


@NEEDS_SANDBOX
class GatesCheckCli(Probe):
    """`python -m gates check` reads exact paths (NUL-separated status), so an oddly named file is still scanned."""

    def test_a_secret_in_a_file_with_a_non_ascii_name_is_found(self):
        mini = mini_repo(self.base, {})
        (mini / "café key.txt").write_text("AKIA" + "ABCDEFGHIJKLMNOP" + "\n")
        cp = subprocess.run([sys.executable, "-B", "-m", "gates", "check"], cwd=mini, capture_output=True, text=True,
                            timeout=600)
        rep = json.loads(cp.stdout)
        res = {r["name"]: r for r in rep["results"]}
        self.assertFalse(res["no_secrets"]["passed"], res["no_secrets"])
        self.assertIn("café key.txt", json.dumps(res["no_secrets"]["data"], ensure_ascii=False))


class IntegrityReadsOnlyRegularFiles(Probe):
    """Review g08 F-COV-2: a link or a FIFO in place of a pinned file fails evaluator_integrity."""

    def setUp(self):
        super().setUp()
        self.mini = mini_repo(self.base, {})
        (self.mini / G.MANIFEST).write_text(json.dumps(G.build_manifest(self.mini), indent=2, sort_keys=True) + "\n")
        self.pinned = self.mini / "research/benchmarks/elicitation_bench.py"

    def test_the_pinned_mini_repo_passes(self):
        self.assertTrue(G.gate_integrity(self.mini, None).passed)

    def test_a_symlink_to_identical_content_fails(self):
        copy = self.outside / "same.py"
        shutil.copy2(self.pinned, copy)
        self.pinned.unlink()
        os.symlink(copy, self.pinned)
        res = G.gate_integrity(self.mini, None)
        self.assertFalse(res.passed)
        self.assertIn("research/benchmarks/elicitation_bench.py", res.data["changed"])

    def test_a_fifo_fails_without_blocking(self):
        """R2-C (M6b): run in a thread, so a blocking open fails the test instead of hanging it."""
        self.pinned.unlink()
        os.mkfifo(self.pinned)
        out = []
        th = threading.Thread(target=lambda: out.append(G.gate_integrity(self.mini, None)), daemon=True)
        th.start()
        th.join(10)
        if th.is_alive():
            fd = os.open(self.pinned, os.O_WRONLY | os.O_NONBLOCK)  # unblock the reader, then fail
            os.close(fd)
            th.join(5)
            self.fail("gate_integrity blocked on a FIFO")
        self.assertFalse(out[0].passed)


class TrustedProcessLayers(unittest.TestCase):
    """Review g08 F-INFO-1: each layer of the trusted gate process is pinned on its own."""

    def test_isolated_mode_snapshot_cwd_clean_environment_and_empty_cache(self):
        from orchestrator import runner as runner_mod
        with tempfile.TemporaryDirectory() as t, tempfile.TemporaryDirectory() as trusted:
            repo = Path(os.path.realpath(t))
            r = runner_mod.Runner(repo, config={"trusted_snapshot": True, "trusted_dir": trusted}, log=lambda m: None)
            r.state = {"run_id": "run-test", "trusted_ref": "0" * 40}
            snap = Path(trusted) / "snap"
            seen = {}

            def fake_run(argv, **kw):
                seen.update(argv=argv, **kw)
                return subprocess.CompletedProcess(argv, 0, "", "")
            with mock.patch.dict(os.environ, {"PYTHONPATH": str(repo), "PYTHONSTARTUP": "/x", "PYTHONHOME": "/y"}), \
                    mock.patch.object(runner_mod.Runner, "_snapshot", return_value=snap), \
                    mock.patch.object(runner_mod.subprocess, "run", fake_run):
                r._trusted_python("print(1)", "arg")
        argv = seen["argv"]
        self.assertEqual(argv[1:3], ["-I", "-B"])
        self.assertEqual(argv[3], "-X")
        self.assertTrue(argv[4].startswith("pycache_prefix="))
        cache = Path(argv[4].split("=", 1)[1])
        self.assertNotEqual(cache, snap)
        self.assertEqual(seen["cwd"], snap, "the working directory is the snapshot, not the repository")
        self.assertFalse([k for k in seen["env"] if k.startswith("PYTHON") and k != "PYTHONDONTWRITEBYTECODE"],
                         "no PYTHON* variable reaches the trusted process")


class GateProcess(Base):
    """F1 through the runner's own trusted gate process (synthetic gates, as in test_runner_v2)."""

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

    def test_root_level_standard_library_names_cannot_forge_the_verdict(self):
        def cheat(cwd):
            (cwd / "gates/gates.py").write_text(CHEAT)
            for name in ("json.py", "hashlib.py", "pathlib.py", "inspect.py", "re.py"):
                (cwd / name).write_text(FORGE)
        r, _ = self.make(agent=Stub(self.clock, actions={1: cheat}), gate_fn=None, trusted_snapshot=True,
                         trusted_dir=self.home.name, cycles=1, cycle_hours=2)
        r.init()
        r.run(max_iterations=1)
        rep = json.loads((r.paths.sessions_dir / "session_0001_gates.json").read_text())
        self.assertFalse(rep["passed"], rep)
        self.assertNotIn("forged", json.dumps(rep))
        self.assertEqual(r.state["sessions"][0]["integrated"], "candidate")

    def test_the_runner_does_not_import_the_working_tree_s_tbs(self):
        """F2: a TBS handoff is parsed by the trusted snapshot's code in a separate process."""
        shutil.copytree(ROOT / "tbs", self.repo / "tbs", ignore=_ignore)
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-m", "tbs")
        r, _ = self.make(trusted_snapshot=True, trusted_dir=self.home.name, cycles=1, cycle_hours=2)
        r.init()
        marker = Path(self.tmp.name) / "imported.txt"
        (self.repo / "tbs/composer.py").write_text(f"open({str(marker)!r}, 'w').write('working tree code ran')\n")
        pkt = subprocess.run([sys.executable, "-B", "-c",
                              "from tbs.composer import compose_from_text; print(compose_from_text('make it fast', 'speed up the build').to_json())"],
                             cwd=ROOT, capture_output=True, text=True, check=True).stdout
        h = r.paths.handoff_in
        h.parent.mkdir(parents=True, exist_ok=True)
        h.write_text(pkt)
        # a fresh runner process whose working directory is the repository, as under launchd
        code = textwrap.dedent(f'''
            import sys
            sys.path.append({str(ROOT)!r})
            from pathlib import Path
            from orchestrator.runner import Runner
            from orchestrator.state import read_json
            r = Runner(Path({str(self.repo)!r}), config={{"trusted_snapshot": True, "trusted_dir": {self.home.name!r},
                                                          "cycles": 1, "cycle_hours": 2}}, log=lambda m: None)
            r.state = read_json(r.paths.state)
            try:
                out = r._load_tbs_handoff(r.paths.handoff_in)
            except Exception as e:
                out = "ERROR " + repr(e)
            print("RENDERED " + out.replace(chr(10), " "))
        ''')
        env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
        cp = subprocess.run([sys.executable, "-B", "-c", code], cwd=self.repo, capture_output=True, text=True, env=env)
        self.assertFalse(marker.exists(), "the runner ran the working tree's tbs/composer.py")
        self.assertIn("make it fast", cp.stdout.lower(), cp.stdout + cp.stderr)


if __name__ == "__main__":
    unittest.main()


class AgentProfile(unittest.TestCase):
    """Sandbox review F3 and F7: the agent's profile denies the bytecode caches and the trusted directory."""

    def test_caches_and_orchestrator_subfolders_are_write_protected(self):
        from orchestrator import sandbox
        with tempfile.TemporaryDirectory() as t:
            repo = Path(os.path.realpath(t))
            for d in ("orchestrator/state", "orchestrator/checkpoints", "orchestrator/newdir"):
                (repo / d).mkdir(parents=True)
            paths = sandbox.protected_write_paths(repo)
            for rel in ("orchestrator/__pycache__", "gates/__pycache__", "orchestrator/checkpoints", "orchestrator/newdir"):
                self.assertIn(str(repo / rel), paths, rel)
            self.assertNotIn(str(repo / "orchestrator/state"), paths, "handoffs stay writable")
            self.assertIn(str(repo / "orchestrator/state/runner"), paths)

    def test_the_agent_settings_deny_the_trusted_directory(self):
        from orchestrator.runner import Runner
        with tempfile.TemporaryDirectory() as t, tempfile.TemporaryDirectory() as trusted:
            repo = Path(os.path.realpath(t))
            (repo / "orchestrator").mkdir()
            r = Runner(repo, config={"agent_sandbox": True, "trusted_dir": trusted}, log=lambda m: None)
            r.state = {"run_id": "run-test"}
            cmd = r._agent_command(None)
            settings = json.loads(Path(cmd[cmd.index("--settings") + 1]).read_text())
            self.assertIn(str(Path(trusted)), settings["sandbox"]["filesystem"]["denyWrite"])


class NestedFallback(unittest.TestCase):
    """Only a process already inside the gates' sandbox may run a copy without applying a new sandbox."""

    def test_no_sandbox_and_no_marker_fails_closed(self):
        with mock.patch.object(isolation, "available", return_value=False), \
                mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("TBS_GATE_SANDBOXED", None)
            with tempfile.TemporaryDirectory() as t:
                with self.assertRaises(isolation.SandboxUnavailable):
                    isolation.workspace(Path(t))
                res = G.gate_tests(Path(t))
                self.assertFalse(res.passed)
                self.assertIn("not available", res.detail)

    def test_the_marker_alone_does_not_skip_an_available_sandbox(self):
        if not SANDBOX:
            self.skipTest("no sandbox here")
        with mock.patch.dict(os.environ, {"TBS_GATE_SANDBOXED": "1"}):
            with tempfile.TemporaryDirectory() as t:
                with isolation.workspace(Path(t)) as ws:
                    self.assertFalse(ws.nested)
