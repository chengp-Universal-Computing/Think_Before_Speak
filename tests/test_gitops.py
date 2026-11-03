import unittest

from orchestrator.gitops import Git, GitError
from tests.helpers import git, make_repo_with_remote


class GitOpsTests(unittest.TestCase):
    def setUp(self):
        self.tmp, self.repo, self.remote = make_repo_with_remote()
        self.g = Git(self.repo)
        self.g.ensure_branch("dev/x")

    def tearDown(self):
        self.tmp.cleanup()

    def test_commit_excludes_and_push_verifies(self):
        (self.repo / "a.txt").write_text("a")
        (self.repo / "orchestrator/state").mkdir(parents=True)
        (self.repo / "orchestrator/state/run_state.json").write_text("{}")
        sha = self.g.commit_all("add a", exclude=["orchestrator/state/*"])
        self.assertIsNotNone(sha)
        self.assertNotIn("run_state.json", git(self.repo, "show", "--name-only", "HEAD"))
        res = self.g.push("dev/x")
        self.assertTrue(res.ok)
        self.assertEqual(git(self.remote, "rev-parse", "refs/heads/dev/x"), sha)
        self.assertIsNone(self.g.commit_all("nothing", exclude=["orchestrator/state/*"]))

    def test_force_push_forbidden(self):
        with self.assertRaises(GitError):
            self.g.run("push", "--force", "origin", "dev/x")

    def test_tags_never_overwritten(self):
        self.assertTrue(self.g.create_tag("tbs-cycle-01", "first"))
        first = git(self.repo, "rev-parse", "tbs-cycle-01^{commit}")
        (self.repo / "b.txt").write_text("b")
        self.g.commit_all("b")
        self.assertFalse(self.g.create_tag("tbs-cycle-01", "second"))
        self.assertEqual(git(self.repo, "rev-parse", "tbs-cycle-01^{commit}"), first)
        self.assertEqual(git(self.remote, "rev-parse", "tbs-cycle-01^{commit}"), first)

    def test_candidate_branch_preserves_work_and_cleans_tree(self):
        (self.repo / "risky.txt").write_text("experimental")
        sha = self.g.commit_to_candidate(self.g.unique_branch("candidate/c01-s0001"), "candidate")
        self.assertEqual(self.g.branch(), "dev/x")
        self.assertFalse(self.g.is_dirty())
        self.assertFalse((self.repo / "risky.txt").exists())
        self.assertEqual(git(self.repo, "show", f"{sha}:risky.txt"), "experimental")
        self.assertEqual(self.g.unique_branch("candidate/c01-s0001"), "candidate/c01-s0001-2")

    def test_push_failure_is_reported_not_assumed(self):
        git(self.repo, "remote", "set-url", "origin", str(self.repo.parent / "missing.git"))
        (self.repo / "c.txt").write_text("c")
        self.g.commit_all("c")
        res = self.g.push("dev/x", retries=1)
        self.assertFalse(res.ok)
        self.assertTrue(res.error)


if __name__ == "__main__":
    unittest.main()
