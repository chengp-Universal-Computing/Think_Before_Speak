"""EXP-0049: values 0.3 (REV-0006 F1 fixed) against its control, the frozen values 0.2.

Cycle 05, decision D-02. Deterministic; no model calls. Three measurements, each reusing the
loaders and checks of the experiments that measured 0.2, read-only:

1. **Byte identity** of ``render02_values_0_3.render_values`` and ``render02_values_0_2.render_values``
   on EXP-0039's 62 packets (``exp_0039_renderings.packets``, the packets EXP-0040 measured),
   EXP-0042's packets (``exp_0042.packets`` over its 12 held-out tasks and EXP-0034's accepted
   sender workspaces), EXP-0046's 810 seeded packets (``exp_0046_fidelity.seeded_case``) and
   REV-0006's inputs (``exp_0046_fidelity.rev0006_cases``). For each packet the driver also
   decides, from the packet alone, whether one of the texts 0.2 writes as a JSON token (a marked
   key, a non-string attribute value or answer, a non-object attributes value) holds a character
   of category Cc, Cf, Zl, Zp or Cs (``affected``); 0.3 must differ exactly there.
2. **Compression**, EXP-0040's deterministic character measure: the characters of each rendering
   over the characters of the markdown control (``packet02.render_markdown``) on the 62 packets,
   per task set and in all, with the estimated tokens (characters / 4); and EXP-0042's material
   and prompt characters (``exp_0042.sizes``'s sums) with 0.3 in the values arms. EXP-0042's
   measured input tokens are not rerun (that needs model calls).
3. **Fidelity**, EXP-0046's P1 and P2 (``check_case``: the strict reader ``read``, ``p2_result``),
   with values 0.2's grammar and kept fields (0.3 writes the same lines, so 0.2's listing in
   ``kept_fields.json`` is 0.3's), on the same 810 seeded packets and REV-0006's cases, for 0.2
   (recomputed, and compared with EXP-0046's committed ``results.json``) and 0.3. The summary
   loop is EXP-0046's ``run`` loop, repeated here for one rendering at a time because ``run``
   takes its renderings from ``renderers()``. For each value P1 misses on 0.3, the driver also
   reports (apart, not as P1) whether 0.3's own JSON form of the value is in the text.

    python3 -m research.experiments.exp_0049_values03                 # summary
    python3 -m research.experiments.exp_0049_values03 --out FILE      # write the results
    python3 -m research.experiments.exp_0049_values03 --check FILE    # recompute and compare
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping

from research.experiments import exp_0046_fidelity as f
from tbs import packet02
from tbs.candidates import render02_values_0_3 as v03
from tbs.candidates.render02_values_0_2 import key_text as key_text_02
from tbs.candidates.render02_values_0_2 import render_values as render_02
from tbs.candidates.render02_values_0_3 import render_values as render_03

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = "tbs.exp0049.results/1"
GRAMMAR = "values_0_2"            # EXP-0046's name for the grammar and kept fields 0.3 shares with 0.2
ESCAPED = ("Cc", "Cf", "Zl", "Zp", "Cs")
FILES = ("tbs/candidates/render02_values_0_2.py", "tbs/candidates/render02_values_0_3.py", "tbs/packet02.py",
         "research/experiments/exp_0046_fidelity.py", "research/experiments/EXP-0046/kept_fields.json",
         "research/experiments/EXP-0046/results.json", "research/experiments/EXP-0040/sizes.json",
         "research/experiments/exp_0039_renderings.py", "research/experiments/exp_0042.py",
         "research/experiments/EXP-0049/f1_inputs.json")


def sha256(rel: str) -> str:
    return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()


# ---------------------------------------------------------------------------- which packets 0.3 may change
def json_written(attrs: Any) -> list[Any]:
    """The texts 0.2's item 7 writes as JSON tokens for one concept's attributes value."""
    if attrs is None:
        return []
    if not isinstance(attrs, Mapping):
        return [attrs]
    out: list[Any] = []
    for k, v in attrs.items():
        if k == "answers" and isinstance(v, Mapping):
            out += [a for a in v.values() if not isinstance(a, str)]
            continue
        if not (isinstance(k, str) and key_text_02(k) == k):
            out.append(k)
        if not isinstance(v, str):
            out.append(v)
    return out


def affected(doc: Mapping[str, Any]) -> bool:
    """Whether a JSON token 0.2 writes for this packet holds a character 0.3 escapes."""
    concepts = list(doc["concepts"]) + [c for i in doc["imports"] for c in i.get("concepts", [])]
    return any(unicodedata.category(ch) in ESCAPED
               for c in concepts for t in json_written(c.get("attributes"))
               for ch in json.dumps(t, ensure_ascii=False))


def render_pair(doc: Mapping[str, Any], packages: Any = None) -> tuple[str, str]:
    if packages:
        return render_02(doc, packages), render_03(doc, packages)
    return render_02(doc), render_03(doc)


def e39_packets() -> list[tuple[str, dict[str, Any]]]:
    from research.experiments import exp_0039_renderings as e39
    return [(f"{s}:{t['id']}:{arm}", doc) for s in e39.SETS for t, arm, doc in e39.packets(s)]


def e42_packets() -> list[tuple[str, dict[str, Any]]]:
    from research.experiments import exp_0034 as e34
    from research.experiments import exp_0042 as e42
    tasks = e42.load_tasks()
    senders, _ = e34.load_material(e42.E34_OUT, tasks)
    return [(f"{t['id']}:{arm}", doc) for t in tasks for arm, doc in e42.packets(t, senders.get(t["id"])).items()]


def identity(named: Iterable[tuple[str, dict[str, Any], Any, Iterable[str]]]) -> dict[str, Any]:
    """Byte identity over ``(name, doc, packages, tags)``; the differing packets by tag."""
    out: dict[str, Any] = {"packets": 0, "identical": 0, "differ": 0, "affected": 0,
                           "differ_not_affected": [], "affected_not_differ": [], "differ_by_tag": Counter()}
    for name, doc, packages, tags in named:
        a, b = render_pair(doc, packages)
        hit = affected(doc)
        out["packets"] += 1
        out["identical"] += a == b
        out["differ"] += a != b
        out["affected"] += hit
        if a != b:
            out["differ_by_tag"].update(t for t in tags if not t.startswith("slot:"))
            if not hit:
                out["differ_not_affected"].append(name)
        elif hit:
            out["affected_not_differ"].append(name)
    out["differ_by_tag"] = dict(sorted(out["differ_by_tag"].items()))
    return out


def byte_identity(cases: list[f.Case], rev: list[f.Case]) -> dict[str, Any]:
    return {
        "exp_0039_62": identity((n, d, None, ()) for n, d in e39_packets()),
        "exp_0042": identity((n, d, None, ()) for n, d in e42_packets()),
        "exp_0046_seeded": identity((c.name, c.doc, c.packages, c.tags) for c in cases),
        "rev0006": identity((c.name, c.doc, c.packages, c.tags) for c in rev),
    }


# ---------------------------------------------------------------------------- compression
def compression() -> dict[str, Any]:
    from research.experiments import exp_0039_renderings as e39
    rows = []
    for s in e39.SETS:
        for t, arm, doc in e39.packets(s):
            rows.append({"set": s, "md": len(packet02.render_markdown(doc)), "values02": len(render_02(doc)),
                         "values03": len(render_03(doc))})

    def summary(sub: list[dict[str, Any]]) -> dict[str, Any]:
        md = sum(r["md"] for r in sub)
        out: dict[str, Any] = {"packets": len(sub), "md_chars": md}
        for name in ("values02", "values03"):
            chars = sum(r[name] for r in sub)
            out[name] = {"chars": chars, "est_tokens": round(chars / 4), "vs_control_chars": round(chars / md, 4)}
        return out

    out = {k: summary([r for r in rows if r["set"] == k]) for k in e39.SETS}
    out["all"] = summary(rows)
    stored = json.loads((ROOT / "research/experiments/EXP-0040/sizes.json").read_text(encoding="utf-8"))["summary"]
    out["exp_0040_stored_all"] = {"md_chars": stored["all"]["md"]["chars"],
                                  "values02_chars": stored["all"]["values02"]["chars"],
                                  "values02_vs_control_chars": stored["all"]["values02"]["vs_control_chars"]}
    out["exp_0042_sizes"] = e42_sizes()
    return out


def e42_sizes() -> dict[str, Any]:
    """EXP-0042's material and prompt character sums (``exp_0042.sizes``), with each values arm
    rendered by 0.2 and by 0.3."""
    from research.experiments import exp_0034 as e34
    from research.experiments import exp_0042 as e42
    tasks = e42.load_tasks()
    senders, _ = e34.load_material(e42.E34_OUT, tasks)
    sums: Counter = Counter()
    for t in tasks:
        for arm, doc in e42.packets(t, senders.get(t["id"])).items():
            texts = {arm: packet02.render_markdown(doc), arm + "V/0.2": render_02(doc), arm + "V/0.3": render_03(doc)}
            for a, text in texts.items():
                sums[f"{a}:material"] += len(text)
                sums[f"{a}:prompt"] += len(e34.build_prompt(t, e42.SLOT[arm], text))
    out: dict[str, Any] = {"tasks": len(tasks), "sums": dict(sorted(sums.items()))}
    for arm in ("3", "3S"):
        for v in ("0.2", "0.3"):
            for part in ("material", "prompt"):
                out[f"{arm}V/{v}_over_{arm}_{part}"] = round(sums[f"{arm}V/{v}:{part}"] / sums[f"{arm}:{part}"], 4)
    return out


# ---------------------------------------------------------------------------- fidelity (EXP-0046's P1 and P2)
def summarise(fn: Callable[..., str], cases: list[f.Case], rev: list[f.Case], keeps: list[str]) -> dict[str, Any]:
    """EXP-0046's ``run`` loop for one rendering (grammar ``GRAMMAR``), unchanged."""
    summary: dict[str, Any] = {"faults": 0, "p1_fail": 0, "p2_fail": 0, "p1_missing_fields": Counter(),
                               "p2_forged": Counter(), "p2_lost": Counter(), "p2_labels": Counter()}
    tag_rows: dict[str, Counter] = {}
    for case in cases:
        row = f.check_case(case, GRAMMAR, fn, keeps)
        outcome: Counter = Counter(cases=1)
        if "fault" in row:
            summary["faults"] += 1
            outcome["faults"] += 1
            outcome["fail"] += 1
        else:
            h1, h2 = f.holds(row)
            summary["p1_fail"] += not h1
            summary["p2_fail"] += h2 is False
            outcome["p1_fail"] += not h1
            outcome["p2_fail"] += h2 is False
            outcome["fail"] += (not h1) or h2 is False
            summary["p1_missing_fields"].update(m["field"] for m in row["p1_missing"])
            if "p2" in row:
                summary["p2_forged"].update(row["p2"]["forged"])
                summary["p2_lost"].update(row["p2"]["lost"])
                summary["p2_labels"].update(p["kind"] for p in row["p2"]["labels"])
        for t in case.tags:
            tag_rows.setdefault(t, Counter()).update(outcome)
    summary["by_tag"] = {t: {k: r[k] for k in ("cases", "faults", "p1_fail", "p2_fail", "fail")}
                         for t, r in sorted(tag_rows.items())}
    for k in ("p1_missing_fields", "p2_forged", "p2_lost", "p2_labels"):
        summary[k] = dict(sorted(summary[k].items()))
    summary["rev0006"] = {}
    for case in rev:
        row = f.check_case(case, GRAMMAR, fn, keeps)
        if "fault" in row:
            summary["rev0006"][case.name] = {"fault": row["fault"]}
            continue
        h1, h2 = f.holds(row)
        entry: dict[str, Any] = {"p1": h1, "p2": h2}
        if not h1:
            entry["p1_missing"] = sorted({m["field"] for m in row["p1_missing"]})
        if h2 is False:
            entry["p2"] = {k: v for k, v in (("forged", row["p2"]["forged"]), ("lost", row["p2"]["lost"]),
                                             ("labels", sorted({p["kind"] for p in row["p2"]["labels"]})))
                           if v}
        summary["rev0006"][case.name] = entry
    return summary


def p1_misses_in_escaped_form(cases: list[f.Case], keeps: list[str]) -> dict[str, Any]:
    """Apart from P1: of the values P1 misses on 0.3, how many are in the text in 0.3's own JSON
    form (``json_token``), read as P1 reads (whitespace collapsed, backslash-hash as hash)."""
    out: Counter = Counter()
    for case in cases:
        text = render_03(case.doc, case.packages) if case.packages else render_03(case.doc)
        text_flat = f.flat(text.replace("\\#", "#"))
        for m in f.p1_missing(case, text, keeps):
            form = f.flat(v03.json_token(m["value"]).replace("\\#", "#"))
            out["missed"] += 1
            out["in_0_3_json_form"] += bool(form) and f.seen(form, text_flat)
    return dict(out)


def fidelity(cases: list[f.Case], rev: list[f.Case]) -> dict[str, Any]:
    keeps = f.kept_fields()["renderings"][GRAMMAR]["keeps"]
    committed = json.loads((ROOT / "research/experiments/EXP-0046/results.json").read_text(encoding="utf-8"))
    v02 = summarise(render_02, cases, rev, keeps)
    v03s = summarise(render_03, cases, rev, keeps)
    return {"grammar": GRAMMAR, "kept_fields_sha256": f.KEPT_SHA256,
            "values_0_2_equals_exp_0046_committed": v02 == committed["renderings"]["values_0_2"],
            "values_0_2": v02, "values_0_3": v03s,
            "values_0_3_p1_misses_in_its_json_form": p1_misses_in_escaped_form(cases, keeps)}


# ---------------------------------------------------------------------------- the run
def run() -> dict[str, Any]:
    seeded = [(s, f.seeded_case(s)) for s in f.SEEDS]
    cases = [c for _s, c in seeded if c is not None]
    rev = f.rev0006_cases()
    return {"schema": SCHEMA, "files": {rel: sha256(rel) for rel in FILES},
            "seeded_built": len(cases), "seeded_refused": len(seeded) - len(cases),
            "byte_identity": byte_identity(cases, rev), "compression": compression(),
            "fidelity": fidelity(cases, rev)}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", help="write the results as JSON")
    ap.add_argument("--check", help="recompute and compare with a results file")
    args = ap.parse_args(argv)
    result = run()
    text = json.dumps(result, indent=1, ensure_ascii=True) + "\n"
    if args.check:
        same = Path(args.check).read_text(encoding="utf-8") == text
        print("results match" if same else "results differ")
        return 0 if same else 1
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    for name, r in result["byte_identity"].items():
        print(f"identity {name:16} packets {r['packets']:4}  identical {r['identical']:4}  differ {r['differ']:3}  "
              f"affected {r['affected']:3}  differ but not affected {len(r['differ_not_affected'])}  "
              f"affected but identical {len(r['affected_not_differ'])}  differ by tag {r['differ_by_tag']}")
    c = result["compression"]
    for k in ("v1", "v2", "all"):
        s = c[k]
        print(f"compression {k:4} packets {s['packets']:2}  md {s['md_chars']:6}  "
              + "  ".join(f"{n} {s[n]['chars']:6} x{s[n]['vs_control_chars']:.4f} (est_tokens {s[n]['est_tokens']})"
                          for n in ("values02", "values03")))
    print("compression EXP-0040 stored (all):", c["exp_0040_stored_all"])
    print("EXP-0042 sizes:", {k: v for k, v in c["exp_0042_sizes"].items() if k != "sums"})
    fid = result["fidelity"]
    n = result["seeded_built"]
    print(f"fidelity: values 0.2 recomputed equals EXP-0046's committed summary: "
          f"{fid['values_0_2_equals_exp_0046_committed']}")
    for name in ("values_0_2", "values_0_3"):
        s = fid[name]
        print(f"{name}: faults {s['faults']}  P1 holds {n - s['faults'] - s['p1_fail']}/{n - s['faults']}  "
              f"P2 holds {n - s['faults'] - s['p2_fail']}/{n - s['faults']}  P1 missing {s['p1_missing_fields']}")
    print("values 0.3, P1 misses in 0.3's JSON form (not P1):", fid["values_0_3_p1_misses_in_its_json_form"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
