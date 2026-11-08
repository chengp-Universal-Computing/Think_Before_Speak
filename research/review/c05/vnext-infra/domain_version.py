"""Reviewer scratch: which code points text_problem refuses inside a field, under this Python."""
import json, sys, unicodedata
sys.path.insert(0, "/tmp/claude-501/s08rev-vnext-infra/tree")
from research.benchmarks import selected_fact_set as S
refused = [cp for cp in range(0x110000) if S.text_problem("a" + chr(cp) + "b")]
fold = {}
for cp in range(0x110000):
    ch = chr(cp)
    if not S.text_problem("a" + ch + "b"):
        fold[cp] = S.key_form("k" + ch)
out = sys.argv[1]
json.dump({"python": sys.version.split()[0], "unidata": unicodedata.unidata_version, "refused": refused,
           "fold": {str(k): v for k, v in fold.items()}}, open(out, "w"))
print(sys.version.split()[0], unicodedata.unidata_version, "refused:", len(refused))
