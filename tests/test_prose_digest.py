import contextlib
import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from research.benchmarks import paired_handoff as ph
from research.benchmarks import prose_digest as pd
from tests.test_paired_handoff import _v2_task

# sha256 of the concatenated renderings of every task, taken before the prose_digest arm
# existed (EXP-0008). Adding an arm must not change what the other arms send.
RENDER_SHA = {
    "v1": {"prose": "3a52c9ea3401810268b4727d140b498900a272699a5812274ab4688b43212858",
           "tbs_md": "069df5128029ca5c8745e51fb9fbbbb7f48a39d2154d66fbf6fb2dd8f827f927",
           "tbs_json": "bd2061492c471795899e911e1e066d77398b2604d63321859d7856d083f1fecb"},
    "v2": {"prose": "a4d84916f9b7ed4edd14057d55a0e474fb20e12efb57955f92f3af5c10f27769",
           "tbs_md": "75ec63e169a81ce46a0904c40681866f5303c40595a6615c828415a78a250d1e",
           "tbs_json": "5b3c4971461f25b876dac68d55f125a0044fb0ac55e3ec88aa755c817199f76b"},
}


def _flat(task):
    """A digest that is just the packet's content joined into one paragraph."""
    return " ".join(pd.packet_content(task).split("\n"))


class ArmTests(unittest.TestCase):
    def test_existing_arms_render_byte_identically(self):
        for ver, path in (("v1", ph.TASKS), ("v2", ph.TASKS_V2)):
            tasks = ph.load_tasks(path)
            for arm, want in RENDER_SHA[ver].items():
                got = hashlib.sha256("".join(ph.render_arm(t, arm) for t in tasks).encode()).hexdigest()
                self.assertEqual(got, want, f"{ver} {arm}")

    def test_digest_arm_needs_attached_text(self):
        t = _v2_task()
        with self.assertRaises(ValueError):
            ph.render_arm(t, "prose_digest")
        with self.assertRaises(ValueError):
            ph.attach_digests([t], {})
        [u] = ph.attach_digests([t], {t["id"]: "  Some digest.\n\n"})
        self.assertEqual(ph.render_arm(u, "prose_digest"), "Some digest.\n")
        self.assertNotIn("prose_digest", t)  # the original task is not modified
        self.assertNotIn("prose_digest", ph.ARMS)  # default parity checks stay as they were

    def test_digest_prompt_differs_only_in_handoff(self):
        t = _v2_task()
        [u] = ph.attach_digests([t], {t["id"]: t["prose"]})
        strip = lambda p: p.split("=== HANDOFF END ===")[1]
        self.assertEqual(strip(ph.build_prompt(u, "prose_digest")), strip(ph.build_prompt(u, "tbs_md")))

    def test_oracle_run_and_cli_with_digest_arm(self):
        t = _v2_task()
        tasks = ph.attach_digests([t], {t["id"]: t["prose"]})
        s = ph.summarize(ph.run(tasks, ["tbs_md", "prose_digest"], ph.oracle_receiver), baseline="tbs_md")
        self.assertEqual(s["arms"]["prose_digest"]["accuracy"], 1.0)
        self.assertIn("prose_digest_vs_tbs_md_clarification", s["paired"])
        with tempfile.TemporaryDirectory() as d:
            tf, df, out = Path(d) / "tasks.json", Path(d) / "dig.json", Path(d) / "out.json"
            tf.write_text(json.dumps({"schema": "tbs.paired-handoff-tasks/0.2", "tasks": [t]}))
            df.write_text(json.dumps({t["id"]: t["prose"]}))
            argv = ["--tasks", str(tf), "--arms", "prose,prose_digest", "--digests", str(df)]
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(ph.main(argv + ["--check"]), 0)
                self.assertEqual(ph.main(argv + ["--out", str(out)]), 0)
                meta = json.loads(out.read_text())["meta"]
                self.assertEqual(meta["digests_sha256"], hashlib.sha256(df.read_bytes()).hexdigest())
                df.write_text(json.dumps({t["id"]: "nothing useful"}))
                self.assertEqual(ph.main(argv + ["--check"]), 2)  # parity gaps


class ValidatorTests(unittest.TestCase):
    def setUp(self):
        self.tasks = ph.load_tasks(ph.TASKS_V2)
        self.t = self.tasks[0]  # T01-upgrade-proration

    def test_fact_tokens(self):
        got = pd.fact_tokens("Pay $0.50, (BILL-412's) proration_v2 and a 30-day period; not this.")
        self.assertEqual(got, {"$0.50", "bill-412", "proration_v2", "30-day"})

    def test_flattened_packet_content_passes(self):
        r = pd.check_all(self.tasks, {t["id"]: _flat(t) for t in self.tasks})
        self.assertTrue(r["ok"], r["issues"][:5])

    def test_validator_flags_each_rule(self):
        good = _flat(self.t)
        cases = {
            "heading": "# Handoff\n" + good,
            "bullet": good + "\n- one more thing",
            "key: value line": "Scope: " + good,
            "concept id": good + " See billing-period.",
            "missing fact token '$0.50'": good.replace("$0.50", "fifty cents"),
            "fact token not in packet '45'": good + " It takes 45 minutes.",
            "parity gap": good.replace("round half up to the nearest cent", "round to cents"),
            "outside": good + " filler" * 200,
        }
        for frag, digest in cases.items():
            issues = " | ".join(pd.check_digest(self.t, digest)["issues"])
            self.assertIn(frag, issues, frag)
        lo, _ = pd.bounds(self.t)
        short = " ".join(good.split()[: lo - 1])
        self.assertTrue(any("outside" in i for i in pd.check_digest(self.t, short)["issues"]))

    def test_bounds(self):
        lo, hi = pd.bounds(self.t)
        self.assertEqual(hi, int(1.2 * pd.words(ph.render_arm(self.t, "tbs_md"))))
        self.assertLess(lo, pd.words(_flat(self.t)))


# Frozen 2026-11-03T09:15:11Z, before any receiver call (EXP-0008). Never edit the file.
DIGESTS_V2_SHA = "06a933b95864e1fb0b1ee5b64b61f094632a3d2bd069ab9a9f92c2bbf68f3cba"


class CommittedDigestTests(unittest.TestCase):
    def test_digest_file_is_frozen(self):
        self.assertEqual(hashlib.sha256(ph.DIGESTS_V2.read_bytes()).hexdigest(), DIGESTS_V2_SHA)

    def test_committed_digests_pass_every_check(self):
        tasks = ph.load_tasks(ph.TASKS_V2)
        r = pd.check_all(tasks, ph.load_digests(ph.DIGESTS_V2))
        self.assertTrue(r["ok"], r["issues"])
        self.assertEqual(r["tasks"], len(tasks))
        with_digest = ph.attach_digests(tasks, ph.load_digests(ph.DIGESTS_V2))
        for t in with_digest:
            self.assertEqual(ph.parity_check(t, ph.ARMS + ph.OPTIONAL_ARMS),
                             {a: [] for a in ph.ARMS + ph.OPTIONAL_ARMS}, t["id"])


if __name__ == "__main__":
    unittest.main()
