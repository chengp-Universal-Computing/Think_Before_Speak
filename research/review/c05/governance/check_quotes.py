"""Governance reviewer script (C05, topic governance). Read-only.

Usage: python3 check_quotes.py <tree_at_bf3ad7f> <clone_with_history>

1. Every `> "..." — path:line[-line]` quote in the governance documents is compared
   with the cited lines at bf3ad7f (the archive) and at 85dbf86 (git show in the clone).
   Rules (the documents' own stated rules): whitespace collapsed, `\\"` read as `"`,
   `[…]` splits a quote into pieces that must appear in order inside the cited lines.
   If not found at the cited lines, the whole file is searched to tell line drift from
   non-verbatim text.
2. Every "Verbatim, `path:a-b`:" code block in PIN_PROPOSAL_C05.md is compared line for line.
3. Every (path, sha256) pair on one line of the documents is recomputed at bf3ad7f.
4. D1..D8 sections: the six numbered fields and the founder blank are present.
Prints counts and failing items only (no task text).
"""
import hashlib
import re
import subprocess
import sys
from pathlib import Path

TREE = Path(sys.argv[1])
CLONE = Path(sys.argv[2])
DOCS = [
    "governance/PROTOCOL_D1_D8_REVIEW.md",
    "governance/PIN_PROPOSAL_C05.md",
    "governance/GATES_AND_DATA_INVENTORY.md",
    "research/candidates/AUDIT-0001-linker-v2.md",
]
QUOTE = re.compile(r'^> "(.*)" — (\S+?):(\d+)(?:-(\d+))?\s*$')
ELLIPSIS = "[…]"


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def at_commit(rel: str, rev: str) -> str | None:
    cp = subprocess.run(["git", "show", f"{rev}:{rel}"], cwd=CLONE, capture_output=True, text=True)
    return cp.stdout if cp.returncode == 0 else None


def pieces_in(pieces: list[str], hay: str) -> bool:
    pos = 0
    for p in pieces:
        i = hay.find(p, pos)
        if i < 0:
            return False
        pos = i + len(p)
    return True


def check_quote(q: str, rel: str, a: int, b: int, text: str | None):
    if text is None:
        return "file-missing", None
    lines = text.splitlines()
    cited = norm(" ".join(lines[a - 1:b]))
    qq = q.replace('\\"', '"')
    pieces = [norm(p) for p in qq.split(ELLIPSIS) if norm(p)]
    if pieces_in(pieces, cited):
        return "ok", None
    # search whole file for drift: find first piece's line
    whole = norm(" ".join(lines))
    if pieces_in(pieces, whole):
        first = pieces[0][:40]
        hits = [i + 1 for i, l in enumerate(lines) if first[:25] in norm(l)]
        return "drift", hits[:5]
    return "not-verbatim", None


def main() -> int:
    total = ok85 = okbf = 0
    problems = []
    for doc in DOCS:
        p = TREE / doc
        n_doc = 0
        for ln, line in enumerate(p.read_text().splitlines(), 1):
            m = QUOTE.match(line)
            if not m:
                if line.startswith('> "'):
                    problems.append((doc, ln, "UNPARSED quote line", line[:60]))
                continue
            n_doc += 1
            total += 1
            q, rel, a = m.group(1), m.group(2), int(m.group(3))
            b = int(m.group(4) or a)
            s_bf, d_bf = check_quote(q, rel, a, b, (TREE / rel).read_text() if (TREE / rel).exists() else None)
            s_85, d_85 = check_quote(q, rel, a, b, at_commit(rel, "85dbf86"))
            okbf += s_bf == "ok"
            ok85 += s_85 == "ok"
            if s_bf != "ok" or s_85 != "ok":
                problems.append((doc, ln, f"{rel}:{a}-{b}", f"bf3ad7f={s_bf}{d_bf or ''} 85dbf86={s_85}{d_85 or ''}"))
        print(f"{doc}: {n_doc} quotes")
    print(f"QUOTES total={total} ok_at_bf3ad7f={okbf} ok_at_85dbf86={ok85}")
    for pr in problems:
        print("  QUOTE-PROBLEM", *pr)

    # 2. Verbatim blocks
    pin = (TREE / "governance/PIN_PROPOSAL_C05.md").read_text().splitlines()
    vb = re.compile(r"^Verbatim, `(\S+?):(\d+)-(\d+)`:")
    for i, line in enumerate(pin):
        m = vb.match(line)
        if not m:
            continue
        rel, a, b = m.group(1), int(m.group(2)), int(m.group(3))
        assert pin[i + 1].startswith("```")
        j = i + 2
        block = []
        while not pin[j].startswith("```"):
            block.append(pin[j])
            j += 1
        for rev in ("bf3ad7f", "85dbf86"):
            src = (TREE / rel).read_text() if rev == "bf3ad7f" else at_commit(rel, rev)
            cited = src.splitlines()[a - 1:b]
            same = cited == block
            # also: is the block a contiguous run anywhere in the file?
            sl = src.splitlines()
            where = [k + 1 for k in range(len(sl) - len(block) + 1) if sl[k:k + len(block)] == block]
            print(f"VERBATIM {rel}:{a}-{b} at {rev}: cited_lines_equal={same} block_lines={len(block)} cited_lines={len(cited)} found_at_line={where}")

    # 3. hashes
    pair = re.compile(r"`([\w./\-]+\.[\w]+)`[^`|]*?(?:\|[^`|]*)?`([0-9a-f]{64})`")
    pair2 = re.compile(r"`([\w./\-]+\.\w+)`, sha256 `([0-9a-f]{64})`")
    seen = 0
    bad = []
    for doc in DOCS:
        for ln, line in enumerate((TREE / doc).read_text().splitlines(), 1):
            found = pair.findall(line) + pair2.findall(line)
            for rel, sha in set(found):
                f = TREE / rel
                if not f.exists():
                    bad.append((doc, ln, rel, "missing at bf3ad7f"))
                    continue
                seen += 1
                have = hashlib.sha256(f.read_bytes()).hexdigest()
                if have != sha:
                    bad.append((doc, ln, rel, f"doc={sha[:12]} bf3ad7f={have[:12]}"))
    print(f"HASHES checked={seen} mismatches={len(bad)}")
    for x in bad:
        print("  HASH-PROBLEM", *x)

    # 4. D1..D8 structure
    d = (TREE / "governance/PROTOCOL_D1_D8_REVIEW.md").read_text()
    secs = re.split(r"^## (D[1-8])\. ", d, flags=re.M)
    found = {}
    for k in range(1, len(secs), 2):
        body = secs[k + 1].split("\n## ")[0]
        fields = [bool(re.search(rf"^\*\*{n}\. {name}", body, re.M)) for n, name in
                  [(1, "Original wording"), (2, "Practical meaning"), (3, "Alternatives"),
                   (4, "Compatibility impact"), (5, "Risks"), (6, "Recommendation")]]
        blank = "Founder decision: ___  Date: ___" in body
        approved = re.findall(r"\b(approved|APPROVED|decided by the founder)\b", body)
        found[secs[k]] = (fields, blank, approved)
    for key in [f"D{i}" for i in range(1, 9)]:
        if key not in found:
            print(f"STRUCT {key}: MISSING SECTION")
            continue
        f, blank, appr = found[key]
        print(f"STRUCT {key}: six_fields={all(f)} {f} founder_blank={blank} approved_words={appr}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
