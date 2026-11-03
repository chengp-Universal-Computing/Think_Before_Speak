"""EXP-0024 driver part 2 (``research/experiments/exp_0024_runs.py``), with fake model calls only."""

from __future__ import annotations

import contextlib
import io
import json
import unittest
from pathlib import Path

from research.benchmarks import cross_context as cc
from research.benchmarks.paired_handoff import Reply
from research.experiments import call_costs
from research.experiments import exp_0024 as part1
from research.experiments import exp_0024_runs as runs
from tbs import packet02
from tests.test_cross_context import fixture

DEV = Path(__file__).resolve().parent.parent / "research" / "benchmarks" / "cross_context_v1" / "dev.json"


class Arms(unittest.TestCase):
    def test_arm3_primaries_follow_the_message(self):
        t = fixture()
        want = [r["concept"] for r in sorted((r for r in t["referents"] if r["defined"]),
                                             key=lambda r: t["message"].find(r["mention"]))]
        self.assertEqual(runs.arm3_primaries(t), want)
        doc = runs.packet_for(t, "3")
        self.assertEqual(doc["primary"], want)
        self.assertEqual(doc["mentions"], [])
        self.assertEqual(doc["intent"], t["message"])

    def test_packet_arms_render_the_packet(self):
        t = fixture()
        for arm in ("3", "3L"):
            text = runs.material(t, arm)
            self.assertEqual(text, packet02.render_markdown(runs.packet_for(t, arm)))
            prompt = part1.build_prompt(t, arm, "G0", text)
            self.assertIn("=== MATERIAL START ===\n# TBS Packet", prompt)
        linked = runs.packet_for(t, "3L")
        self.assertEqual(linked["status"], packet02.NEEDS_CLARIFICATION)   # the gap, at least
        self.assertTrue(linked["mentions"])

    def test_arm4_needs_an_accepted_digest(self):
        t = fixture()
        with self.assertRaises(LookupError):
            runs.material(t, "4")
        with self.assertRaises(LookupError):
            runs.material(t, "4", {t["id"]: {"accepted": False, "text": "x"}})
        self.assertEqual(runs.material(t, "4", {t["id"]: {"accepted": True, "text": "prose"}}), "prose")


def fake(texts: list[str], cost: float = 0.01, errors: list[str] | None = None):
    calls = []

    def call(prompt: str) -> Reply:
        i = len(calls)
        calls.append(prompt)
        err = (errors or [])[i] if errors and i < len(errors) else ""
        return Reply(texts[min(i, len(texts) - 1)], seconds=0.1, input_tokens=100, output_tokens=10,
                     cost_usd=cost, error=err)
    return call, calls


class Digests(unittest.TestCase):
    def test_one_retry_then_accept_or_report(self):
        t = fixture()
        budget, notes, ids = runs.digest_budget(t)
        good = " ".join(["word"] * budget)
        call, calls = fake(["- a bullet line\n" + good, good])
        spend = runs.Spend(cap=1.0)
        out = runs.write_digests([t], call, spend)[t["id"]]
        self.assertTrue(out["accepted"])
        self.assertEqual(out["text"], good)
        self.assertEqual(len(out["attempts"]), 2)
        self.assertIn("has a bullet or numbered line", out["attempts"][0]["issues"])
        self.assertEqual(calls[0], part1.digest_prompt(notes, budget))
        self.assertAlmostEqual(spend.total, 0.02)
        call, calls = fake(["short"])
        out = runs.write_digests([t], call)[t["id"]]
        self.assertFalse(out["accepted"])
        self.assertEqual(len(calls), 2)


class DigestRepair(unittest.TestCase):
    """Repair (c): a hyphenated id that is an ordinary compound counts only in backticks."""

    def test_rule(self):
        words = " ".join(["word"] * 100)
        ids = ["start-time", "rule_v2", "q3-budget", "voucher"]
        self.assertEqual(runs.digest_issues(words + " the start-time change", 104, ids), [])
        self.assertEqual(part1.digest_issues(words + " the start-time change", 104, ids),
                         ["names concept ids ['start-time']"])               # part 1, unchanged
        self.assertEqual(runs.digest_issues(words + " the `start-time` change", 104, ids),
                         ["names concept ids ['start-time']"])
        self.assertEqual(runs.digest_issues(words + " see rule_v2 and q3-budget", 104, ids),
                         ["names concept ids ['rule_v2', 'q3-budget']"])
        self.assertEqual(runs.digest_issues("- a bullet\n" + words, 103, ids), ["has a bullet or numbered line"])


class Jobs(unittest.TestCase):
    def test_jobs_and_missing_material(self):
        t = fixture()
        jobs = runs.receiver_jobs([t], repeats=2)
        self.assertEqual(len(jobs), 5 * 2 * 2)
        self.assertEqual(len({j["key"] for j in jobs}), len(jobs))
        arm4 = [j for j in jobs if j["arm"] == "4"]
        self.assertTrue(all("missing" in j and "prompt" not in j for j in arm4))
        g1 = [j for j in jobs if j["level"] == "G1"]
        self.assertTrue(all(j["system"] == part1.SYSTEM["G1"] for j in g1))
        self.assertTrue(all(j["model"] == "haiku" for j in jobs))

    def test_cost_cap_and_retry(self):
        t = fixture()
        jobs = [j for j in runs.receiver_jobs([t], arms=("1", "2"), repeats=2)]
        spend = runs.Spend(cap=0.05)
        made = []

        def make_call(job):
            call, calls = fake([t["reference_artifact"]], cost=0.01)
            made.append(calls)
            return call

        rows = runs.run_jobs(jobs, make_call, spend, max_parallel=1, log=lambda s: None)
        self.assertEqual(len(rows), len(jobs))
        ran = [r for r in rows if r["error"] != "cost_cap"]
        self.assertEqual(len(ran), 5)
        self.assertTrue(all(r["error"] == "cost_cap" and r["text"] == "" for r in rows[5:]))
        self.assertAlmostEqual(spend.total, 0.05)
        retry_spend = runs.Spend(cap=1.0)
        rows = runs.run_jobs(jobs[:1], lambda job: fake(["", "ok"], errors=["timeout", ""])[0], retry_spend,
                             log=lambda s: None)
        self.assertEqual(rows[0]["attempts"], ["timeout", ""])
        self.assertEqual(rows[0]["text"], "ok")
        missing = runs.run_jobs([{"key": "k", "task": "T", "missing": "no digest", "system": ""}],
                                lambda job: None, retry_spend, log=lambda s: None)
        self.assertEqual(missing[0]["error"], "missing_material")


class Scoring(unittest.TestCase):
    def test_rows_for_the_analysis(self):
        t = fixture()
        row = runs.score(t, {"task": t["id"], "arm": "2", "level": "G0", "repeat": 0, "error": "",
                             "text": t["reference_artifact"], "prompt_chars": 400})
        self.assertTrue(all(c["passed"] for c in row["checks"]))
        self.assertEqual({o["outcome"] for o in row["referents"].values()}, {"correct", "flagged"})
        self.assertEqual(row["est_tokens_read"], 100)
        empty = runs.score(t, {"task": t["id"], "text": ""})
        self.assertEqual({o["outcome"] for o in empty["referents"].values()}, {"omitted"})


class Phases(unittest.TestCase):
    """``run_phase`` end to end with fake calls: files, digests reused, the cap shared by phases."""

    def test_phases_with_fakes(self):
        import tempfile
        from types import SimpleNamespace
        t = fixture()
        budget = runs.digest_budget(t)[0]
        prose = " ".join(["word"] * budget)

        def make_call(job):
            text = prose if job.get("system") == part1.DIGEST_SYSTEM else t["reference_artifact"]
            return fake([text], cost=0.01)[0]

        class Elicitor:
            def __init__(self, model):
                self.model = model

            def ask(self, text):
                reply = SimpleNamespace(cost_usd=0.02, input_tokens=5, output_tokens=5, model=self.model or "")
                return SimpleNamespace(issues=[{"kind": "dangling_reference", "span": "the grace window"}],
                                       replies=[reply], error="")

        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            dev = runs.run_phase("dev", [t], out, make_call, log=lambda s: None)
            self.assertEqual(len(dev["rows"]), 5 * 2 * 1)
            self.assertTrue(all(not r["error"] for r in dev["rows"]))
            self.assertAlmostEqual(dev["usd"], 0.01 + 10 * 0.01)            # one digest, ten receivers
            digests = json.loads((out / "digests_dev.json").read_text())
            self.assertTrue(digests["tasks"][t["id"]]["accepted"])
            self.assertEqual([(r["task"], r["attempt"]) for r in digests["rows"]], [(t["id"], 0)])
            for name in ("dev.json", "digests_dev.json"):      # the call-cost audit's form
                data = json.loads((out / name).read_text())
                rows = call_costs.rows_of(data, "rows[]")
                self.assertTrue(rows and all(call_costs.cost_of(r) is not None for r in rows), name)
                self.assertEqual({id(d) for d in call_costs.costed_dicts(data)}, {id(r) for r in rows}, name)
            with self.assertRaises(FileExistsError):                        # results are never replaced
                runs.run_phase("dev", [t], out, make_call, log=lambda s: None)
            again = runs.run_phase("dev", [t], out, make_call, log=lambda s: None, force=True)
            self.assertAlmostEqual(again["usd"], 10 * 0.01)                 # the digest is reused
            gold = runs.run_phase("gold", [t], out, make_call, log=lambda s: None)
            self.assertEqual([(r["arm"], r["level"], r["label"]) for r in gold["rows"]],
                             [("2", "G0", "opus"), ("2", "G0", "sonnet")])
            self.assertEqual([r["model"] for r in gold["rows"]], [None, "sonnet"])
            eli = runs.run_phase("elicit", [t], out, make_elicitor=Elicitor, log=lambda s: None,
                                 name="elicit_dev")
            self.assertEqual([(r["label"], r["model"]) for r in eli["rows"]], [("haiku", "haiku"), ("opus", None)])
            self.assertTrue((out / "elicit_dev.json").exists())
            self.assertFalse((out / "elicit.json").exists())
            spend = json.loads((out / "spend.json").read_text())
            self.assertAlmostEqual(spend["total_usd"], 0.11 + 0.10 + 0.02 + 0.04)
            self.assertEqual([p["phase"] for p in spend["phases"]], ["dev", "dev", "gold", "elicit"])
            self.assertFalse((out / "heldout.json").exists())
            (out / "spend.json").write_text(json.dumps({"cap_usd": 15.0, "phases": [], "total_usd": 15.0}))
            stopped = runs.run_phase("gold", [t], out, make_call, log=lambda s: None, force=True)
            self.assertEqual(stopped["rows"], [])
            self.assertEqual([r["error"] for r in stopped["skipped"]], ["cost_cap", "cost_cap"])
            self.assertEqual(stopped["usd"], 0)


class Gold(unittest.TestCase):
    def test_matching_rules(self):
        t = fixture()
        refs = {r["id"]: r for r in t["referents"]}
        r1, g1 = refs["r1"], refs["g1"]
        evidence = t["context"][0]["text"][:20]
        labels = [{"mention": r1["mention"][4:], "defined": True, "evidence": evidence},   # overlaps r1
                  {"mention": g1["mention"], "defined": True, "evidence": evidence},       # disagrees on g1
                  {"mention": "not in the message", "defined": False, "evidence": None}]
        matched, info = runs.gold(t, labels)
        self.assertEqual([m["id"] for m in matched], ["r1"])
        self.assertEqual(matched[0]["concept"], r1["concept"])
        why = {x["id"]: x["why"] for x in info["left_out"]}
        self.assertEqual(why["g1"], "label disagrees")
        self.assertEqual(why["r2"], "no overlapping label")
        self.assertEqual(info["label_issues"], [f"{t['id']} label 2: mention is not in the message"])
        bad = runs.label_issues(t, [{"mention": r1["mention"], "defined": True, "evidence": "nowhere"}])
        self.assertEqual(bad, [f"{t['id']} label 0: evidence is not in a context document"])
        ok, _ = runs.gold(t, [{"mention": g1["mention"], "defined": False, "evidence": None}])
        self.assertEqual([m["id"] for m in ok], ["g1"])


class Validity(unittest.TestCase):
    def test_dev_tasks(self):
        """Section 9 on the frozen dev tasks (dev data; never pooled with held-out results)."""
        tasks = cc.load_tasks(DEV)
        for t in tasks:
            v = runs.validity(t)
            self.assertEqual(v["checker_issues"], [], t["id"])
            self.assertTrue(v["oracle_ok"] and v["oracle_checks_ok"] and v["null_ok"], t["id"])
            self.assertEqual((v["arm1_values"], v["arm2_missing"], v["arm2_inputs_missing"]), ([], [], []))
            self.assertEqual(v["arm3_not_carried"], v["derived"], t["id"])
            self.assertEqual(v["arm3_inputs_missing"], [], t["id"])
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(runs.main(["validity", "--tasks", str(DEV)]), 0)
        self.assertEqual(len(json.loads(out.getvalue())), len(tasks))


if __name__ == "__main__":
    unittest.main()
