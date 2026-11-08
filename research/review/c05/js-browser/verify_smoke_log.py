"""J5/J6: check the report's claims about smoke run 5 against the committed JSONL log.
Reviewer script (js-browser, Cycle 05). Reads the clean archive of bf3ad7f only; prints counts,
ids and URLs classes, never page or transcript text beyond short status strings.
"""
import collections
import json
import os
import sys
from pathlib import Path
from urllib.parse import urlsplit

TMP = Path(os.environ.get("TMPDIR", "/tmp/claude-501"))
LOG = TMP / "c05rev-js-browser/tree/research/experiments/C05/js/chrome_smoke_headless.jsonl"


def method(r):
    return r.get("method")


def main():
    rows = [json.loads(line) for line in LOG.open(encoding="utf-8")]
    print("rows", len(rows), "first t", rows[0].get("t"), "last t", rows[-1].get("t"))
    pkg = next(r for r in rows if r["kind"] == "package")
    print("package sha256", pkg["sha256"], "files", pkg["files"])
    launch = next(r for r in rows if r["kind"] == "launch")
    print("launch mode", launch["mode"])
    print("launch flags", [a for a in launch["args"][1:] if a.startswith("--") and "user-data-dir" not in a])
    ev = [r for r in rows if r["kind"] == "event"]
    sends = [r for r in rows if r["kind"] in ("send", "send-auto")]
    req = [r for r in ev if method(r) == "Network.requestWillBeSent"]
    print("Network.requestWillBeSent events", len(req))
    classes = collections.Counter()
    ext_ids = set()
    other = []
    for r in req:
        u = r.get("url") or r.get("params", {}).get("request", {}).get("url", "")
        p = urlsplit(u)
        if p.scheme in ("http", "https", "ws", "wss"):
            cls = f"{p.scheme}://{p.hostname}"
        elif p.scheme == "chrome-extension":
            cls = "chrome-extension://<id>"
            ext_ids.add(p.hostname)
        else:
            cls = p.scheme + ":"
        classes[cls] += 1
        if cls not in ("http://127.0.0.1", "chrome-extension://<id>") and p.scheme != "chrome":
            u = u[:40] + ("..." if len(u) > 40 else "")
            other.append(u[:120])
    print("request URL classes", dict(classes), "extension ids", sorted(ext_ids))
    print("requests outside 127.0.0.1 / chrome: / chrome-extension:", other)
    exc = [r for r in ev if method(r) == "Runtime.exceptionThrown"]
    con = [r for r in ev if method(r) == "Runtime.consoleAPICalled"]
    logs = [r for r in ev if method(r) == "Log.entryAdded"]
    print("Runtime.exceptionThrown", len(exc), "Runtime.consoleAPICalled", len(con), "Log.entryAdded", len(logs))
    for r in logs:
        e = r["params"]["entry"]
        print("  log entry:", e.get("source"), e.get("level"), (e.get("url") or "")[-40:], (e.get("text") or "")[:80])
    # Which protocol methods drove the run (sends only).
    sm = collections.Counter(method(r) for r in sends)
    print("sent methods:", {k: v for k, v in sorted(sm.items()) if k and (k.startswith("Extensions") or k.startswith("Input") or k == "Page.reload")})
    # Order: Extensions.triggerAction relative to the disable click and uninstall.
    order = []
    for i, r in enumerate(rows):
        m = method(r)
        if r["kind"] in ("send", "send-auto") and m in ("Extensions.triggerAction", "Extensions.uninstall", "Extensions.loadUnpacked"):
            order.append((i, m))
        if r["kind"] in ("send", "send-auto") and m == "Runtime.evaluate" and "enableToggle" in r["params"].get("expression", ""):
            order.append((i, "Runtime.evaluate(...#enableToggle...)"))
    print("order of extension actions (row, method):", order)
    toggle_rows = [i for i, m in order if "enableToggle" in m]
    late_trigger = [i for i, m in order if m == "Extensions.triggerAction" and toggle_rows and i > toggle_rows[0]]
    print("triggerAction sent after the disable toggle:", late_trigger)
    steps = {r["step"]: r["outcome"] for r in rows if r["kind"] == "step"}
    print("steps", steps)
    summ = rows[-1] if rows[-1]["kind"] == "summary" else None
    print("summary row present", summ is not None)
    obs = {r["name"]: r["data"] for r in rows if r["kind"] == "observation"}
    cl = obs.get("cleanup", {})
    print("cleanup chrome_exit", cl.get("chrome_exit"), "leftover", cl.get("leftover_chrome_pids"))
    paths = collections.Counter()
    for line in cl.get("server_requests", []):
        if '"GET ' in line:
            path = line.split('"GET ', 1)[1].split(" ", 1)[0]
            paths[path.split("?")[0] + ("?tab=N" if "?tab=" in path else "")] += 1
        elif "code 404" in line:
            paths["(404 note)"] += 1
        else:
            paths["(other) " + line[9:60]] += 1
    print("server request paths", dict(paths))
    cdb = obs.get("crash database (read-only listing)", {})
    print("crash db unchanged", cdb.get("unchanged"))
    print("crash db .dmp before", [x for x in cdb.get("before", []) if ".dmp" in x])
    print("crash db .dmp after ", [x for x in cdb.get("after", []) if ".dmp" in x])
    s1 = next(r for r in rows if r["kind"] == "step" and r["step"] == "1 load")["evidence"]
    print("step1 permissions", json.dumps(s1.get("permissions")))
    print("step1 commands", [(c.get("name"), c.get("keybinding"), c.get("isActive")) for c in s1.get("commands", [])])
    s6 = next(r for r in rows if r["kind"] == "step" and r["step"].startswith("6"))["evidence"]
    print("step6 fixture events during extension", s6.get("fixture_events_during_extension"))
    print("step6 popup own file loads", len(s6.get("popup_own_file_loads", [])))
    ctrl = [r for r in rows if r["kind"] == "control"]
    for r in ctrl:
        d = {k: v for k, v in r.items() if k in ("label", "event_types")}
        trusted = sorted({str(e.get("isTrusted")) for e in r.get("events", [])}) if isinstance(r.get("events"), list) else "n/a"
        print("control", d, "isTrusted values", trusted)
    return 0


if __name__ == "__main__":
    sys.exit(main())
