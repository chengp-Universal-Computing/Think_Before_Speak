"""Build P01's patched copy of orchestrator/runner.py in a temporary tree and print the unified diff.

Usage: python3 make_patch.py TREE   (TREE: a `git archive bf3ad7f` extraction; only TREE is changed)
"""
import difflib
import sys
from pathlib import Path

tree = Path(sys.argv[1])
p = tree / "orchestrator/runner.py"
src = p.read_text(encoding="utf-8")
old_call = ('                    title = self._agent_commit_title() or f"Cycle {self.label(k)} session {n}: '
            'verified progress"\n')
new_call = '                    title = self._agent_commit_title() or self._default_title(k, n, rec, self._changed())\n'
anchor = "    def _agent_commit_title(self) -> str | None:\n"
method = '''    def _default_title(self, k: int, n: int, rec: dict[str, Any], changed: list[str]) -> str:
        """The title when the agent wrote no commit_message.txt. A failed session must not read as progress."""
        head = f"Cycle {self.label(k)} session {n}: "
        if rec.get("ok") is not False:  # a working session, or a checkpoint (no session record)
            return head + "verified progress"
        if rec.get("interrupted"):
            status = "interrupted by a runner restart"
        elif rec.get("usage_limited"):
            status = "stopped by a usage limit"
        elif rec.get("timed_out"):
            status = "timed out"
        else:
            status = f"failed (exit {rec.get('exit_code')})"
        ledgers = {str(self._run_path(self.cfg[c]).relative_to(self.paths.repo)) for c in ("legacy_ledger", "usage_ledger")}
        what = "runner records only" if changed and set(changed) <= ledgers else "its gated changes"
        return f"{head}session {status}, no commit message; {what}"

'''
assert src.count(old_call) == 1, "call site not found exactly once"
assert src.count(anchor) == 1, "anchor not found exactly once"
new = src.replace(old_call, new_call).replace(anchor, method + anchor)
p.write_text(new, encoding="utf-8")
sys.stdout.writelines(difflib.unified_diff(src.splitlines(True), new.splitlines(True),
                                           "a/orchestrator/runner.py", "b/orchestrator/runner.py"))
