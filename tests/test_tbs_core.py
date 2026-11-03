import json
import tempfile
import unittest
from pathlib import Path

from tbs import Composer, Concept, ConceptPacket, Workspace, compose_from_text, elicit


def sample_ws() -> Workspace:
    ws = Workspace(name="t")
    ws.add(Concept.new("Latency budget", kind="constraint",
                       definition="p95 page render time must stay under 200 ms on 4G.",
                       constraints=["p95 < 200 ms"], examples=["180 ms p95"], counterexamples=["250 ms p95"]))
    ws.add(Concept.new("Login page", kind="entity", definition="The /login route and its form.")
           .relate("depends_on", "latency-budget"))
    return ws


class ConceptTests(unittest.TestCase):
    def test_hash_ignores_provenance_but_tracks_meaning(self):
        a = Concept.new("Cache", definition="Stores responses for 60 s.", source="x", confidence=0.2)
        b = Concept.new("Cache", definition="Stores responses for 60 s.", source="y", confidence=0.9, version=4)
        c = Concept.new("Cache", definition="Stores responses for 30 s.")
        self.assertEqual(a.content_hash(), b.content_hash())
        self.assertNotEqual(a.content_hash(), c.content_hash())

    def test_relation_order_does_not_change_hash(self):
        a = Concept.new("A", definition="d").relate("depends_on", "x").relate("part_of", "y")
        b = Concept.new("A", definition="d").relate("part_of", "y").relate("depends_on", "x")
        self.assertEqual(a.content_hash(), b.content_hash())

    def test_validate(self):
        bad = Concept(id="Bad Id", name="", kind="nope", definition="", confidence=2,
                      examples=["e"], counterexamples=["e"])
        bad.relate("depends_on", "Bad Id")
        issues = " ".join(bad.validate())
        for needle in ("slug", "name is empty", "kind", "confidence", "definition", "itself", "both example"):
            self.assertIn(needle, issues)
        self.assertEqual(Concept.new("Ok", definition="fine").validate(), [])

    def test_roundtrip_and_unknown_fields(self):
        c = Concept.new("X", definition="d", attributes={"n": 3}).relate("refines", "y", "note")
        again = Concept.from_dict(json.loads(json.dumps(c.to_dict())))
        self.assertEqual(again, c)
        with self.assertRaises(ValueError):
            Concept.from_dict({"id": "x", "name": "x", "surprise": 1})


class ElicitationTests(unittest.TestCase):
    def kinds(self, text):
        return {(a.kind, a.span.lower()) for a in elicit(text).ambiguities}

    def test_precise_request_is_ready(self):
        res = elicit("The login page must render in under 200 ms on a 4G connection.")
        self.assertTrue(res.ready, res.ambiguities)

    def test_flags(self):
        k = self.kinds("It should be fast and handle a few users. Use the XYZ cache. "
                       "Keep costs under budget. Name is TBD.")
        self.assertIn(("vague", "fast"), k)
        self.assertIn(("vague", "a few"), k)
        self.assertNotIn(("vague", "few"), k, "phrase should consume its words")
        self.assertIn(("dangling_reference", "it"), k)
        self.assertIn(("undefined_acronym", "xyz"), k)
        self.assertIn(("placeholder", "tbd"), k)
        self.assertNotIn(("undefined_acronym", "tbd"), k)
        self.assertTrue(any(kind == "unquantified" for kind, _ in k))

    def test_inline_acronym_definition_suppresses_flag(self):
        self.assertNotIn(("undefined_acronym", "dwh"),
                         self.kinds("Store results in the data warehouse (DWH) nightly."))

    def test_defined_terms_are_not_vague(self):
        res = elicit("Make it robust.", defined_terms={"robust"})
        self.assertFalse(any(a.span == "robust" for a in res.ambiguities))

    def test_questions_attach_to_concepts(self):
        res = elicit("We need to support large files.")
        goal = next(c for c in res.concepts if c.kind == "goal")
        self.assertTrue(goal.open_questions)
        self.assertEqual(len(res.questions), len(set(res.questions)))


class WorkspaceTests(unittest.TestCase):
    def test_versioning_and_history(self):
        ws = sample_ws()
        c = ws.update("latency-budget", definition="p95 under 150 ms.", note="tightened")
        self.assertEqual(c.version, 2)
        same = ws.update("latency-budget", definition="p95 under 150 ms.")
        self.assertEqual(same.version, 2, "no-op update must not bump version")
        self.assertEqual([h.op for h in ws.history], ["add", "add", "update"])

    def test_resolve_question(self):
        ws = Workspace()
        ws.add(Concept.new("Speed", kind="goal", definition="fast", open_questions=["How fast?"]))
        c = ws.resolve_question("speed", "How fast?", "p95 < 200 ms")
        self.assertEqual(c.open_questions, [])
        self.assertEqual(c.attributes["answers"]["How fast?"], "p95 < 200 ms")
        self.assertEqual(ws.history[-1].op, "resolve")

    def test_save_load_and_tamper_detection(self):
        ws = sample_ws()
        with tempfile.TemporaryDirectory() as d:
            p = ws.save(Path(d) / "ws.json")
            self.assertEqual(Workspace.load(p).to_dict(), ws.to_dict())
            data = json.loads(p.read_text())
            data["concepts"][0]["definition"] = "changed without rehash"
            p.write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                Workspace.load(p)

    def test_dangling_and_duplicates(self):
        ws = sample_ws()
        ws.get("login-page").relate("depends_on", "missing")
        self.assertEqual(ws.dangling_relations(), [("login-page", "missing")])
        with self.assertRaises(KeyError):
            ws.add(Concept.new("Login page", definition="dup"))


class ComposerTests(unittest.TestCase):
    def test_includes_direct_context_and_is_ready(self):
        pkt = Composer(sample_ws()).compose("Speed up login", ["login-page"])
        self.assertEqual([c.id for c in pkt.concepts], ["login-page", "latency-budget"])
        self.assertEqual(pkt.status, "ready")
        md = pkt.render_markdown()
        self.assertIn("p95 < 200 ms", md)
        self.assertIn("(context)", md)
        self.assertIn("not: 250 ms p95", md)

    def test_open_questions_block_readiness(self):
        ws = sample_ws()
        ws.update("login-page", open_questions=["Which browsers?"])
        pkt = Composer(ws).compose("Speed up login", ["login-page"])
        self.assertEqual(pkt.status, "needs_clarification")
        self.assertIn("Clarify before acting", pkt.render_markdown())

    def test_json_roundtrip_verifies_hashes(self):
        pkt = Composer(sample_ws()).compose("Speed up login", ["login-page"], sender="a", receiver="b")
        again = ConceptPacket.from_json(pkt.to_json())
        self.assertEqual(again.packet_hash(), pkt.packet_hash())
        tampered = json.loads(pkt.to_json())
        tampered["concepts"][1]["definition"] = "p95 under 2 seconds"
        with self.assertRaises(ValueError):
            ConceptPacket.from_dict(tampered)

    def test_missing_relation_target_becomes_note(self):
        ws = sample_ws()
        ws.get("login-page").relate("depends_on", "auth-service")
        pkt = Composer(ws).compose("x", ["login-page"])
        self.assertTrue(any("auth-service" in n for n in pkt.notes))

    def test_two_hop_dependency_is_reported_not_dropped(self):
        ws = sample_ws()
        ws.add(Concept.new("CDN", kind="entity", definition="Edge cache in front of the app."))
        ws.get("latency-budget").relate("depends_on", "cdn")
        pkt = Composer(ws).compose("x", ["login-page"])
        self.assertNotIn("cdn", [c.id for c in pkt.concepts])
        self.assertTrue(any("`cdn`" in n and "closure depth 1" in n for n in pkt.notes))

    def test_compose_from_text(self):
        pkt = compose_from_text("We need to make the export fast. Exports must not exceed 50 MB.", "Faster export")
        self.assertEqual(pkt.status, "needs_clarification")
        kinds = {c.kind for c in pkt.concepts}
        self.assertIn("constraint", kinds)
        self.assertIn("goal", kinds)

    def test_rejects_empty(self):
        with self.assertRaises(ValueError):
            Composer(sample_ws()).compose("", ["login-page"])
        with self.assertRaises(ValueError):
            Composer(sample_ws()).compose("x", [])


class CliTests(unittest.TestCase):
    def test_cli_flow(self):
        from tbs.cli import main
        import contextlib, io
        with tempfile.TemporaryDirectory() as d:
            ws = str(Path(d) / "ws.json")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                self.assertEqual(main(["--ws", ws, "add", "Budget", "--kind", "constraint",
                                       "--definition", "Spend at most 400 USD per month.",
                                       "--question", "Does this include staging?"]), 0)
                self.assertEqual(main(["--ws", ws, "compose", "Plan infra", "budget"]), 2)
                self.assertEqual(main(["--ws", ws, "answer", "budget", "1", "Yes"]), 0)
                self.assertEqual(main(["--ws", ws, "compose", "Plan infra", "budget", "--json"]), 0)
            out = buf.getvalue()
            packet = out[out.index('{\n  "schema": "tbs.packet'):]
            p = Path(d) / "pkt.json"
            p.write_text(packet)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main(["verify", str(p)]), 0)

    def test_compact_output_and_render_command(self):
        from tbs.cli import main
        import contextlib, io
        with tempfile.TemporaryDirectory() as d:
            ws = str(Path(d) / "ws.json")
            with contextlib.redirect_stdout(io.StringIO()):
                main(["--ws", ws, "add", "Budget", "--kind", "constraint",
                      "--definition", "Spend at most 400 USD per month.", "--not", "500 USD (old cap)"])
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                self.assertEqual(main(["--ws", ws, "compose", "Plan infra", "budget", "--compact"]), 0)
            compact = buf.getvalue()
            self.assertIn("Budget (constraint): Spend at most 400 USD per month. Not: 500 USD (old cap).", compact)
            self.assertNotIn("sha256:", compact)
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                self.assertEqual(main(["--ws", ws, "compose", "Plan infra", "budget", "--json"]), 0)
            p = Path(d) / "pkt.json"
            p.write_text(buf.getvalue())
            for flag, want in (([], "# TBS Packet: Plan infra"), (["--compact"], "Handoff: Plan infra")):
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    self.assertEqual(main(["render", str(p), *flag]), 0)
                self.assertTrue(out.getvalue().startswith(want), out.getvalue()[:40])
            self.assertEqual(out.getvalue().strip(), compact.strip())
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                main(["--ws", ws, "compose", "Plan infra", "budget", "--json", "--compact"])
            p.write_text(p.read_text().replace("400 USD", "450 USD"))   # tampered content fails verification
            with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(ValueError):
                main(["render", str(p), "--compact"])


if __name__ == "__main__":
    unittest.main()
