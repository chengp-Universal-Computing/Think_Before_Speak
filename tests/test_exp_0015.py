import copy
import json
import unittest

from research.benchmarks import blind_sender as bs
from research.benchmarks import work_order as wo
from research.benchmarks.paired_handoff import Reply
from research.experiments import exp_0015 as ex

N = r"(?<![\d.]){}(?![\d.])"
PROSE = ("Ana: we will run 11 workers at launch.\nBen: correction, make it 14 workers.\n"
         "Cy: staging uses 6 workers, unrelated.\nAna: the instance type is c7g.2xlarge.\n"
         "Ben: each worker handles 40 rps; capacity is workers times per-worker rps.\n"
         "Dee: can you write the launch config from this thread?")
# every count rule relaxed, so the fixture exercises only the v2 additions
SPEC = {**wo.V2_SPEC, "words": (1, 10 ** 6), "checks": (1, 100), "required_min": 0, "forbidden_min": 0,
        "changed_min": 0, "derived_min": 0, "distractor_min": 0}


def task(tid="W03-launch"):
    return {"id": tid, "prose": PROSE, "work_order": "Write the launch config as one YAML document.",
            "reference_artifact": "workers: 14\ninstance_type: c7g.2xlarge\ncapacity_rps: 560\n",
            "checks": [
                {"id": "k1", "kind": "required", "tags": ["changed"], "item": "worker count",
                 "any_of": [N.format(14)], "evidence": ["make it 14 workers"]},
                {"id": "k2", "kind": "forbidden", "tags": ["superseded"], "item": "worker count",
                 "any_of": [N.format(11)], "evidence": ["make it 14 workers"],
                 "trap_evidence": ["we will run 11 workers"]},
                {"id": "k3", "kind": "forbidden", "tags": ["distractor"], "item": "worker count",
                 "any_of": [N.format(6)], "evidence": ["make it 14 workers"],
                 "trap_evidence": ["staging uses 6 workers"]},
                {"id": "k4", "kind": "required", "tags": ["direct"], "item": "instance type",
                 "any_of": [r"c7g\.2xlarge"], "evidence": ["the instance type is c7g.2xlarge"]},
                {"id": "k5", "kind": "required", "tags": ["derived"], "item": "capacity",
                 "any_of": [N.format(560)], "evidence": ["make it 14 workers", "each worker handles 40 rps"],
                 "inputs": [[N.format(14)], [N.format(40)]]},
            ]}


PAD = " ".join(["context"] * 90)
NOTE = "Use 14 workers on c7g.2xlarge; each worker handles 40 rps. " + PAD
PACKET = {"intent": "Write the launch config", "concepts": [
    {"id": "workers", "name": "Worker count", "kind": "decision", "definition": "14 workers.",
     "counterexamples": ["11 workers: superseded"]},
    {"id": "instance", "name": "Instance type", "kind": "entity", "definition": "c7g.2xlarge"}]}


class TestSpecV2(unittest.TestCase):
    def test_fixture_passes(self):
        self.assertEqual(wo.validate_task(task(), SPEC), [])
        self.assertEqual(wo.last_message(PROSE), "Dee: can you write the launch config from this thread?")

    def test_inputs_rules(self):
        cases = {
            "derived check needs inputs": lambda t: t["checks"][4].pop("inputs"),
            "two or more": lambda t: t["checks"][4].update(inputs=[[N.format(14)]]),
            "matches nothing in the thread": lambda t: t["checks"][4].update(inputs=[[N.format(14)], [N.format(41)]]),
            "bad pattern": lambda t: t["checks"][4].update(inputs=[[N.format(14)], ["(40"]]),
            "only derived required checks take inputs": lambda t: t["checks"][3].update(
                inputs=[[N.format(14)], [N.format(40)]]),
        }
        for want, fn in cases.items():
            t = task()
            fn(t)
            with self.subTest(want):
                issues = wo.validate_task(t, SPEC)
                self.assertTrue(any(want in i for i in issues), issues)
        t = task()
        t["checks"][1]["inputs"] = [[N.format(14)], [N.format(40)]]
        self.assertTrue(any("only derived" in i for i in wo.validate_task(t, SPEC)))
        # without the v2 spec, a derived check may omit inputs (EXP-0013 tasks stay valid)
        t = task()
        t["checks"][4].pop("inputs")
        self.assertEqual(wo.validate_task(t), [])

    def test_last_message_rules(self):
        t = task()
        t["prose"] = PROSE.replace("from this thread?", "with 14 workers and the c7g.2xlarge type please?")
        t["checks"][0]["evidence"] = ["make it 14 workers"]
        issues = wo.validate_task(t, SPEC)
        self.assertTrue(any("last message states required values ['k1', 'k4']" in i for i in issues), issues)
        t = task()
        t["prose"] = PROSE + " " + " ".join(["please"] * 40)
        self.assertTrue(any("last message has 50 words" in i for i in wo.validate_task(t, SPEC)))
        self.assertEqual(wo.last_message("no speakers here\n\nlast line"), "last line")


class TestCarriedFidelity(unittest.TestCase):
    def test_derived_value_carried_by_inputs(self):
        f = bs.fidelity(task(), NOTE)
        self.assertEqual((f["required_stated"], f["carried"], f["derivable"], f["lost"]), (2, 3, ["k5"], []))
        f = bs.fidelity(task(), "Use 14 workers on c7g.2xlarge. " + PAD)
        self.assertEqual((f["carried"], f["lost"], f["carried_share"]), (2, ["k5"], 0.6667))
        f = bs.fidelity(task(), "capacity 560, c7g.2xlarge")   # the value itself counts, inputs or not
        self.assertEqual((f["required_stated"], f["carried"], f["missing"]), (2, 2, ["k1"]))
        f = bs.fidelity(task(), NOTE, drop=frozenset({"k5"}))
        self.assertEqual((f["required"], f["carried"]), (2, 2))

    def test_sender_prompt_is_blind_and_budgeted(self):
        for form in bs.FORMS:
            p = bs.sender_prompt(task(), form, 150)
            self.assertIn("at most 150 words", p)
            self.assertIn(PROSE, p)
            self.assertIn("Write the launch config as one YAML document.", p)
            for leak in ("any_of", "capacity_rps", "trap", "reference"):
                self.assertNotIn(leak, p)
        self.assertIn("Concept Packet", bs.sender_prompt(task(), "tbs", 150))
        self.assertNotIn("Concept Packet", bs.sender_prompt(task(), "nl", 150))
        with self.assertRaises(ValueError):
            bs.sender_prompt(task(), "json", 150)

    def test_parse_packet_reply(self):
        raw = json.dumps(PACKET)
        self.assertEqual(bs.parse_packet_reply(raw), PACKET)
        self.assertEqual(bs.parse_packet_reply("```json\n" + raw + "\n```"), PACKET)
        self.assertEqual(bs.parse_packet_reply("Here it is:\n" + raw + "\nThanks"), PACKET)
        for bad in ("no json", "{not json}", "[1, 2]", ""):
            self.assertIsNone(bs.parse_packet_reply(bad))
        self.assertEqual(bs.packet_issues(PACKET), [])
        self.assertEqual(bs.packet_issues({"intent": "x"}), ["packet needs intent and concepts"])
        self.assertTrue(bs.packet_issues({"intent": "x", "concepts": [{"id": "a", "name": "A", "kind": "widget",
                                                                       "definition": "d"}]}))


def sender_row(t, form, sender, rep, text, error=""):
    return {"key": f"{ex.short(t['id'])}.{form}.{sender}.r{rep}", "task": t["id"], "form": form, "sender": sender,
            "repeat": rep, "text": text, "error": error}


def fake_run():
    """Two tasks; notes carry every value, packets lose the derived one; receivers follow the handoff."""
    tasks = [task("W03-a"), task("W04-b")]
    senders = [sender_row(t, form, s, rep, NOTE if form == "nl" else json.dumps(PACKET))
               for t in tasks for form in bs.FORMS for s in ex.SENDER_MODELS for rep in range(ex.SENDER_REPEATS)]
    by_id = {t["id"]: t for t in tasks}
    handoffs = [ex.build_handoff(by_id[r["task"]], r) for r in senders]
    jobs = ex.receiver_jobs(tasks, handoffs)
    good = "workers: 14\ninstance_type: c7g.2xlarge\ncapacity_rps: 560\n"
    lossy = "workers: 14\ninstance_type: c7g.2xlarge\ncapacity_rps: TODO\n"
    rec = [{**{k: v for k, v in j.items() if k != "prompt"},
            "text": lossy if j["arm"] == "tbs" else good, "error": "", "input_tokens": 100, "output_tokens": 50,
            "seconds": 1.0, "cost_usd": 0.0} for j in jobs]
    return tasks, senders, handoffs, jobs, rec


class TestExp0015(unittest.TestCase):
    def test_jobs(self):
        tasks = [task("W03-a"), task("W04-b")]
        jobs = ex.sender_jobs(tasks)
        self.assertEqual(len(jobs), 16)
        self.assertEqual(len({j["key"] for j in jobs}), 16)
        self.assertTrue(all("at most 150 words" in j["prompt"] for j in jobs))
        _, _, handoffs, rjobs, _ = fake_run()
        self.assertTrue(all(h["valid"] for h in handoffs))
        # 16 valid handoffs x 3 haiku runs + 2 tasks x (3 + 1 + 1) whole-thread controls
        self.assertEqual(len(rjobs), 16 * 3 + 2 * 5)
        self.assertEqual(len({j["key"] for j in rjobs}), len(rjobs))
        tbs_job = next(j for j in rjobs if j["arm"] == "tbs")
        self.assertIn("sha256:", tbs_job["prompt"])          # the receiver sees the real rendering
        self.assertNotIn(PROSE, tbs_job["prompt"])           # and never the thread
        thread_job = next(j for j in rjobs if j["arm"] == "thread")
        self.assertIn(PROSE, thread_job["prompt"])

    def test_build_handoff_failures(self):
        t = task()
        for text, err, want in (("not json at all", "", "not a JSON object"), ("", "timeout", "no reply"),
                                (json.dumps({"intent": "x", "concepts": [{"id": "a"}]}), "", "a:")):
            h = ex.build_handoff(t, sender_row(t, "tbs", "opus", 0, text, err))
            with self.subTest(want):
                self.assertFalse(h["valid"])
                self.assertTrue(any(want in i for i in h["issues"]), h["issues"])
                self.assertEqual((h["fidelity"]["carried"], h["fidelity"]["required"]), (0, 3))
        self.assertEqual(ex.receiver_jobs([t], [h])[0]["arm"], "thread")   # no receiver for a failed handoff
        long_note = ex.build_handoff(t, sender_row(t, "nl", "opus", 0, NOTE + " more" * 60))
        self.assertTrue(long_note["over_budget"])

    def test_analyze_rules(self):
        tasks, senders, _, _, rec = fake_run()
        a = ex.analyze(tasks, senders, rec)
        r1 = a["rule1_sender_ceiling"]
        self.assertEqual(r1["mean_carried_share"], {"nl": 1.0, "tbs": 0.6667})
        self.assertEqual(r1["decision"], "go (loss occurs)")
        self.assertEqual((a["rule2_sender_pairs"]["nl_better"], a["rule2_sender_pairs"]["signal"]), (8, "nl"))
        self.assertEqual((a["rule3_receiver_pairs"]["nl_better"], a["rule3_receiver_pairs"]["signal"]), (8, "nl"))
        self.assertEqual(a["fidelity_link"]["tbs"]["not_carried"]["pass_rate"], 0.0)
        self.assertEqual(a["fidelity_link"]["tbs"]["carried"]["pass_rate"], 1.0)
        self.assertEqual(a["receiver_rates"]["thread"]["required"]["rate"], 0.0)
        self.assertEqual(a["forbidden_mentions_in_handoffs"], {"nl": 0, "tbs": 8})
        self.assertEqual(a["traps"]["tbs"]["mentioned"]["total"], 24)
        self.assertEqual(a["lost_by_tag"]["tbs"], {"derived": 8})
        # dropping the derived check removes the difference, per task only
        a2 = ex.analyze(tasks, senders, rec, ex.parse_drop(["W03:k5", "W04-b:k5"]))
        self.assertEqual(a2["rule1_sender_ceiling"]["decision"], "no-go (sender ceiling)")
        self.assertEqual(a2["rule3_receiver_pairs"]["ties"], 8)
        a3 = ex.analyze(tasks, senders, rec, ex.parse_drop(["W03:k5"]))
        self.assertEqual(a3["rule2_sender_pairs"]["ties"], 4)

    def test_failed_handoff_counts_as_all_required_failed(self):
        tasks, senders, _, _, rec = fake_run()
        senders = copy.deepcopy(senders)
        bad = next(s for s in senders if s["form"] == "tbs")
        bad["text"] = "sorry, no packet"
        rec = [r for r in rec if r["handoff"] != bad["key"]]
        a = ex.analyze(tasks, senders, rec)
        self.assertEqual(a["failed_handoffs"], {"nl": 0, "tbs": 1})
        row = next(h for h in a["per_handoff"] if h["key"] == bad["key"])
        self.assertEqual(row["mean_required_failed"], 3)
        without = ex.analyze(tasks, senders, rec, exclude=lambda h: not h["valid"])
        self.assertEqual(without["rule3_receiver_pairs"]["pairs"], 7)

    def test_gold(self):
        tasks, _, _, _, rec = fake_run()
        g = ex.gold(tasks, rec)
        self.assertEqual((g["confirmed"], g["suspects"]), (6, []))
        for r in rec:
            if r["arm"] == "thread" and r["receiver"] in ("opus", "sonnet"):
                r["text"] = "workers: 14\ninstance_type: c7g.2xlarge\n"
        g = ex.gold(tasks, rec)
        self.assertEqual([s["check"] for s in g["suspects"]], ["W03-a:k5", "W04-b:k5"])

    def test_run_calls_retries_infrastructure_errors_once(self):
        replies = iter([Reply("", error="timeout"), Reply("ok", seconds=2.0, output_tokens=3)])
        rows = ex.run_calls([{"key": "a", "prompt": "p"}], lambda j: (lambda p: next(replies)), log=lambda s: None)
        self.assertEqual((rows[0]["text"], rows[0]["attempts"], rows[0]["error"]), ("ok", ["timeout", ""], ""))
        self.assertNotIn("prompt", rows[0])
        replies = iter([Reply("", error="timeout"), Reply("", error="timeout"), Reply("never")])
        rows = ex.run_calls([{"key": "a", "prompt": "p"}], lambda j: (lambda p: next(replies)), log=lambda s: None)
        self.assertEqual(rows[0]["attempts"], ["timeout", "timeout"])

    def test_parse_drop(self):
        self.assertEqual(ex.parse_drop(["W03-long-id:k4", "W04:k1"]), frozenset({("W03", "k4"), ("W04", "k1")}))
        with self.assertRaises(ValueError):
            ex.parse_drop(["k4"])


if __name__ == "__main__":
    unittest.main()
