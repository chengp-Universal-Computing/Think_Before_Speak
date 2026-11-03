// Think Before Speak popup. Runs only after a user gesture (the toolbar button or its shortcut),
// which grants activeTab for the current tab. Nothing is sent anywhere: the extension makes no
// network calls and loads no remote code. Its data comes from generated/tbs_data.js, exported
// from Python (tbs/extension_export.py).
import { TBS_DATA } from "./generated/tbs_data.js";

const status = document.getElementById("status");
document.getElementById("clarify-note").textContent = TBS_DATA.clarify.note;

// Runs inside the page (chrome.scripting.executeScript). It must be self-contained.
function appendToFocusedBox(text) {
  const el = document.activeElement;
  if (!el || el === document.body) {
    return "no-box";
  }
  if (el instanceof HTMLTextAreaElement) {
    const sep = el.value && !el.value.endsWith("\n") ? "\n\n" : "";
    // The native setter, so pages that wrap the value (React) see the change too.
    const setter = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, "value").set;
    setter.call(el, el.value + sep + text);
    el.dispatchEvent(new Event("input", { bubbles: true }));
    return "inserted";
  }
  if (el.isContentEditable) {
    el.focus();
    const sel = window.getSelection();
    sel.selectAllChildren(el);
    sel.collapseToEnd();
    // Insert as typed text, so rich editors (ProseMirror, Lexical, Slate) see the change.
    const ok = document.execCommand("insertText", false, "\n\n" + text);
    return ok ? "inserted" : "refused";
  }
  return "no-box";
}

const MESSAGES = {
  "inserted": "Added. Read it over, then send.",
  "no-box": "No message box has focus. Click in the box, then try again.",
  "refused": "This box did not accept the text. Paste it by hand instead.",
};

document.getElementById("clarify").addEventListener("click", async () => {
  status.textContent = "";
  try {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    const [result] = await chrome.scripting.executeScript({
      target: { tabId: tab.id },
      func: appendToFocusedBox,
      args: [TBS_DATA.clarify.instruction],
    });
    status.textContent = MESSAGES[result.result] || "Something went wrong.";
  } catch (err) {
    // Chrome pages, the Web Store and some frames cannot be scripted.
    status.textContent = "This page cannot be changed by extensions.";
  }
});
