"""``figo memory``: what passed runs taught, replayed and counted."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from figo.cli.catalog import Action, Arg
from figo.cli.output import show, table

HELP = {"memory": "memory from passed runs: list, learn from packs, verify, prune"}
ACTIONS = (
    Action("memory", "list", ("memory", "list"),
           "every memory with its kind, level, evidence, and drafts waiting"),
    Action("memory", "learn", ("memory", "learn"),
           "merge what passed packs teach, as a passed run does when it ends",
           (Arg("packs", "Which packs? (passed, run with the current code)",
                source="pack", many=True),),
           level="confirm", effect="adds evidence and records under memory/, and "
           "archives drafts that differ from written records", background=True),
    Action("memory", "verify", ("memory", "verify"),
           "replay the repairs' evidence and count every memory's level again",
           (Arg("ids", "Which memories? (none: all)", source="memory", many=True,
                required=False),),
           level="confirm", effect="renders every repair snapshot; levels may drop, "
           "and a candidate is not read by runs", background=True),
    Action("memory", "prune", ("memory", "prune"),
           "replay the repairs' evidence and remove what no longer holds",
           (Arg("ids", "Which memories? (none: all)", source="memory", many=True,
                required=False),),
           level="confirm", effect="deletes evidence that no longer replays (learn "
           "skips it from then on) and memories left with none", background=True),
)  # fmt: skip


def register(commands: Any) -> None:
    memory = commands.add_parser(
        "memory", help="memory from passed runs: list, learn, verify, prune"
    )
    memory.add_argument(
        "--dir", type=Path, help="the memory folder (default: <home>/memory)"
    )
    steps = memory.add_subparsers(dest="action", required=True)
    steps.add_parser("list", help="every memory with its kind, level, and evidence")
    learned = steps.add_parser(
        "learn", help="merge what passed packs teach into memory (browser)"
    )
    learned.add_argument("packs", nargs="+", type=Path)
    for name, about in (
        ("verify", "replay the repairs' evidence and count levels again (browser)"),
        ("prune", "replay the repairs' evidence and remove what no longer holds"),
    ):
        step = steps.add_parser(name, help=about)
        step.add_argument("ids", nargs="*", help="memories (default: all)")
    memory.set_defaults(handler=_memory)


def _memory(args: argparse.Namespace) -> int:
    from figo.memory.store import MemoryStore
    from figo.utils.config import memory_dir

    store = MemoryStore((args.dir or memory_dir()).resolve())
    if args.action == "list":
        rows = [
            {"id": m.id, "kind": m.kind, "status": m.status, "read": m.readable,
             "evidence": len(m.evidence), "unwritten": m.unwritten() or "-",
             "drafts waiting": len(store.pending(m.id))}
            for m in store.all()
        ]  # fmt: skip
        columns = [
            "id",
            "kind",
            "status",
            "read",
            "evidence",
            "unwritten",
            "drafts waiting",
        ]
        empty = "No memories yet: a passed run, or `/figo-memory learn`, adds them."
        show(table(rows, columns) if rows else empty, rows)
        return 0
    from figo.canvas.render import open_renderer

    with open_renderer() as renderer:
        if args.action == "learn":
            rows = _learn(store, args.packs, renderer)
            show(table(rows, ["pack", "updated", "archived"]), rows)
        else:
            rows = _replay(store, args.ids, renderer, prune=args.action == "prune")
            show(table(rows, ["id", "status", "evidence", "failed"]), rows)
    return 0


def _learn(store: Any, packs: list[Path], renderer: Any) -> list[dict[str, Any]]:
    from figo.figure.gate import replay_context
    from figo.figure.pack import Pack
    from figo.memory.learn import learn

    rows = []
    for root in packs:
        learned = learn(
            store, Pack.open(root.resolve()), renderer, context_for=replay_context
        )
        rows.append({"pack": root.name, "updated": learned.updated or "-",
                     "archived": learned.archived or "-"})  # fmt: skip
    return rows


def _replay(
    store: Any, ids: list[str], renderer: Any, *, prune: bool
) -> list[dict[str, Any]]:
    from figo.figure.gate import replay_context
    from figo.memory import verify

    rows = []
    for memory in [store.get(i) for i in ids] if ids else store.all():
        replays = (verify.prune if prune else verify.verify)(
            store, memory, renderer, replay_context
        )
        failed = [r.evidence for r in replays if not r.holds]
        rows.append({"id": memory.id, "status": memory.status if memory.evidence
                     else "deleted", "evidence": len(memory.evidence),
                     "failed": failed or "-"})  # fmt: skip
    return rows
