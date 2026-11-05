"""EXP-0044 driver: the runs of ``cross_context_v3`` (analysis plan §3, §4 and §7, as amended).

Written by runner session 58 on 2026-11-04, after EXP-0044's Amendment 4 (the linker v2 addendum)
and before any EXP-0044 model call. No v3 task's text was read while it was written, and nothing
here ran on a v3 task file; its tests use EXP-0024's dev tasks as stand-ins.

It reuses EXP-0034's registered driver (``exp_0034.py``, frozen) by import: the journal, the model
check, the two-attempt senders and writers, the chunk runner with its recovery, the gold check and
the spend file. What differs (plan §3, §7 and §11; Amendments 2 and 4):

- **Arms** 2, 3, 3L, 3S, 3L2, 3S2 and 5, and no arm 1. 3L2 and 3S2 are 3L and 3S with linker v2
  (``tbs.candidates.packet02_linker_v2.compile_message``). 3S2 uses the same sender workspace as
  3S. Both go in arm 3L's prompt slot, as 3S does.
- **Order** within each receiver: 2, 3, 3S2, 3S, 5, 3L2, 3L (plan §7, step 9). Haiku's chunks
  come before sonnet's.
- **Linker v2's arms are switchable** (P14(c)). With ``v2=True`` (the default, since the addendum
  is recorded) a dev, gold or held-out receiver phase refuses to start unless ``v2_problems()``
  is empty (P12, P22). That needs: the pool entry ``linker_v2`` at the addendum's sha256
  (``V2_SHA256``), with ``batch_passed`` citing a passed batch record of that hash and one
  ``preregistered`` step citing EXP-0044's record, after it; the record stating linker v2's and
  its compile function's sha256; and both files having them. Linker v2's material is never built
  while it is not empty. ``v2=False`` (arms 2, 3, 3S, 5 and 3L) runs only when the record holds
  the dated no-v2 note (a line starting ``## The no-v2 note``), and ``v2=True`` only when it does
  not. The held-out receivers also need the dev chunks run with the same arms (P4).
- **Pins** (P11): EXP-0034's list without Q4's three, plus every module this driver reuses (all in
  ``research/frozen.json``), plus the four modules ``tbs/packet02.py`` builds the material with
  (pinned here only). Linker v2's two files are checked through P12.
- **Tasks:** dev is EXP-0034's D11 and D12 (``cross_context_v2/dev.json``); held-out is
  ``cross_context_v3/merged/heldout.json`` (8 tasks, H31 to H38). A task list with any held-out
  id counts as held-out.
- **Cost cap USD 10** (plan §7), in ``research/experiments/EXP-0044/runs/spend.json``. The cap is
  per output folder and per process, as EXP-0034's: run one process at a time on ``OUT``.
- **Registration (P4, step 5a).** Every held-out phase (senders, writers, gold, heldout) and every
  command on the held-out set refuse until EXP-0044's record states this file's sha256 and the
  analysis code's. The command line checks this, and the pins, before it loads a held-out task.
  So neither sha256 may be written into that record before the registration itself.
- **The order of steps 6 to 8.** The held-out senders and writers wait for the validity counts of
  exactly these tasks (``validity_heldout.json``, step 6, with no task failing). The gold run
  waits for the material counts of these tasks with this run's arms (``material_heldout.json``,
  P5). ``worksheet`` waits for both gold runs with one row per task.
- **Counts only before the gold verdicts (P8, P17).** ``validity`` and ``material`` print and save
  counts and flags, never a check id or task text.
- No elicitors and no labeller (Q4 is not run).

Version 2 (session 58, before registration and before any EXP-0044 model call) fixes the driver
review's findings D1 to D8 (``research/experiments/EXP-0044/driver_review.md``); D9 (one process
per output folder) is stated above, not changed.

Version 3 (session 59, after the one dev run and its pipeline review, before registration) changes
only what a held-out phase logs: a call's error string, which can hold part of a reply, is shown
by its length (``quiet_errors``; pipeline review V2, ``research/experiments/EXP-0044/pipeline_review.md``).
The dev run was made with version 2; prompts, arms, material, records and scoring are unchanged.

    python3 -m research.experiments.exp_0044 pins
    python3 -m research.experiments.exp_0044 run --phase senders --set dev      (then writers)
    python3 -m research.experiments.exp_0044 run --phase dev
    python3 -m research.experiments.exp_0044 material --set dev
    python3 -m research.experiments.exp_0044 validity --set heldout            (step 6, counts)
    python3 -m research.experiments.exp_0044 run --phase senders --set heldout  (then writers)
    python3 -m research.experiments.exp_0044 material --set heldout            (P5, counts)
    python3 -m research.experiments.exp_0044 run --phase gold
    python3 -m research.experiments.exp_0044 worksheet                          (the suspect gold checks)
    python3 -m research.experiments.exp_0044 run --phase heldout
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any, Callable

from research.benchmarks import cross_context as cc
from research.benchmarks import cross_context_v2 as task_check
from research.benchmarks.work_order import first_match
from research.experiments import exp_0024_runs as runs
from research.experiments import exp_0034 as base
from tbs import packet02
from tbs.candidates import packet02_linker_v2
from tbs.resolver import Unit

ROOT = base.ROOT
V2_ARMS = ("3L2", "3S2")
ORDER = ("2", "3", "3S2", "3S", "5", "3L2", "3L")       # plan §7, step 9
SLOT = {"2": "2", "3": "3", "3L": "3L", "3S": "3L", "3L2": "3L", "3S2": "3L", "5": "4"}
RECEIVERS = base.RECEIVERS                               # haiku first, then sonnet
GOLD_MODELS = base.GOLD_MODELS
LEVEL = base.LEVEL
OUT = ROOT / "research/experiments/EXP-0044/runs"
TASKS = {"dev": ROOT / "research/benchmarks/cross_context_v2/dev.json",
         "heldout": ROOT / "research/benchmarks/cross_context_v3/merged/heldout.json"}
TASKS_SHA256 = {"dev": "11967afa8aca3257f9a11e3b6eef62a53bec0450fd920bf8558f05e1bdd60403",
                "heldout": "915f30f9aa0cd70d01f38f0385d5e3c3394166166337d98ffa2d08a4f35696d0"}
COST_CAP_USD = 10.0                                      # plan §7
REPEATS = {"dev": 1, "heldout": 2}
PHASES = ("senders", "writers", "dev", "gold", "heldout")
SET_OF_PHASE = {"dev": "dev", "gold": "heldout", "heldout": "heldout"}
HELDOUT_PREFIX = "H"
MISSING = base.MISSING

RECORD = "research/experiments/EXP-0044-cross-context-v3-preregistration.md"
ANALYSIS = "research/experiments/exp_0044_analysis.py"
POOL = "research/candidates/pool.json"
POOL_ID = "linker_v2"
V2_FILE = "tbs/candidates/linker_v2.py"
V2_COMPILE = "tbs/candidates/packet02_linker_v2.py"
V2_SHA256 = "1b2dfc92bc384a11522b5fdcd31921a7b892fcb77973ab26dd47c1ec2f20851d"           # Amendment 4
V2_COMPILE_SHA256 = "91718f184b4b33b3ff85de448a49579e26d98ce2be398a1979c29e5de022f32d"   # Amendment 4

Q4_ONLY = ("tbs/model_elicitor.py", "tbs/elicitation.py", "tbs/candidates/elicitation_det_v2.py")
IMPORTED = {     # the modules this driver reuses, at their research/frozen.json hashes (session 58)
    "research/experiments/exp_0034.py": "fc17d0d26be769fcc3a6e85e3a1ad2cb99f5a9fb4e5dc7149bfdf382bff56673",
    "research/experiments/exp_0034_prompts.py": "15eace5783a825040d2ff1992e69ae1a0f8088ced7cde26ba8aab6b3cc5aa581",
    "research/experiments/exp_0034_sender.py": "d6f60a690a020fff2ef38971584826548ba0bf874d0393453037d53878e31047",
    "research/experiments/exp_0024.py": "a4af4444a5677a58a485125c67e2c1ce51510734375ac2306a9a90530ac78057",
    "research/experiments/exp_0024_runs.py": "428f99816e8327545789a50cc652b8ce98e927914e904658e7a82d6f311083e4",
    "research/experiments/exp_0024_report.py": "9f0b0a71c325c2b1989f6cd4d1a5bb029869505cbe1a9c1aefab4aeddb4fb866",
    "research/benchmarks/cross_context.py": "4c84949ca15db7b1e7535ea85fe88c36888cb41209cddac2d6a59e55869fa8c5",
    "research/benchmarks/work_order.py": "7f16f70556bc3478358e2a5221fe8591f5d0e21a46e2706f3300913824d1615b",
    "research/benchmarks/cross_context_v2.py": "273dfbe64bb071f74dcf9a6310090cd42c6449d78eedfb2ad9f2f66156f3c886",
}
MATERIAL_DEPS = {   # review D5: what tbs/packet02.py imports to build the arms' material (session 58 hashes;
    #                 not in research/frozen.json, so pinned here only)
    "tbs/closure.py": "22b1e411970a65f509b7687aa929de468f2dd868d2dad41df248e4240c744755",
    "tbs/concept.py": "8e390a76c4a972d0962d72ac96b272477d0198629453f2fab1ba635f4ce89463",
    "tbs/package.py": "ae3849d1d750c80bf4905f550ca13d46c338065b5e5c4b7b5d82807d09fb8e3c",
    "tbs/references.py": "f32f8c9a7ade67305609f0e827f47819130bea6b46607e4e2db60c09e9d9979f",
}
PINNED = {**{k: v for k, v in base.PINNED.items() if k not in Q4_ONLY}, **IMPORTED, **MATERIAL_DEPS}   # P11

MakeCall = base.MakeCall


def sha256_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def driver_sha256() -> str:
    return sha256_file(Path(__file__))


def pin_problems(root: Path = ROOT) -> list[str]:
    """Every pinned module (P11, and the reused ones) that is missing or differs from its pin."""
    out = []
    for rel, digest in PINNED.items():
        p = root / rel
        if not p.is_file():
            out.append(f"{rel}: missing")
        elif sha256_file(p) != digest:
            out.append(f"{rel}: sha256 differs from the registered pin")
    return out


def _passed_batch_of(root: Path, ev: Any, expected: Any) -> bool:
    """Whether ``ev`` is a review record of a passed batch of the candidate at ``expected``."""
    if not (isinstance(ev, str) and ev.startswith("research/review/records/") and ev.endswith(".json")):
        return False
    try:
        rec = json.loads((root / ev).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return (isinstance(rec, dict) and (rec.get("candidate") or {}).get("sha256") == expected
            and (rec.get("batch") or {}).get("outcome") == "passed")


def v2_problems(root: Path = ROOT) -> list[str]:
    """Why linker v2's arms may not run (P12 and P22); empty when they may. The expected sha256 is
    the pool entry's, from the entry whose history has a ``preregistered`` step citing EXP-0044's
    record (the addendum's committed entry); its ``batch_passed`` step must cite a passed batch
    record of that sha256 ("at it")."""
    try:
        pool = json.loads((root / POOL).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return [f"{POOL}: unreadable ({type(e).__name__})"]
    cands = pool.get("candidates") if isinstance(pool, dict) else None
    entry = next((e for e in cands or [] if isinstance(e, dict) and e.get("id") == POOL_ID), None)
    if entry is None:
        return [f"{POOL}: no entry {POOL_ID}"]
    out = []
    expected = entry.get("sha256")
    if expected != V2_SHA256:                    # review D4: the addendum's hash, not any later one
        out.append(f"{POOL_ID}: the pool's sha256 is not the addendum's ({V2_SHA256[:12]}...)")
    if entry.get("file") != V2_FILE:
        out.append(f"{POOL_ID}: the pool names {entry.get('file')!r}, not {V2_FILE}")
    if entry.get("status") in ("rejected", "retired"):
        out.append(f"{POOL_ID}: status {entry.get('status')}")
    hist = [s for s in entry.get("history") or [] if isinstance(s, dict)]
    steps = [s.get("status") for s in hist]
    prereg = [i for i, s in enumerate(hist) if s.get("status") == "preregistered"
              and RECORD in (s.get("evidence") or [])]
    if "batch_passed" not in steps:
        out.append(f"{POOL_ID}: has not reached batch_passed")
    elif not any(_passed_batch_of(root, ev, expected) for s in hist if s.get("status") == "batch_passed"
                 for ev in s.get("evidence") or []):
        out.append(f"{POOL_ID}: batch_passed cites no passed batch record of this sha256")
    if not prereg:
        out.append(f"{POOL_ID}: no preregistered step citing {RECORD} (the addendum)")
    elif len(prereg) > 1:
        out.append(f"{POOL_ID}: more than one preregistered step cites {RECORD} (P23: one addendum)")
    elif "batch_passed" in steps and steps.index("batch_passed") > prereg[0]:
        out.append(f"{POOL_ID}: preregistered comes before batch_passed")
    try:
        text = (root / RECORD).read_text(encoding="utf-8")
    except OSError:
        text = ""
    if V2_SHA256 not in text:
        out.append(f"{RECORD} does not state linker v2's sha256")
    if V2_COMPILE_SHA256 not in text:
        out.append(f"{RECORD} does not state the compile function's sha256")
    for rel, digest in ((V2_FILE, V2_SHA256), (V2_COMPILE, V2_COMPILE_SHA256)):
        p = root / rel
        if not p.is_file():
            out.append(f"{rel}: missing")
        elif sha256_file(p) != digest:
            out.append(f"{rel}: sha256 differs from the addendum's")
    return out


def registration_problems(root: Path = ROOT) -> list[str]:
    """Step 5a: EXP-0044's record states this driver's sha256 and the analysis code's."""
    try:
        text = (root / RECORD).read_text(encoding="utf-8")
    except OSError:
        text = ""
    out = []
    if driver_sha256() not in text:
        out.append(f"{RECORD} does not state this driver's sha256 (step 5a)")
    a = root / ANALYSIS
    if not a.is_file():
        out.append(f"{ANALYSIS}: missing (it is registered with the driver)")
    elif sha256_file(a) not in text:
        out.append(f"{RECORD} does not state the analysis code's sha256 (step 5a)")
    return out


NO_V2_HEADING = "## The no-v2 note"     # P14(b) and P23: the dated note that drops arms 3L2 and 3S2


def no_v2_noted(root: Path = ROOT) -> bool:
    """Whether EXP-0044's record holds the dated no-v2 note (a line starting with NO_V2_HEADING)."""
    try:
        text = (root / RECORD).read_text(encoding="utf-8")
    except OSError:
        return False
    return any(line.startswith(NO_V2_HEADING) for line in text.splitlines())


def task_problems(name: str, path: Path | None = None) -> list[str]:
    """A frozen task file that is missing or differs from its registered sha256 (hash only)."""
    p = path or TASKS[name]
    if not p.is_file():
        return [f"{p}: missing"]
    if sha256_file(p) != TASKS_SHA256[name]:
        return [f"{p}: sha256 differs from the frozen file"]
    return []


def arms_for(v2: bool = True) -> tuple[str, ...]:
    return ORDER if v2 else tuple(a for a in ORDER if a not in V2_ARMS)


DEV_CHUNKS = base.DEV_CHUNKS


def heldout_chunks(v2: bool = True) -> tuple[str, ...]:
    return tuple(base.chunk_name("heldout", m, a) for m in RECEIVERS for a in arms_for(v2))


# ---- the arms' material (plan §3) -----------------------------------------------------------------

def packet_v2(task: dict[str, Any], workspace: list[dict[str, Any]],
              check: Callable[[], list[str]] | None = None) -> dict[str, Any]:
    """Linker v2 and the closure over ``workspace`` (arm 3L2 over the author's, 3S2 over the
    sender's). Refuses while ``v2_problems()`` is not empty (P22)."""
    problems = (check or v2_problems)()
    if problems:
        raise RuntimeError("linker v2's material is not built: " + "; ".join(problems))
    return packet02_linker_v2.compile_message(task["message"], Unit(workspace))


def material(task: dict[str, Any], arm: str, workspace: list[dict[str, Any]] | None = None,
             digest: str | None = None, check: Callable[[], list[str]] | None = None) -> str:
    """What the receiver gets besides the message and the work order, for every arm."""
    if arm in ("2", "3", "3L", "3S", "5"):
        return base.material(task, arm, workspace=workspace, digest=digest)
    if arm == "3L2":
        return packet02.render_markdown(packet_v2(task, task["workspace"], check))
    if arm == "3S2":
        if not workspace:
            raise LookupError(f"{task['id']}: no accepted arm-3S workspace (arm 3S2 uses the same)")
        return packet02.render_markdown(packet_v2(task, workspace, check))
    raise ValueError(f"unknown arm {arm!r}")


def build_prompt(task: dict[str, Any], arm: str, material_text: str) -> str:
    """EXP-0024's G0 receiver prompt, with 3S, 3L2 and 3S2 in arm 3L's slot and arm 5 in arm 4's."""
    if arm not in SLOT:
        raise ValueError(f"unknown arm {arm!r}")
    return base.part1.build_prompt(task, SLOT[arm], LEVEL, material_text)


def receiver_jobs(tasks: list[dict[str, Any]], receivers: tuple[str, ...] = RECEIVERS,
                  arms: tuple[str, ...] = ORDER, repeats: int = 1,
                  senders: dict[str, Any] | None = None, writers: dict[str, Any] | None = None,
                  check: Callable[[], list[str]] | None = None) -> list[dict[str, Any]]:
    """One job per receiver, arm, task and repeat, in that order. Jobs of arms 3S, 3S2 and 5 for a
    task without accepted material are marked ``missing`` and make no call (EXP-0034's item 4)."""
    senders, writers = senders or {}, writers or {}
    texts: dict[tuple[str, str], tuple[str, str]] = {}
    for t in tasks:
        for arm in arms:
            try:
                texts[t["id"], arm] = (material(t, arm, workspace=senders.get(t["id"]),
                                                digest=writers.get(t["id"]), check=check), "")
            except LookupError as e:
                texts[t["id"], arm] = ("", str(e))
    jobs = []
    for model in receivers:
        for arm in arms:
            for t in tasks:
                text, missing = texts[t["id"], arm]
                for rep in range(repeats):
                    job = {"key": f"{t['id']}.{arm}.{LEVEL}.{base.short(model)}.r{rep}", "task": t["id"],
                           "arm": arm, "level": LEVEL, "repeat": rep, "model": model,
                           "label": base.short(model), "role": "receiver", "system": base.part1.SYSTEM[LEVEL]}
                    if missing:
                        job["missing"] = missing
                    else:
                        job["prompt"] = build_prompt(t, arm, text)
                    jobs.append(job)
    return jobs


gold_jobs = base.gold_jobs            # arm 2 at G0 once per held-out task, with opus and with sonnet


# ---- the spend file (USD 10) ---------------------------------------------------------------------

def load_spend(out: Path) -> runs.Spend:
    """The recorded total, under EXP-0044's cap (``exp_0024_runs.load_spend`` has USD 15)."""
    p = out / "spend.json"
    return runs.Spend(COST_CAP_USD, json.loads(p.read_text(encoding="utf-8"))["total_usd"] if p.exists() else 0.0)


def ensure_spend_file(out: Path) -> None:
    """Create the spend file with this cap before ``exp_0034.save_spend`` first writes it (that
    function would write EXP-0034's USD 15 into a new file); refuse a file with another cap."""
    p = out / "spend.json"
    if not p.exists():
        base._write_atomic(p, json.dumps({"cap_usd": COST_CAP_USD, "phases": [], "total_usd": 0.0}, indent=1) + "\n")
        return
    cap = json.loads(p.read_text(encoding="utf-8")).get("cap_usd")
    if cap != COST_CAP_USD:
        raise RuntimeError(f"{p}: cap_usd {cap!r} is not EXP-0044's {COST_CAP_USD}")


# ---- counts before the gold verdicts (plan §8; P5, P8, P17) ---------------------------------------

def validity_counts(task: dict[str, Any]) -> dict[str, Any]:
    """Step 6 for one task, counts and flags only: the task check (``cross_context_v2``), the oracle
    and null scores, the required values in the message or work order (the task check's own rule,
    in place of arm 1's input), arm 2's input, and arm 3's carried values."""
    v = runs.validity(task)
    req = [c for c in task["checks"] if c["kind"] == "required"]
    in_text = sum(1 for c in req if first_match(c["any_of"], task["message"])
                  or first_match(c["any_of"], task.get("work_order") or ""))
    return {"task": task["id"], "task_check_issues": len(task_check.validate_task(task)),
            "oracle_ok": v["oracle_ok"], "oracle_checks_ok": v["oracle_checks_ok"], "null_ok": v["null_ok"],
            "required_in_message_or_order": in_text, "required_in_arm1_prompt": len(v["arm1_values"]),
            "required": v["required"],
            "derived": len(v["derived"]), "arm2_missing": len(v["arm2_missing"]),
            "arm2_inputs_missing": len(v["arm2_inputs_missing"]), "arm3_carried": v["arm3_carried"],
            "arm3_inputs_missing": len(v["arm3_inputs_missing"])}


def validity_failed(row: dict[str, Any]) -> bool:
    return bool(row["task_check_issues"] or not (row["oracle_ok"] and row["oracle_checks_ok"] and row["null_ok"])
                or row["required_in_message_or_order"] or row["arm2_missing"] or row["arm2_inputs_missing"])


def _packet_counts(task: dict[str, Any], doc: dict[str, Any]) -> tuple[dict[str, Any], str]:
    text = packet02.render_markdown(doc)
    return ({"packet_concepts": len(doc["concepts"]), "mentions": len(doc["mentions"]), "status": doc["status"],
             "words": len(text.split()), "chars": len(text), "carried": len(runs.carried(task, text))}, text)


def material_report(tasks: list[dict[str, Any]], out: Path, v2: bool = True,
                    check: Callable[[], list[str]] | None = None) -> list[dict[str, Any]]:
    """Per task, counts only (P5, P17): arms 2, 3, 3L and 3L2's carried values and rendered
    characters; arm 3S's acceptance, concepts and drops; arms 3S and 3S2's packets (concepts,
    mentions, status, words, characters, carried values) and whether they are byte-identical (P13);
    arm 5's acceptance, words against B and carried values."""
    senders, writers = base.load_material(out, tasks)
    rows = []
    for t in tasks:
        tid = t["id"]
        srec, wrec = base._record(out, "sender", tid), base._record(out, "writer", tid)
        row: dict[str, Any] = {"task": tid, "required": sum(1 for c in t["checks"] if c["kind"] == "required"),
                               "B": base.budget(t)}
        for arm in ("2", "3", "3L") + (("3L2",) if v2 else ()):
            text = material(t, arm, check=check)
            row[f"carried_{arm}"] = len(runs.carried(t, text))
            row[f"chars_{arm}"] = len(text)
        if v2:
            row["3L2_same_as_3L"] = row["chars_3L2"] == row["chars_3L"] and material(t, "3L2", check=check) == material(t, "3L")
        for arm, rec in (("3S", srec), ("5", wrec)):
            row[arm] = {"accepted": rec["accepted"], "calls": len(rec["rows"]), "stopped": rec.get("stopped"),
                        "models": sorted({r["model_reported"] for r in rec["rows"]}),
                        "usd": round(sum(r["cost_usd"] for r in rec["rows"]), 6)}
        ws = senders[tid]
        if ws is not None:
            parse = srec["rows"][srec["accepted_call"]]["parse"]
            counts, text_s = _packet_counts(t, base.packet_3s(t, ws))
            row["3S"].update({k: parse[k] for k in ("concepts", "objects", "dropped_invalid", "dropped_duplicate",
                                                    "dropped_relations")}, **counts)
            if v2:
                counts2, text_s2 = _packet_counts(t, packet_v2(t, ws, check))
                row["3S2"] = {**counts2, "same_as_3S": text_s2 == text_s}
        if writers[tid] is not None:
            row["5"].update(words=len(writers[tid].split()), carried=len(runs.carried(t, writers[tid])))
        rows.append(row)
    return rows


def _save_once(path: Path, data: Any) -> str:
    """Write a counts file once; a second run must give the same content (never replaced)."""
    text = json.dumps(data, indent=1, ensure_ascii=False) + "\n"
    if path.exists():
        if path.read_text(encoding="utf-8") != text:
            raise RuntimeError(f"{path} exists with other content; counts files are never replaced")
        return "unchanged"
    path.parent.mkdir(parents=True, exist_ok=True)
    base._write_atomic(path, text)
    return "written"


# ---- phases --------------------------------------------------------------------------------------

def quiet_errors(log: Callable[[str], None]) -> Callable[[str], None]:
    """Pipeline review V2: ``exp_0024_runs.run_jobs`` logs each call's error string, and a CLI error
    can hold up to 300 characters of the call's stderr or stdout (``paired_handoff``), so of a
    reply. On held-out phases the log shows only the error's length; the error itself stays in the
    chunk record. Lines without an error (``err=-``) pass unchanged."""
    def out(line: str) -> None:
        i, j = line.find(" err="), line.rfind(" total=")
        if i >= 0 and j > i and line[i + 5:j] != "-":
            line = f"{line[:i]} err=<{j - i - 5} characters, in the chunk record>{line[j:]}"
        log(line)
    return out


def _any_heldout(tasks: list[dict[str, Any]], set_name: str) -> bool:
    """A held-out set, or any held-out id among the tasks (a mixed list counts as held-out)."""
    return set_name == "heldout" or any(str(t["id"]).startswith(HELDOUT_PREFIX) for t in tasks)


def _all_heldout(tasks: list[dict[str, Any]], set_name: str) -> bool:
    return set_name == "heldout" or (bool(tasks) and all(str(t["id"]).startswith(HELDOUT_PREFIX) for t in tasks))


def run_phase(phase: str, tasks: list[dict[str, Any]], out: Path = OUT, set_name: str = "",
              make_call: MakeCall = base.make_cli_call, log: Callable[[str], None] = print,
              version: Callable[[], str] = base.cli_version, pins: Callable[[], list[str]] = pin_problems,
              v2: bool = True, v2_check: Callable[[], list[str]] = v2_problems,
              registered: Callable[[], list[str]] = registration_problems,
              no_v2: Callable[[], bool] = no_v2_noted) -> dict[str, Any]:
    """Run one phase. Refuses before any call while: a pinned module differs; a held-out phase
    (any held-out task) runs before registration (step 5a); the tasks are not the frozen file's
    (``set_name`` given); linker v2's arms are on and ``v2_problems()`` is not empty (P12, P22);
    the arms disagree with the record (``v2=False`` needs the dated no-v2 note, and ``v2=True``
    its absence; the held-out receivers need the dev chunks run with the same arms); or the
    registered order is not met (the held-out senders and writers wait for the dev chunks and the
    validity counts of exactly these tasks, gold for the held-out material and its counts, the
    held-out receivers for every gold verdict). Returns a summary."""
    if phase not in PHASES:
        raise ValueError(f"unknown phase {phase!r}")
    problems = pins()
    if problems:
        raise RuntimeError("pinned code differs from the pins; no call is made: " + "; ".join(problems))
    if phase == "dev" and _any_heldout(tasks, set_name):
        raise ValueError("the dev phase runs on the dev tasks only")
    if phase in ("gold", "heldout") and not _all_heldout(tasks, set_name):
        raise ValueError(f"the {phase} phase runs on the held-out tasks only")
    heldout = _any_heldout(tasks, set_name) or phase in ("gold", "heldout")
    if heldout:
        problems = registered()
        if problems:
            raise RuntimeError(f"{phase}: no held-out call before the driver and the analysis code are "
                               "registered (step 5a): " + "; ".join(problems))
    if set_name:
        if set_name not in TASKS:
            raise ValueError(f"unknown task set {set_name!r}")
        problems = task_problems(set_name)
        if not problems and tasks != cc.load_tasks(TASKS[set_name]):
            problems = [f"the tasks given are not those of the frozen {set_name} file"]
        if problems:
            raise RuntimeError("no call is made: " + "; ".join(problems))
    if phase in ("dev", "gold", "heldout"):
        noted = no_v2()
        if v2 and noted:
            raise RuntimeError(f"{phase}: the record holds the no-v2 note, so arms 3L2 and 3S2 do not run "
                               "(run with v2=False)")
        if not v2 and not noted:
            raise RuntimeError(f"{phase}: running without arms 3L2 and 3S2 needs the dated no-v2 note in "
                               f"the record ({NO_V2_HEADING!r}; P14, P23)")
    if v2 and phase in ("dev", "heldout"):
        problems = v2_check()
        if problems:
            raise RuntimeError(f"{phase}: linker v2's arms may not run (P12, P22): " + "; ".join(problems))
    arms = arms_for(v2)
    if phase in ("senders", "writers") and heldout:
        problems = [f"no dev chunk {c}" for c in DEV_CHUNKS if not (out / f"{c}.json").is_file()]
        vp = out / "validity_heldout.json"
        if not vp.is_file():
            problems.append("no validity counts (validity --set heldout, step 6)")
        else:
            vrows = json.loads(vp.read_text(encoding="utf-8"))
            if sorted(r.get("task") for r in vrows) != sorted(t["id"] for t in tasks):
                problems.append("the validity counts are not those of these tasks (step 6)")
            elif any(validity_failed(r) for r in vrows):
                problems.append("a held-out task fails the validity counts (step 6)")
    elif phase == "dev":
        problems = base.material_problems(tasks, out)
    elif phase == "gold":
        problems = base.material_problems(tasks, out)
        mp = out / "material_heldout.json"
        if not problems and not mp.is_file():
            problems = ["no material counts (material --set heldout, P5)"]
        elif not problems:                       # review D3: these tasks, with these arms
            mrows = json.loads(mp.read_text(encoding="utf-8"))
            if sorted(r.get("task") for r in mrows) != sorted(t["id"] for t in tasks):
                problems = ["the material counts are not those of these tasks (P5)"]
            elif any(("carried_3L2" in r) != v2 for r in mrows):
                problems = ["the material counts were made with other arms than this run's (P5)"]
    elif phase == "heldout":
        problems = base.heldout_problems(tasks, out)
        for c in DEV_CHUNKS:                     # P4: the one dev run checked these arms
            p = out / f"{c}.json"
            got = json.loads(p.read_text(encoding="utf-8")).get("arms") if p.is_file() else None
            if got != list(arms):
                problems.append(f"dev chunk {c} ran the arms {got}, not {list(arms)}")
    if problems:
        raise RuntimeError(f"{phase}: not yet, in the registered order: " + "; ".join(problems))
    if heldout:                                  # pipeline review V2: no reply text in the log
        log = quiet_errors(log)
    out.mkdir(parents=True, exist_ok=True)
    ensure_spend_file(out)
    meta = {"driver_sha256": driver_sha256(), "cli_version": version()}
    spend = load_spend(out)
    start = spend.total
    summary: dict[str, Any] = {"phase": phase, "tasks": [t["id"] for t in tasks], **meta}
    if phase in ("senders", "writers"):
        recs = base.run_material(phase[:-1], tasks, out, make_call, spend, meta, log)
        summary["accepted"] = {r["task"]: r["accepted"] for r in recs}
    elif phase in ("dev", "heldout"):
        senders, writers = base.load_material(out, tasks)
        groups = ([(m, arms) for m in RECEIVERS] if phase == "dev"
                  else [(m, (a,)) for m in RECEIVERS for a in arms])
        chunks = []
        for model, chunk_arms in groups:
            name = base.chunk_name(phase, model, None if phase == "dev" else chunk_arms[0])
            jobs = receiver_jobs(tasks, (model,), chunk_arms, REPEATS[phase], senders, writers, v2_check)
            res = base.run_chunk(name, jobs, tasks, out, make_call, spend, {**meta, "arms": list(chunk_arms)}, log)
            chunks.append({"chunk": name, "rows": len(res["rows"]), "missing": len(res["missing"]),
                           "skipped": len(res["skipped"]),
                           "errors": sum(1 for r in res["rows"] if r.get("error"))})
        summary["chunks"] = chunks
    else:  # gold
        summary["chunks"] = []
        for model in GOLD_MODELS:
            name = f"gold/{base.short(model)}"
            res = base.run_chunk(name, gold_jobs(tasks, model), tasks, out, make_call, spend, meta, log)
            summary["chunks"].append({"chunk": name, "rows": len(res["rows"]),
                                      "errors": sum(1 for r in res["rows"] if r.get("error"))})
        info = base.gold_account(tasks, out)[1]
        summary["gold"] = {k: info[k] if not isinstance(info[k], list) else len(info[k])
                           for k in ("required", "confirmed", "suspect", "pending", "gold_errors")}
    summary["usd"] = round(spend.total - start, 6)
    summary["total_usd"] = round(spend.total, 6)
    return summary


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="EXP-0044 driver (cross_context_v3)")
    ap.add_argument("command", choices=("pins", "run", "material", "validity", "worksheet"))
    ap.add_argument("--phase", choices=PHASES)
    ap.add_argument("--set", dest="task_set", choices=("dev", "heldout"))
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--no-v2", action="store_true",
                    help="without arms 3L2 and 3S2; only after the dated no-v2 note (P14)")
    args = ap.parse_args(argv)
    v2 = not args.no_v2
    if args.command == "pins":
        probs = pin_problems() + task_problems("dev") + task_problems("heldout") + (v2_problems() if v2 else [])
        print(json.dumps({"problems": probs, "driver_sha256": driver_sha256(),
                          "registration": registration_problems()}, indent=1))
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
    probs = task_problems(set_name) + pin_problems()
    if set_name == "heldout":
        probs += registration_problems()          # before any held-out task is loaded (step 5a)
    if args.command == "material" and v2 == no_v2_noted():
        probs.append("the arms disagree with the record: --no-v2 needs the dated no-v2 note, "
                     "and the v2 arms need its absence")
    if probs:
        print(json.dumps({"problems": probs}, indent=1))
        return 1
    tasks = cc.load_tasks(TASKS[set_name])
    out = Path(args.out)
    if args.command == "worksheet":               # the gold check reads complete gold runs only
        from research.experiments.exp_0034_report import gold_problems
        gp = gold_problems(tasks, out)
        if gp:
            print(json.dumps({"problems": gp}, indent=1))
            return 1
    if args.command == "run":
        print(json.dumps(run_phase(args.phase, tasks, out, set_name=set_name, v2=v2), indent=1))
        return 0
    if args.command == "material":
        rows = material_report(tasks, out, v2)
        state = _save_once(out / f"material_{set_name}.json", rows)
        print(json.dumps({"file": f"material_{set_name}.json", "state": state, "rows": rows}, indent=1))
        return 0
    if args.command == "worksheet":
        from research.experiments.exp_0024_report import worksheet
        print(json.dumps(worksheet(tasks, base.load_rows(out, "gold")), indent=1, ensure_ascii=False))
        return 0
    rows = [validity_counts(t) for t in tasks]
    state = _save_once(out / f"validity_{set_name}.json", rows)
    print(json.dumps({"file": f"validity_{set_name}.json", "state": state, "rows": rows}, indent=1))
    return 1 if any(validity_failed(r) for r in rows) else 0


if __name__ == "__main__":
    raise SystemExit(main())
