# Think Before Speak: Chrome extension prototype (MV3)

**Status: second increment, runner session 29 (2026-11-03). Runner sessions cannot run a browser
or JavaScript, so none of the JavaScript below had been run in those sessions.**

**Cycle 05 (2026-11-06), outside the runner:**
- The parity test passed under Node.js 24.22.2 and macOS JavaScriptCore (415/415).
- A scripted smoke test ran the packaged extension in headless Chrome 156 on macOS against a local
  copy of the test page (`research/experiments/C05/js/chrome_smoke.py`). On that test page only,
  it passed items 2–4, 8, 9, 11 and 12 below. For item 1 it loaded with no errors and no host
  access, read from chrome://extensions' data, not from its screen. For item 7 the popup made no
  request beyond loading its own files.
- Still unverified: a physical toolbar click, the real shortcut, the popup's appearance, chat
  sites, frames and other browsers.
- Details and manual steps: `reports/JS_BROWSER_VALIDATION.md`.

The structural checks in
`tests/test_extension.py` and `tests/test_det_v2p.py` do run in every session:
- the manifest and its permissions;
- no network or remote-code APIs in the bundle;
- every referenced file exists;
- the generated data equals the Python export;
- every step of the Python offline checker has a JavaScript function of the same name, and the
  JavaScript reads every rule group.

The JavaScript's behaviour is checked only by the owner checklist below and, where a JavaScript
engine may run, by `tests/js/det_v2p_parity.js` (see "For developers").

## What it does

- **"Ask the assistant to clarify first"** appends an instruction to the message box that has
  focus. The instruction asks the chat assistant to list what it would have to guess, and to wait
  for your answers before it answers.
  - The instruction is condensed from the TBS request guideline v2
    (`tbs/prompts/elicitation_v2.md`) and exported from Python by `tbs/extension_export.py`.
  - The full guideline was tested only with Claude models through `claude -p` (EXP-0005,
    EXP-0007). The condensed instruction has not been tested with any model. The popup says so.
- **"Check my request offline"** reads the message box that has focus (a textarea or a
  contenteditable box, the same two kinds it can write to) and lists questions about
  it in the popup. It does not change the page. **"Or check text pasted here"** does the same for
  text pasted into the popup.
  - Each question has an answer field. **"Add my answers to the message"** appends the answered
    ones to the focused box as a plain-text block (`Clarifications:` then one line per answer,
    `- "<span>": <answer>`). Empty answers are left out.
  - It is plain text, not a TBS packet rendering, because Cycle 1 found the packet form costs more
    tokens for no accuracy gain (EXP-0008, EXP-0022). A packet rendering would be an owner choice.
  - The checker is `det_v2p` (`extension/det_v2p.js`): the det_v2 rules, ported to steps that mean
    the same in Python and JavaScript, with no regular expressions. Its character tests read
    Unicode 16.0 tables exported from Python, not the browser's own Unicode data. In Python the
    port gives exactly det_v2's output on every committed elicitation text and on 10,000 random
    texts (EXP-0026).
  - It is a weak baseline: det_v2 reached F1 0.29 on an independent set of 60 requests (EXP-0007).
    It matches surface patterns and misses most open meaning. The popup says so.

It makes no network calls and loads no remote code. Its permissions are `activeTab` and
`scripting` only, with no host permissions and no content script declared in the manifest. The
page is read or changed only after you click the toolbar button or press its shortcut.

## Install (unpacked)

1. Open `chrome://extensions` and turn on **Developer mode**.
2. Click **Load unpacked** and choose this `extension/` folder.
3. Optional: pin the extension. The shortcut is Ctrl+Shift+Y, or Command+Shift+Y on a Mac. You can
   change it at `chrome://extensions/shortcuts`.

## Owner checklist (please report each result)

1. **Load.** The extension loads with no errors on `chrome://extensions`, and its details list
   no site access beyond "when you click the extension".
2. **Test page, textarea.**
   - Serve this folder locally, for example `python3 -m http.server` in `extension/`, then open
     `http://localhost:8000/test_page.html`.
     - The alternative, opening the file directly, needs **Allow access to file URLs** in the
       extension's details.
   - Click in the textarea, open the popup and click **Ask the assistant to clarify first**.
   - Expected: the instruction is appended after a blank line, and the popup says "Added".
3. **Test page, contenteditable box.** Do the same in the bordered box. The same result is
   expected.
4. **No focus.** Click on the page background, then use the button. The popup should say that no
   message box has focus, and the page should not change.
5. **A chat site** (for example claude.ai or chatgpt.com).
   - Click in the message box, type a short request, and use the button.
   - Check that the instruction appears in the box and that the site's send button sends it.
   - Rich editors may drop the blank lines.
6. **Frames.** On a site whose message box is inside a cross-origin frame, the button may report
   that the page cannot be changed. Please note which sites do this. Wider access would need
   host permissions, which is an owner decision (ADR-0004).
7. **Network.** With DevTools open on the popup (right-click, **Inspect**), the Network tab
   shows no requests.
8. **Offline checker, test page.** Reload the page so the boxes hold their original text. Click in
   the textarea, open the popup and click **Check my request offline**. Expected, in this order
   (the Python port's output):
   1. "the budget we agreed" points to a decision or source the receiver has not seen. What exactly is it?
   2. "faster" has no target. How much, measured how?

   In the bordered box, expected: "Tidy up" has no success criterion. What result counts as done?
9. **Offline checker, pasted text.** Open **Or check text pasted here**, paste each line, and click
   **Check this text**. Expected:
   - `Fill in [DATE] and ask the QBR team before the audit deadline.` gives, in this order:
     "[DATE]" is a placeholder...; "the audit deadline" has no value in the text...;
     What does "QBR" stand for here?
   - `Ship the report as discussed, around 10ish.` gives: "as discussed" assumes shared
     history...; "10ish" is approximate...
   - `Please send the March sales report to the finance team by Friday 5 pm.` gives no questions,
     and the popup says the checker found nothing.
10. **Offline checker, a chat site.** In a chat site's message box, type
    `Use the cap Denise gave us and make it faster.` and check it. Expected: "the cap Denise gave
    us" points to a decision...; "faster" has no target... The page must not change.
11. **Answers.** On the test page, check the textarea as in item 8. Type `under 2 seconds` in the
    answer to the "faster" question, leave the other one empty, and click **Add my answers to the
    message**. Expected: the textarea ends with a blank line and then
    ```
    Clarifications:
    - "faster": under 2 seconds
    ```
    and the popup says "Added". With every answer empty, the popup asks for at least one answer
    and the page does not change.
12. **Errors.** If any result above differs, please copy the popup console (right-click the popup,
    **Inspect**, **Console**) into the report.

## For developers

- Regenerate the data with `python3 -m tbs.extension_export`, and check it with
  `python3 -m tbs.extension_export --check`.
- Regenerate the JavaScript parity cases with
  `python3 -m research.experiments.exp_0026_det_v2p_parity --write-js-cases`.
- Run the structural tests with `python3 -m unittest tests.test_extension tests.test_det_v2p`.
- Build the experimental, unpublished zip with `python3 -m tbs.extension_package <out dir>`. It
  holds only the runtime files, and prints its sha256. Keep `__pycache__` and other names
  starting with "_" out of this folder: Chrome refuses to load a folder holding one.
- **JavaScript parity** (first run in Cycle 05, 415/415 under Node 24.22.2 and jsc; see
  `reports/JS_BROWSER_VALIDATION.md`): `node tests/js/det_v2p_parity.js`
  (Node 22.12 or later) or `jsc -m tests/js/det_v2p_parity.js` (macOS JavaScriptCore, at
  `/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc`). It runs the
  extension's checker on 415 cases and compares with the Python output; the last line should
  read `det_v2p parity: 415/415 equal`. `TBS_JS_ENGINE=<path to node or jsc> python3 -m unittest
  tests.test_det_v2p` runs it as a test. Sessions found `jsc` on this machine, but running it
  needs an approval that unattended sessions cannot get, so allowing it is an owner decision.
- Owner decisions still open (ADR-0004):
  - site adapters beyond this generic one;
  - publishing the extension;
  - confirming that it has no network or model API access;
  - whether sessions may run a local JavaScript engine for the parity test.
