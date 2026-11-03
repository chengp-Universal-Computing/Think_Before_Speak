import unittest

from research.benchmarks import multi_artifact as ma
from research.benchmarks import work_order as wo

N = r"(?<![\d.]){}(?![\d.])"


def task(tid, prose, required, forbidden, ref):
    return {"id": tid, "prose": prose, "work_order": f"Write the {tid} config as YAML.",
            "reference_artifact": ref,
            "checks": [{"id": "k1", "kind": "required", "tags": ["direct"], "item": "x", "any_of": [N.format(required)],
                        "evidence": []},
                       {"id": "k2", "kind": "forbidden", "tags": ["superseded"], "item": "x",
                        "any_of": [N.format(forbidden)], "evidence": []}]}


A = task("A01-alpha", "Ana: alpha runs 14 workers.\nBen: not 11.\nAna: thanks, write it up with all values please.",
         14, 11, "workers: 14\n")
B = task("B02-beta", "Cy: beta keeps 14 shards and 9 replicas.\nDee: could you write the beta config?", 9, 7,
         "shards: 14\nreplicas: 9\n")


class MultiArtifactTest(unittest.TestCase):
    def test_cut_last_message(self):
        self.assertEqual(ma.cut_last_message(A["prose"]), "Ana: alpha runs 14 workers.\nBen: not 11.")
        self.assertEqual(ma.cut_last_message("no speakers here"), "no speakers here")

    def test_merge(self):
        m = ma.merge([A, B], "Eve: can you write both configs from these threads?", cut_last=frozenset({"A01"}))
        self.assertEqual([c["id"] for c in m["checks"]], ["A01.k1", "A01.k2", "B02.k1", "B02.k2"])
        self.assertEqual([c["artifact"] for c in m["checks"]], [1, 1, 2, 2])
        self.assertNotIn("write it up with all values", m["prose"])
        self.assertEqual(wo.last_message(m["prose"]), "Eve: can you write both configs from these threads?")
        self.assertIn("=== ARTIFACT 2 ===", m["work_order"])
        self.assertIn("(1) Write the A01-alpha config as YAML.", m["work_order"])
        with self.assertRaises(ValueError):
            ma.merge([A, B], "no speaker")

    def test_split_reply(self):
        ok = "=== ARTIFACT 1 ===\nworkers: 14\n=== ARTIFACT 2 ===\nreplicas: 9\n"
        self.assertEqual(ma.split_reply(ok, 2), ["\nworkers: 14\n", "\nreplicas: 9\n"])
        self.assertIsNone(ma.split_reply("=== ARTIFACT 2 ===\nx\n=== ARTIFACT 1 ===\ny", 2))
        self.assertIsNone(ma.split_reply("=== ARTIFACT 1 ===\nx", 2))
        self.assertIsNone(ma.split_reply("", 1))

    def test_segmented_scoring_blocks_cross_task_credit(self):
        m = ma.merge([A, B], "Eve: both configs please?")
        # artifact 1 omits the 14 workers; artifact 2 legitimately has 14 shards
        reply = "=== ARTIFACT 1 ===\nworkers: TODO\n=== ARTIFACT 2 ===\nshards: 14\nreplicas: 9\n"
        res, seg = ma.check_reply(m, reply)
        self.assertTrue(seg)
        by = {r["id"]: r["passed"] for r in res}
        self.assertFalse(by["A01.k1"])     # unsegmented, B's "14" would have credited A
        self.assertTrue(by["B02.k1"])
        res2, seg2 = ma.check_reply(m, reply.replace("=== ARTIFACT 2 ===\n", ""))
        self.assertFalse(seg2)
        self.assertTrue({r["id"]: r["passed"] for r in res2}["A01.k1"])   # whole-text fallback is flagged

    def test_collisions(self):
        cols = ma.collisions([A, B])
        self.assertIn({"check": "A01.k1", "kind": "required", "on": "B02", "where": ["thread", "reference"]}, cols)

    def test_real_sources(self):
        tasks = {ma.short(t["id"]): t for p in ma.SOURCES for t in wo.load_tasks(p)}
        self.assertEqual(sorted(tasks), ["W01", "W02", "W03", "W04"])
        self.assertEqual(ma.collisions([tasks["W03"], tasks["W04"]]), [])   # the clean pair
        m = ma.merge([tasks["W03"], tasks["W04"]], "Marcus: could you write up both policies from these threads?")
        self.assertEqual(sum(c["kind"] == "required" for c in m["checks"]), 22)
        self.assertEqual(len({c["id"] for c in m["checks"]}), len(m["checks"]))
        self.assertGreater(len(ma.collisions(list(tasks.values()))), 0)


if __name__ == "__main__":
    unittest.main()
