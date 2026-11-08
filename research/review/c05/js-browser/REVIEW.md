# Independent review: JavaScript and browser evidence (topic `js-browser`, Cycle 05)

Reviewer: independent Reviewer context started by runner session 3, 2026-11-06, 06:51:14Z to
07:08Z (UTC, from `date -u`). Briefs: `research/review/c05/BRIEF_COMMON.md`,
`research/review/c05/js-browser/BRIEF.md`. I did not write anything under review and edited none of it.

## 1. Verdict

**UNKNOWN.** The JavaScript evidence (G06) reproduces in full: 415/415 under Node and jsc, a
failing negative control, and a deterministic package with the reported hash. But the Chrome smoke
test (G07) could not be re-run in this sandbox (Chrome aborts at startup, exit 21), so it rests on
the committed log alone. Several claims cannot be checked offline. No finding is high. There are
two medium findings: the 415-case fixture misses 5 of 8 real mutants (F1), and the crash-reporter
flags do not keep Chrome away from the owner's crash database (F7).

## 2. Provenance

- `git rev-parse bf3ad7f` printed `bf3ad7f43d256820e6b134964c9786dc3f9c591d`; `git cat-file -t bf3ad7f`
  printed `commit`.
- Clean copy: `git archive bf3ad7f | tar -x -C "$TMPDIR/c05rev-js-browser/tree"` (exit 0),
  `TMPDIR=/tmp/claude-501`. Every run below used that copy or copies made from it. Mutants went in
  `$TMPDIR/c05rev-js-browser/{mut,mut_full_M1,ext,pkgneg,pkgcheck}`. In the real repository I only
  read files (and ran read-only `git log`, `git cat-file` and `git merge-base`), apart from writing
  this folder.
- No clone was made. History questions were answered with read-only git commands, plus
  `git archive 85dbf86` and `git archive 16afd47` into `$TMPDIR` to count tests.
- The JavaScript sha256 values in the copy equal the report's table
  (`reports/JS_BROWSER_VALIDATION.md:87-91`): `det_v2p_parity.js 2829a0f2…`, `det_v2p_cases.js 90698ff0…`,
  `det_v2p.js ad753278…`, `popup.js 468dcc07…`, `generated/tbs_data.js 0af76edf…`.
  Printed by `shasum -a 256 tests/js/*.js extension/*.js extension/generated/*.js` at 06:51:52Z.

## 3. Checks

| id | What | Command or file | Observed | Outcome |
|---|---|---|---|---|
| J1 | Node parity, against the report's 415/415 | `$NODE tests/js/det_v2p_parity.js` in the copy. `$NODE` is the path in `research/experiments/C05/js/parity_runs.txt:2`; it is not on `PATH` (`command -v node` exit 1) | `v24.22.2`, V8 `13.6.233.17-node.63`, binary sha256 `bdcd4500…f7fa` (as `parity_runs.txt:20`). `det_v2p parity: 415/415 equal`, exit 0. `TBS_JS_ENGINE=$NODE python3 -m unittest tests.test_det_v2p -v`: `Ran 15 tests`, `OK`, exit 0 | **PASS** |
| J2 | jsc parity | `$JSC -m tests/js/det_v2p_parity.js`, with `$JSC=/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc` | sha256 `dfd7a12e…6cea` and CFBundleVersion `20621.3.11.11.3`, both as the report. `det_v2p parity: 415/415 equal`, exit 0. `TBS_JS_ENGINE=$JSC python3 -m unittest tests.test_det_v2p`: `Ran 15 tests`, `OK`. With no engine: `OK (skipped=1)` | **PASS** |
| J3 | The parity test is meaningful; negative control | Files: `tests/js/det_v2p_parity.js:14-23`, `research/experiments/exp_0026_det_v2p_parity.py:195-217`, `tests/test_det_v2p.py:146-158`. Scripts: `mutants_js.py`/`.out`, `extended_parity.py`/`.out`, and a full-tree mutant M1 | The test compares `JSON.stringify({sentences, ambiguities})` case by case with stored Python `det_v2p` output, and `test_js_cases_fixture_is_current` pins that output to a fresh Python render. Mutants M1, M2 and M9 fail (377, 368 and 411 of 415). On M1 the Python wrapper fails too: `AssertionError: '377' != '415'`, exit 1. But M3 to M7 pass 415/415 (F1), and the script exits 0 even at 377/415 (F2) | **PASS** (findings F1, F2) |
| J4 | Packaging | `package_check.py`/`.out`; `python3 -m unittest tests.test_extension tests.test_extension_package -v`; `static_checks.py` re-run; `extension/manifest.json:1-24`; API grep of `extension/popup.js` | Two builds byte-identical, also after every source mtime moved 1 h; sha256 `e9be8ad5…adf7` as the report. 6 stored entries, 1980-01-01, mode 0644, each equal to its source. `INSTALL.md` and `test_page.html` are not packed. A copy with stray `__pycache__/`, `.DS_Store` and `notes.txt` gives the same zip (same hash). A missing reference is an error (`ValueError … missing.css`, exit 1). Manifest: MV3, permissions `activeTab, scripting` only, no host permissions. The shipped code calls only `chrome.tabs.query` and `chrome.scripting.executeScript` (`popup.js:74-75,130-131,145-146`), so neither permission can be dropped. 17 tests OK (8 packager tests). The static-check re-run matches `static_checks.txt` except its header and footer lines; `0 failure(s)` | **PASS** (wording finding F3) |
| J5a | Was it a real browser doing taskbook §6's 7 steps (`docs/directives/v3.1-cycle05.md:528-536`)? | `chrome_smoke.py:369-393,544-652,804-862`; `chrome_smoke_headless.jsonl`, checked by `verify_smoke_log.py`/`.out`; `chrome_smoke_headless_stdout.txt:3-34` | Real branded Chrome `156.0.8078.81` (installed; Info.plist agrees; main executable sha256 `2a2d660d…352c` as the report) in `--headless=new`, driven over `--remote-debugging-pipe`. It loads the unzipped package. The log has 7 step rows, all PASS, and its first and last rows are 05:13:55Z and 05:14:11Z. The PASS criteria are real comparisons: popup questions equal Python's, the textarea text equals the expected text exactly, and event and network lists must be empty. Approximations are listed below the table | **PASS** (record), with findings F4, F5, F6 |
| J5b | Independent re-run (optional, at most 3 min, no network) | `smoke_rerun.py`/`.out`; Chrome's stderr in `$TMPDIR/c05rev-js-browser/smoke/smoke-20261106T070228Z/chrome_stderr.txt` | Ran 07:02:27Z to 07:02:29Z. Chrome exited **21** before replying to `Browser.getVersion` ("browser pipe closed"). Chrome's stderr: `process_singleton_posix.cc … Failed to create socket directory`, then `Failed to create a ProcessSingleton … Aborting now`. Earlier lines: `bootstrap_check_in org.chromium.crashpad.child_port_handshake…: Permission denied (1100)` and `open /Users/user/Library/Application Support/Google/Chrome/Crashpad/settings.dat: Operation not permitted`. No leftover processes; the crash database was unchanged | **UNKNOWN**: this review's Bash sandbox stops Chrome from starting. It denies the ProcessSingleton socket directory, crashpad's Mach check-in and writes to the owner's Chrome folder. Running it would need writes outside the folders this review may write, so I did not route around it |
| J6 | Report claims | Claims table below (35 rows) | 25 rows reproduced or consistent with the committed record; 4 imprecise (F3 to F6); 6 with a part that is UNKNOWN (lines 3, 46-47, 232-242, 239-241, 252-253, 267-268); none false in substance. The crash-dump incident description reproduces in every detail I could check | **UNKNOWN** (6 rows cannot be fully checked here; nothing found false) |

**J5a: which of the 7 steps are approximations** (evidence: `chrome_smoke.py` lines cited, and the run-5 log):
1. Load. `Extensions.loadUnpacked` over the pipe (`:555`), with Developer mode turned on through
   `chrome.developerPrivate` (`:553`). This is not the Load unpacked dialog. Chrome's own
   validation is real: `getExtensionInfo` returned no manifest errors.
2. Fixture. An instrumented copy of `test_page.html` on 127.0.0.1. It is not a chat site.
3. Typing. A protocol mouse click, then `Input.insertText` (`:588`). It is not an OS keyboard;
   the fixture saw `isTrusted` true (21 true values in the log, 1 false: the extension's own `input`).
4. Invoke. **`Extensions.triggerAction`**, a testing protocol method (`:514`), sent 5 times in
   run 5. No physical toolbar click and no real ⇧⌘Y. The PASS criterion here is weak (status
   non-empty and the page changed, `:617`), but steps 5 and 6 are strict.
5. Preview. A DOM comparison with Python's questions (`:605`). No screenshot (0
   `captureScreenshot` calls in the log), so the look on screen is untested.
6. Control of sending. Real protocol mouse clicks on Send. Only the fixture's own recorders and
   CDP Network were checked.
7. Disable. A scripted `click()` on `#enableToggle` in `chrome://extensions` (`:807-817`), not a
   hand click, then `Extensions.uninstall`. `triggerAction` was not sent after the toggle in run 5
   (`verify_smoke_log.out`: `[]`).

The report itself lists these limits (`reports/JS_BROWSER_VALIDATION.md:16-23,196-204,303-312`).

**J6 claims table** (`reports/JS_BROWSER_VALIDATION.md`, line numbers at bf3ad7f):

| Line | Claim | Result | Evidence |
|---|---|---|---|
| 3 | Run 04:51Z to 05:22Z, branch `c05/js-browser`, based on `85dbf86` | consistent; start UNKNOWN | `85dbf86` is a commit and an ancestor of bf3ad7f (`merge-base --is-ancestor` exit 0). The validation commit `16afd47` is dated 2026-11-05T23:22:16-06:00 (05:22:16Z). The earliest log line is 04:54:40Z (`parity_runs.txt:5`); nothing shows 04:51Z |
| 3-4 | macOS 15.8.1 (24H32), x86_64 | reproduced | `sw_vers`, `uname -m` |
| 6-9 | 1,393 tests, OK (skipped=1), baseline 1,385 + 8 | counts reproduced; the run itself not re-run | Loader count: `85dbf86 countTestCases 1385`, `16afd47 countTestCases 1393`. `full_suite.txt` has the run. I did not re-run the 4-minute suite (the brief limits me to the named modules) |
| 12, 61-81 | Parity 415/415 under Node and jsc; opt-in tests 15 OK per engine; skip without engine | reproduced | J1, J2 |
| 46-48 | Node v24.22.2, V8 13.6.233.17-node.63, sha256 `bdcd4500…f7fa`, scratch folder, not system-wide | reproduced | J1; `command -v node` exit 1 |
| 46-47 | "official darwin-x64 build, checked against nodejs.org's SHASUMS256" | UNKNOWN | Needs the network. The linked record itself says the GPG signature was not checked (`js_node_parity_dde1634.md:13-15`) |
| 49-50 | jsc path, CFBundleVersion 20621.3.11.11.3, sha256 `dfd7a12e…6cea` | reproduced | J2 |
| 51-52 | Chrome 156.0.8078.81 branded; protocol 1.3; headless UA; executable sha256 `2a2d660d…352c` | reproduced | Info.plist, `shasum`; protocol and UA from `chrome_smoke_headless_stdout.txt:3` |
| 53 | Python 3.14.10 | reproduced | `python3 --version` |
| 83-91 | JS sha256 table | reproduced | §2 |
| 97-117 | Static checks: 0 failures, syntax including a deliberate failure, manifest keys, description 109 characters, permissions, assets, no remote code, data freshness | reproduced | `static_checks.py` re-run (`$TMPDIR/c05rev-js-browser/static_checks_rerun.txt`, diff only in the committed log's header and footer); manifest name 30, description 109; `python3 -m tbs.extension_export --check` printed `ok` |
| 119-120 | Chrome's validation: no manifest errors, install warnings or runtime errors | consistent (log only) | `verify_smoke_log.out` step-1 evidence |
| 124-135 | Zip name, file list, sha256 `e9be8ad5…` | reproduced | `package_check.out` |
| 137 | "6 files, 76,170 bytes" | imprecise (F3) | Sum of the six files is 76,170; the zip is 76,790 bytes |
| 138-145 | Closure contents; determinism; not committed | reproduced | `package_check.out`; `find . -name "*.zip"` in the copy printed nothing, and `git ls-tree -r --name-only bf3ad7f \| grep -c "\.zip$"` printed `0` |
| 146-150 | Chrome refuses a folder holding `__pycache__` | consistent (log only) | `chrome_smoke_headless_stdout.txt:22` |
| 152-162 | `tests/test_extension_package.py` has 8 tests, as listed | reproduced | `-v` run: 8 `Package` tests OK |
| 166-181 | Driver flags, fresh profile, host-resolver rule, pipe, fixture, process-group kill | reproduced (code and log) | `chrome_smoke.py:369-393,421-426`; `verify_smoke_log.out` launch flags |
| 183-186 | Run 5, 05:13:55Z to 05:14:11Z, exit 0 | consistent (log only) | Log first and last `t`; `chrome_smoke_headless_stdout.txt:104` |
| 188-191 | 74 network requests; "no URL outside 127.0.0.1, `chrome://` and the extension's own `chrome-extension://` files"; no exceptions or console messages; one `Log` entry, the favicon 404 | 74, 0, 0, 1 reproduced; URL set imprecise (F5) | `verify_smoke_log.out`: classes `data:` 9, `chrome:` 25, `http://127.0.0.1` 5, `chrome-extension` 35, over **two** ids. Nothing external |
| 193-194 | Server saw only `/tbs_fixture.html?tab=N` and `/favicon.ico`; Chrome exit 0, no leftovers | reproduced from the log | `verify_smoke_log.out` |
| 198 | Step 1 evidence | consistent; summary omits `hostAccess: "ON_ALL_SITES"` (F4) | `chrome_smoke_headless_stdout.txt:4` |
| 199-203 | Steps 2 to 6 evidence | consistent (log only) | stdout lines 5-9; `verify_smoke_log.out` (one `input:plain:False`; 5 popup file loads) |
| 204 | Step 7: same events "`click, input, click, submit`" | consistent, list abridged (F6) | Recorded: `focus, click, input, blur, focus, click, submit` in all three controls |
| 206-229 | INSTALL items 2, 3, 4, 7, 8, 9, 11, 12; other routes | consistent (log only) | stdout lines 10-20 |
| 232-242 | Run 1 (getfqdn 35 s) and run 4 (05:11Z, 7/7) | UNKNOWN | No committed log for either. Run 5's crash-db listing shows a `settings.dat` mtime of 05:11:22Z, consistent with a launch at about 05:11Z |
| 234-238 | Run 2: step 1 FAIL from the driver's own check; steps 4-6 UNKNOWN because `triggerAction` needs a tab target | reproduced from the record | `chrome_smoke_run2_stdout.txt:5,8-10` (`'Action can only be triggered on a tab target.'`) |
| 239-241 | Run 3: steps 1-6 PASS, then SIGSEGV right after `triggerAction` for the disabled extension | reproduced from the record; "a Chrome DevTools fault" UNKNOWN | `chrome_smoke_run3_crash.txt:5-10,17,19` (`chrome_exit: -11`). The last send before the broken pipe is `Extensions.triggerAction` id 323 at 05:08:13Z |
| 246-253 | Incident: dump `c8b3b275-….dmp`, 845,120 bytes, written 05:08:13Z, `uploaded: 1` at 05:08:14Z | **reproduced** | Read-only `stat` and `xattr -px` on that one file: 845,120 bytes; `org.chromium.crashpad.database.uploaded` = "1", `upload_count` = "1", `last_upload_time` = "1793941694" (05:08:14Z), `creation_time` = "1793941693" (05:08:13Z). A 17-byte `…database.id` is present (value not printed) |
| 252-253 | What the dump holds; no account or cookie in that profile | UNKNOWN | I did not read the dump, on purpose |
| 255-256 | The file was not deleted or changed | consistent | Still present with the same size and mtime |
| 258-259 | Each launch rewrites `settings.dat` | consistent | Run 5 before and after: mtime 05:11:22Z, then 05:13:55Z. My re-run: Chrome tried to open it in a mode the sandbox refused (F7) |
| 261-265 | Mitigations; "Runs 4 and 5 added no report" | reproduced (run 5 log); run 4 consistent | Run 5's before-listing already holds only the run-3 dump. The flags' effect is not verified, as the report says, and is now shown not to keep Chrome away from the database (F7) |
| 267-268 | The owner's Chrome, pid 26067, was never attached to or signalled | UNKNOWN | `ps` is blocked here (`operation not permitted: ps`) |
| 305-309 | Headless only, no screenshot; protocol input; `isTrusted` values | reproduced from the log | 0 `captureScreenshot`; 21 `isTrusted: true`, 1 false |

## 4. Findings

### F1 (medium): the committed 415-case fixture misses 5 of 8 behaviour-changing mutants of `det_v2p.js`

- **What.** `mutants_js.py` applies one-line mutations to `extension/det_v2p.js` in separate
  copies under `$TMPDIR/c05rev-js-browser/mut/`. Under both Node and jsc (`mutants_js.out`):
  - Killed: M1 (sentence splitting, `.!?` to `.!`) 377/415; M2 (opening-pronoun rule removed)
    368/415; M9 (goal-verb rule no longer skipped after another vague hit) 411/415.
  - **Survived, 415/415:** M3 (span-overlap test `<`/`>` to `<=`/`>=`), M4 (limit look-ahead
    window 6 to 5 tokens), M5 (`vagueQuantified` look-back 2 to 1 token), M6 (`%` no longer a
    quantity), M7 (the "better yet" exception removed).
  - M8 (no de-duplication of `elicit().questions`) also survives. That is not a gap that
    matters: the parity test compares only `sentences` and `ambiguities`, and the popup builds its
    own question list from `ambiguities` (`extension/popup.js:41-54`), never reading `questions`.
- **They are real mutants, not equivalent ones.** `extended_parity.py` builds 6,014 cases: exp_0026's
  own generators with seed 7 (3,000 random and 3,000 structured) plus 14 hand-written witnesses.
  It stores Python `det_v2p` output in the fixture's format and runs the unchanged parity script
  (`extended_parity.out`). The unmutated port gives `6014/6014 equal`; M3 gives 6010, M4 5999,
  M5 5998, M6 6010 and M7 6011 (M8 6014). So the port's parity also holds on 6,014 fresh cases,
  but the committed fixture alone would not catch a regression in those rules.
- **Impact.** No report claim is false: the report says 415/415, which reproduces. The gap limits
  how much a future 415/415 proves about a changed port.
- **Proposed fix.** Grow the fixture. Either raise `n_random` in `exp_0026.js_cases` (for example
  to 3,000 random and 3,000 structured). The file would grow from 183,711 bytes (415 cases) to
  about 2.3 MB: my 6,014-case fixture is 2,327,471 bytes. So a seed-and-count generator inside the
  JS test may be better than a committed file. Or add one
  hand-written boundary case per rule exception (limit window, `vagueQuantified` look-back, `%`,
  "better yet", overlapping spans). Re-run these mutants to confirm each is killed.

### F2 (low): the parity script's exit status does not signal failure

- **What.** `tests/js/det_v2p_parity.js` never sets a failing exit status. Every mutant run in
  `mutants_js.out` exits 0, including `det_v2p parity: 377/415 equal`. The report and
  `parity_runs.txt` print `exit=0` after each run (`reports/JS_BROWSER_VALIDATION.md:66,69`), which
  reads like a pass signal but is not one. In fairness, the script's header says the run passes
  only when N equals M (`tests/js/det_v2p_parity.js:5-6`). The Python wrapper asserts N == M
  (`tests/test_det_v2p.py:156-158`) and fails correctly (full-tree mutant M1: exit 1).
- **Reproduction.** `mutants_js.py` (the `exit=` column of `mutants_js.out`).
- **Proposed fix.** End the script with
  `if (bad) { if (typeof process !== "undefined") process.exitCode = 1; else throw new Error("parity failed"); }`.
  jsc has no `process`, and an uncaught error gives a non-zero exit. Also say in the report that
  the printed N/M line, not the exit code, is the pass criterion.

### F3 (low): "6 files, 76,170 bytes" is the content size, not the zip's size

- **What.** `reports/JS_BROWSER_VALIDATION.md:137`. The six entries sum to 76,170 bytes; the zip
  file is 76,790 bytes (`package_check.out`). A reader comparing file sizes would see a mismatch.
- **Proposed fix.** Write "6 files totalling 76,170 bytes; zip 76,790 bytes".

### F4 (low): the step-1 permission summary leaves out `hostAccess: "ON_ALL_SITES"`

- **What.** Chrome's `developerPrivate.getExtensionInfo` returned `runtimeHostPermissions`
  `{"hasAllHosts": false, "hostAccess": "ON_ALL_SITES", "hosts": []}` (`chrome_smoke_headless_stdout.txt:4`).
  The report (line 198) quotes only `hosts` [] and `hasAllHosts` false, and the driver's PASS test
  ignores `hostAccess` (`chrome_smoke.py:560-563`). With no host permissions requested this is
  probably only the default of the site-access setting, but that was not checked (no network or
  Chrome sources here). The manual check at report line 278 expects "no site access beyond 'on click'".
- **Reproduction.** `verify_smoke_log.py` (line `step1 permissions` in `.out`).
- **Proposed fix.** Quote the full object in the report, say what `hostAccess` means for an
  extension with no host permissions, and have the manual step record what the Details page shows.

### F5 (low): the URL-set statement for run 5 is imprecise

- **What.** Report line 189 says no URL was "outside 127.0.0.1, `chrome://` and the extension's own
  `chrome-extension://` files". The log's 74 `Network.requestWillBeSent` events also hold 9
  `data:image/png` URLs and one request from a second extension id, `fignfifoniblkonapihmkfakmlgkbkcf`
  (`tts_extension.js`, from that extension's `service_worker.js`, apparently a Chrome component
  extension). The `data:` URLs are on Chrome's own pages: the omnibox, `chrome://extensions` and
  the step-7 error pages. None is an external request, so the substance (nothing left the machine
  in the log) holds.
- **Reproduction.** `verify_smoke_log.py` (lines `request URL classes` and `requests outside …`).
- **Proposed fix.** List the `data:` URLs and the Chrome component extension in the sentence, or say
  "no http(s)/ws(s) URL other than 127.0.0.1".

### F6 (low): the step-7 control event list is abridged

- **What.** Report line 204 gives the no-extension control's events as `click, input, click,
  submit`. The log records `focus, click, input, blur, focus, click, submit` in all three controls
  (before install, disabled, uninstalled). The claim that they are identical holds.
- **Reproduction.** `verify_smoke_log.py` (the `control` lines).
- **Proposed fix.** Quote the full list.

### F7 (medium): the crash-reporter flags do not keep Chrome away from the owner's crash database, so a re-run keeps the upload risk

- **What.** The driver launches Chrome with `--disable-breakpad --disable-crash-reporter`
  (`chrome_smoke.py:379`). The report says their effect on macOS "is not verified"
  (`reports/JS_BROWSER_VALIDATION.md:263-264`), yet it gives a re-run command (lines 299-301) whose
  only safeguard is "read section 6's incident note first". In my re-run with exactly those flags,
  Chrome 156 still started crashpad (`bootstrap_check_in org.chromium.crashpad.child_port_handshake…`).
  It also tried to open `/Users/user/Library/Application Support/Google/Chrome/Crashpad/settings.dat`,
  and this sandbox refused the open (`Operation not permitted`). In this sandbox a read-only
  `open(…, 'rb')` of that file is allowed, while `os.open(…, O_RDWR)` gives the same
  `Operation not permitted`, so Chrome's open was a write-mode open. The database still has uploads on: the run-3 dump is marked
  uploaded. So a crash during a future re-run outside such a sandbox would probably upload again.
  That is the same incident, and the driver only notices it afterwards.
- **Reproduction.** `smoke_rerun.py` (the run aborts at startup in this sandbox; the crashpad lines
  are in its `chrome_stderr.txt`, path in `smoke_rerun.out`'s folder).
- **Proposed fix** (owner decision, nothing applied):
  - The driver should fail closed: read the upload flag from `Crashpad/settings.dat` (40-byte
    layout, as the report already does) and refuse to launch while uploads are enabled.
  - Or launch Chrome under a `sandbox-exec` profile that denies network and writes to
    `~/Library/Application Support/Google/Chrome` but allows its scratch and temp folders. The
    ProcessSingleton socket directory must stay writable; its absence is what stopped Chrome here.
  - Say in report §7 that the flags are known not to stop crashpad.

## 5. Commands run (exit codes)

Scripts are in this folder; each `.py` has its printed output in the `.out` of the same name.

| Command (cwd) | Exit |
|---|---|
| `git rev-parse bf3ad7f; git cat-file -t bf3ad7f` (real repo, read-only) | 0 |
| `git archive bf3ad7f \| tar -x -C $TMPDIR/c05rev-js-browser/tree` (real repo) | 0 |
| `command -v node` | 1 (not on PATH) |
| `$NODE --version`; `$NODE -p process.versions.v8`; `shasum -a 256 $NODE $JSC` (tree) | 0 |
| `$NODE tests/js/det_v2p_parity.js` (tree) | 0, `415/415 equal` |
| `$JSC -m tests/js/det_v2p_parity.js` (tree) | 0, `415/415 equal` |
| `TBS_JS_ENGINE=$NODE python3 -m unittest tests.test_det_v2p -v` (tree) | 0, 15 tests OK |
| `TBS_JS_ENGINE=$JSC python3 -m unittest tests.test_det_v2p` (tree) | 0, 15 tests OK |
| `python3 -m unittest tests.test_det_v2p` (tree, no engine) | 0, OK (skipped=1) |
| `python3 research/review/c05/js-browser/mutants_js.py > mutants_js.out` | 0 |
| `python3 research/review/c05/js-browser/extended_parity.py > extended_parity.out` | 0 |
| `TBS_JS_ENGINE=$NODE python3 -m unittest tests.test_det_v2p.JavaScriptMirror.test_javascript_gives_the_python_output` (full-tree mutant M1, `$TMPDIR/c05rev-js-browser/mut_full_M1`) | 1, `AssertionError: '377' != '415'` (expected: negative control) |
| `diff <(cat …) …` (process substitution) | blocked by the sandbox (`/dev/fd/12: Operation not permitted`); redone as a plain two-file `diff` (exit 1, one changed line 97) |
| `python3 -m tbs.extension_package $W/a` and `$W/b`, `cmp` (tree) | 0, 0, cmp 0 |
| `python3 -m tbs.extension_package … --ext <copy with stray files>`; `--ext <copy with missing.css>` | 0 (same hash); 1 (`ValueError`) |
| `python3 -m unittest tests.test_extension tests.test_extension_package -v` (tree) | 0, 17 tests OK |
| `python3 -m tbs.extension_export --check` (tree) | 0, `ok` |
| `python3 research/experiments/C05/js/static_checks.py --node $NODE` (tree) | 0, `0 failure(s)` |
| `python3 research/review/c05/js-browser/package_check.py > package_check.out` | 0 |
| `python3 research/review/c05/js-browser/verify_smoke_log.py > verify_smoke_log.out` | 1 on the first version (KeyError: request URLs sit at the top level of the log rows); 0 after the fix |
| `git log`, `git merge-base --is-ancestor 85dbf86 bf3ad7f` (real repo, read-only) | 0 |
| `git archive 85dbf86` and `16afd47` into `$TMPDIR`; `unittest` loader `countTestCases()` (no run) | 0; 1385 and 1393 |
| `stat`, `xattr` and `xattr -px` on the one run-3 `.dmp` in the owner's Crashpad folder (read-only; the dump contents were not read) | 0 |
| first try at reading xattrs with Python `os.listxattr` | 1 (`AttributeError`: not on macOS) |
| `python3 research/review/c05/js-browser/smoke_rerun.py > smoke_rerun.out` (170 s cap) | 0 (wrapper); driver exit 1; Chrome exit 21 |
| `sw_vers; uname -m`; `defaults read` of the jsc and Chrome Info.plist files; `shasum` of the Chrome executable | 0 |
| `ps -o … -p 26067` | blocked by the sandbox (`operation not permitted: ps`) |
| `find . -name "*.zip"` (tree); `git ls-tree -r --name-only bf3ad7f \| grep -c "\.zip$"` (real repo, read-only) | 0, no output; prints `0` |
| `stat -f "%z"` of the 415-case and the 6,014-case fixtures | 0; 183711 and 2327471 |
| Python: read-only `open(settings.dat, 'rb').read(0)`, then `os.open(settings.dat, O_RDWR)` on the owner's `Crashpad/settings.dat` (no bytes read or written) | allowed; `Operation not permitted` |
