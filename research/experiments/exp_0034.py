"""EXP-0034 driver, part 1: the arms' material, the receiver prompts and the pin check.

Written by runner session 42 before any held-out task text was read. The runs (senders, writers,
receivers, gold, elicitors and the cost cap) are part 2, written by a later session and registered
by sha256 before any held-out call (analysis plan §6, Amendment 2).

- **Arms** (analysis plan §3): 1 (message only), 2 (full context), 3 (the author's closure),
  3L (linker v1 over the author's workspace), 3S (linker v1 over the sender-built workspace) and
  5 (the natural-language digest). Arms 1 to 3L reuse EXP-0024's frozen code unchanged.
- **Prompts** are EXP-0024's G0 strings (``exp_0024.build_prompt``). That function knows arms 1
  to 4 only, and the material slot is the same for every arm with material, so arm 3S is built
  in arm 3L's slot and arm 5 in arm 4's (Amendment 2, item 14: "arms 2 to 4" means 2, 3, 3L, 3S
  and 5).
- **Pins** (Amendment 2, item 6): ``pin_problems()`` lists every pinned module whose sha256 differs
  from the registered one. The driver refuses to call any model while it is non-empty.
- **Models** (Amendment 2, item 10): full ids, never the CLI default.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

from research.experiments import exp_0024 as part1
from research.experiments import exp_0024_runs as runs
from tbs import packet02
from tbs.resolver import Unit

ROOT = Path(__file__).resolve().parent.parent.parent
ARMS = ("1", "2", "3", "3L", "3S", "5")
SLOT = {"1": "1", "2": "2", "3": "3", "3L": "3L", "3S": "3L", "5": "4"}
RECEIVERS = ("claude-haiku-5-5", "claude-sonnet-5-5")       # haiku first: all its calls run first
SENDER_MODEL = WRITER_MODEL = "claude-opus-5-5"
GOLD_MODELS = ("claude-opus-5-5", "claude-sonnet-5-5")
LEVEL = "G0"

# Amendment 2, item 6 (registered at 08:10Z by session 42).
PINNED = {
    "tbs/packet02.py": "c20476d4da1c6feeccfd6a07aa426f07293e738313b2af9eb1bd04d3d7286026",
    "tbs/resolver.py": "d1f0711f0e41f18ac968a8ae80a0c4f25f4bc473ead3210b685d17e14246aa6e",
    "tbs/linker.py": "6a908ca13fc337e4448c5e0b51a0739fad0f68fd6038994aef4fd9e66e4e7f2d",
    "tbs/canonical.py": "9afbd71dd6c7f3e149947d2928e7ecec1ded74bd82ce03e708809ca0d72d28e4",
    "tbs/model_elicitor.py": "f2c0966720d1c84f311e2cd0df8eb3e6ae0fa446807c3eccfad5af1cbd7a5d5a",
    "tbs/elicitation.py": "25a68ff2f32702f799deac57b05b02f4a978c40321685de095bd5a6246d29a85",
    "tbs/candidates/elicitation_det_v2.py": "8c542b06854cbb4eb067d211457f08778bbe8c728ab21bbdae083a4251b64bfc",
    "research/experiments/exp_0024_analysis.py": "34aebedcbb0c6b75262bffdd67cced692027f5ec389b8f655c6458b92bc2baa3",
    "research/benchmarks/paired_handoff.py": "95b88185afeb22c829d7b79cab02dcf95e5a16956db89065df5a0b38bf310402",
}


def pin_problems(root: Path = ROOT) -> list[str]:
    out = []
    for rel, digest in PINNED.items():
        p = root / rel
        if not p.is_file():
            out.append(f"{rel}: missing")
        elif hashlib.sha256(p.read_bytes()).hexdigest() != digest:
            out.append(f"{rel}: sha256 differs from the registered pin")
    return out


def packet_3s(task: dict[str, Any], workspace: list[dict[str, Any]]) -> dict[str, Any]:
    """Arm 3S: linker v1 and the closure over the sender-built workspace (as arm 3L)."""
    return packet02.compile_message(task["message"], Unit(workspace))


def material(task: dict[str, Any], arm: str, workspace: list[dict[str, Any]] | None = None,
             digest: str | None = None) -> str:
    """What the receiver gets besides the message and the work order, for every arm."""
    if arm in ("1", "2", "3", "3L"):
        return runs.material(task, arm)
    if arm == "3S":
        if not workspace:
            raise LookupError(f"{task['id']}: no accepted arm-3S workspace")
        return packet02.render_markdown(packet_3s(task, workspace))
    if arm == "5":
        if not digest:
            raise LookupError(f"{task['id']}: no accepted arm-5 digest")
        return digest
    raise ValueError(f"unknown arm {arm!r}")


def build_prompt(task: dict[str, Any], arm: str, material_text: str) -> str:
    """EXP-0024's G0 receiver prompt, with arm 3S in arm 3L's slot and arm 5 in arm 4's."""
    if arm not in SLOT:
        raise ValueError(f"unknown arm {arm!r}")
    return part1.build_prompt(task, SLOT[arm], LEVEL, material_text)


def budget(task: dict[str, Any]) -> int:
    """B for arm 5: arm 3's rendered word count (EXP-0024's arm-4 budget)."""
    return runs.digest_budget(task)[0]


# ==== part 2: the runs, the cost cap and scoring (runner session 43) ==============================
#
# Added by runner session 43 before any held-out task text was read and before any model call of
# EXP-0034. Part 1 above is byte for byte its registered version (sha256 f56015d4..., 4,559 bytes;
# tests/test_exp_0034_driver_part2.py checks the prefix). Model calls happen only through a call
# factory (``make_cli_call``) or an elicitor factory; the tests use fakes.
#
# Version 2 (session 43, after the dev run and before any held-out call) fixes the code review's
# findings D1 to D8 (research/experiments/EXP-0034/driver_review.md; regression tests in
# tests/test_exp_0034_driver_review.py): a model rerun starts only while the recorded total plus
# the first reply's dollars is under the cap (D1); an exception from a call is an error row, every
# call is journaled as it returns (``<record>.calls.jsonl``), a killed chunk's journal is filed
# under ``interrupted/`` with its dollars counted before the chunk runs again, and a killed sender
# or writer is replayed from its journal rather than repeated (D2); the order refusals cover the
# held-out senders and writers (after the dev chunks) and the elicitors (after every held-out
# receiver chunk) (D3); each row lists all its calls (D4); ``run_phase`` checks the given tasks
# against the frozen file (D5); a reply kept because the cap stopped its rerun is judged (D6); an
# elicitor ask that reports another model is rerun even when it failed (D7); the elicitor makes
# one call per ask, and its one retry is made by the driver behind the cap check (D8). The spend
# file's ``total_usd`` is the sum of its saved entries (``save_spend``).
#
# Version 3 (session 43, still before any held-out call) fixes a second review's findings E1 to E6
# (research/experiments/EXP-0034/driver_review2.md): ``ModelCheck`` adds each call's dollars the
# moment it returns and hands ``run_jobs`` a spend that does not add them again, so no rerun or
# next call starts once the returned calls reach the cap (E1); ``recover`` and the sender/writer
# replay name their filed copy and spend entry by a digest of what they hold and write each only
# once, so a kill inside them cannot count twice, and each journal entry carries its run's id (E2
# to E4); the elicit record states every ask's calls and tokens (E5); a journal line cut by a kill
# is an error call that uses up its attempt (E6). E7 (a killed elicit phase is asked again in
# full, as a killed receiver chunk is) is recorded, not changed.
#
# Version 4 (session 43, still before any held-out call) fixes a third review's findings F1 to F3
# (research/experiments/EXP-0034/driver_review3.md): ``run_material`` counts every interrupted
# task's dollars before any task starts a call (F1); a spend entry names the run whose calls it
# covers, so a killed run's own entry never covers a later run's journal (F2); a journal is
# rewritten by an atomic replace (F3).
#
# Version 5 (session 44, before the first held-out reading) fixes a fourth review's findings G1 and
# G2 (research/experiments/EXP-0034/driver_review4.md): every record (chunk, elicit, sender or
# writer, interrupted copy) and the spend file are written through ``_write_atomic`` (a temporary
# copy, then ``os.replace``), so a kill inside a write leaves the last whole version.
#
# - Senders and writers (plan section 3; Amendment 2, items 10 and 15). One per task, at most two
#   attempts; each attempt is one ``claude -p`` call with ``claude-opus-5-5``, rerun once if the CLI
#   reports another model. A sender's reply is accepted by ``exp_0034_sender.parse_sender_reply``;
#   a writer's by ``exp_0034_prompts.writer_issues`` with B = ``budget(task)``. Each task's record,
#   ``<out>/senders/<ID>.json`` or ``<out>/writers/<ID>.json``, holds one row per call (the reply
#   included), is written once and is never rewritten: the workspace and the digest are built once
#   per task and used for every receiver and repeat. The workspace is rebuilt from the stored reply
#   and checked against its recorded sha256 (``load_material``).
# - Receivers (plan sections 4 and 6; items 2, 4, 10 and 13). Jobs over ``ORDER`` and ``RECEIVERS``
#   run through ``exp_0024_runs.run_jobs`` (one retry on a CLI error or timeout; the shared cost
#   cap) with each job's explicit model; a reply that reports another model is rerun once
#   (``ModelCheck``). The held-out phase runs in chunks of one receiver and one arm: haiku's six
#   chunks before any of sonnet's, each receiver's arms in the order 2, 3, 3S, 5, 3L, 1. A chunk is
#   written when it finishes (``<out>/heldout/<receiver>_arm<arm>.json``) and a written chunk is
#   never run again, so an interrupted phase resumes. Dev runs one chunk per receiver.
# - Scoring: ``exp_0024_runs.score``. A job whose arm-3S or arm-5 material is missing makes no call;
#   it is scored on an empty artifact and kept under ``missing`` (the analysis counts it as every
#   required check failed; item 4). ``rows`` holds one row per receiver job that made a call, so
#   the call-cost audit (``call_costs``) reads every file.
# - Gold (item 12): arm 2 at G0 with ``claude-opus-5-5`` and ``claude-sonnet-5-5`` on each
#   held-out task, once the held-out senders and writers exist. The held-out receivers refuse to
#   start until every suspect gold check has a verdict in ``<out>/gold_verdicts.json``
#   (``{"keep": ["H11:k3", ...], "drop": [...]}``, read by ``exp_0024_report.gold_check``).
# - Elicitors (Q4): the model elicitor (guideline v2) with ``claude-haiku-5-5`` and
#   ``claude-opus-5-5`` on each message.
# - The cost cap: USD 15 for every call of the experiment, in ``<out>/spend.json``, saved after each
#   task or chunk.
# - Refusals: no call while ``pin_problems()`` is non-empty or a frozen task file differs from its
#   registered sha256. Every record carries the driver's sha256 and ``claude --version`` (item 18).
#
#     python3 -m research.experiments.exp_0034 pins
#     python3 -m research.experiments.exp_0034 run --phase senders --set dev      (then writers)
#     python3 -m research.experiments.exp_0034 run --phase dev
#     python3 -m research.experiments.exp_0034 material --set dev                 (plan section 9's counts)
#     python3 -m research.experiments.exp_0034 validity --set heldout
#     python3 -m research.experiments.exp_0034 run --phase senders --set heldout  (then writers)
#     python3 -m research.experiments.exp_0034 run --phase gold
#     python3 -m research.experiments.exp_0034 worksheet                          (the suspect gold checks)
#     python3 -m research.experiments.exp_0034 run --phase heldout
#     python3 -m research.experiments.exp_0034 run --phase elicit --set heldout   (and --set dev)

import argparse  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import subprocess  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402
import uuid  # noqa: E402
from concurrent.futures import ThreadPoolExecutor  # noqa: E402
from types import SimpleNamespace  # noqa: E402
from typing import Callable  # noqa: E402

from research.benchmarks import cross_context as cc  # noqa: E402
from research.benchmarks.paired_handoff import Reply  # noqa: E402
from research.experiments import exp_0034_prompts as prompts  # noqa: E402
from research.experiments.exp_0034_sender import parse_sender_reply  # noqa: E402

PART1_BYTES = 4559
PART1_SHA256 = "f56015d4d8fcd07c4e5d75a033b1b993fd850a4885d4e6570eb97bbc731c9998"
OUT = ROOT / "research/experiments/EXP-0034/runs"
TASKS = {"dev": ROOT / "research/benchmarks/cross_context_v2/dev.json",
         "heldout": ROOT / "research/benchmarks/cross_context_v2/heldout.json"}
TASKS_SHA256 = {"dev": "11967afa8aca3257f9a11e3b6eef62a53bec0450fd920bf8558f05e1bdd60403",
                "heldout": "119fd857e9c52984066b3ad26bfadc652c5de7318c49070ad0a6b6e39ee9d497"}
COST_CAP_USD = 15.0                      # plan section 6; exp_0024_runs.load_spend uses the same cap
REPEATS = {"dev": 1, "heldout": 2}
ORDER = ("2", "3", "3S", "5", "3L", "1")   # item 13: Q1's arms first, then 3S, 5, 3L and 1
ELICITOR_MODELS = (("haiku", "claude-haiku-5-5"), ("opus", "claude-opus-5-5"))
SENDER_TIMEOUT_S = 600.0                 # a whole workspace as JSON; the others keep EXP-0024's 300 s
KIND_DIR = {"sender": "senders", "writer": "writers"}
MISSING = "missing_material"
PHASES = ("senders", "writers", "dev", "gold", "heldout", "elicit")
SET_OF_PHASE = {"dev": "dev", "gold": "heldout", "heldout": "heldout"}

MakeCall = Callable[[dict[str, Any]], Callable[[str], Any]]


def short(model: str) -> str:
    """``claude-haiku-5-5`` -> ``haiku``."""
    return model.split("-")[1]


HELDOUT_PREFIX = "H"


def chunk_name(phase: str, model: str, arm: str | None = None) -> str:
    """``dev/haiku``, ``heldout/haiku_arm3S``: one receiver's chunk (and one arm's, held-out)."""
    return f"{phase}/{short(model)}" + ("" if arm is None else f"_arm{arm}")


DEV_CHUNKS = tuple(chunk_name("dev", m) for m in RECEIVERS)
HELDOUT_CHUNKS = tuple(chunk_name("heldout", m, a) for m in RECEIVERS for a in ORDER)


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def workspace_sha256(concepts: list[dict[str, Any]]) -> str:
    return sha256_text(json.dumps(concepts, sort_keys=True, ensure_ascii=False))


def driver_sha256() -> str:
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def task_problems(name: str, path: Path | None = None) -> list[str]:
    """A frozen task file that is missing or differs from its registered sha256."""
    p = path or TASKS[name]
    if not p.is_file():
        return [f"{p}: missing"]
    if hashlib.sha256(p.read_bytes()).hexdigest() != TASKS_SHA256[name]:
        return [f"{p}: sha256 differs from the frozen file"]
    return []


def cli_version(runner: Callable[..., Any] = subprocess.run) -> str:
    """``claude --version``, recorded with every phase's records (Amendment 2, item 18)."""
    try:
        cp = runner(["claude", "--version"], capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError) as e:
        return f"unknown ({type(e).__name__})"
    return (cp.stdout or cp.stderr or "").strip()


def make_cli_call(job: dict[str, Any]) -> Callable[[str], Any]:
    """``exp_0024_runs.make_cli_call`` with the job's explicit model (item 10), and the job's own
    timeout where it sets one (the senders)."""
    if not job.get("model"):
        raise ValueError("every EXP-0034 call names its model (Amendment 2, item 10)")
    if "timeout_s" not in job:
        return runs.make_cli_call(job)
    from research.benchmarks.paired_handoff import make_claude_receiver
    receive = make_claude_receiver(job["model"], timeout_s=job["timeout_s"], system_prompt=job["system"])
    return lambda prompt: receive(prompt, {})


def safe_call(call: Callable[[str], Any], prompt: str) -> Any:
    """One call; an exception becomes an error reply (``exception: <type>: <message>``), which the
    retry rules treat as any other error (review D2). A ``BaseException`` (a kill, Ctrl-C) passes."""
    t0 = time.monotonic()
    try:
        return call(prompt)
    except Exception as e:  # noqa: BLE001 - recorded in the row
        return Reply("", seconds=time.monotonic() - t0, error=f"exception: {type(e).__name__}: {e}")


def call_record(r: Any) -> dict[str, Any]:
    """One call's numbers, with no cost key (``usd``), for a row's ``calls`` list (review D4)."""
    return {"model_reported": r.model, "error": r.error, "seconds": round(r.seconds, 2),
            "input_tokens": r.input_tokens, "output_tokens": r.output_tokens, "usd": float(r.cost_usd or 0.0)}


class Journal:
    """Every call made, one JSON line appended and flushed as the call returns (review D2), so the
    calls and dollars of a run that is killed before its record is written survive it. A finished
    record removes its journal; ``recover`` files one that is left over. Each entry carries the
    writing run's id, so two runs never leave identical journals (review E2)."""

    def __init__(self, path: Path):
        self.path, self._lock = path, threading.Lock()
        self.run = uuid.uuid4().hex[:12]

    def write(self, entry: dict[str, Any]) -> None:
        line = json.dumps({**entry, "run": entry.get("run", self.run)}, ensure_ascii=False)
        with self._lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as fh:
                fh.write(line + "\n")
                fh.flush()
                os.fsync(fh.fileno())


def read_journal(path: Path) -> tuple[list[dict[str, Any]], int]:
    """A journal's entries, and the number of lines that do not parse (a write cut by a kill)."""
    entries, bad = [], 0
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                entries.append(json.loads(line))
            except ValueError:
                bad += 1
    return entries, bad


_SPEND_LOCK = threading.Lock()


def save_spend(out: Path, spend: runs.Spend, label: str, usd: float, run: str | None = None) -> None:
    """``exp_0024_runs.save_spend``'s file, except that ``total_usd`` is the sum of the saved
    entries. EXP-0024's version writes the in-memory total, which can hold calls of other threads
    that no entry holds yet; after a kill a resumed run could not tell which dollars were saved
    and would count some twice (found by the review's regression test for D2). ``spend`` keeps
    the in-memory total, which the cap reads. ``run``, a journal's run id, names the run whose
    calls the entry covers (review F2)."""
    with _SPEND_LOCK:
        p = out / "spend.json"
        data = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"cap_usd": COST_CAP_USD, "phases": []}
        data["phases"].append({"phase": label, "usd": round(float(usd), 6), **({"run": run} if run else {})})
        data["total_usd"] = round(sum(x["usd"] for x in data["phases"]), 6)
        _write_atomic(p, json.dumps(data, indent=1) + "\n")


def _spend_saved(out: Path, label: str, run: str | None = None) -> bool:
    """Whether an entry ``label`` was saved, by the run ``run`` if one is named (review F2: a
    chunk's own entry from an earlier killed run does not cover a later run's journal)."""
    p = out / "spend.json"
    return p.is_file() and any(x.get("phase") == label and (run is None or x.get("run") == run)
                               for x in json.loads(p.read_text(encoding="utf-8")).get("phases", []))


def _write_atomic(path: Path, text: str) -> None:
    """Write a file in one step (a temporary copy, then ``os.replace``), so a kill cannot leave it cut
    (reviews F3, G1 and G2). Used for every record, the spend file and the journal rewrite."""
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def _rewrite(path: Path, entries: list[dict[str, Any]]) -> None:
    """Replace a journal in one step, so a kill cannot leave it cut or empty (review F3)."""
    _write_atomic(path, "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in entries))


def _digest(obj: Any) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:12]


def recover(journal: Path, out: Path, spend: runs.Spend, label: str,
            log: Callable[[str], None] = print) -> str | None:
    """File a journal that an interrupted run left behind as ``interrupted/<stem>-<digest>.json``
    next to it (one costed row per call, which the call-cost audit reads) and add its dollars to
    the spend file, which that run never saved, unless its own entry ``label`` was saved (review
    D2). Idempotent, so a kill inside this function cannot file or count a journal twice (review E2,
    E3): the file and the spend entry are named by the journal's digest, and each is written only if
    it is not there yet. Returns the filed path relative to ``out``, or None when there is none."""
    if not journal.exists():
        return None
    entries, bad = read_journal(journal)
    stem = journal.name[: -len(".calls.jsonl")]
    lost_dir = journal.parent / "interrupted"
    lost_dir.mkdir(parents=True, exist_ok=True)
    tag = _digest([entries, bad])
    target = lost_dir / f"{stem}-{tag}.json"
    usd = sum(float(e.get("cost_usd") or 0.0) for e in entries)
    rid = entries[0].get("run") if entries else None   # a chunk's journal holds one run's calls
    saved = rid is not None and _spend_saved(out, label, rid)
    if not target.exists():
        _write_atomic(target, json.dumps({"interrupted": label, "spend_already_saved": saved, "unreadable_lines": bad,
                                          "rows": entries}, indent=1, ensure_ascii=False) + "\n")
    entry = f"{label}:interrupted-{tag}"
    if not saved and not _spend_saved(out, entry):
        spend.add(usd)
        save_spend(out, spend, entry, usd)
    journal.unlink()
    log(f"{label}: an interrupted run's {len(entries)} calls (USD {usd:.4f}) filed as {target}")
    return target.relative_to(out).as_posix()


class _Recorded:
    """The spend that ``run_jobs`` sees when ``ModelCheck`` records each call's dollars itself, the
    moment the call returns (review E1): the real ``allow`` and ``total``, and an ``add`` that does
    nothing, so no dollar is counted twice."""

    def __init__(self, spend: runs.Spend):
        self._spend = spend

    def allow(self) -> bool:
        return self._spend.allow()

    def add(self, usd: float) -> None:
        pass

    @property
    def total(self) -> float:
        return self._spend.total


class ModelCheck:
    """A call factory for ``run_jobs`` (Amendment 2, item 10; review D1, D2, D4 and E1). Use
    ``run(jobs)``, which hands ``run_jobs`` a ``_Recorded`` spend.

    - Every call's dollars are added to ``spend`` the moment the call returns, so a rerun, and any
      other job's next call, sees every returned call (D1, E1). ``run_jobs`` would add them only
      when the whole job ends.
    - A reply without an error that reports a model other than the job's is rerun once, while the
      cap allows. The rerun's reply is used, with both calls' dollars and seconds.
    - An exception from a call is an error reply (``safe_call``), which ``run_jobs`` retries once.
    - Every call is written to ``journal`` as it returns and kept by job key in ``calls``, so each
      row lists all its calls (D4); ``reported`` gives their models."""

    def __init__(self, make_call: MakeCall, spend: runs.Spend | None = None, journal: Journal | None = None):
        self.make_call, self.spend, self.journal = make_call, spend, journal
        self.calls: dict[str, list[dict[str, Any]]] = {}
        self._lock = threading.Lock()

    def run(self, jobs: list[dict[str, Any]], log: Callable[[str], None] = print) -> list[dict[str, Any]]:
        spend = _Recorded(self.spend) if self.spend is not None else runs.Spend(float("inf"))
        return runs.run_jobs(jobs, self, spend, log=log)

    @property
    def reported(self) -> dict[str, list[str]]:
        with self._lock:
            return {k: [c["model_reported"] for c in v] for k, v in self.calls.items()}

    def _one(self, inner: Callable[[str], Any], key: str, prompt: str) -> Any:
        r = safe_call(inner, prompt)
        if self.spend is not None:
            self.spend.add(r.cost_usd)
        with self._lock:
            self.calls.setdefault(key, []).append(call_record(r))
        if self.journal is not None:
            self.journal.write({"key": key, "model_reported": r.model, "error": r.error, "text": r.text or "",
                                "seconds": round(r.seconds, 2), "input_tokens": r.input_tokens,
                                "output_tokens": r.output_tokens, "cost_usd": float(r.cost_usd or 0.0)})
        return r

    def _room(self, r: Any) -> bool:
        return self.spend is None or self.spend.allow()     # r's dollars are already added

    def __call__(self, job: dict[str, Any]) -> Callable[[str], Any]:
        inner, want, key = self.make_call(job), job["model"], job["key"]

        def call(prompt: str) -> Any:
            r = self._one(inner, key, prompt)
            if r.error or r.model == want or not self._room(r):
                return r
            r2 = self._one(inner, key, prompt)
            return Reply(r2.text, seconds=r.seconds + r2.seconds, input_tokens=r2.input_tokens,
                         output_tokens=r2.output_tokens,
                         cost_usd=float(r.cost_usd or 0.0) + float(r2.cost_usd or 0.0),
                         error=r2.error, raw_usage=r2.raw_usage, model=r2.model)
        return call


# ---- arm 3S's senders and arm 5's writers (plan section 3) ------------------------------------

def sender_accept(text: str) -> tuple[bool, dict[str, Any]]:
    p = parse_sender_reply(text)
    keys = ("objects", "dropped_invalid", "dropped_duplicate", "dropped_relations", "error")
    return p["ok"], {"parse": {**{k: p[k] for k in keys}, "concepts": len(p["concepts"])}}


def writer_accept(b: int) -> Callable[[str], tuple[bool, dict[str, Any]]]:
    def accept(text: str) -> tuple[bool, dict[str, Any]]:
        issues = prompts.writer_issues(text, b)
        return not issues, {"issues": issues, "words": len(text.split())}
    return accept


def material_job(task: dict[str, Any], kind: str) -> tuple[dict[str, Any], str, Callable, dict[str, Any]]:
    """The call, prompt, acceptance rule and extra record fields of one sender or writer."""
    tid = task["id"]
    if kind == "sender":
        job = {"key": f"{tid}.sender", "model": SENDER_MODEL, "system": prompts.SENDER_SYSTEM,
               "timeout_s": SENDER_TIMEOUT_S}
        return job, prompts.sender_prompt(task), sender_accept, {}
    if kind == "writer":
        b = budget(task)
        job = {"key": f"{tid}.writer", "model": WRITER_MODEL, "system": prompts.WRITER_SYSTEM}
        return job, prompts.writer_prompt(task, b), writer_accept(b), {"budget": b}
    raise ValueError(f"unknown kind {kind!r}")


def _cut_line_row(task_id: str, model: str, prior: list[dict[str, Any]]) -> dict[str, Any]:
    """A placeholder for a journal line a kill cut: an error call in the attempt it belonged to."""
    attempt = 0
    if prior:
        a = prior[-1]["attempt"]
        n = sum(1 for p in prior if p["attempt"] == a)
        last = prior[-1]
        attempt = a + 1 if (last["error"] or last["model_reported"] == model or n >= 2) else a
    return {"task": task_id, "attempt": attempt, "model": model, "model_reported": "",
            "error": "journal line cut by a kill: a call was made; its reply and dollars are unknown",
            "text": "", "seconds": 0.0, "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0,
            "spend_saved": True}


def _judge(row: dict[str, Any], accept: Callable[[str], tuple[bool, dict[str, Any]]]) -> tuple[bool, dict[str, Any]]:
    return (False, {"issues": ["no reply: " + row["error"]]}) if row["error"] else accept(row["text"].strip())


def attempts(call: Callable[[str], Any], prompt: str, model: str, spend: runs.Spend,
             accept: Callable[[str], tuple[bool, dict[str, Any]]], task_id: str,
             journal: Journal | None = None, prior: list[dict[str, Any]] = ()
             ) -> tuple[list[dict[str, Any]], int | None, str | None]:
    """At most two attempts; an attempt is one call, rerun once if it reports another model while
    the cap allows. One row per call, each written to ``journal`` as it returns; an exception is an
    error row (review D2). ``prior`` holds an interrupted run's calls of this task (its journal):
    they are replayed, not repeated, so a task never gets more than two attempts (D2). A reply
    whose rerun the cap stopped is still judged (D6). Returns the rows, the index of the accepted
    row (or None) and ``"cost_cap"`` if the cap stopped a call."""
    rows = [{**p, "replayed": True} for p in prior]
    attempt = rows[-1]["attempt"] if rows else 0
    made = sum(1 for r in rows if r["attempt"] == attempt)
    capped = False
    while attempt < 2:
        last = rows[-1] if made else None
        done = last is not None and (bool(last["error"]) or last["model_reported"] == model or made >= 2)
        if not done:
            if spend.allow():
                r = safe_call(call, prompt)
                spend.add(r.cost_usd)
                row = {"task": task_id, "attempt": attempt, "model": model, "model_reported": r.model,
                       "error": r.error, "text": r.text or "", "seconds": round(r.seconds, 2),
                       "input_tokens": r.input_tokens, "output_tokens": r.output_tokens,
                       "cost_usd": float(r.cost_usd or 0.0)}
                rows.append(row)
                if journal is not None:
                    journal.write(row)
                made += 1
                continue
            capped = True
            if last is None:
                return rows, None, "cost_cap"
        ok, info = _judge(rows[-1], accept)
        rows[-1].update(info)
        if ok:
            return rows, len(rows) - 1, "cost_cap" if capped else None
        if capped:
            return rows, None, "cost_cap"
        attempt, made = attempt + 1, 0
    return rows, None, None


def run_material(kind: str, tasks: list[dict[str, Any]], out: Path, make_call: MakeCall, spend: runs.Spend,
                 meta: dict[str, Any], log: Callable[[str], None] = print) -> list[dict[str, Any]]:
    """One sender or writer per task, in parallel; a task whose record exists is not run again.
    Each call is journaled as it returns. A journal left by an interrupted run is replayed: its
    calls join the record (marked ``replayed``), are not repeated, and their dollars, which that
    run never saved, are added to the spend file first (review D2)."""
    d = out / KIND_DIR[kind]
    d.mkdir(parents=True, exist_ok=True)
    lock = threading.Lock()

    def account(task: dict[str, Any]) -> tuple[list[dict[str, Any]], int]:
        """An interrupted run's journal of this task: its cut lines made into error calls (review
        E6), its unsaved dollars added to the spend file once (E4: the entry is named by the digest
        of what it counts; F2: the killed run's own entry covers only its own run), and every entry
        marked saved by an atomic rewrite (F3). Returns the calls to replay."""
        tid = task["id"]
        jpath, label = d / f"{tid}.calls.jsonl", f"{kind}:{tid}"
        prior, bad = read_journal(jpath)
        if bad:
            prior = prior + [_cut_line_row(tid, material_job(task, kind)[0]["model"], prior) for _ in range(bad)]
        if prior:
            unsaved = [p for p in prior if not p.get("spend_saved")]
            tag = f"{label}:interrupted-{_digest(unsaved)}"
            covered = any(_spend_saved(out, label, r) for r in {p.get("run") for p in unsaved} if r)
            if unsaved and not covered and not _spend_saved(out, tag):
                usd = sum(float(p.get("cost_usd") or 0.0) for p in unsaved)
                spend.add(usd)
                save_spend(out, spend, tag, usd)
            prior = [{**p, "spend_saved": True} for p in prior]
            _rewrite(jpath, prior)
            log(f"{label}: replaying {len(prior)} calls of an interrupted run ({bad} cut lines)")
        return prior, bad

    # every interrupted run's dollars are counted before any task starts a call (review F1)
    pending = {}
    for task in tasks:
        tid = task["id"]
        if (d / f"{tid}.json").exists():
            if (d / f"{tid}.calls.jsonl").exists():    # the record was written just before a kill: stale
                (d / f"{tid}.calls.jsonl").unlink()
            continue
        pending[tid] = account(task)

    def one(task: dict[str, Any]) -> dict[str, Any]:
        tid = task["id"]
        target, jpath, label = d / f"{tid}.json", d / f"{tid}.calls.jsonl", f"{kind}:{tid}"
        if target.exists():
            log(f"{target} exists: built once, not run again")
            return json.loads(target.read_text(encoding="utf-8"))
        job, prompt, accept, extra = material_job(task, kind)
        prior, bad = pending.get(tid, ([], 0))
        journal = Journal(jpath)
        rows, chosen, stopped = attempts(make_call(job), prompt, job["model"], spend, accept, tid,
                                         journal, prior)
        rec = {"task": tid, "kind": kind, "model": job["model"], **meta,
               "prompt_sha256": sha256_text(prompt), **extra, "rows": rows,
               "accepted": chosen is not None, "accepted_call": chosen, "stopped": stopped,
               "replayed_calls": len(prior), "unreadable_journal_lines": bad}
        if chosen is not None:
            text = rows[chosen]["text"].strip()
            if kind == "sender":
                concepts = parse_sender_reply(text)["concepts"]
                rec.update(concepts=len(concepts), workspace_sha256=workspace_sha256(concepts))
            else:
                rec.update(words=len(text.split()), text_sha256=sha256_text(text))
        usd = sum(r["cost_usd"] for r in rows if not r.get("replayed"))
        with lock:                      # spend first, then the record, then the journal goes
            save_spend(out, spend, label, usd, run=journal.run)
            _write_atomic(target, json.dumps(rec, indent=1, ensure_ascii=False) + "\n")
            jpath.unlink(missing_ok=True)
        log(f"{kind} {tid}: calls={len(rows)} accepted={rec['accepted']} stopped={stopped} "
            f"usd={usd:.4f} total=${spend.total:.2f}")
        return rec

    with ThreadPoolExecutor(max_workers=runs.MAX_PARALLEL) as ex:
        return list(ex.map(one, tasks))


def _record(out: Path, kind: str, task_id: str) -> dict[str, Any]:
    p = out / KIND_DIR[kind] / f"{task_id}.json"
    if not p.is_file():
        raise FileNotFoundError(f"{p}: run the {KIND_DIR[kind]} phase for this task first")
    return json.loads(p.read_text(encoding="utf-8"))


def load_material(out: Path, tasks: list[dict[str, Any]]
                  ) -> tuple[dict[str, list[dict[str, Any]] | None], dict[str, str | None]]:
    """The accepted arm-3S workspaces and arm-5 digests by task id (None when not accepted), rebuilt
    from the stored replies and checked against their recorded sha256."""
    senders: dict[str, Any] = {}
    writers: dict[str, Any] = {}
    for t in tasks:
        tid = t["id"]
        for kind, store in (("sender", senders), ("writer", writers)):
            rec = _record(out, kind, tid)
            if not rec.get("accepted"):
                store[tid] = None
                continue
            text = rec["rows"][rec["accepted_call"]]["text"].strip()
            if kind == "sender":
                ws = parse_sender_reply(text)["concepts"]
                if workspace_sha256(ws) != rec["workspace_sha256"]:
                    raise ValueError(f"{tid}: the rebuilt workspace differs from the recorded one")
                store[tid] = ws
            else:
                if sha256_text(text) != rec["text_sha256"]:
                    raise ValueError(f"{tid}: the digest differs from the recorded one")
                store[tid] = text
    return senders, writers


# ---- receivers and gold (plan sections 4 and 6) ------------------------------------------------

def receiver_jobs(tasks: list[dict[str, Any]], receivers: tuple[str, ...] = RECEIVERS,
                  arms: tuple[str, ...] = ORDER, repeats: int = 1,
                  senders: dict[str, Any] | None = None, writers: dict[str, Any] | None = None
                  ) -> list[dict[str, Any]]:
    """One job per receiver, arm, task and repeat, in that order (item 13). Arm-3S and arm-5 jobs of
    a task without accepted material are marked ``missing`` and make no call (item 4)."""
    senders, writers = senders or {}, writers or {}
    texts: dict[tuple[str, str], tuple[str, str]] = {}
    for t in tasks:
        for arm in arms:
            try:
                texts[t["id"], arm] = (material(t, arm, workspace=senders.get(t["id"]),
                                                digest=writers.get(t["id"])), "")
            except LookupError as e:
                texts[t["id"], arm] = ("", str(e))
    jobs = []
    for model in receivers:
        for arm in arms:
            for t in tasks:
                text, missing = texts[t["id"], arm]
                for rep in range(repeats):
                    job = {"key": f"{t['id']}.{arm}.{LEVEL}.{short(model)}.r{rep}", "task": t["id"], "arm": arm,
                           "level": LEVEL, "repeat": rep, "model": model, "label": short(model),
                           "role": "receiver", "system": part1.SYSTEM[LEVEL]}
                    if missing:
                        job["missing"] = missing
                    else:
                        job["prompt"] = build_prompt(t, arm, text)
                    jobs.append(job)
    return jobs


def gold_jobs(tasks: list[dict[str, Any]], model: str) -> list[dict[str, Any]]:
    """Arm 2 at G0, once per task, with one gold model (plan section 6; item 10's ids)."""
    return [{"key": f"{t['id']}.2.{LEVEL}.gold-{short(model)}.r0", "task": t["id"], "arm": "2", "level": LEVEL,
             "repeat": 0, "model": model, "label": short(model), "role": "gold", "system": part1.SYSTEM[LEVEL],
             "prompt": build_prompt(t, "2", material(t, "2"))} for t in tasks]


def run_chunk(name: str, jobs: list[dict[str, Any]], tasks: list[dict[str, Any]], out: Path,
              make_call: MakeCall, spend: runs.Spend, meta: dict[str, Any],
              log: Callable[[str], None] = print) -> dict[str, Any]:
    """Run one chunk and write ``<out>/<name>.json``; a written chunk is never run again. Each call
    is journaled as it returns (``<name>.calls.jsonl``). If an earlier run of the chunk was killed,
    its journal is filed under ``interrupted/`` with its dollars counted (``recover``), and the
    chunk runs again in full: those calls' replies are never scored (review D2)."""
    target, jpath = out / f"{name}.json", out / f"{name}.calls.jsonl"
    if target.exists():
        if jpath.exists():              # the record was written just before a kill: stale
            jpath.unlink()
        log(f"{target} exists: not run again")
        return json.loads(target.read_text(encoding="utf-8"))
    target.parent.mkdir(parents=True, exist_ok=True)
    lost = recover(jpath, out, spend, name, log)
    by_id = {t["id"]: t for t in tasks}
    journal = Journal(jpath)
    check = ModelCheck(make_call, spend, journal)
    start = spend.total
    done = check.run(jobs, log=log)
    for r in done:
        r["models_reported"] = check.reported.get(r["key"], [])
        r["calls"] = check.calls.get(r["key"], [])
    added = spend.total - start
    calls = [c for r in done for c in r["calls"]]
    res = {"phase": name, **meta, "tasks": sorted({j["task"] for j in jobs}),
           "rows": [runs.score(by_id[r["task"]], r) for r in done if "cost_usd" in r],
           "missing": [runs.score(by_id[r["task"]], r) for r in done if r.get("error") == MISSING],
           "skipped": [r for r in done if "cost_usd" not in r and r.get("error") != MISSING],
           "calls_made": len(calls), "input_tokens_all": sum(c["input_tokens"] for c in calls),
           "output_tokens_all": sum(c["output_tokens"] for c in calls),
           "interrupted": [lost] if lost else [],
           "usd": round(added, 6), "total_usd": round(spend.total, 6)}
    save_spend(out, spend, name, added, run=journal.run)   # spend first, then the record, then the journal
    _write_atomic(target, json.dumps(res, indent=1, ensure_ascii=False) + "\n")
    jpath.unlink(missing_ok=True)
    return res


def load_rows(out: Path, phase: str, with_missing: bool = True) -> list[dict[str, Any]]:
    """Every row of a receiver or gold phase's chunks; missing-material rows included by default
    (the analysis scores them as failed)."""
    rows: list[dict[str, Any]] = []
    for p in sorted((out / phase).glob("*.json")):
        data = json.loads(p.read_text(encoding="utf-8"))
        rows += data["rows"] + (data.get("missing", []) if with_missing else [])
    return rows


def gold_account(tasks: list[dict[str, Any]], out: Path) -> tuple[dict[str, set[str]], dict[str, Any]]:
    """EXP-0024's gold check (``exp_0024_report.gold_check``) over the gold rows and the verdicts
    in ``<out>/gold_verdicts.json``: the scored checks per task (``keep`` for the analysis) and
    the account, whose ``pending`` lists the suspect checks without a verdict."""
    from research.experiments.exp_0024_report import gold_check
    p = out / "gold_verdicts.json"
    v = json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}
    return gold_check(tasks, load_rows(out, "gold"), v.get("keep", []), v.get("drop", []))


def material_problems(tasks: list[dict[str, Any]], out: Path) -> list[str]:
    out_ = []
    for kind in ("sender", "writer"):
        miss = [t["id"] for t in tasks if not (out / KIND_DIR[kind] / f"{t['id']}.json").is_file()]
        if miss:
            out_.append(f"no {kind} record for {miss}")
    return out_


def heldout_problems(tasks: list[dict[str, Any]], out: Path) -> list[str]:
    """What must exist before the first held-out receiver call (items 12 and 13)."""
    probs = material_problems(tasks, out)
    probs += [f"no gold run with {m}" for m in GOLD_MODELS if not (out / "gold" / f"{short(m)}.json").is_file()]
    if not probs:
        pending = gold_account(tasks, out)[1]["pending"]
        if pending:
            probs.append(f"{len(pending)} suspect gold checks have no verdict in gold_verdicts.json")
    return probs


# ---- the model elicitors (Q4) -------------------------------------------------------------------

def make_model_elicitor(model: str) -> Any:
    """The pinned model elicitor (guideline v2) with one call per ask: its own retry (``attempts=2``,
    "the first reply that parses wins") is made by ``run_elicitors`` instead, after a cap check
    (review D8)."""
    from tbs.model_elicitor import ModelElicitor
    return ModelElicitor(model=model, attempts=1)


def run_elicitors(tasks: list[dict[str, Any]], spend: runs.Spend, make_elicitor: Callable[[str], Any],
                  journal: Journal | None = None) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """The model elicitor on each message alone, with each model. Per message, a failed ask is
    asked again once (the elicitor's own retry, now behind the cap check: review D8), and an ask
    whose replies report another model is rerun once (item 10), whether or not it failed (D7). No
    ask starts once the cap is reached. An exception from an ask is an error (D2). Each ask is
    journaled. Rows (one per message and model: the last ask's issues and tokens, every ask's
    dollars, and ``asks``, each ask's numbers: D4) and cap skips."""
    rows, skipped = [], []
    for label, model in ELICITOR_MODELS:
        elicitor = make_elicitor(model)
        for t in tasks:
            base = {"task": t["id"], "label": label, "model": model}
            asks: list[dict[str, Any]] = []
            asked, retried, rerun = None, False, False
            while spend.allow():
                try:
                    asked = elicitor.ask(t["message"])
                except Exception as e:  # noqa: BLE001 - recorded in the row
                    asked = SimpleNamespace(issues=None, replies=[], error=f"exception: {type(e).__name__}: {e}")
                usd = sum(float(r.cost_usd or 0.0) for r in asked.replies)
                spend.add(usd)
                models = sorted({r.model for r in asked.replies if r.model})
                ask = {"error": asked.error, "replies": len(asked.replies), "model_reported": ",".join(models),
                       "input_tokens": sum(r.input_tokens for r in asked.replies),
                       "output_tokens": sum(r.output_tokens for r in asked.replies), "usd": usd}
                asks.append(ask)
                if journal is not None:
                    journal.write({**base, **{k: v for k, v in ask.items() if k != "usd"}, "cost_usd": usd})
                if asked.error and not retried:
                    retried = True
                    continue
                if models and models != [model] and not rerun:
                    rerun = True
                    continue
                break
            if asked is None:
                skipped.append({**base, "error": "cost_cap"})
                continue
            last = asks[-1]
            rows.append({**base, "error": asked.error, "issues": asked.issues or [],
                         "cost_usd": sum(a["usd"] for a in asks), "input_tokens": last["input_tokens"],
                         "output_tokens": last["output_tokens"], "replies": last["replies"],
                         "model_reported": last["model_reported"],
                         "models_reported": [a["model_reported"] for a in asks], "asks": asks})
    return rows, skipped


# ---- phases --------------------------------------------------------------------------------------

def run_phase(phase: str, tasks: list[dict[str, Any]], out: Path = OUT, set_name: str = "",
              make_call: MakeCall = make_cli_call, make_elicitor: Callable[[str], Any] | None = None,
              log: Callable[[str], None] = print, version: Callable[[], str] = cli_version,
              pins: Callable[[], list[str]] = pin_problems) -> dict[str, Any]:
    """Run one phase. Refuses, before any call, while a pinned module differs (item 6), while the
    tasks are not the frozen file's (``set_name`` given; review D5), or while the registered order
    is not met (items 12, 13 and 21; review D3): the held-out senders and writers wait for the
    dev chunks, gold for the held-out material, the held-out receivers for every gold verdict,
    and the elicitors for every held-out receiver chunk. Returns a summary."""
    if phase not in PHASES:
        raise ValueError(f"unknown phase {phase!r}")
    problems = pins()
    if problems:
        raise RuntimeError("pinned code differs from Amendment 2's pins; no call is made: " + "; ".join(problems))
    if set_name:
        if set_name not in TASKS:
            raise ValueError(f"unknown task set {set_name!r}")
        problems = task_problems(set_name)
        if not problems and tasks != cc.load_tasks(TASKS[set_name]):
            problems = [f"the tasks given are not those of the frozen {set_name} file"]
        if problems:
            raise RuntimeError("no call is made: " + "; ".join(problems))
    heldout = set_name == "heldout" or (not set_name and bool(tasks)
                                        and all(str(t["id"]).startswith(HELDOUT_PREFIX) for t in tasks))
    if phase in ("senders", "writers") and heldout:
        problems = [f"no dev chunk {c}" for c in DEV_CHUNKS if not (out / f"{c}.json").is_file()]
    elif phase in ("dev", "gold"):
        problems = material_problems(tasks, out)
    elif phase == "heldout":
        problems = heldout_problems(tasks, out)
    elif phase == "elicit":
        problems = [f"no held-out chunk {c}" for c in HELDOUT_CHUNKS if not (out / f"{c}.json").is_file()]
    if problems:
        raise RuntimeError(f"{phase}: not yet, in the registered order: " + "; ".join(problems))
    out.mkdir(parents=True, exist_ok=True)
    meta = {"driver_sha256": driver_sha256(), "cli_version": version()}
    spend = runs.load_spend(out)
    start = spend.total
    summary: dict[str, Any] = {"phase": phase, "tasks": [t["id"] for t in tasks], **meta}
    if phase in ("senders", "writers"):
        recs = run_material(phase[:-1], tasks, out, make_call, spend, meta, log)
        summary["accepted"] = {r["task"]: r["accepted"] for r in recs}
    elif phase in ("dev", "heldout"):
        senders, writers = load_material(out, tasks)
        groups = ([(m, ORDER) for m in RECEIVERS] if phase == "dev"
                  else [(m, (a,)) for m in RECEIVERS for a in ORDER])
        chunks = []
        for model, arms in groups:
            name = chunk_name(phase, model, None if phase == "dev" else arms[0])
            jobs = receiver_jobs(tasks, (model,), arms, REPEATS[phase], senders, writers)
            res = run_chunk(name, jobs, tasks, out, make_call, spend, meta, log)
            chunks.append({"chunk": name, "rows": len(res["rows"]), "missing": len(res["missing"]),
                           "skipped": len(res["skipped"]),
                           "errors": sum(1 for r in res["rows"] if r.get("error"))})
        summary["chunks"] = chunks
    elif phase == "gold":
        summary["chunks"] = []
        for model in GOLD_MODELS:
            res = run_chunk(f"gold/{short(model)}", gold_jobs(tasks, model), tasks, out, make_call, spend, meta, log)
            summary["chunks"].append({"chunk": f"gold/{short(model)}", "rows": len(res["rows"]),
                                      "errors": sum(1 for r in res["rows"] if r.get("error"))})
        info = gold_account(tasks, out)[1]
        summary["gold"] = {k: info[k] if not isinstance(info[k], list) else len(info[k])
                           for k in ("required", "confirmed", "suspect", "pending", "gold_errors")}
    else:  # elicit
        name = set_name or "tasks"
        target, jpath, label = out / f"elicit_{name}.json", out / f"elicit_{name}.calls.jsonl", f"elicit:{name}"
        if target.exists():
            raise FileExistsError(f"{target} exists; results are never replaced")
        lost = recover(jpath, out, spend, label, log)
        begin = spend.total
        journal = Journal(jpath)
        rows, skipped = run_elicitors(tasks, spend, make_elicitor or make_model_elicitor, journal)
        added = spend.total - begin
        save_spend(out, spend, label, added, run=journal.run)   # spend, then the record, then the journal
        asks = [a for r in rows for a in r["asks"]]
        _write_atomic(target, json.dumps({"phase": "elicit", **meta, "tasks": [t["id"] for t in tasks], "rows": rows,
                                          "skipped": skipped, "interrupted": [lost] if lost else [],
                                          "asks_made": len(asks),            # one call per ask (review E5)
                                          "input_tokens_all": sum(a["input_tokens"] for a in asks),
                                          "output_tokens_all": sum(a["output_tokens"] for a in asks),
                                          "usd": round(added, 6), "total_usd": round(spend.total, 6)},
                                         indent=1, ensure_ascii=False) + "\n")
        jpath.unlink(missing_ok=True)
        summary["rows"], summary["skipped"] = len(rows), len(skipped)
    summary["usd"] = round(spend.total - start, 6)
    summary["total_usd"] = round(spend.total, 6)
    return summary


# ---- plan section 9's additions and the costs the analysis needs -------------------------------

def material_report(tasks: list[dict[str, Any]], out: Path) -> list[dict[str, Any]]:
    """Per task, counts only: arm 3S's acceptance, concepts, drops, packet and carried values; arm
    5's acceptance, words against B and carried values; arms 2, 3 and 3L's carried values (P22)."""
    senders, writers = load_material(out, tasks)
    rows = []
    for t in tasks:
        tid = t["id"]
        srec, wrec = _record(out, "sender", tid), _record(out, "writer", tid)
        row: dict[str, Any] = {"task": tid, "required": sum(1 for c in t["checks"] if c["kind"] == "required"),
                               "B": budget(t)}
        for arm in ("2", "3", "3L"):
            row[f"carried_{arm}"] = len(runs.carried(t, material(t, arm)))
        for arm, rec in (("3S", srec), ("5", wrec)):
            row[arm] = {"accepted": rec["accepted"], "calls": len(rec["rows"]), "stopped": rec.get("stopped"),
                        "models": sorted({r["model_reported"] for r in rec["rows"]}),
                        "usd": round(sum(r["cost_usd"] for r in rec["rows"]), 6)}
        if senders[tid] is not None:
            parse = srec["rows"][srec["accepted_call"]]["parse"]
            doc = packet_3s(t, senders[tid])
            text = packet02.render_markdown(doc)
            row["3S"].update({k: parse[k] for k in ("concepts", "objects", "dropped_invalid", "dropped_duplicate",
                                                    "dropped_relations")},
                             packet_concepts=len(doc["concepts"]), mentions=len(doc["mentions"]),
                             status=doc["status"], words=len(text.split()), carried=len(runs.carried(t, text)))
        if writers[tid] is not None:
            row["5"].update(words=len(writers[tid].split()), carried=len(runs.carried(t, writers[tid])))
        rows.append(row)
    return rows


def material_costs(out: Path, tasks: list[dict[str, Any]], kind: str) -> dict[str, Any]:
    """Every call's tokens (CLI input, cache included, plus output) and dollars per task, and the
    means over tasks: S and S$ for the senders, W$ for the writers (items 5 and 7)."""
    per = {}
    for t in tasks:
        rows = _record(out, kind, t["id"])["rows"]
        per[t["id"]] = {"tokens": sum(r["input_tokens"] + r["output_tokens"] for r in rows),
                        "usd": sum(r["cost_usd"] for r in rows), "calls": len(rows)}
    n = len(per)
    return {"per_task": per, "mean_tokens": sum(p["tokens"] for p in per.values()) / n if n else float("nan"),
            "mean_usd": sum(p["usd"] for p in per.values()) / n if n else float("nan")}


def models_apart(out: Path, tasks: list[dict[str, Any]]) -> list[str]:
    """Tasks whose sender and writer report different models for the call used (or the last call),
    reported apart from Q6 (item 10)."""
    def used(rec: dict[str, Any]) -> str:
        if not rec["rows"]:
            return ""
        return rec["rows"][rec["accepted_call"] if rec["accepted_call"] is not None else -1]["model_reported"]
    return [t["id"] for t in tasks if used(_record(out, "sender", t["id"])) != used(_record(out, "writer", t["id"]))]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="EXP-0034 driver: the runs (part 2)")
    ap.add_argument("command", choices=("pins", "run", "material", "validity", "worksheet"))
    ap.add_argument("--phase", choices=PHASES)
    ap.add_argument("--set", dest="task_set", choices=("dev", "heldout"))
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args(argv)
    if args.command == "pins":
        probs = pin_problems() + task_problems("dev") + task_problems("heldout")
        print(json.dumps({"problems": probs, "driver_sha256": driver_sha256()}, indent=1))
        return 1 if probs else 0
    if args.command == "run" and not args.phase:
        ap.error("run needs --phase")
    fixed = SET_OF_PHASE.get(args.phase or "") if args.command == "run" else None
    if args.command == "worksheet":
        fixed = "heldout"
    if fixed and args.task_set and args.task_set != fixed:
        ap.error(f"--phase {args.phase} runs on the {fixed} tasks")
    set_name = fixed or args.task_set
    if not set_name:
        ap.error("--set is needed")
    probs = task_problems(set_name)
    if probs:
        print(json.dumps({"problems": probs}, indent=1))
        return 1
    tasks = cc.load_tasks(TASKS[set_name])
    out = Path(args.out)
    if args.command == "run":
        print(json.dumps(run_phase(args.phase, tasks, out, set_name=set_name), indent=1))
        return 0
    if args.command == "material":
        print(json.dumps(material_report(tasks, out), indent=1))
        return 0
    if args.command == "worksheet":
        from research.experiments.exp_0024_report import worksheet
        print(json.dumps(worksheet(tasks, load_rows(out, "gold")), indent=1, ensure_ascii=False))
        return 0
    rows = [runs.validity(t) for t in tasks]
    print(json.dumps(rows, indent=1, ensure_ascii=False))
    bad = [r["task"] for r in rows if r["checker_issues"] or not (r["oracle_ok"] and r["oracle_checks_ok"]
                                                                   and r["null_ok"]) or r["arm1_values"]
           or r["arm2_missing"] or r["arm2_inputs_missing"]]
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
