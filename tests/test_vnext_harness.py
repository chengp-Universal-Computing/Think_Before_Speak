"""Tests for research/benchmarks/vnext_harness.py (vNext benchmark infrastructure, PROPOSED).

Deterministic, no model calls; files only inside temporary directories; no network or git."""

import contextlib
import copy
import io
import json
import os
import tempfile
import unittest
from pathlib import Path

from research.benchmarks import selected_fact_set as S
from research.benchmarks import vnext_harness as H
from tests.test_selected_fact_set import CONTEXT, example, with_fact

TASKS = [f"t{n:02d}" for n in range(1, 13)]
ARMS = ["A", "B", "C", "D"]


def write_tree(root, files):
    for rel, text in files.items():
        p = Path(root) / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")


class AssembleTests(unittest.TestCase):
    def test_the_four_arms_of_one_task(self):
        rec = H.assemble("t01", CONTEXT, example())
        self.assertEqual(rec["schema"], H.ARMS_SCHEMA)
        self.assertEqual(rec["identity"]["outcome"], "PASS")
        self.assertEqual(rec["sfs"], S.sfs_digest(example()))
        self.assertEqual(rec["context"], H.context_digest(CONTEXT))
        a, b, c, d = (rec["arms"][k] for k in ARMS)
        for doc, text in CONTEXT.items():
            self.assertIn("Document " + doc + ":\n" + text, a["text"])
        self.assertTrue(a["text"].startswith(example()["intent"] + "\n\n"))
        self.assertFalse(b["produced"])
        self.assertNotIn("text", b)
        self.assertEqual(c["text"], S.render_prose(example()))
        self.assertEqual(d["text"], S.render_packet(example())[1])
        for arm in (a, c, d):
            self.assertEqual(arm["sha256"], H.measure(arm["text"])["sha256"])
            self.assertEqual(arm["chars"], len(arm["text"]))
            self.assertEqual(arm["model_tokens"], "UNKNOWN")
        self.assertEqual(rec["facts_by_role"]["missing"], 1)

    def test_a_supplied_summary_is_recorded_and_hashed(self):
        rec = H.assemble("t01", CONTEXT, example(), summary="Ship on 2026-11-10; keep the API.")
        b = rec["arms"]["B"]
        self.assertTrue(b["produced"])
        self.assertEqual(b["words"], 6)
        self.assertEqual(b["sha256"], H.measure("Ship on 2026-11-10; keep the API.")["sha256"])

    def test_assembly_is_deterministic_and_ignores_the_sender_order(self):
        other = example()
        other["facts"].reverse()
        context = dict(reversed(list(CONTEXT.items())))
        self.assertEqual(H.assemble("t01", CONTEXT, example()), H.assemble("t01", context, other))

    def test_assembly_refuses_a_span_the_context_lacks(self):
        sfs = with_fact(example(), "api", source=[{"document": "thread.md",
                                                   "span": "Never change the API."}])
        with self.assertRaisesRegex(ValueError, "not found verbatim"):
            H.assemble("t01", CONTEXT, sfs)
        with self.assertRaisesRegex(ValueError, "not in the context"):
            H.assemble("t01", {"thread.md": CONTEXT["thread.md"]}, example())

    def test_assembly_refuses_an_invalid_set_or_another_task(self):
        with self.assertRaisesRegex(ValueError, "fails its checks"):
            H.assemble("t01", CONTEXT, with_fact(example(), "api", status="draft"))
        with self.assertRaisesRegex(ValueError, "not 't02'"):
            H.assemble("t02", CONTEXT, example())

    def test_assembly_refuses_arms_that_differ(self):
        original = S.render_prose
        try:
            S.render_prose = lambda sfs: original(sfs).replace("Current: Do not change the public API.\n", "")
            with self.assertRaisesRegex(ValueError, "arms C and D differ"):
                H.assemble("t01", CONTEXT, example())
        finally:
            S.render_prose = original

    def test_the_context_digest_covers_names_and_texts(self):
        base = H.context_digest(CONTEXT)
        self.assertEqual(base, H.context_digest(dict(reversed(list(CONTEXT.items())))))
        self.assertNotEqual(base, H.context_digest({**CONTEXT, "answers.md": "Q: Who? A: Kim."}))
        renamed = {("notes.md" if k == "answers.md" else k): v for k, v in CONTEXT.items()}
        self.assertNotEqual(base, H.context_digest(renamed))


class AssignmentTests(unittest.TestCase):
    def test_pinned_record(self):
        # Pinned when written (runner session 5): the algorithm must give the same assignment
        # on every Python version, so a registered seed reproduces a registered assignment.
        rec = H.assignment(TASKS, ARMS, "c05-vnext-test")
        self.assertEqual(rec["hash"], PINNED_ASSIGNMENT_HASH)
        self.assertEqual(rec["assignment"][0], PINNED_FIRST_ROW)

    def test_deterministic_and_free_of_input_order(self):
        a = H.assignment(TASKS, ARMS, "s1")
        b = H.assignment(list(reversed(TASKS)), list(reversed(ARMS)), "s1")
        self.assertEqual(a, b)
        self.assertEqual(H.verify_assignment(a), [])

    def test_the_seed_changes_the_assignment(self):
        a = H.assignment(TASKS, ARMS, "s1")
        b = H.assignment(TASKS, ARMS, "s2")
        self.assertNotEqual(a["assignment"], b["assignment"])
        self.assertNotEqual(a["hash"], b["hash"])

    def test_balanced_when_tasks_are_a_multiple_of_arms(self):
        for seed in ("s1", "s2", "s3"):
            rec = H.assignment(TASKS, ARMS, seed)
            self.assertEqual(rec["balance"], {arm: [3, 3, 3, 3] for arm in ARMS})
            for row in rec["assignment"]:
                self.assertEqual(sorted(row["order"]), ARMS)
            firsts = [row["order"][0] for row in rec["assignment"]]
            self.assertEqual({arm: firsts.count(arm) for arm in ARMS}, {arm: 3 for arm in ARMS})

    def test_carryover_is_balanced_as_well(self):
        # Review F14: a cyclic Latin square always puts the same arm after a given arm.
        for arms, tasks in ((ARMS, TASKS), (["A", "B", "C"], TASKS[:6]), (["A", "B"], TASKS[:4]),
                            (["A", "B", "C", "D", "E", "F"], [f"t{n:02d}" for n in range(1, 7)])):
            with self.subTest(arms=len(arms)):
                rec = H.assignment(tasks, arms, "s1")
                pairs = H.carryover(rec["assignment"])
                self.assertEqual(len(pairs), len(arms) * (len(arms) - 1))
                self.assertEqual(len(set(pairs.values())), 1, pairs)
                self.assertEqual(len(set(v for b in rec["balance"].values() for v in b)), 1)

    def test_the_design_rows(self):
        for k in range(1, 10):
            rows = H.williams_rows(k)
            self.assertEqual(len(rows), k if k % 2 == 0 else 2 * k)
            for row in rows:
                self.assertEqual(sorted(row), list(range(k)))
            slots = {(row[j], j) for row in rows for j in range(k)}
            self.assertEqual(len(slots), k * k)
            pairs = {}
            for row in rows:
                for a, b in zip(row, row[1:]):
                    pairs[(a, b)] = pairs.get((a, b), 0) + 1
            self.assertEqual(len(pairs), k * (k - 1))
            self.assertLessEqual(len(set(pairs.values())), 1)
        with self.assertRaises(ValueError):
            H.williams_rows(0)

    def test_unbalanced_counts_are_reported_not_hidden(self):
        rec = H.assignment(TASKS[:10], ARMS, "s1")
        self.assertEqual(sorted(sum(v) for v in rec["balance"].values()), [10, 10, 10, 10])
        self.assertEqual(sorted(rec["balance"][ARMS[0]] + rec["balance"][ARMS[1]]
                                + rec["balance"][ARMS[2]] + rec["balance"][ARMS[3]]),
                         sorted([3, 3, 2, 2] * 4))

    def test_verify_detects_every_tampering(self):
        rec = H.assignment(TASKS, ARMS, "s1")
        for change in ("seed", "swap", "hash", "extra", "algorithm", "drop-task"):
            with self.subTest(change=change):
                bad = copy.deepcopy(rec)
                if change == "seed":
                    bad["seed"] = "s2"
                elif change == "swap":
                    bad["assignment"][0], bad["assignment"][1] = bad["assignment"][1], bad["assignment"][0]
                elif change == "hash":
                    bad["hash"] = "sha256:" + "0" * 64
                elif change == "extra":
                    bad["note"] = "x"
                elif change == "algorithm":
                    bad["algorithm"] = "random.shuffle"
                else:
                    bad["task_ids"] = bad["task_ids"][1:]
                self.assertNotEqual(H.verify_assignment(bad), [])
        self.assertNotEqual(H.verify_assignment({"seed": "s1"}), [])

    def test_verify_compares_the_stored_lists_and_the_registered_hash(self):
        # Review F13.
        rec = H.assignment(TASKS, ARMS, "s1")
        for field in ("arms", "task_ids"):
            with self.subTest(field=field):
                bad = copy.deepcopy(rec)
                bad[field] = list(reversed(bad[field]))
                self.assertIn(f"{field} differs from the recomputed record", H.verify_assignment(bad))
        other = H.assignment(TASKS, ARMS, "s2")
        self.assertEqual(H.verify_assignment(other), [])
        self.assertEqual(H.verify_assignment(other, rec["hash"]), ["the hash is not the registered one"])
        self.assertEqual(H.verify_assignment(rec, rec["hash"]), [])

    def test_bad_seeds_and_items_are_refused(self):
        for seed in ("", "a b", "x" * 65, "s" + chr(0x1F), 7):
            with self.subTest(seed=seed):
                with self.assertRaises(ValueError):
                    H.assignment(TASKS, ARMS, seed)
        with self.assertRaises(ValueError):
            H.assignment(["t01", "t01"], ARMS, "s1")
        with self.assertRaises(ValueError):
            H.assignment(["Task 1"], ARMS, "s1")
        with self.assertRaises(ValueError):
            H.assignment([], ARMS, "s1")

    def test_the_rank_separates_its_parts(self):
        self.assertNotEqual(H.rank("s1", "tasks", "t1"), H.rank("s1t", "asks", "t1"))


class ManifestTests(unittest.TestCase):
    FILES = {"tasks/t01.json": "{\"id\": \"t01\"}\n", "tasks/t02.json": "{\"id\": \"t02\"}\n",
             "README.md": "Held-out tasks.\n"}

    def test_manifest_lists_every_file_and_verifies(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_tree(tmp, self.FILES)
            man = H.dataset_manifest(tmp)
            self.assertEqual([f["path"] for f in man["files"]], sorted(self.FILES))
            self.assertEqual(man["files"][0]["bytes"], len(self.FILES["README.md"].encode()))
            self.assertRegex(man["hash"], r"^sha256:[0-9a-f]{64}$")
            self.assertEqual(H.verify_manifest(tmp, man), [])

    def test_the_hash_does_not_depend_on_where_the_tree_is(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            write_tree(a, self.FILES)
            write_tree(Path(b) / "elsewhere", dict(reversed(list(self.FILES.items()))))
            self.assertEqual(H.dataset_manifest(a), H.dataset_manifest(Path(b) / "elsewhere"))

    def test_changes_are_found(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_tree(tmp, self.FILES)
            man = H.dataset_manifest(tmp)
            (Path(tmp) / "tasks/t01.json").write_text("{\"id\": \"t01\", \"x\": 1}\n", encoding="utf-8")
            (Path(tmp) / "tasks/t02.json").unlink()
            (Path(tmp) / "tasks/t03.json").write_text("{}\n", encoding="utf-8")
            probs = H.verify_manifest(tmp, man)
            self.assertIn("changed: tasks/t01.json", probs)
            self.assertIn("missing: tasks/t02.json", probs)
            self.assertIn("added: tasks/t03.json", probs)

    def test_a_same_size_edit_is_found(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_tree(tmp, self.FILES)
            man = H.dataset_manifest(tmp)
            (Path(tmp) / "README.md").write_text("Held-out tasks!\n", encoding="utf-8")
            self.assertEqual(H.verify_manifest(tmp, man), ["changed: README.md"])

    def test_a_tampered_manifest_is_found(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_tree(tmp, self.FILES)
            man = H.dataset_manifest(tmp)
            man["files"][0]["sha256"] = "0" * 64
            probs = H.verify_manifest(tmp, man)
            self.assertIn("the manifest's hash is not the digest of its file list", probs)
            self.assertIn("changed: README.md", probs)

    def test_a_forged_but_self_consistent_list_is_found(self):
        # Review F16: wrong entries before the right ones, junk entries, the hash recomputed.
        from tbs.canonical import digest
        with tempfile.TemporaryDirectory() as tmp:
            write_tree(tmp, self.FILES)
            man = H.dataset_manifest(tmp)
            wrong = dict(man["files"][1], sha256="0" * 64)
            files = [wrong] + man["files"] + ["junk", 7]
            forged = {"schema": man["schema"], "files": files, "hash": digest(files)}
            probs = H.verify_manifest(tmp, forged)
            self.assertIn("a path is listed twice", probs)
            self.assertTrue(any("not exactly {path, bytes, sha256}" in p for p in probs), probs)
            self.assertEqual(H.verify_manifest(tmp, man, man["hash"]), [])
            self.assertIn("the manifest's hash is not the registered one",
                          H.verify_manifest(tmp, forged, man["hash"]))
            shuffled = {**man, "files": list(reversed(man["files"]))}
            shuffled["hash"] = digest(shuffled["files"])
            self.assertIn("the file list is not sorted by path", H.verify_manifest(tmp, shuffled))
            self.assertIn("manifest fields must be schema, files and hash",
                          H.verify_manifest(tmp, {**man, "note": "x"}))

    def test_wrongly_typed_manifests_are_refused_without_raising(self):
        # Second check G6: a boolean byte count, and a manifest that is a list.
        from tbs.canonical import digest
        with tempfile.TemporaryDirectory() as tmp:
            write_tree(tmp, {"a.txt": "x"})
            man = H.dataset_manifest(tmp)
            files = [dict(man["files"][0], bytes=True)]
            bad = {"schema": man["schema"], "files": files, "hash": digest(files)}
            self.assertTrue(any("not exactly {path, bytes, sha256}" in p
                                for p in H.verify_manifest(tmp, bad)))
            self.assertEqual(H.verify_manifest(tmp, [man]), ["a manifest is a JSON object"])

    def test_symbolic_links_are_refused(self):
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as outside:
            write_tree(tmp, self.FILES)
            write_tree(outside, {"secret.txt": "x\n"})
            os.symlink(Path(outside) / "secret.txt", Path(tmp) / "tasks/link.json")
            with self.assertRaisesRegex(ValueError, "symbolic link"):
                H.dataset_manifest(tmp)
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as outside:
            write_tree(tmp, self.FILES)
            os.symlink(outside, Path(tmp) / "more")
            with self.assertRaisesRegex(ValueError, "symbolic link"):
                H.dataset_manifest(tmp)

    @unittest.skipIf(hasattr(os, "geteuid") and os.geteuid() == 0, "root reads unreadable directories")
    def test_an_unreadable_directory_is_refused_not_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_tree(tmp, self.FILES)
            locked = Path(tmp) / "tasks"
            os.chmod(locked, 0)
            if os.access(locked, os.R_OK):
                os.chmod(locked, 0o755)
                self.skipTest("this file system does not enforce mode bits")
            try:
                with self.assertRaisesRegex(ValueError, "cannot read"):
                    H.dataset_manifest(tmp)
            finally:
                os.chmod(locked, 0o755)

    def test_load_context_reads_strict_utf8(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_tree(tmp, CONTEXT)
            self.assertEqual(H.load_context(tmp), CONTEXT)
            (Path(tmp) / "bad.md").write_bytes(b"\xff\xfe not utf-8")
            with self.assertRaises(UnicodeDecodeError):
                H.load_context(tmp)


class CliTests(unittest.TestCase):
    def run_main(self, argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = H.main(argv)
        return code, json.loads(out.getvalue())

    def test_check_arms_assign_and_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = Path(tmp) / "context"
            write_tree(ctx, CONTEXT)
            sfs_file = Path(tmp) / "sfs.json"
            sfs_file.write_text(json.dumps(example()), encoding="utf-8")
            code, out = self.run_main(["check", str(sfs_file), "--context", str(ctx)])
            self.assertEqual((code, out["outcome"], out["sfs"]), (0, "PASS", S.sfs_digest(example())))
            code, out = self.run_main(["arms", str(sfs_file), "--task", "t01", "--context", str(ctx)])
            self.assertEqual((code, out["identity"]["outcome"]), (0, "PASS"))
            code, out = self.run_main(["arms", str(sfs_file), "--task", "t99", "--context", str(ctx)])
            self.assertEqual((code, out["outcome"]), (1, "FAIL"))
            bad = with_fact(example(), "api", source=[{"document": "thread.md", "span": "nowhere"}])
            sfs_file.write_text(json.dumps(bad), encoding="utf-8")
            code, out = self.run_main(["check", str(sfs_file), "--context", str(ctx)])
            self.assertEqual((code, out["outcome"]), (1, "FAIL"))
            code, out = self.run_main(["arms", str(sfs_file), "--task", "t01", "--context", str(ctx)])
            self.assertEqual((code, out["outcome"]), (1, "FAIL"))
            code, out = self.run_main(["assign", "--seed", "c05-vnext-test", "--arms", *ARMS,
                                       "--tasks", *TASKS])
            self.assertEqual((code, out["hash"]), (0, PINNED_ASSIGNMENT_HASH))
            code, man = self.run_main(["manifest", str(ctx)])
            self.assertEqual(code, 0)
            man_file = Path(tmp) / "manifest.json"
            man_file.write_text(json.dumps(man), encoding="utf-8")
            code, out = self.run_main(["manifest", str(ctx), "--verify", str(man_file)])
            self.assertEqual((code, out["outcome"]), (0, "PASS"))
            code, out = self.run_main(["manifest", str(ctx), "--verify", str(man_file),
                                       "--expect", "sha256:" + "0" * 64])
            self.assertEqual((code, out["outcome"]), (1, "FAIL"))
            (ctx / "answers.md").write_text("changed\n", encoding="utf-8")
            code, out = self.run_main(["manifest", str(ctx), "--verify", str(man_file)])
            self.assertEqual((code, out["problems"]), (1, ["changed: answers.md"]))


# Values printed when this file was written (runner session 5, Cycle 05).
# The first pins (cyclic Latin rotation) were sha256:d2e62f26...a8dd and t06 C, D, B, A; the
# Williams design (review F14) replaced them.
PINNED_ASSIGNMENT_HASH = "sha256:d1546a9d4dbe9cd4c503c83e972ddc2dd53489c04a115142499004f82d2cb91d"
PINNED_FIRST_ROW = {"task_id": "t06", "order": ["C", "D", "A", "B"]}


if __name__ == "__main__":
    unittest.main()
