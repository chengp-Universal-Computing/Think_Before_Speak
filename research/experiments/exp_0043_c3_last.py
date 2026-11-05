"""EXP-0043: the last sender's C3 pair (session 50), recomputed from the committed copies.

    python3 -m research.experiments.exp_0043_c3_last

C3 compares one sender's two handoff forms. For the last session of the window, EXP-0022's driver
(``exp_0022.py``, frozen) reads ``orchestrator/state/handoff.json`` and ``handoff.md``, which the
next session overwrites, so EXP-0043/results is not reproducible. EXP-0043 committed session 50's
two files, with their sha256, in ``research/experiments/EXP-0043/handoffs/``. This driver applies
the frozen driver's rule to those copies (``exp_0022.py`` lines 461 to 468): the packet's length
as ``tbs.composer.ConceptPacket.from_json(...).render_markdown()`` renders it, against the prose
note's length, in characters, and the ratio rounded to 4 places. It then checks the pair and the
two files' sha256 against the committed ``EXP-0043/results.json``. No transcript is read.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SENDER = 50
FOLDER = "research/experiments/EXP-0043"
PACKET = f"{FOLDER}/handoffs/session_50_handoff.json"
NOTE = f"{FOLDER}/handoffs/session_50_handoff.md"
RESULTS = f"{FOLDER}/results.json"


def pair(root: Path = ROOT) -> dict:
    """The sender's pair, as exp_0022 builds it for the last session ("both files on disk")."""
    from tbs.composer import ConceptPacket
    packet = (root / PACKET).read_text(encoding="utf-8")
    note = (root / NOTE).read_text(encoding="utf-8")
    rendered = ConceptPacket.from_json(packet).render_markdown()
    return {"sender": SENDER, "tbs_chars": len(rendered), "nl_chars": len(note),
            "ratio": round(len(rendered) / len(note), 4),
            "sha256": {"json": hashlib.sha256((root / PACKET).read_bytes()).hexdigest(),
                       "md": hashlib.sha256((root / NOTE).read_bytes()).hexdigest()}}


def check(got: dict, results: dict) -> list[str]:
    """Where the pair disagrees with results.json (empty when it agrees)."""
    problems = []
    rows = [m for m in results.get("matched_sender", []) if m.get("sender") == got["sender"]]
    if len(rows) != 1:
        return [f"results.json has {len(rows)} pairs for sender {got['sender']}"]
    for key in ("tbs_chars", "nl_chars", "ratio"):
        if rows[0].get(key) != got[key]:
            problems.append(f"{key}: {got[key]} here, {rows[0].get(key)} in results.json")
    if rows[0].get("source") != "both files on disk":
        problems.append(f"source: {rows[0].get('source')!r} in results.json")
    hashes = results.get("sources", {}).get(f"session_{got['sender']}_handoffs")
    if hashes != got["sha256"]:
        problems.append(f"sha256: {got['sha256']} here, {hashes} in results.json")
    return problems


def main(argv: list[str] | None = None) -> int:
    argparse.ArgumentParser(description=__doc__.split("\n")[0]).parse_args(argv)
    got = pair()
    problems = check(got, json.loads((ROOT / RESULTS).read_text(encoding="utf-8")))
    print(f"sender {got['sender']}: packet {got['tbs_chars']:,} chars, prose {got['nl_chars']:,} chars, "
          f"ratio {got['ratio']:.2f} ({got['ratio']})")
    print(f"packet sha256 {got['sha256']['json']}")
    print(f"prose sha256 {got['sha256']['md']}")
    print("results.json: " + ("; ".join(problems) if problems else "the same pair and the same two sha256"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    raise SystemExit(main())
