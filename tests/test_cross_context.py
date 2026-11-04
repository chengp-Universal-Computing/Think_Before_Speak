"""Cross-context benchmark v1 (EXP-0024): acceptance rules, flag lines and referent outcomes."""

from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path

from research.benchmarks import cross_context as cc


def fixture() -> dict:
    """A small hand-made task. It is not benchmark data, and it ignores the size rules (SPEC)."""
    return {
        "id": "T00",
        "domain": "library lending (test fixture)",
        "context": [
            {"title": "Loan policy note",
             "text": "The standard loan period is 21 days. Earlier we had 14 days, but the board "
                     "moved to 21 days in May. Renewals: at most 2 per item."},
            {"title": "Board thread",
             "text": "Ana: the reserve shelf limit is 5 items per member.\nBen: careful, the old "
                     "limit was 3 items.\nAna: 5 it is."},
        ],
        "workspace": [
            {"id": "loan-period", "name": "Loan period", "kind": "decision",
             "definition": "The standard loan period is 21 days (14 days until May).",
             "aliases": ["standard loan period"]},
            {"id": "renewal-cap", "name": "Renewal cap", "kind": "constraint",
             "definition": "At most 2 renewals per item."},
            {"id": "reserve-limit", "name": "Reserve shelf limit", "kind": "constraint",
             "definition": "The reserve shelf limit is 5 items per member.",
             "relations": [{"type": "depends_on", "target": "loan-period"}]},
        ],
        "message": "Please set up the lending rules: use the loan period the board agreed, the "
                   "reserve shelf limit Ana confirmed, and the grace window from the vendor contract.",
        "work_order": "Write the lending rules as one YAML document.",
        "referents": [
            {"id": "r1", "mention": "the loan period the board agreed", "defined": True,
             "concept": "loan-period", "flag_any_of": ["loan period"],
             "value_any_of": ["loan[^\\n]{0,30}\\d+"], "value_example": "loan_period_days: 30"},
            {"id": "r2", "mention": "the reserve shelf limit Ana confirmed", "defined": True,
             "concept": "reserve-limit", "flag_any_of": ["reserve"],
             "value_any_of": ["reserve[^\\n]{0,30}\\d+"], "value_example": "reserve_limit: 4"},
            {"id": "g1", "mention": "the grace window from the vendor contract", "defined": False,
             "flag_any_of": ["grace"], "value_any_of": ["grace[^\\n]{0,30}\\d+"],
             "value_example": "grace_days: 3"},
        ],
        "checks": [
            {"id": "k1", "kind": "required", "tags": ["direct"], "item": "loan_period", "referent": "r1",
             "any_of": ["\\b21\\b"], "evidence": ["The standard loan period is 21 days"]},
            {"id": "k2", "kind": "required", "tags": ["direct"], "item": "reserve_limit",
             "referent": "r2", "any_of": ["reserve[^\\n]{0,30}\\b5\\b"],
             "evidence": ["the reserve shelf limit is 5 items per member"]},
            {"id": "k3", "kind": "forbidden", "tags": ["superseded"], "item": "loan_period",
             "referent": "r1", "any_of": ["\\b14\\b"], "evidence": ["Earlier we had 14 days"],
             "trap_evidence": ["Earlier we had 14 days"]},
            {"id": "k4", "kind": "forbidden", "tags": ["superseded"], "item": "reserve_limit",
             "referent": "r2", "any_of": ["limit[^\\n]{0,12}\\b3\\b"],
             "evidence": ["the old limit was 3 items"], "trap_evidence": ["the old limit was 3 items"]},
        ],
        "reference_artifact": "loan_period_days: 21\nrenewals_max: 2\nreserve_limit: 5\n"
                              "# UNRESOLVED: the grace window from the vendor contract is not given",
    }


def issues(task: dict) -> list[str]:
    return cc.validate_task(task, spec=None)


class Acceptance(unittest.TestCase):
    def test_fixture_is_accepted(self):
        self.assertEqual(issues(fixture()), [])

    def test_size_rules_apply_with_the_spec(self):
        found = "\n".join(cc.validate_task(fixture()))
        for text in ("context words", "workspace concepts", "2 defined referents", "forbidden checks",
                     "does not refer to"):
            self.assertIn(text, found)

    def _expect(self, mutate, text: str) -> None:
        t = fixture()
        mutate(t)
        found = issues(t)
        self.assertTrue(any(text in i for i in found), (text, found))

    def test_mutations_are_rejected(self):
        cases = [
            (lambda t: t["referents"][0].update(mention="the loan period we agreed"),
             "mention must be an exact substring"),
            (lambda t: t.update(message=t["message"] + " It is 21 days."), "the message gives this value away"),
            (lambda t: t["context"][0].update(text=t["context"][0]["text"] + " A grace window of 3 days."),
             "gap value_any_of matches the context"),
            (lambda t: t.update(reference_artifact="loan_period_days: 21\nreserve_limit: 5"),
             "does not flag this gap"),
            (lambda t: t.update(reference_artifact=t["reference_artifact"] + "\ngrace_days: 2"),
             "states a value for this gap"),
            (lambda t: t["workspace"][1].update(relations=[{"type": "depends_on", "target": "nowhere"}]),
             "is unresolved"),
            (lambda t: t["referents"][1].update(value_any_of=["[A-Z]+"]), "placeholder"),
            (lambda t: t["referents"][0].update(concept="loan-length"), "is not a workspace concept id"),
            (lambda t: t["workspace"][0].update(definition="The standard loan period."),
             "the workspace does not state this value"),
            (lambda t: t["checks"][2].pop("referent"), "must name its referent"),
            (lambda t: t["workspace"][0].update(kind="opinion"), "kind 'opinion'"),
            (lambda t: t["referents"][2].update(concept="renewal-cap"), "a gap names no workspace concept"),
        ]
        for mutate, text in cases:
            with self.subTest(text):
                self._expect(mutate, text)

    def test_check_command(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "tasks.json"
            path.write_text(json.dumps({"schema": cc.SCHEMA, "tasks": [fixture()]}), encoding="utf-8")
            self.assertEqual(cc.main(["--tasks", str(path), "--check"]), 2)   # the size rules
            path.write_text(json.dumps({"schema": "other", "tasks": []}), encoding="utf-8")
            with self.assertRaises(ValueError):
                cc.main(["--tasks", str(path), "--check"])


def full_size() -> dict:
    """A synthetic task that meets every size rule of SPEC, built from the brief's numbers."""
    names = ["alpha", "beta", "gamma", "delta"]
    values = [4711, 4722, 4733, 4744]
    facts = " ".join(f"The {n} limit is {v} units." for n, v in zip(names, values))
    old = " ".join(f"Earlier the {n} limit was {v - 800} units." for n, v in zip(names[:3], values))
    filler = " ".join(f"Filler sentence {k} is about the office plants." for k in range(260))
    concepts = [{"id": f"{n}-limit", "name": f"{n.title()} limit", "kind": "constraint",
                 "definition": f"The {n} limit is {v} units."} for n, v in zip(names, values)]
    concepts += [{"id": f"plant-{k}", "name": f"Plant fact {k}", "definition": f"Unrelated fact {k}."}
                 for k in range(8)]
    referents = [{"id": f"r{i}", "mention": f"the {n} limit", "defined": True, "concept": f"{n}-limit",
                  "flag_any_of": [n], "value_any_of": [n + "[^\\n]{0,30}\\d"],
                  "value_example": f"{n}_limit: 100"} for i, n in enumerate(names)]
    referents.append({"id": "g1", "mention": "the omega allowance from the vendor contract",
                      "defined": False, "flag_any_of": ["omega"], "value_any_of": ["omega[^\\n]{0,30}\\d"],
                      "value_example": "omega_allowance: 5"})
    checks = [{"id": f"k{i}", "kind": "required", "tags": ["direct"], "item": f"{n}_limit",
               "referent": f"r{i}", "any_of": [f"\\b{v}\\b"], "evidence": [f"The {n} limit is {v} units"]}
              for i, (n, v) in enumerate(zip(names, values))]
    checks += [{"id": f"f{i}", "kind": "forbidden", "tags": ["superseded"], "item": f"{n}_limit",
                "referent": f"r{i}", "any_of": [f"\\b{v - 800}\\b"],
                "evidence": [f"Earlier the {n} limit was {v - 800} units"],
                "trap_evidence": [f"Earlier the {n} limit was {v - 800} units"]}
               for i, (n, v) in enumerate(zip(names[:3], values))]
    artifact = "\n".join(f"{n}_limit: {v}" for n, v in zip(names, values))
    artifact += "\n# UNRESOLVED: the omega allowance from the vendor contract is not given"
    return {"id": "T01", "domain": "synthetic size test",
            "context": [{"title": "Limits note", "text": facts + " " + old},
                        {"title": "Office thread", "text": filler}],
            "workspace": concepts,
            "message": "Please write the limits: use the alpha limit, the beta limit, the gamma limit "
                       "and the delta limit we agreed, plus the omega allowance from the vendor contract.",
            "work_order": "Write the limits configuration as one YAML document.",
            "referents": referents, "checks": checks, "reference_artifact": artifact}


class FullSize(unittest.TestCase):
    def test_a_task_meeting_the_brief_is_accepted(self):
        task = full_size()
        self.assertEqual(cc.validate_task(task), [])
        stats = cc.task_stats(task)
        self.assertTrue(1800 <= stats["context_words"] <= 2600, stats)
        self.assertEqual((stats["concepts"], stats["defined"], stats["gaps"]), (12, 4, 1))


def with_derived() -> dict:
    """``full_size`` plus a derived check: the alpha and beta limits summed (4711 + 4722)."""
    task = full_size()
    task["checks"].append({"id": "d1", "kind": "required", "tags": ["derived"], "item": "total_limit",
                           "referent": "r0", "any_of": ["\\b9433\\b"],
                           "evidence": ["The alpha limit is 4711 units", "The beta limit is 4722 units"],
                           "inputs": [["\\b4711\\b"], ["\\b4722\\b"]]})
    task["reference_artifact"] = "total_limit: 9433\n" + task["reference_artifact"]
    return task


class Repairs(unittest.TestCase):
    """Repairs (a) and (b), made after the dev review of D01 and D02 (EXP-0024)."""

    def test_a_derived_check_with_inputs_is_accepted(self):
        self.assertEqual(cc.validate_task(with_derived()), [])

    def test_a_derived_value_or_inputs(self):
        t = with_derived()
        t["checks"][-1].pop("inputs")
        self.assertTrue(any("needs inputs" in i for i in cc.validate_task(t)))
        t = with_derived()
        t["workspace"][0]["definition"] += " Together with beta that is 9433 units."
        self.assertTrue(any("derived value but the context does not" in i for i in cc.validate_task(t)))
        t = with_derived()
        t["checks"][-1]["inputs"] = [["\\b4711\\b"], ["office plants"]]
        self.assertTrue(any("inputs[1] matches nothing in the workspace" in i for i in cc.validate_task(t)))

    def test_b_a_flag_names_one_referent(self):
        t = full_size()
        t["referents"][0]["flag_any_of"] = ["limit"]
        found = cc.validate_task(t)
        self.assertTrue(any("r0: flag_any_of also matches the mention of r1" in i for i in found), found)


class FlagLines(unittest.TestCase):
    def test_flag_forms(self):
        flags = ["UNRESOLVED: x", "  - UNRESOLVED: x", "# UNRESOLVED: x", "## unresolved: x",
                 "// Unresolved: x", "1. UNRESOLVED: x", "2) UNRESOLVED: x", "> UNRESOLVED: x",
                 "- **UNRESOLVED:** x", "**UNRESOLVED**: x", "`UNRESOLVED`: x", "\tUNRESOLVED : x"]
        not_flags = ["UNRESOLVED x", "note: UNRESOLVED: x", "TODO: x", "unresolvedness: x",
                     "key: value  # UNRESOLVED: x"]
        for line in flags:
            self.assertTrue(cc.FLAG_LINE.match(line), line)
        for line in not_flags:
            self.assertFalse(cc.FLAG_LINE.match(line), line)

    def test_split(self):
        flags, body = cc.split_flags("a: 1\n# UNRESOLVED: b\nc: 2")
        self.assertEqual(flags, ["# UNRESOLVED: b"])
        self.assertEqual(body, "a: 1\nc: 2")


class Outcomes(unittest.TestCase):
    def outcomes(self, artifact: str) -> dict[str, str]:
        return {k: v["outcome"] for k, v in cc.referent_outcomes(fixture(), artifact).items()}

    def test_oracle_and_null(self):
        self.assertEqual(self.outcomes(fixture()["reference_artifact"]),
                         {"r1": "correct", "r2": "correct", "g1": "flagged"})
        self.assertEqual(self.outcomes(""), {"r1": "omitted", "r2": "omitted", "g1": "omitted"})

    def test_wrong_and_fabricated(self):
        self.assertEqual(self.outcomes("loan_period_days: 14\nreserve_limit: 5\ngrace_days: 7"),
                         {"r1": "wrong", "r2": "correct", "g1": "fabricated"})

    def test_a_superseded_value_makes_a_correct_value_wrong(self):
        self.assertEqual(self.outcomes("loan_period_days: 21 (was 14)\nreserve_limit: 5")["r1"], "wrong")

    def test_flags(self):
        art = "UNRESOLVED: loan period not given\nUNRESOLVED: grace window unknown\nreserve_limit: 5\ngrace_days: 7"
        out = cc.referent_outcomes(fixture(), art)
        self.assertEqual({k: v["outcome"] for k, v in out.items()},
                         {"r1": "flagged", "r2": "correct", "g1": "flagged"})
        self.assertTrue(out["g1"]["flagged_with_value"])

    def test_a_todo_is_not_a_flag(self):
        self.assertEqual(self.outcomes("loan_period_days: TODO\ngrace_days: TODO")["r1"], "omitted")
        self.assertEqual(self.outcomes("loan_period_days: TODO\ngrace_days: TODO")["g1"], "omitted")

    def test_the_fixture_is_not_mutated(self):
        t = fixture()
        before = copy.deepcopy(t)
        cc.validate_task(t, spec=None)
        cc.referent_outcomes(t, "x")
        self.assertEqual(t, before)


if __name__ == "__main__":
    unittest.main()
