"""Command line for the TBS prototype.

    python -m tbs elicit "request text"            # show ambiguities and questions
    python -m tbs elicit --model haiku "text"      # model-backed elicitor (candidate, opt-in)
    python -m tbs add <name> --kind goal --definition "..."  [--ws path]
    python -m tbs answer <concept-id> <question-index> "answer"
    python -m tbs list
    python -m tbs compose "intent" <id> [<id> ...] [--json | --compact]
    python -m tbs render packet.json [--compact]   # verify, then render a packet JSON file
    python -m tbs verify packet.json
"""

from __future__ import annotations

import argparse
import json
import sys

from .composer import Composer, ConceptPacket
from .concept import Concept
from .elicitation import elicit
from .workspace import Workspace

DEFAULT_WS = ".tbs/workspace.json"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="tbs", description="Think Before Speak prototype")
    p.add_argument("--ws", default=DEFAULT_WS, help="workspace file (default %(default)s)")
    sub = p.add_subparsers(dest="cmd", required=True)

    e = sub.add_parser("elicit", help="find ambiguities in a request")
    e.add_argument("text", nargs="?", help="text, or omit to read stdin")
    e.add_argument("--json", action="store_true")
    e.add_argument("--save", action="store_true", help="add proposed concepts to the workspace")
    e.add_argument("--model", default=None,
                   help="use the model-backed elicitor candidate (one `claude -p` call), e.g. haiku; "
                        "default is the deterministic elicitor")

    a = sub.add_parser("add", help="add or update a concept")
    a.add_argument("name")
    a.add_argument("--id")
    a.add_argument("--kind", default="term")
    a.add_argument("--definition", default="")
    a.add_argument("--constraint", action="append", default=[])
    a.add_argument("--example", action="append", default=[])
    a.add_argument("--not", dest="counter", action="append", default=[])
    a.add_argument("--depends-on", action="append", default=[])
    a.add_argument("--question", action="append", default=[])

    q = sub.add_parser("answer", help="resolve an open question")
    q.add_argument("concept_id")
    q.add_argument("index", type=int, help="question number from `list`")
    q.add_argument("answer")

    sub.add_parser("list", help="list concepts and open questions")

    compact_help = ("plain-text rendering without markdown structure (EXP-0017: 7%% fewer receiver input "
                    "tokens and no measured accuracy loss, but haiku receivers wrote more output, so "
                    "total tokens were flat, and listed counterexamples as 'excluded' values more often)")
    c = sub.add_parser("compose", help="compose a concept packet")
    c.add_argument("intent")
    c.add_argument("ids", nargs="+")
    fmt = c.add_mutually_exclusive_group()
    fmt.add_argument("--json", action="store_true")
    fmt.add_argument("--compact", action="store_true", help=compact_help)
    c.add_argument("--sender", default="")
    c.add_argument("--receiver", default="")

    r = sub.add_parser("render", help="verify a packet JSON file and render it for a reader")
    r.add_argument("path")
    r.add_argument("--compact", action="store_true", help=compact_help)

    v = sub.add_parser("verify", help="verify a packet JSON file's hashes")
    v.add_argument("path")

    args = p.parse_args(argv)

    if args.cmd == "elicit":
        text = args.text if args.text is not None else sys.stdin.read()
        ws = Workspace.load_or_new(args.ws)
        if args.model:
            from .model_elicitor import ModelElicitor
            res = ModelElicitor(model=args.model).elicit(
                text, defined_terms={c.name for c in ws.concepts.values()})
        else:
            res = elicit(text, defined_terms=set(ws.concepts))
        if args.save:
            ws.extend(res.concepts, note="elicited via cli")
            ws.save(args.ws)
        if args.json:
            print(json.dumps(res.to_dict(), indent=2))
        else:
            print("ready" if res.ready else f"{len(res.ambiguities)} ambiguities")
            for i, qn in enumerate(res.questions, 1):
                print(f"  {i}. {qn}")
            for con in res.concepts:
                print(f"  concept: {con.id} ({con.kind})")
        return 0 if res.ready else 2

    ws = Workspace.load_or_new(args.ws)
    if args.cmd == "add":
        con = Concept.new(args.name, id=args.id, kind=args.kind, definition=args.definition,
                          constraints=args.constraint, examples=args.example,
                          counterexamples=args.counter, open_questions=args.question)
        for t in args.depends_on:
            con.relate("depends_on", t)
        issues = con.validate()
        if issues:
            print("warning: " + "; ".join(issues), file=sys.stderr)
        con = ws.upsert(con, note="cli")
        ws.save(args.ws)
        print(f"{con.id} v{con.version} {con.content_hash()}")
        return 0
    if args.cmd == "answer":
        con = ws.get(args.concept_id)
        qn = con.open_questions[args.index - 1]
        con = ws.resolve_question(args.concept_id, qn, args.answer)
        ws.save(args.ws)
        print(f"{con.id} v{con.version}: {len(con.open_questions)} open questions left")
        return 0
    if args.cmd == "list":
        for con in sorted(ws.concepts.values(), key=lambda x: x.id):
            print(f"{con.id} v{con.version} [{con.kind}] {con.name}")
            for i, qn in enumerate(con.open_questions, 1):
                print(f"    ? {i}. {qn}")
        for cid, tgt in ws.dangling_relations():
            print(f"  dangling: {cid} -> {tgt}")
        return 0
    if args.cmd == "compose":
        pkt = Composer(ws).compose(args.intent, args.ids, sender=args.sender, receiver=args.receiver)
        print(pkt.to_json() if args.json else pkt.render_compact() if args.compact else pkt.render_markdown())
        return 0 if pkt.status == "ready" else 2
    if args.cmd in ("verify", "render"):
        with open(args.path, encoding="utf-8") as f:
            pkt = ConceptPacket.from_json(f.read(), verify=True)
        if args.cmd == "render":
            print(pkt.render_compact() if args.compact else pkt.render_markdown(), end="")
            return 0 if pkt.status == "ready" else 2
        print(f"ok {pkt.packet_hash()} status={pkt.status}")
        return 0
    return 1
