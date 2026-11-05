"""The installation check (ADR-0006 §6): run `docs/INSTALL.md`'s commands on a clean export.

    python3 -m research.install_check [--ref REF | --worktree] [--suite] [--json FILE]

1. **Export.** By default it exports REF (default ``HEAD``) with ``git archive`` into a temporary
   folder, so the folder has no ``.git`` and no git-ignored file. ``--worktree`` copies the files
   the next commit would hold instead (tracked files and untracked files git does not ignore), so
   a session can check a guide its commit does not hold yet.
2. **The guide.** It reads that export's ``docs/INSTALL.md`` and takes every fenced block whose
   info string is ``console``. A line starting with ``$ `` is a command. The lines after it, up to
   the next command or the end of the block, are its expected output.
3. **The commands** run in order in the export's root, as the guide says, with ``PYTHONPATH`` set
   to the export and ``TBS_RUNNER_CHILD``, ``TBS_JS_ENGINE`` and ``ANTHROPIC_API_KEY`` removed.
   Only ``python3 -m tbs ...`` commands are run; any other command is reported as not run. A
   final ``> FILE`` sends stdout to FILE inside the export.
4. **The comparison:** each command's stdout must equal its expected output, ignoring whitespace
   at the end of the whole output.
5. **With ``--suite``,** the unit-test suite also runs in the export, verbosely. The check reports
   the suite's last line, the tests that fail or error, and every skipped test with its reason.
   A test that needs the repository's git history is skipped in an export, with a reason that
   says so, and is named that way (runner session 59; before, it failed there).

**Not checked,** and printed as such:
- the ``no_secrets`` and ``file_size`` gates, which read git's list of changed files (an export
  has none);
- the extension (guide section 5) and the runner drill (section 6), which no session can run.

Exit 0 when every command ran and matched, and (with ``--suite``) the suite passed; 1 otherwise.
"""

from __future__ import annotations

import argparse
import ast
import difflib
import io
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tarfile
import tempfile
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parent.parent
GUIDE = "docs/INSTALL.md"
DROP_ENV = ("TBS_RUNNER_CHILD", "TBS_JS_ENGINE", "ANTHROPIC_API_KEY")
NOT_CHECKED = [
    "no_secrets and file_size gates: they read git's list of changed files, and an export has no .git",
    "the extension (guide section 5): no session can run a browser or JavaScript",
    "the runner drill (guide section 6): a runner refuses to start inside a session",
]


@dataclass
class Step:
    command: str
    expected: str
    block: int
    line: int


@dataclass
class Outcome:
    command: str
    line: int
    state: str  # match, differs, not run, error
    exit_code: int | None = None
    diff: list[str] = field(default_factory=list)
    note: str = ""


def parse_console(text: str) -> list[Step]:
    """Every ``$ `` command of every ```console block, with the output lines that follow it."""
    steps: list[Step] = []
    block, inside, current, lines = 0, False, None, []

    def close() -> None:
        nonlocal current, lines
        if current is not None:
            steps.append(Step(current[0], "\n".join(lines), block, current[1]))
        current, lines = None, []

    for n, raw in enumerate(text.splitlines(), 1):
        stripped = raw.strip()
        if not inside:
            if stripped.startswith("```") and stripped[3:].strip() == "console":
                inside, block = True, block + 1
            continue
        if stripped.startswith("```"):
            close()
            inside = False
            continue
        if raw.startswith("$ "):
            close()
            current = (raw[2:].strip(), n)
        elif current is not None:
            lines.append(raw)
    if inside:
        raise ValueError(f"unclosed console block {block}")
    return steps


def split_command(command: str) -> tuple[list[str] | None, str | None, str]:
    """``(argv, redirect, note)``; argv is None when the command is not run."""
    try:
        argv = shlex.split(command)
    except ValueError as exc:
        return None, None, f"cannot parse: {exc}"
    redirect = None
    if len(argv) >= 2 and argv[-2] == ">":
        redirect, argv = argv[-1], argv[:-2]
    if any(t in (">", ">>", "|", "&&", ";", "<") for t in argv):
        return None, None, "only one command with an optional final '> FILE' is run"
    if argv[:3] != ["python3", "-m", "tbs"]:
        return None, None, "not a python3 -m tbs command"
    if redirect is not None and (Path(redirect).is_absolute() or ".." in Path(redirect).parts):
        return None, None, "the redirect must stay inside the export"
    return [sys.executable, *argv[1:]], redirect, ""


def clean_env(root: Path) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k not in DROP_ENV}
    env["PYTHONPATH"] = str(root)
    return env


Runner = Callable[..., subprocess.CompletedProcess]


def run_guide(root: Path, steps: list[Step], run: Runner = subprocess.run) -> list[Outcome]:
    out: list[Outcome] = []
    env = clean_env(root)
    for s in steps:
        argv, redirect, note = split_command(s.command)
        if argv is None:
            out.append(Outcome(s.command, s.line, "not run", note=note))
            continue
        try:
            cp = run(argv, cwd=str(root), env=env, capture_output=True, text=True, timeout=300)
        except (OSError, subprocess.SubprocessError) as exc:
            out.append(Outcome(s.command, s.line, "error", note=f"{type(exc).__name__}: {exc}"))
            continue
        got = cp.stdout
        if redirect is not None:
            (root / redirect).write_text(cp.stdout, encoding="utf-8")
            got = ""
        if got.rstrip() == s.expected.rstrip():
            out.append(Outcome(s.command, s.line, "match", cp.returncode))
        else:
            diff = list(difflib.unified_diff(s.expected.rstrip().splitlines(), got.rstrip().splitlines(),
                                             "guide", "got", lineterm="", n=1))
            out.append(Outcome(s.command, s.line, "differs", cp.returncode, diff[:40],
                               note=(cp.stderr or "").strip()[-300:]))
    return out


def export_ref(repo: Path, ref: str, dest: Path) -> None:
    """``git archive REF`` extracted into ``dest`` (data filter: no links out, no absolute paths)."""
    cp = subprocess.run(["git", "-C", str(repo), "archive", "--format=tar", ref], capture_output=True, timeout=300)
    if cp.returncode != 0:
        raise RuntimeError(f"git archive {ref} failed: {cp.stderr.decode(errors='replace').strip()}")
    with tarfile.open(fileobj=io.BytesIO(cp.stdout)) as tf:
        tf.extractall(dest, filter="data")


def export_worktree(repo: Path, dest: Path) -> int:
    """Copy the files the next commit would hold: tracked, plus untracked files git does not ignore."""
    cp = subprocess.run(["git", "-C", str(repo), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                        capture_output=True, timeout=120)
    if cp.returncode != 0:
        raise RuntimeError("git ls-files failed")
    n = 0
    for rel in sorted({p for p in cp.stdout.decode("utf-8").split("\0") if p}):
        src = repo / rel
        if not src.is_file():  # a tracked file deleted in the working tree is not committed
            continue
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, target)
        n += 1
    return n


_FAILED = re.compile(r"^(FAIL|ERROR): (\S+) \(([^)]+)\)", re.M)
_HEADER = re.compile(r"^(\S+) \(([^)]+)\)")          # a verbose run's "name (module.Class.name)"
_SKIPPED = re.compile(r" \.\.\. skipped (.+)$")


def _reason(text: str) -> str:
    """The reason unittest prints with ``%r``, unquoted when it parses as a string literal."""
    try:
        value = ast.literal_eval(text)
    except (ValueError, SyntaxError):
        return text
    return value if isinstance(value, str) else text


def skipped_tests(stderr: str) -> list[dict[str, str]]:
    """Every skipped test of a verbose run, with its reason. A test with a docstring prints the
    docstring's first line after its name line, and the "... skipped" goes at the end of that."""
    out, current = [], None
    for line in stderr.splitlines():
        h = _HEADER.match(line)
        if h:
            current = h.group(2)
        s = _SKIPPED.search(line)
        if s and current:
            out.append({"test": current, "reason": _reason(s.group(1))})
    return sorted(out, key=lambda d: d["test"])


def summarize_suite(stderr: str, returncode: int) -> dict[str, Any]:
    ran = re.search(r"^Ran (\d+) tests?", stderr, re.M)
    last = [ln for ln in stderr.strip().splitlines() if ln.strip()][-1:] or [""]
    failed = sorted({f"{m.group(3)}" for m in _FAILED.finditer(stderr)})
    return {"ran": int(ran.group(1)) if ran else None, "last_line": last[0], "returncode": returncode,
            "passed": returncode == 0, "failed_or_errored": failed, "skipped": skipped_tests(stderr)}


def run_suite(root: Path, run: Runner = subprocess.run) -> dict[str, Any]:
    cp = run([sys.executable, "-m", "unittest", "discover", "-v", "-s", "tests", "-t", "."], cwd=str(root),
             env=clean_env(root), capture_output=True, text=True, timeout=3600)
    return summarize_suite(cp.stderr or "", cp.returncode)


def check(root: Path, suite: bool = False, run: Runner = subprocess.run) -> dict[str, Any]:
    guide = root / GUIDE
    if not guide.is_file():
        return {"ok": False, "error": f"{GUIDE} is not in the export", "not_checked": NOT_CHECKED}
    steps = parse_console(guide.read_text(encoding="utf-8"))
    outcomes = run_guide(root, steps, run)
    report: dict[str, Any] = {"commands": [asdict(o) for o in outcomes], "not_checked": NOT_CHECKED}
    ok = bool(outcomes) and all(o.state == "match" for o in outcomes)
    if suite:
        report["suite"] = run_suite(root, run)
        ok = ok and report["suite"]["passed"]
    report["ok"] = ok
    return report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    src = ap.add_mutually_exclusive_group()
    src.add_argument("--ref", default="HEAD", help="the commit to export with git archive (default HEAD)")
    src.add_argument("--worktree", action="store_true", help="copy the files the next commit would hold")
    ap.add_argument("--suite", action="store_true", help="also run the unit-test suite in the export")
    ap.add_argument("--json", type=Path, help="write the full report here")
    a = ap.parse_args(argv)
    with tempfile.TemporaryDirectory(prefix="tbs-install-check-") as d:
        root = Path(d) / "export"
        root.mkdir()
        if a.worktree:
            n = export_worktree(ROOT, root)
            source = f"working tree ({n} files)"
        else:
            export_ref(ROOT, a.ref, root)
            source = f"git archive {a.ref}"
        report = check(root, a.suite)
    report["source"] = source
    print(f"source: {source}")
    for c in report.get("commands", []):
        print(f"{c['state']:<8} line {c['line']:>3}  {c['command']}" + (f"  ({c['note']})" if c["note"] and c["state"] != "differs" else ""))
        for d_line in c["diff"]:
            print(f"    {d_line}")
    if "error" in report:
        print(f"error: {report['error']}")
    if "suite" in report:
        s = report["suite"]
        print(f"suite: ran {s['ran']}, last line {s['last_line']!r}, exit {s['returncode']}")
        for t in s["failed_or_errored"]:
            print(f"  failed or errored: {t}")
        for t in s.get("skipped", []):
            print(f"  skipped: {t['test']} ({t['reason']})")
    for n in report["not_checked"]:
        print(f"not checked: {n}")
    n_cmd = len(report.get("commands", []))
    n_ok = sum(c["state"] == "match" for c in report.get("commands", []))
    print(f"{'ok' if report['ok'] else 'FAIL'}: {n_ok} of {n_cmd} commands match")
    if a.json:
        a.json.write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
