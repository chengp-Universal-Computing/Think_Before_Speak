"""Print the canonical arms of example() (reviewer scratch). Run: cd TREE && python3 -B this.py"""
import sys, json
sys.path.insert(0, ".")
from research.benchmarks import selected_fact_set as S
from tests.test_selected_fact_set import example, arms
sfs = example()
prose, pj, md = arms(sfs)
print("=== MARKDOWN ===")
print(md, end="")
print("=== PROSE ===")
print(prose, end="")
print("=== JSON keys ===", sorted(json.loads(pj)))
print("digest", S.sfs_digest(sfs))
print("rendered_facts", S.rendered_facts(sfs))
