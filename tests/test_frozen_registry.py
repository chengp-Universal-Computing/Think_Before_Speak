"""ADR-0005 §3: the frozen-file registry holds on the tree, and its checker catches planted faults."""

from __future__ import annotations

import copy
import hashlib
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from research import frozen

# The appendix's 17 files and the Review's additions (ADR-0005, session 39). A second copy on
# purpose: dropping an entry from research/frozen.json needs this list edited too.
EXPECTED = {
    "tbs/linker.py",
    "docs/protocol/conformance/linker-0.2.json",
    "research/benchmarks/cross_context.py",
    "research/benchmarks/work_order.py",
    "research/benchmarks/checker_v2.py",
    "research/benchmarks/checker_v2_0_1.py",
    "research/benchmarks/forbidden_use.py",
    "research/benchmarks/cross_context_v1/dev.json",
    "research/benchmarks/cross_context_v1/heldout.json",
    "research/experiments/EXP-0024/labels.json",
    "research/experiments/EXP-0024/author_brief_template.md",
    "research/experiments/EXP-0024/labeller_brief.md",
    "research/experiments/exp_0024.py",
    "research/experiments/exp_0024_runs.py",
    "research/experiments/exp_0024_analysis.py",
    "research/experiments/exp_0024_report.py",
    "research/experiments/exp_0022.py",
    "tests/test_cross_context.py",
    "research/experiments/EXP-0032/adversarial_pass2_inputs.json",
} | {f"research/experiments/EXP-0024/author_brief_{t}.md"
     for t in ("D01", "D02", "H01", "H02", "H03", "H04", "H05", "H06", "H07", "H08")} \
  | {f"research/experiments/EXP-0024/runs/{r}.json"
     for r in ("dev", "heldout", "gold", "digests_dev", "digests_heldout", "elicit_dev", "elicit_heldout", "spend")} \
  | {f"research/experiments/EXP-0024/{a}.json"
     for a in ("analysis_heldout", "analysis_dev", "review", "review_blind", "review_forbidden_g1")} \
  | {  # session 42: EXP-0034's authoring materials and analysis plan, and REV-0002's batch and result
    "research/benchmarks/cross_context_v2.py",
    "research/experiments/EXP-0034/author_brief_template.md",
    "research/experiments/exp_0034_briefs.py",
    "research/experiments/EXP-0034/analysis_plan.md",
    "research/experiments/exp_0034_prompts.py",
    "research/review/batches/REV-0002-checker-v2-0.2.json",
    "research/review/batches/REV-0002-result.json",
} | {f"research/experiments/EXP-0034/author_brief_{t}.md"
     for t in ["D11", "D12"] + [f"H{n}" for n in range(11, 23)]} \
  | {f"research/benchmarks/cross_context_v2/tasks/{t}.json"  # session 42: tasks frozen as their authors reported
     for t in ["D11", "D12"] + [f"H{n}" for n in range(11, 23)]} \
  | {"research/benchmarks/cross_context_v2/dev.json", "research/benchmarks/cross_context_v2/heldout.json"} \
  | {f"research/experiments/EXP-0034/runs/{k}/{t}.json"  # session 44: before the first held-out reading
     for k in ("senders", "writers") for t in ["D11", "D12"] + [f"H{n}" for n in range(11, 23)]} \
  | {"research/experiments/EXP-0034/runs/dev/haiku.json", "research/experiments/EXP-0034/runs/dev/sonnet.json",
     "research/experiments/exp_0034_analysis.py", "research/experiments/exp_0034_sender.py",
     "research/experiments/exp_0034.py", "research/experiments/exp_0034_report.py",
     "research/experiments/exp_0034_report_extra.py"} \
  | {f"research/experiments/EXP-0034/runs/heldout/{m}_arm{a}.json"   # session 44: before the analysis
     for m in ("haiku", "sonnet") for a in ("2", "3", "3S", "5", "3L", "1")} \
  | {f"research/experiments/EXP-0034/runs/{f}" for f in (
     "gold/opus.json", "gold/sonnet.json", "gold_verdicts.json", "elicit_heldout.json", "elicit_dev.json",
     "spend.json")} | {
     "research/experiments/EXP-0034/dev_summary.json", "research/experiments/EXP-0034/material_heldout.json",
     "research/experiments/EXP-0034/labels.json", "research/experiments/EXP-0034/analysis_heldout.json",
     "research/experiments/EXP-0034/analysis_extra.json"} \
  | {"tbs/candidates/render02_values.py", "tbs/candidates/render02_compact.py",  # session 46: EXP-0039's
     "research/review/render_batch.py",                                          # candidates, REV-0005's scorer
     "research/review/batches/REV-0005-render02-values-0.1.json"} \
  | {"tbs/candidates/render02_values_0_2.py",                                   # session 47: EXP-0040's candidate
     "research/review/batches/REV-0007-render02-values-0.2.json"} \
  | {"research/review/render_batch_v3.py"} \
  | {f"research/reproduce/expected/{n}.txt" for n in (                          # session 48: the captures the
     "EXP-0023", "EXP-0025", "EXP-0027_fingerprint", "EXP-0028_defect-rate",     # EXP-0037 second review found
     "EXP-0028_cases", "EXP-0029_mutations", "EXP-0029_sweep", "EXP-0029_cases",  # fit to freeze
     "EXP-0035_batch", "EXP-0036_sizes", "EXP-0036_h02-k6")} \
  | {f"research/reproduce/expected/{n}.txt" for n in (                          # session 60: the rest, once
     "EXP-0027_conformance", "EXP-0027_mutations", "EXP-0028_mutations",         # the loose links of W1 to
     "EXP-0031_mutations", "call-costs", "EXP-0039_sizes", "EXP-0040_sizes",     # W3 and W11 were closed
     "EXP-0041_rev7", "EXP-0043_c3-last")} \
  | {"research/experiments/exp_0042.py",                                       # session 48: EXP-0042's driver
     "research/experiments/exp_0044_briefs.py",                                # session 55: EXP-0044's authoring
     "research/experiments/EXP-0044/analysis_plan.md"} \
  | {f"research/experiments/EXP-0044/author_brief_H{n}.md" for n in range(31, 39)} \
  | {"tbs/packet02.py", "tbs/resolver.py", "tbs/canonical.py",                 # session 55: EXP-0034's P6 pins
     "research/benchmarks/paired_handoff.py"} \
  | {f"research/benchmarks/cross_context_v3/tasks/H{n}.json" for n in range(31, 39)} \
  | {"research/benchmarks/cross_context_v3/merged/heldout.json"} \
  | {"tbs/candidates/linker_v2.py", "tbs/candidates/packet02_linker_v2.py",     # session 57: linker v2, its
     "research/review/linker_batch.py",                                        # batch scorer and REV-0009's
     "research/review/batches/REV-0009-linker-v2.json"} \
  | {"research/experiments/exp_0044.py",                                       # session 59: EXP-0044's driver and
     "research/experiments/exp_0044_analysis.py"} \
  | {f"research/experiments/EXP-0044/runs/{k}/{t}.json"                        # session 63: EXP-0044's run files,
     for k in ("senders", "writers") for t in ["D11", "D12"] + [f"H{n}" for n in range(31, 39)]} \
  | {f"research/experiments/EXP-0044/runs/heldout/{m}_arm{a}.json"           # frozen after its registered
     for m in ("haiku", "sonnet") for a in ("2", "3", "3S2", "3S", "5", "3L2", "3L")} \
  | {f"research/experiments/EXP-0044/runs/{f}" for f in (                       # analysis (hashes in its record)
     "dev/haiku.json", "dev/sonnet.json", "gold/opus.json", "gold/sonnet.json", "spend.json",
     "validity_dev.json", "material_dev.json", "validity_heldout.json", "material_heldout.json")} \
  | {"research/experiments/EXP-0044/dev_summary.json", "research/experiments/EXP-0044/analysis_heldout.json"} \
  | {"research/reproduce/expected/EXP-0048_c4-last.txt"} \
  | {"tbs/candidates/render02_values_0_3.py",                                   # Cycle 05: EXP-0049's candidate
     "research/experiments/EXP-0049/f1_inputs.json"}                           # (REV-0006 F1 fixed) and F1's inputs

# EXP-0027 (lines 146 to 151): the product modules EXP-0024 used are pinned by behaviour.
FINGERPRINT = [
    "dev.json tasks 2 messages with [[ 0",
    " arm 3 packets 2 ready 2 sha256 7b0144c7a2299e8cd7e78e1c736a989ab9a3d4454226270744fb7d36bc2aeb5e",
    " arm 3L packets 2 ready 0 sha256 1e9e3031fa2279167c073e3ce8102d47c95ab0145e19ecb07852712066283842",
    "heldout.json tasks 8 messages with [[ 0",
    " arm 3 packets 8 ready 8 sha256 167a87f3f0f4ab561a53ac36e39e1e96325145d23b7d5cbe2488610427a0fd4d",
    " arm 3L packets 8 ready 0 sha256 4a4335207c2acae0be47bcd5accc79e3c936321830c375c18b6050162b6ae98b",
]


class TreeTest(unittest.TestCase):
    def test_registry_holds_on_the_tree(self):
        self.assertEqual(frozen.problems(frozen.load()), [])

    def test_lists_the_adr_files(self):
        paths = [e["path"] for e in frozen.load()["entries"]]
        self.assertEqual(len(paths), len(set(paths)))
        self.assertEqual(set(paths), EXPECTED)

    def test_only_the_two_unrecorded_run_files_lack_a_record(self):
        bare = {e["path"] for e in frozen.load()["entries"] if not e["stated"]}
        self.assertEqual(bare, {"research/experiments/EXP-0024/runs/dev.json",
                                "research/experiments/EXP-0024/runs/digests_dev.json"})

    def test_cli(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = frozen.main(["check"])
        self.assertEqual(code, 0, buf.getvalue())
        self.assertIn("ok: 242 entries, 0 problems", buf.getvalue())

    def test_packet_fingerprint_is_unchanged(self):
        from research.experiments.exp_0024_packet_fingerprint import fingerprint
        self.assertEqual(fingerprint(), FINGERPRINT)


class PlantedFaultTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "a.py").write_text("x = 1\n", encoding="utf-8")
        self.digest = hashlib.sha256(b"x = 1\n").hexdigest()
        (self.root / "REC.md").write_text(f"frozen at `{self.digest[:12]}`\n", encoding="utf-8")
        self.reg = {"schema": frozen.SCHEMA, "entries": [
            {"path": "a.py", "sha256": self.digest, "kind": "evaluator", "frozen_by": "REC",
             "stated": [{"record": "REC.md", "digits": 12, "line_at_build": 1}]}]}

    def tearDown(self):
        self.tmp.cleanup()

    def faults(self, reg):
        return frozen.problems(reg, self.root)

    def test_clean_registry_passes(self):
        self.assertEqual(self.faults(self.reg), [])

    def test_edited_file(self):
        (self.root / "a.py").write_text("x = 2\n", encoding="utf-8")
        self.assertTrue(any("sha256 mismatch" in p for p in self.faults(self.reg)))

    def test_missing_file(self):
        (self.root / "a.py").unlink()
        self.assertTrue(any("file is missing" in p for p in self.faults(self.reg)))

    def test_record_does_not_state_the_hash(self):
        reg = copy.deepcopy(self.reg)
        reg["entries"][0]["stated"][0]["digits"] = 13
        self.assertTrue(any("does not state" in p for p in self.faults(reg)))

    def test_bad_fields(self):
        cases = {
            "duplicate path": lambda r: r["entries"].append(copy.deepcopy(r["entries"][0])),
            "sha256 must be": lambda r: r["entries"][0].update(sha256=self.digest.upper()),
            "kind": lambda r: r["entries"][0].update(kind="code"),
            "frozen_by is missing": lambda r: r["entries"][0].update(frozen_by=" "),
            "inside the repository": lambda r: r["entries"][0].update(path="../a.py"),
            "digits must be": lambda r: r["entries"][0]["stated"][0].update(digits=7),
            "no note": lambda r: r["entries"][0].update(stated=[]),
            "stated record": lambda r: r["entries"][0]["stated"][0].update(record="NONE.md"),
        }
        for needle, plant in cases.items():
            with self.subTest(needle):
                reg = copy.deepcopy(self.reg)
                plant(reg)
                self.assertTrue(any(needle in p for p in self.faults(reg)), self.faults(reg))

    def test_note_allows_no_record(self):
        reg = copy.deepcopy(self.reg)
        reg["entries"][0].update(stated=[], note="no record states it")
        self.assertEqual(self.faults(reg), [])

    def test_wrong_schema_and_empty(self):
        self.assertIn("schema", self.faults({"schema": "x"})[0])
        self.assertEqual(self.faults({"schema": frozen.SCHEMA, "entries": []}), ["entries: missing or empty"])

    def test_registry_file_round_trips(self):
        self.assertEqual(json.loads(json.dumps(frozen.load()))["schema"], frozen.SCHEMA)


if __name__ == "__main__":
    unittest.main()
