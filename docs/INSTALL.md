# Installing and checking Think Before Speak (TBS)

This guide covers the TBS prototype as it stands in Cycle 4 of the research run (ADR-0006 §6):
the `python3 -m tbs` tool, the tests and gates, the reproduction harness, the Chrome extension
prototype, and a recovery drill for the runner.

**How it is checked.**
- Session 55 ran every command in sections 3 and 4 on 2026-11-04, and the outputs shown are the
  ones it got.
- Section 3's walkthrough ran twice, each time in a new empty folder, and printed the same bytes
  both times.
- Sections 5 and 6 have **not** been run by any session. No session can run a browser or start
  the runner.
- **The installation check** (ADR-0006 §6) reruns section 3 on a clean export, outside the
  working tree:

  ```bash
  python3 -m research.install_check                    # git archive of HEAD
  python3 -m research.install_check --ref <commit>     # another commit
  python3 -m research.install_check --worktree --suite # files the next commit would hold, plus the suite
  ```

  - It runs every `$ python3 -m tbs` line of this guide's `console` blocks, in order, in the
    export's root, and compares each output with the lines under it.
  - With `--suite`, it also runs the unit tests in the export. It names any that fail there, and
    every skipped test with its reason. In an export,
    `tests.test_pool.RepositoryPoolTest.test_committed_pool_holds` is skipped, because it needs git
    history; the suite there ends with `OK (skipped=2)`.
  - It prints what it does not check: the `no_secrets` and `file_size` gates (they read git's file
    list, and an export has no `.git`), section 5 and section 6.
  - `tests/test_install_check.py` runs this guide's commands against the current `tbs/` package,
    so a change to the tool's output that this guide does not follow fails the suite.

## 1. Requirements

- **Python 3.11 or later,** from python.org, Homebrew or your system's package manager. Check
  with `python3 --version`.
- **Nothing else for the product, the tests and the gates.** They use the Python standard
  library only, so there is nothing to `pip install` and no virtual environment is needed.
- **git,** to clone the repository. The gates read git's file list (section 4).
- **Optional:**
  - Chrome, or another Chromium browser, for the extension prototype (section 5);
  - the `claude` CLI, only for the research experiments that call models, and for
    `python3 -m tbs elicit --model`. No test or gate calls a model.

## 2. Get the code

```bash
git clone https://github.com/chengp-Universal-Computing/Think_Before_Speak.git
cd Think_Before_Speak
git checkout dev/tbs-autonomous-research
```

The research run works on `dev/tbs-autonomous-research`. Merging into `main` and tagging a release
are the owner's decisions (ADR-0006 §2). Run every command below from the repository's root
folder.

## 3. Try the tool: `python3 -m tbs`

`python3 -m tbs --help` lists the commands: `elicit`, `add`, `answer`, `list`, `compose`,
`render`, `verify`, `compile`, `resolve` and `pack`. The workspace is `.tbs/workspace.json` in the
current folder (git ignores `.tbs/`), or the file given with `--ws PATH` before the command.

**Find what a request leaves open.** `elicit` exits with status 2 when it finds something:

```console
$ python3 -m tbs elicit "It should be fast and handle a few users. Keep costs under budget."
4 ambiguities
  1. What exactly is meant by "a few" in: "It should be fast and handle a few users."?
  2. "fast" is not checkable. What measurable threshold or criterion defines it?
  3. "It" refers to something not stated. What does it refer to?
  4. This constraint has no number. What is the limit in: "Keep costs under budget."?
  concept: it-should-be-fast-and-handle (goal)
```

**Record concepts and compose a packet** (`tbs.packet/0.1`):

```console
$ python3 -m tbs add "Latency budget" --kind constraint --definition "p95 render < 200 ms on 4G"
latency-budget v1 sha256:7b2d44e88f2fb7e3
$ python3 -m tbs add "Login page" --kind entity --definition "The /login route" --depends-on latency-budget
login-page v1 sha256:6141d4dfd65f74fc
$ python3 -m tbs compose "Speed up login" login-page
# TBS Packet: Speed up login

- status: **ready**
- hash: `sha256:1058a9972ebdc80f`

## Concepts
### Login page `login-page` · entity
The /login route
- depends_on -> `latency-budget`

### Latency budget `latency-budget` · constraint (context)
p95 render < 200 ms on 4G
$ python3 -m tbs compose "Speed up login" login-page --json > packet.json
$ python3 -m tbs verify packet.json
ok sha256:1058a9972ebdc80f status=ready
```

`compose` and `render` exit with status 2 when the packet's status is `needs_clarification`.

**Compile a message** (`tbs.packet/0.2`, `docs/protocol/tbs-0.2.md`). Linker v1 finds the
concepts the message describes, and the closure adds what they depend on:

```console
$ python3 -m tbs list
latency-budget v1 [constraint] Latency budget
login-page v1 [entity] Login page
$ python3 -m tbs compile "Please make the login page faster, within the latency budget." --json > packet02.json
$ python3 -m tbs verify packet02.json
ok sha256:388d1f347f9bf39dffcdebf16e040a44735b6d926b5b9e2bdf5530b80fde8ea3 status=ready
$ python3 -m tbs render packet02.json
# TBS Packet: Please make the login page faster, within the latency budget.

- status: **ready**
- hash: `sha256:388d1f347f9bf39dffcdebf16e040a44735b6d926b5b9e2bdf5530b80fde8ea3`

## Concepts
### Login page `login-page` · entity
The /login route
- depends_on -> `latency-budget`

### Latency budget `latency-budget` · constraint
p95 render < 200 ms on 4G
```

**Known limit:** `render --compact` changes only 0.1 packets. For a 0.2 packet it prints the
markdown rendering above, because the 0.2 path in `tbs/cli.py` does not read the flag. The values
renderings of EXP-0039 to EXP-0042 are research candidates in `tbs/candidates/`, not CLI options.

## 4. Run the tests, the gates and the reproduction harness

```bash
python3 -m unittest discover -s tests -t .      # about 4 minutes
python3 -m gates check                          # runs the suite again, then the benchmark
python3 -m research.reproduce                   # about 75 seconds
```

What to expect:
- **The suite** ends with `OK (skipped=1)`. The skipped test is the JavaScript parity test, which
  runs only when `TBS_JS_ENGINE` names a JavaScript engine (section 5). Session 55's count is in
  `reports/CYCLE_04.md`.
- **`python3 -m gates check`** prints a JSON report whose `passed` is `true`, with five results:
  - `evaluator_integrity`: the protected files match `gates/TRUSTED_MANIFEST.json`;
  - `no_secrets` and `file_size`: both read git's list of changed files;
  - `unit_tests`: the whole suite;
  - `benchmark_non_regression`: the elicitation benchmark's F1 against the champion, 0.9388.
- **`python3 -m research.reproduce`** reruns every committed result that has a case. On
  2026-11-04 it printed `41 cases: 33 match, 6 needs local transcripts, 2 not reproducible`.
  - The 6 cases need the Claude transcripts of the machine that ran the research, and are not in
    the repository.
  - The 2 cases are results whose inputs were overwritten.
  - `--require-committed` also fails if a case reads a file git does not track.
  - Do not edit files while it runs: a case during which a tracked file changes reports
    `differs`.

## 5. The Chrome extension prototype (unpacked; not run by any session)

The extension is in `extension/`. Its own guide, `extension/INSTALL.md`, has the steps and an
owner checklist:
1. Open `chrome://extensions` and turn on **Developer mode**.
2. Click **Load unpacked** and choose the `extension/` folder.
3. Optionally, pin it. The shortcut is Ctrl+Shift+Y, or Command+Shift+Y on a Mac.

**Browser compatibility is unverified.** No session has loaded the extension or run its
JavaScript. `tests/test_extension.py` and `tests/test_det_v2p.py` check only its structure:
- the manifest and its permissions, `activeTab` and `scripting`;
- that the bundle uses no network APIs;
- the files the manifest refers to;
- that the exported data matches Python.

To run the JavaScript parity test, use Node 22.12 or later, or macOS JavaScriptCore:

```bash
node tests/js/det_v2p_parity.js        # last line: det_v2p parity: 415/415 equal
TBS_JS_ENGINE=$(which node) python3 -m unittest tests.test_det_v2p
```

## 6. A recovery drill for the runner (for the owner; not run by any session)

The research runner (`orchestrator/`, see `orchestrator/README.md`) commits, pushes and tags. Its
in-process recovery drill (EXP-0038, `python3 -m research.experiments.exp_0038_recovery_drill`)
simulates kills inside one Python process. A real `SIGKILL` of `python3 -m orchestrator run` has
not been tried. A runner refuses to start inside a runner session (`TBS_RUNNER_CHILD=1`), so this
drill has to be run by a person, in a terminal, **on a temporary clone that pushes to a temporary
bare remote**, never the real one. These steps are a plan and have not been run.

1. **A throwaway clone and remote:**

   ```bash
   git clone --branch dev/tbs-autonomous-research <this repository> /tmp/tbs-drill
   git init --bare /tmp/tbs-drill-remote.git
   cd /tmp/tbs-drill
   git remote set-url origin /tmp/tbs-drill-remote.git
   git push origin dev/tbs-autonomous-research
   ```

2. **A stub agent,** `/tmp/tbs-stub-agent.py`. The runner writes the session prompt to the
   agent's stdin, and reads one JSON object from its stdout (`orchestrator/agent.py`):

   ```python
   import json, sys, time
   from pathlib import Path
   sys.stdin.read()
   Path("drill_note.txt").open("a").write(f"stub session at {time.time()}\n")
   print(json.dumps({"type": "result", "result": "stub", "is_error": False, "total_cost_usd": 0,
                     "usage": {"input_tokens": 1000, "output_tokens": 100}}))
   ```

3. **A short run.** In the clone, set `orchestrator/config.json` to two half-hour cycles and
   the stub:

   ```json
   {"branch": "dev/tbs-autonomous-research", "remote": "origin", "cycles": 2, "cycle_hours": 0.5,
    "session_timeout_minutes": 5, "handoff_mode": "alternate", "allow_api_key": false,
    "agent_command": ["python3", "/tmp/tbs-stub-agent.py"]}
   ```

   Then run `python3 -m orchestrator init` and `python3 -m orchestrator run`. Each session runs
   the real gates, which take about 4 minutes.

4. **The kill.** From a second terminal, send `kill -9` to the runner's process at one of the
   points EXP-0038 names:
   - while a session runs;
   - while the gates run;
   - between the commit and the push;
   - between a cycle tag and its push.

5. **The resume.** Run `python3 -m orchestrator run` again, and then `python3 -m orchestrator
   status`. Check what EXP-0038 checks:
   - every session in `orchestrator/state/run_state.json` has one ledger row;
   - the remote branch equals HEAD;
   - no file is left uncommitted;
   - each cycle tag exists locally and on the temporary remote.

   EXP-0038's "Findings" section lists the runner defects to look for: R1, R2, R4, R5, E6, E7, E9
   and what remains of R3.
