"""Paired handoff benchmark (v1): prose handoff vs TBS Concept Packet.

The same development task is handed to a fresh receiver twice: once as a
plain-prose handoff and once as a TBS packet built with the real Composer.
The receiver answers fixed questions about the task in JSON. A deterministic
scorer compares the answers with gold facts. No model judges the result.

Each task also has at least one question whose answer the handoff does not
contain (gold ``UNKNOWN``). Answering it with a guess counts as a fabrication.

Before any model call, a parity check confirms that every gold fact's evidence
string appears in *both* arms, so neither arm is handed information the other
lacks.

Arms
  prose     the natural-language handoff
  tbs_md    the packet's markdown rendering (what runner sessions receive)
  tbs_json  the packet's canonical JSON

Receivers
  claude    a fresh `claude -p` per call, no tools, own system prompt,
            run in an empty temp directory so it sees no repo context
  oracle    answers every question with its gold value (tests the pipeline)
  null      answers UNKNOWN to everything (floor)

    python -m research.benchmarks.paired_handoff --check
    python -m research.benchmarks.paired_handoff --receiver claude --out results.json

Limitation (v1): tasks, both arms and gold facts were written by the same agent
that wrote the Composer. Results are evidence about this task set only.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from tbs.composer import Composer, ConceptPacket
from tbs.concept import Concept, Relation
from tbs.workspace import Workspace

TASKS = Path(__file__).parent / "paired_handoff_tasks_v1.json"
ARMS = ("prose", "tbs_md", "tbs_json")
UNKNOWN = "UNKNOWN"

RECEIVER_SYSTEM = (
    "You are a software engineer who has just received a handoff from a colleague. "
    "You have no tools, no repository access and no other context. "
    "Answer strictly from the handoff. Never guess."
)

PROMPT_TEMPLATE = """A colleague handed you the following task.

=== HANDOFF START ===
{handoff}
=== HANDOFF END ===

Answer each question below using only the handoff.
- For "One of:" questions, answer with exactly one listed option.
- For "Any of:" questions, answer with a JSON list of the listed options that apply.
- For number questions, answer with a bare number.
- If the handoff does not state the answer, answer "UNKNOWN". Do not infer or guess.

Questions:
{questions}

Also list any clarifying questions you would need to ask the colleague before starting
the work (an empty list if none).

Reply with only one JSON object, no prose, in this shape:
{{"answers": {{"q1": ..., "q2": ...}}, "clarifying_questions": ["..."]}}
"""


# ---- task loading and arm rendering ---------------------------------------

def load_tasks(path: Path = TASKS) -> list[dict[str, Any]]:
    data = json.loads(Path(path).read_text())
    if data.get("schema") != "tbs.paired-handoff-tasks/0.1":
        raise ValueError(f"unsupported task schema {data.get('schema')!r}")
    return data["tasks"]


def build_packet(task: dict[str, Any]) -> ConceptPacket:
    ws = Workspace(name=task["id"])
    for spec in task["concepts"]:
        spec = dict(spec)
        rels = [Relation(t, target) for t, target in spec.pop("relations", [])]
        ws.add(Concept.new(spec.pop("name"), relations=rels, **spec))
    return Composer(ws).compose(task["intent"], [c["id"] for c in task["concepts"]],
                                sender="previous session", receiver="next session")


def render_arm(task: dict[str, Any], arm: str) -> str:
    if arm == "prose":
        return task["prose"].strip() + "\n"
    pkt = build_packet(task)
    if arm == "tbs_md":
        return pkt.render_markdown()
    if arm == "tbs_json":
        return pkt.to_json() + "\n"
    raise ValueError(f"unknown arm {arm!r}")


def parity_check(task: dict[str, Any], arms=ARMS) -> dict[str, list[str]]:
    """Evidence strings missing from each arm (case-insensitive). Empty lists mean parity."""
    missing: dict[str, list[str]] = {}
    for arm in arms:
        text = render_arm(task, arm).lower()
        if arm == "tbs_json":  # compare on decoded text, not escaped JSON
            text = json.dumps(json.loads(text), ensure_ascii=False).lower()
        missing[arm] = [f"{q['id']}:{ev}" for q in task["questions"] for ev in q.get("evidence", [])
                        if ev.lower() not in text]
    return missing


def build_prompt(task: dict[str, Any], arm: str) -> str:
    qs = "\n".join(f"{q['id']}. {q['text']}" for q in task["questions"])
    return PROMPT_TEMPLATE.format(handoff=render_arm(task, arm).rstrip(), questions=qs)


# ---- receivers ---------------------------------------------------------------

@dataclass
class Reply:
    text: str
    seconds: float = 0.0
    input_tokens: int = 0       # includes cache creation and cache reads
    output_tokens: int = 0
    cost_usd: float = 0.0
    error: str = ""
    raw_usage: dict[str, int] = field(default_factory=dict)
    model: str = ""


Receiver = Callable[[str, dict[str, Any]], Reply]


def oracle_receiver(prompt: str, task: dict[str, Any]) -> Reply:
    return Reply(json.dumps({"answers": {q["id"]: q["gold"] for q in task["questions"]},
                             "clarifying_questions": []}))


def null_receiver(prompt: str, task: dict[str, Any]) -> Reply:
    return Reply(json.dumps({"answers": {q["id"]: UNKNOWN for q in task["questions"]},
                             "clarifying_questions": []}))


def claude_command(model: str | None = None) -> list[str]:
    cmd = ["claude", "-p", "--output-format", "json", "--tools", "", "--no-session-persistence",
           "--disable-slash-commands", "--strict-mcp-config", "--system-prompt", RECEIVER_SYSTEM]
    if model:
        cmd += ["--model", model]
    return cmd


def make_claude_receiver(model: str | None = None, timeout_s: float = 300.0,
                         runner=subprocess.run) -> Receiver:
    if os.environ.get("ANTHROPIC_API_KEY"):
        raise RuntimeError("ANTHROPIC_API_KEY is set; refusing to spend paid API credits without authorization")

    def receive(prompt: str, task: dict[str, Any]) -> Reply:
        with tempfile.TemporaryDirectory(prefix="tbs-receiver-") as cwd:
            t0 = time.monotonic()
            try:
                cp = runner(claude_command(model), input=prompt, cwd=cwd, capture_output=True,
                            text=True, timeout=timeout_s)
            except subprocess.TimeoutExpired:
                return Reply("", seconds=time.monotonic() - t0, error="timeout")
            secs = time.monotonic() - t0
        try:
            data = json.loads(cp.stdout)
        except json.JSONDecodeError:
            return Reply("", seconds=secs, error=f"exit {cp.returncode}: {(cp.stderr or cp.stdout)[-300:]}")
        usage = {k: int(v) for k, v in (data.get("usage") or {}).items() if isinstance(v, (int, float))}
        inp = sum(usage.get(k, 0) for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
        return Reply(str(data.get("result") or ""), seconds=secs, input_tokens=inp,
                     output_tokens=usage.get("output_tokens", 0),
                     cost_usd=float(data.get("total_cost_usd") or 0.0),
                     error="is_error" if data.get("is_error") else "", raw_usage=usage,
                     model=",".join(sorted((data.get("modelUsage") or {}).keys())))

    return receive


# ---- deterministic scoring -----------------------------------------------------

_NUM_RE = re.compile(r"-?\d+(?:\.\d+)?")


def parse_reply(text: str) -> dict[str, Any] | None:
    """The first JSON object in the reply that has an "answers" mapping."""
    text = text.strip()
    fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S)
    candidates = [fence.group(1)] if fence else []
    start = text.find("{")
    if start >= 0:
        candidates.append(text[start:text.rfind("}") + 1])
    for c in candidates:
        try:
            d = json.loads(c)
        except json.JSONDecodeError:
            continue
        if isinstance(d, dict) and isinstance(d.get("answers"), dict):
            return d
    return None


def _norm(v: Any) -> str:
    return str(v).strip().strip("`'\".").strip().lower()


def _is_unknown(v: Any) -> bool:
    return v is None or _norm(v) in ("unknown", "")


def _as_list(v: Any) -> list[Any]:
    if isinstance(v, list):
        return v
    return [p for p in re.split(r"[,;]", str(v)) if p.strip()]


def score_answer(q: dict[str, Any], answer: Any) -> bool:
    gold = q["gold"]
    if gold == UNKNOWN:
        return _is_unknown(answer)
    if _is_unknown(answer):
        return False
    if q["type"] == "number":
        if isinstance(answer, bool):
            return False
        if isinstance(answer, (int, float)):
            val = float(answer)
        else:
            m = _NUM_RE.search(str(answer).replace(",", ""))
            if not m:
                return False
            val = float(m.group())
        return math.isclose(val, float(gold), abs_tol=1e-9)
    if q["type"] == "option":
        return _norm(answer) == _norm(gold)
    if q["type"] == "options":
        return {_norm(a) for a in _as_list(answer)} == {_norm(g) for g in gold}
    raise ValueError(f"unknown question type {q['type']!r}")


def score_reply(task: dict[str, Any], reply: Reply) -> dict[str, Any]:
    parsed = parse_reply(reply.text) if not reply.error else None
    answers = (parsed or {}).get("answers", {})
    per_q = []
    for q in task["questions"]:
        a = answers.get(q["id"])
        per_q.append({"id": q["id"], "answer": a, "correct": bool(parsed) and score_answer(q, a),
                      "unknown_gold": q["gold"] == UNKNOWN})
    known = [r for r in per_q if not r["unknown_gold"]]
    unk = [r for r in per_q if r["unknown_gold"]]
    clar = (parsed or {}).get("clarifying_questions") or []
    return {
        "parsed": parsed is not None,
        "error": reply.error,
        "correct": sum(r["correct"] for r in per_q),
        "total": len(per_q),
        "known_correct": sum(r["correct"] for r in known),
        "known_total": len(known),
        "fabrications": sum(not r["correct"] for r in unk),   # guessed where gold is UNKNOWN
        "unknown_total": len(unk),
        "false_unknowns": sum(_is_unknown(r["answer"]) for r in known),  # missed a stated fact
        "clarifying_questions": len(clar) if isinstance(clar, list) else 0,
        "per_question": per_q,
    }


# ---- running and summarizing ------------------------------------------------------

def run(tasks: list[dict[str, Any]], arms: list[str], receiver: Receiver, repeats: int = 1,
        log: Callable[[str], None] = lambda s: None) -> list[dict[str, Any]]:
    rows = []
    for rep in range(repeats):
        for i, task in enumerate(tasks):
            # rotate arm order per task so neither arm always goes first
            k = (i + rep) % len(arms)
            for arm in arms[k:] + arms[:k]:
                prompt = build_prompt(task, arm)
                reply = receiver(prompt, task)
                s = score_reply(task, reply)
                row = {"task": task["id"], "arm": arm, "repeat": rep,
                       "handoff_chars": len(render_arm(task, arm)), "prompt_chars": len(prompt),
                       "seconds": round(reply.seconds, 3), "input_tokens": reply.input_tokens,
                       "output_tokens": reply.output_tokens, "cost_usd": reply.cost_usd,
                       "model": reply.model, **s}
                rows.append(row)
                log(f"{task['id']:<24} {arm:<9} {s['correct']}/{s['total']} "
                    f"fab={s['fabrications']} clar={s['clarifying_questions']} "
                    f"in={reply.input_tokens} {reply.seconds:.1f}s {reply.error}")
    return rows


def sign_test(wins: int, losses: int) -> float:
    """Exact two-sided sign test p-value (ties dropped)."""
    n = wins + losses
    if n == 0:
        return 1.0
    k = min(wins, losses)
    p = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * p)


def summarize(rows: list[dict[str, Any]], baseline: str = "prose") -> dict[str, Any]:
    arms = list(dict.fromkeys(r["arm"] for r in rows))
    out: dict[str, Any] = {"arms": {}, "paired": {}}
    for arm in arms:
        rs = [r for r in rows if r["arm"] == arm]
        n = len(rs)
        tot = lambda k: sum(r[k] for r in rs)
        out["arms"][arm] = {
            "runs": n,
            "accuracy": round(tot("correct") / max(1, tot("total")), 4),
            "known_accuracy": round(tot("known_correct") / max(1, tot("known_total")), 4),
            "fabrication_rate": round(tot("fabrications") / max(1, tot("unknown_total")), 4),
            "false_unknowns": tot("false_unknowns"),
            "parse_failures": sum(not r["parsed"] for r in rs),
            "errors": sum(bool(r["error"]) for r in rs),
            "clarifying_questions_mean": round(tot("clarifying_questions") / max(1, n), 3),
            "handoff_chars_mean": round(tot("handoff_chars") / max(1, n), 1),
            "input_tokens_mean": round(tot("input_tokens") / max(1, n), 1),
            "output_tokens_mean": round(tot("output_tokens") / max(1, n), 1),
            "seconds_mean": round(tot("seconds") / max(1, n), 2),
            "cost_usd_total": round(tot("cost_usd"), 4),
        }
    if baseline in arms:
        base = {(r["task"], r["repeat"]): r for r in rows if r["arm"] == baseline}
        for arm in arms:
            if arm == baseline:
                continue
            w = l = t = 0
            for r in rows:
                if r["arm"] != arm or (r["task"], r["repeat"]) not in base:
                    continue
                d = r["correct"] - base[(r["task"], r["repeat"])]["correct"]
                w, l, t = w + (d > 0), l + (d < 0), t + (d == 0)
            out["paired"][f"{arm}_vs_{baseline}"] = {"wins": w, "losses": l, "ties": t,
                                                     "sign_test_p": round(sign_test(w, l), 4)}
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--tasks", type=Path, default=TASKS)
    ap.add_argument("--arms", default="prose,tbs_md")
    ap.add_argument("--receiver", choices=("claude", "oracle", "null"), default="oracle")
    ap.add_argument("--model", default=None)
    ap.add_argument("--repeats", type=int, default=1)
    ap.add_argument("--only", default="", help="comma-separated task ids")
    ap.add_argument("--check", action="store_true", help="parity check only; no receiver calls")
    ap.add_argument("--out", type=Path, default=None, help="write rows + summary JSON here")
    a = ap.parse_args(argv)

    tasks = load_tasks(a.tasks)
    if a.only:
        keep = set(a.only.split(","))
        tasks = [t for t in tasks if t["id"] in keep]
    arms = [x for x in a.arms.split(",") if x]
    for arm in arms:
        if arm not in ARMS:
            ap.error(f"unknown arm {arm}")

    gaps = {t["id"]: {k: v for k, v in parity_check(t, arms).items() if v} for t in tasks}
    gaps = {k: v for k, v in gaps.items() if v}
    n_q = sum(len(t["questions"]) for t in tasks)
    n_unk = sum(q["gold"] == UNKNOWN for t in tasks for q in t["questions"])
    print(json.dumps({"tasks": len(tasks), "questions": n_q, "unknown_questions": n_unk,
                      "parity_ok": not gaps, "parity_gaps": gaps}))
    if gaps:
        return 2
    if a.check:
        return 0

    receiver = {"oracle": oracle_receiver, "null": null_receiver}.get(a.receiver) \
        or make_claude_receiver(a.model)
    t0 = time.time()
    rows = run(tasks, arms, receiver, a.repeats, log=lambda s: print(s, flush=True))
    summary = summarize(rows)
    meta = {"receiver": a.receiver, "model": a.model, "arms": arms, "repeats": a.repeats,
            "tasks_file": str(a.tasks), "started_at": t0, "wall_seconds": round(time.time() - t0, 1),
            "command": claude_command(a.model) if a.receiver == "claude" else None}
    print(json.dumps(summary, indent=2))
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps({"meta": meta, "summary": summary, "rows": rows}, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
