"""EXP-0031 secondary measure: how much of each delivered runner handoff repeats the previous
handoff the runner delivered in the same mode (ADR-0004 section 6, the standing-package candidate).

Deterministic, no model calls. Each session's delivered handoff is read from its transcript with
EXP-0022's extraction. Only derived numbers and sha256 hashes are written; handoff text never
leaves this process.

    python3 -m research.experiments.exp_0031_standing --cycle 2 --out research/experiments/EXP-0031/standing.json

The registered definitions are in research/experiments/EXP-0031-cycle2-handoff-comparison.md:
- line measure: each normalized non-blank line of the later handoff is verbatim (it occurs in the
  earlier one), near (at least 40 characters, and some earlier line of at least 40 characters has
  SequenceMatcher(None, earlier_line, later_line, autojunk=False).ratio() >= 0.8) or new; shares
  are of the later handoff's normalized line characters;
- section measure: a section is a markdown heading line plus the lines up to the next heading, keyed
  by the heading's first backticked token (a rendered packet's concept id) or else the heading text;
  each later section is unchanged (same key, identical normalized text), changed (key present, text
  differs) or new; shares are of section characters. Text before the first heading is in no section.

Markdown follows CommonMark where it matters here (version after the independent review, before
the registered run): an ATX heading is up to 3 spaces, 1 to 6 '#', then a space, a tab or the line
end; a fence is up to 3 spaces and 3 or more backticks or tildes, a backtick fence's info string
holds no backtick, and it closes on a line of the same character at least as long; headings inside
a fence are not headings. The heading text drops the '#' marks and any closing '#' sequence.
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import statistics
import subprocess
import sys
from pathlib import Path
from typing import Any, Iterable, Iterator

from research.experiments import exp_0022 as x22

REPO = Path(__file__).resolve().parents[2]
NEAR_RATIO = 0.8
NEAR_MIN_CHARS = 40
ATX = re.compile(r"^ {0,3}(#{1,6})(?=[ \t]|$)(.*)$")
CLOSING = re.compile(r"(?:^|[ \t]+)#+[ \t]*$")
FENCE_OPEN = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
FENCE_CLOSE = re.compile(r"^ {0,3}(`{3,}|~{3,})[ \t]*$")
TICKED = re.compile(r"`([^`]+)`")
MODES = ("tbs", "nl")


def norm(line: str) -> str:
    """A line with surrounding whitespace stripped and internal runs collapsed to one space."""
    return " ".join(line.split())


def content_lines(text: str) -> list[str]:
    """The normalized non-blank lines of a text."""
    return [n for n in (norm(raw) for raw in text.splitlines()) if n]


def is_near(line: str, pool: list[str], sm: difflib.SequenceMatcher) -> bool:
    """True if the line has at least NEAR_MIN_CHARS characters and some pool line reaches the
    ratio. `sm` carries the later line as its second sequence (indexed once)."""
    if len(line) < NEAR_MIN_CHARS:
        return False
    sm.set_seq2(line)
    for earlier in pool:
        sm.set_seq1(earlier)
        if sm.real_quick_ratio() >= NEAR_RATIO and sm.quick_ratio() >= NEAR_RATIO and sm.ratio() >= NEAR_RATIO:
            return True
    return False


def _classes(counts: dict[str, list[int]]) -> dict[str, Any]:
    total = sum(v[1] for v in counts.values())
    out: dict[str, Any] = {"units": sum(v[0] for v in counts.values()), "chars": total}
    for k, (units, chars) in counts.items():
        out[f"{k}_units"] = units
        out[f"{k}_chars"] = chars
        out[f"{k}_share"] = round(chars / total, 4) if total else None
    return out


def line_carry(earlier: str, later: str) -> dict[str, Any]:
    """Classify each line of `later` as verbatim, near or new against `earlier`."""
    prev = content_lines(earlier)
    prev_set = set(prev)
    pool = [p for p in prev if len(p) >= NEAR_MIN_CHARS]
    sm = difflib.SequenceMatcher(None, autojunk=False)
    counts = {"verbatim": [0, 0], "near": [0, 0], "new": [0, 0]}
    for line in content_lines(later):
        cls = "verbatim" if line in prev_set else "near" if is_near(line, pool, sm) else "new"
        counts[cls][0] += 1
        counts[cls][1] += len(line)
    return _classes(counts)


def _fence_open(raw: str) -> tuple[str, int] | None:
    m = FENCE_OPEN.match(raw)
    if not m:
        return None
    run, info = m.group(1), m.group(2)
    if run[0] == "`" and "`" in info:
        return None                                    # an inline code span, not a fence
    return run[0], len(run)


def _fence_close(raw: str, char: str, length: int) -> bool:
    m = FENCE_CLOSE.match(raw)
    return bool(m) and m.group(1)[0] == char and len(m.group(1)) >= length


def scan(text: str) -> Iterator[tuple[str, str | None]]:
    """(raw line, heading text or None) for each line; headings inside a fence are not headings."""
    fence: tuple[str, int] | None = None
    for raw in text.splitlines():
        heading = None
        if fence:
            if _fence_close(raw, *fence):
                fence = None
        else:
            opened = _fence_open(raw)
            if opened:
                fence = opened
            else:
                m = ATX.match(raw)
                if m:
                    heading = m.group(2)
        yield raw, heading


def heading_key(heading: str) -> str:
    """The heading's first backticked token, else its text without a closing '#' sequence."""
    ticked = TICKED.search(heading)
    return ticked.group(1) if ticked else norm(CLOSING.sub("", heading))


def sections(text: str) -> list[tuple[str, tuple[str, ...]]]:
    """(key, normalized non-blank lines, heading line first) per section, in order."""
    out: list[tuple[str, list[str]]] = []
    key: str | None = None
    body: list[str] = []
    for raw, heading in scan(text):
        if heading is not None:
            if key is not None:
                out.append((key, body))
            key, body = heading_key(heading), []
        line = norm(raw)
        if line and key is not None:
            body.append(line)
    if key is not None:
        out.append((key, body))
    return [(k, tuple(b)) for k, b in out]


def multi_ticked_headings(text: str) -> int:
    """Headings with two or more backticked tokens, where the first may not be a concept id."""
    return sum(1 for _, h in scan(text) if h is not None and len(TICKED.findall(h)) >= 2)


def section_carry(earlier: str, later: str) -> dict[str, Any]:
    """Classify each section of `later` as unchanged, changed or new against `earlier`."""
    prev: dict[str, set[tuple[str, ...]]] = {}
    for key, lines in sections(earlier):
        prev.setdefault(key, set()).add(lines)
    counts = {"unchanged": [0, 0], "changed": [0, 0], "new": [0, 0]}
    for key, lines in sections(later):
        cls = "unchanged" if lines in prev.get(key, set()) else "changed" if key in prev else "new"
        counts[cls][0] += 1
        counts[cls][1] += sum(len(x) for x in lines)
    out = _classes(counts)
    out["outside_chars"] = sum(len(x) for x in content_lines(later)) - out["chars"]
    return out


def same_mode_pairs(items: list[dict[str, Any]]) -> list[tuple[str, int, int]]:
    """(mode, earlier, later) for consecutive sessions that received the same mode."""
    out = []
    for mode in MODES:
        s = sorted(it["session"] for it in items if it["mode"] == mode)
        out += [(mode, s[i], s[i + 1]) for i in range(len(s) - 1)]
    return out


def delivered(repo: Path, transcripts: Path, cycle: int, sessions: Iterable[int]) -> list[dict[str, Any]]:
    """Each session's ledger mode and the handoff its transcript's runner prompt delivered."""
    ledger = {e["session"]: e for e in x22.read_jsonl(repo / "orchestrator/token_ledger/ledger.jsonl")
              if e.get("cycle") == cycle}
    out = []
    for n in sorted(sessions):
        rec = json.loads((repo / "orchestrator/state/sessions" / f"session_{n:04d}.json").read_text(encoding="utf-8"))
        tpath = transcripts / f"{rec['session_id']}.jsonl"
        rows = x22.read_jsonl(tpath) if tpath.exists() else []
        prompt_mode, text = x22.extract_handoff(x22.first_prompt(rows) or "")
        out.append({"session": n, "mode": ledger[n]["mode"], "prompt_mode": prompt_mode, "text": text,
                    "transcript_sha256": x22.sha256_file(tpath)})
    return out


def _median(xs: list[float]) -> float | None:
    return round(statistics.median(xs), 4) if xs else None


def measure(items: list[dict[str, Any]]) -> dict[str, Any]:
    by = {it["session"]: it for it in items}
    pairs = []
    for mode, a, b in same_mode_pairs(items):
        ta, tb = by[a]["text"], by[b]["text"]
        row: dict[str, Any] = {"mode": mode, "earlier": a, "later": b,
                               "available": ta is not None and tb is not None}
        if row["available"]:
            row.update({"earlier_sha256": x22.sha256_text(ta), "later_sha256": x22.sha256_text(tb),
                        "earlier_chars": len(ta), "later_chars": len(tb),
                        "later_multi_ticked_headings": multi_ticked_headings(tb),
                        "line": line_carry(ta, tb), "section": section_carry(ta, tb)})
        pairs.append(row)
    summary: dict[str, Any] = {}
    for mode in MODES:
        mine = [p for p in pairs if p["mode"] == mode and p["available"]]
        s: dict[str, Any] = {"pairs": len(mine), "later_chars_median": _median([p["later_chars"] for p in mine])}
        for level, classes in (("line", ("verbatim", "near", "new")), ("section", ("unchanged", "changed", "new"))):
            total = sum(p[level]["chars"] for p in mine)
            for c in classes:
                s[f"{level}_{c}_share_median"] = _median([p[level][f"{c}_share"] for p in mine
                                                          if p[level][f"{c}_share"] is not None])
                s[f"{level}_{c}_share_pooled"] = (round(sum(p[level][f"{c}_chars"] for p in mine) / total, 4)
                                                  if total else None)
        summary[mode] = s
    return {"pairs": pairs, "summary": summary}


def _share(x: float | None) -> str:
    return "-" if x is None else f"{x:.3f}"


def table(results: dict[str, Any]) -> str:
    lines = ["| Pair | Mode | Later chars | Lines verbatim / near / new | Sections unchanged / changed / new |",
             "|---|---|---|---|---|"]
    for p in results["pairs"]:
        if not p["available"]:
            lines.append(f"| {p['earlier']} to {p['later']} | {p['mode']} | unavailable | - | - |")
            continue
        ln, sc = p["line"], p["section"]
        lines.append(f"| {p['earlier']} to {p['later']} | {p['mode']} | {p['later_chars']:,} | "
                     f"{_share(ln['verbatim_share'])} / {_share(ln['near_share'])} / {_share(ln['new_share'])} | "
                     f"{_share(sc['unchanged_share'])} / {_share(sc['changed_share'])} / {_share(sc['new_share'])} |")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m research.experiments.exp_0031_standing")
    ap.add_argument("--cycle", type=int, default=2)
    ap.add_argument("--sessions", help="sessions, e.g. 25-35 (default: every ledger session of the cycle)")
    ap.add_argument("--transcripts", help="transcript directory (default: Claude Code's for this repo)")
    ap.add_argument("--out", help="write results JSON here")
    a = ap.parse_args(argv)
    sessions = x22.parse_sessions(a.sessions) if a.sessions else x22.cycle_sessions(REPO, a.cycle)
    transcripts = Path(a.transcripts) if a.transcripts else x22.transcript_dir(REPO)
    items = delivered(REPO, transcripts, a.cycle, sessions)
    results = {"experiment": "EXP-0031", "measure": "standing", "cycle": a.cycle, "sessions": sessions,
               "parameters": {"near_ratio": NEAR_RATIO, "near_min_chars": NEAR_MIN_CHARS},
               "modes": {str(it["session"]): {"ledger": it["mode"], "prompt": it["prompt_mode"],
                                              "handoff_chars": len(it["text"]) if it["text"] is not None else None}
                         for it in items},
               **measure(items),
               "sources": {"head": subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"],
                                                  capture_output=True, text=True).stdout.strip(),
                           "code": x22.sha256_file(Path(__file__)),
                           "ledger": x22.sha256_file(REPO / "orchestrator/token_ledger/ledger.jsonl"),
                           "transcripts": {str(it["session"]): it["transcript_sha256"] for it in items}}}
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(results, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(table(results))
    print(json.dumps(results["summary"], indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
