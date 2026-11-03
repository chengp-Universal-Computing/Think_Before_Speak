"""Cycle 1 packet behaviour, pinned before Cycle 2 changes the protocol (ADR-0004, section 3).

Two things depend on today's `tbs.packet/0.1` code staying byte-identical:
- the runner loads every TBS handoff with ``ConceptPacket.from_json`` and renders it with
  ``render_markdown`` (``orchestrator/runner.py``), so a change there changes what every later
  session receives;
- ADR-0004 requires the Cycle 2 compiler to rebuild every Cycle 1 packet the repository can
  rebuild, rendering byte-identically to Cycle 1.

The digests below are the reference for both. Cycle 1 code produced them (runner session 13,
2026-11-03, at commit b449e54 plus this file) from committed inputs only: the bootstrap handoff
and the saved sender packets of EXP-0014 to EXP-0019. Change them only together with a recorded
decision to change 0.1 behaviour; never to make a Cycle 2 change pass.

``python3 -m tests.test_cycle1_packets --show`` prints the current digests.
"""

from __future__ import annotations

import hashlib
import json
import sys
import unittest
from pathlib import Path
from typing import Any

from research.benchmarks import blind_sender as bs
from research.benchmarks.paired_handoff import build_packet
from tbs.composer import ConceptPacket

ROOT = Path(__file__).resolve().parent.parent
EXP = ROOT / "research" / "experiments"
BOOTSTRAP = ROOT / "orchestrator" / "checkpoints" / "bootstrap_handoff.json"
SOURCES = ("EXP-0014", "EXP-0015", "EXP-0016", "EXP-0018", "EXP-0019")
FORMS = ("md", "compact", "json")

PINNED_BOOTSTRAP = {
    "render_markdown": "51aad9e6140e982afebd41425a0a2675c51d5a4383ede6a33037a1ef3c530ad1",
    "render_compact": "1382353d2288c9a1bf46853c8d521e5ce3f580a57f1f8f4f879326b34d03416c",
}

PINNED = {
    "EXP-0014": {"valid": 4, "invalid": 0,
                 "md": "b9a334992f1409cc1255c40a9ae5a97a776f45dd5960991e3f981eafabc81f24",
                 "compact": "447c71833cd3c6edd4582964a6db1823c45140c125f0673a2cb8cd3195b34535",
                 "json": "d99461ba081b1ba7e1a2823c190bdc543a9b04dc3789c3c21e4fce3e434d8ce9"},
    "EXP-0015": {"valid": 8, "invalid": 0,
                 "md": "c353e938a9411dee1d31e16c273cdd02bf5d974f753507998fff26140a6d5149",
                 "compact": "f4431ee51fa644b62c812e5583a15842764fc8f61361bdee3bfc501bd2d82aa4",
                 "json": "69eef99d8e1af951e2b0700bd0dcf1e48ff73aaca7e5c9dffe1ed09e6765661a"},
    "EXP-0016": {"valid": 16, "invalid": 0,
                 "md": "611d9e6d65a0ea4910887eb5e7751a5e37b7231644ceb62071562e23382f4482",
                 "compact": "6fa536d4668292391ebe8e1ea2c2f45191dce6f59cd7b3eb5c20b64416816566",
                 "json": "2ec33afcba1040b2d17c760df4c3c6039f3084977bf73a7c95827d44b963e71e"},
    "EXP-0018": {"valid": 15, "invalid": 1,
                 "md": "7f9b9d910a1b17bbc77810de461bc8f3eb6f3db4bd5bdd96d8d09b55f78b85b1",
                 "compact": "cba2cfa46b49419685001a23823261e57f7c228e3d7fe19aee1cd8c133c52925",
                 "json": "2407ae8173f2ccedbd19b8c4e1a427d9f0e70b58bec42fe45fbb21dbb7a1f51f"},
    "EXP-0019": {"valid": 12, "invalid": 0,
                 "md": "61059639d352d370d5033a3fd75eec9f49c217e3992481dd2cb870623ea8dd9c",
                 "compact": "5f775f3ab12cd1a61f842ac2cfc9ec26dbb84318c74063039e9bab649dd22f11",
                 "json": "fbefa6afec979d62aa12965683dd74752d501cbd041073309219dcc9b1a1cde5"},
}


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def saved_packets() -> list[dict[str, Any]]:
    """Every saved packet-form sender output of EXP-0014 to EXP-0019, in file order.

    ``packet`` is the parsed concept-spec dict (None if the reply holds no JSON object) and
    ``issues`` is why it cannot be rendered (empty when it can)."""
    out = []
    for model in ("haiku", "opus"):
        data = json.loads((EXP / "EXP-0014" / f"handoffs_{model}.json").read_text(encoding="utf-8"))
        for task_id, handoff in data.items():
            out.append({"source": "EXP-0014", "key": f"{model}:{task_id}", "task": task_id,
                        "packet": handoff["tbs"]})
    for src in SOURCES[1:]:
        rows = json.loads((EXP / src / "senders.json").read_text(encoding="utf-8"))["rows"]
        for r in rows:
            if r["form"] != "tbs":
                continue
            out.append({"source": src, "key": r["key"], "task": r["task"],
                        "packet": bs.parse_packet_reply(r.get("text") or ""), "error": r.get("error")})
    for p in out:
        if p.get("error"):
            p["issues"] = [f"sender error: {p['error']}"]
        elif p["packet"] is None:
            p["issues"] = ["reply is not a JSON object"]
        else:
            p["issues"] = bs.packet_issues(p["packet"])
    return out


def renderings(p: dict[str, Any]) -> dict[str, str]:
    """The three forms Cycle 1 produced for a sender packet: the receivers' markdown
    (``blind_sender.render_tbs_md``), the compact rendering and the JSON packet."""
    pkt = build_packet({"id": p["task"], "intent": p["packet"]["intent"], "concepts": p["packet"]["concepts"]})
    md = bs.render_tbs_md(p["task"], p["packet"])
    assert md == pkt.render_markdown()
    return {"md": md, "compact": pkt.render_compact(), "json": pkt.to_json()}


def digests() -> dict[str, Any]:
    """Per source: counts, and one sha256 per form over every valid packet's key and rendering."""
    by_src: dict[str, Any] = {}
    for p in saved_packets():
        d = by_src.setdefault(p["source"], {"valid": 0, "invalid": 0, "_parts": {f: [] for f in FORMS}})
        if p["issues"]:
            d["invalid"] += 1
            continue
        d["valid"] += 1
        for form, text in renderings(p).items():
            d["_parts"][form].append(f"{p['key']}\n{text}\x00")
    out = {}
    for src, d in by_src.items():
        out[src] = {"valid": d["valid"], "invalid": d["invalid"],
                    **{form: _sha("".join(parts)) for form, parts in d["_parts"].items()}}
    return out


def bootstrap_digests() -> dict[str, str]:
    pkt = ConceptPacket.from_json(BOOTSTRAP.read_text(encoding="utf-8"))
    return {"render_markdown": _sha(pkt.render_markdown()), "render_compact": _sha(pkt.render_compact())}


class BootstrapHandoffTests(unittest.TestCase):
    """The committed handoff the runner's first session starts from, through the runner's path."""

    def test_loads_with_hashes_verified(self):
        text = BOOTSTRAP.read_text(encoding="utf-8")
        pkt = ConceptPacket.from_json(text)  # verify=True: every concept hash and the packet hash
        self.assertEqual(pkt.packet_hash(), json.loads(text)["hash"])

    def test_json_round_trips_byte_identically(self):
        text = BOOTSTRAP.read_text(encoding="utf-8")
        self.assertEqual(ConceptPacket.from_json(text).to_json() + "\n", text)

    def test_renderings_unchanged(self):
        self.assertEqual(bootstrap_digests(), PINNED_BOOTSTRAP)


class SavedSenderPacketTests(unittest.TestCase):
    """The packets blind senders wrote in EXP-0014 to EXP-0019, rebuilt by the real Composer."""

    def test_counts(self):
        got = {src: (d["valid"], d["invalid"]) for src, d in digests().items()}
        self.assertEqual(got, {src: (d["valid"], d["invalid"]) for src, d in PINNED.items()})

    def test_renderings_unchanged(self):
        got = digests()
        for src in SOURCES:
            for form in FORMS:
                with self.subTest(source=src, form=form):
                    self.assertEqual(got[src][form], PINNED[src][form])

    def test_exp_0018_invalid_packet_stays_invalid(self):
        """The one invalid Cycle 1 packet (a relation written as an unknown field) must stay invalid."""
        bad = [p for p in saved_packets() if p["issues"]]
        self.assertEqual([p["source"] for p in bad], ["EXP-0018"])
        self.assertTrue(any("unknown fields" in i for i in bad[0]["issues"]), bad[0]["issues"])

    def test_hashes_are_the_0_1_form(self):
        p = next(p for p in saved_packets() if not p["issues"])
        data = json.loads(renderings(p)["json"])
        self.assertEqual(data["schema"], "tbs.packet/0.1")
        for h in [data["hash"]] + [c["hash"] for c in data["concepts"]]:
            self.assertRegex(h, r"^sha256:[0-9a-f]{16}$")


if __name__ == "__main__":
    if "--show" in sys.argv:
        print(json.dumps({"bootstrap": bootstrap_digests(), "saved": digests()}, indent=1))
    else:
        unittest.main()
