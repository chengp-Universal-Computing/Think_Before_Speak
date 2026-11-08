"""Tests for the reproduction harness (research/reproduce, ADR-0005 section 9).

Groups:
- the registry: every case names a record, a driver and committed files that exist, no case can
  write to a committed file, and the harness imports no driver;
- the captures' links to their records: quotes (record lines that must appear as one block) and
  facts (a witness on the cited record line, whose numbers the capture's match must contain);
- the masks: each hides its run-time field and nothing else on the line, and the number of lines
  each case's masks change in its committed output is pinned;
- run_case and capture, on fake drivers in a temporary tree;
- a few fast real cases, and a copy of the tree with committed outputs altered.
The review that led to most of these tests is research/experiments/EXP-0037/review.md (V1 to V16).
"""

from __future__ import annotations

import ast
import importlib.util
import json
import os
import re
import tempfile
import textwrap
import unittest
from pathlib import Path

from research import reproduce as rp

ROOT = rp.ROOT
# a number as a record writes it: thousands groups ("1,176,160") and decimals ("2.07"); a comma
# that does not start a group of three digits ends it ('"rejects": 54,' holds 54)
NUMBER = re.compile(r"(?<![\w.-])\d+(?:,\d{3})*(?:\.\d+)?(?![\w])")
# Facts whose witness states no number (W4), and why each still pins something. A new
# number-free fact fails test_number_free_facts_are_pinned until it is added here.
NUMBER_FREE_FACTS = {
    ("EXP-0027/conformance", rp.REC[29], 313): "no mismatches: the regex pins an empty mismatch list",
    ("EXP-0028/mutations", rp.REC[29], 108): "line 108's 20 packets are the sum of the four arms the regex "
                                             "pins (test_line_108_total)",
    ("EXP-0028/cases", rp.ADR5, 540): 'the regex pins the empty "added" list',
    ("EXP-0029/cases", rp.ADR5, 540): 'the regex pins the empty "added" list',
    ("EXP-0031/mutations", rp.REC[31], 250): "an absence check, which an empty capture passes; the second "
                                             "count on line 249 pins the 46 rows' null load_error",
    ("call-costs", rp.REC[34], 908): "the regex pins the audit's clean line",
    ("EXP-0043/c3-last", rp.REC[43], 381): "the regex pins the driver's check that the pair and both sha256 "
                                           "equal results.json's",
    ("EXP-0048/c4-last", rp.REC[48], 453): "the regex pins the driver's check that the pair and both sha256 "
                                           "equal results.json's",
}


def numbers_hold(witness: str, matched: str) -> bool:
    """Every number the witness states is a whole number of the matched text (V2; W8: "2" is not
    the number of "12 mismatches")."""
    found = NUMBER.findall(matched)
    return all(n in found for n in NUMBER.findall(witness))


def _record_lines(record: str, first: int, last: int) -> list[str]:
    lines = (ROOT / record).read_text(encoding="utf-8").split("\n")
    return textwrap.dedent("\n".join(lines[first - 1:last])).split("\n")


def _line_matches(quoted: str, line: str, elide: bool) -> bool:
    """A quoted line equals the output line, or (with elide) stands for its middle with '...'."""
    if quoted == line:
        return True
    if not elide or "..." not in quoted:
        return False
    parts = quoted.split("...")
    if not (line.startswith(parts[0]) and line.endswith(parts[-1])):
        return False
    pos = len(parts[0])
    for part in parts[1:-1]:
        pos = line.find(part, pos)
        if pos < 0:
            return False
        pos += len(part)
    return pos <= len(line) - len(parts[-1])


def quote_found(quoted: list[str], output: list[str], elide: bool = False) -> bool:
    n = len(quoted)
    return any(all(_line_matches(q, o, elide) for q, o in zip(quoted, output[i:i + n]))
               for i in range(len(output) - n + 1))


def captures() -> list[rp.Case]:
    return [c for c in rp.CASES if c.stdout.startswith(rp.EXPECTED_DIR + "/")]


def links_hold(case: rp.Case, output: str) -> bool:
    """Whether a capture text passes every quote, fact and count of its case (as the tests check)."""
    for record, first, last, elide in case.quotes:
        quoted = rp.mask("\n".join(_record_lines(record, first, last)), case.masks).split("\n")
        if not quote_found(quoted, rp.mask(output, case.masks).split("\n"), elide):
            return False
    for record, line, witness, pattern in case.facts:
        text = (ROOT / record).read_text(encoding="utf-8").split("\n")[line - 1]
        m = re.search(pattern, output)
        if witness not in text or m is None or not numbers_hold(witness, m.group(0)):
            return False
    for record, line, witness, pattern, count in case.counts:
        text = (ROOT / record).read_text(encoding="utf-8").split("\n")[line - 1]
        if witness not in text or len(re.findall(pattern, output)) != count:
            return False
    return True


def conformance_holds(text: str) -> bool:
    """Every count in EXP-0027/conformance's capture is what exp_0027_packet_conformance.check
    (its lines 163 to 217) counts on the committed conformance file when it records no mismatch,
    as EXP-0029 line 313 states (W11, third review: pinned_equal 17 to 0, or rehashed 32 to 0,
    passed the links)."""
    data = json.loads((ROOT / rp.CONFORMANCE).read_text(encoding="utf-8"))
    cases, rejects, accepts = data["cases"], data.get("rejects", []), data.get("accepts", [])
    pinned = sum(c.get("pinned") is not None for c in cases)
    want = {"cases": len(cases), "expect_equal": len(cases), "pinned_equal": pinned,
            "pinned_missing": len(cases) - pinned, "canonical_checked": sum("canonical" in c for c in cases),
            "round_trips": len(cases), "rejects": len(rejects), "rejected": len(rejects),
            "accepts": len(accepts), "accepted": len(accepts),
            "rehashed": sum(bool(e.get("rehash")) for e in rejects + accepts)}
    return json.loads(text) == {"counts": want, "mismatches": []}


def baselines_clean(text: str) -> bool:
    """EXP-0031/mutations' two unmutated modules pass their tests: the case requires exit 0, and
    exp_0031_mutations exits 1 when a baseline fails or errors (its lines 136 and 150), so a capture
    with a failing baseline cannot come from a run the harness accepts (W11, third review: baseline
    failures 0 to 5 passed the links)."""
    targets = json.loads(text)["targets"]
    return len(targets) == 2 and all(t["baseline"]["failures"] == 0 and t["baseline"]["errors"] == 0
                                     and t["baseline"]["load_error"] is None for t in targets)


CYCLE01 = "reports/CYCLE_01.md"


def call_costs_hold(text: str) -> bool:
    """call-costs' rows add up to its total row, and the total is what the records state (W1,
    second and third reviews: an EXP-0003 row changed from 108 to 999, or the total from USD 27.53
    to 99.99, passed the links). EXP-0024 line 1275 counts the experiments through EXP-0024 at 1,731
    calls and USD 18.62; the facts on EXP-0034 lines 906 to 908 pin EXP-0034's row. call_costs sums
    unrounded costs and rounds each printed figure to the cent, so dollar sums may differ from the
    total by half a cent a row. The Cycle 1 rows and the smoke row are tests/test_call_costs.py's
    CYCLE1 table and smoke figures, which that file pins on the driver's own tally and states to
    match reports/CYCLE_01.md (the fifth review: a row renamed, merged or moved, a cent changed
    within the rounding margin, or the smoke row changed, passed the sums)."""
    from tests.test_call_costs import CYCLE1
    rows, names = {}, []
    for line in text.splitlines():
        parts = line.split()
        if len(parts) == 6 and re.fullmatch(r"[\d,]+", parts[1]):
            names.append(parts[0])
            rows[parts[0]] = [int(p.replace(",", "")) for p in parts[1:5]] + [float(parts[5])]
    total, smoke = rows.pop("total", None), rows.pop("smoke", None)
    m = re.search(r"experiments together at ([\d,]+) calls and USD (\d+\.\d\d)\.",
                  _record_lines(rp.REC[24], 1275, 1275)[0])
    # reports/CYCLE_01.md lines 143 and 144 state Cycle 1's whole row: its calls, errors, input and
    # output tokens and dollars (the fifth review's F1: a row's tokens changed with the total passed)
    c1 = re.search(r"\*\*([\d,]+) calls with (\d+) errors, ([\d,]+) input tokens \(cache included\) and "
                   r"([\d,]+) output tokens, \$(\d+\.\d\d)\*\*", " ".join(_record_lines(CYCLE01, 143, 144)))
    if total is None or smoke is None or m is None or c1 is None or "EXP-0034" not in rows:
        return False
    calls_24, usd_24 = int(m.group(1).replace(",", "")), float(m.group(2))
    cycle1 = [int(c1.group(i).replace(",", "")) for i in range(1, 5)]
    early = [r for name, r in rows.items() if name <= "EXP-0024"]
    checks = [all(sum(r[i] for r in rows.values()) == total[i] for i in range(4)),
              sum(r[0] for r in early) == calls_24,
              abs(sum(r[4] for r in early) - usd_24) <= 0.005 * len(early) + 1e-9,
              abs(sum(r[4] for r in rows.values()) - total[4]) <= 0.005 * len(rows) + 1e-9,
              total[0] == calls_24 + rows["EXP-0034"][0],
              abs(total[4] - (usd_24 + rows["EXP-0034"][4])) <= 0.01 + 1e-9,
              names == sorted(CYCLE1) + ["EXP-0024", "EXP-0034", "total", "smoke"],
              {k: (r[0], r[4]) for k, r in rows.items() if k in CYCLE1} == CYCLE1,
              all(r[1] == 0 for r in rows.values()),
              (smoke[0], smoke[4]) == (7, 0.09),
              [sum(rows[k][i] for k in CYCLE1 if k in rows) for i in range(4)] == cycle1,
              text.split("\n", 1)[0].split() == ["experiment", "calls", "errors", "input", "tok", "output",
                                                  "tok", "USD"]]
    return all(checks)


def reject_lines_hold(text: str) -> bool:
    """EXP-0027/mutations' reject section names the committed conformance file's rejects, in its
    order, and says each did not load (W2: these 54 lines were unlinked). The registry's count ties
    the 54 to EXP-0029 line 312; this ties the names to the file."""
    data = json.loads((ROOT / rp.CONFORMANCE).read_text(encoding="utf-8"))
    section = text.split("== reject reasons\n", 1)[-1].split("== planted faults\n", 1)[0]
    names = [line.split(": loaded=False: ", 1)[0] if ": loaded=False: " in line else None
             for line in section.splitlines()]
    return "== reject reasons\n" in text and names == [r["name"] for r in data["rejects"]]


def planted_rows_hold(text: str) -> bool:
    """EXP-0027/mutations' planted-fault section has one line for each row of EXP-0027's table
    (its lines 126 to 132), so no fault can be added or repeated unseen (the fifth review's F2: an
    8th planted fault, or a repeated row, passed the links)."""
    table = [x for x in _record_lines(rp.REC[27], 126, 132) if x.startswith("| ")]
    section = text.split("== planted faults\n", 1)
    return len(section) == 2 and len(table) > 0 and len(section[1].strip("\n").split("\n")) == len(table)


def writer_names_missing(data: dict) -> list[str]:
    """The names of the cases and rejects that EXP-0028's and EXP-0029's case writers define and
    that ``data`` lacks. Each writer adds exactly those (exp_0028_cases lines 219 to 227,
    exp_0029_cases lines 112 to 120) and prints them as "added", so the captures' "added": [] follows
    from this list being empty for the committed file (W3: it was cited only to ADR-0005 line 540)."""
    from research.experiments import exp_0028_cases as w28, exp_0029_cases as w29
    have = {c["name"] for c in data["cases"] + data["rejects"] + data["accepts"]}
    defined = [c["name"] for c in (w28.CASE, w28.CASE_INTENT, *w28.REJECTS, w29.CASE, w29.CASE_NOT_FOLLOWED,
                                   *w29.REJECTS)]
    return [n for n in defined if n not in have]


class RegistryTest(unittest.TestCase):
    def test_names_unique_and_records_exist(self):
        names = [c.name for c in rp.CASES]
        self.assertEqual(len(names), len(set(names)))
        for c in rp.CASES:
            self.assertTrue((ROOT / c.record).is_file(), c.record)

    def test_drivers_exist(self):
        for c in rp.CASES:
            self.assertIsNotNone(importlib.util.find_spec(c.module), c.module)
            self.assertTrue((ROOT / c.driver_file()).is_file(), c.driver_file())

    def test_committed_files_exist(self):
        for c in rp.CASES:
            self.assertTrue(c.stdout or c.out, c.name)
            for rel in c.committed():
                self.assertTrue((ROOT / rel).is_file(), f"{c.name}: {rel}")

    def test_every_capture_belongs_to_one_case(self):
        files = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / rp.EXPECTED_DIR).glob("*"))
        self.assertEqual(files, sorted(c.stdout for c in captures()))

    def test_every_capture_is_linked_to_its_record(self):  # V1
        for c in captures():
            self.assertTrue(c.quotes or c.facts or c.counts, f"{c.name} has no quote, fact or count")

    def test_output_files_go_to_a_temporary_path(self):
        """A file-writing flag always takes OUT, so no case can overwrite a committed file."""
        for c in rp.CASES:
            for flag, value in zip(c.args, c.args[1:]):
                if flag in ("--out", "--json"):
                    self.assertEqual(value, rp.OUT, f"{c.name}: {flag} {value}")
            self.assertEqual(rp.OUT in c.args, bool(c.out), c.name)

    def test_harness_imports_no_driver(self):
        for path in (ROOT / "research" / "reproduce").glob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                mods = []
                if isinstance(node, ast.Import):
                    mods = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom):
                    mods = [node.module or ""] + [f"{node.module}.{a.name}" for a in node.names]
                for m in mods:
                    self.assertFalse(m.startswith(("research.experiments", "research.review", "tbs")),
                                     f"{path.name} imports {m}")

    def test_inputs_hold_imported_modules_and_cited_records(self):  # W7
        memo: dict[str, set[str]] = {}
        for c in rp.CASES:
            found = rp.inputs(c, ROOT, memo)
            links = [link[0] for link in (*c.quotes, *c.facts, *c.counts)]
            for rel in (*c.committed(), c.driver_file(), c.record, *links, "research/__init__.py"):
                self.assertIn(rel, found, c.name)
            for rel in found:
                self.assertTrue((ROOT / rel).is_file(), f"{c.name}: {rel}")
        def inputs_of(name):
            (case,) = rp.select([name])
            return rp.inputs(case)
        self.assertIn("research/review/render_batch_v3.py", inputs_of("EXP-0041/rev7"))  # the review's example
        self.assertIn("tbs/candidates/render02_values_0_2.py", inputs_of("EXP-0041/rev7"))  # a string constant
        self.assertIn("research/benchmarks/checker_v2_0_1.py", inputs_of("EXP-0030/0.1"))  # an argument
        self.assertIn("research/benchmarks/checker_v2.py", inputs_of("EXP-0030/0.2"))  # an argparse default
        self.assertIn("research/review/batches/REV-0002-checker-v2-0.2.json", inputs_of("EXP-0035/batch"))
        self.assertIn(rp.ADR5, inputs_of("EXP-0028/cases"))  # cited by a fact
        self.assertNotIn("research/reproduce/__init__.py", inputs_of("EXP-0033"))  # added by uncommitted

    def test_unreproducible_cases_say_why(self):  # V6
        (c,) = rp.select(["EXP-0031/results"])
        self.assertIn("session 35's handoff", c.unreproducible)
        self.assertEqual(rp.run_case(c).status, rp.UNREPRODUCIBLE)

    def test_select(self):
        self.assertEqual([c.name for c in rp.select(["EXP-0029"])],
                         ["EXP-0029/mutations", "EXP-0029/sweep", "EXP-0029/cases"])
        self.assertEqual([c.name for c in rp.select(["EXP-0025"])], ["EXP-0025"])
        self.assertEqual(len(rp.select([])), len(rp.CASES))
        with self.assertRaises(SystemExit):
            rp.select(["EXP-9999"])
        with self.assertRaises(SystemExit):
            rp.select(["EXP-002"])  # a prefix must end at a '/'


class CaptureLinkTest(unittest.TestCase):
    """Each capture holds what its record quotes or states (ADR-0005, Review, item 5)."""

    def test_quotes(self):
        n = 0
        for c in rp.CASES:
            for record, first, last, elide in c.quotes:
                quoted = rp.mask("\n".join(_record_lines(record, first, last)), c.masks).split("\n")
                output = rp.mask((ROOT / c.stdout).read_text(encoding="utf-8"), c.masks).split("\n")
                self.assertTrue(quote_found(quoted, output, elide), f"{c.name}: {record} lines {first}-{last}")
                n += 1
        self.assertGreaterEqual(n, 12)

    def test_facts(self):  # V2
        n = 0
        for c in rp.CASES:
            if not c.facts:
                continue
            output = (ROOT / c.stdout).read_text(encoding="utf-8")
            for record, line, witness, pattern in c.facts:
                text = (ROOT / record).read_text(encoding="utf-8").split("\n")[line - 1]
                self.assertIn(witness, text, f"{c.name}: {record} line {line} does not state {witness!r}")
                m = re.search(pattern, output)
                self.assertIsNotNone(m, f"{c.name}: {pattern!r} ({record} line {line})")
                self.assertTrue(numbers_hold(witness, m.group(0)), f"{c.name}: {witness!r} vs {m.group(0)[:80]!r}")
                n += 1
        self.assertGreaterEqual(n, 30)

    def test_numbers_are_whole(self):  # W8
        case = rp.Case("w8", rp.REC[29], "research.x", stdout="x",
                       facts=((rp.REC[29], 95, "nearest-scope check disabled, 2 mismatch",
                               r"shared cases [\d.]+ mismatches"),))
        self.assertTrue(links_hold(case, "shared cases 2 mismatches\n"))
        self.assertFalse(links_hold(case, "shared cases 12 mismatches\n"))  # "2" occurs in "12"
        self.assertFalse(links_hold(case, "shared cases 2.5 mismatches\n"))
        self.assertEqual(NUMBER.findall('"rejects": 54, "x": 1,176,160 and 2.07.'), ["54", "1,176,160", "2.07"])

    def test_number_free_facts_are_pinned(self):  # W4
        free = {(c.name, record, line) for c in rp.CASES for record, line, witness, _ in c.facts
                if not NUMBER.findall(witness)}
        self.assertEqual(free, set(NUMBER_FREE_FACTS))

    def test_line_108_total(self):  # W4: "all 20 EXP-0024 packets load" (EXP-0029 line 108)
        (case,) = rp.select(["EXP-0028/mutations"])
        (fact,) = [f for f in case.facts if f[:2] == (rp.REC[29], 108)]
        total = re.search(r"all (\d+) EXP-0024 packets load", _record_lines(rp.REC[29], 108, 108)[0])
        m = re.search(fact[3], (ROOT / case.stdout).read_text(encoding="utf-8"))
        arms = re.findall(r"packets (\d+) load (\d+)\b", m.group(0))
        self.assertEqual(len(arms), 4)
        self.assertTrue(all(a == b for a, b in arms), arms)
        self.assertEqual(sum(int(a) for a, _ in arms), int(total.group(1)))

    def test_case_writers_count_the_conformance_file(self):  # W3
        """The case writers' counts are cited to EXP-0029 line 312, which reports another driver's
        run; both count the committed conformance file, so tie the captures and the line to it."""
        data = json.loads((ROOT / rp.CONFORMANCE).read_text(encoding="utf-8"))
        counts = {k: len(data[k]) for k in ("cases", "rejects", "accepts")}
        for name in ("EXP-0028/cases", "EXP-0029/cases"):
            (case,) = rp.select([name])
            got = json.loads((ROOT / case.stdout).read_text(encoding="utf-8"))
            self.assertEqual(got, {"added": [], **counts}, name)
        line = _record_lines(rp.REC[29], 312, 312)[0]
        self.assertIn(f"{counts['cases']} cases, {counts['rejects']} rejects, {counts['accepts']} accepts", line)

    def test_case_writers_add_nothing(self):  # W3: "added": [] follows from the writers' code and the file
        data = json.loads((ROOT / rp.CONFORMANCE).read_text(encoding="utf-8"))
        self.assertEqual(writer_names_missing(data), [])
        for name in ("EXP-0028/cases", "EXP-0029/cases"):
            (case,) = rp.select([name])
            self.assertEqual(json.loads((ROOT / case.stdout).read_text(encoding="utf-8"))["added"], [], name)
        # a file without one of a writer's rejects: that writer would add it, and the check says so
        from research.experiments import exp_0028_cases as w28
        dropped = w28.REJECTS[0]["name"]
        less = dict(data, rejects=[r for r in data["rejects"] if r["name"] != dropped])
        self.assertEqual(len(less["rejects"]), len(data["rejects"]) - 1)
        self.assertEqual(writer_names_missing(less), [dropped])

    def test_call_costs_follow_from_the_records(self):  # W1: the second and third reviews' probes fail
        (case,) = rp.select(["call-costs"])
        text = (ROOT / case.stdout).read_text(encoding="utf-8")
        self.assertTrue(call_costs_hold(text))
        for old, new in (("EXP-0003      108", "EXP-0003      999"),        # a row's calls
                         ("     27.53\n", "     99.99\n"),                  # the total's dollars
                         ("  159,772  ", "  159,773  "),                    # a row's input tokens
                         ("29,040      1.20\n", "29,040      9.20\n"),      # a row's dollars
                         ("total       2,124", "total       2,125"),       # the total's calls
                         # the fifth review's probes that passed the sums: a cent within the rounding
                         # margin, a renamed row, the smoke row, and an error in a row and the total
                         ("29,040      1.20\n", "29,040      1.25\n"),
                         ("\nEXP-0013 ", "\nEXP-0012 "),
                         ("smoke           7 ", "smoke          70 "),
                         ("EXP-0003      108      0", "EXP-0003      108      1")):
            self.assertEqual(text.count(old), 1, old)
            self.assertFalse(call_costs_hold(text.replace(old, new)), old)
        lines = text.split("\n")
        i, j = lines.index(next(x for x in lines if x.startswith("EXP-0009 "))), \
            lines.index(next(x for x in lines if x.startswith("EXP-0010 ")))
        swapped = lines[:]
        swapped[i], swapped[j] = lines[j], lines[i]
        doubled = lines[:i + 1] + [lines[i]] + lines[i + 1:]
        def both(*pairs):  # several changes at once, each of a text that occurs once
            out = text
            for old, new in pairs:
                self.assertEqual(text.count(old), 1, old)
                out = out.replace(old, new)
            return out
        for wrong in ("\n".join(swapped), "\n".join(doubled),                # two rows swapped; a row twice
                      # an error in a row, with the total kept consistent
                      both(("EXP-0003      108      0", "EXP-0003      108      1"),
                           ("total       2,124      0", "total       2,124      1")),
                      # an early row's input tokens, with the total kept consistent (only CYCLE_01.md
                      # line 144 states them)
                      both(("  159,772  ", "  159,773  "), ("    9,337,262  ", "    9,337,263  ")),
                      # EXP-0024's calls, with the total kept consistent (only EXP-0024 line 1275
                      # states the sum through EXP-0024: the fifth review's F5)
                      both(("EXP-0024      225", "EXP-0024      226"), ("total       2,124", "total       2,125")),
                      text.split("\n", 1)[1]):                                # the header removed
            self.assertNotEqual(wrong, text)
            self.assertFalse(call_costs_hold(wrong))

    def test_reject_lines_name_the_conformance_rejects(self):  # W2: the 54 reject lines
        (case,) = rp.select(["EXP-0027/mutations"])
        text = (ROOT / case.stdout).read_text(encoding="utf-8")
        self.assertTrue(reject_lines_hold(text))
        rejects = json.loads((ROOT / rp.CONFORMANCE).read_text(encoding="utf-8"))["rejects"]
        first, second = rejects[0]["name"], rejects[1]["name"]
        swapped = (text.replace(f"\n{first}: ", "\n@: ", 1).replace(f"\n{second}: ", f"\n{first}: ", 1)
                   .replace("\n@: ", f"\n{second}: ", 1))
        for wrong in (text.replace(": loaded=False: ", ": loaded=True: ", 1),          # one reject loads
                      swapped,                                                        # two names swapped
                      re.sub(r"\n[^\n]*: loaded=False: [^\n]*", "", text, count=1),  # one reject dropped
                      text.replace("== reject reasons\n", "", 1)):                    # F8: the header dropped
            self.assertNotEqual(wrong, text)
            self.assertFalse(reject_lines_hold(wrong))

    def test_planted_rows_follow_the_record_table(self):  # F2 (fifth review)
        (case,) = rp.select(["EXP-0027/mutations"])
        text = (ROOT / case.stdout).read_text(encoding="utf-8")
        self.assertTrue(planted_rows_hold(text))
        last = text.rstrip("\n").split("\n")[-1]
        for wrong in (text + "code: an eighth fault: 1 mismatches; first: []\n",  # a fault added
                      text + last + "\n",                                      # a row repeated
                      text.replace(last + "\n", "")):                           # a row dropped
            self.assertFalse(planted_rows_hold(wrong))

    def test_unreproducible_figure_has_a_file(self):  # W12
        (case,) = rp.select(["EXP-0031/results"])
        rerun = json.loads((ROOT / rp.EXP31_RERUN).read_text(encoding="utf-8"))
        registered = json.loads((ROOT / case.out).read_text(encoding="utf-8"))
        self.assertEqual((rerun["cycle"], rerun["sessions"]), (2, list(range(25, 36))))
        self.assertEqual(registered["sessions"], rerun["sessions"])
        self.assertIn(f"matched_sender_ratio_median {rerun['extras']['matched_sender_ratio_median']}",
                      case.unreproducible)
        self.assertIn(f"registered {registered['extras']['matched_sender_ratio_median']}", case.unreproducible)
        self.assertIn(rp.EXP31_RERUN, case.unreproducible)
        senders = [m["sender"] for m in rerun["matched_sender"]]
        self.assertEqual([m["sender"] for m in registered["matched_sender"]], senders + [35])  # 35's pair dropped

    def test_line_108_pins_no_budget(self):  # V12, which had no test (W15): line 108 states no budget
        (case,) = rp.select(["EXP-0028/mutations"])
        text = (ROOT / case.stdout).read_text(encoding="utf-8")
        self.assertEqual(text.count("with a budget 0"), 4)
        self.assertTrue(links_hold(case, text.replace("with a budget 0", "with a budget 3")))

    def test_counts(self):  # W11
        n = 0
        for c in rp.CASES:
            if not c.counts:
                continue
            output = (ROOT / c.stdout).read_text(encoding="utf-8")
            for record, line, witness, pattern, count in c.counts:
                text = (ROOT / record).read_text(encoding="utf-8").split("\n")[line - 1]
                self.assertIn(witness, text, f"{c.name}: {record} line {line} does not state {witness!r}")
                self.assertIn(str(count), NUMBER.findall(witness), f"{c.name}: {witness!r} does not state {count}")
                self.assertEqual(len(re.findall(pattern, output)), count, f"{c.name}: {pattern!r}")
                n += 1
        self.assertGreaterEqual(n, 1)

    def test_wrong_captures_fail_the_links(self):  # W11: the second review's probe P5, made to fail
        def changed(name, old, new, count=1):
            (case,) = rp.select([name])
            text = (ROOT / case.stdout).read_text(encoding="utf-8")
            self.assertIn(old, text)
            return case, text.replace(old, new, count)
        wrong = [changed("EXP-0031/mutations", '"killed": true', '"killed": false'),
                 # W4: no load_error field in any mutant row (line 250's absence check alone passes it)
                 changed("EXP-0031/mutations", '"load_error": null,\n', "", -1),
                 # a 47th "killed": true, outside a mutant row: only the first count catches it
                 changed("EXP-0031/mutations", '"name": "near ratio 0.99",', '"name": "near ratio 0.99", "killed": true,'),
                 # W11 (third review): a killed row that says it was not applied
                 changed("EXP-0031/mutations", '"applied": true,', '"applied": false,'),
                 changed("EXP-0027/conformance", '"rejected": 54', '"rejected": 50'),
                 changed("EXP-0027/conformance", '"round_trips": 17', '"round_trips": 0'),
                 changed("EXP-0027/conformance", '"accepted": 2', '"accepted": 1'),
                 # W11 (third review) and W2 (session 60): EXP-0027/mutations' rows at 4 and 1, and
                 # a reject that loads
                 changed("EXP-0027/mutations", "(pre-draft-5 behaviour): 4 mismatches",
                         "(pre-draft-5 behaviour): 0 mismatches"),
                 changed("EXP-0027/mutations", "override dropped: 1 mismatches", "override dropped: 0 mismatches"),
                 changed("EXP-0027/mutations", ": loaded=False: ", ": loaded=True: ")]
        (c31,) = rp.select(["EXP-0031/mutations"])
        wrong.append((c31, '"killed": "36/36" "killed": "10/10"'))  # only the two summary strings
        # Q5 (fourth review): every killed row with 0 failures and 0 errors, which exp_0031_mutations
        # line 145 cannot write ("killed": fails + errors > 0)
        text31 = (ROOT / c31.stdout).read_text(encoding="utf-8")
        zeroed = re.sub(r'("applied": true,\n +"failures": )\d+(,\n +"errors": )\d+', r"\g<1>0\g<2>0", text31)
        self.assertNotEqual(zeroed, text31)
        wrong.append((c31, zeroed))
        for case, text in wrong:
            self.assertFalse(links_hold(case, text), f"{case.name}: a wrong capture passes its links")
        for case in captures():
            self.assertTrue(links_hold(case, (ROOT / case.stdout).read_text(encoding="utf-8")), case.name)

    def test_counts_that_follow_from_the_code(self):  # W11 (third review): the probes that still passed
        (conf_case,) = rp.select(["EXP-0027/conformance"])
        (mut_case,) = rp.select(["EXP-0031/mutations"])
        conf = (ROOT / conf_case.stdout).read_text(encoding="utf-8")
        mut = (ROOT / mut_case.stdout).read_text(encoding="utf-8")
        self.assertTrue(conformance_holds(conf))
        self.assertTrue(baselines_clean(mut))
        for old, new in (('"pinned_equal": 17', '"pinned_equal": 0'), ('"rehashed": 32', '"rehashed": 0'),
                         ('"canonical_checked": 1', '"canonical_checked": 0'),
                         ('"pinned_missing": 0', '"pinned_missing": 1')):
            self.assertIn(old, conf)
            self.assertFalse(conformance_holds(conf.replace(old, new)), old)
        self.assertLess(mut.index('"failures": 0,'), mut.index('"mutations"'))  # the first baseline's
        self.assertFalse(baselines_clean(mut.replace('"failures": 0,', '"failures": 5,', 1)))
        self.assertFalse(baselines_clean(mut.replace('"load_error": null\n', '"load_error": "boom"\n', 1)))

    def test_elision_only_where_the_record_elides(self):  # V10
        elided = {(c.name, rec, a, b) for c in rp.CASES for rec, a, b, elide in c.quotes if elide}
        self.assertEqual(elided, {("EXP-0028/defect-rate", rp.REC[28], 281, 283)})

    def test_a_wrong_citation_fails(self):
        """The fact check rejects a witness that is not on the cited line (V2's probe)."""
        text = (ROOT / rp.REC[31]).read_text(encoding="utf-8").split("\n")[0]
        self.assertNotIn("runs 36 standing and 10 stale-check", text)

    def test_quote_matcher(self):
        out = ["a", "closure: {'packets': 292, 'x': 1, 'refused': 8}", "b"]
        self.assertTrue(quote_found(["closure: {'packets': 292, ..., 'refused': 8}"], out, elide=True))
        self.assertFalse(quote_found(["closure: {'packets': 292, ..., 'refused': 8}"], out))  # V10
        self.assertTrue(quote_found(["a", "closure: {'packets': 292, ..., 'refused': 8}", "b"], out, True))
        self.assertFalse(quote_found(["closure: {'packets': 291, ..., 'refused': 8}"], out, True))
        self.assertFalse(quote_found(["b", "a"], out))
        self.assertFalse(_line_matches("ab...ba", "aba", True))  # the two parts may not overlap
        self.assertTrue(quote_found(["x ...'sha'... y"], ["x ...'sha'... y"]))  # a literal '...'


class MaskTest(unittest.TestCase):  # V3
    PAIRS = {  # mask: (line, the same line with the run-time field changed, with another field changed)
        "GENERATOR_TIME": ("generator: 400 workspaces, 2331 concepts, 7094 entries, 0.344 s",
                           "generator: 400 workspaces, 2331 concepts, 7094 entries, 0.337 s",
                           "generator: 400 workspaces, 2331 concepts, 9999 entries, 0.344 s"),
        "WROTE_PATH": ("wrote research/experiments/EXP-0026/results.json", "wrote /tmp/x/out",
                       "wrote research/experiments/EXP-0026/results.json extra"),
        "SCORED_AT": (' "scored_at": "2026-11-04T07:43:32Z",', ' "scored_at": "2026-11-04T11:06:18Z",',
                      ' "scored_by": "2026-11-04T07:43:32Z",'),
        "ITEM_SECONDS": ('   "seconds": 0.0001,', '   "seconds": 0.0002,', '   "minutes": 0.0001,'),
        "SOURCES_HEAD": ('  "head": "eb89356ca6e90c8996b2fd2dabb623b5966b11e1",',
                         '  "head": "f9aab3f741e59816d6bc86be2251ff310820bf3d",',
                         '  "head": "eb89356ca6e90c8996b2fd2dabb623b5966b11e1", "x": 1'),
        "SOURCES_LEDGER": ('  "ledger": "' + "a" * 64 + '",', '  "ledger": "' + "b" * 64 + '",',
                           '   "ledger": "' + "a" * 64 + '",'),
    }

    def test_each_mask_hides_its_field_and_nothing_else(self):
        for name, (line, field_changed, other_changed) in self.PAIRS.items():
            m = getattr(rp, name)
            with self.subTest(mask=name):
                self.assertNotEqual(rp.mask(line, (m,)), line)
                self.assertEqual(rp.mask(line, (m,)), rp.mask(field_changed, (m,)))
                self.assertNotEqual(rp.mask(line, (m,)), rp.mask(other_changed, (m,)))

    CHANGED_LINES = {("EXP-0023", "stdout"): 1, ("EXP-0026", "stdout"): 1, ("EXP-0035/batch", "out"): 61,
                     ("EXP-0031/standing", "out"): 2, ("EXP-0031/stale-check", "out"): 2,
                     ("EXP-0031/ledger-check", "out"): 1,
                     # session 51: EXP-0031's instrument on Cycle 3; the same two lines (head and
                     # ledger), and the ledger check has no head
                     ("EXP-0043/standing", "out"): 2, ("EXP-0043/stale-check", "out"): 2,
                     ("EXP-0043/ledger-check", "out"): 1}

    def test_masks_change_only_the_pinned_lines(self):
        """A broader mask changes more lines of the committed output, and fails here."""
        seen = {}
        for c in rp.CASES:
            for kind, masks, rel in (("stdout", c.masks, c.stdout), ("out", c.out_masks, c.out)):
                if masks:
                    text = (ROOT / rel).read_text(encoding="utf-8")
                    changed = sum(a != b for a, b in zip(text.split("\n"), rp.mask(text, masks).split("\n")))
                    seen[(c.name, kind)] = changed
        self.assertEqual(seen, self.CHANGED_LINES)


FAKE = '''
import argparse, pathlib, sys, time
ap = argparse.ArgumentParser()
ap.add_argument("--say", default="hello")
ap.add_argument("--out")
ap.add_argument("--exit", type=int, default=0)
ap.add_argument("--sleep", type=float, default=0)
ap.add_argument("--rewrite")
ap.add_argument("--rewrite-with", default="same")
ap.add_argument("--bytes", action="store_true")
ap.add_argument("--delete")
ap.add_argument("--read-in")  # a folder: its data.json is read by a path the driver builds (R1)
ap.add_argument("--child")  # a file that a child Python process reads (R1)
ap.add_argument("--import-prefix")  # imports PREFIX + "dyn", a name its source does not show (R1)
ap.add_argument("--try-read")  # a file read if it exists, with a fallback when it does not (Q6)
ap.add_argument("--write-in")  # a folder: its out.txt is only written, by a path the driver builds (Q3)
ap.add_argument("--link")  # a symbolic link made at this path, to --link-to (F3)
ap.add_argument("--link-to")
ap.add_argument("--mkdir")  # an empty folder made at this path (F3)
a = ap.parse_args()
if a.link:
    import os
    os.symlink(a.link_to, a.link)
if a.mkdir:
    pathlib.Path(a.mkdir).mkdir()
if a.read_in:
    pathlib.Path(a.read_in, "data.json").read_text(encoding="utf-8")
if a.write_in:
    pathlib.Path(a.write_in, "out.txt").write_text("x\\n", encoding="utf-8")
if a.try_read:
    try:
        pathlib.Path(a.try_read).read_text(encoding="utf-8")
    except FileNotFoundError:
        pass
if a.child:
    import subprocess
    subprocess.run([sys.executable, "-c", "import sys; open(sys.argv[1]).read()", a.child], check=True)
if a.import_prefix:
    import importlib
    importlib.import_module(a.import_prefix + "dyn")
time.sleep(a.sleep)
if a.bytes:
    sys.stdout.buffer.write(b"\\xff\\n")
else:
    print(a.say)
if a.out:
    pathlib.Path(a.out).write_text("result " + a.say + "\\n", encoding="utf-8")
if a.rewrite:
    p = pathlib.Path(a.rewrite)
    if a.rewrite_with != "same":
        p.write_text(a.rewrite_with, encoding="utf-8")
    else:
        p.write_text(p.read_text(encoding="utf-8"), encoding="utf-8")
if a.delete:
    pathlib.Path(a.delete).unlink()
sys.exit(a.exit)
'''


class RunCaseTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "research").mkdir()
        (self.root / "research" / "__init__.py").write_text("", encoding="utf-8")
        (self.root / "research" / "fakedrv.py").write_text(FAKE, encoding="utf-8")
        (self.root / "docs").mkdir()
        (self.root / "docs" / "tracked.txt").write_text("tracked\n", encoding="utf-8")
        (self.root / "want.txt").write_text("hello\n", encoding="utf-8")
        (self.root / "want_out.txt").write_text("result hello\n", encoding="utf-8")

    def tearDown(self):
        self._tmp.cleanup()

    def case(self, *args, **kw):
        kw.setdefault("stdout", "want.txt")
        return rp.Case("fake", "want.txt", "research.fakedrv", tuple(args), **kw)

    def run_(self, case, local=False):
        return rp.run_case(case, root=self.root, local=local)

    def test_match_and_differs_on_stdout(self):
        self.assertEqual(self.run_(self.case()).status, rp.MATCH)
        r = self.run_(self.case("--say", "goodbye"))
        self.assertEqual(r.status, rp.DIFFERS)
        self.assertIn("line 1", r.detail)

    def test_masks_apply_to_both_sides(self):
        c = self.case("--say", "hullo", masks=((r"h.llo", "H"),))
        self.assertEqual(self.run_(c).status, rp.MATCH)

    def test_output_file(self):
        c = self.case("--out", rp.OUT, out="want_out.txt")
        self.assertEqual(self.run_(c).status, rp.MATCH)
        (self.root / "want_out.txt").write_text("result other\n", encoding="utf-8")
        r = self.run_(c)
        self.assertEqual(r.status, rp.DIFFERS)
        self.assertIn("want_out.txt", r.detail)
        masked = self.case("--out", rp.OUT, out="want_out.txt", out_masks=((r"result \w+", "R"),))
        self.assertEqual(self.run_(masked).status, rp.MATCH)

    def test_output_file_not_written(self):
        r = self.run_(self.case(out="want_out.txt"))  # no OUT in args: the driver writes nothing
        self.assertEqual(r.status, rp.DIFFERS)
        self.assertIn("no output file", r.detail)

    def test_a_driver_that_rewrites_its_committed_output_differs(self):  # V4
        c = self.case("--say", "forged", "--rewrite", "want.txt", "--rewrite-with", "forged\n")
        r = self.run_(c)
        self.assertEqual(r.status, rp.DIFFERS)
        self.assertIn("changed the committed file want.txt", r.detail)

    def _tree_checks(self):
        tracked = self.root / "docs" / "tracked.txt"
        r = self.run_(self.case("--rewrite", "docs/tracked.txt", "--rewrite-with", "changed\n"))
        self.assertEqual(r.status, rp.DIFFERS)
        self.assertIn("the tree changed while the driver ran: docs/tracked.txt (changed)", r.detail)
        tracked.write_text("tracked\n", encoding="utf-8")
        r = self.run_(self.case("--rewrite", "docs/new.txt", "--rewrite-with", "new\n"))
        self.assertEqual(r.status, rp.DIFFERS)
        self.assertIn("docs/new.txt (added)", r.detail)
        (self.root / "docs" / "new.txt").unlink()
        r = self.run_(self.case("--delete", "docs/tracked.txt"))
        self.assertEqual(r.status, rp.DIFFERS)
        self.assertIn("docs/tracked.txt (deleted)", r.detail)
        tracked.write_text("tracked\n", encoding="utf-8")
        r = self.run_(self.case("--exit", "3", "--rewrite", "docs/tracked.txt", "--rewrite-with", "x"))
        self.assertEqual(r.status, rp.ERROR)
        self.assertIn("docs/tracked.txt (changed)", r.detail)
        tracked.write_text("tracked\n", encoding="utf-8")
        self.assertEqual(self.run_(self.case("--rewrite", "docs/tracked.txt")).status, rp.MATCH)  # same bytes
        self.assertEqual(self.run_(self.case()).status, rp.MATCH)

    def test_a_driver_that_changes_another_file_differs(self):  # W5, without git: every file is checked
        self._tree_checks()

    def test_a_driver_that_changes_another_file_differs_with_git(self):  # W5: tracked and unignored files
        import subprocess
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        (self.root / ".gitignore").write_text("scratch/\n", encoding="utf-8")
        subprocess.run(["git", "add", "-A"], cwd=self.root, check=True)
        self.assertIn("docs/tracked.txt", rp.tree_files(self.root))
        self._tree_checks()
        (self.root / "scratch").mkdir()
        r = self.run_(self.case("--rewrite", "scratch/x.txt", "--rewrite-with", "ignored\n"))
        self.assertEqual(r.status, rp.MATCH)  # git ignores scratch/, as it ignores orchestrator/state/
        self.assertNotIn("scratch/x.txt", rp.tree_files(self.root))

    def test_tree_changes(self):
        self.assertEqual(rp.tree_changes({"a": "1"}, {"a": "1"}), [])
        self.assertEqual(rp.tree_changes({"a": "1"}, {"a": "2"}, skip=("a",)), [])
        many = rp.tree_changes({}, {f"f{i}": "1" for i in range(7)})
        self.assertEqual(many, ["the tree changed while the driver ran: f0 (added), f1 (added), f2 (added), "
                                "f3 (added), f4 (added) and 2 more"])
        self.assertEqual(rp.tree_changes({"a": "1"}, {"a": "missing"}),
                         ["the tree changed while the driver ran: a (deleted)"])

    def test_exit_status_and_timeout(self):
        r = self.run_(self.case("--exit", "3"))
        self.assertEqual(r.status, rp.ERROR)
        self.assertIn("exit 3", r.detail)
        self.assertEqual(self.run_(self.case("--exit", "3", exit_code=3)).status, rp.MATCH)
        r = self.run_(self.case("--sleep", "5", timeout=1))
        self.assertEqual(r.status, rp.ERROR)
        self.assertIn("timed out", r.detail)

    def test_needs_local_is_not_run_without_local(self):
        c = rp.Case("fake", "want.txt", "research.no_such_module", stdout="want.txt", needs_local=True)
        self.assertEqual(self.run_(c).status, rp.LOCAL)
        self.assertEqual(self.run_(c, local=True).status, rp.ERROR)  # it ran
        self.assertEqual(self.run_(self.case(needs_local=True), local=True).status, rp.MATCH)

    def test_missing_expected_file(self):
        r = self.run_(self.case(stdout="nope.txt"))
        self.assertEqual((r.status, r.detail), (rp.MISSING, "nope.txt"))
        r = self.run_(self.case(stdout="nope.txt", needs_local=True))  # V5: missing comes first
        self.assertEqual(r.status, rp.MISSING)
        self.assertIn(rp.MISSING, rp.FAILING)

    def test_unreproducible_is_not_run(self):
        c = rp.Case("fake", "want.txt", "research.no_such_module", stdout="want.txt", unreproducible="lost")
        self.assertEqual((self.run_(c).status, self.run_(c).detail), (rp.UNREPRODUCIBLE, "lost"))
        self.assertNotIn(rp.UNREPRODUCIBLE, rp.FAILING)

    def test_unreproducible_with_a_missing_file_is_missing(self):  # W9
        c = rp.Case("fake", "want.txt", "research.no_such_module", stdout="nope.txt", unreproducible="lost",
                    needs_local=True)
        self.assertEqual((self.run_(c).status, self.run_(c).detail), (rp.MISSING, "nope.txt"))
        self.assertEqual(self.run_(c, local=True).status, rp.MISSING)

    def test_invalid_utf8_is_not_replaced(self):  # V14
        (self.root / "bin.txt").write_bytes(b"\xfe\n")
        r = self.run_(self.case("--bytes", stdout="bin.txt", masks=((r"zzz", "z"),)))
        self.assertEqual(r.status, rp.DIFFERS)  # with "replace", b"\xff" and b"\xfe" compared equal
        (self.root / "bin.txt").write_bytes(b"\xff\n")
        self.assertEqual(self.run_(self.case("--bytes", stdout="bin.txt", masks=((r"zzz", "z"),))).status, rp.MATCH)

    def test_sandbox_keeps_the_tree(self):
        tracked = self.root / "docs" / "tracked.txt"
        same = self.case("--rewrite", "docs/tracked.txt", sandbox=("docs/tracked.txt",))
        self.assertEqual(self.run_(same).status, rp.MATCH)
        other = self.case("--rewrite", "docs/tracked.txt", "--rewrite-with", "changed",
                          sandbox=("docs/tracked.txt",))
        r = self.run_(other)
        self.assertEqual(r.status, rp.DIFFERS)
        self.assertIn("docs/tracked.txt", r.detail)
        self.assertEqual(tracked.read_text(encoding="utf-8"), "tracked\n")

    def test_a_sandboxed_driver_may_not_change_other_files_of_its_copy(self):  # R4 (session 59)
        (self.root / "docs" / "other.txt").write_text("other\n", encoding="utf-8")
        for args, kind in ((("--rewrite", "docs/other.txt", "--rewrite-with", "changed\n"), "changed"),
                           (("--delete", "docs/other.txt"), "deleted"),
                           (("--rewrite", "docs/new.txt", "--rewrite-with", "new\n"), "added")):
            r = self.run_(self.case(*args, sandbox=("docs/tracked.txt",)))
            self.assertEqual(r.status, rp.DIFFERS, args)
            self.assertIn("the driver changed other files of its copy", r.detail)
            self.assertIn(f"({kind})", r.detail)
        self.assertEqual((self.root / "docs" / "other.txt").read_text(encoding="utf-8"), "other\n")  # in a copy
        self.assertFalse((self.root / "docs" / "new.txt").exists())
        self.assertEqual(self.run_(self.case(sandbox=("docs/tracked.txt",))).status, rp.MATCH)
        cap = f"{rp.EXPECTED_DIR}/fake.txt"
        self.assertIn("not captured", rp.capture(self.case("--delete", "docs/other.txt", stdout=cap,
                                                           sandbox=("docs/tracked.txt",)), root=self.root))
        self.assertFalse((self.root / cap).exists())

    def test_links_and_empty_folders_in_the_copy_are_seen(self):  # F3 (fifth review)
        """A dangling link no longer stops the run, and a new link to a folder or a new empty
        folder in the copy makes the case differ, as a changed file does."""
        for args, rel in ((("--link", "docs/dangling", "--link-to", "nowhere"), "docs/dangling"),
                          (("--link", "docs/dirlink", "--link-to", "."), "docs/dirlink"),
                          (("--mkdir", "docs/emptydir"), "docs/emptydir/")):
            r = self.run_(self.case(*args, sandbox=("docs/tracked.txt",)))
            self.assertEqual(r.status, rp.DIFFERS, args)
            self.assertIn(f"the driver changed other files of its copy: {rel} (added)", r.detail)
        self.assertFalse(os.path.lexists(self.root / "docs" / "dangling"))  # it ran in a copy
        self.assertEqual(self.run_(self.case(sandbox=("docs/tracked.txt",))).status, rp.MATCH)

    def test_capture_never_overwrites_without_force(self):
        c = self.case("--say", "captured", stdout=f"{rp.EXPECTED_DIR}/fake.txt")
        self.assertIn("wrote", rp.capture(c, root=self.root))
        path = self.root / rp.EXPECTED_DIR / "fake.txt"
        self.assertEqual(path.read_text(encoding="utf-8"), "captured\n")
        c2 = self.case("--say", "again", stdout=f"{rp.EXPECTED_DIR}/fake.txt")
        self.assertIn("not overwritten", rp.capture(c2, root=self.root))
        self.assertEqual(path.read_text(encoding="utf-8"), "captured\n")
        self.assertIn("wrote", rp.capture(c2, root=self.root, force=True))
        self.assertEqual(path.read_text(encoding="utf-8"), "again\n")
        self.assertIn("nothing to capture", rp.capture(self.case(), root=self.root))

    def test_capture_checks_the_run(self):  # V9
        cap = f"{rp.EXPECTED_DIR}/fake.txt"
        path = self.root / cap
        tracked = self.root / "docs" / "tracked.txt"
        sandboxed = self.case("--rewrite", "docs/tracked.txt", "--rewrite-with", "changed", stdout=cap,
                              sandbox=("docs/tracked.txt",))
        self.assertIn("not captured", rp.capture(sandboxed, root=self.root))
        self.assertEqual(tracked.read_text(encoding="utf-8"), "tracked\n")  # it ran in a copy
        self.assertIn("wrote", rp.capture(self.case("--rewrite", "docs/tracked.txt", stdout=cap,
                                                    sandbox=("docs/tracked.txt",)), root=self.root))
        path.unlink()
        wrong_out = self.case("--say", "other", "--out", rp.OUT, stdout=cap, out="want_out.txt")
        self.assertIn("not captured", rp.capture(wrong_out, root=self.root))
        self.assertIn("not captured", rp.capture(self.case("--sleep", "5", stdout=cap, timeout=1), root=self.root))
        self.assertIn("not captured", rp.capture(self.case("--exit", "2", stdout=cap), root=self.root))
        self.assertFalse(path.exists())

    def test_capture_checks_the_tree(self):  # W5 and W10
        cap = f"{rp.EXPECTED_DIR}/fake.txt"
        msg = rp.capture(self.case("--rewrite", "docs/tracked.txt", "--rewrite-with", "x", stdout=cap), root=self.root)
        self.assertIn("docs/tracked.txt (changed)", msg)
        self.assertIn("not captured", msg)
        msg = rp.capture(self.case("--delete", "want_out.txt", stdout=cap, out="want_out.txt"), root=self.root)
        self.assertIn("changed want_out.txt", msg)  # W10: a deleted committed file, not FileNotFoundError
        self.assertIn("not captured", msg)
        self.assertFalse((self.root / cap).exists())

    def test_first_difference(self):
        self.assertEqual(rp.first_difference("a\nb", "a\nb"), "")
        self.assertIn("line 2", rp.first_difference("a\nb", "a\nc"))
        self.assertIn("got 3 lines, committed 2", rp.first_difference("a\nb\n", "a\nb"))

    def test_uncommitted_lists_untracked_inputs(self):  # V7
        import subprocess
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        dirty = rp.uncommitted([self.case(out="want_out.txt")], root=self.root)
        self.assertIn("want.txt", dirty)
        self.assertIn("research/fakedrv.py", dirty)

    def _modules(self):
        """A driver that names tree modules in each way a source can (W7)."""
        r = self.root / "research"
        files = {
            "drv2.py": "import research.sub.deep\nfrom research import other\nimport json\n"
                       "RENDER = 'research.named:render'\nprint('hello')\n",
            "sub/__init__.py": "from .pkgmod import y\n",  # relative, in a package's __init__
            "sub/deep.py": "from . import sibling\n",  # relative, level 1
            "sub/sibling.py": "def f():\n    from ..helper import x\n    return x\n",  # level 2, in a function
            "sub/pkgmod.py": "y = 1\n", "helper.py": "x = 1\n", "other.py": "", "named.py": "",
            "argmod.py": "from research import argdep\n", "argdep.py": "", "unused.py": "",
        }
        for rel, text in files.items():
            (r / rel).parent.mkdir(parents=True, exist_ok=True)
            (r / rel).write_text(text, encoding="utf-8")
        (self.root / "cited.md").write_text("one 1\n", encoding="utf-8")
        (self.root / "data.json").write_text("{}\n", encoding="utf-8")
        return rp.Case("fake2", "want.txt", "research.drv2", ("--data", "data.json", "--mod", "research.argmod"),
                       stdout="want.txt", facts=(("cited.md", 1, "one 1", "hello"),))

    def test_imports_follow_the_source(self):  # W7
        self._modules()
        got = rp.imports("research.drv2", self.root)
        want = ["research/__init__.py", "research/drv2.py", "research/helper.py", "research/named.py",
                "research/other.py", "research/sub/__init__.py", "research/sub/deep.py", "research/sub/pkgmod.py",
                "research/sub/sibling.py"]
        self.assertEqual(got, want)  # not unused.py, argmod.py or fakedrv.py; json is not a tree file
        self.assertEqual(rp.imports("research.sub.sibling", self.root),  # the packages on the way
                         ["research/__init__.py", "research/helper.py", "research/sub/__init__.py",
                          "research/sub/pkgmod.py", "research/sub/sibling.py"])
        self.assertEqual(rp.module_file("research.sub", self.root), "research/sub/__init__.py")
        self.assertEqual(rp.module_file("json", self.root), "")
        (self.root / "research" / "broken.py").write_text("import research.other\ndef (\n", encoding="utf-8")
        self.assertEqual(rp.imports("research.broken", self.root), ["research/__init__.py", "research/broken.py"])

    def test_uncommitted_lists_imported_modules_and_cited_records(self):  # W7
        import subprocess
        case = self._modules()
        git = ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false",
               "-c", "core.hooksPath=/dev/null"]
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        subprocess.run(["git", "add", "-A"], cwd=self.root, check=True)
        subprocess.run([*git, "commit", "-q", "-m", "tree"], cwd=self.root, check=True)
        self.assertEqual(rp.uncommitted([case], root=self.root), [])
        inputs = ["research/sub/sibling.py", "research/named.py", "research/argdep.py", "cited.md", "data.json"]
        for rel in [*inputs, "research/unused.py", "research/fakedrv.py"]:  # the last two are no inputs
            path = self.root / rel
            path.write_text(path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
        (self.root / "research" / "new.py").write_text("", encoding="utf-8")
        self.assertEqual(sorted(rp.uncommitted([case], root=self.root)), sorted(inputs))

    # the third review (session 51): R1 to R3, R6 and R8
    def _commit(self):
        import subprocess
        git = ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false",
               "-c", "core.hooksPath=/dev/null"]
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        subprocess.run(["git", "add", "-A"], cwd=self.root, check=True)
        subprocess.run([*git, "commit", "-q", "-m", "tree"], cwd=self.root, check=True)

    def _runtime_case(self, **kw):
        """A case whose driver reads a data file by a path it builds, starts a Python child that
        reads a file, and imports a module by a built name, from its cached bytecode (R1)."""
        import py_compile
        (self.root / "research" / "runs").mkdir(exist_ok=True)
        (self.root / "research" / "runs" / "data.json").write_text("{}\n", encoding="utf-8")
        (self.root / "research" / "dyn.py").write_text("x = 1\n", encoding="utf-8")
        py_compile.compile(str(self.root / "research" / "dyn.py"), doraise=True)  # so no open of dyn.py
        (self.root / "docs" / "child.txt").write_text("c\n", encoding="utf-8")
        return self.case("--read-in", "research/runs", "--child", "docs/child.txt", "--import-prefix", "research.",
                         **kw)

    def test_the_run_records_the_files_it_opens(self):  # R1
        case = self._runtime_case()
        r = self.run_(case)
        self.assertEqual(r.status, rp.MATCH, r.detail)
        self.assertEqual(r.opened, ("docs/child.txt", "research/__init__.py", "research/dyn.py",
                                    "research/fakedrv.py", "research/runs/data.json"))  # no __pycache__ file
        static = rp.inputs(case, self.root)
        self.assertNotIn("research/runs/data.json", static)  # the sources do not show these two
        self.assertNotIn("research/dyn.py", static)
        boxed = self.run_(self._runtime_case(sandbox=("docs/tracked.txt",)))  # in a copy: the same tree paths
        self.assertEqual((boxed.status, boxed.opened), (rp.MATCH, r.opened))
        self.assertIsNone(self.run_(self.case(stdout="nope.txt")).opened)  # not run
        self.assertEqual(rp.opened_files(self.root, self.root), None)  # no record from a driver process

    def test_uncommitted_lists_the_files_a_run_opened(self):  # R1: the Reviewer's untracked runs/data.json
        case = self._runtime_case()
        self._commit()
        (self.root / "research" / "runs" / "data.json").write_text('{"x": 1}\n', encoding="utf-8")
        (self.root / "research" / "runs" / "new.json").write_text("{}\n", encoding="utf-8")  # not opened
        (self.root / "research" / "dyn.py").write_text("x = 2\n", encoding="utf-8")
        r = self.run_(case)
        self.assertEqual(r.status, rp.MATCH, r.detail)
        self.assertEqual(rp.uncommitted([case], root=self.root), [])  # what the sources show is committed
        self.assertEqual(rp.uncommitted([case], root=self.root, opened={case.name: r.opened}),
                         ["research/dyn.py", "research/runs/data.json"])

    def test_ignored_inputs_are_reported(self):  # R2
        (self.root / ".gitignore").write_text("scratch/\n", encoding="utf-8")
        (self.root / "scratch").mkdir()
        (self.root / "scratch" / "data.json").write_text("{}\n", encoding="utf-8")
        self._commit()
        case = self.case("--read-in", "scratch")
        r = self.run_(case)
        self.assertIn("scratch/data.json", r.opened)
        self.assertEqual(rp.uncommitted([case], root=self.root, opened={case.name: r.opened}),
                         ["scratch/data.json (ignored)"])
        local = self.case("--read-in", "scratch", needs_local=True)  # reads ignored local state by design
        self.assertEqual(rp.uncommitted([local], root=self.root, opened={local.name: r.opened}), [])
        static = self.case(out="scratch/data.json")  # a compared file is checked for every case
        self.assertEqual(rp.uncommitted([static], root=self.root), ["scratch/data.json (ignored)"])

    def test_deleted_inputs_are_reported(self):  # R3: a deleted record, and a deleted lazily named module
        case = self._modules()
        self._commit()
        self.assertEqual(rp.uncommitted([case], root=self.root), [])
        (self.root / "cited.md").unlink()
        (self.root / "research" / "named.py").unlink()  # named only as a string, never imported at run time
        (self.root / "research" / "unused.py").unlink()  # no input
        self.assertEqual(rp.uncommitted([case], root=self.root), ["cited.md", "research/named.py"])

    # the fourth review (session 52): Q1, Q3 and Q6, answered in session 53
    def test_a_staged_deletion_is_reported(self):  # Q1: git rm of a module named only as a string
        import subprocess
        case = self._modules()
        self._commit()
        subprocess.run(["git", "rm", "-q", "research/named.py"], cwd=self.root, check=True)
        self.assertEqual(rp.uncommitted([case], root=self.root), ["research/named.py"])

    def test_an_open_that_only_writes_is_no_input(self):  # Q3: the Reviewer's probe 1 G
        (self.root / ".gitignore").write_text("scratch/\n", encoding="utf-8")
        (self.root / "scratch").mkdir()
        (self.root / "scratch" / "data.json").write_text("{}\n", encoding="utf-8")
        self._commit()
        case = self.case("--write-in", "scratch")  # writes scratch/out.txt and never reads it
        r = self.run_(case)
        self.assertEqual(r.status, rp.MATCH, r.detail)
        self.assertTrue((self.root / "scratch" / "out.txt").is_file())
        self.assertNotIn("scratch/out.txt", r.opened)
        self.assertEqual(rp.uncommitted([case], root=self.root, opened={case.name: r.opened}), [])
        both = self.case("--write-in", "scratch", "--read-in", "scratch")  # a read in the same folder counts
        r = self.run_(both)
        self.assertEqual((r.status, "scratch/out.txt" in r.opened), (rp.MATCH, False), r.detail)
        self.assertEqual(rp.uncommitted([both], root=self.root, opened={both.name: r.opened}),
                         ["scratch/data.json (ignored)"])

    def test_a_deleted_file_the_run_tried_to_open_is_reported(self):  # Q6: the Reviewer's probe 3
        (self.root / "docs" / "override.txt").write_text("o\n", encoding="utf-8")
        self._commit()
        (self.root / "docs" / "override.txt").unlink()
        case = self.case("--try-read", "docs/override.txt")
        r = self.run_(case)
        self.assertEqual(r.status, rp.MATCH, r.detail)
        self.assertIn("docs/override.txt", r.opened)
        self.assertNotIn("docs", r.opened)  # not a directory
        self.assertEqual(rp.uncommitted([case], root=self.root, opened={case.name: r.opened}), ["docs/override.txt"])

    def test_a_package_wins_over_a_module_file(self):  # R6, as Python imports it
        import subprocess
        import sys
        (self.root / "research" / "clash").mkdir()
        (self.root / "research" / "clash" / "__init__.py").write_text("", encoding="utf-8")
        (self.root / "research" / "clash.py").write_text("", encoding="utf-8")
        self.assertEqual(rp.module_file("research.clash", self.root), "research/clash/__init__.py")
        cp = subprocess.run([sys.executable, "-c", "import research.clash as m; print(m.__file__)"],
                            cwd=self.root, capture_output=True, text=True, check=True)
        self.assertTrue(cp.stdout.strip().endswith("research/clash/__init__.py"), cp.stdout)

    def test_paths_are_not_quoted(self):  # R8
        self.assertEqual(rp.porcelain(b"?? my rec.md\0 M a.py\0R  new.md\0old.md\0!! x y.txt\0"),
                         [("??", "my rec.md"), (" M", "a.py"), ("R ", "new.md"), ("!!", "x y.txt")])
        self._commit()
        (self.root / "my rec.md").write_text("x\n", encoding="utf-8")
        case = rp.Case("fake", "my rec.md", "research.fakedrv", stdout="want.txt")
        self.assertEqual(rp.uncommitted([case], root=self.root), ["my rec.md"])


class RealCasesTest(unittest.TestCase):
    """A few fast real cases, one of them in a sandbox (the full set: python3 -m research.reproduce)."""

    def test_fast_cases_match(self):
        """In a copy of the tree (R7: on the live tree, any edit made meanwhile, even to an unrelated
        file, made a case differ, and so failed the suite and the unit_tests gate)."""
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp)
            rp._copy_tree(ROOT, copy)
            for name in ("EXP-0025", "EXP-0027/fingerprint", "EXP-0029/cases", "EXP-0034/dev", "EXP-0035/batch",
                         "call-costs"):  # call-costs: EXP-0042's later rows must not change it (W1)
                (case,) = rp.select([name])
                res = rp.run_case(case, root=copy)
                self.assertEqual(res.status, rp.MATCH, f"{name}: {res.detail}")

    def test_fast_cases_do_not_run_on_the_live_tree(self):  # R7
        from unittest import mock
        roots = []

        def fake(case, root=ROOT, local=False):
            roots.append(Path(root))
            return rp.Result(case, rp.MATCH)
        with mock.patch.object(rp, "run_case", fake):
            RealCasesTest("test_fast_cases_match").test_fast_cases_match()
        self.assertEqual(len(roots), 6)
        self.assertNotIn(ROOT, roots)

    def test_a_changed_committed_output_is_caught(self):
        """In a copy of the tree, alter committed outputs and a capture: each case differs."""
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp)
            rp._copy_tree(ROOT, copy)
            summary = copy / "research/experiments/EXP-0034/dev_summary.json"
            summary.write_text(summary.read_text(encoding="utf-8").replace("1", "2", 1), encoding="utf-8")
            capture = copy / rp.EXPECTED_DIR / "EXP-0025.txt"
            capture.write_text(capture.read_text(encoding="utf-8").replace("300", "301", 1), encoding="utf-8")
            result = copy / "research/review/batches/REV-0002-result.json"  # V3's probe, on the real masks
            text = result.read_text(encoding="utf-8")
            self.assertIn('"states_value_true": 24', text)
            result.write_text(text.replace('"states_value_true": 24', '"states_value_true": 25'), encoding="utf-8")
            for name, status in (("EXP-0034/dev", rp.DIFFERS), ("EXP-0025", rp.DIFFERS),
                                 ("EXP-0035/batch", rp.DIFFERS), ("EXP-0027/fingerprint", rp.MATCH)):
                (case,) = rp.select([name])
                self.assertEqual(rp.run_case(case, root=copy).status, status, name)


if __name__ == "__main__":
    unittest.main()
