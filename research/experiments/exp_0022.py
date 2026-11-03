"""EXP-0022: runner sessions compared by the handoff mode they received (observational).

Sources:
- committed: the token ledger and git history;
- git-ignored: the runner's run state and session records;
- local only: each session's Claude Code transcript (main thread).

Only derived numbers and sha256 hashes are written; transcript text never leaves this process.

    python3 -m research.experiments.exp_0022 --out research/experiments/EXP-0022/results.json
    python3 -m research.experiments.exp_0022 --report research/experiments/EXP-0022/results.json
    python3 -m research.experiments.exp_0022 --cycle 2 --out <path>     # a later cycle's sessions

The pre-registered metrics, pairings and flag rule are in
research/experiments/EXP-0022-session-handoff-comparison.md. The defaults reproduce that
registered Cycle 1 analysis (sessions 1 to 11). For a later cycle the same metrics and rule run on
that cycle's sessions, but those results are a new record, not part of EXP-0022. Run it before the
newest session's handoff files are overwritten if its matched pair is wanted.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import statistics
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

REPO = Path(__file__).resolve().parents[2]
TOKEN_FIELDS = ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
INPUT_FIELDS = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
PAIRINGS = {
    "P1": [(1, 2), (3, 4), (5, 6), (7, 8), (9, 10)],
    "P2": [(2, 3), (4, 5), (6, 7), (8, 9), (10, 11)],
}
SESSIONS = tuple(range(1, 12))
BOOTSTRAP_TESTS = 52          # unit tests on the tree the runner started from (reports/CYCLE_01.md)
NL_LIMIT = 12000              # runner.build_prompt cuts the prose handoff here
FLAG_RELATIVE = 0.20          # medians must differ by at least 20% of the nl median
EDIT_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}
EXP_RECORD = re.compile(r"^research/experiments/EXP-\d{4}[^/]*\.md$")
TRAILER = re.compile(r"TBS runner: cycle (\d+), session (\d+), handoff=(\w+)")
HANDOFF_HEAD = re.compile(r"Handoff from the previous session \(mode: (\w+)\):\n")
RULES_MARK = "\n\nRules for this session:"
WRITTEN = re.compile(r"written (\d{4}-\d{2}-\d{2}T\d{2}:\d{2})Z")
NL_FILE = "orchestrator/state/handoff.md"
TBS_FILE = "orchestrator/state/handoff.json"

# Metric name -> direction in which a value is "better" (used only to label, never to decide).
METRICS = {
    "A1_total_tokens": "lower", "A2_output_tokens": "lower", "A3_cost_usd": "lower",
    "A4_seconds": "lower", "A5_turns": "lower",
    "B1_gates_passed": "higher", "B2_committed": "higher", "B3_tests_added": "higher",
    "B4_exp_records_added": "higher", "B5_lines_changed": "higher",
    "C1_handoff_chars": "lower", "C2_handoff_words": "lower",
    "D1_s_to_first_edit": "lower", "D2_s_to_first_exp_record": "lower",
    "D3_tool_calls_before_edit": "lower", "D4_files_read_before_edit": "lower",
    "D5_tokens_before_edit": "lower", "D6_share_before_edit": "lower",
}


# ----------------------------------------------------------------- small helpers
def sha256_file(path: Path) -> str | None:
    if not path.exists():
        return None
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def parse_ts(s: str) -> float:
    return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()


def transcript_dir(repo: Path) -> Path:
    """Claude Code keeps a project's transcripts under its path with non-alphanumerics as '-'."""
    return Path.home() / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(repo))


def rel_path(path: str, repo: Path) -> str | None:
    """Repository-relative path, or None for a file outside the repository."""
    root = str(repo).rstrip("/") + "/"
    if path.startswith(root):
        return path[len(root):]
    if path and not path.startswith("/"):
        return path
    return None


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    return out


# ------------------------------------------------------------------- transcripts
def first_prompt(rows: list[dict[str, Any]]) -> str | None:
    """The runner's prompt: the first main-thread user text that carries the handoff header."""
    for r in rows:
        if r.get("type") != "user" or r.get("isSidechain"):
            continue
        c = (r.get("message") or {}).get("content")
        if isinstance(c, list):
            c = "\n".join(x.get("text", "") for x in c if isinstance(x, dict) and x.get("type") == "text")
        if isinstance(c, str) and HANDOFF_HEAD.search(c):
            return c
    return None


def extract_handoff(prompt: str) -> tuple[str | None, str | None]:
    """(mode, handoff text) from a runner prompt built from orchestrator/session_prompt.md."""
    head = HANDOFF_HEAD.search(prompt or "")
    if not head:
        return None, None
    end = prompt.rfind(RULES_MARK)
    if end < head.end():
        return head.group(1), None
    return head.group(1), prompt[head.end():end]


def tool_calls(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Main-thread tool calls in transcript order."""
    out = []
    for r in rows:
        if r.get("type") != "assistant" or r.get("isSidechain"):
            continue
        m = r.get("message") or {}
        for c in m.get("content") or []:
            if isinstance(c, dict) and c.get("type") == "tool_use":
                out.append({"ts": parse_ts(r["timestamp"]), "name": c.get("name"),
                            "input": c.get("input") or {}, "msg": m.get("id")})
    return out


def api_messages(rows: list[dict[str, Any]]) -> list[tuple[float, dict[str, Any]]]:
    """Main-thread API messages, each once: (time of its first record, usage)."""
    seen: dict[str, tuple[float, dict[str, Any]]] = {}
    for r in rows:
        if r.get("type") != "assistant" or r.get("isSidechain"):
            continue
        m = r.get("message") or {}
        mid = m.get("id")
        if mid and mid not in seen:
            seen[mid] = (parse_ts(r["timestamp"]), m.get("usage") or {})
    return list(seen.values())


def orientation(rows: list[dict[str, Any]], started_at: float, seconds: float, repo: Path) -> dict[str, Any]:
    """D1 to D6: the cost of getting from the session start to the first artifact edit."""
    calls = tool_calls(rows)
    first_edit = first_exp = None
    for i, c in enumerate(calls):
        if c["name"] not in EDIT_TOOLS:
            continue
        rel = rel_path(str(c["input"].get("file_path") or c["input"].get("notebook_path") or ""), repo)
        if rel is None or rel.startswith("orchestrator/state/"):
            continue
        if first_edit is None:
            first_edit = (i, c, rel)
        if first_exp is None and EXP_RECORD.match(rel):
            first_exp = (i, c, rel)
        if first_edit and first_exp:
            break
    out: dict[str, Any] = {k: None for k in ("D1_s_to_first_edit", "D2_s_to_first_exp_record",
                                             "D3_tool_calls_before_edit", "D4_files_read_before_edit",
                                             "D5_tokens_before_edit", "D6_share_before_edit")}
    out["first_edit_path"] = first_edit[2] if first_edit else None
    out["first_exp_record"] = first_exp[2] if first_exp else None
    out["first_exp_record_at"] = first_exp[1]["ts"] if first_exp else None
    if first_edit:
        i, c, _ = first_edit
        out["D1_s_to_first_edit"] = round(c["ts"] - started_at, 1)
        out["D3_tool_calls_before_edit"] = i
        reads = {rel_path(str(x["input"].get("file_path") or ""), repo) for x in calls[:i] if x["name"] == "Read"}
        out["D4_files_read_before_edit"] = len({r for r in reads if r})
        out["D5_tokens_before_edit"] = sum(sum(int(u.get(k) or 0) for k in TOKEN_FIELDS)
                                           for ts, u in api_messages(rows) if ts <= c["ts"])
        out["D6_share_before_edit"] = round((c["ts"] - started_at) / seconds, 4) if seconds else None
    if first_exp:
        out["D2_s_to_first_exp_record"] = round(first_exp[1]["ts"] - started_at, 1)
    return out


BASH_WRITE = re.compile(r">|\btee\b|write")


def rebuild_status(rows: list[dict[str, Any]], rel: str, repo: Path) -> tuple[str | None, str]:
    """(final content, reason) for a file rebuilt from its last Write and the Edits after it.
    The content is None when that cannot be done exactly; the reason says why."""
    text, why = None, "no Write"
    name = Path(rel).name
    for c in tool_calls(rows):
        if c["name"] == "Bash":
            cmd = str(c["input"].get("command") or "")
            if name in cmd and BASH_WRITE.search(cmd):
                why = "shell command may write it"
            continue
        if c["name"] not in EDIT_TOOLS:
            continue
        if rel_path(str(c["input"].get("file_path") or c["input"].get("notebook_path") or ""), repo) != rel:
            continue
        if c["name"] == "Write":
            text = c["input"].get("content")
            why = "ok" if isinstance(text, str) else "Write without content"
        elif c["name"] == "Edit" and why == "ok":
            old, new = c["input"].get("old_string"), c["input"].get("new_string")
            if not isinstance(old, str) or not isinstance(new, str) or not old or old not in text:
                why = "Edit does not apply"
                continue
            text = text.replace(old, new) if c["input"].get("replace_all") else text.replace(old, new, 1)
        elif c["name"] == "Edit":
            why = "Edit before any Write" if why == "no Write" else why
        else:
            why = f"{c['name']} used"
    return (text if why == "ok" else None), why


def rebuild_file(rows: list[dict[str, Any]], rel: str, repo: Path) -> str | None:
    """The file's final content, or None when it cannot be rebuilt exactly: no Write, an Edit
    that does not apply or comes before any Write, another editing tool, or a later shell
    command that names the file and may write it."""
    return rebuild_status(rows, rel, repo)[0]


def wrote_tbs_handoff(rows: list[dict[str, Any]]) -> bool:
    """True if the session ran a command that (re)built orchestrator/state/handoff.json."""
    for c in tool_calls(rows):
        cmd = str(c["input"].get("command") or "")
        if c["name"] == "Bash" and "handoff.json" in cmd and ("compose" in cmd or "build_handoff" in cmd):
            return True
        if c["name"] == "Write" and str(c["input"].get("file_path") or "").endswith(TBS_FILE):
            return True
    return False


# ---------------------------------------------------------------------------- git
GIT_LOG_FORMAT = "--format=COMMIT%x09%H%x09%B%x00"
CREATED = re.compile(r"^\s*create mode \d+ (.+)$")


def parse_numstat(log: str) -> list[dict[str, Any]]:
    """Parse `git log --numstat --summary --format=COMMIT%x09%H%x09%B%x00` output."""
    commits = []
    for chunk in log.split("COMMIT\t")[1:]:
        head, _, rest = chunk.partition("\x00")
        sha, _, body = head.partition("\t")
        files, created = [], []
        for line in rest.strip("\n").splitlines():
            m = CREATED.match(line)
            if m:
                created.append(m.group(1).strip())
                continue
            parts = line.split("\t")
            if len(parts) == 3:
                ins, dele, path = parts
                files.append((0 if ins == "-" else int(ins), 0 if dele == "-" else int(dele), path))
        m = TRAILER.search(body)
        commits.append({"sha": sha.strip(), "session": int(m.group(2)) if m else None,
                        "cycle": int(m.group(1)) if m else None, "mode": m.group(3) if m else None,
                        "files": files, "created": created})
    return commits


def git_commits(repo: Path) -> list[dict[str, Any]]:
    out = subprocess.run(["git", "-C", str(repo), "log", "--numstat", "--summary", GIT_LOG_FORMAT],
                         capture_output=True, text=True, check=True).stdout
    return parse_numstat(out)


def commit_metrics(commits: list[dict[str, Any]], session: int, cycle: int = 1,
                   exclude: Iterable[str] = ("orchestrator/token_ledger/ledger.jsonl",)) -> dict[str, Any]:
    mine = [c for c in commits if c["session"] == session and c["cycle"] == cycle]
    skip = set(exclude)
    files = [f for c in mine for f in c["files"] if f[2] not in skip]
    return {"commits": [c["sha"] for c in mine], "commit_modes": sorted({c["mode"] for c in mine}),
            "B4_exp_records_added": sum(1 for c in mine for p in c["created"] if EXP_RECORD.match(p)) if mine else None,
            "B5_lines_changed": sum(f[0] + f[1] for f in files) if mine else None,
            "py_lines_changed": sum(f[0] + f[1] for f in files if f[2].endswith(".py")) if mine else None}


# ---------------------------------------------------------------------- analysis
def median(xs: list[float]) -> float | None:
    return statistics.median(xs) if xs else None


def mode_summary(rows: list[dict[str, Any]], metric: str) -> dict[str, Any]:
    out = {}
    for mode in ("tbs", "nl"):
        xs = [float(r[metric]) for r in rows if r["mode"] == mode and r.get(metric) is not None]
        out[mode] = {"n": len(xs), "median": median(xs), "mean": round(statistics.fmean(xs), 4) if xs else None}
    return out


def pair_counts(rows: list[dict[str, Any]], metric: str, pairs: list[tuple[int, int]]) -> dict[str, int]:
    by = {r["session"]: r for r in rows}
    out = {"tbs_lower": 0, "tbs_higher": 0, "tied": 0, "missing": 0}
    for a, b in pairs:
        ra, rb = by.get(a), by.get(b)
        if not ra or not rb or ra.get(metric) is None or rb.get(metric) is None or {ra["mode"], rb["mode"]} != {"tbs", "nl"}:
            out["missing"] += 1
            continue
        t, n = (ra, rb) if ra["mode"] == "tbs" else (rb, ra)
        d = float(t[metric]) - float(n[metric])
        out["tbs_lower" if d < 0 else "tbs_higher" if d > 0 else "tied"] += 1
    return out


def flag(summary: dict[str, Any], pairs: dict[str, dict[str, int]]) -> dict[str, Any]:
    """The registered rule: same side in all 10 pairs and medians at least 20% apart."""
    total = sum(sum(p.values()) for p in pairs.values())
    lower = sum(p["tbs_lower"] for p in pairs.values())
    higher = sum(p["tbs_higher"] for p in pairs.values())
    same_side = total > 0 and (lower == total or higher == total)
    mt, mn = summary["tbs"]["median"], summary["nl"]["median"]
    if mt is None or mn is None:
        rel = None
        big = False
    elif mn == 0:
        rel = None
        big = mt != 0
    else:
        rel = round((mt - mn) / abs(mn), 4)
        big = abs(mt - mn) >= FLAG_RELATIVE * abs(mn)
    return {"same_side_all_pairs": same_side, "relative_median_difference": rel,
            "median_gap_at_least_20pct": big, "flagged": bool(same_side and big)}


def pairings(sessions: Iterable[int]) -> dict[str, list[tuple[int, int]]]:
    """Adjacent pairs of consecutive sessions: P1 starts at the first session, P2 at the second.
    For sessions 1 to 11 this gives the registered PAIRINGS."""
    s = sorted(sessions)
    return {"P1": [(s[i], s[i + 1]) for i in range(0, len(s) - 1, 2) if s[i + 1] == s[i] + 1],
            "P2": [(s[i], s[i + 1]) for i in range(1, len(s) - 1, 2) if s[i + 1] == s[i] + 1]}


def analyze(rows: list[dict[str, Any]]) -> dict[str, Any]:
    out = {}
    pairs_by_name = pairings(r["session"] for r in rows)
    for metric, better in METRICS.items():
        s = mode_summary(rows, metric)
        p = {name: pair_counts(rows, metric, pairs) for name, pairs in pairs_by_name.items()}
        out[metric] = {"better": better, "by_mode": s, "pairs": p, "rule": flag(s, p)}
    return out


# ------------------------------------------------------------------- collection
def gate_tests(sess_dir: Path, n: int) -> int | None:
    path = sess_dir / f"session_{n:04d}_gates.json"
    if not path.exists():
        return None
    unit = next((g for g in json.loads(path.read_text(encoding="utf-8")).get("results", [])
                 if g["name"] == "unit_tests"), None)
    return unit["data"].get("ran") if unit else None


def collect(repo: Path, transcripts: Path, cycle: int = 1,
            sessions: Iterable[int] = SESSIONS) -> dict[str, Any]:
    from tbs.composer import ConceptPacket

    sessions = sorted(sessions)
    state_dir = repo / "orchestrator/state"
    sess_dir = state_dir / "sessions"
    ledger_path = repo / "orchestrator/token_ledger/ledger.jsonl"
    state_path = state_dir / "run_state.json"
    ledger = {e["session"]: e for e in read_jsonl(ledger_path) if e.get("cycle") == cycle}
    state = json.loads(state_path.read_text(encoding="utf-8"))
    runner = {s["n"]: s for s in state["sessions"]}
    commits = git_commits(repo)
    sources: dict[str, Any] = {"ledger": sha256_file(ledger_path), "run_state": sha256_file(state_path),
                               "head": subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"],
                                                      capture_output=True, text=True).stdout.strip(),
                               "sessions": {}}
    rows, texts, notes, why = [], {}, {}, {}
    prev_tests = BOOTSTRAP_TESTS if sessions[0] == 1 else gate_tests(sess_dir, sessions[0] - 1)
    for n in sessions:
        rec_path, gates_path = sess_dir / f"session_{n:04d}.json", sess_dir / f"session_{n:04d}_gates.json"
        rec = json.loads(rec_path.read_text(encoding="utf-8"))
        gates = json.loads(gates_path.read_text(encoding="utf-8")) if gates_path.exists() else None
        tpath = transcripts / f"{rec['session_id']}.jsonl"
        trows = read_jsonl(tpath) if tpath.exists() else []
        sources["sessions"][str(n)] = {"record": sha256_file(rec_path), "gates": sha256_file(gates_path),
                                       "transcript": sha256_file(tpath)}
        led, run = ledger[n], runner[n]
        usage = led.get("usage") or {}
        prompt = first_prompt(trows) or ""
        prompt_mode, handoff = extract_handoff(prompt)
        texts[n] = handoff
        notes[n], why[n] = rebuild_status(trows, NL_FILE, repo)
        unit = next((g for g in (gates or {}).get("results", []) if g["name"] == "unit_tests"), None)
        tests = unit["data"].get("ran") if unit else None
        row = {
            "session": n, "mode": led["mode"],
            "mode_consistent": led["mode"] == run["mode"] == prompt_mode,
            "effort_max": n >= 3,  # f672b33 landed during session 2; the runner was restarted before 3
            "A1_total_tokens": sum(int(usage.get(k) or 0) for k in TOKEN_FIELDS),
            "A2_output_tokens": int(usage.get("output_tokens") or 0),
            "input_side_tokens": sum(int(usage.get(k) or 0) for k in INPUT_FIELDS),
            "A3_cost_usd": round(float(led.get("cost_usd") or 0), 4),
            "A4_seconds": float(led["seconds"]), "A5_turns": int(led["num_turns"]),
            "B1_gates_passed": int(bool(gates and gates.get("passed"))),
            "B2_committed": int(run.get("integrated") == "committed"),
            "B3_tests_added": (tests - prev_tests) if tests is not None and prev_tests is not None else None,
            "tests_total": tests,
            "prompt_chars": rec.get("prompt_chars"),
            "prompt_chars_match_transcript": rec.get("prompt_chars") == len(prompt),
            "C1_handoff_chars": len(handoff) if handoff is not None else None,
            "C2_handoff_words": len(handoff.split()) if handoff is not None else None,
            "handoff_sha256": sha256_text(handoff) if handoff is not None else None,
            "nl_truncated": bool(handoff is not None and led["mode"] == "nl" and len(handoff) >= NL_LIMIT),
            "wrote_tbs_handoff": wrote_tbs_handoff(trows),
            "transcript_found": bool(trows),
        }
        if tests is not None:
            prev_tests = tests
        row.update(commit_metrics(commits, n, cycle))
        row.update(orientation(trows, float(run["started_at"]), float(led["seconds"]), repo))
        exp_file = row.get("first_exp_record")
        row["first_exp_written_note"] = None
        if exp_file and (repo / exp_file).exists():
            m = WRITTEN.search((repo / exp_file).read_text(encoding="utf-8"))
            if m:
                noted = parse_ts(m.group(1) + ":00Z")
                row["first_exp_written_note"] = m.group(1) + "Z"
                row["note_minus_transcript_min"] = round((noted - row["first_exp_record_at"]) / 60, 2)
        rows.append(row)

    # C3: one sender, both forms. The rendered packet is what the next session received; the prose
    # note is rebuilt from the sender's transcript, and the rebuild is checked where it was delivered.
    rebuild_checks, matched = [], []
    for n in sessions[:-1]:
        nxt = next((r for r in rows if r["session"] == n + 1), None)
        if nxt is None:
            continue
        if nxt["mode"] == "nl" and texts[n + 1] is not None:
            rebuild_checks.append({"sender": n, "rebuild": why[n],
                                   "exact": notes[n][:NL_LIMIT] == texts[n + 1] if notes[n] is not None else None})
        if nxt["mode"] == "tbs" and texts[n + 1] is not None:
            matched.append({"sender": n, "tbs_chars": len(texts[n + 1]),
                            "nl_chars": len(notes[n]) if notes[n] is not None else None,
                            "ratio": round(len(texts[n + 1]) / len(notes[n]), 4) if notes[n] else None,
                            "rebuild": why[n], "source": "receiver prompt + sender transcript"})
    last = sessions[-1]
    md, js = repo / NL_FILE, repo / TBS_FILE
    end = float(runner[last]["ended_at"]); start = float(runner[last]["started_at"])
    if md.exists() and js.exists() and all(start <= p.stat().st_mtime <= end + 120 for p in (md, js)):
        pkt = ConceptPacket.from_json(js.read_text(encoding="utf-8")).render_markdown()
        note = md.read_text(encoding="utf-8")
        matched.append({"sender": last, "tbs_chars": len(pkt), "nl_chars": len(note),
                        "ratio": round(len(pkt) / len(note), 4), "rebuild": "not needed",
                        "source": "both files on disk"})
        sources[f"session_{last}_handoffs"] = {"md": sha256_file(md), "json": sha256_file(js)}
    return {"cycle": cycle, "sessions": sessions,
            "rows": rows, "matched_sender": matched, "rebuild_checks": rebuild_checks,
            "handoff_invalid_events": sum(1 for e in state["events"] if e["kind"] == "handoff_invalid"),
            "sources": sources}


def extras(data: dict[str, Any]) -> dict[str, Any]:
    rows = data["rows"]
    tot_tok = sum(r["A1_total_tokens"] for r in rows)
    tot_usd = sum(r["A3_cost_usd"] for r in rows)
    out: dict[str, Any] = {"by_mode": {}}
    for mode in ("tbs", "nl"):
        mine = [r for r in rows if r["mode"] == mode]
        out["by_mode"][mode] = {
            "sessions": len(mine),
            "token_share": round(sum(r["A1_total_tokens"] for r in mine) / tot_tok, 4),
            "dollar_share": round(sum(r["A3_cost_usd"] for r in mine) / tot_usd, 4),
        }
    out["handoff_share_of_input"] = {
        r["session"]: round(r["C1_handoff_chars"] / 4 * r["A5_turns"] / r["input_side_tokens"], 4)
        for r in rows if r.get("C1_handoff_chars") and r["input_side_tokens"]}
    by = {r["session"]: r for r in rows}
    out["stale_tbs_suspects"] = [r["session"] for r in rows if r["mode"] == "tbs" and r["session"] - 1 in by
                                 and not by[r["session"] - 1]["wrote_tbs_handoff"]]
    out["nl_truncated"] = [r["session"] for r in rows if r["nl_truncated"]]
    out["mode_inconsistent"] = [r["session"] for r in rows if not r["mode_consistent"]]
    out["prompt_chars_mismatch"] = [r["session"] for r in rows if not r["prompt_chars_match_transcript"]]
    out["handoff_invalid_events"] = data["handoff_invalid_events"]
    ratios = [m["ratio"] for m in data["matched_sender"] if m["ratio"]]
    out["matched_sender_ratio_median"] = median(ratios)
    return out


# ------------------------------------------------------------------------ report
def fmt(x: Any) -> str:
    if x is None:
        return "-"
    if isinstance(x, float):
        return f"{x:,.0f}" if abs(x) >= 100 else f"{x:.3g}"
    if isinstance(x, int):
        return f"{x:,}"
    return str(x)


def report(results: dict[str, Any]) -> str:
    lines = ["| Metric | tbs median (mean) | nl median (mean) | P1 tbs lower/higher/tied | "
             "P2 tbs lower/higher/tied | Flagged |", "|---|---|---|---|---|---|"]
    for metric, a in results["analysis"].items():
        t, n = a["by_mode"]["tbs"], a["by_mode"]["nl"]
        p1, p2 = a["pairs"]["P1"], a["pairs"]["P2"]
        lines.append(f"| {metric} | {fmt(t['median'])} ({fmt(t['mean'])}) | {fmt(n['median'])} ({fmt(n['mean'])}) | "
                     f"{p1['tbs_lower']}/{p1['tbs_higher']}/{p1['tied']} | {p2['tbs_lower']}/{p2['tbs_higher']}/{p2['tied']} | "
                     f"{'yes' if a['rule']['flagged'] else 'no'} |")
    return "\n".join(lines)


def parse_sessions(spec: str) -> list[int]:
    """'1-11' or '12,13,15' -> sorted session numbers."""
    out: set[int] = set()
    for part in spec.split(","):
        lo, _, hi = part.strip().partition("-")
        out.update(range(int(lo), int(hi or lo) + 1))
    return sorted(out)


def cycle_sessions(repo: Path, cycle: int) -> list[int]:
    entries = read_jsonl(repo / "orchestrator/token_ledger/ledger.jsonl")
    return sorted({e["session"] for e in entries if e.get("cycle") == cycle})


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m research.experiments.exp_0022")
    ap.add_argument("--out", help="write results JSON here")
    ap.add_argument("--report", help="print the summary table of a results JSON")
    ap.add_argument("--transcripts", help="transcript directory (default: Claude Code's for this repo)")
    ap.add_argument("--cycle", type=int, default=1, help="cycle to compare (default 1, the registered run)")
    ap.add_argument("--sessions", help="sessions, e.g. 12-20 (default: 1-11 for cycle 1, else every "
                                       "ledger session of the cycle)")
    a = ap.parse_args(argv)
    if a.report:
        print(report(json.loads(Path(a.report).read_text(encoding="utf-8"))))
        return 0
    if a.sessions:
        sessions = parse_sessions(a.sessions)
    else:
        sessions = list(SESSIONS) if a.cycle == 1 else cycle_sessions(REPO, a.cycle)
    data = collect(REPO, Path(a.transcripts) if a.transcripts else transcript_dir(REPO), a.cycle, sessions)
    results = {"experiment": "EXP-0022", "analysis": analyze(data["rows"]), "extras": extras(data), **data}
    text = json.dumps(results, indent=1, sort_keys=True)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(text + "\n", encoding="utf-8")
    print(report(results))
    return 0


if __name__ == "__main__":
    sys.exit(main())
