"""EXP-0048: the last sender's C3 pair (session 64), and sender 63's, from the committed copies.

    python3 -m research.experiments.exp_0048_c4_last

Drafted by runner session 64 (git-ignored); placed here by runner session 65 after EXP-0048's
registered run (03:49:16Z to 03:49:38Z on 2026-11-05), whose last sender is 64. It is EXP-0043's
c3-last driver (``exp_0043_c3_last.py``) with the sender, the folder and one extra pair changed.

C3 compares one sender's two handoff forms. For the last session of the window, EXP-0022's driver
(``exp_0022.py``, frozen) reads ``orchestrator/state/handoff.json`` and ``handoff.md``, which the
next session overwrites, so EXP-0048/results is not reproducible. EXP-0048 committed the last
sender's two files, with their sha256, in ``research/experiments/EXP-0048/handoffs/``. This driver
applies the frozen driver's rule to those copies (``exp_0022.py`` lines 464 to 468): the packet's
length as ``tbs.composer.ConceptPacket.from_json(...).render_markdown()`` renders it, against the
prose note's length, in characters, and the ratio rounded to 4 places. It then checks the pair and
the two files' sha256 against the committed ``EXP-0048/results.json``.

It also prints sender 63's pair, by the same rule, from the copies session 64 made before it wrote
its own handoff (EXP-0048, step 0 (a)). The instrument has no pair for sender 63 (session 64
received the prose), so that pair is not checked against results.json; it is EXP-0048's
descriptive extra and decides nothing. No transcript is read.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SENDER = 64
EXTRA = 63
FOLDER = "research/experiments/EXP-0048"
RESULTS = f"{FOLDER}/results.json"
# EXP-0048, step 0 (a): the sha256 of session 63's two files, as session 64 hashed them at 02:31Z
EXTRA_SHA256 = {"json": "af36cab7a0c6f1e86260d8e06ea48dfba1d9eda50218d2a19b4bf0fda7db3ecb",
                "md": "3684a7efe269fcc507315a2bfbf08e3f254fbd0d8f6d3400d6c8144d91d58552"}


def files(sender: int) -> tuple[str, str]:
    """The committed copies of one sender's packet and prose note."""
    return (f"{FOLDER}/handoffs/session_{sender}_handoff.json", f"{FOLDER}/handoffs/session_{sender}_handoff.md")


def pair(sender: int = SENDER, root: Path = ROOT) -> dict:
    """The sender's pair, as exp_0022 builds it for the last session ("both files on disk")."""
    from tbs.composer import ConceptPacket
    packet_path, note_path = files(sender)
    packet = (root / packet_path).read_text(encoding="utf-8")
    note = (root / note_path).read_text(encoding="utf-8")
    rendered = ConceptPacket.from_json(packet).render_markdown()
    return {"sender": sender, "tbs_chars": len(rendered), "nl_chars": len(note),
            "ratio": round(len(rendered) / len(note), 4),
            "sha256": {"json": hashlib.sha256((root / packet_path).read_bytes()).hexdigest(),
                       "md": hashlib.sha256((root / note_path).read_bytes()).hexdigest()}}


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


def line(got: dict) -> str:
    return (f"sender {got['sender']}: packet {got['tbs_chars']:,} chars, prose {got['nl_chars']:,} chars, "
            f"ratio {got['ratio']:.2f} ({got['ratio']})")


def main(argv: list[str] | None = None) -> int:
    argparse.ArgumentParser(description=__doc__.split("\n")[0]).parse_args(argv)
    got = pair()
    problems = check(got, json.loads((ROOT / RESULTS).read_text(encoding="utf-8")))
    print(line(got))
    print(f"packet sha256 {got['sha256']['json']}")
    print(f"prose sha256 {got['sha256']['md']}")
    print("results.json: " + ("; ".join(problems) if problems else "the same pair and the same two sha256"))
    extra = pair(EXTRA)
    print(line(extra) + " (descriptive; the instrument has no pair for this sender)")
    print(f"packet sha256 {extra['sha256']['json']}")
    print(f"prose sha256 {extra['sha256']['md']}")
    same = extra["sha256"] == EXTRA_SHA256
    print("step 0 (a): " + ("the same two sha256" if same else f"the copies differ from {EXTRA_SHA256}"))
    return 1 if problems or not same else 0


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    raise SystemExit(main())
