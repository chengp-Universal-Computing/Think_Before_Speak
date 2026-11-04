"""EXP-0005 data preparation: merge the two authors' texts and stage blind labelling copies.

    python3 -m research.experiments.exp_0005_prepare

Reads the authors' raw files from orchestrator/state/elic_v2_work/ (git-ignored),
validates them, writes research/benchmarks/elicitation_v2/texts.jsonl, and gives each
labeller an isolated directory (orchestrator/state/label_a/, label_b/) holding only
GUIDELINE.md and to_label.jsonl, i.e. the texts without the authors' intent field.
"""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "orchestrator/state/elic_v2_work"
V2 = ROOT / "research/benchmarks/elicitation_v2"
RAW = (("A", WORK / "texts_a.jsonl", [f"x{i:02d}" for i in range(1, 31)]),
       ("B", WORK / "texts_b.jsonl", [f"x{i:02d}" for i in range(31, 61)]))


def main() -> int:
    rows, problems = [], []
    for author, path, ids in RAW:
        got = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
        if sorted(r.get("id") for r in got) != ids:
            problems.append(f"{path.name}: ids are not exactly {ids[0]}..{ids[-1]}")
        for r in got:
            if not str(r.get("text") or "").strip():
                problems.append(f"{r.get('id')}: empty text")
            if r.get("author_intent") not in ("clear", "unclear"):
                problems.append(f"{r.get('id')}: bad author_intent {r.get('author_intent')!r}")
            rows.append({"id": r["id"], "text": r["text"].strip(), "author": author,
                         "author_intent": r.get("author_intent")})
    if problems:
        print(json.dumps({"problems": problems}, indent=2))
        return 2
    rows.sort(key=lambda r: r["id"])
    texts = V2 / "texts.jsonl"
    texts.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    blind = "".join(json.dumps({"id": r["id"], "text": r["text"]}, ensure_ascii=False) + "\n" for r in rows)
    for who in ("a", "b"):
        d = ROOT / "orchestrator/state" / f"label_{who}"
        d.mkdir(parents=True, exist_ok=True)
        (d / "to_label.jsonl").write_text(blind, encoding="utf-8")
        shutil.copyfile(V2 / "GUIDELINE.md", d / "GUIDELINE.md")
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    words = [len(r["text"].split()) for r in rows]
    print(json.dumps({
        "texts": str(texts.relative_to(ROOT)), "items": len(rows), "texts_sha256": sha(texts),
        "guideline_sha256": sha(V2 / "GUIDELINE.md"),
        "author_intent": {k: sum(r["author_intent"] == k for r in rows) for k in ("clear", "unclear")},
        "words_min_median_max": [min(words), sorted(words)[len(words) // 2], max(words)],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
