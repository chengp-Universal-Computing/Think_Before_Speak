"""Reviewer (integrity, session 8): mutants of pool.json for the I1 negative controls.

Usage: python3 -I -B pool_mutants.py OLD.json NEW.json OUTDIR
Writes OUTDIR/<name>.json, one per mutant, each derived from NEW.json:
  m1_delete_old_next   - delete the PROPOSED FOR PROMOTION item (an earlier next item)
  m2_edit_old_next     - rewrite that item's text in place
  m3_delete_history    - delete values 0.2's last history step
  m4_status_no_step    - status scored -> rejected without a step
  m5_delete_new_note   - remove the AUDIT-0002 note (== OLD content)
  m6_edit_note_inplace - change the note's "NOT APPROVED" to "APPROVED"
Also prints a textual diff summary of OLD vs NEW (line-level), to show that
only one line changed apart from the comma.
"""
import copy
import difflib
import json
import sys
from pathlib import Path

CID = "render02_values_0_2"


def find(c, cid):
    for x in c["candidates"]:
        if x["id"] == cid:
            return x
    raise SystemExit("no " + cid)


def main(argv):
    old_p, new_p, out = Path(argv[0]), Path(argv[1]), Path(argv[2])
    out.mkdir(parents=True, exist_ok=True)
    old_t = old_p.read_text(encoding="utf-8")
    new_t = new_p.read_text(encoding="utf-8")
    new = json.loads(new_t)
    # textual diff
    ol, nl = old_t.splitlines(), new_t.splitlines()
    sm = difflib.SequenceMatcher(a=ol, b=nl, autojunk=False)
    for op, a1, a2, b1, b2 in sm.get_opcodes():
        if op != "equal":
            print("textdiff", op, "old", a1 + 1, a2, "new", b1 + 1, b2)
            for i in range(a1, a2):
                o = ol[i]
                n = nl[b1 + (i - a1)] if b1 + (i - a1) < b2 else None
                if n is not None and n == o + ",":
                    print("  old line", i + 1, "== new line", b1 + (i - a1) + 1, "minus trailing comma")
                elif n is not None:
                    print("  old line", i + 1, "!= new line", b1 + (i - a1) + 1)
    print("old lines", len(ol), "new lines", len(nl))
    v = find(new, CID)
    idx = [i for i, s in enumerate(v["next"]) if s.startswith("PROPOSED FOR PROMOTION")]
    print("PROPOSED index in next:", idx, "of", len(v["next"]))
    muts = {}
    m = copy.deepcopy(new); x = find(m, CID); del x["next"][idx[0]]; muts["m1_delete_old_next"] = m
    m = copy.deepcopy(new); x = find(m, CID); x["next"][idx[0]] = "PROMOTED (edited in place)"; muts["m2_edit_old_next"] = m
    m = copy.deepcopy(new); x = find(m, CID); x["history"] = x["history"][:-1]; muts["m3_delete_history"] = m
    m = copy.deepcopy(new); x = find(m, CID); x["status"] = "rejected"; muts["m4_status_no_step"] = m
    m = copy.deepcopy(new); x = find(m, CID); x["next"] = x["next"][:-1]; muts["m5_delete_new_note"] = m
    m = copy.deepcopy(new); x = find(m, CID); x["next"][-1] = x["next"][-1].replace("NOT APPROVED", "APPROVED"); muts["m6_edit_note_inplace"] = m
    for name, m in muts.items():
        (out / (name + ".json")).write_text(json.dumps(m, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print("wrote", name)
    # m5 should equal OLD in content
    print("m5 equals OLD content:", muts["m5_delete_new_note"] == json.loads(old_t))


main(sys.argv[1:])
