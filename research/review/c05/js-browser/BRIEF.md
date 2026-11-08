# Review brief: JavaScript and browser evidence (topic `js-browser`)

Read `research/review/c05/BRIEF_COMMON.md` first; it is binding. Topic name for paths: `js-browser`.
Acceptance gates G06 and G07 (taskbook `docs/directives/v3.1-cycle05.md` §6 and §13).
**Final reply due by 07:35Z.**

## Under review (at bf3ad7f)

- `reports/JS_BROWSER_VALIDATION.md`: every factual claim.
- `research/experiments/C05/js/` (scripts and outputs) and `research/experiments/C05/js_node_parity_dde1634.md`.
- `tests/js/`, `extension/`, `tbs/extension_package.py`, `tests/test_extension.py`,
  `tests/test_extension_package.py`.

## Checks

- **J1 Node.** Find the Node.js binary the report used (it may not be on `PATH`), print its version,
  and re-run the parity test as documented in your copy. Result against the report's 415/415.
- **J2 jsc.** Re-run the parity test under the JavaScriptCore shell as documented, if it runs here.
- **J3 The test is meaningful.** Does the parity test compare the JavaScript port's output with the
  Python implementation's, case by case, with real assertions? Negative control: mutate the JS port
  (`extension/det_v2p.js` or wherever the tested code lives) in a separate copy and show the parity
  run fails.
- **J4 Packaging.** Build the extension package as documented; two builds give the same hash; the
  manifest is valid (Manifest V3 fields, permissions no wider than needed); all referenced assets are
  present; nothing extra is packed.
- **J5 Browser smoke.** Read `chrome_smoke.py` and its outputs. Was it a real browser loading the
  unpacked extension and doing the seven steps of taskbook §6? Which steps are approximations (for
  example no physical toolbar click)? Try a re-run only if Chrome is installed and the run needs no
  network (the sandbox blocks network anyway); limit it to 3 minutes; never install anything. If it
  cannot run here, mark it UNKNOWN and say exactly why.
- **J6 Report claims.** Each claim in the report, reproduced, not reproduced, or wrong, including the
  description of the crash-dump incident.
