"""``figo memory``: extract repair evidence, verify it, publish recipes."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from figo.cli.catalog import Action, Arg
from figo.cli.output import show, table

HELP = {"memory": "repair recipes: list, extract from packs, verify, prune, publish"}
ACTIONS = (
    Action("memory", "list", ("memory", "list"), "every memory with its status and evidence"),
    Action("memory", "extract", ("memory", "extract"),
           "store the repairs in packs' revisions as evidence",
           (Arg("packs", "Which packs? (run with the current code)", source="pack", many=True),),
           level="confirm", effect="adds evidence folders and candidate memories under memory/"),
    Action("memory", "verify", ("memory", "verify"),
           "replay the evidence with today's checks",
           (Arg("ids", "Which memories? (none: all)", source="memory", many=True,
                required=False),),
           level="confirm", effect="renders every evidence snapshot; a memory whose "
           "evidence no longer holds goes back to candidate", background=True),
    Action("memory", "prune", ("memory", "prune"),
           "replay the evidence and remove what no longer holds",
           (Arg("ids", "Which memories? (none: all)", source="memory", many=True,
                required=False),),
           level="confirm", effect="deletes evidence that no longer replays (extract "
           "skips it from then on) and memories left with none", background=True),
    Action("memory", "publish", ("memory", "publish"),
           "let agents read a verified memory whose recipe is written",
           (Arg("id", "Which memory?", source="verified-memory"),),
           level="confirm", effect="every later draw session can read this recipe"),
)  # fmt: skip


def register(commands: Any) -> None:
    memory = commands.add_parser(
        "memory",
        help="verified repair recipes: extract them from packs, verify, publish",
    )
    memory.add_argument(
        "--dir", type=Path, help="the memory folder (default: <home>/memory)"
    )
    steps = memory.add_subparsers(dest="action", required=True)
    steps.add_parser("list", help="every memory with its status and evidence")
    extracted = steps.add_parser(
        "extract", help="store the repairs in packs' revisions as evidence"
    )
    extracted.add_argument("packs", nargs="+", type=Path)
    verified = steps.add_parser(
        "verify", help="replay the evidence with today's checks (browser)"
    )
    verified.add_argument("ids", nargs="*", help="memories to verify (default: all)")
    pruned = steps.add_parser(
        "prune", help="replay the evidence and remove what no longer holds (browser)"
    )
    pruned.add_argument("ids", nargs="*", help="memories to prune (default: all)")
    published = steps.add_parser(
        "publish", help="let agents read a verified memory whose recipe is written"
    )
    published.add_argument("id")
    memory.set_defaults(handler=_memory)


def _memory(args: argparse.Namespace) -> int:
    from figo.memory.lifecycle import extract, publish
    from figo.memory.store import MemoryStore
    from figo.pack import Pack
    from figo.utils.config import memory_dir

    store = MemoryStore((args.dir or memory_dir()).resolve())
    if args.action == "list":
        rows = [{"id": m.id, "check": m.check, "status": m.status,
                 "evidence": len(m.evidence), "unwritten": m.unwritten()}
                for m in store.all()]  # fmt: skip
        show(table(rows, ["id", "check", "status", "evidence", "unwritten"]) if rows
             else "No memories yet: `/figo-memory extract` mines a pack.", rows)  # fmt: skip
    elif args.action == "extract":
        rows = []
        for root in args.packs:
            result = extract(store, Pack.open(root.resolve()))
            rows.append({"pack": root.name, "added": sum(map(len, result.added.values())),
                         "memories": list(result.added), "already_stored": result.known,
                         "skipped": result.skipped})  # fmt: skip
        show(
            table(rows, ["pack", "added", "memories", "already_stored", "skipped"]),
            rows,
        )
    elif args.action == "verify":
        from figo.canvas.render import open_renderer
        from figo.memory.verify import verify

        memories = [store.get(i) for i in args.ids] if args.ids else store.all()
        rows = []
        with open_renderer() as renderer:
            for memory in memories:
                replays = verify(store, memory, renderer)
                rows.append({"id": memory.id, "status": memory.status,
                             "holds": f"{sum(r.holds for r in replays)}/{len(replays)}",
                             "failed": [r.evidence for r in replays if not r.holds]})  # fmt: skip
        show(table(rows, ["id", "status", "holds", "failed"]), rows)
    elif args.action == "prune":
        from figo.canvas.render import open_renderer
        from figo.memory.verify import prune

        memories = [store.get(i) for i in args.ids] if args.ids else store.all()
        rows = []
        with open_renderer() as renderer:
            for memory in memories:
                removed = prune(store, memory, renderer)
                rows.append({"id": memory.id, "status": memory.status if memory.evidence
                             else "deleted", "evidence": len(memory.evidence),
                             "removed": [r.evidence for r in removed]})  # fmt: skip
        show(table(rows, ["id", "status", "evidence", "removed"]), rows)
    else:
        try:
            memory = publish(store, args.id)
        except KeyError as exc:
            raise ValueError(str(exc).strip("'\"")) from exc
        show(f"Published {memory.id}: draw sessions can read it now.",
             {"id": memory.id, "status": memory.status})  # fmt: skip
    return 0
