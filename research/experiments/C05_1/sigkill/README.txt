code under test (git rev-parse HEAD, then git status --porcelain, in a --no-hardlinks clone):
7f431a2ca16a3592e3f88002544116c9503fcd7f
date -u before and after:
Sun Nov  8 07:40:17 UTC 2026
Sun Nov  8 07:44:17 UTC 2026
command: env -u TBS_RUNNER_CHILD python3 -B -m research.experiments.exp_0051_sigkill --json <scratch>/sigkill_c05_1.json
