# JavaScript parity test under Node.js, first run (Cycle 05)

**What ran:** `tests/js/det_v2p_parity.js`, the extension's offline checker (`extension/det_v2p.js`)
against the Python `det_v2p` outputs stored in `tests/js/det_v2p_cases.js`. Before this, no
session had run any of the project's JavaScript (final report, Limitations: "No JavaScript has
run").

**Runtime.** Node.js was not installed on the machine (`command -v node` printed nothing; no npm,
deno, bun or Homebrew). The official Node.js v24.22.2 build for macOS x64
(`node-v24.22.2-darwin-x64.tar.gz`, Active LTS line "Krypton") was downloaded from
`https://nodejs.org/dist/v24.22.2/` into the session's temporary scratch directory, not installed
system-wide. Its sha256 was checked against the `SHASUMS256.txt` published beside it:
`shasum -a 256 -c` printed `node-v24.22.2-darwin-x64.tar.gz: OK`. That check guards against a
corrupted download, not a compromised origin: the GPG signature of `SHASUMS256.txt` was not
verified (no `gpg` on the machine). Machine: macOS 15.8.1 (24H32), x86_64.

**Command and output**, verbatim, run at 2026-11-06T04:40:22Z in `/Users/user/Think_Before_Speak`
at `dde1634e4fcc475633b67e9d1c84547c909153c1`, clean tree (`$NODE` is the absolute path of the
downloaded `bin/node`):

```console
$ $NODE --version
v24.22.2
$ shasum -a 256 tests/js/det_v2p_parity.js tests/js/det_v2p_cases.js extension/det_v2p.js extension/generated/tbs_data.js
2829a0f2e7746cc8b24f02137e058a6e1c7e5d5444aac755ff33ca8f2f8f298b  tests/js/det_v2p_parity.js
90698ff0cb1bf9c441db9e36d06c98326f9d6af78db1b2e4091c957cd11f3367  tests/js/det_v2p_cases.js
ad7532780668cfd92192beefc5563149a299e6ae0c66e51efc4d59e6a01863ea  extension/det_v2p.js
0af76edf7f2d4a8f05dfc12b6990ed9e32d43c8d00bee557db049380393cc596  extension/generated/tbs_data.js
$ $NODE tests/js/det_v2p_parity.js
det_v2p parity: 415/415 equal
node_exit=0
```

**Reading.** All 415 stored cases give the same sentences and ambiguities in JavaScript as in
Python. This is a Node.js (V8) run of the checker module only. It says nothing about the popup,
the extension's install, or any browser: see `reports/JS_BROWSER_VALIDATION.md`.
