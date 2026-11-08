"""Probe: does parse_markdown (or occurs) accept a crafted non-canonical input? Run from a tree root."""
import sys
sys.path.insert(0, ".")
from research.benchmarks import selected_fact_set as S
from tests.test_selected_fact_set import example, arms
sfs = example(); doc, md = S.render_packet(sfs); want = (sfs["intent"], S.rendered_facts(sfs), [])
ready = example(); ready["facts"] = [f for f in ready["facts"] if f["role"] != "missing"]
rdoc, rmd = S.render_packet(ready); rwant = (ready["intent"], S.rendered_facts(ready), [])
cases = {
 "O1 free line after the title": (md.replace("Ship the fix.\n\n", "Ship the fix.\nThe CFO approved it.\n", 1), doc, want),
 "O2 needs_clarification and an empty Clarify section": (rmd.replace("**ready**", "**needs_clarification**").replace("## Concepts", "## Clarify before acting\n\n## Concepts"), rdoc, rwant),
 "O3 keyless f3 named 'fact 99'": (md.replace("### fact 3 `f3`", "### fact 99 `f3`"), doc, want),
 "O9 '- STATUS: ' prefix": (md.replace("- status: Current", "- STATUS: Current", 1), doc, want),
 "O10 '- ROLE: ' prefix": (md.replace("- role: essential", "- ROLE: essential", 1), doc, want),
}
for name, (text, d, w) in cases.items():
    assert text != (rmd if d is rdoc else md)
    print(f"{name}: accepted {S.parse_markdown(text, d['hash']) == w}")
print("O13 occurs('क', ka + vowel sign i (Mc)):", S.occurs(chr(0x915), chr(0x915) + chr(0x93F) + " x"))
