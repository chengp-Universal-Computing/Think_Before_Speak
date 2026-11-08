"""Legal input with many facts and several missing facts. Run from a tree root."""
import sys
sys.path.insert(0, ".")
from research.benchmarks import selected_fact_set as S
from tests.test_selected_fact_set import fact, arms
def sfs_with(n_plain, n_missing):
    facts = [fact(f"p{i:03d}", f"Point {i} holds.", f"point {i}", source=[{"document": "d.md", "span": "x"}])
             for i in range(n_plain)]
    facts += [fact(f"m{i:03d}", f"Item {i} is not known.", f"item {i}", status="unknown", role="missing",
                   question=f"What is item {i}?") for i in range(n_missing)]
    return {"schema": "tbs.sfs/0.1", "task_id": "t01", "intent": "Ship the fix.", "facts": facts}
for n_plain, n_missing in ((8, 2), (9, 3), (0, 12), (20, 5), (98, 3)):
    s = sfs_with(n_plain, n_missing)
    assert S.problems(s) == [], S.problems(s)
    out = S.identity(s, *arms(s))
    md_probs = [p for p in out["problems"] if p.startswith("arm D markdown")]
    other = [p for p in out["problems"] if not p.startswith("arm D markdown")]
    print(f"plain {n_plain} missing {n_missing}: identity {out['outcome']}; markdown problems {len(md_probs)} {md_probs[:1]}; other {len(other)} {other[:1]}")
