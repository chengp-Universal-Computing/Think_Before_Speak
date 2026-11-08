"""Real-browser smoke test of the TBS Chrome extension prototype (Cycle 05, JS/browser validation).

    python3 research/experiments/C05/js/chrome_smoke.py --work SCRATCH_DIR --log LOG.jsonl [--headed]

What it does, in a brand-new throwaway Chrome profile under SCRATCH_DIR (never the user's own):
- builds the package with tbs/extension_package.py and unzips it, so it tests what is packaged;
- serves an instrumented copy of extension/test_page.html from 127.0.0.1 only (a form with a Send
  button, Enter-to-send like chat sites, and recorders for submits, Enter keys, input events and
  page-world network calls);
- launches Chrome with --remote-debugging-pipe --enable-unsafe-extension-debugging (branded Chrome
  137+ ignores --load-extension) and talks the DevTools protocol over fds 3/4;
- step 1 loads the unpacked package with Extensions.loadUnpacked and reads its state and errors
  from chrome://extensions (chrome.developerPrivate, which that page itself uses);
- steps 2-6 open the fixture, type a message with Input.insertText, invoke the extension's action
  with Extensions.triggerAction (the protocol's "runs an extension default action"), drive the
  popup that opens, and compare its questions with the Python checker's;
- step 7 turns the extension off with chrome://extensions' own toggle, then uninstalls it, and
  repeats the no-extension control (type, then send) to compare.
Host resolution is mapped to NOTFOUND except 127.0.0.1, so no external site can load. Chrome and
the local server are stopped at the end (Chrome's whole process group is killed). The JSONL log has every protocol
command, reply and the relevant events; the last line is the summary.
"""

from __future__ import annotations

import argparse
import functools
import http.server
import json
import os
import shutil
import signal
import socketserver
import subprocess
import sys
import threading
import time
import traceback
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

from tbs import extension_export, extension_package  # noqa: E402
from tbs.candidates import elicitation_det_v2p as det_v2p  # noqa: E402

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
EXAMPLE = "Make the export faster and use the budget we agreed."
EXAMPLE_RICH = "Tidy up the report for the client by Friday."
PASTED = "Fill in [DATE] and ask the QBR team before the audit deadline."
ANSWER = "under 2 seconds"
CONTROL = "Hello, this is an ordinary message."

INSTRUMENT = r"""<script>
(() => {
  const T = window.__tbs = { events: [], sent: [] };
  const plain = document.getElementById("plain"), rich = document.getElementById("rich");
  const form = document.getElementById("chat");
  const rec = (type, extra) => T.events.push(Object.assign({ type }, extra || {}));
  document.addEventListener("submit", (e) => {
    e.preventDefault();
    const m = { plain: plain.value, rich: rich.innerText };
    T.sent.push(m);
    rec("submit", { isTrusted: e.isTrusted });
    const li = document.createElement("li"); li.textContent = JSON.stringify(m);
    document.getElementById("sent").appendChild(li);
  }, true);
  for (const k of ["keydown", "keypress", "keyup"]) document.addEventListener(k, (e) => {
    if (e.key === "Enter") rec(k + ":Enter", { target: e.target.id || e.target.tagName, isTrusted: e.isTrusted });
  }, true);
  for (const el of [plain, rich]) el.addEventListener("keydown", (e) => {   // Enter sends, like chat sites
    if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); form.requestSubmit(); }
  });
  for (const k of ["input", "click", "focus", "blur"]) document.addEventListener(k, (e) => {
    rec(k, { target: (e.target && (e.target.id || e.target.tagName)) || "window", isTrusted: e.isTrusted,
             inputType: e.inputType });
  }, true);
  const wrap = (obj, name) => { const f = obj[name]; obj[name] = function (...a) {
    rec("net:" + name, { arg: String(a[0]) }); return f.apply(this, a); }; };
  wrap(window, "fetch"); wrap(navigator, "sendBeacon"); wrap(XMLHttpRequest.prototype, "open");
  const WS = window.WebSocket;
  window.WebSocket = function (...a) { rec("net:WebSocket", { arg: String(a[0]) }); return new WS(...a); };
  new PerformanceObserver((l) => { for (const e of l.getEntries()) rec("resource", { name: e.name }); })
    .observe({ type: "resource", buffered: true });
  window.addEventListener("beforeunload", () => rec("beforeunload"));
})();
</script>"""


class CDPError(Exception):
    pass


class Log:
    def __init__(self, path: Path):
        self.f = open(path, "w", encoding="utf-8")
        self.lock = threading.Lock()

    def __call__(self, kind: str, **data) -> None:
        line = {"t": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "kind": kind, **data}
        text = json.dumps(line, ensure_ascii=False)
        if len(text) > 6000:
            text = json.dumps({**{k: v for k, v in line.items() if k in ("t", "kind", "method", "id")},
                               "truncated": text[:6000]}, ensure_ascii=False)
        with self.lock:
            self.f.write(text + "\n")
            self.f.flush()


LOGGED_EVENTS = ("Target.", "Network.requestWillBeSent", "Runtime.exceptionThrown", "Runtime.consoleAPICalled",
                 "Log.entryAdded", "Inspector.", "Page.javascriptDialogOpening")


class CDP:
    """The DevTools protocol over Chrome's pipe: NUL-terminated JSON, we write fd 3, read fd 4."""

    def __init__(self, wfd: int, rfd: int, log: Log):
        self.wfd, self.rfd, self.log = wfd, rfd, log
        self.next_id = 0
        self.lock = threading.Lock()
        self.cond = threading.Condition()
        self.replies: dict[int, dict] = {}
        self.events: list[dict] = []
        self.sessions: dict[str, str] = {}       # targetId -> sessionId
        self.targets: dict[str, dict] = {}       # sessionId -> targetInfo at attach
        self.alive = True
        threading.Thread(target=self._read, daemon=True).start()

    def _write(self, msg: dict) -> None:
        data = json.dumps(msg).encode() + b"\0"
        with self.lock:
            while data:
                data = data[os.write(self.wfd, data):]

    def _new_id(self) -> int:
        with self.lock:
            self.next_id += 1
            return self.next_id

    def _send_nowait(self, method: str, params: dict, session: str) -> None:
        msg = {"id": self._new_id(), "method": method, "params": params, "sessionId": session}
        self.log("send-auto", method=method, id=msg["id"], session=session)
        self._write(msg)

    def _read(self) -> None:
        buf = b""
        while True:
            try:
                chunk = os.read(self.rfd, 1 << 16)
            except OSError:
                chunk = b""
            if not chunk:
                break
            buf += chunk
            while b"\0" in buf:
                raw, buf = buf.split(b"\0", 1)
                self._dispatch(json.loads(raw))
        with self.cond:
            self.alive = False
            self.cond.notify_all()

    def _dispatch(self, msg: dict) -> None:
        if "id" in msg:
            with self.cond:
                self.replies[msg["id"]] = msg
                self.cond.notify_all()
            return
        method, params = msg.get("method", ""), msg.get("params", {})
        if method == "Target.attachedToTarget":
            sid, info = params["sessionId"], params["targetInfo"]
            self.sessions[info["targetId"]] = sid
            self.targets[sid] = info
            for m in ("Network.enable", "Runtime.enable", "Log.enable"):
                self._send_nowait(m, {}, sid)
            if params.get("waitingForDebugger"):
                self._send_nowait("Runtime.runIfWaitingForDebugger", {}, sid)
        if method.startswith(LOGGED_EVENTS):
            if method == "Network.requestWillBeSent":
                r = params.get("request", {})
                self.log("event", method=method, session=msg.get("sessionId"),
                         url=r.get("url", "")[:300], http_method=r.get("method"), type=params.get("type"))
            else:
                self.log("event", method=method, session=msg.get("sessionId"), params=params)
        with self.cond:
            self.events.append(msg)
            self.cond.notify_all()

    def send(self, method: str, params: dict | None = None, session: str | None = None,
             timeout: float = 30) -> dict:
        i = self._new_id()
        msg = {"id": i, "method": method, "params": params or {}}
        if session:
            msg["sessionId"] = session
        self.log("send", method=method, id=i, session=session, params=params or {})
        self._write(msg)
        end = time.monotonic() + timeout
        with self.cond:
            while i not in self.replies:
                if not self.alive:
                    raise CDPError(f"{method}: browser pipe closed")
                left = end - time.monotonic()
                if left <= 0:
                    raise CDPError(f"{method}: no reply in {timeout}s")
                self.cond.wait(left)
            reply = self.replies.pop(i)
        self.log("reply", method=method, id=i, reply=reply)
        if "error" in reply:
            raise CDPError(f"{method}: {reply['error']}")
        return reply.get("result", {})


def wait_for(fn, timeout: float = 10, step: float = 0.1):
    end = time.monotonic() + timeout
    while True:
        try:
            v = fn()
        except CDPError:
            v = None
        if v:
            return v
        if time.monotonic() > end:
            return None
        time.sleep(step)


class Browser:
    def __init__(self, cdp: CDP):
        self.cdp = cdp
        self.tabs: set[str] = set()          # targets we opened as tabs

    def ev(self, sid: str, expr: str, await_promise: bool = False, timeout: float = 30):
        r = self.cdp.send("Runtime.evaluate", {"expression": expr, "returnByValue": True,
                                               "awaitPromise": await_promise}, sid, timeout)
        if "exceptionDetails" in r:
            raise CDPError("evaluate: " + json.dumps(r["exceptionDetails"])[:800])
        return r["result"].get("value")

    def session_for(self, target_id: str, timeout: float = 10) -> str:
        sid = wait_for(lambda: self.cdp.sessions.get(target_id), timeout)
        if not sid:
            raise CDPError(f"no session for target {target_id}")
        return sid

    def open_tab(self, url: str, new_window: bool = False) -> tuple[str, str]:
        tid = self.cdp.send("Target.createTarget", {"url": url, "newWindow": new_window})["targetId"]
        self.tabs.add(tid)
        sid = self.session_for(tid)
        self.wait_loaded(sid, url)
        return tid, sid

    def wait_loaded(self, sid: str, url: str | None = None, timeout: float = 15) -> None:
        ok = wait_for(lambda: self.ev(sid, "[document.readyState, location.href]") in
                      ([["complete", url]] if url else [["complete", x] for x in [self.ev(sid, "location.href")]]),
                      timeout)
        if not ok:
            raise CDPError(f"page did not load: {url}")

    def url_of(self, target_id: str) -> str:
        return self.cdp.send("Target.getTargetInfo", {"targetId": target_id})["targetInfo"]["url"]

    def rect(self, sid: str, sel: str) -> dict | None:
        return self.ev(sid, "(() => { const e = document.querySelector(%s); if (!e) return null;"
                            " e.scrollIntoView({block: 'center'}); const r = e.getBoundingClientRect();"
                            " return {x: r.left + r.width / 2, y: r.top + r.height / 2, w: r.width, h: r.height}; })()"
                       % json.dumps(sel))

    def click(self, sid: str, sel: str) -> dict:
        """A real input-pipeline mouse click (Input.dispatchMouseEvent) at the element's centre."""
        r = self.rect(sid, sel)
        if not r or r["w"] <= 0 or r["h"] <= 0:
            raise CDPError(f"{sel} has no box to click: {r}")
        for t in ("mouseMoved", "mousePressed", "mouseReleased"):
            p = {"type": t, "x": r["x"], "y": r["y"]}
            if t != "mouseMoved":
                p.update(button="left", clickCount=1)
            self.cdp.send("Input.dispatchMouseEvent", p, sid)
        return r

    def type_text(self, sid: str, text: str) -> None:
        self.cdp.send("Input.insertText", {"text": text}, sid)

    def find_target(self, pred, timeout: float = 10) -> dict | None:
        def look():
            for t in self.cdp.send("Target.getTargets")["targetInfos"]:
                if pred(t):
                    return t
            return None
        return wait_for(look, timeout, 0.2)


class LocalServer(http.server.ThreadingHTTPServer):
    """http.server on 127.0.0.1 without HTTPServer.server_bind's socket.getfqdn(), which took 35 s
    on this machine (reverse DNS) before the socket listened."""

    def server_bind(self) -> None:
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = "127.0.0.1", self.server_address[1]


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, requests: list, **kw):
        self.requests = requests
        super().__init__(*a, **kw)

    def log_message(self, fmt: str, *args) -> None:
        self.requests.append(time.strftime("%H:%M:%S ", time.gmtime()) + (fmt % args))


CRASH_DB = Path.home() / "Library" / "Application Support" / "Google" / "Chrome" / "Crashpad"


def crash_db() -> list[str]:
    """Names, sizes and times of the files in Chrome's default crash database (read only)."""
    if not CRASH_DB.is_dir():
        return []
    return sorted(f"{p.relative_to(CRASH_DB)} {p.stat().st_size} {int(p.stat().st_mtime)}"
                  for p in CRASH_DB.rglob("*") if p.is_file())


def expected_questions(text: str) -> list[str]:
    out: list[str] = []
    for a in det_v2p.elicit(text).ambiguities:     # popup.js shows each question text once
        if a.question not in out:
            out.append(a.question)
    return out


class Smoke:
    def __init__(self, args):
        self.args = args
        self.work = Path(args.work).resolve()
        self.log = Log(Path(args.log).resolve())
        self.steps: dict[str, dict] = {}
        self.observations: list[dict] = []

    # ---- bookkeeping ---------------------------------------------------------------------------
    def step(self, n: str, outcome: str, **evidence) -> None:
        self.steps[n] = {"outcome": outcome, **evidence}
        self.log("step", step=n, outcome=outcome, evidence=evidence)
        print(f"step {n}: {outcome}  {json.dumps(evidence, ensure_ascii=False)[:600]}", flush=True)

    def observe(self, name: str, **data) -> None:
        self.observations.append({"name": name, **data})
        self.log("observation", name=name, data=data)
        print(f"observation {name}: {json.dumps(data, ensure_ascii=False)[:600]}", flush=True)

    # ---- setup ---------------------------------------------------------------------------------
    def prepare(self) -> None:
        self.crash_db_before = crash_db()
        stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
        self.run_dir = self.work / f"smoke-{stamp}"
        self.run_dir.mkdir(parents=True)
        zpath = self.run_dir / extension_package.package_name()
        digest = extension_package.build(zpath)
        self.unpacked = self.run_dir / "unpacked"
        with zipfile.ZipFile(zpath) as z:
            z.extractall(self.unpacked)
        self.log("package", zip=str(zpath), sha256=digest, files=sorted(os.listdir(self.unpacked)))
        site = self.run_dir / "site"
        site.mkdir()
        page = (ROOT / "extension" / "test_page.html").read_text(encoding="utf-8")
        page = page.replace("<body>", '<body>\n<form id="chat" action="/sent" method="post">', 1)
        page = page.replace("</body>", '<button id="send" type="submit">Send</button>\n</form>\n'
                                       '<ol id="sent"></ol>\n' + INSTRUMENT + "\n</body>", 1)
        (site / "tbs_fixture.html").write_text(page, encoding="utf-8")
        self.site = site
        self.profile = self.run_dir / "chrome-profile"
        chrome_args = [self.args.chrome, f"--user-data-dir={self.profile}", "--no-first-run",
                       "--no-default-browser-check", "--remote-debugging-pipe",
                       "--enable-unsafe-extension-debugging", "--use-mock-keychain", "--password-store=basic",
                       "--disable-sync", "--disable-background-networking", "--disable-component-update",
                       "--disable-default-apps", "--disable-search-engine-choice-screen",
                       "--disable-client-side-phishing-detection", "--no-pings", "--metrics-recording-only",
                       # Chrome on macOS keeps its crash database in the default folder whatever
                       # --user-data-dir says, and uploads reports when the machine's Chrome has
                       # crash reporting on (it did, once, in this cycle's run 3). These two flags
                       # ask Chrome not to start crash reporting; the run also checks that folder.
                       "--disable-breakpad", "--disable-crash-reporter",
                       "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1", "--window-size=1100,850"]
        if not self.args.headed:
            chrome_args.append("--headless=new")
        chrome_args.append("about:blank")
        self.log("launch", args=chrome_args, mode="headed" if self.args.headed else "headless=new")
        r1, w1 = os.pipe()        # Chrome reads fd 3
        r2, w2 = os.pipe()        # Chrome writes fd 4

        def fds():
            os.dup2(r1, 3)
            os.dup2(w2, 4)
        self.chrome_err = open(self.run_dir / "chrome_stderr.txt", "w")
        self.proc = subprocess.Popen(chrome_args, pass_fds=(3, 4), preexec_fn=fds, start_new_session=True,
                                     stdin=subprocess.DEVNULL, stdout=self.chrome_err, stderr=subprocess.STDOUT)
        os.close(r1)
        os.close(w2)
        self.cdp = CDP(w1, r2, self.log)
        self.b = Browser(self.cdp)
        v = self.cdp.send("Browser.getVersion")
        self.observe("browser", product=v.get("product"), protocol=v.get("protocolVersion"),
                     userAgent=v.get("userAgent"), mode="headed" if self.args.headed else "headless=new")
        self.cdp.send("Target.setDiscoverTargets", {"discover": True})
        self.cdp.send("Target.setAutoAttach", {"autoAttach": True, "waitForDebuggerOnStart": True, "flatten": True})
        # The local fixture server starts after Chrome is forked, so no thread runs at fork time.
        self.requests: list[str] = []
        handler = functools.partial(Handler, directory=str(self.site), requests=self.requests)
        self.server = LocalServer(("127.0.0.1", 0), handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.port = self.server.server_address[1]
        self.fixture = f"http://127.0.0.1:{self.port}/tbs_fixture.html"
        self.log("server", url=self.fixture)

    def shutdown(self) -> None:
        try:
            self.cdp.send("Browser.close", timeout=5)
        except Exception as e:  # noqa: BLE001
            self.log("note", text=f"Browser.close: {e}")
        try:
            self.proc.wait(10)
        except subprocess.TimeoutExpired:
            pass
        for sig in (signal.SIGTERM, signal.SIGKILL):
            try:
                os.killpg(self.proc.pid, sig)
            except (ProcessLookupError, PermissionError):
                break
            time.sleep(1)
        if hasattr(self, "server"):
            self.server.shutdown()
            self.server.server_close()
        time.sleep(1)
        left = subprocess.run(["pgrep", "-f", str(self.profile)], capture_output=True, text=True).stdout.split()
        self.observe("crash database (read-only listing)", unchanged=crash_db() == self.crash_db_before,
                     before=self.crash_db_before, after=crash_db())
        self.observe("cleanup", chrome_exit=self.proc.poll(), leftover_chrome_pids=left,
                     server_requests=list(getattr(self, "requests", [])))

    # ---- fixture helpers -----------------------------------------------------------------------
    def events(self, sid: str, since: int = 0) -> list[dict]:
        return self.b.ev(sid, f"window.__tbs.events.slice({since})")

    def n_events(self, sid: str) -> int:
        return self.b.ev(sid, "window.__tbs.events.length")

    def page_requests(self, sid: str, since: int) -> list[str]:
        return [e["params"]["request"]["url"] for e in self.cdp.events[since:]
                if e.get("method") == "Network.requestWillBeSent" and e.get("sessionId") == sid]

    def boxes(self, sid: str) -> dict:
        return self.b.ev(sid, "({plain: document.getElementById('plain').value,"
                              " rich: document.getElementById('rich').innerText,"
                              " active: document.activeElement && (document.activeElement.id || document.activeElement.tagName),"
                              " sent: window.__tbs.sent})")

    def type_into(self, sid: str, box: str, text: str) -> None:
        """Empty the box (driver preparation), click into it, and type with Input.insertText."""
        self.b.ev(sid, f"(() => {{ const e = document.getElementById('{box}');"
                       f" if (e.tagName === 'TEXTAREA') e.value = ''; else e.textContent = ''; }})()")
        self.b.click(sid, f"#{box}")
        self.b.type_text(sid, text)

    def control_run(self, label: str) -> dict:
        """The no-extension behaviour: a fresh fixture, type a message, click Send."""
        tid, sid = self.b.open_tab(self.next_fixture())
        self.type_into(sid, "plain", CONTROL)
        before_send = self.boxes(sid)
        self.b.click(sid, "#send")
        wait_for(lambda: self.boxes(sid)["sent"], 5)
        after = self.boxes(sid)
        evs = [e["type"] for e in self.events(sid) if e["type"] != "resource"]
        self.cdp.send("Target.closeTarget", {"targetId": tid})
        out = {"label": label, "typed_value": before_send["plain"], "sent": after["sent"], "event_types": evs}
        self.log("control", **out)
        return out

    # ---- popup helpers -------------------------------------------------------------------------
    def next_fixture(self) -> str:
        self.n_fixture = getattr(self, "n_fixture", 0) + 1
        return f"{self.fixture}?tab={self.n_fixture}"

    def reload(self, sid: str) -> None:
        self.b.ev(sid, "window.__reloading = true")
        self.cdp.send("Page.reload", {}, sid)
        if not wait_for(lambda: self.b.ev(sid, "!window.__reloading && document.readyState === 'complete'"
                                               " && !!window.__tbs"), 15):
            raise CDPError("fixture did not reload")

    def tab_target(self, page_tid: str) -> str:
        """Extensions.triggerAction wants the tab target (the page's container), not the page."""
        url = self.b.url_of(page_tid)
        tabs = [t for t in self.cdp.send("Target.getTargets", {"filter": [{"type": "tab"}]})["targetInfos"]
                if t["url"] == url]
        if len(tabs) != 1:
            raise CDPError(f"page {page_tid} ({url}) maps to {len(tabs)} tab targets")
        return tabs[0]["targetId"]

    def popup_url(self) -> str:
        return f"chrome-extension://{self.ext_id}/popup.html"

    def close_popups(self) -> None:
        """Close any open popup first: invoking the action while its popup is open closes it."""
        for t in self.cdp.send("Target.getTargets")["targetInfos"]:
            if t["url"] == self.popup_url() and t["type"] == "page" and t["targetId"] not in self.b.tabs:
                try:
                    self.cdp.send("Target.closeTarget", {"targetId": t["targetId"]}, timeout=5)
                except CDPError as e:
                    self.log("note", text=f"closeTarget popup: {e}")
        wait_for(lambda: not [t for t in self.cdp.send("Target.getTargets")["targetInfos"]
                              if t["url"] == self.popup_url() and t["targetId"] not in self.b.tabs], 5)

    def trigger_popup(self, fixture_tid: str) -> tuple[str, str]:
        self.close_popups()
        known = {t["targetId"] for t in self.cdp.send("Target.getTargets")["targetInfos"]}
        self.cdp.send("Target.activateTarget", {"targetId": fixture_tid})
        self.cdp.send("Extensions.triggerAction", {"id": self.ext_id, "targetId": self.tab_target(fixture_tid)})
        t = self.b.find_target(lambda t: t["url"] == self.popup_url() and t["targetId"] not in known, 10)
        if not t:
            raise CDPError("no popup target appeared after Extensions.triggerAction")
        sid = self.b.session_for(t["targetId"])
        self.b.wait_loaded(sid, self.popup_url())
        wait_for(lambda: self.b.ev(sid, "document.getElementById('elicit-note').textContent.length > 0"), 5)
        return t["targetId"], sid

    def press(self, sid: str, sel: str, done_js: str, timeout: float = 5) -> str:
        """Click a popup button with a real mouse event; if that has no effect, say so and use DOM click()."""
        before = self.b.ev(sid, "document.getElementById('status').textContent")
        self.b.ev(sid, "document.getElementById('status').textContent = ''")
        try:
            self.b.click(sid, sel)
            if wait_for(lambda: self.b.ev(sid, done_js), timeout):
                return "mouse"
        except CDPError as e:
            self.log("note", text=f"mouse click on {sel} failed: {e}")
        self.b.ev(sid, f"document.querySelector({json.dumps(sel)}).click()")
        wait_for(lambda: self.b.ev(sid, done_js), timeout)
        self.log("note", text=f"used DOM click() for {sel}; status before was {before!r}")
        return "dom-click()"

    def popup_state(self, sid: str) -> dict:
        return self.b.ev(sid, "({status: document.getElementById('status').textContent,"
                              " questions: [...document.querySelectorAll('#questions li label')].map(l => l.textContent),"
                              " insertHidden: document.getElementById('insert-answers').hidden})")

    # ---- the steps -----------------------------------------------------------------------------
    def run(self) -> None:
        self.prepare()
        net_mark = len(self.cdp.events)
        self.control_before = self.control_run("before the extension is installed")

        # Step 1: load the unpacked package; read its state on chrome://extensions.
        try:
            _, xsid = self.b.open_tab("chrome://extensions/")
            self.xsid = xsid
            self.b.ev(xsid, "new Promise(r => chrome.developerPrivate.updateProfileConfiguration("
                            "{inDeveloperMode: true}, r))", await_promise=True)
            self.ext_id = self.cdp.send("Extensions.loadUnpacked", {"path": str(self.unpacked)})["id"]
            info = self.ext_info()
            listed = self.cdp.send("Extensions.getExtensions").get("extensions", [])
            # developerPrivate reports runtimeHostPermissions as an object even with no hosts:
            # no host access means its host list is empty and hasAllHosts is false.
            hosts = (info.get("permissions") or {}).get("runtimeHostPermissions") or {}
            ok = (info.get("state") == "ENABLED" and not info.get("manifestErrors")
                  and not info.get("runtimeErrors") and not info.get("installWarnings")
                  and hosts.get("hosts", []) == [] and hosts.get("hasAllHosts") is not True)
            self.step("1 load", "PASS" if ok else "FAIL", id=self.ext_id, state=info.get("state"),
                      location=info.get("location"), manifestErrors=info.get("manifestErrors"),
                      runtimeErrors=info.get("runtimeErrors"), installWarnings=info.get("installWarnings"),
                      permissions=info.get("permissions"), commands=info.get("commands"),
                      getExtensions=[{k: e.get(k) for k in ("id", "name", "version", "path", "enabled")}
                                     for e in listed],
                      route="Extensions.loadUnpacked over the pipe (not the Load unpacked file dialog); "
                            "Developer mode turned on through chrome.developerPrivate on chrome://extensions")
        except Exception as e:  # noqa: BLE001
            self.step("1 load", "FAIL", error=repr(e), trace=traceback.format_exc()[-1500:])
            return

        # Step 2: the fixture.
        try:
            ftid, fsid = self.b.open_tab(self.next_fixture())
            initial = self.boxes(fsid)
            self.step("2 open fixture", "PASS" if "budget we agreed" in initial["plain"] else "FAIL",
                      url=self.b.url_of(ftid), initial=initial,
                      note="instrumented copy of extension/test_page.html served from 127.0.0.1 only")
        except Exception as e:  # noqa: BLE001
            self.step("2 open fixture", "FAIL", error=repr(e))
            return

        # Step 3: enter an example message.
        self.type_into(fsid, "plain", EXAMPLE)
        typed = self.boxes(fsid)
        self.step("3 enter message", "PASS" if typed["plain"] == EXAMPLE and typed["active"] == "plain" else "FAIL",
                  value=typed["plain"], focused=typed["active"],
                  route="mouse click into the textarea, then Input.insertText")
        mark_events, mark_net = self.n_events(fsid), len(self.cdp.events)

        # Step 4: invoke the extension's action; check the request offline; add an answer.
        s4: dict = {"route": "Extensions.triggerAction (runs the extension's default action for the fixture tab)"}
        try:
            ptid, psid = self.trigger_popup(ftid)
            s4["popup_target"] = self.popup_url()
            s4["elicit_click"] = self.press(psid, "#elicit", "document.getElementById('status').textContent.length > 0")
            st = self.popup_state(psid)
            s4["popup_after_check"] = st
            page_after_read = self.boxes(fsid)
            want = expected_questions(EXAMPLE)
            preview_ok = st["questions"] == want and page_after_read["plain"] == EXAMPLE
            # Answer the "faster" question only, then add the answers to the message.
            idx = next((i for i, q in enumerate(st["questions"]) if q.startswith('"faster"')), None)
            if idx is not None:
                self.b.click(psid, f"#questions li:nth-child({idx + 1}) input")
                self.b.type_text(psid, ANSWER)
            s4["insert_click"] = self.press(psid, "#insert-answers",
                                            "document.getElementById('status').textContent.length > 0")
            st2 = self.popup_state(psid)
            after_insert = self.boxes(fsid)
            want_text = EXAMPLE + "\n\nClarifications:\n- \"faster\": " + ANSWER
            inserted_ok = after_insert["plain"] == want_text and st2["status"] == "Added. Read it over, then send."
            self.step("4 invoke", "PASS" if st["status"] and after_insert["plain"] != EXAMPLE else "FAIL", **s4,
                      status_after_insert=st2["status"])
            self.step("5 preview correct", "PASS" if preview_ok and inserted_ok else "FAIL",
                      popup_questions=st["questions"], python_det_v2p_questions=want,
                      page_unchanged_by_check=page_after_read["plain"] == EXAMPLE,
                      textarea_after_insert=after_insert["plain"], expected_textarea=want_text,
                      status_after_insert=st2["status"])
            # Step 6: nothing was sent; the user's own Send still works.
            new_events = self.events(fsid, mark_events)
            bad = [e for e in new_events if e["type"] in ("submit", "beforeunload")
                   or e["type"].endswith(":Enter") or e["type"].startswith("net:")
                   or (e["type"] == "resource" and "tbs_fixture" not in e.get("name", ""))]
            page_net = self.page_requests(fsid, mark_net)
            popup_net = [u for u in self.page_requests(psid, 0) if not u.startswith(f"chrome-extension://{self.ext_id}/")]
            popup_ext_loads = [u for u in self.page_requests(psid, 0) if u.startswith(f"chrome-extension://{self.ext_id}/")]
            unsent = self.boxes(fsid)
            self.b.click(fsid, "#send")
            wait_for(lambda: self.boxes(fsid)["sent"], 5)
            sent = self.boxes(fsid)["sent"]
            ok6 = (not bad and not page_net and not popup_net and unsent["sent"] == []
                   and len(sent) == 1 and sent[0]["plain"] == want_text)
            self.step("6 user keeps control of sending", "PASS" if ok6 else "FAIL",
                      fixture_events_during_extension=[e["type"] + ":" + str(e.get("target", "")) + ":" +
                                                       str(e.get("isTrusted")) for e in new_events],
                      forbidden_events=bad, fixture_network_requests=page_net,
                      popup_non_extension_requests=popup_net, popup_own_file_loads=popup_ext_loads,
                      sent_before_user_click=unsent["sent"], sent_after_user_click=sent)
        except Exception as e:  # noqa: BLE001
            for n in ("4 invoke", "5 preview correct", "6 user keeps control of sending"):
                if n not in self.steps:
                    self.step(n, "UNKNOWN", error=repr(e), trace=traceback.format_exc()[-1500:], **s4)

        self.more_paths(ftid, fsid)
        self.checklist_items(ftid, fsid)
        self.route_probes()
        self.step7()

    def ext_info(self) -> dict:
        info = self.b.ev(self.xsid, "new Promise(r => chrome.developerPrivate.getExtensionInfo(%s, r))"
                         % json.dumps(self.ext_id), await_promise=True) or {}
        info.pop("iconUrl", None)
        return info

    def more_paths(self, ftid: str, fsid: str) -> None:
        """INSTALL.md items 3, 4 and 9: the contenteditable box, no focus, pasted text."""
        try:
            self.reload(fsid)
            self.type_into(fsid, "rich", EXAMPLE_RICH)
            _, psid = self.trigger_popup(ftid)
            how = self.press(psid, "#clarify", "document.getElementById('status').textContent.length > 0")
            st = self.popup_state(psid)
            box = self.boxes(fsid)
            instr = extension_export.data()["clarify"]["instruction"]
            ok = (st["status"] == "Added. Read it over, then send." and box["rich"].startswith(EXAMPLE_RICH)
                  and box["rich"].rstrip().endswith(instr.splitlines()[-1])
                  and all(line in box["rich"] for line in instr.splitlines()))
            self.observe("contenteditable + clarify first", result="PASS" if ok else "FAIL", click=how,
                         status=st["status"], rich_innerText=box["rich"],
                         rich_innerHTML=self.b.ev(fsid, "document.getElementById('rich').innerHTML"),
                         sent=box["sent"])
        except Exception as e:  # noqa: BLE001
            self.observe("contenteditable + clarify first", result="UNKNOWN", error=repr(e))
        try:
            self.reload(fsid)
            self.b.click(fsid, "h1")            # the page background: nothing editable has focus
            before = self.boxes(fsid)
            _, psid = self.trigger_popup(ftid)
            self.press(psid, "#clarify", "document.getElementById('status').textContent.length > 0")
            st = self.popup_state(psid)
            after = self.boxes(fsid)
            ok = st["status"].startswith("No message box has focus") and after == before
            self.observe("no focus", result="PASS" if ok else "FAIL", active=before["active"],
                         status=st["status"], page_unchanged=after == before)
            self.b.ev(psid, "document.querySelector('details').open = true")
            self.b.click(psid, "#pasted")
            self.b.type_text(psid, PASTED)
            self.press(psid, "#elicit-pasted", "document.getElementById('status').textContent.length > 0")
            st = self.popup_state(psid)
            want = expected_questions(PASTED)
            self.observe("pasted text", result="PASS" if st["questions"] == want else "FAIL",
                         popup_questions=st["questions"], python_det_v2p_questions=want, status=st["status"])
        except Exception as e:  # noqa: BLE001
            self.observe("no focus / pasted text", result="UNKNOWN", error=repr(e))

    def fresh_popup(self, ftid: str, fsid: str, box: str | None, text: str = "") -> str:
        """Reload the fixture, type into a box (or click the background), invoke the action."""
        self.reload(fsid)
        if box:
            self.type_into(fsid, box, text)
        else:
            self.b.click(fsid, "h1")
        return self.trigger_popup(ftid)[1]

    def checklist_items(self, ftid: str, fsid: str) -> None:
        """The rest of INSTALL.md's owner checklist that the local fixture can answer."""
        done = "document.getElementById('status').textContent.length > 0"
        instr = extension_export.data()["clarify"]["instruction"]
        try:   # item 2: textarea + clarify first
            psid = self.fresh_popup(ftid, fsid, "plain", EXAMPLE)
            self.press(psid, "#clarify", done)
            st, box = self.popup_state(psid), self.boxes(fsid)
            want = EXAMPLE + "\n\n" + instr
            self.observe("item 2 textarea + clarify first",
                         result="PASS" if box["plain"] == want and st["status"].startswith("Added") else "FAIL",
                         status=st["status"], textarea=box["plain"], exact=box["plain"] == want, sent=box["sent"])
        except Exception as e:  # noqa: BLE001
            self.observe("item 2 textarea + clarify first", result="UNKNOWN", error=repr(e))
        try:   # item 8, second part: check the bordered box
            psid = self.fresh_popup(ftid, fsid, "rich", EXAMPLE_RICH)
            self.press(psid, "#elicit", done)
            st, want = self.popup_state(psid), expected_questions(EXAMPLE_RICH)
            unchanged = self.boxes(fsid)["rich"] == EXAMPLE_RICH
            self.observe("item 8 check the contenteditable box",
                         result="PASS" if st["questions"] == want and unchanged else "FAIL",
                         popup_questions=st["questions"], python_det_v2p_questions=want, page_unchanged=unchanged)
            # item 11, second part: every answer empty -> asks for one, page unchanged
            before = self.boxes(fsid)
            self.press(psid, "#insert-answers", done)
            st2, after = self.popup_state(psid), self.boxes(fsid)
            self.observe("item 11 all answers empty",
                         result="PASS" if st2["status"] == "Type at least one answer first." and after == before
                         else "FAIL", status=st2["status"], page_unchanged=after == before)
            # item 9, the other two pasted lines
            self.b.ev(psid, "document.querySelector('details').open = true")
            for text in ("Ship the report as discussed, around 10ish.",
                         "Please send the March sales report to the finance team by Friday 5 pm."):
                self.b.ev(psid, "document.getElementById('pasted').value = ''")
                self.b.click(psid, "#pasted")
                self.b.type_text(psid, text)
                self.press(psid, "#elicit-pasted", done)
                st3, want = self.popup_state(psid), expected_questions(text)
                ok = st3["questions"] == want and (want or st3["status"].startswith("The offline checker found nothing"))
                self.observe("item 9 pasted: " + text, result="PASS" if ok else "FAIL",
                             popup_questions=st3["questions"], python_det_v2p_questions=want, status=st3["status"])
        except Exception as e:  # noqa: BLE001
            self.observe("items 8/9/11", result="UNKNOWN", error=repr(e))

    def route_probes(self) -> None:
        """Other ways to reach the popup, and what each one grants, each on a fresh fixture tab."""
        self.close_popups()
        # (a) The popup page opened as an ordinary tab: its active tab is itself.
        try:
            tid, sid = self.b.open_tab(self.popup_url())
            self.press(sid, "#elicit", "document.getElementById('status').textContent.length > 0")
            self.observe("route: popup.html as a tab", status=self.popup_state(sid)["status"],
                         meaning="the tab's own page is the active tab, so this route cannot read the fixture")
            # (b) chrome.action.openPopup() called from that extension page, into the window of a
            # fresh fixture tab on which the action was never invoked (so no earlier activeTab grant).
            ftid, fsid = self.b.open_tab(self.next_fixture())
            self.type_into(fsid, "plain", EXAMPLE)
            win = self.cdp.send("Browser.getWindowForTarget", {"targetId": ftid})["windowId"]
            known = {t["targetId"] for t in self.cdp.send("Target.getTargets")["targetInfos"]}
            try:
                self.b.ev(sid, f"chrome.action.openPopup({{windowId: {win}}})", await_promise=True)
                t = self.b.find_target(lambda t: t["url"] == self.popup_url() and t["targetId"] not in known, 5)
                if t:
                    psid = self.b.session_for(t["targetId"])
                    self.b.wait_loaded(psid, self.popup_url())
                    self.press(psid, "#elicit", "document.getElementById('status').textContent.length > 0")
                    st = self.popup_state(psid)
                    self.observe("route: chrome.action.openPopup()", opened=True, status=st["status"],
                                 questions=st["questions"], page=self.boxes(fsid)["plain"])
                else:
                    self.observe("route: chrome.action.openPopup()", opened=False)
            except CDPError as e:
                self.observe("route: chrome.action.openPopup()", error=str(e)[:500])
            self.close_popups()
            self.cdp.send("Target.closeTarget", {"targetId": tid})
            self.cdp.send("Target.closeTarget", {"targetId": ftid})
        except Exception as e:  # noqa: BLE001
            self.observe("route probes", error=repr(e))
        # (c) The shortcut as a synthetic key event sent to a fresh fixture page.
        try:
            ftid, fsid = self.b.open_tab(self.next_fixture())
            self.type_into(fsid, "plain", EXAMPLE)
            known = {t["targetId"] for t in self.cdp.send("Target.getTargets")["targetInfos"]}
            for t in ("rawKeyDown", "keyUp"):
                self.cdp.send("Input.dispatchKeyEvent", {"type": t, "key": "Y", "code": "KeyY",
                                                         "windowsVirtualKeyCode": 89, "modifiers": 4 | 8}, fsid)
            t = self.b.find_target(lambda t: t["url"] == self.popup_url() and t["targetId"] not in known, 3)
            self.observe("route: Command+Shift+Y as Input.dispatchKeyEvent", popup_opened=bool(t),
                         meaning="a synthetic page key event; says nothing about a real key press")
            self.close_popups()
            self.cdp.send("Target.closeTarget", {"targetId": ftid})
        except Exception as e:  # noqa: BLE001
            self.observe("route: synthetic shortcut", error=repr(e))

    def step7(self) -> None:
        ev7: dict = {"control_before_install": self.control_before}
        try:
            # Turn it off with chrome://extensions' own toggle (the item card's #enableToggle).
            self.b.ev(self.xsid, "location.reload()")
            time.sleep(1)
            self.b.wait_loaded(self.xsid, "chrome://extensions/")
            toggle = ("document.querySelector('extensions-manager').shadowRoot"
                      ".querySelector('extensions-item-list').shadowRoot"
                      f".querySelector('extensions-item#{self.ext_id}').shadowRoot.querySelector('#enableToggle')")
            found = wait_for(lambda: self.b.ev(self.xsid, f"!!({toggle})"), 10)
            if found:
                self.b.ev(self.xsid, f"{toggle}.click()")
                ev7["disable_route"] = "click() on the item's #enableToggle in chrome://extensions"
            else:
                self.b.ev(self.xsid, "new Promise(r => chrome.management.setEnabled(%s, false, r))"
                          % json.dumps(self.ext_id), await_promise=True)
                ev7["disable_route"] = "chrome.management.setEnabled(id, false) on chrome://extensions"
            state = wait_for(lambda: self.ext_info().get("state") == "DISABLED" and "DISABLED", 10)
            ev7["state_after_toggle"] = state or self.ext_info().get("state")
            ftid, fsid = self.b.open_tab(self.next_fixture())
            self.type_into(fsid, "plain", EXAMPLE)
            # Not called here: Extensions.triggerAction for a disabled extension crashed Chrome 156
            # (SIGSEGV, run 3). The action is gone when the extension is off; checked below instead.
            ev7["getExtensions_when_disabled"] = [{k: e.get(k) for k in ("id", "enabled")} for e in
                                                  self.cdp.send("Extensions.getExtensions").get("extensions", [])]
            dtid = self.cdp.send("Target.createTarget", {"url": self.popup_url()})["targetId"]
            dsid = self.b.session_for(dtid)
            time.sleep(1.5)
            ev7["popup_url_when_disabled"] = self.b.ev(dsid, "[location.href, document.title]")
            self.cdp.send("Target.closeTarget", {"targetId": dtid})
            time.sleep(0.5)
            popups = [t for t in self.cdp.send("Target.getTargets")["targetInfos"]
                      if t["url"].startswith(f"chrome-extension://{self.ext_id}/") and t["type"] == "page"]
            ev7["extension_targets_when_disabled"] = [t["url"] for t in popups]
            ev7["page_when_disabled"] = self.boxes(fsid)
            self.cdp.send("Target.closeTarget", {"targetId": ftid})
            ev7["control_disabled"] = self.control_run("extension disabled")
            # Then uninstall it.
            self.cdp.send("Extensions.uninstall", {"id": self.ext_id})
            listed = [e.get("id") for e in self.cdp.send("Extensions.getExtensions").get("extensions", [])]
            ev7["listed_after_uninstall"] = listed
            tid = self.cdp.send("Target.createTarget", {"url": self.popup_url()})["targetId"]
            sid = self.b.session_for(tid)
            time.sleep(1.5)
            ev7["popup_url_after_uninstall"] = self.b.ev(sid, "[location.href, document.title, "
                                                              "document.body ? document.body.innerText.slice(0, 200) : '']")
            self.cdp.send("Target.closeTarget", {"targetId": tid})
            ev7["control_uninstalled"] = self.control_run("extension uninstalled")
            def sig(c: dict) -> list[str]:
                return [e for e in c["event_types"] if e in ("input", "submit", "click")
                        or e.endswith(":Enter") or e.startswith("net:")]
            ev7["signature_before_install"] = sig(self.control_before)
            same = lambda c: (c["sent"] == self.control_before["sent"]           # noqa: E731
                              and sig(c) == sig(self.control_before))
            ok = (ev7["state_after_toggle"] == "DISABLED" and not ev7["extension_targets_when_disabled"]
                  and not str(ev7["popup_url_when_disabled"][1]).startswith("Think Before Speak")
                  and ev7["page_when_disabled"]["plain"] == EXAMPLE
                  and same(ev7["control_disabled"]) and same(ev7["control_uninstalled"])
                  and self.ext_id not in listed)
            self.step("7 disable restores ordinary behaviour", "PASS" if ok else "FAIL", **ev7)
        except Exception as e:  # noqa: BLE001
            self.step("7 disable restores ordinary behaviour", "UNKNOWN", error=repr(e),
                      trace=traceback.format_exc()[-1500:], **ev7)
        # Side check: a folder holding __pycache__ (what importing a module from extension/ makes).
        try:
            bad = self.run_dir / "with_pycache"
            shutil.copytree(self.unpacked, bad)
            (bad / "__pycache__").mkdir()
            (bad / "__pycache__" / "package.cpython-314.pyc").write_bytes(b"")
            try:
                xid = self.cdp.send("Extensions.loadUnpacked", {"path": str(bad)})["id"]
                self.observe("load unpacked with __pycache__", loaded=True, id=xid)
                self.cdp.send("Extensions.uninstall", {"id": xid})
            except CDPError as e:
                self.observe("load unpacked with __pycache__", loaded=False, error=str(e)[:400])
        except Exception as e:  # noqa: BLE001
            self.observe("load unpacked with __pycache__", error=repr(e))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--work", required=True, help="scratch directory (a fresh run folder is made in it)")
    ap.add_argument("--log", required=True, help="JSONL log to write")
    ap.add_argument("--chrome", default=CHROME)
    ap.add_argument("--headed", action="store_true", help="a visible window instead of --headless=new")
    args = ap.parse_args(argv)
    s = Smoke(args)
    try:
        s.run()
    except Exception as e:  # noqa: BLE001
        s.log("fatal", error=repr(e), trace=traceback.format_exc())
        print("fatal:", repr(e), file=sys.stderr)
    finally:
        if hasattr(s, "proc"):
            s.shutdown()
        summary = {"steps": {k: v["outcome"] for k, v in s.steps.items()},
                   "observations": [{k: v for k, v in o.items() if k in ("name", "result", "opened", "status",
                                                                          "popup_opened", "loaded", "error")}
                                    for o in s.observations]}
        s.log("summary", **summary)
        print(json.dumps(summary, indent=1, ensure_ascii=False))
    return 0 if s.steps and all(v["outcome"] == "PASS" for v in s.steps.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
