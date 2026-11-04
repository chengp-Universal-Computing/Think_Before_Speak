import json
import tempfile
import unittest
from pathlib import Path

from research.experiments import exp_0031_standing as s

TEMPLATE = (Path(__file__).resolve().parents[1] / "orchestrator/session_prompt.md").read_text(encoding="utf-8")
GATE_OLD = "The evaluation gate must pass on every session before the runner commits."
GATE_NEW = "The evaluation gate must pass on each session before the runner commits."
A40 = "a" * 32 + "b" * 8                     # 40 characters
C40 = "a" * 32 + "c" * 8                     # ratio with A40 is exactly 2 * 32 / 80 = 0.8


def prompt(mode: str, handoff: str) -> str:
    return TEMPLATE.format(cycle=2, cycles=4, phase="self_improvement", goals="{}", cycle_remaining_h="3.00",
                           run_remaining_h="27.00", session_minutes="90", tokens_used="0",
                           token_budget="6,000,000,000", handoff_mode=mode, handoff=handoff, champion="{}")


def classes(earlier: str, later: str) -> tuple[int, int, int]:
    r = s.line_carry(earlier, later)
    return r["verbatim_units"], r["near_units"], r["new_units"]


class LineCarryTest(unittest.TestCase):
    def test_normalization(self):
        self.assertEqual(s.content_lines("  a   b \n\n\t c \r\n"), ["a b", "c"])

    def test_verbatim_near_and_new(self):
        earlier = f"Alpha line\n{GATE_OLD}\nold detail\n"
        later = f"  Alpha   line\n{GATE_NEW}\nbrand new text\n"
        r = s.line_carry(earlier, later)
        self.assertEqual((r["verbatim_units"], r["near_units"], r["new_units"]), (1, 1, 1))
        self.assertEqual(r["verbatim_chars"], len("Alpha line"))
        self.assertEqual(r["near_chars"], len(GATE_NEW))
        self.assertEqual(r["new_chars"], len("brand new text"))
        self.assertEqual(r["chars"], len("Alpha line") + len(GATE_NEW) + len("brand new text"))

    def test_shares_are_of_characters_not_lines(self):
        r = s.line_carry("Alpha line\n", "Alpha line\n" + "n" * 50 + "\n")
        self.assertEqual(r["verbatim_share"], round(10 / 60, 4))
        self.assertEqual(r["new_share"], round(50 / 60, 4))

    def test_ratio_threshold_is_inclusive(self):
        self.assertEqual(classes(A40 + "\n", C40 + "\n"), (0, 1, 0))

    def test_both_lines_need_forty_characters(self):
        self.assertEqual(classes(A40 + "\n", A40[:39] + "\n"), (0, 0, 1))     # later line has 39
        self.assertEqual(classes(A40[:39] + "\n", A40 + "\n"), (0, 0, 1))     # earlier line has 39
        self.assertEqual(classes("short line one\n", "short line two\n"), (0, 0, 1))

    def test_long_identical_line_is_verbatim_not_near(self):
        self.assertEqual(classes(GATE_OLD + "\n", GATE_OLD + "\n"), (1, 0, 0))

    def test_any_earlier_line_can_be_the_near_match(self):
        earlier = "Benchmark tasks were frozen and hashed before any receiver call.\n" + GATE_OLD + "\n"
        self.assertEqual(classes(earlier, GATE_NEW + "\n"), (0, 1, 0))

    def test_same_characters_in_another_order_are_new(self):
        self.assertEqual(classes(GATE_OLD + "\n", GATE_OLD[::-1] + "\n"), (0, 0, 1))   # quick_ratio is 1.0

    def test_autojunk_is_off(self):
        # 301 characters each; with autojunk, 'x' and ' ' would be "popular" in the later line and,
        # since the first characters differ, no match could start: ratio 0 instead of 0.993.
        self.assertEqual(classes("p " + "x " * 150 + "\n", "q " + "x " * 149 + "y\n"), (0, 1, 0))

    def test_ratio_argument_order_is_earlier_then_later(self):
        earlier = "rule owner cycle the cycle linker run value"           # ratio 0.813 this way, 0.791 swapped
        later = "rule closure cycle the cycle linker run receiver"
        self.assertEqual(classes(earlier + "\n", later + "\n"), (0, 1, 0))

    def test_unrelated_long_line_is_new(self):
        r = s.line_carry(GATE_OLD + "\n", "Benchmark tasks were frozen and hashed before any receiver call.\n")
        self.assertEqual(r["new_units"], 1)

    def test_empty_later_has_no_shares(self):
        r = s.line_carry("a\n", "\n\n")
        self.assertEqual(r["chars"], 0)
        self.assertIsNone(r["verbatim_share"])


PACKET_A = """# Session 30: do the thing

## Concepts

### Gate rule `gate-rule` · rule
Gates must pass.

### Owner items `owner-items` · fact
ADR-0004 is proposed.

```bash
# not a heading
python3 -m gates check
```
"""

PACKET_B = """# Session 32: do the next thing

## Concepts

### Gate rule `gate-rule` · rule
Gates must pass.

### Owner items `owner-items` · fact
ADR-0004 is still proposed.

### New result `new-result` · result
Something happened.
"""


def keys(text: str) -> list[str]:
    return [k for k, _ in s.sections(text)]


class SectionCarryTest(unittest.TestCase):
    def test_sections_are_keyed_by_concept_id_and_ignore_fenced_hashes(self):
        self.assertEqual(keys(PACKET_A), ["Session 30: do the thing", "Concepts", "gate-rule", "owner-items"])
        owner = dict(s.sections(PACKET_A))["owner-items"]
        self.assertIn("# not a heading", owner)
        self.assertIn("```bash", owner)                                # fence lines stay in the section

    def test_text_before_the_first_heading_is_in_no_section(self):
        self.assertEqual(s.sections("intro\n# H\nx\n"), [("H", ("# H", "x"))])
        r = s.section_carry("intro\n# H\nx\n", "intro\n# H\nx\n")
        self.assertEqual((r["chars"], r["outside_chars"], r["unchanged_share"]), (4, 5, 1.0))
        self.assertIsNone(s.section_carry("intro\n", "intro\n")["unchanged_share"])

    def test_atx_heading_rules(self):
        self.assertEqual(keys("#hashtag line\n# Real\n"), ["Real"])                 # needs a space
        self.assertEqual(keys("####### seven\n###### six\n"), ["six"])              # at most six
        self.assertEqual(keys("    # indented code\n   # three spaces\n"), ["three spaces"])
        self.assertEqual(keys("#\nx\n"), [""])                                        # empty heading
        self.assertEqual(keys("## Concepts ##\n"), ["Concepts"])                     # closing sequence
        self.assertEqual(keys("## C#\n"), ["C#"])

    def test_fence_rules(self):
        inline = "# A\n```python3 -m gates check``` passes.\n# B\n"
        self.assertEqual(keys(inline), ["A", "B"])                                   # a code span, not a fence
        self.assertEqual(keys("# A\n~~~\n# hidden\n~~~\n# B\n"), ["A", "B"])         # tilde fence
        self.assertEqual(keys("# A\n   ```\n# hidden\n```\n# B\n"), ["A", "B"])      # indented 3 spaces
        self.assertEqual(keys("# A\n```\n# hidden\n~~~\n# still hidden\n```\n# B\n"), ["A", "B"])
        self.assertEqual(keys("# A\n````\n# hidden\n```\n# still hidden\n````\n# B\n"), ["A", "B"])
        self.assertEqual(keys("# A\n```\n# hidden to the end\n"), ["A"])             # unclosed

    def test_first_backticked_token_is_the_key(self):
        self.assertEqual(keys("### Use `--json` flag `json-flag` · fact\n"), ["--json"])
        self.assertEqual(s.multi_ticked_headings("### Use `--json` flag `json-flag` · fact\n### A `a` · x\n"), 1)

    def test_unchanged_changed_new(self):
        r = s.section_carry(PACKET_A, PACKET_B)
        # unchanged: "## Concepts" and gate-rule; changed: owner-items; new: the title and new-result
        self.assertEqual((r["unchanged_units"], r["changed_units"], r["new_units"]), (2, 1, 2))
        gate = ["### Gate rule `gate-rule` · rule", "Gates must pass."]
        self.assertEqual(r["unchanged_chars"], len("## Concepts") + sum(len(x) for x in gate))
        self.assertEqual(r["chars"], sum(len(x) for x in s.content_lines(PACKET_B)))
        self.assertEqual(r["outside_chars"], 0)

    def test_section_lines_are_normalized(self):
        r = s.section_carry("### R `r`\nGates   must pass.\n", "### R `r`\n  Gates must pass.\n")
        self.assertEqual(r["unchanged_units"], 1)

    def test_duplicate_keys_match_any_earlier_section(self):
        earlier = "## Notes\nfirst body\n## Notes\nsecond body\n"
        self.assertEqual(s.section_carry(earlier, "## Notes\nfirst body\n")["unchanged_units"], 1)

    def test_identical_handoffs_are_fully_carried(self):
        self.assertEqual(s.section_carry(PACKET_B, PACKET_B)["unchanged_share"], 1.0)
        self.assertEqual(s.line_carry(PACKET_B, PACKET_B)["verbatim_share"], 1.0)


class PairsAndCollectionTest(unittest.TestCase):
    def test_same_mode_pairs(self):
        items = [{"session": n, "mode": "tbs" if n % 2 else "nl"} for n in range(25, 31)]
        self.assertEqual(s.same_mode_pairs(items),
                         [("tbs", 25, 27), ("tbs", 27, 29), ("nl", 26, 28), ("nl", 28, 30)])

    def test_table_survives_an_empty_later_handoff(self):
        res = s.measure([{"session": 1, "mode": "nl", "text": "x\n"}, {"session": 3, "mode": "nl", "text": "\n"}])
        self.assertIn("| 1 to 3 | nl | 1 | - / - / - | - / - / - |", s.table(res))

    def test_delivered_and_measure_on_a_synthetic_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo, tdir = Path(tmp) / "repo", Path(tmp) / "transcripts"
            (repo / "orchestrator/state/sessions").mkdir(parents=True)
            (repo / "orchestrator/token_ledger").mkdir(parents=True)
            tdir.mkdir()
            texts = {25: PACKET_A, 26: "# Prose\nkeep this\n", 27: PACKET_B, 28: "# Prose\nkeep this\nmore\n",
                     29: PACKET_B}
            ledger = []
            for n, text in texts.items():
                mode = "tbs" if n % 2 else "nl"
                ledger.append(json.dumps({"cycle": 2, "session": n, "mode": mode}))
                (repo / f"orchestrator/state/sessions/session_{n:04d}.json").write_text(
                    json.dumps({"session_id": f"sid{n}"}), encoding="utf-8")
                if n == 29:
                    continue                                   # no transcript: text unavailable
                row = {"type": "user", "timestamp": "2026-11-04T00:00:00.000Z",
                       "message": {"role": "user", "content": prompt(mode, text)}}
                (tdir / f"sid{n}.jsonl").write_text(json.dumps(row) + "\n", encoding="utf-8")
            ledger.append(json.dumps({"cycle": 1, "session": 24, "mode": "nl"}))
            (repo / "orchestrator/token_ledger/ledger.jsonl").write_text("\n".join(ledger) + "\n", encoding="utf-8")

            items = s.delivered(repo, tdir, 2, range(25, 30))
            self.assertEqual([(i["session"], i["mode"], i["prompt_mode"]) for i in items],
                             [(25, "tbs", "tbs"), (26, "nl", "nl"), (27, "tbs", "tbs"), (28, "nl", "nl"),
                              (29, "tbs", None)])
            self.assertEqual(items[0]["text"], PACKET_A)
            self.assertIsNone(items[4]["text"])

            res = s.measure(items)
            avail = {(p["earlier"], p["later"]): p["available"] for p in res["pairs"]}
            self.assertEqual(avail, {(25, 27): True, (27, 29): False, (26, 28): True})
            nl = next(p for p in res["pairs"] if p["mode"] == "nl")
            self.assertEqual(nl["line"]["verbatim_units"], 2)
            self.assertEqual(nl["line"]["new_units"], 1)
            self.assertEqual(res["summary"]["tbs"]["pairs"], 1)
            self.assertEqual(res["summary"]["nl"]["section_unchanged_share_median"], 0.0)
            self.assertIn("unavailable", s.table(res))
            self.assertNotIn(PACKET_A.splitlines()[0], json.dumps(res["pairs"]))   # no text, only numbers


if __name__ == "__main__":
    unittest.main()
