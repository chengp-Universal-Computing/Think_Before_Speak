"""EXP-0026: does the portable port det_v2p give exactly det_v2's output?

Deterministic, no model calls. Compares sentences and ambiguities (kind, span, sentence index,
question) of ``tbs.candidates.elicitation_det_v2`` (the control) and ``elicitation_det_v2p`` on:

1. every committed elicitation benchmark text (texts only; no gold is read);
2. the hand-written shared cases in ``CASES`` (also exported for the JavaScript parity runner);
3. seeded random ASCII texts built from the rules' own vocabularies, which reach the backtracking
   corners of det_v2's regexes far more often than real requests do.

    python3 -m research.experiments.exp_0026_det_v2p_parity [--random N] [--seed S] [--out FILE]
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

from tbs.candidates import elicitation_det_v2 as v2
from tbs.candidates import elicitation_det_v2p as v2p
from tbs.elicitation import split_sentences

ROOT = Path(__file__).resolve().parents[2]
SOURCES = ["research/benchmarks/data/elicitation_v1.jsonl",
           "research/benchmarks/data/elicitation_holdout_v1.jsonl",
           "research/benchmarks/elicitation_v2/texts.jsonl",
           "research/benchmarks/elicitation_v3/texts.jsonl"]

#: Shared cases: each line exercises one rule or one corner of a rule's backtracking.
CASES = [
    "Make it faster.",
    "Can you fix it?",
    "It would be great if the page loaded in under 2 seconds.",
    "This keeps failing when I deploy.",
    "This is wrong for empty lists:",
    "Use the cap Denise gave us for the rollout.",
    "Apply the format they usually like to the report.",
    "Send the deck the client asked for by Friday.",
    "Do what Dmitri suggested, as discussed.",
    "Whatever we agreed on last week still holds.",
    "Use the template Anna Lee shared, and the numbers our team approved.",
    "Use the same settings as last time.",
    "Per our call, ship the usual build.",
    "We used last year's budget plan.",
    "Stay within the budget and before the audit deadline.",
    "Stay within the budget of 5000 USD.",
    "Raise the rate limit and update the budget.",
    "Keep the release window short.",
    "Fill in {{name}} and [DATE] and [client name] and <owner>.",
    "Call GET /users/<id> and read a[i] and [] and <div> and [link](x).",
    "Retry N times, wait X days, and charge $XX for X% of users. TODO: TBD ???",
    "Ask the PMO and the QBR team about the FRB numbers.",
    "SELECT ID FROM USERS WHERE FLAG IS NULL",
    "The SLA (service level agreement) and the KPIs are fine, but the ZQX matters.",
    "The ZQXs (zebra queue exchanges) need review.",
    "Make the page more robust and keep it snappy.",
    "The tests dropped significantly after the merge.",
    "Back up the database regularly, around 10ish or so.",
    "Make it 2x faster and less than 200 ms slower.",
    "It should be fast enough for 10k users and small enough to fit.",
    "Polish the landing page.",
    "Speed up the build so it is fast enough.",
    "Do it somewhere sensible, and so on, etc.",
    "Make the `fast` flag faster and leave `TODO` alone.",
    "Rename `<id>` to `[key]` in the docs.",
    "they need it before the launch.",
    "That was the plan.",
    "Fix this endpoint before Monday.",
    "Update the docs.\n\n- Make it cleaner.\n* Ship it!",
    "Is it done?  Yes. Ship it!Now.",
    "Ask finance management what change management decided on.",
    "Use the numbers that the vendor already sent over.",
    "Use the approach that, honestly, we discussed.",
    "Use the cap's value that we picked.",
    "Use the cap-like value we picked.",
    "Take the thing I said and the stuff he wanted.",
    "The plan Bob Smith likes is the one Carol approved.",
    "Wait until the deploy window, the deployment window and the time frame.",
    "Keep their cut-off and its threshold, not the memory limit.",
    "Stay on budget and over budget, but not under budgeted.",
    "Use the old-ish layout with a 5-ish column grid and an English title.",
    "Deliver the FOO-BAR and the ABCDEFG and the ABC/DEF.",
]

#: Texts outside ASCII. det_v2p follows Python's Unicode \w, \d, isalpha and isupper, so these
#: should match det_v2 except where it maps a Unicode space to " " (the first case).
NON_ASCII = [
    "Make it faster please.",
    "Use the café budget.",
    "ÉQUIPE ABC review.",
    "Ship it \U0001F680 before the deadline.",
    "Fill in {{\U0001F680 name}} and wait ٣ days for the cap.",
    "Été is the plan José approved, and the plan that Zoë wanted.",
    "É enough? Make it rápido enough.",
    "É this is wrong.",
    "Keep the déjà-vu-ish look and the 10:30ish slot.",
    "İt is the TODO list.",
    "\U00031350TBD now.",          # a letter since Unicode 15, so no word boundary before TBD
]


def load_texts() -> list[tuple[str, str]]:
    out = []
    for rel in SOURCES:
        for line in (ROOT / rel).read_text(encoding="utf-8").splitlines():
            if line.strip():
                rec = json.loads(line)
                out.append((f"{rel}:{rec['id']}", rec["text"]))
    return out


_PIECES = None


def _pieces() -> list[str]:
    global _PIECES
    if _PIECES is None:
        words = set()
        for k, vals in v2p.RULES["sets"].items():
            words.update(vals)
        for vals in v2p.RULES["lists"].values():
            words.update(vals)
        d, lim = v2p.RULES["decision"], v2p.RULES["limit"]
        for vals in (d["determiners"], d["stop"], d["actors"], d["adverbs"], d["verbs"],
                     v2p.RULES["context"], lim["determiners"], lim["nouns"], lim["budget"],
                     v2p.RULES["placeholder"]["markers"], v2p.RULES["placeholder"]["units"]):
            words.update(vals)
        words.update(["Denise", "Anna Lee", "Bob", "API", "ZQX", "ZQXs", "ABCDEFG", "N", "X", "X%",
                      "$XX", "10", "5.3", "2x", "10k", "-ish", "ish", "10:30ish", "cap's", "cap-like",
                      "it's", "don't", "the", "a", "and", "(", ")", "(ZQX)", "[DATE]", "[x]", "<id>",
                      "{{name}}", "???", "`code`", "`", ".", ",", "?", "!", ":", "-", "*", "'",
                      "/", "\n", "\n\n", "  ", "\t", "SELECT", "FROM", "NOT", "TODO", "TBDs"])
        _PIECES = sorted(words)
    return _PIECES


def random_text(rng: random.Random) -> str:
    pieces = _pieces()
    n = rng.randint(3, 24)
    out = []
    for _ in range(n):
        p = rng.choice(pieces)
        if rng.random() < 0.15:
            p = p.capitalize() if rng.random() < 0.5 else p.upper()
        out.append(p)
        out.append(rng.choice([" ", " ", " ", "", ", ", ". ", "\n", "  "]))
    return "".join(out)


_FILL = ["cap", "plan", "new", "old-style", "cap's", "it's", "as-is", "like", "the", "these", "Q3",
         "two", "x,", "ask", "thereof", "which", "big_one", "café"]
_TAILS = ["", ".", "s", "d", " on", " to", "-", "ly", ",", " us", "?", "'s", "_x"]


def _clause(rng: random.Random) -> str:
    """One clause shaped like a rule's pattern, with perturbations at its boundaries."""
    d, lim, sets = v2p.RULES["decision"], v2p.RULES["limit"], v2p.RULES["sets"]
    kind = rng.randrange(4)
    if kind == 0:
        parts = [rng.choice(d["determiners"] + ["The", "a"])]
        parts += [rng.choice(_FILL) for _ in range(rng.randint(0, 5))]
        parts.append(rng.choice(d["actors"] + ["Denise", "Anna Lee", "Bob Smith", "Carol", "IBM", "Mc"]))
        if rng.random() < 0.4:
            parts.append(rng.choice(d["adverbs"]))
        parts.append(rng.choice(d["verbs"]) + rng.choice(_TAILS))
    elif kind == 1:
        parts = [rng.choice(lim["determiners"] + ["The", "a", "stay"])]
        parts += [rng.choice(_FILL) for _ in range(rng.randint(0, 3))]
        parts.append(rng.choice(lim["nouns"] + lim["budget"]) + rng.choice(_TAILS))
        if rng.random() < 0.3:
            parts.append(rng.choice(["of 5 days", "by Friday", "soon", "is tight", "for two weeks"]))
        if rng.random() < 0.3:
            parts.insert(0, rng.choice(["rework", "Raise", "rate", "keep", "stay within", "memory"]))
    elif kind == 2:
        parts = [rng.choice(["make it", "keep it", "be", "more", "less", "it is", "the", "fair", "x",
                             "really", "2x", "50%"])]
        parts.append(rng.choice(sets["QUALITY_ADJ"] + sets["MORE_LESS_ADJ"] + sets["COMPARATIVES"]
                                + sets["DEGREE_ADVERBS"]))
        parts.append(rng.choice(["enough", "enough to read", "than 200 ms", "for 10k users", "", "by 2x",
                                 "yet", "off", "enough for 3 users"]))
    else:
        parts = [rng.choice(["it", "this", "that", "these", "they", "It", "This", "Can you fix", "Fix"])]
        parts.append(rng.choice(sets["PRONOUN_NEXT"] + sets["EXPLETIVE_NEXT"] + ["is important",
                                                                                "endpoint", "`x`"]))
    return rng.choice([" ", " ", "  ", "\t", "\n "]).join(parts) + rng.choice(["", ".", "?", "!", ":", ","])


def structured_text(rng: random.Random) -> str:
    return " ".join(_clause(rng) for _ in range(rng.randint(1, 3)))


def result(mod, text: str) -> dict:
    r = mod.elicit(text)
    return {"sentences": r.sentences, "ambiguities": [a.to_dict() for a in r.ambiguities]}


JS_CASES = ROOT / "tests" / "js" / "det_v2p_cases.js"
#: The elicitation gate's holdout texts stay out of the JavaScript fixture.
JS_SOURCES = [s for s in SOURCES if "holdout" not in s]


def js_cases(n_random: int = 100) -> list[dict]:
    """Texts and det_v2p's Python output, for tests/js/det_v2p_parity.js."""
    rng = random.Random(2026)
    texts = [(f"case:{i}", t) for i, t in enumerate(CASES)]
    texts += [(f"non_ascii:{i}", t) for i, t in enumerate(NON_ASCII)]
    texts += [(name, t) for name, t in load_texts() if name.split(":")[0] in JS_SOURCES]
    texts += [(f"random:{i}", random_text(rng)) for i in range(n_random)]
    texts += [(f"structured:{i}", structured_text(rng)) for i in range(n_random)]
    return [{"id": name, "text": t, "expected": result(v2p, t)} for name, t in texts]


def render_js_cases() -> str:
    body = ",\n".join(json.dumps(c, ensure_ascii=True, separators=(",", ":")) for c in js_cases())
    return ("// Generated by `python3 -m research.experiments.exp_0026_det_v2p_parity --write-js-cases`.\n"
            "// Do not edit: tests/test_det_v2p.py checks that this file equals the export.\n"
            f"export const CASES = [\n{body}\n];\n")


def compare(texts: list[tuple[str, str]]) -> tuple[int, list[dict]]:
    diffs = []
    for name, text in texts:
        a, b = result(v2, text), result(v2p, text)
        if a != b:
            diffs.append({"case": name, "text": text, "det_v2": a, "det_v2p": b})
    return len(texts), diffs


def mutations(texts: list[tuple[str, str]]) -> list[tuple[str, int]]:
    """Break one step of det_v2p at a time; the comparison must then find differing texts."""
    out = []

    def check(label, target, name, value):
        old = getattr(target, name)
        setattr(target, name, value)
        try:
            out.append((label, len(compare(texts)[1])))
        finally:
            setattr(target, name, old)

    check("decision verbs without 'like'", v2p, "DECISION_VERBS",
          [v for v in v2p.DECISION_VERBS if v != "like"])
    check("word boundary always true", v2p, "_boundary", lambda s, i: True)
    check("word characters ASCII only", v2p, "_is_word", lambda c: v2p._is_alnum(c) or c == "_")
    check("context phrases without 'the usual'", v2p, "CONTEXT_PHRASES",
          [p for p in v2p.CONTEXT_PHRASES if p != "the usual"])
    check("no -ish rule", v2p, "_ish_at", lambda s, i: -1)
    orig_actor = v2p._decision_actor
    check("no name actors", v2p, "_decision_actor",
          lambda s, q: -1 if v2p._is_upper(v2p._at(s, q)) else orig_actor(s, q))
    check("limit fillers greedy (longest first)", v2p, "_limit_at", _greedy_limit_at)
    check("acronym run 3 to 7", v2p, "_acronym_matches", _acronym_matches_7)
    return out


def _greedy_limit_at(low: str, i: int) -> int:
    """det_v2p's limit step with the fillers tried most first, as a greedy {0,2} would."""
    if not v2p._boundary(low, i):
        return -1
    for d in v2p.LIMIT_DETERMINERS:
        if v2p._starts(low, i, d) and v2p._is_space(v2p._at(low, i + len(d))):
            qs = [v2p._skip_space(low, i + len(d))]
            for _ in range(2):
                j = v2p._run(low, qs[-1], lambda x: v2p._is_word(x) or x == "-")
                if j == qs[-1] or not v2p._is_space(v2p._at(low, j)):
                    break
                qs.append(v2p._skip_space(low, j))
            for q in reversed(qs):
                e = v2p._literal_at(low, q, v2p.LIMIT_NOUNS)
                if e > 0:
                    return e
            break
    return v2p._literal_at(low, i, v2p.LIMIT_BUDGET)


def _acronym_matches_7(s: str):
    """Also accept runs of exactly 7 capitals, as [A-Z]{3,7} would."""
    return list(_ORIG_ACRONYMS(s)) + [
        (s[i:i + 7], i, i + 7) for i in range(len(s) - 6)
        if all(v2p._is_upper(c) for c in s[i:i + 7]) and not v2p._is_word(v2p._at(s, i - 1))
        and not v2p._is_word(v2p._at(s, i + 7))]


_ORIG_ACRONYMS = v2p._acronym_matches


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--random", type=int, default=5000)
    ap.add_argument("--seed", type=int, default=26)
    ap.add_argument("--out")
    ap.add_argument("--mutations", action="store_true", help="also check that broken ports are caught")
    ap.add_argument("--write-js-cases", action="store_true", help=f"rewrite {JS_CASES.relative_to(ROOT)}")
    args = ap.parse_args(argv)
    if args.write_js_cases:
        JS_CASES.parent.mkdir(parents=True, exist_ok=True)
        JS_CASES.write_text(render_js_cases(), encoding="utf-8")
        print(f"wrote {JS_CASES.relative_to(ROOT)}")
        return 0
    rng = random.Random(args.seed)
    groups = {
        "benchmark_texts": load_texts(),
        "shared_cases": [(f"case:{i}", t) for i, t in enumerate(CASES)],
        "random_ascii": [(f"random:{i}", random_text(rng)) for i in range(args.random)],
        "structured_random": [(f"structured:{i}", structured_text(rng)) for i in range(args.random)],
        "non_ascii": [(f"non_ascii:{i}", t) for i, t in enumerate(NON_ASCII)],
    }
    report = {"control": v2.NAME, "candidate": v2p.NAME, "seed": args.seed, "groups": {}}
    for g, texts in groups.items():
        n, diffs = compare(texts)
        found = [a for _, t in texts for a in result(v2, t)["ambiguities"]]
        rules = sorted({(a["kind"], a["question"].rsplit('"', 1)[-1].strip()) for a in found})
        report["groups"][g] = {"texts": n, "equal": n - len(diffs), "different": len(diffs),
                               "control_ambiguities": len(found), "control_question_forms": len(rules),
                               "first_differences": diffs[:5]}
        print(f"{g}: {n - len(diffs)}/{n} equal, {len(found)} control ambiguities "
              f"in {len(rules)} of 15 question forms")
    checked = ("benchmark_texts", "shared_cases", "random_ascii", "structured_random")
    split_ok = all(v2p.split_sentences(t) == split_sentences(t) for g in checked for _, t in groups[g])
    report["split_sentences_equal"] = split_ok
    print(f"split_sentences equal on all ASCII and structured groups: {split_ok}")
    forms: dict[str, int] = {}
    for g in checked:
        for _, t in groups[g]:
            for a in result(v2, t)["ambiguities"]:
                key = f'{a["kind"]}: {a["question"].rsplit(chr(34), 1)[-1].strip()}'
                forms[key] = forms.get(key, 0) + 1
    report["control_question_forms_all_groups"] = dict(sorted(forms.items()))
    print(f"question forms reached in the checked groups: {len(forms)} of 15")
    for k, n in sorted(forms.items()):
        print(f"  {n:6d}  {k}")
    if args.mutations:
        sample = groups["benchmark_texts"] + groups["shared_cases"] + groups["random_ascii"][:1500] \
            + groups["structured_random"][:1500]
        report["mutations"] = []
        for label, n in mutations(sample):
            report["mutations"].append({"mutation": label, "texts_differing": n, "of": len(sample)})
            print(f"mutation '{label}': {n} of {len(sample)} texts differ")
    if args.out:
        Path(args.out).write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"wrote {args.out}")
    diffs = sum(report["groups"][g]["different"] for g in checked)
    return 0 if diffs == 0 and split_ok else 1


if __name__ == "__main__":
    sys.exit(main())
