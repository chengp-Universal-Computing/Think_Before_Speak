// Think Before Speak popup. Runs only after a user gesture (the toolbar button or its shortcut),
// which grants activeTab for the current tab. Nothing is sent anywhere: the extension makes no
// network calls and loads no remote code. Its data comes from generated/tbs_data.js, exported
// from Python (tbs/extension_export.py).
import { TBS_DATA } from "./generated/tbs_data.js";
import { makeChecker } from "./det_v2p.js";

const status = document.getElementById("status");
const list = document.getElementById("questions");
const insertAnswers = document.getElementById("insert-answers");
document.getElementById("clarify-note").textContent = TBS_DATA.clarify.note;
document.getElementById("elicit-note").textContent = TBS_DATA.elicit_note;
const checker = makeChecker(TBS_DATA.elicit);
let shown = [];   // one { span, input } per question on screen

// Runs inside the page (chrome.scripting.executeScript). It must be self-contained. It reads the
// same two kinds of box that appendToFocusedBox writes to.
function readFocusedBox() {
  const el = document.activeElement;
  if (el instanceof HTMLTextAreaElement) {
    return { text: el.value };
  }
  if (el && el !== document.body && el.isContentEditable) {
    return { text: el.innerText };
  }
  return { text: null };
}

function clearQuestions() {
  list.replaceChildren();
  shown = [];
  insertAnswers.hidden = true;
}

function showQuestions(text) {
  clearQuestions();
  if (!text || !text.trim()) {
    status.textContent = "There is no text to check.";
    return;
  }
  const result = checker.elicit(text);
  for (const a of result.ambiguities) {
    if (shown.some((x) => x.question === a.question)) continue;
    const item = document.createElement("li");
    const label = document.createElement("label");
    label.textContent = a.question;
    const input = document.createElement("input");
    input.type = "text";
    input.placeholder = "Your answer, or leave it empty";
    label.appendChild(input);
    item.appendChild(label);
    list.appendChild(item);
    shown.push({ question: a.question, span: a.span, input });
  }
  insertAnswers.hidden = shown.length === 0;
  status.textContent = shown.length
    ? `${shown.length} question(s). Answer any that apply, then add the answers to your message.`
    : "The offline checker found nothing. It sees only surface patterns, so read your request over anyway.";
}

// Plain text, not a packet rendering: Cycle 1 found the packet form costs more tokens with no
// accuracy gain (EXP-0008, EXP-0022). A packet rendering here would be an owner choice.
function answersBlock() {
  const lines = shown
    .filter((x) => x.input.value.trim())
    .map((x) => `- "${x.span}": ${x.input.value.trim()}`);
  return lines.length ? ["Clarifications:", ...lines].join("\n") : "";
}

document.getElementById("elicit").addEventListener("click", async () => {
  status.textContent = "";
  clearQuestions();
  try {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    const [result] = await chrome.scripting.executeScript({ target: { tabId: tab.id }, func: readFocusedBox });
    if (result.result.text === null) {
      status.textContent = MESSAGES["no-box"];
      return;
    }
    showQuestions(result.result.text);
  } catch (err) {
    status.textContent = "This page cannot be read by extensions. Paste the text below instead.";
  }
});

document.getElementById("elicit-pasted").addEventListener("click", () => {
  status.textContent = "";
  showQuestions(document.getElementById("pasted").value);
});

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

insertAnswers.addEventListener("click", async () => {
  const block = answersBlock();
  if (!block) {
    status.textContent = "Type at least one answer first.";
    return;
  }
  try {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    const [result] = await chrome.scripting.executeScript({
      target: { tabId: tab.id },
      func: appendToFocusedBox,
      args: [block],
    });
    status.textContent = MESSAGES[result.result] || "Something went wrong.";
  } catch (err) {
    status.textContent = "This page cannot be changed by extensions.";
  }
});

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
