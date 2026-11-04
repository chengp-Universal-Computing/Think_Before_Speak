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

v2 (task schema 0.2, ``paired_handoff_tasks_v2.json``) makes the tasks harder.
The prose is a conversation-like thread with superseded decisions, distractor
facts and answers that require combining two statements. Each question
carries a ``kind`` and accuracy is reported per kind. ``trap_evidence``
(superseded or distractor values) must also appear in every arm, so the
packet cannot win by omitting a trap. Clarifying questions are picked from a
fixed menu and scored by id against a gold set of required ones, which gives
precision, recall, unneeded asks and missed asks. For a weaker receiver, add
``--model haiku``.

    python -m research.benchmarks.paired_handoff --tasks research/benchmarks/paired_handoff_tasks_v2.json --check

Optional arm (EXP-0008)
  prose_digest  a plain-prose digest of the packet: the packet's facts (traps
                included) as paragraphs, with no headings, bullets, key: value
                lines or concept ids, and none of the thread's chit-chat. It
                separates the packet's *structure* from its *distillation* of
                the thread. Digests live in a JSON object mapping task id to
                text (``--digests``, default ``paired_handoff_prose_digest_v2.json``)
                and are validated by ``research.benchmarks.prose_digest``.
                The other arms render exactly as before.

    python -m research.benchmarks.paired_handoff --tasks research/benchmarks/paired_handoff_tasks_v2.json \\
        --arms prose,tbs_md,prose_digest --check
"""

from __future__ import annotations

import argparse
import hashlib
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
TASKS_V2 = Path(__file__).parent / "paired_handoff_tasks_v2.json"
DIGESTS_V2 = Path(__file__).parent / "paired_handoff_prose_digest_v2.json"
SCHEMAS = ("tbs.paired-handoff-tasks/0.1", "tbs.paired-handoff-tasks/0.2")
ARMS = ("prose", "tbs_md", "tbs_json")      # rendered from the task file alone
OPTIONAL_ARMS = ("prose_digest",)            # need per-task text attached (attach_digests)
UNKNOWN = "UNKNOWN"
QUESTION_KINDS = ("direct", "superseded", "combine", "distractor", "unknown")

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

# v2 (schema 0.2): clarifying questions are chosen from a fixed menu and scored by id.
PROMPT_TEMPLATE_V2 = """A colleague handed you the following task.

=== HANDOFF START ===
{handoff}
=== HANDOFF END ===

Answer each question below using only the handoff.
- For "One of:" questions, answer with exactly one listed option.
- For "Any of:" questions, answer with a JSON list of the listed options that apply.
- For number questions, answer with a bare number.
- If the handoff does not state the answer, answer "UNKNOWN". Do not infer or guess.
- Where the handoff records a decision that was later changed, answer with the current decision.

Questions:
{questions}

Before starting the work you may ask the colleague clarifying questions. Below is a list of
candidates. Select every candidate you would need answered before you could start, and only
those: do not select a candidate the handoff already answers.

Candidate clarifying questions:
{clarifications}

Reply with only one JSON object, no prose, in this shape:
{{"answers": {{"q1": ..., "q2": ...}}, "clarify": ["c1", ...]}}
"""


# ---- task loading and arm rendering ---------------------------------------

def load_tasks(path: Path = TASKS) -> list[dict[str, Any]]:
    data = json.loads(Path(path).read_text())
    if data.get("schema") not in SCHEMAS:
        raise ValueError(f"unsupported task schema {data.get('schema')!r}")
    return data["tasks"]


def is_v2(task: dict[str, Any]) -> bool:
    return "clarifications" in task


def validate_task(task: dict[str, Any]) -> list[str]:
    """Structural rules for a v2 task. An empty list means the task is well formed."""
    issues: list[str] = []
    tid = task.get("id", "?")
    qs, cl = task.get("questions", []), task.get("clarifications", [])
    ids = [c["id"] for c in task.get("concepts", [])]
    for c in task.get("concepts", []):
        for _, target in c.get("relations", []):
            if target not in ids:
                issues.append(f"{tid}: concept {c['id']} relates to unknown {target}")
    if len({q["id"] for q in qs}) != len(qs) or len({c["id"] for c in cl}) != len(cl):
        issues.append(f"{tid}: duplicate question or clarification id")
    kinds = [q.get("kind") for q in qs]
    for k in kinds:
        if k not in QUESTION_KINDS:
            issues.append(f"{tid}: bad question kind {k!r}")
    for k in QUESTION_KINDS[1:]:
        if k not in kinds:
            issues.append(f"{tid}: no {k} question")
    for q in qs:
        qid = f"{tid}:{q['id']}"
        if (q["gold"] == UNKNOWN) != (q.get("kind") == "unknown"):
            issues.append(f"{qid} gold is UNKNOWN iff kind is unknown")
        if q["gold"] == UNKNOWN and q.get("evidence"):
            issues.append(f"{qid} UNKNOWN question has evidence")
        if q["gold"] != UNKNOWN and not q.get("evidence"):
            issues.append(f"{qid} has no evidence")
        if q.get("kind") == "combine" and len(q.get("evidence", [])) < 2:
            issues.append(f"{qid} combine question needs two evidence strings")
        if q.get("kind") in ("superseded", "distractor") and not q.get("trap_evidence"):
            issues.append(f"{qid} {q.get('kind')} question needs trap_evidence")
        if q["type"] not in ("number", "option", "options"):
            issues.append(f"{qid} bad type {q['type']!r}")
    req = [c for c in cl if c.get("required")]
    if not req or len(req) == len(cl):
        issues.append(f"{tid}: clarifications need both required and not-required candidates")
    for c in cl:
        if c.get("required") and c.get("evidence"):
            issues.append(f"{tid}:{c['id']} required clarification has evidence")
        if not c.get("required") and not c.get("evidence"):
            issues.append(f"{tid}:{c['id']} answered clarification needs evidence")
    return issues


def build_packet(task: dict[str, Any]) -> ConceptPacket:
    ws = Workspace(name=task["id"])
    for spec in task["concepts"]:
        spec = dict(spec)
        rels = [Relation(t, target) for t, target in spec.pop("relations", [])]
        ws.add(Concept.new(spec.pop("name"), relations=rels, **spec))
    return Composer(ws).compose(task["intent"], [c["id"] for c in task["concepts"]],
                                sender="previous session", receiver="next session")


def load_digests(path: Path = DIGESTS_V2) -> dict[str, str]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not all(isinstance(k, str) and isinstance(v, str)
                                             for k, v in data.items()):
        raise ValueError(f"{path}: expected a JSON object mapping task id to digest text")
    return data


def attach_digests(tasks: list[dict[str, Any]], digests: dict[str, str]) -> list[dict[str, Any]]:
    """Copies of ``tasks`` carrying their ``prose_digest`` text. Every task needs one."""
    missing = [t["id"] for t in tasks if t["id"] not in digests]
    if missing:
        raise ValueError(f"no prose digest for {missing}")
    return [{**t, "prose_digest": digests[t["id"]]} for t in tasks]


def render_arm(task: dict[str, Any], arm: str) -> str:
    if arm == "prose":
        return task["prose"].strip() + "\n"
    if arm == "prose_digest":
        if "prose_digest" not in task:
            raise ValueError(f"{task.get('id')}: no prose digest attached (see attach_digests)")
        return task["prose_digest"].strip() + "\n"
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
        items = [(q["id"], ev) for q in task["questions"]
                 for ev in q.get("evidence", []) + q.get("trap_evidence", [])]
        items += [(c["id"], ev) for c in task.get("clarifications", []) for ev in c.get("evidence", [])]
        missing[arm] = [f"{i}:{ev}" for i, ev in items if ev.lower() not in text]
    return missing


def build_prompt(task: dict[str, Any], arm: str) -> str:
    qs = "\n".join(f"{q['id']}. {q['text']}" for q in task["questions"])
    handoff = render_arm(task, arm).rstrip()
    if is_v2(task):
        cl = "\n".join(f"{c['id']}. {c['text']}" for c in task["clarifications"])
        return PROMPT_TEMPLATE_V2.format(handoff=handoff, questions=qs, clarifications=cl)
    return PROMPT_TEMPLATE.format(handoff=handoff, questions=qs)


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
                             "clarifying_questions": [],
                             "clarify": [c["id"] for c in task.get("clarifications", []) if c.get("required")]}))


def null_receiver(prompt: str, task: dict[str, Any]) -> Reply:
    return Reply(json.dumps({"answers": {q["id"]: UNKNOWN for q in task["questions"]},
                             "clarifying_questions": [], "clarify": []}))


def claude_command(model: str | None = None, system_prompt: str = RECEIVER_SYSTEM) -> list[str]:
    cmd = ["claude", "-p", "--output-format", "json", "--tools", "", "--no-session-persistence",
           "--disable-slash-commands", "--strict-mcp-config", "--system-prompt", system_prompt]
    if model:
        cmd += ["--model", model]
    return cmd


def make_claude_receiver(model: str | None = None, timeout_s: float = 300.0,
                         runner=subprocess.run, system_prompt: str = RECEIVER_SYSTEM) -> Receiver:
    if os.environ.get("ANTHROPIC_API_KEY"):
        raise RuntimeError("ANTHROPIC_API_KEY is set; refusing to spend paid API credits without authorization")

    def receive(prompt: str, task: dict[str, Any]) -> Reply:
        with tempfile.TemporaryDirectory(prefix="tbs-receiver-") as cwd:
            t0 = time.monotonic()
            try:
                cp = runner(claude_command(model, system_prompt), input=prompt, cwd=cwd, capture_output=True,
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
    v2: dict[str, Any] = {}
    if is_v2(task):
        gold = {c["id"] for c in task["clarifications"] if c.get("required")}
        raw = (parsed or {}).get("clarify") or []
        picked = {_norm(x) for x in raw} if isinstance(raw, list) else set()
        picked &= {c["id"] for c in task["clarifications"]}  # ids outside the menu are ignored
        by_kind: dict[str, list[int]] = {}
        for q, r in zip(task["questions"], per_q):
            k = by_kind.setdefault(q.get("kind", "direct"), [0, 0])
            k[0] += r["correct"]
            k[1] += 1
        v2 = {"clarify": sorted(picked), "clar_tp": len(picked & gold), "clar_fp": len(picked - gold),
              "clar_fn": len(gold - picked), "clar_required": len(gold), "by_kind": by_kind}
        clar = sorted(picked)
    return {**v2,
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
        if rs and "clar_tp" in rs[0]:
            tp, fp, fn = tot("clar_tp"), tot("clar_fp"), tot("clar_fn")
            prec = tp / (tp + fp) if tp + fp else 1.0
            rec = tp / (tp + fn) if tp + fn else 1.0
            by_kind: dict[str, list[int]] = {}
            for r in rs:
                for k, (c, t) in r["by_kind"].items():
                    acc = by_kind.setdefault(k, [0, 0])
                    acc[0], acc[1] = acc[0] + c, acc[1] + t
            out["arms"][arm].update({
                "clar_precision": round(prec, 4), "clar_recall": round(rec, 4),
                "clar_f1": round(2 * prec * rec / (prec + rec), 4) if prec + rec else 0.0,
                "clar_unneeded": fp, "clar_missed": fn,
                "accuracy_by_kind": {k: round(c / t, 4) for k, (c, t) in sorted(by_kind.items())},
            })
    if baseline in arms:
        base = {(r["task"], r["repeat"]): r for r in rows if r["arm"] == baseline}
        for arm in arms:
            if arm == baseline:
                continue
            w = l = t = cw = cl = ct = 0
            has_clar = False
            for r in rows:
                if r["arm"] != arm or (r["task"], r["repeat"]) not in base:
                    continue
                b = base[(r["task"], r["repeat"])]
                d = r["correct"] - b["correct"]
                w, l, t = w + (d > 0), l + (d < 0), t + (d == 0)
                if "clar_fp" in r and "clar_fp" in b:  # fewer clarification errors is a win
                    has_clar = True
                    e = (b["clar_fp"] + b["clar_fn"]) - (r["clar_fp"] + r["clar_fn"])
                    cw, cl, ct = cw + (e > 0), cl + (e < 0), ct + (e == 0)
            out["paired"][f"{arm}_vs_{baseline}"] = {"wins": w, "losses": l, "ties": t,
                                                     "sign_test_p": round(sign_test(w, l), 4)}
            if has_clar:
                out["paired"][f"{arm}_vs_{baseline}_clarification"] = {
                    "wins": cw, "losses": cl, "ties": ct, "sign_test_p": round(sign_test(cw, cl), 4)}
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
    ap.add_argument("--digests", type=Path, default=DIGESTS_V2,
                    help="task id -> digest text, used by the prose_digest arm")
    a = ap.parse_args(argv)

    tasks = load_tasks(a.tasks)
    if a.only:
        keep = set(a.only.split(","))
        tasks = [t for t in tasks if t["id"] in keep]
    arms = [x for x in a.arms.split(",") if x]
    for arm in arms:
        if arm not in ARMS + OPTIONAL_ARMS:
            ap.error(f"unknown arm {arm}")
    digests_sha = None
    if "prose_digest" in arms:
        tasks = attach_digests(tasks, load_digests(a.digests))
        digests_sha = hashlib.sha256(Path(a.digests).read_bytes()).hexdigest()

    gaps = {t["id"]: {k: v for k, v in parity_check(t, arms).items() if v} for t in tasks}
    gaps = {k: v for k, v in gaps.items() if v}
    issues = [i for t in tasks if is_v2(t) for i in validate_task(t)]
    n_q = sum(len(t["questions"]) for t in tasks)
    n_unk = sum(q["gold"] == UNKNOWN for t in tasks for q in t["questions"])
    print(json.dumps({"tasks": len(tasks), "questions": n_q, "unknown_questions": n_unk,
                      "clarification_candidates": sum(len(t.get("clarifications", [])) for t in tasks),
                      "parity_ok": not gaps, "parity_gaps": gaps, "structure_issues": issues}))
    if gaps or issues:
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
            "digests_file": str(a.digests) if digests_sha else None, "digests_sha256": digests_sha,
            "command": claude_command(a.model) if a.receiver == "claude" else None}
    print(json.dumps(summary, indent=2))
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps({"meta": meta, "summary": summary, "rows": rows}, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
