"""Reproduction harness (ADR-0005 section 9): rerun each record's deterministic part.

``python3 -m research.reproduce`` reruns the deterministic part of each research record from
committed files and compares the output with a committed one. It prints one line per case:

- ``match``: the output equals the committed output (after the case's masks);
- ``differs``: it does not, and the first differing line is shown;
- ``error``: the driver exited with an unexpected status, or timed out;
- ``no expected output``: a committed file the case needs is missing;
- ``needs local transcripts``: the driver reads uncommitted session transcripts (``--local``
  runs it anyway, on this machine's transcripts);
- ``not reproducible``: the record's run read an input that no longer exists; the reason is shown.

The harness imports no driver and edits none. Each case runs ``python3 -m MODULE ARGS`` in a
subprocess from the repository root. A driver that writes its result to a file is given a
temporary path in place of the committed one (the ``OUT`` placeholder), and that file is compared
byte for byte (or after the case's ``out_masks``). A driver that rewrites a tracked file runs in a
temporary copy of the tree, and the file it rewrote must still equal the tree's; every other file
of the copy is hashed before and after it runs, and must not change (R4, session 59). The committed
files are read before the driver runs, and a case whose driver changed one of them differs. Every
other file of the tree (each file git tracks, and each untracked file it does not ignore; without
git, every file outside ``.git``) is hashed before and after the driver runs, and a case during
which one was changed, added or deleted differs too (EXP-0037 second review, W5). So do not edit
the tree while the harness runs: an edit makes the cases that were running differ.

Expected outputs are files in the working tree: the record's own output file where the record
kept one, and otherwise a capture under ``research/reproduce/expected/``. Each capture is checked
against the lines its record quotes (``Case.quotes``), the figures its record states
(``Case.facts``) or the number of times a stated thing occurs (``Case.counts``) by
``tests/test_reproduce.py``. The CLI prints the git HEAD and lists every
input of the selected cases, and every file of the harness, that is not committed unchanged at
HEAD; ``--require-committed`` makes that a failure. A case's inputs (``inputs``, EXP-0037 second
review, W7) are its compared files, its driver and every tree module the driver's source imports
or names as a string (read with ``ast``, never imported), each argument that is a tree file or
names a tree module, its record, and each record its links cite. The sources do not show a data
file the code opens by a path it builds, or a module named only in a data file, so each run also
records the tree files its Python processes open or import (``OPEN_HOOK``, an audit hook; third
review, R1), and those are checked too; an open that only writes is not an input (fourth review,
Q3). A deleted tracked input is reported (R3): a deletion staged with ``git rm`` too (Q1), and a
tracked file the run tried to open after it was deleted (Q6). So is an
input git ignores (R2), except a file that a case needing local transcripts read at run time:
those cases read the runner's ignored state by design. ``--capture`` writes a missing capture,
only from a run whose other checks pass, and never overwrites one unless ``--force`` is given; a
re-capture is a recorded change, never a way to make a case pass. It exits 1 when a capture was
refused (R5).

"From committed files" means committed with their history. EXP-0028/mutations and
EXP-0028/defect-rate read ``git show dc39ecb:...``, so in a shallow clone, or in an exported tree
without ``.git``, they give ``error`` (EXP-0037 review, V13; second review, W14). The cases that
need local transcripts also read the HEAD (masked in their outputs).
"""

from __future__ import annotations

import ast
import dataclasses
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXPECTED_DIR = "research/reproduce/expected"
OUT = "{OUT}"  # in Case.args: replaced by a temporary output path
SANDBOX_DIRS = ("research", "tbs", "docs", "tests")

MATCH = "match"
DIFFERS = "differs"
ERROR = "error"
MISSING = "no expected output"
LOCAL = "needs local transcripts"
UNREPRODUCIBLE = "not reproducible"
STATUSES = (MATCH, DIFFERS, ERROR, MISSING, LOCAL, UNREPRODUCIBLE)
FAILING = (DIFFERS, ERROR, MISSING)

# Masks hide run-time fields only; tests/test_reproduce.py pins what each one may change.
# EXP-0023's generator line ends with its wall-clock time, e.g. "7094 entries, 0.337 s".
GENERATOR_TIME = (r"(entries, )\d+\.\d+ s$", r"\1<seconds> s")
# EXP-0026's last stdout line names the file it wrote, which the harness makes a temporary path.
WROTE_PATH = (r"^wrote \S+$", "wrote <out>")
# batch_score stores the time it scored and each item's checker time: the run's, not results.
SCORED_AT = (r'^ "scored_at": "[0-9T:Z-]+",$', ' "scored_at": "<time>",')
ITEM_SECONDS = (r'^(   "seconds": )[0-9.eE+-]+(,?)$', r"\1<seconds>\2")
# EXP-0031's "sources" name the git HEAD and the whole ledger file's sha256 at run time; the ledger
# grows with every session, while the rows read for the registered sessions stay the same.
SOURCES_HEAD = (r'^(  "head": )"[0-9a-f]{40}"', r'\1"<head>"')
SOURCES_LEDGER = (r'^(  "ledger": )"[0-9a-f]{64}"', r'\1"<ledger sha256>"')
# EXP-0031/mutations: one killed mutant's whole row. exp_0031_mutations writes "killed" only on a
# row it applied, so EXP-0031 line 249's 46 kills, with line 250's "none of them by a load error",
# are 46 such rows (W4; W11, third review: a killed row with "applied": false passed the links).
# Its line 145 writes "killed": fails + errors > 0, so a killed row has a failure or an error (Q5,
# fourth review: killed rows with 0 failures and 0 errors passed the links)
WHOLE_ROW = (r'"applied": true,\n +"failures": (?:[1-9]\d*,\n +"errors": \d+|\d+,\n +"errors": [1-9]\d*),'
             r'\n +"load_error": null,\n +"killed": true\b')
EXP31_ARGS = ("--cycle", "2", "--sessions", "25-35", "--out", OUT)  # the registered run's sessions
EXP43_ARGS = ("--cycle", "3", "--sessions", "41-50", "--out", OUT)  # EXP-0043's, the same instrument


@dataclasses.dataclass(frozen=True)
class Case:
    """One reproduction: a driver command and the committed output it must reproduce."""

    name: str
    record: str
    module: str
    args: tuple[str, ...] = ()
    stdout: str = ""  # committed file the driver's stdout must equal (after masks)
    out: str = ""  # committed file the driver's output file (args hold OUT) must equal
    masks: tuple[tuple[str, str], ...] = ()  # (regex, replacement), applied to both stdout sides
    out_masks: tuple[tuple[str, str], ...] = ()  # the same for the output file (else byte for byte)
    sandbox: tuple[str, ...] = ()  # tracked files the driver rewrites: run in a copy, compare each
    needs_local: bool = False
    unreproducible: str = ""  # why the record's run cannot be repeated (the case is not run)
    exit_code: int = 0
    # (record, first line, last line, elide): record lines the stdout must contain as one block;
    # with elide, a "..." in a quoted line stands for any text
    quotes: tuple[tuple[str, int, int, bool], ...] = ()
    # (record, line, witness, regex): the witness is text on that record line, every number in it
    # appears in the regex's match, and the regex must match the stdout
    facts: tuple[tuple[str, int, str, str], ...] = ()
    # (record, line, witness, regex, n): the witness is text on that record line and states the
    # number n, and the regex matches exactly n times in the stdout (EXP-0037 second review, W11)
    counts: tuple[tuple[str, int, str, str, int], ...] = ()
    note: str = ""  # how the command differs from the record's, or what is not linked
    timeout: float = 900.0

    def command(self, out_path: str | None = None) -> list[str]:
        args = [out_path if a == OUT and out_path else a for a in self.args]
        return [sys.executable, "-m", self.module, *args]

    def display(self) -> str:
        return " ".join(["python3 -m", self.module, *self.args])

    def committed(self) -> list[str]:
        return [rel for rel in (self.stdout, self.out, *self.sandbox) if rel]

    def driver_file(self) -> str:
        return self.module.replace(".", "/") + ".py"


def _x(name: str) -> str:
    """The capture path for a case without a committed output file of its own."""
    return f"{EXPECTED_DIR}/{name.replace('/', '_')}.txt"


E = "research/experiments"
REC = {
    23: f"{E}/EXP-0023-resolver-verification.md",
    24: f"{E}/EXP-0024-cross-context-preregistration.md",
    25: f"{E}/EXP-0025-closure-verification.md",
    26: f"{E}/EXP-0026-det-v2p-portable-port.md",
    27: f"{E}/EXP-0027-packet-conformance.md",
    28: f"{E}/EXP-0028-closure-verification.md",
    29: f"{E}/EXP-0029-pin-mismatch-left-out.md",
    30: f"{E}/EXP-0030-checker-v2-candidate.md",
    31: f"{E}/EXP-0031-cycle2-handoff-comparison.md",
    32: f"{E}/EXP-0032-forbidden-use-rule.md",
    33: f"{E}/EXP-0033-research-loop-base.md",
    34: f"{E}/EXP-0034-cross-context-v2-preregistration.md",
    35: f"{E}/EXP-0035-rev0002-batch-result.md",
    36: f"{E}/EXP-0036-renderings-deterministic.md",
    39: f"{E}/EXP-0039-renderings-candidates.md",
    40: f"{E}/EXP-0040-values-0.2.md",
    41: f"{E}/EXP-0041-rev7-values-0.2.md",
    42: f"{E}/EXP-0042-values-receivers-preregistration.md",
    43: f"{E}/EXP-0043-cycle3-handoff-comparison.md",
    44: f"{E}/EXP-0044-cross-context-v3-preregistration.md",
    48: f"{E}/EXP-0048-cycle4-handoff-comparison.md",
}
CONFORMANCE = "docs/protocol/conformance/packets-0.2.json"
ADR5 = "research/decisions/ADR-0005-cycle3-plan.md"  # its Review (session 39) records the case writers' output
# the output of rerunning EXP-0031's registered command on sessions 25-35 (session 50; W12)
EXP31_RERUN = f"{E}/EXP-0037/exp31_rerun_s50.json"
# EXP-0029's line 312 states the conformance counts that the case writers also print: line 312 is
# exp_0027_packet_conformance's run, and both count the committed CONFORMANCE file, which
# tests/test_reproduce.py checks (W3)
COUNTS_312 = ((REC[29], 312, "17 cases", r'"cases": 17\b'), (REC[29], 312, "54 rejects", r'"rejects": 54\b'),
              (REC[29], 312, "2 accepts", r'"accepts": 2\b'))
# exp_0027_packet_conformance.check counts a case in expect_equal and round_trips, and a reject or
# an accept in rejected or accepted, unless it records a mismatch; so line 312's counts with line
# 313's "no mismatches" state these too (W11: a capture with "rejected": 50 passed the links)
DERIVED_312 = ((REC[29], 312, "17 cases", r'"expect_equal": 17\b'), (REC[29], 312, "17 cases", r'"round_trips": 17\b'),
               (REC[29], 312, "54 rejects", r'"rejected": 54\b'), (REC[29], 312, "2 accepts", r'"accepted": 2\b'))
# the five rows of EXP-0027's planted-fault table that today's output still agrees with
EXP27_TABLE = ((REC[27], 126, "one resolution class flipped in `expect` | 1 |",
                r"expect: one resolution class flipped: 1 mismatches"),
               (REC[27], 127, "one status flipped in `expect` | 1 |", r"expect: one status flipped: 1 mismatches"),
               (REC[27], 128, "one character changed in `canonical` | 1 |",
                r"canonical: one character changed: 1 mismatches"),
               (REC[27], 130, "status ignores mentions | 1 |", r"code: status ignores mentions: 1 mismatches"),
               (REC[27], 131, "the digest leaves out `notes` | 1 (caught only by the hand-written canonical",
                r"code: digest leaves out notes: 1 mismatches; first: \['one-concept-ready: the hand-written"
                r" canonical"))
# the table's two other rows, as they are today: session 49 reran exp_0027_mutations on committed
# trees (EXP-0037/w2_history.py) and recorded that f222b04 and its HEAD both print 4 and 1, with
# the crash naming packet choice 10 (EXP-0037/review.md line 280). Without this, a capture with
# either row changed to 0 passed the links (W11, third review; W2)
REVIEW37 = f"{E}/EXP-0037/review.md"
EXP27_NOW = ((REVIEW37, 280, "HEAD, 4 and 1 with the message naming packet choice 10",
              r"\ncode: the intent's references ignored \(pre-draft-5 behaviour\): 4 mismatches; [^\n]*\n"
              r"(?:code: [^\n]*\n){2}code: left_out override dropped: 1 mismatches; first: "
              r"\['crash PacketError: [^\n]*packet choice 10\)'\]\n"),)
# EXP-0027/mutations' reject lines: EXP-0029 line 312 counts 54 rejects, and each line says the
# reject did not load (W2: the 54 lines were unlinked); the tests check their names against the
# conformance file
EXP27_REJECTS = ((REC[29], 312, "54 rejects", r"(?m)^[a-z0-9-]+: loaded=False: ", 54),)

CASES: tuple[Case, ...] = (
    # Cycle 2 (ADR-0005 section 9's list)
    Case("EXP-0023", REC[23], "research.experiments.exp_0023", stdout=_x("EXP-0023"),
         masks=(GENERATOR_TIME,), quotes=((REC[23], 56, 68, False),),
         note="the record ran the file as a script (its line 53); the module form prints the same"),
    Case("EXP-0024/heldout", REC[24], "research.experiments.exp_0024_report",
         ("heldout", "--drop", "H01:k7"), stdout=f"{E}/EXP-0024/analysis_heldout.json",
         note="the record wrote the file with --out; the driver prints the same text it writes"),
    Case("EXP-0024/dev", REC[24], "research.experiments.exp_0024_report", ("dev",),
         stdout=f"{E}/EXP-0024/analysis_dev.json",
         note="the record wrote the file with --out; the driver prints the same text it writes"),
    Case("EXP-0025", REC[25], "research.experiments.exp_0025", stdout=_x("EXP-0025"),
         quotes=((REC[25], 24, 34, False),)),
    Case("EXP-0026", REC[26], "research.experiments.exp_0026_det_v2p_parity",
         ("--random", "5000", "--seed", "26", "--mutations", "--out", OUT),
         out=f"{E}/EXP-0026/results.json", stdout=f"{E}/EXP-0026/stdout.txt", masks=(WROTE_PATH,)),
    Case("EXP-0027/conformance", REC[27], "research.experiments.exp_0027_packet_conformance",
         stdout=_x("EXP-0027/conformance"),
         facts=COUNTS_312 + DERIVED_312 + ((REC[29], 313, "no mismatches", r'"mismatches": \[\]'),)),
    Case("EXP-0027/mutations", REC[27], "research.experiments.exp_0027_mutations",
         stdout=_x("EXP-0027/mutations"), facts=EXP27_TABLE + EXP27_NOW, counts=EXP27_REJECTS,
         note="EXP-0027's table rows at lines 129 ('2 cases') and 132 ('5') were right at dc39ecb (rerun "
              "there: 2 and 5 mismatches) and differ from today's output (4, and 1: a crash). Line 129's row "
              "changed because session 31 (3c32f4b) added cases: today's code on dc39ecb's cases still gives 2. "
              "Line 132's row changed with session 31's code, which refuses a packet the receiver would read "
              "differently (named packet choice 10 in f222b04): today's code on dc39ecb's cases gives the "
              "crash too. Today's two rows are linked to session 49's reruns, which EXP-0037/review.md line "
              "280 records (research/experiments/EXP-0037/w2_history.py). Two reject reasons also differ "
              "from the record's lines 111 to 121, whose line 112 gives the packet hash for the order and "
              "depth edits: today concept-order-changed is refused by the breadth-first closure check and "
              "closure-depth-changed by the left_out reason check, likely since session 31's closure check on "
              "load (3c32f4b; not verified on dc39ecb's tree). The other 20 original rejects agree with lines "
              "112 to 121 and are not linked one by one (EXP-0037 fifth review, F4)"),
    Case("EXP-0027/fingerprint", REC[27], "research.experiments.exp_0024_packet_fingerprint",
         stdout=_x("EXP-0027/fingerprint"), quotes=((REC[27], 146, 151, False),)),
    # EXP-0029's account of the final rerun of EXP-0028's checks (its lines 91 to 108)
    Case("EXP-0028/mutations", REC[28], "research.experiments.exp_0028_mutations",
         stdout=_x("EXP-0028/mutations"),
         facts=((REC[29], 92, "accepts 32 of the 54 rejects",
                 r'now: \{"rejects": 54, "digest_only_rejects": 22, "digest_only_accepts": 32\}'),
                (REC[29], 93, "22 shared cases mismatch", r"packet choice 9 removed: shared cases 22 mismatches"),
                (REC[29], 95, "nearest-scope check disabled, 2 mismatch",
                 r"the nearest-scope entry check disabled: shared cases 2 mismatches"),
                (REC[29], 104, "11 failures and 21 errors (70 tests)",
                 r"closure choice 8 reverted \(dc39ecb\)[^\n]*\n  unit 70 tests, 11 failures, 21 errors"),
                (REC[29], 106, "43 failures (70 tests)", r"packet choice 9 removed[^\n]*\n  unit 70 tests, 43 failures"),
                (REC[29], 108, "EXP-0024 packets load",
                 r"dev\.json arm 3: packets 2 load 2\b[^\n]*\ndev\.json arm 3L: packets 2 load 2\b[^\n]*\n"
                 r"heldout\.json arm 3: packets 8 load 8\b[^\n]*\nheldout\.json arm 3L: packets 8 load 8\b"))),
    Case("EXP-0028/defect-rate", REC[28], "research.experiments.exp_0028_defect_rate",
         stdout=_x("EXP-0028/defect-rate"), quotes=((REC[28], 281, 283, True),),
         note="the record's line 282 elides the middle of the 'with guard' dict"),
    Case("EXP-0028/cases", REC[28], "research.experiments.exp_0028_cases",
         stdout=_x("EXP-0028/cases"), sandbox=(CONFORMANCE,),
         facts=((ADR5, 540, '(`"added": []`)', r'"added": \[\]'),) + COUNTS_312),
    Case("EXP-0029/mutations", REC[29], "research.experiments.exp_0029_mutations",
         stdout=_x("EXP-0029/mutations"), quotes=((REC[29], 141, 158, False),)),
    Case("EXP-0029/sweep", REC[29], "research.experiments.exp_0029_sweep",
         stdout=_x("EXP-0029/sweep"), quotes=((REC[29], 194, 197, False),)),
    Case("EXP-0029/cases", REC[29], "research.experiments.exp_0029_cases",
         stdout=_x("EXP-0029/cases"), sandbox=(CONFORMANCE,),
         facts=((ADR5, 540, '(`"added": []`)', r'"added": \[\]'),) + COUNTS_312),
    Case("EXP-0030/0.2", REC[30], "research.experiments.exp_0030_checker_v2", ("--out", OUT),
         out=f"{E}/EXP-0030/audit.json"),
    Case("EXP-0030/0.1", REC[30], "research.experiments.exp_0030_checker_v2",
         ("--checker", "research.benchmarks.checker_v2_0_1", "--out", OUT),
         out=f"{E}/EXP-0030/audit_v0.1.json"),
    Case("EXP-0031/mutations", REC[31], "research.experiments.exp_0031_mutations",
         stdout=_x("EXP-0031/mutations"),
         facts=((REC[31], 248, "runs 36 standing and 10 stale-check", r'"killed": "36/36"[\s\S]*"killed": "10/10"'),
                (REC[31], 250, "none of them by a load error", r'\A(?![\s\S]*"load_error": (?!null))')),
         counts=((REC[31], 249, "It kills all 46", r'"killed": true\b', 46),
                 # W4: line 250's absence check matches an empty capture; with line 249's 46, it
                 # also says that each of the 46 killed rows has a null load_error (and, W11, was
                 # applied: WHOLE_ROW)
                 (REC[31], 249, "It kills all 46", WHOLE_ROW, 46),)),
    Case("EXP-0031/results", REC[31], "research.experiments.exp_0022", EXP31_ARGS,
         out=f"{E}/EXP-0031/results.json", needs_local=True,
         unreproducible="the registered run (EXP-0031 line 256) read session 35's handoff.json and "
                        "handoff.md from orchestrator/state/, since overwritten by later sessions; rerun "
                        "on sessions 25-35 it drops sender 35's pair (matched_sender_ratio_median 1.4409, "
                        f"registered 1.7493; the rerun's output is {EXP31_RERUN})"),
    Case("EXP-0031/standing", REC[31], "research.experiments.exp_0031_standing", EXP31_ARGS,
         out=f"{E}/EXP-0031/standing.json", out_masks=(SOURCES_HEAD, SOURCES_LEDGER), needs_local=True,
         note="--sessions 25-35 is added: the registered run took every Cycle 2 session then in the "
              "ledger, which were 25 to 35 (EXP-0031 line 261)"),
    Case("EXP-0031/stale-check", REC[31], "research.experiments.exp_0031_stale_check", EXP31_ARGS,
         out=f"{E}/EXP-0031/stale_check.json", out_masks=(SOURCES_HEAD, SOURCES_LEDGER), needs_local=True,
         note="--sessions 25-35 is added, as for EXP-0031/standing"),
    Case("EXP-0031/ledger-check", REC[31], "research.experiments.exp_0031_ledger_check", EXP31_ARGS,
         out=f"{E}/EXP-0031/ledger_check.json", out_masks=(SOURCES_HEAD, SOURCES_LEDGER), needs_local=True,
         note="--sessions 25-35 is added, as for EXP-0031/standing"),
    Case("EXP-0032", REC[32], "research.experiments.exp_0032_forbidden_use",
         ("--part", "all", "--out", OUT), out=f"{E}/EXP-0032/audit.json",
         stdout=f"{E}/EXP-0032/audit_stdout.txt"),
    Case("call-costs", REC[34], "research.experiments.call_costs", ("--through", "EXP-0034"), stdout=_x("call-costs"),
         facts=((REC[24], 1274, "225 calls, 622,785 input and 505,264 output tokens and USD 2.07",
                 r"\nEXP-0024 +225 +0 +622,785 +505,264 +2\.07\n"),
                (REC[34], 906, "reports EXP-0034 as 393", r"\nEXP-0034 +393 +0 +1,176,160 +790,315 +8\.91\n"),
                (REC[34], 907, "1,176,160", r"\nEXP-0034 +393 +0 +1,176,160 +790,315 +8\.91\n"),
                (REC[34], 908, "790,315 output tokens, and USD 8.91",
                 r"\nEXP-0034 +393 +0 +1,176,160 +790,315 +8\.91\n"),
                (REC[34], 908, "its audit is clean", r"\naudit: clean\n")),
         note="--through EXP-0034 is added (session 49, EXP-0037 W1): the record's table covered EXP-0034 "
              "and earlier; without it the table grows with every later experiment (EXP-0042's row made "
              "the case differ), and a re-capture would be needed each time"),
    # Cycle 3
    Case("EXP-0033", REC[33], "research.experiments.exp_0033_rev1_repro",
         stdout=f"{E}/EXP-0033/rev1_repro.txt"),
    Case("EXP-0034/heldout", REC[34], "research.experiments.exp_0034_report",
         stdout=f"{E}/EXP-0034/analysis_heldout.json"),
    Case("EXP-0034/extra", REC[34], "research.experiments.exp_0034_report_extra",
         ("--labels", f"{E}/EXP-0034/labels.json"), stdout=f"{E}/EXP-0034/analysis_extra.json"),
    Case("EXP-0034/dev", REC[34], "research.experiments.exp_0034_dev",
         stdout=f"{E}/EXP-0034/dev_summary.json"),
    Case("EXP-0035/batch", REC[35], "research.review.batch_score",
         ("research/review/batches/REV-0002-checker-v2-0.2.json", "--out", OUT),
         out="research/review/batches/REV-0002-result.json", out_masks=(SCORED_AT, ITEM_SECONDS),
         stdout=_x("EXP-0035/batch"), quotes=((REC[35], 23, 23, False),),
         note="batch_score counts an item over its time limit as a fault, so a very slow machine "
              "can differ"),
    Case("EXP-0035/views", REC[35], "research.experiments.exp_0035_rev2_views", ("--json", OUT),
         out=f"{E}/EXP-0035/views.json"),
    Case("EXP-0036/sizes", REC[36], "research.experiments.exp_0036_renderings", ("--json", OUT),
         out=f"{E}/EXP-0036/sizes.json", stdout=_x("EXP-0036/sizes"),
         quotes=((REC[36], 35, 40, False), (REC[36], 88, 89, False), (REC[36], 41, 44, False),
                 (REC[36], 90, 91, False)),
         note="the record's block at lines 35 to 44 leaves out four lines it quotes at lines 88 to 91"),
    Case("EXP-0036/h02-k6", REC[36], "research.experiments.exp_0036_h02_k6",
         stdout=_x("EXP-0036/h02-k6"), quotes=((REC[36], 49, 55, False),)),
    # added by session 46: the record's rows file; session 50 added the stdout the record quotes
    # (W13; tests/test_exp_0039_renderings.py pins the same numbers)
    Case("EXP-0039/sizes", REC[39], "research.experiments.exp_0039_renderings", ("--json", OUT),
         out=f"{E}/EXP-0039/sizes.json", stdout=_x("EXP-0039/sizes"),
         quotes=((REC[39], 50, 57, False), (REC[39], 58, 60, False), (REC[39], 61, 62, False),
                 (REC[39], 63, 64, False), (REC[39], 65, 66, False), (REC[39], 67, 68, False),
                 (REC[39], 69, 72, False)),
         note="the record's block at lines 50 to 72 leaves out some printed lines (its line 75 says "
              "which), so each run of consecutive printed lines is quoted"),
    # added by session 47: the record's rows file; session 50 added the stdout (W13; its summary is
    # also pinned by tests/test_exp_0040_values02.py)
    Case("EXP-0040/sizes", REC[40], "research.experiments.exp_0040_values02", ("--json", OUT),
         out=f"{E}/EXP-0040/sizes.json", stdout=_x("EXP-0040/sizes"), quotes=((REC[40], 80, 83, False),)),
    # added by session 48: REV-0007's batch on values 0.2 (scorer version 3, cross-checked with
    # version 2); the file holds no times or seconds; session 50 added the stdout the record quotes
    # (W13; tests/test_exp_0041_rev7.py pins the same lines)
    Case("EXP-0041/rev7", REC[41], "research.experiments.exp_0041_rev7", ("--json", OUT),
         out=f"{E}/EXP-0041/rev7.json", stdout=_x("EXP-0041/rev7"), quotes=((REC[41], 128, 130, False),)),
    # added by session 49: EXP-0042's analysis by the frozen driver (it rescores the committed
    # chunks and reruns the input checks; no call), and the detail written after the run
    Case("EXP-0042/analysis", REC[42], "research.experiments.exp_0042", ("analyse", "--json", OUT),
         out=f"{E}/EXP-0042/analysis.json"),
    Case("EXP-0042/detail", REC[42], "research.experiments.exp_0042_detail", ("--json", OUT),
         out=f"{E}/EXP-0042/detail.json"),
    # session 51: EXP-0031's instrument on Cycle 3, with the same masks and the same limits
    Case("EXP-0043/results", REC[43], "research.experiments.exp_0022", EXP43_ARGS,
         out=f"{E}/EXP-0043/results.json", needs_local=True,
         unreproducible="the registered run read session 50's handoff.json and handoff.md from "
                        "orchestrator/state/, which session 51 overwrote after the run, and its sources "
                        "hash the run state, which every session changes; the two handoff files are "
                        "committed, with their sha256, in research/experiments/EXP-0043/handoffs/, and "
                        "EXP-0043/c3-last reproduces the last sender's C3 pair from them"),
    Case("EXP-0043/standing", REC[43], "research.experiments.exp_0031_standing", EXP43_ARGS,
         out=f"{E}/EXP-0043/standing.json", out_masks=(SOURCES_HEAD, SOURCES_LEDGER), needs_local=True,
         note="--sessions 41-50 is added: the registered run took every Cycle 3 session then in the "
              "ledger, which were 41 to 50 (EXP-0043, Units)"),
    Case("EXP-0043/stale-check", REC[43], "research.experiments.exp_0031_stale_check", EXP43_ARGS,
         out=f"{E}/EXP-0043/stale_check.json", out_masks=(SOURCES_HEAD, SOURCES_LEDGER), needs_local=True,
         note="--sessions 41-50 is added, as for EXP-0043/standing"),
    Case("EXP-0043/ledger-check", REC[43], "research.experiments.exp_0031_ledger_check", EXP43_ARGS,
         out=f"{E}/EXP-0043/ledger_check.json", out_masks=(SOURCES_HEAD, SOURCES_LEDGER), needs_local=True,
         note="--sessions 41-50 is added, as for EXP-0043/standing"),
    # session 52: the last sender's C3 pair, by exp_0022's rule, from the committed copies of session
    # 50's handoff files (EXP-0043/results is not reproducible); the driver checks it against
    # results.json too
    Case("EXP-0043/c3-last", REC[43], "research.experiments.exp_0043_c3_last", stdout=_x("EXP-0043/c3-last"),
         facts=((REC[43], 381, "| 50 | 13,076 | 7,197 | 1.82 |",
                 r"sender 50: packet 13,076 chars, prose 7,197 chars, ratio 1\.82 \(1\.8169\)"),
                (REC[43], 381, "both files on disk (the copies in `EXP-0043/handoffs/`)",
                 r"\nresults\.json: the same pair and the same two sha256\n"))),
    # Cycle 4, session 63: EXP-0044's registered analysis (frozen, version 2) over the committed
    # held-out rows, as EXP-0034/heldout; no call. (No dev case: dev_summary.json holds the spend
    # file's total and entry count, which the held-out run changed after the summary was made.)
    Case("EXP-0044/heldout", REC[44], "research.experiments.exp_0044_analysis",
         stdout=f"{E}/EXP-0044/analysis_heldout.json"),
    # Cycle 4, session 65: EXP-0048's last-pair case (ADR-0006 §9), as EXP-0043/c3-last: the last
    # sender's C3 pair (session 64) from the committed copies, checked against results.json, and
    # sender 63's descriptive pair, checked against the record's step 0 (a) sha256
    Case("EXP-0048/c4-last", REC[48], "research.experiments.exp_0048_c4_last", stdout=_x("EXP-0048/c4-last"),
         facts=((REC[48], 453, "| 64 | 17,546 | 8,460 | 2.07 |",
                 r"sender 64: packet 17,546 chars, prose 8,460 chars, ratio 2\.07 \(2\.074\)"),
                (REC[48], 453, "both files on disk (the copies in `EXP-0048/handoffs/`)",
                 r"\nresults\.json: the same pair and the same two sha256\n"),
                (REC[48], 454, "| 63 | 20,969 | 10,782 | 1.94 |",
                 r"sender 63: packet 20,969 chars, prose 10,782 chars, ratio 1\.94 \(1\.9448\)"),
                (REC[48], 454, "checked against step 0 (a)'s two sha256",
                 r"\nstep 0 \(a\): the same two sha256\n"))),
)


@dataclasses.dataclass
class Result:
    case: Case
    status: str
    detail: str = ""
    seconds: float = 0.0
    stdout: bytes = b""
    # the tree files the run's Python processes opened or imported (R1); None when the driver did
    # not run, or its own process left no record
    opened: tuple[str, ...] | None = None

    def line(self) -> str:
        secs = f"{self.seconds:7.1f} s" if self.seconds else " " * 9
        return f"{self.case.name:<22} {self.status:<23} {secs}  {self.detail}".rstrip()


def mask(text: str, masks: tuple[tuple[str, str], ...]) -> str:
    for pattern, repl in masks:
        text = re.sub(pattern, repl, text, flags=re.M)
    return text


def decode(data: bytes) -> str:
    """Text for comparison; invalid UTF-8 bytes stay distinct (surrogateescape), never replaced."""
    return data.decode("utf-8", "surrogateescape")


def first_difference(got: str, want: str) -> str:
    """'' when equal; otherwise where the first difference is, with both lines shortened."""
    if got == want:
        return ""
    g, w = got.split("\n"), want.split("\n")
    for i, (a, b) in enumerate(zip(g, w), start=1):
        if a != b:
            return f"line {i}: got {a[:70]!r}, committed {b[:70]!r}"
    return f"got {len(g)} lines, committed {len(w)}"


def compare(got: bytes, want: bytes, masks: tuple[tuple[str, str], ...]) -> str:
    """'' when equal (byte for byte without masks, as text after them); else the first difference."""
    if not masks:
        return "" if got == want else (first_difference(decode(got), decode(want)) or "bytes differ")
    return first_difference(mask(decode(got), masks), mask(decode(want), masks))


OPEN_LOG = "TBS_REPRODUCE_OPEN_LOG"
# R1: written as sitecustomize.py into a temporary directory that _env puts first on PYTHONPATH,
# so the driver and every Python process it starts load it. Each process records every path given
# to an "open" audit event and, at exit, the file of every module it has loaded, as one JSON file
# in the directory OPEN_LOG names. It prints nothing and catches its own errors. A sitecustomize
# found further along sys.path still runs after it.
OPEN_HOOK = '''\
import atexit, json, os, sys


def _tbs_reproduce_hook():
    log = os.environ.get("TBS_REPRODUCE_OPEN_LOG")
    if not log:
        return
    seen = set()

    def hook(event, args):
        if event == "open" and args and isinstance(args[0], (str, bytes, os.PathLike)):
            try:
                flags = args[2] if len(args) > 2 else 0
                if isinstance(flags, int) and (flags & getattr(os, "O_ACCMODE", 3)) == os.O_WRONLY:
                    return  # Q3: an open that only writes reads no input
                seen.add(os.path.abspath(os.fsdecode(args[0])))
            except Exception:
                pass

    sys.addaudithook(hook)

    def dump():
        try:
            files = set(seen)
            for module in list(sys.modules.values()):
                name = getattr(module, "__file__", None)
                if isinstance(name, str):
                    files.add(os.path.abspath(name))
            record = {"pid": os.getpid(), "ppid": os.getppid(), "files": sorted(files)}
            with open(os.path.join(log, "%d.json" % os.getpid()), "w", encoding="utf-8") as fh:
                json.dump(record, fh)
        except Exception:
            pass

    atexit.register(dump)


def _tbs_reproduce_chain():
    try:
        import importlib.machinery
        import importlib.util
        here = os.path.dirname(os.path.abspath(__file__))
        rest = [p for p in sys.path if os.path.abspath(p or os.curdir) != here]
        spec = importlib.machinery.PathFinder.find_spec("sitecustomize", rest)
    except Exception:
        return
    if spec is not None and spec.loader is not None:
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)


_tbs_reproduce_hook()
_tbs_reproduce_chain()
'''


def _env(hook_dir: Path | None = None, log_dir: Path | None = None) -> dict[str, str]:
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    if hook_dir is not None and log_dir is not None:  # R1
        env["PYTHONPATH"] = os.pathsep.join([str(hook_dir), *filter(None, [env.get("PYTHONPATH")])])
        env[OPEN_LOG] = str(log_dir)
    return env


def opened_files(log_dir: Path, base: Path, parent: int | None = None) -> tuple[str, ...] | None:
    """The files under ``base`` that the hook's records name, as tree paths (R1), outside ``.git``
    and ``__pycache__``: files, and paths where nothing exists now, so that git can report a
    tracked input the run tried to open after it was deleted (Q6, fourth review); not directories.
    None when no record comes from the driver's own process (a child of ``parent``, by default this
    process)."""
    parent = os.getpid() if parent is None else parent
    real = os.path.realpath(base)
    found: set[str] = set()
    driver = False
    for log in sorted(log_dir.glob("*.json")):
        try:
            record = json.loads(log.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        driver = driver or record.get("ppid") == parent
        for name in record.get("files", []):
            path = os.path.realpath(name)
            if not path.startswith(real + os.sep) or (os.path.lexists(path) and not os.path.isfile(path)):
                continue
            rel = Path(os.path.relpath(path, real)).as_posix()
            if "__pycache__" not in rel.split("/") and not rel.startswith(".git/"):
                found.add(rel)
    return tuple(sorted(found)) if driver else None


def _copy_tree(root: Path, dest: Path) -> None:
    for d in SANDBOX_DIRS:
        if (root / d).is_dir():
            shutil.copytree(root / d, dest / d, ignore=shutil.ignore_patterns("__pycache__"))


def tree_files(root: Path = ROOT) -> list[str]:
    """The tree a run must leave as it was (W5): every file git tracks under ``root`` and every
    untracked file git does not ignore; without git, every file outside ``.git`` and
    ``__pycache__``."""
    try:
        cp = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                            cwd=root, capture_output=True, timeout=60)
        if cp.returncode == 0:
            return sorted({os.fsdecode(f) for f in cp.stdout.split(b"\0") if f})
    except (OSError, subprocess.TimeoutExpired):
        pass
    found = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in (".git", "__pycache__")]
        found += [Path(dirpath, f).relative_to(root).as_posix() for f in filenames]
    return sorted(found)


def tree_state(root: Path = ROOT) -> dict[str, str]:
    """Each file of ``tree_files`` with its sha256 ("missing" for a tracked file that is gone)."""
    state = {}
    for rel in tree_files(root):
        p = root / rel
        try:
            state[rel] = hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else "missing"
        except OSError as e:
            state[rel] = f"unreadable ({type(e).__name__})"
    return state


def tree_changes(before: dict[str, str], after: dict[str, str], skip: tuple[str, ...] | list[str] = ()
                 ) -> list[str]:
    """The files that differ between two tree states, as problems; ``skip`` names files whose
    change is reported elsewhere (the case's committed files)."""
    changed = []
    for rel in sorted(set(before) | set(after)):
        a, b = before.get(rel, "missing"), after.get(rel, "missing")
        if a != b and rel not in skip:
            changed.append(f"{rel} ({'added' if a == 'missing' else 'deleted' if b == 'missing' else 'changed'})")
    if not changed:
        return []
    more = f" and {len(changed) - 5} more" if len(changed) > 5 else ""
    return [f"the tree changed while the driver ran: {', '.join(changed[:5])}{more}"]


def copy_state(root: Path) -> dict[str, str]:
    """R4: every file of a sandbox copy (outside ``.git`` and ``__pycache__``) with its sha256. A
    symbolic link is recorded by its target text and never followed, a special file (such as a
    FIFO) is never read, and an empty directory is recorded too (the fifth review's F3: a dangling
    link made this raise, and a new link to a directory or a new empty directory went unseen)."""
    state = {}
    for dirpath, dirnames, filenames in os.walk(root):
        here = Path(dirpath)
        if here != root and not dirnames and not filenames:
            state[here.relative_to(root).as_posix() + "/"] = "empty directory"  # F3
        dirnames[:] = [d for d in dirnames if d not in (".git", "__pycache__")]
        for name in [d for d in dirnames if (here / d).is_symlink()] + filenames:  # F3: links to folders
            p = here / name
            try:
                state[p.relative_to(root).as_posix()] = (
                    f"link {os.readlink(p)}" if p.is_symlink()
                    else hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else "special file")
            except OSError as e:
                state[p.relative_to(root).as_posix()] = f"unreadable ({type(e).__name__})"
    return state


def copy_changes(before: dict[str, str], after: dict[str, str], skip: tuple[str, ...] = ()) -> list[str]:
    """R4: the files of a sandbox copy, other than the sandboxed ones (``skip``, checked apart),
    that the driver changed, added or deleted, as problems."""
    return [p.replace("the tree changed while the driver ran", "the driver changed other files of its copy", 1)
            for p in tree_changes(before, after, skip)]


@dataclasses.dataclass
class _Run:
    error: str = ""  # an unexpected exit status or a timeout
    stdout: bytes = b""
    out: bytes | None = None  # the output file, when the case has one and it was written
    sandbox_changed: list[str] = dataclasses.field(default_factory=list)
    copy_changes: list[str] = dataclasses.field(default_factory=list)  # R4
    seconds: float = 0.0
    opened: tuple[str, ...] | None = None  # R1


def _execute(case: Case, root: Path, before: dict[str, bytes]) -> _Run:
    """Run the driver with the open hook (R1); read its output file, the hook's records and the
    sandboxed files before the temp dir goes."""
    t0 = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="tbs-reproduce-") as tmp_name:
        tmp = Path(tmp_name)
        cwd = root
        if case.sandbox:
            cwd = tmp / "tree"
            _copy_tree(root, cwd)
        out_path = tmp / "out" if OUT in case.args else None
        hook_dir, log_dir = tmp / "hook", tmp / "opened"
        hook_dir.mkdir()
        log_dir.mkdir()
        (hook_dir / "sitecustomize.py").write_text(OPEN_HOOK, encoding="utf-8")
        copy_before = copy_state(cwd) if case.sandbox else None  # R4: the whole copy, not only the sandboxed files
        try:
            proc = subprocess.run(case.command(str(out_path) if out_path else None), cwd=cwd,
                                  capture_output=True, timeout=case.timeout, env=_env(hook_dir, log_dir))
        except subprocess.TimeoutExpired:
            return _Run(error=f"timed out after {case.timeout:.0f} s", seconds=time.monotonic() - t0)
        run = _Run(stdout=proc.stdout, seconds=time.monotonic() - t0, opened=opened_files(log_dir, cwd))
        if proc.returncode != case.exit_code:
            err = decode(proc.stderr or proc.stdout).strip().splitlines()
            last = err[-1][:120] if err else ""
            run.error = f"exit {proc.returncode} (expected {case.exit_code}): {last}"
            return run
        if out_path is not None and out_path.is_file():
            run.out = out_path.read_bytes()
        for rel in case.sandbox:
            copy = cwd / rel
            if not copy.is_file() or copy.read_bytes() != before[rel]:
                run.sandbox_changed.append(rel)
        if copy_before is not None:
            run.copy_changes = copy_changes(copy_before, copy_state(cwd), case.sandbox)  # R4
    return run


def run_case(case: Case, root: Path = ROOT, local: bool = False) -> Result:
    """Run one case's driver and compare its output with the committed files under ``root``.

    A missing committed file is reported first, also for a case that is not reproducible or needs
    local transcripts (V5, W9). The tree is hashed before and after the run (W5)."""
    missing = [rel for rel in case.committed() if not (root / rel).is_file()]
    if missing:
        return Result(case, MISSING, ", ".join(missing))
    if case.unreproducible:
        return Result(case, UNREPRODUCIBLE, case.unreproducible)
    if case.needs_local and not local:
        return Result(case, LOCAL)
    tree = tree_state(root)
    before = {rel: (root / rel).read_bytes() for rel in case.committed()}  # read before the driver runs
    run = _execute(case, root, before)
    changes = tree_changes(tree, tree_state(root), case.committed())
    if run.error:
        return Result(case, ERROR, "; ".join([run.error, *changes]), run.seconds, run.stdout, run.opened)
    problems = []
    for rel, data in before.items():
        if not (root / rel).is_file() or (root / rel).read_bytes() != data:
            problems.append(f"the driver changed the committed file {rel}")
    problems += changes
    if case.stdout:
        diff = compare(run.stdout, before[case.stdout], case.masks)
        if diff:
            problems.append(f"stdout vs {case.stdout}: {diff}")
    if case.out:
        if run.out is None:
            problems.append(f"no output file written for {case.out}")
        else:
            diff = compare(run.out, before[case.out], case.out_masks)
            if diff:
                problems.append(f"{case.out}: {diff}")
    problems += [f"the driver left {rel} different from the tree's" for rel in run.sandbox_changed]
    problems += run.copy_changes  # R4
    if problems:
        return Result(case, DIFFERS, "; ".join(problems), run.seconds, run.stdout, run.opened)
    return Result(case, MATCH, "", run.seconds, run.stdout, run.opened)


def select(names: list[str] | None, cases: tuple[Case, ...] = CASES) -> list[Case]:
    """Cases whose name equals, or starts with NAME + '/', one of ``names`` (all when empty)."""
    if not names:
        return list(cases)
    picked = [c for c in cases if any(c.name == n or c.name.startswith(n + "/") for n in names)]
    unknown = [n for n in names if not any(c.name == n or c.name.startswith(n + "/") for c in cases)]
    if unknown:
        raise SystemExit(f"unknown case: {', '.join(unknown)}")
    return picked


def capture(case: Case, root: Path = ROOT, force: bool = False) -> str:
    """Write a missing capture under EXPECTED_DIR from one run whose other checks pass."""
    if not case.stdout.startswith(EXPECTED_DIR + "/"):
        return f"{case.name}: compares with the record's own file {case.stdout or case.out}; nothing to capture"
    path = root / case.stdout
    if path.exists() and not force:
        return f"{case.name}: {case.stdout} exists; not overwritten (use --force, and record why)"
    if case.needs_local or case.unreproducible:
        return f"{case.name}: reads local transcripts or a lost input; not captured"
    others = [rel for rel in case.committed() if rel != case.stdout]
    missing = [rel for rel in others if not (root / rel).is_file()]
    if missing:
        return f"{case.name}: missing {', '.join(missing)}; not captured"
    before = {rel: (root / rel).read_bytes() for rel in others}
    tree = tree_state(root)
    run = _execute(case, root, before)
    changes = tree_changes(tree, tree_state(root), others)
    if run.error:
        return f"{case.name}: {'; '.join([run.error, *changes])}; not captured"
    problems = [f"rewrote {rel}" for rel in run.sandbox_changed] + run.copy_changes  # R4
    problems += [f"changed {rel}" for rel in others
                 if not (root / rel).is_file() or (root / rel).read_bytes() != before[rel]]  # W10
    problems += changes
    if case.out:
        if run.out is None:
            problems.append(f"wrote no {case.out}")
        elif compare(run.out, before[case.out], case.out_masks):
            problems.append(f"its output file differs from {case.out}")
    if problems:
        return f"{case.name}: {'; '.join(problems)}; not captured"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(run.stdout)
    return f"{case.name}: wrote {case.stdout} ({len(run.stdout)} bytes)"


HARNESS = ("research/reproduce/__init__.py", "research/reproduce/__main__.py")
MODULE_NAME = re.compile(r"[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+")  # a dotted module name


def module_file(name: str, root: Path = ROOT, gone: frozenset[str] | set[str] = frozenset()) -> str:
    """The tree file that holds a dotted module name ('' when none does, as for the stdlib): the
    package's ``__init__.py`` before a module file of the same name, as Python imports it (R6); a
    tracked file deleted from the tree (``gone``) still counts, so that it is reported (R3)."""
    base = Path(root, *name.split("."))
    for path in (base / "__init__.py", base.parent / f"{base.name}.py"):
        rel = path.relative_to(root).as_posix()
        if path.is_file() or rel in gone:
            return rel
    return ""


def named_modules(path: Path, module: str) -> set[str]:
    """The dotted names a source file imports (relative imports resolved against ``module``), and
    each string constant that is a dotted name or "module:attribute", since the code may import it
    by name at run time (an argparse default such as ``research.benchmarks.checker_v2``, or a
    render spec)."""
    tree = ast.parse(path.read_bytes(), filename=str(path))
    package = module.split(".") if path.name == "__init__.py" else module.split(".")[:-1]
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level:
                if node.level - 1 > len(package):
                    continue
                base = ".".join([*package[:len(package) - (node.level - 1)], *([base] if base else [])])
            if base:
                names.add(base)
                names.update(f"{base}.{a.name}" for a in node.names if a.name != "*")
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            name = node.value.partition(":")[0]
            if MODULE_NAME.fullmatch(name):
                names.add(name)
    return names


def imports(module: str, root: Path = ROOT, memo: dict[str, set[str]] | None = None,
            gone: frozenset[str] | set[str] = frozenset()) -> list[str]:
    """The tree files a module rests on (W7): its own file, every tree module it names
    (``named_modules``), directly or through other tree modules, and each package's
    ``__init__.py`` on the way. Sources are parsed, never imported. ``gone``: see ``module_file``."""
    memo = {} if memo is None else memo
    files: set[str] = set()
    seen: set[str] = set()
    todo = [module]
    while todo:
        parts = todo.pop().split(".")
        for i in range(1, len(parts) + 1):  # importing a.b.c also runs a/__init__.py and a/b/__init__.py
            name = ".".join(parts[:i])
            if name in seen:
                continue
            seen.add(name)
            rel = module_file(name, root, gone)
            if not rel:
                continue
            files.add(rel)
            if rel not in memo:
                try:
                    memo[rel] = named_modules(root / rel, name)
                except (OSError, SyntaxError, ValueError):
                    memo[rel] = set()
            todo.extend(memo[rel])
    return sorted(files)


def inputs(case: Case, root: Path = ROOT, memo: dict[str, set[str]] | None = None,
           gone: frozenset[str] | set[str] = frozenset()) -> list[str]:
    """The tree files a case's result rests on, as far as the sources show (W7): its compared
    files, its driver and the tree modules it rests on (``imports``), each argument that is a tree
    file or names a tree module (with that module's imports), its record, and each record its
    links cite. Not found: a data file the code opens by a path it builds, or a module named only
    in a data file; the run's open hook records those (R1). ``gone``: see ``module_file``."""
    memo = {} if memo is None else memo
    found = {*case.committed(), case.driver_file(), *imports(case.module, root, memo, gone), case.record}
    found.update(link[0] for link in (*case.quotes, *case.facts, *case.counts))
    for arg in case.args:
        if arg == OUT or os.path.isabs(arg):
            continue
        if (root / arg).is_file():
            found.add(Path(arg).as_posix())
        elif MODULE_NAME.fullmatch(arg.partition(":")[0]):
            found.update(imports(arg.partition(":")[0], root, memo, gone))
    return sorted(found)


def _git(root: Path, args: list[str]) -> bytes | None:
    try:
        cp = subprocess.run(["git", "--literal-pathspecs", *args], cwd=root, capture_output=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return cp.stdout if cp.returncode == 0 else None


def porcelain(out: bytes) -> list[tuple[str, str]]:
    """(status, path) entries of ``git status --porcelain -z``: paths unquoted (R8); a rename's or
    copy's original path is skipped."""
    fields, entries, i = out.split(b"\0"), [], 0
    while i < len(fields):
        field = fields[i]
        i += 1
        if len(field) < 4:
            continue
        code = field[:2].decode("ascii", "replace")
        entries.append((code, os.fsdecode(field[3:])))
        if "R" in code or "C" in code:
            i += 1
    return entries


def uncommitted(cases: list[Case], root: Path = ROOT, opened: dict[str, tuple[str, ...]] | None = None
                ) -> list[str] | None:
    """The inputs that git reports as not committed unchanged, sorted (None without git). The
    inputs are each case's static inputs (``inputs``), the files its run opened (``opened``, case
    name to tree paths; R1), and the harness files. A deleted tracked input counts (R3), a deletion
    staged with ``git rm`` too (Q1, fourth review). An input git ignores counts (R2), marked
    " (ignored)", unless it is only a file that a case needing local transcripts opened at run
    time."""
    opened = opened or {}
    listing = _git(root, ["ls-files", "-z", "--deleted"])
    if listing is None:
        return None
    deleted = {os.fsdecode(p) for p in listing.split(b"\0") if p}
    at_head = _git(root, ["ls-tree", "-r", "-z", "--name-only", "HEAD"]) or b""  # none before a first commit
    deleted.update(p for p in (os.fsdecode(f) for f in at_head.split(b"\0") if f) if not (root / p).exists())  # Q1
    gone = frozenset(deleted)
    memo: dict[str, set[str]] = {}
    strict, local = set(HARNESS), set()
    for c in cases:
        strict.update(inputs(c, root, memo, gone))
        (local if c.needs_local else strict).update(opened.get(c.name) or ())
    paths = sorted(strict | local)
    out = _git(root, ["status", "--porcelain", "-z", "--untracked-files=all", "--ignored", "--", *paths])
    if out is None:
        return None
    found = []
    for code, path in porcelain(out):
        if code != "!!":
            found.append(path)
        elif path in strict:
            found.append(f"{path} (ignored)")
    return sorted(found)


def head(root: Path = ROOT) -> str:
    try:
        cp = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return "unknown"
    return cp.stdout.strip() if cp.returncode == 0 else "unknown"


def summary(results: list[Result]) -> str:
    counts = {s: sum(r.status == s for r in results) for s in STATUSES}
    parts = [f"{counts[s]} {s}" for s in STATUSES if counts[s]]
    return f"{len(results)} cases: " + ", ".join(parts)
