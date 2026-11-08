# JavaScript and browser validation of the extension prototype (Cycle 05)

**Run:** 2026-11-06, 04:51Z to 05:22Z (UTC), branch `c05/js-browser`, based on `85dbf86`. Machine:
macOS 15.8.1 (24H32), x86_64. Raw logs: `research/experiments/C05/js/`.

**Full test suite:** `python3 -m unittest discover -s tests -t .` gave `Ran 1393 tests in
235.063s`, `OK (skipped=1)`, exit 0, from 05:17:43Z to 05:21:38Z. That is the baseline 1,385
plus the 8 new packager tests; the skip is the opt-in JavaScript test. The suite ran before
this line and `full_suite.txt` were added.

**In one paragraph.** For the first time, the extension's JavaScript ran:
- the parity test passed under Node.js and under macOS JavaScriptCore (415/415 each);
- the packaged extension ran in a real Google Chrome 156 (headless), driven over the DevTools
  protocol against a local copy of `extension/test_page.html`. All 7 smoke-test steps passed.

That run is real browser evidence for Chrome 156 on macOS only. It does not cover:
- a physical toolbar click or key press: the action was invoked with the protocol's
  `Extensions.triggerAction`;
- the Load unpacked file dialog;
- the popup's look on screen;
- chat sites, other Chrome versions, other browsers.

These stay UNKNOWN, with manual steps in section 7.

One safety incident: a test browser crashed once, and Chrome's crash reporter uploaded a crash
report from the machine's default Chrome folder (section 6).

## 1. What was executed and what was only inspected

| What | How | Kind |
|---|---|---|
| `tests/js/det_v2p_parity.js` | Node v24.22.2 and `jsc -m` | executed |
| `tests.test_det_v2p` with `TBS_JS_ENGINE` | once per engine | executed |
| Syntax of every JS file in `extension/` and `tests/js/` | `node --check` on `.mjs` copies | executed (parse only) |
| Manifest keys and permissions, referenced files, forbidden APIs | `static_checks.py`, a Python reading of the files | inspection |
| `generated/tbs_data.js` is current | fresh export compared by sha256 | executed (Python) |
| Package build, determinism, contents | `tbs/extension_package.py` and its tests | executed |
| Extension load, popup, page read and write, disable, uninstall | Chrome 156 `--headless=new` over `--remote-debugging-pipe` | executed in Chrome |
| Physical toolbar click, real shortcut, popup appearance, Load unpacked dialog | none | UNKNOWN (section 7) |
| Chat sites, cross-origin frames (INSTALL items 5, 6, 10) | not attempted: no external sites allowed | UNKNOWN |

No claim of browser compatibility is made from the static checks or the Node runs.

## 2. Runtimes

- **Node.js v24.22.2**, V8 13.6.233.17-node.63. This is the official darwin-x64 build, checked
  against nodejs.org's SHASUMS256 (record: `research/experiments/C05/js_node_parity_dde1634.md`).
  It sits in the session's scratch folder, not installed system-wide. Binary sha256 `bdcd4500…f7fa`.
- **JavaScriptCore shell** `/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc`:
  framework CFBundleVersion 20621.3.11.11.3, binary sha256 `dfd7a12e…6cea`.
- **Google Chrome 156.0.8078.81**, the installed branded build. Protocol 1.3; headless user agent
  `HeadlessChrome/156.0.0.0`. Main-executable sha256 `2a2d660d…352c`.
- **Python 3.14.10**: tests, packager, drivers.

## 3. Parity and opt-in tests

Raw logs:
- `research/experiments/C05/js/parity_runs.txt`;
- `research/experiments/C05/js/optin_python_test.txt`.

Run at `85dbf86` with a clean tracked tree, 2026-11-06T04:54Z:

```console
$ $NODE tests/js/det_v2p_parity.js
det_v2p parity: 415/415 equal
exit=0
$ $JSC -m tests/js/det_v2p_parity.js
det_v2p parity: 415/415 equal
exit=0
$ TBS_JS_ENGINE=$NODE python3 -m unittest tests.test_det_v2p -v
test_javascript_gives_the_python_output (...) ... ok
Ran 15 tests in 3.422s
OK
$ TBS_JS_ENGINE=$JSC python3 -m unittest tests.test_det_v2p -v
test_javascript_gives_the_python_output (...) ... ok
Ran 15 tests in 3.395s
OK
$ python3 -m unittest tests.test_det_v2p -v      # no engine: the JS test skips, as designed
Ran 15 tests in 3.203s
OK (skipped=1)
```

sha256 of the JavaScript involved (unchanged on this branch):

| File | sha256 |
|---|---|
| `tests/js/det_v2p_parity.js` | `2829a0f2e7746cc8b24f02137e058a6e1c7e5d5444aac755ff33ca8f2f8f298b` |
| `tests/js/det_v2p_cases.js` | `90698ff0cb1bf9c441db9e36d06c98326f9d6af78db1b2e4091c957cd11f3367` |
| `extension/det_v2p.js` | `ad7532780668cfd92192beefc5563149a299e6ae0c66e51efc4d59e6a01863ea` |
| `extension/popup.js` | `468dcc0757073c3f16475c33f7a5419d291dc6a397c074d1629ecc1907dfb032` |
| `extension/generated/tbs_data.js` | `0af76edf7f2d4a8f05dfc12b6990ed9e32d43c8d00bee557db049380393cc596` |

No failures, so nothing was fixed and no assertion was touched.

## 4. Static checks

Command: `python3 research/experiments/C05/js/static_checks.py --node $NODE`. Log:
`research/experiments/C05/js/static_checks.txt`. Result: 0 failures.
- **Syntax.** All 5 JS files parse as ES modules (exit 0). A deliberate syntax error is rejected
  (exit 1), so the check can fail.
- **Manifest.**
  - Keys: MV3, `name`, `version` 0.1.0, `description` (109 characters), `minimum_chrome_version` "102".
  - `action.default_popup` is `popup.html`.
  - Command `_execute_action`: Ctrl+Shift+Y, and Command+Shift+Y on a Mac.
  - `permissions` is exactly `activeTab, scripting`. There are no host permissions, optional
    permissions, content scripts, background, web-accessible resources, `externally_connectable`,
    CSP override, `update_url` or `key`.
- **Assets.** Every runtime file exists: `manifest.json`, `popup.html`, `popup.css`, `popup.js`,
  `det_v2p.js`, `generated/tbs_data.js`. No icons are declared, so Chrome draws a default
  letter icon. That is cosmetic, not an error.
- **No remote code or network APIs.** No matches in any shipped file for: `http(s)://` or
  `ws(s)://`, `eval(`, `new Function(`, `fetch(`, `XMLHttpRequest`, `WebSocket`, `EventSource`,
  `sendBeacon`, `importScripts`, dynamic `import(`, string timers, `chrome.runtime` messaging, or
  inline `<script>`.
- **Data freshness.** A fresh `extension_export.render()` and the committed
  `generated/tbs_data.js` have the same sha256 (`0af76edf…c596`). `python3 -m tbs.extension_export
  --check` printed `ok` (exit 0). The committed file was not rewritten.

Chrome's own validation (section 6, step 1) agrees: no manifest errors, install warnings or
runtime errors.

## 5. Packaging

`python3 -m tbs.extension_package OUT_DIR` writes
**`tbs-extension-0.1.0-experimental-unpublished.zip`** and prints its sha256:

```
  det_v2p.js
  generated/tbs_data.js
  manifest.json
  popup.css
  popup.html
  popup.js
sha256 e9be8ad5e3bf2e1c0a5f759d9f3d8deafe1c1ad4378569128f1b67973387adf7  <OUT_DIR>/tbs-extension-0.1.0-experimental-unpublished.zip
```

- **Size.** 6 files, 76,170 bytes.
- **Contents.** The files are the closure of manifest → popup HTML → module imports.
  `INSTALL.md` and `test_page.html` stay out.
- **Determinism.** Entries are stored uncompressed, in sorted order, with a fixed 1980-01-01
  timestamp and mode 0644. Every build checked in this session had the sha256 above: two
  command-line builds compared with `cmp`, a final build, and the builds inside smoke runs 2, 3
  and 5. The tests also cover changed source file times.
- **Not committed.** The zip is neither committed nor published.

**Why `tbs/` and not `extension/package.py`.** Chrome refuses to load an unpacked folder that
holds a name starting with "_". Importing a module from `extension/` would create
`extension/__pycache__`. This was checked in Chrome 156:
`Extensions.loadUnpacked` on a copy holding `__pycache__/` returned `Cannot load extension with
file or directory name __pycache__. Filenames starting with "_" are reserved for use by the system.`

`tests/test_extension_package.py` has 8 tests:
- exact file list;
- the name;
- two builds byte-identical, also with changed file times;
- entries, times and modes, with each entry equal to its source;
- the zipped manifest parses, and every file the zipped HTML and JS reference is present, with
  nothing unreferenced;
- the CLI prints the sha256 and leaves no temporary file;
- missing, remote, escaping and absolute references are errors, and so are unfollowed manifest
  keys;
- imports are followed, and string exports are not mistaken for imports.

## 6. Real-browser smoke test (Chrome 156)

**Driver:** `research/experiments/C05/js/chrome_smoke.py`. Command:
`python3 research/experiments/C05/js/chrome_smoke.py --work <scratch> --log <log.jsonl>`.
- Each run builds the package and unzips it, so it tests what is packaged.
- It uses a brand-new `--user-data-dir` under the scratch folder. Flags:
  `--no-first-run --no-default-browser-check`, `--use-mock-keychain`, `--password-store=basic`,
  `--disable-sync`, `--disable-background-networking`, `--disable-component-update`,
  `--disable-breakpad --disable-crash-reporter`, `--headless=new`.
- `--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1` stops any external host resolving.
- The protocol runs over `--remote-debugging-pipe --enable-unsafe-extension-debugging` (fds 3/4).
- The fixture is an instrumented copy of `extension/test_page.html`, served from 127.0.0.1 only.
  The copy adds:
  - a form with a Send button, and Enter-to-send as on chat sites;
  - recorders for submits, Enter keys, input, click and focus events, page-world
    `fetch`/XHR/`sendBeacon`/`WebSocket` calls, and resource loads.
- Every page and popup target is auto-attached with Network enabled before it runs.
- Chrome's whole process group is killed at the end. No sign-in, no real profile, no external site.

**Committed run:** run 5, 2026-11-06T05:13:55Z to 05:14:11Z, exit 0.
- `research/experiments/C05/js/chrome_smoke_headless.jsonl` holds every protocol command, reply
  and relevant event.
- `chrome_smoke_headless_stdout.txt` is its stdout.

Across all the run's 74 recorded network requests, there were:
- no URL outside 127.0.0.1, `chrome://` and the extension's own `chrome-extension://` files;
- no exceptions and no console messages;
- one `Log` entry: the fixture's own favicon 404.

The local server saw only `GET /tbs_fixture.html?tab=N` and `/favicon.ico`. Chrome exited 0
with no leftover processes.

| Step | Outcome | Evidence (run 5) | What it does not prove |
|---|---|---|---|
| 1 Load the development extension | **PASS** | `Extensions.loadUnpacked` returned id `cfdplmmd…`. `chrome.developerPrivate.getExtensionInfo` on `chrome://extensions` (Developer mode on): `state` ENABLED, `location` UNPACKED, no manifest errors, install warnings or runtime errors. `simplePermissions` [], `runtimeHostPermissions.hosts` [] with `hasAllHosts` false. Command `_execute_action` active as ⇧⌘Y. | The Load unpacked file dialog. The text Chrome shows on the details page. |
| 2 Open an isolated fixture | **PASS** | `http://127.0.0.1:50736/tbs_fixture.html?tab=2` loaded, with the original textarea and contenteditable texts. | Any real chat site. |
| 3 Enter an example message | **PASS** | Mouse click into the textarea, then `Input.insertText`. Value is `Make the export faster and use the budget we agreed.`, focus is on `plain`. | Typing on a physical keyboard. |
| 4 Invoke the TBS transformation | **PASS** | `Extensions.triggerAction` on the fixture's tab target opened `chrome-extension://…/popup.html` as a page target. Real `Input.dispatchMouseEvent` clicks ran **Check my request offline**: "2 question(s)…". After typing `under 2 seconds` in the "faster" answer, **Add my answers to the message** gave "Added. Read it over, then send." The page read and write needed activeTab, so the grant came from `triggerAction`: through `chrome.action.openPopup()` the same popup could not read the same kind of fresh tab (below). | A physical toolbar click or ⇧⌘Y. Chrome's activeTab code path may differ from `triggerAction`'s. |
| 5 The preview is correct | **PASS** | Popup questions equal the Python det_v2p questions, in order: `"the budget we agreed" points to a decision…` and `"faster" has no target. How much, measured how?`. The check left the page unchanged. The textarea then read exactly `…agreed.\n\nClarifications:\n- "faster": under 2 seconds`. | The popup's on-screen layout: no screenshot was taken. |
| 6 The user keeps control of sending | **PASS** | From the action to after the insertion, the fixture recorded one event, `input` (isTrusted false, the extension's own `dispatchEvent`). It recorded no submit, no Enter keydown, keypress or keyup, no page-world network call and no new resource load. CDP Network showed no request from the fixture. The popup loaded only its own 5 files. `sent` stayed `[]` until the user's own mouse click on Send, which then sent the full text once. | Sites whose editors react to `input` events in their own way. |
| 7 Disabling restores ordinary behaviour | **PASS** | `click()` on the item's `#enableToggle` in `chrome://extensions` gave state DISABLED and `getExtensions` enabled false. `popup.html` then failed to load (`chrome-error://chromewebdata/`), and no extension target existed. The no-extension control (type a message, click Send) recorded the same events and the same sent payload as before install: `click, input, click, submit`. After `Extensions.uninstall`, the extension was not listed, `popup.html` gave `ERR_BLOCKED_BY_CLIENT`, and the control was identical again. | The toggle was clicked by script, not by hand. The toolbar icon's disappearance was not seen. |

**INSTALL.md checklist items also run in run 5 (all PASS):**
- item 2: textarea + **clarify first**. The textarea is exactly `<message>\n\n<instruction>`.
- item 3: contenteditable + **clarify first**. The status said Added. `innerText` starts with the
  message and then holds every instruction line; the editor turned the blank line into
  `<div><br></div>`.
- item 4: no focus. The popup said "No message box has focus…" and the page was unchanged.
- item 8: textarea check, as step 5. Bordered-box check: `"Tidy up" has no success criterion…`,
  page unchanged.
- item 9: all three pasted lines equal Python's questions. The last gave no questions and "The
  offline checker found nothing…".
- item 11: with answers, as step 5. With every answer empty: "Type at least one answer first.",
  page unchanged.
- item 7: the popup made no request other than loading its own 5 files (CDP Network on the
  popup target).
- item 12: no console messages or exceptions in the popup or the fixture.

**Other routes tried, and what they show:**
- **`popup.html` opened as a tab.** "This page cannot be read by extensions…": the tab's own page
  is the active tab.
- **`chrome.action.openPopup()`.** Called from that extension tab, into the window of a fresh
  fixture tab on which the action was never invoked. The popup opened, but reading the page
  failed the same way. `openPopup()` grants no activeTab, so it cannot test the read or the write.
- **⇧⌘Y sent as `Input.dispatchKeyEvent` to the page.** No popup opened. That is a synthetic
  page event; it says nothing about a real key press.

**Earlier runs, with earlier driver versions (kept for the record):**
- **Run 1.** The local server never listened. `http.server` calls `socket.getfqdn()`, which took
  35 s here. The driver now uses an in-process server without that call.
- **Run 2** (`chrome_smoke_run2_stdout.txt`):
  - Step 1 FAIL came from the driver's own check. It read `runtimeHostPermissions` (an object
    with `hosts: []`) as host access, and now tests `hosts == []` and `hasAllHosts` false. The
    evidence was the same in every run.
  - Steps 4–6 UNKNOWN: `triggerAction` wants the tab target, not the page target.
- **Run 3** (`chrome_smoke_run3_crash.txt`). Steps 1–6 PASS. Then Chrome crashed (SIGSEGV)
  right after `Extensions.triggerAction` was sent for the **disabled** extension. That is a
  Chrome DevTools fault, not an extension one. The call was removed and was not repeated.
- **Run 4.** 05:11Z, steps 1–7 PASS; its log was overwritten by run 5.

### Safety incident: one crash report uploaded

Chrome on macOS keeps its crash database at `~/Library/Application Support/Google/Chrome/Crashpad`
whatever `--user-data-dir` says, and this machine's crash database has uploads enabled.

Run 3's crash at 05:08:13Z wrote
`Crashpad/completed/c8b3b275-1381-4681-a7c3-1a203f6ce115.dmp` (845,120 bytes). Its crashpad
attributes say `uploaded: 1` at 05:08:14Z, so **a minidump of the test browser went to
Google's crash server**. It holds memory of a throwaway-profile browser: fixture text, scratch
paths, extension code. No account or cookie was ever in that profile.

I did not delete or change the file. It is in the owner's own Chrome folder, so whether to
delete it is the owner's choice.

Each test launch also rewrites `Crashpad/settings.dat`. Its mtime changes, while the upload flag
and the last-upload time stay as they were (read with crashpad's 40-byte layout).

Changes since:
- the crashing call is gone;
- `--disable-breakpad --disable-crash-reporter` were added, but their effect on macOS is not
  verified;
- the driver lists that folder before and after each run. Runs 4 and 5 added no report.

The owner's own Chrome was running in the background throughout (pid 26067). It was never
attached to or signalled.

## 7. Manual verification for what stays UNKNOWN

Use a fresh profile: `"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
--user-data-dir=/tmp/tbs-manual --no-first-run`.
1. **Load through the UI.** Unzip the package, or use `extension/` if it holds no `__pycache__`.
   Open `chrome://extensions`, turn on **Developer mode**, click **Load unpacked** and choose the
   folder.
   - Expected: no error card.
   - **Details** shows no site access beyond "on click" and no permission warnings.
2. **Physical toolbar click.**
   - Serve the fixture: `python3 -m http.server --bind 127.0.0.1 8000 --directory extension`.
     If it stalls about 35 s, that is the reverse-DNS lookup above; wait for "Serving HTTP".
   - Open `http://127.0.0.1:8000/test_page.html`.
   - Pin the extension (puzzle icon), click in the textarea, then click the toolbar icon and
     **Check my request offline**.
   - Expected: the two questions of step 5.
3. **Real shortcut.** As item 2, but press ⌘⇧Y (Ctrl+Shift+Y elsewhere) instead of clicking
   the icon. Expected: the same popup and questions. If nothing happens, check
   `chrome://extensions/shortcuts`.
4. **Popup appearance.** The popup is about 300 px wide. Text is readable, the answer fields fit,
   and **Add my answers to the message** appears only when there are questions.
5. **Disable by hand.**
   - Turn the extension's toggle off on `chrome://extensions`.
   - Expected: the toolbar icon goes, ⌘⇧Y does nothing, and the test page behaves as before.
6. **Chat sites, frames, rich editors** (INSTALL.md items 5, 6, 10): owner only, with a
   signed-in profile of the owner's choosing. Record each site and result.
7. **Other versions and browsers.** Only Chrome 156 ran. `minimum_chrome_version` "102" is
   unverified, and so are Edge, Brave and others.

To rerun the automated test: `python3 research/experiments/C05/js/chrome_smoke.py --work <empty
scratch dir> --log <file.jsonl>`. It exits 0 only if all 7 steps pass. Read section 6's incident
note first.

## 8. Limitations

- Headless only: no visible toolbar, and no screenshot was taken.
- The action ran through `Extensions.triggerAction`, a testing protocol method. Clicks and typing
  went through the protocol's input pipeline, not the OS. The fixture saw them as `isTrusted`
  true; the extension's own `input` event was false.
- One machine, one Chrome build, one local fixture. The fixture is instrumented, and its
  Enter-to-send imitates chat sites; it is not one.
- The condensed "clarify first" instruction is still untested with any model (as the popup says).
  This work tested only that the text is inserted.

---

## Addendum, 2026-11-06: independent review (added by runner session 3; the text above is unchanged)

**Reviewer decision (taskbook §14, field 9): UNKNOWN.** A fresh Reviewer on a clean copy of `bf3ad7f`
(`research/review/c05/js-browser/REVIEW.md`; summary `reports/INDEPENDENT_REVIEW_C05.md`).

- **Reproduced (PASS):** Node.js v24.22.2 and jsc parity, `det_v2p parity: 415/415 equal` under both,
  and the opt-in Python test (15 tests OK) (J1, J2); the parity test is a real case-by-case comparison
  and a broken port fails it (J3); two package builds are byte-identical with sha256 `e9be8ad5…`, the
  manifest is Manifest V3 with only `activeTab` and `scripting`, and nothing extra is packed (J4); the
  Chrome record shows a real Chrome 156 (headless) loading the packaged extension and passing all 7
  steps (J5a).
- **Not reproduced (UNKNOWN):** the Chrome re-run (J5b): Chrome quit at startup (exit 21) because the
  review's sandbox blocked its single-instance socket folder, its crash reporter and writes to the
  owner's Chrome crash folder. And 6 of the report's 35 claims cannot be fully checked offline (J6).
- **Approximations the Reviewer lists for the browser test:** the action was started by
  `Extensions.triggerAction`, not a toolbar click or the real shortcut; the extension was loaded
  through the protocol, not the Load unpacked dialog; typing went through protocol input commands;
  no screenshot was taken; the disable toggle was clicked by script.

**Findings.** F1 (medium): the committed 415-case fixture misses 5 of 8 one-line mutants of
`extension/det_v2p.js`, all caught by a 6,014-case set on which the unmutated port passes 6014/6014.
**F7 (medium, for the founder):** the `--disable-breakpad --disable-crash-reporter` flags do not keep
Chrome away from the owner's crash folder, which still has uploads on, so re-running the documented
smoke command outside a sandbox could upload another crash report. Low: F2 (the parity script exits 0
even when cases differ; the reported `exit=0` lines are not a pass signal, the printed N/M line is);
F3 (line 137's "76,170 bytes" is the total of the six files; the Reviewer measured the zip at 76,790
bytes; not re-checked by session 3); F4 (the step-1 permission summary leaves out
`hostAccess: "ON_ALL_SITES"`); F5 (the "no other URLs" statement leaves out 9 `data:` URLs and one
Chrome built-in extension, none external); F6 (the step-7 event list leaves out the recorded focus and
blur events).

**Reproducibility note.** Node.js is not installed on the machine: the binary used is in the
preflight session's temporary scratch folder (`research/experiments/C05/js/parity_runs.txt:2`), which
may be cleaned up.

**Commit and push (field 10):** this report was committed in `16afd47`, an ancestor of `bf3ad7f`,
which the runner verified on `origin/dev/tbs-stabilization-cycle-05` at 06:39:35Z
(`orchestrator/state/runner/runner.log`). This addendum is committed and pushed by the runner at the
end of session 3.
