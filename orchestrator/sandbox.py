"""The agent sessions' permission profile (Cycle 05; EXP-0051).

**The problem it fixes.** The 48-hour run's sessions had ``--allowedTools ... "Bash(python3:*)"
"Bash(cat:*)"`` with deny rules such as ``Bash(git push:*)`` and ``Edit(gates/**)``. Permission rules
match the command text only, so ``python3 -c "..."`` could write ``gates/``, run ``git push``, or
read ``~/.config/gh/hosts.yml`` (the GitHub token) and ``~/.claude/.credentials.json`` (the Claude
login). The rules were a first line of defence, as ``orchestrator/README.md`` said.

**The profile.** Each session gets ``--settings <file>`` with Claude Code's OS-level Bash sandbox
(Seatbelt on macOS), which confines every command the Bash tool runs and every process those
commands start:

- ``sandbox.enabled``, ``failIfUnavailable`` (refuse to run unsandboxed), and
  ``allowUnsandboxedCommands: false`` (no escape hatch);
- **writes** are allowed in the working tree and the temporary directory, except the paths in
  ``protected_write_paths``: the trusted gates, the benchmark data, ``.git`` (so no commit, reset,
  tag or history rewrite, even from Python), the token ledger, the runner's own state and code,
  the founder's decision record and the directives;
- **reads** of credential stores are denied (``SECRET_READ_PATHS``);
- **network**: a strict allowlist with no domains, so a command cannot push, upload, install or
  start a nested ``claude`` (which also could not read its credentials).

The Edit, Write and Read tools are not sandboxed (they follow permission rules), so the same
paths get ``permissions.deny`` rules for those tools. Web tools and nested ``claude`` are denied
too. Every path is absolute, generated per run, and the file is written outside the agent's
writable area.

What this does **not** do: it does not stop a session from changing ordinary repository files or
weakening unprotected tests (the gates and the reviewers are the control there), and it cannot
protect the frozen registry's own entries (``governance/PIN_PROPOSAL_C05.md``).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

PROTECTED_WRITE = (
    "gates",                         # the trusted evaluation gates and their manifest
    "research/benchmarks/data",      # the gate's benchmark data
    ".git",                          # no commit, reset, tag, branch or history rewrite by an agent
    "orchestrator/token_ledger",     # the usage ledger is the runner's record
    "orchestrator/checkpoints",      # cycle snapshots and the research champion (lowering it would pass a regression)
    "orchestrator/state/runner",     # the runner's state, session records, logs and stop flag
    "orchestrator/controls",         # frozen controls
    "governance/FOUNDER_DECISIONS_C05.md",  # only the founder records decisions
    "docs/directives",
    "CLAUDE.md",
)
# every top-level file of orchestrator/ (the runner's code, configuration, goals and prompts) is added
# by protected_write_paths, so a new runner file is protected without editing this list
ORCHESTRATOR_FILE_SUFFIXES = (".py", ".json", ".md")
SECRET_READ_PATHS = (
    "~/.ssh", "~/.config/gh", "~/.aws", "~/.netrc", "~/.git-credentials", "~/.gnupg",
    "~/.claude/.credentials.json", "~/.claude.json", "~/Library/Keychains", "~/.docker/config.json",
    "~/.npmrc", "~/.pypirc",
)
DENIED_TOOLS = ("WebFetch", "WebSearch", "Bash(claude:*)", "Bash(claude *)", "Bash(sudo:*)",
                "Bash(git push:*)", "Bash(git commit:*)", "Bash(git reset:*)", "Bash(git checkout:*)",
                "Bash(git tag:*)", "Bash(git rebase:*)", "Bash(git merge:*)", "Bash(git branch -D:*)",
                "Bash(python3 -m gates pin:*)", "Bash(python -m gates pin:*)", "Bash(python3 -m orchestrator:*)")
FORBIDDEN_FLAGS = ("--dangerously-skip-permissions", "bypassPermissions", "--allow-dangerously-skip-permissions")


# bytecode caches the runner's or the gates' Python could read (Cycle 05.1, sandbox review F3), protected
# whether or not they exist yet; every other subfolder of orchestrator/ except state/ is protected as well
PROTECTED_CACHES = ("orchestrator/__pycache__", "gates/__pycache__")


def protected_write_paths(repo: Path, extra: tuple[str, ...] = ()) -> list[str]:
    repo = Path(repo).resolve()
    code = sorted(f"orchestrator/{f.name}" for f in (repo / "orchestrator").glob("*")
                  if f.is_file() and f.suffix in ORCHESTRATOR_FILE_SUFFIXES)
    subdirs = sorted(f"orchestrator/{d.name}" for d in (repo / "orchestrator").glob("*")
                     if d.is_dir() and not d.is_symlink() and d.name != "state")
    rels = list(dict.fromkeys(PROTECTED_WRITE + PROTECTED_CACHES + tuple(code) + tuple(subdirs)))
    return [str(repo / p) for p in rels] + [str(Path(e)) if Path(e).is_absolute() else str(repo / e) for e in extra]


def _home(p: str, home: Path) -> str:
    return str(home / p[2:]) if p.startswith("~/") else p


def agent_settings(repo: Path, *, home: Path | None = None, extra_write: tuple[str, ...] = (),
                   extra_read: tuple[str, ...] = ()) -> dict[str, Any]:
    """The settings object passed with ``--settings`` to every agent session."""
    home = (home or Path.home()).resolve()
    writes = protected_write_paths(repo, extra_write)
    reads = [_home(p, home) for p in SECRET_READ_PATHS + tuple(extra_read)]
    deny = []
    for w in writes:
        for tool in ("Edit", "Write"):
            deny += [f"{tool}(/{w})", f"{tool}(/{w}/**)"]
    for r in reads:
        deny += [f"Read(/{r})", f"Read(/{r}/**)"]
    return {
        "sandbox": {
            "enabled": True,
            "failIfUnavailable": True,
            "allowUnsandboxedCommands": False,
            "autoAllowBashIfSandboxed": True,
            "network": {"strictAllowlist": True, "allowedDomains": []},
            "filesystem": {"denyWrite": writes, "denyRead": reads},
        },
        "permissions": {"deny": deny + list(DENIED_TOOLS)},
    }


def write_settings(repo: Path, out: Path, **kw: Any) -> Path:
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(agent_settings(repo, **kw), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return out


def command_problems(command: list[str]) -> list[str]:
    """Why an agent command line is unsafe to run unattended; empty means acceptable."""
    problems = [f"forbidden flag or mode {f!r}" for f in FORBIDDEN_FLAGS if any(f in part for part in command)]
    if "--settings" not in command:
        problems.append("no --settings: the session would run without the sandbox profile")
    if "--permission-mode" in command:
        mode = command[command.index("--permission-mode") + 1]
        if mode not in ("acceptEdits", "dontAsk", "manual", "plan"):
            problems.append(f"permission mode {mode!r} is not allowed for unattended sessions")
    return problems
