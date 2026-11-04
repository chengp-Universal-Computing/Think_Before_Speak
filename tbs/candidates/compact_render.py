"""Adopted in EXP-0017: compact packet rendering now lives in ``ConceptPacket.render_compact``.

This module is kept as a shim so the EXP-0017 driver (``research/experiments/exp_0017.py``) and
its tests run unchanged. The evaluated version (sha256 ``a80cf74b7912...``) produced the same
text for all 24 EXP-0017 packets as the product method does (render digest
``9438d93758a4...``, checked by ``tests/test_compact_render.py``). The product method adds one
thing the evaluation never exercised: a non-primary (context) concept is tagged ``(kind,
context)``, as ``render_markdown`` tags it ``(context)``.

History: EXP-0008 found about 43% of ``render_markdown`` tokens are structure. The candidate
kept every piece of meaning and dropped the hash, sender, receiver, ids and headings. Before
EXP-0017 ran, each example and counterexample got its own label (``Not: a. Not: b.``), because
``Not: a. b.`` ends the scope of ``Not:`` at the first full stop.
"""

from __future__ import annotations

from tbs.composer import ConceptPacket


def render_compact(pkt: ConceptPacket) -> str:
    return pkt.render_compact()
