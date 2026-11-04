// JavaScript parity check of the extension's offline checker against det_v2p's Python output.
// Sessions cannot run JavaScript, so this runs only where an engine is allowed to, for example
//   node tests/js/det_v2p_parity.js        (Node 22.12 or later reads these files as modules)
//   jsc -m tests/js/det_v2p_parity.js      (macOS JavaScriptCore)
// or through tests/test_det_v2p.py with TBS_JS_ENGINE set. The last line printed is
// "det_v2p parity: N/M equal"; the run passes when N equals M.
import { TBS_DATA } from "../../extension/generated/tbs_data.js";
import { makeChecker } from "../../extension/det_v2p.js";
import { CASES } from "./det_v2p_cases.js";

const log = typeof print === "function" ? print : console.log;
const checker = makeChecker(TBS_DATA.elicit);
let bad = 0;
for (const c of CASES) {
  const r = checker.elicit(c.text);
  const got = JSON.stringify({ sentences: r.sentences, ambiguities: r.ambiguities });
  const want = JSON.stringify(c.expected);
  if (got !== want) {
    bad++;
    if (bad <= 10) log(`DIFF ${c.id}\n  got  ${got}\n  want ${want}`);
  }
}
log(`det_v2p parity: ${CASES.length - bad}/${CASES.length} equal`);
