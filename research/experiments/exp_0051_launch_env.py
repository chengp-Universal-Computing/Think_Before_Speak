"""EXP-0051, part E: one tiny real session under exactly the launchd job's environment.

    python3 -m research.experiments.exp_0051_launch_env --json research/experiments/EXP-0051/launch_env.json

The runner under launchd sees only the variables the job sets (``orchestrator/supervisor.py``
``job``). This starts ``claude -p`` with that environment and nothing else (``env`` cleared), the
sandbox profile, a small model and a spending cap, in a disposable clone, and asks for two shell
commands: one that makes a temporary directory (the sandbox must allow ``$TMPDIR``) and one that
prints the shell. Checks: exit 0; a result with ``modelUsage``; ``apiKeySource`` is ``none`` (the
subscription login works without the session's own environment); both commands ran.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from orchestrator import sandbox, supervisor  # noqa: E402
from orchestrator.usage_sources import json_objects, results  # noqa: E402

PROMPT = ("Run these two shell commands with the Bash tool, one call each, exactly as written, then reply DONE:\n"
          "python3 -c \"import tempfile; print('TMP_OK', tempfile.mkdtemp())\"\n"
          "echo SHELL_OK $SHELL\n")


def call_row(result: dict, session_id: str, model: str, what: str) -> dict:
    """One call_costs row for a real ``claude -p`` session (research/experiments/call_costs.py counts
    ``rows[]``): cost from the result's ``total_cost_usd`` (a list-price estimate), input counted with
    the cache as the EXP drivers did (input + cache writes + cache reads), output from ``modelUsage``."""
    mu = (result or {}).get("modelUsage") or {}
    inp = sum(int(u.get(k) or 0) for u in mu.values() for k in ("inputTokens", "cacheCreationInputTokens",
                                                                 "cacheReadInputTokens"))
    out = sum(int(u.get("outputTokens") or 0) for u in mu.values())
    cost = result.get("total_cost_usd") if result else None
    return {"what": what, "session_id": session_id, "model": model,
            "cost_usd": float(cost) if isinstance(cost, (int, float)) else 0.0,
            "input_tokens": inp, "output_tokens": out,
            "error": None if result and not result.get("is_error") else "no result or an error result"}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("--json", type=Path, required=True)
    a = ap.parse_args(argv)
    env = dict(supervisor.job(ROOT / "orchestrator/config.cycle05.json")["EnvironmentVariables"])
    env["TBS_RUNNER_CHILD"] = "1"
    out = {"schema": "tbs.exp-0051-launch-env/1", "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "env_keys": sorted(env)}
    with tempfile.TemporaryDirectory(prefix="tbs-c05-env-") as t:
        clone = Path(t) / "clone"
        subprocess.run(["git", "clone", "-q", "--no-hardlinks", str(ROOT), str(clone)], check=True)
        settings = sandbox.write_settings(clone, Path(t) / "owned/agent_settings.json")
        sid = str(uuid.uuid4())
        cmd = ["claude", "-p", "--output-format", "stream-json", "--verbose", "--model", "claude-haiku-5-5",
               "--permission-mode", "acceptEdits", "--permission-prompts", "none", "--settings", str(settings),
               "--session-id", sid, "--max-budget-usd", "1", "--max-turns", "8",
               "--allowedTools", "Bash", "--disallowedTools", *sandbox.DENIED_TOOLS]
        cp = subprocess.run(cmd, cwd=clone, input=PROMPT, capture_output=True, text=True, env=env, timeout=600)
        objs = json_objects(cp.stdout)
        res = results(cp.stdout)
        init = next((o for o in objs if o.get("type") == "system" and o.get("subtype") == "init"), {})
        outs = []
        for o in objs:
            msg = o.get("message") if isinstance(o.get("message"), dict) else {}
            for b in msg.get("content") or []:
                if isinstance(b, dict) and b.get("type") == "tool_result":
                    c = b.get("content")
                    outs.append("\n".join(x.get("text", "") for x in c if isinstance(x, dict)) if isinstance(c, list) else str(c))
        joined = "\n".join(outs)
        out["rows"] = [call_row(res[-1] if res else {}, sid, "claude-haiku-5-5", "launch environment check")]
        out.update({"exit_code": cp.returncode, "api_key_source": init.get("apiKeySource"),
                    "result_objects": len(res), "has_model_usage": bool(res and res[-1].get("modelUsage")),
                    "cost_usd_estimate": res[-1].get("total_cost_usd") if res else None,
                    "tmp_ok": any(l.startswith("TMP_OK") for l in joined.splitlines()),
                    "shell_ok": any(l.startswith("SHELL_OK /") for l in joined.splitlines()),
                    "stderr_tail": cp.stderr[-500:]})
    out["all_pass"] = (out["exit_code"] == 0 and out["api_key_source"] == "none" and out["has_model_usage"]
                       and out["tmp_ok"] and out["shell_ok"])
    a.json.parent.mkdir(parents=True, exist_ok=True)
    a.json.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
    print(json.dumps({k: out[k] for k in ("exit_code", "api_key_source", "has_model_usage", "tmp_ok", "shell_ok",
                                          "cost_usd_estimate", "all_pass")}))
    return 0 if out["all_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
