"""Model-backed Concept Elicitation (candidate, opt-in).

The deterministic elicitor in ``tbs.elicitation`` stays the trusted baseline and
the only elicitor the gates run. This module asks a model the same question:
which spans of a request would a careful receiver need to ask about? It sends
the elicitation guideline (``tbs/prompts/elicitation_v2.md``, an exact copy of
the benchmark's frozen ``research/benchmarks/elicitation_v2/GUIDELINE.md``) and
the request to a fresh ``claude -p`` process. That process has no tools, no MCP
servers and no session persistence, and it runs in an empty temporary directory.
The reply is parsed into the same ``Ambiguity`` objects the deterministic
elicitor returns, so the two can be swapped and compared.

It refuses to run when ANTHROPIC_API_KEY is set, so it never spends paid API
credits without authorization (directive v3.0, section 4). Model output is not
deterministic; keep it out of gates.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from .elicitation import Ambiguity, ElicitationResult, propose_concepts, split_sentences

KINDS = ("vague", "unquantified", "dangling_reference", "placeholder",
         "undefined_acronym", "contradiction", "missing_information")
GUIDELINE_PATH = Path(__file__).parent / "prompts" / "elicitation_v2.md"
SYSTEM_PROMPT = (
    "You review requests before they are sent and find what a careful receiver would need "
    "to ask. You have no tools and no other context. Reply with one JSON object only."
)
PROMPT_TEMPLATE = """{guideline}

Apply this guideline to the request below.{known}
Reply with only one JSON object, no prose, in this shape:
{{"issues": [{{"kind": "...", "span": "...", "question": "..."}}]}}
Use an empty list if the request is ready.

=== REQUEST START ===
{text}
=== REQUEST END ===
"""


class ModelElicitorError(RuntimeError):
    pass


@dataclass
class ModelReply:
    text: str
    seconds: float = 0.0
    input_tokens: int = 0       # includes cache creation and cache reads
    output_tokens: int = 0
    cost_usd: float = 0.0
    model: str = ""
    error: str = ""
    raw_usage: dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return dict(self.__dict__)


@dataclass
class Asked:
    """Outcome of one elicitation request: parsed issues or an error, plus every reply."""
    issues: list[dict[str, Any]] | None
    replies: list[ModelReply]
    error: str = ""


def claude_command(model: str | None = None) -> list[str]:
    cmd = ["claude", "-p", "--output-format", "json", "--tools", "", "--no-session-persistence",
           "--disable-slash-commands", "--strict-mcp-config", "--system-prompt", SYSTEM_PROMPT]
    if model:
        cmd += ["--model", model]
    return cmd


def build_prompt(text: str, guideline: str, defined_terms: set[str] | None = None) -> str:
    known = ""
    if defined_terms:
        known = (" The receiver already knows these defined terms: "
                 + ", ".join(sorted(defined_terms)) + ".")
    return PROMPT_TEMPLATE.format(guideline=guideline.strip(), known=known, text=text.strip())


def first_json_with(text: str, key: str) -> dict[str, Any] | None:
    """The first JSON object in ``text`` whose ``key`` is a list."""
    dec = json.JSONDecoder()
    for m in re.finditer(r"\{", text):
        try:
            obj, _ = dec.raw_decode(text, m.start())
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict) and isinstance(obj.get(key), list):
            return obj
    return None


def _squash(s: str) -> str:
    return " ".join(s.lower().split())


def parse_issues(reply_text: str, request_text: str) -> list[dict[str, Any]]:
    """Issues from a model reply. Raises ModelElicitorError if no issue list can be found.

    Kinds are lower-cased (unknown kinds are kept as given, so they can be counted).
    ``verbatim`` records whether the span occurs in the request text.
    """
    obj = first_json_with(reply_text, "issues")
    if obj is None:
        raise ModelElicitorError("no JSON object with an 'issues' list in the reply")
    out, seen = [], set()
    body = _squash(request_text)
    for it in obj["issues"]:
        if not isinstance(it, dict):
            continue
        span = str(it.get("span") or "").strip()
        if not span:
            continue
        kind = re.sub(r"[\s\-]+", "_", str(it.get("kind") or "").strip().lower()) or "unspecified"
        key = (kind, _squash(span))
        if key in seen:
            continue
        seen.add(key)
        out.append({"kind": kind, "span": span, "question": str(it.get("question") or "").strip(),
                    "verbatim": _squash(span) in body})
    return out


def to_result(text: str, issues: list[dict[str, Any]]) -> ElicitationResult:
    """Wrap model issues in the deterministic elicitor's result type."""
    sentences = split_sentences(text)
    result = ElicitationResult(sentences=sentences)
    for it in issues:
        idx = next((i for i, s in enumerate(sentences) if _squash(it["span"]) in _squash(s)), -1)
        q = it.get("question") or f'What exactly is meant by "{it["span"]}"?'
        result.ambiguities.append(Ambiguity(it["kind"], it["span"], idx, q))
    result.concepts = propose_concepts(sentences)
    by_source = {c.source: c for c in result.concepts}
    for a in result.ambiguities:
        c = by_source.get(f"sentence:{a.sentence_index}")
        if c and a.question not in c.open_questions:
            c.open_questions.append(a.question)
    return result


class ModelElicitor:
    """Elicitor backed by a fresh ``claude -p`` per request."""

    def __init__(self, model: str | None = None, timeout_s: float = 180.0,
                 runner: Callable[..., Any] = subprocess.run, guideline: str | None = None,
                 attempts: int = 2):
        if os.environ.get("ANTHROPIC_API_KEY"):
            raise RuntimeError("ANTHROPIC_API_KEY is set; refusing to spend paid API credits "
                               "without authorization")
        self.model = model
        self.timeout_s = timeout_s
        self.runner = runner
        self.guideline = guideline if guideline is not None else GUIDELINE_PATH.read_text(encoding="utf-8")
        self.attempts = max(1, attempts)

    @property
    def prompt_hash(self) -> str:
        """Identifies the exact instructions sent (system prompt, template, guideline)."""
        h = hashlib.sha256("\x00".join((SYSTEM_PROMPT, PROMPT_TEMPLATE, self.guideline)).encode())
        return "sha256:" + h.hexdigest()[:16]

    def call(self, prompt: str) -> ModelReply:
        with tempfile.TemporaryDirectory(prefix="tbs-elicitor-") as cwd:
            t0 = time.monotonic()
            try:
                cp = self.runner(claude_command(self.model), input=prompt, cwd=cwd,
                                 capture_output=True, text=True, timeout=self.timeout_s)
            except subprocess.TimeoutExpired:
                return ModelReply("", seconds=time.monotonic() - t0, error="timeout")
            secs = time.monotonic() - t0
        try:
            data = json.loads(cp.stdout)
        except (json.JSONDecodeError, TypeError):
            return ModelReply("", seconds=secs,
                              error=f"exit {cp.returncode}: {(cp.stderr or cp.stdout or '')[-300:]}")
        if not isinstance(data, dict):
            return ModelReply("", seconds=secs, error="CLI output is not a JSON object")
        usage = {k: int(v) for k, v in (data.get("usage") or {}).items() if isinstance(v, (int, float))}
        inp = sum(usage.get(k, 0) for k in ("input_tokens", "cache_creation_input_tokens",
                                            "cache_read_input_tokens"))
        text = str(data.get("result") or "")
        return ModelReply(text, seconds=secs, input_tokens=inp, output_tokens=usage.get("output_tokens", 0),
                          cost_usd=float(data.get("total_cost_usd") or 0.0),
                          model=",".join(sorted((data.get("modelUsage") or {}).keys())),
                          error=("is_error: " + text[-200:]) if data.get("is_error") else "",
                          raw_usage=usage)

    def ask(self, text: str, defined_terms: set[str] | None = None) -> Asked:
        """Up to ``attempts`` calls; the first reply that parses wins."""
        prompt = build_prompt(text, self.guideline, defined_terms)
        replies: list[ModelReply] = []
        err = ""
        for _ in range(self.attempts):
            reply = self.call(prompt)
            replies.append(reply)
            if reply.error:
                err = reply.error
                continue
            try:
                return Asked(parse_issues(reply.text, text), replies)
            except ModelElicitorError as e:
                err = str(e)
        return Asked(None, replies, err or "no reply")

    def elicit(self, text: str, defined_terms: set[str] | None = None) -> ElicitationResult:
        asked = self.ask(text, defined_terms)
        if asked.issues is None:
            raise ModelElicitorError(asked.error)
        return to_result(text, asked.issues)


__all__ = ["KINDS", "ModelElicitor", "ModelElicitorError", "ModelReply", "Asked", "build_prompt",
           "parse_issues", "to_result", "claude_command", "first_json_with"]
