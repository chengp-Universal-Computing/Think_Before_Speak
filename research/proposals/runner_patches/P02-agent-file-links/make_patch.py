"""Build P02's patched copy of orchestrator/runner.py in a temporary tree and print the unified diff.

Usage: python3 -B make_patch.py TREE   (TREE: a `git archive` extraction of a commit whose
orchestrator/runner.py is blob f64f603b7d6f82ae049d97450083b445a5c0fe18, the live runner of run-28617b6b;
only TREE is changed)

P02 (Cycle 05, runner session 10): the runner reads, and for the cycle report writes, paths that agents
can write (orchestrator/state/commit_message.txt, handoff.md, handoff.json, REQUEST_FINISH, and the
report file) with plain Path.read_text/write_text, which follow symbolic links and block on a FIFO.
The patch reads such paths only through `_agent_text` (no link in any part below the repository,
O_NOFOLLOW | O_NONBLOCK, a regular file only, bounded), removes flag and title files without following
them, and writes the report by an atomic replace, refusing a linked folder.
"""
import difflib
import sys
from pathlib import Path

tree = Path(sys.argv[1])
p = tree / "orchestrator/runner.py"
src = p.read_text(encoding="utf-8")
new = src

EDITS = [
    # imports
    ("import signal\n", "import signal\nimport stat\n"),
    ("import tarfile\n", "import tarfile\nimport tempfile\n"),
    # REQUEST_FINISH
    ('''        f = self.paths.finish_flag
        if not f.exists():
            return None
        reason = re.sub(r"\\s+", " ", f.read_text(encoding="utf-8", errors="replace")).strip()[:300] or "(no reason given)"
        f.unlink()
''', '''        f = self.paths.finish_flag
        if not (f.exists() or f.is_symlink()):
            return None
        text = self._agent_text(f, 4096)  # P02: never through a link, never a FIFO
        reason = re.sub(r"\\s+", " ", text or "").strip()[:300] or "(no reason given)"
        self._drop_agent_file(f)
'''),
    # handoff.md
    ('''            handoff = nl_path.read_text(encoding="utf-8")[:12000]
''', '''            handoff = (self._agent_text(nl_path, 48000) or "")[:12000]  # P02
'''),
    # handoff.json
    ('''        try:
            pkt = ConceptPacket.from_json(path.read_text(encoding="utf-8"))
''', '''        text = self._agent_text(path, 4_000_000)  # P02: never through a link, never a FIFO
        if text is None:
            return "(previous TBS handoff was refused or missing; see the runner's events)"
        try:
            pkt = ConceptPacket.from_json(text)
'''),
    # commit_message.txt
    ('''        p = self.paths.state_dir / "commit_message.txt"
        if p.exists():
            title = p.read_text(encoding="utf-8").strip().splitlines()
            p.unlink()
            if title:
''', '''        p = self.paths.state_dir / "commit_message.txt"
        if p.exists() or p.is_symlink():
            title = (self._agent_text(p, 4096) or "").strip().splitlines()  # P02
            self._drop_agent_file(p)
            if title:
'''),
    # the cycle report
    ('''        if path.exists():
            text = path.read_text(encoding="utf-8")
            if "<!-- runner:begin" in text:
''', '''        old = self._agent_text(path, None)  # P02: a link or a FIFO is refused (an event), never followed
        if old is not None:
            text = old
            if "<!-- runner:begin" in text:
'''),
    ('''        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path
''', '''        why = self._agent_path_problem(path.parent)
        if why is not None:  # P02: a linked folder would put the report outside the repository
            self._event("agent_file_refused", f"{self._rel(path)}: its folder is {why}; report not written")
            return path
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".tmp-report-")
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)  # P02: replaces a link at ``path`` itself; never writes through it
        return path
'''),
    # the helpers, before _agent_commit_title
    ('''    def _agent_commit_title(self) -> str | None:
''', '''    def _rel(self, path: Path) -> str:
        try:
            return str(path.relative_to(self.paths.repo))
        except ValueError:
            return str(path)

    def _agent_path_problem(self, path: Path) -> str | None:
        """P02: why the runner must not open ``path``, a path agents can write, or None. No part of it below
        the repository may be a symbolic link."""
        try:
            rel = path.relative_to(self.paths.repo)
        except ValueError:
            return "outside the repository"
        cur = self.paths.repo
        for part in rel.parts:
            cur = cur / part
            if cur.is_symlink():
                return f"a symbolic link ({self._rel(cur)})"
        return None

    def _agent_text(self, path: Path, limit: int | None) -> str | None:
        """P02: the text of a file agents can write, or None when it is absent or refused (an event says
        why). Never read through a symbolic link; nothing but a regular file is read (opening a FIFO would
        block the runner); at most ``limit`` bytes (None: all), decoded as UTF-8 with replacement."""
        why = self._agent_path_problem(path)
        if why is None:
            try:
                fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            except FileNotFoundError:
                return None
            except OSError as e:
                why = f"cannot be opened ({e.strerror})"
            else:
                with os.fdopen(fd, "rb") as fh:
                    if stat.S_ISREG(os.fstat(fh.fileno()).st_mode):
                        data = fh.read() if limit is None else fh.read(limit)
                        return data.decode("utf-8", errors="replace")
                why = "not a regular file"
        self._event("agent_file_refused", f"{self._rel(path)}: {why}")
        return None

    def _drop_agent_file(self, path: Path) -> None:
        """P02: remove a flag or title file; a link is removed itself, never its target."""
        try:
            path.unlink()
        except FileNotFoundError:
            pass
        except OSError as e:
            self._event("agent_file_refused", f"{self._rel(path)}: cannot be removed ({e.strerror})")

    def _agent_commit_title(self) -> str | None:
'''),
]

for old, rep in EDITS:
    assert new.count(old) == 1, f"edit anchor not found exactly once: {old[:60]!r}"
    new = new.replace(old, rep)
p.write_text(new, encoding="utf-8")
sys.stdout.writelines(difflib.unified_diff(src.splitlines(True), new.splitlines(True),
                                           "a/orchestrator/runner.py", "b/orchestrator/runner.py"))
