# Think Before Speak: Chrome extension prototype (MV3)

**Status: first increment, built in runner session 28 (2026-11-03). Runner sessions cannot run
a browser or JavaScript, so nothing below has been run.** The structural checks in
`tests/test_extension.py` do run in every session:
- the manifest and its permissions;
- no network or remote-code APIs in the bundle;
- every referenced file exists;
- the generated data equals the Python export.

The JavaScript's behaviour is checked only by the owner checklist below.

## What it does

- **"Ask the assistant to clarify first"** appends an instruction to the message box that has
  focus. The instruction asks the chat assistant to list what it would have to guess, and to wait
  for your answers before it answers.
  - The instruction is condensed from the TBS request guideline v2
    (`tbs/prompts/elicitation_v2.md`) and exported from Python by `tbs/extension_export.py`.
  - The full guideline was tested only with Claude models through `claude -p` (EXP-0005,
    EXP-0007). The condensed instruction has not been tested with any model. The popup says so.
- **"Check my request offline"** is shown but disabled. It needs the offline checker's rules
  (`det_v2`) ported from Python, which has not been done.

It makes no network calls and loads no remote code. Its permissions are `activeTab` and
`scripting` only, with no host permissions and no content script declared in the manifest. The
page is changed only after you click the toolbar button or press its shortcut.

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

## For developers

- Regenerate the data with `python3 -m tbs.extension_export`, and check it with
  `python3 -m tbs.extension_export --check`.
- Run the structural tests with `python3 -m unittest tests.test_extension`.
- Owner decisions still open (ADR-0004):
  - site adapters beyond this generic one;
  - publishing the extension;
  - confirming that it has no network or model API access.
