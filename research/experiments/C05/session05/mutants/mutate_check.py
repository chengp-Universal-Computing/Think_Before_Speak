"""Session 5: the checker's mutation run (its scratch/mutate.py, mutants M1 to M18), plus M19 to
M28 for the fixes, against the fixed tree. Mutants are applied in memory only: each one execs the
mutated source into the imported module, runs both test modules, and execs the original back.
The files on disk are never written."""
import io
import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "..")))

import research.benchmarks.selected_fact_set as S  # noqa: E402
import tests.test_selected_fact_set as T1  # noqa: E402
import tests.test_vnext_harness as T2  # noqa: E402

SRC = open(S.__file__, encoding="utf-8").read()

MUTANTS = {
    "M1 trailing-newline check off": ('if not text.endswith("\\n") or text.endswith("\\n\\n"):', "if False:"),
    "M2 scope/aliases/relations/constraints/examples/counterexamples check off": (
        'or c["scope"] or c["aliases"] or c["relations"] or c["constraints"]\n'
        '                or c["examples"] or c["counterexamples"] or len(c["open_questions"]) > 1',
        'or len(c["open_questions"]) > 1'),
    "M3 imports/mentions/left_out check off (notes kept)": (
        'if doc["imports"] or doc["mentions"] or doc["notes"] or doc["closure"]["left_out"]:',
        'if doc["notes"]:'),
    "M4 markdown-is-rendering check off": ("if packet02.render_markdown(doc) != packet_markdown:", "if False:"),
    "M5 role-order check off": (
        "if role in seen or (seen and ROLE_ORDER.index(role) < ROLE_ORDER.index(seen[-1])):", "if False:"),
    "M6 identity order-insensitive": ("if got != want:", "if sorted(got) != sorted(want):"),
    "M7 intent compare off": ('if intent != sfs["intent"]:', "if False:"),
    "M8 f1..fN / primary check off": (
        'if ids != [f"f{n}" for n in range(1, len(ids) + 1)] or doc["primary"] != ids:', "if False:"),
    "M9 [[ ]] rule off": ('if "[[" in value or "]]" in value:', "if False:"),
    "M10 kind check off": ('\n                or c["kind"] != ("constraint" if role == "constraint" else "term")):', "):"),
    "M11 certainty-value check off": (" or certainty not in (None, UNCERTAIN_WORDS)", ""),
    "M12 span match case-insensitive": ('elif s["span"] not in doc:', 'elif s["span"].lower() not in doc.lower():'),
    "M13 cycle check off": ("cycle = _cycle(by_id)", "cycle = []"),
    "M14 value-in-statement rule off": ('if value and not occurs(value, f["statement"]):', "if False:"),
    "M15 json.loads instead of verifying load": ("doc = packet02.load(packet_json)", "doc = json.loads(packet_json)"),
    "M16 Ask-prefix check off": (
        "if not body[j + 1].startswith(ASK) or len(body[j + 1]) == len(ASK):", "if False:"),
    "M17 source sort in normalized off": (
        'g["source"] = sorted(({"document": s["document"], "span": s["span"]} for s in f["source"]),\n'
        '                             key=lambda s: (s["document"], s["span"]))',
        'g["source"] = [{"document": s["document"], "span": s["span"]} for s in f["source"]]'),
    "M18 extra-attribute check off": ("if (a or role not in ROLES", "if (role not in ROLES"),
    # added by session 5 for its fixes
    "M19 sender/receiver check off": ('if doc["sender"] or doc["receiver"]:', "if False:"),
    "M20 C byte-equality off": ('"C": [] if prose == render_prose(sfs) else', '"C": [] if True else'),
    "M21 D JSON byte-equality off": ('"D": ([] if packet_json == packet02.to_json(doc) else',
                                     '"D": ([] if True else'),
    "M22 D markdown byte-equality off": ("+ ([] if packet_markdown == markdown else", "+ ([] if True else"),
    "M23 grounding off": ('if f["role"] != "missing" and not f["source"] and f["id"] not in grounded:',
                          "if False:"),
    "M24 value-in-span off": ('    if (value and isinstance(src, list) and src and f["role"] != "inference"',
                              '    if (False and isinstance(src, list) and src and f["role"] != "inference"'),
    "M25 key folding off": ('current.setdefault(key_form(f["key"]), [])', 'current.setdefault(f["key"], [])'),
    "M26 Cf check off": ('if unicodedata.category(ch) == "Cf":', "if False:"),
    "M27 duplicate source check off": ('if (s["document"], s["span"]) in seen:', "if False:"),
    "M28 span domain as strict as text": ('p = span_problem(s["span"])', 'p = text_problem(s["span"])'),
    "M30 inference-only exemption off (G1)": ('and not (f["role"] == "inference" and der)):', "and not der):"),
    "M31 whole-token matching off (G2)": ("if before_ok and after_ok:", "if True:"),
    "M32 NFKC in key_form off (G3)": ('unicodedata.normalize("NFKC", key).casefold()', "key.casefold()"),
    "M33 identity type check off (G5)": (
        "if not all(isinstance(t, str) for t in (prose, packet_json, packet_markdown)):", "if False:"),
    "M29 parse_packet type guard off": (
        'if not isinstance(role, str) or not (certainty is None or isinstance(certainty, str)):', "if False:"),
}


def run():
    loader = unittest.TestLoader()
    suite = unittest.TestSuite([loader.loadTestsFromModule(T1), loader.loadTestsFromModule(T2)])
    res = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(suite)
    bad = [str(t[0]).split(" ")[0] for t in res.failures + res.errors]
    return res.testsRun, sorted(set(bad))


n, bad = run()
print(f"baseline: ran {n}, failing {bad}")
survivors = []
for name, (old, new) in MUTANTS.items():
    if SRC.count(old) != 1:
        print(f"{name}: SNIPPET NOT FOUND EXACTLY ONCE ({SRC.count(old)})")
        continue
    exec(compile(SRC.replace(old, new), S.__file__, "exec"), S.__dict__)
    try:
        n, bad = run()
    finally:
        exec(compile(SRC, S.__file__, "exec"), S.__dict__)
    if not bad:
        survivors.append(name)
    print(f"{name}: ran {n}, failing tests {bad if bad else 'NONE (mutant survives)'}")
n, bad = run()
print(f"restored: ran {n}, failing {bad}")
print(f"survivors: {len(survivors)} of {len(MUTANTS)}: {survivors}")
