"""``figo library``: fill, label, read, list, prune, and measure the exemplar library."""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
from typing import Any

from figo.cli import args as types
from figo.cli.catalog import Action, Arg
from figo.cli.output import show, table

SOURCES = ("paperbanana-ref", "figurebench-dev")
JUDGE = Arg("--model", "Which judge reads?", source="judge", required=False)
HELP = {
    "library": "the exemplar library: list, label, analyze, index, import, prune, eval"
}
ACTIONS = (
    Action("library", "list", ("library", "list"),
           "count the figures by source, topic, structure, and review"),
    Action("library", "label", ("library", "label"),
           "read each unlabeled figure's topics and structure with the judge",
           (JUDGE,), level="confirm",
           effect="one judge question per unlabeled figure (paid)", background=True),
    Action("library", "analyze", ("library", "analyze"),
           "read how each kept figure is drawn, once, with the judge",
           (JUDGE,), level="confirm",
           effect="one judge question per figure not yet read (paid)", background=True),
    Action("library", "index", ("library", "index"),
           "read the palette of each kept figure, once, from its pixels"),
    Action("library", "import", ("library", "import"), "add a source's figures",
           (Arg("source", "Which source?", options=SOURCES),
            Arg("--images", "figurebench-dev: its downloaded image folder", required=False)),
           level="confirm", effect="downloads the source and adds its figures, unreviewed",
           background=True),
    Action("library", "eval", ("library", "eval"),
           "measure the search: structure and topic precision, and your labels"),
    Action("library", "prune", ("library", "prune"),
           "delete a source's figures that were not kept",
           (Arg("source", "Which source?", options=SOURCES),),
           level="confirm", effect="deletes the figures of that source not marked keep"),
)  # fmt: skip


def register(commands: Any) -> None:
    library = commands.add_parser(
        "library", help="the exemplar library: other papers' method figures"
    )
    actions = library.add_subparsers(dest="action", required=True)
    imported = actions.add_parser(
        "import",
        help="add a source: paperbanana-ref (PaperBanana-Bench's reference split), "
        "or figurebench-dev (FigureBench's development split, images downloaded first)",
    )
    imported.add_argument("source", choices=SOURCES)
    imported.add_argument(
        "--images",
        type=Path,
        help="figurebench-dev: the folder of its downloaded images",
    )
    imported.add_argument(
        "--since",
        default="",
        type=types.arxiv_month,
        metavar="YYMM",
        help="figurebench-dev: keep papers from this arXiv month on, e.g. 2401",
    )
    labeled = actions.add_parser(
        "label", help="read each figure's topics and structure with the judge's model"
    )
    labeled.add_argument(
        "--relabel", action="store_true", help="label every figure again"
    )
    labeled.add_argument(
        "--model", help="a judge in [[eval.judges]] (default: the first)"
    )
    actions.add_parser(
        "list", help="count the figures by source, topic, structure, and review"
    )
    analyzed = actions.add_parser(
        "analyze",
        help="read how each kept figure is drawn, once, with the judge's model",
    )
    analyzed.add_argument("--id", action="append", help="only this figure (repeatable)")
    analyzed.add_argument("--redo", action="store_true", help="read figures again")
    analyzed.add_argument(
        "--model", help="a judge in [[eval.judges]] (default: the first)"
    )
    actions.add_parser(
        "eval",
        help="measure the search (docs/retrieval.md): take your answers, write "
        "sheets for what is unlabeled, and report each retriever",
    )
    indexed = actions.add_parser(
        "index", help="read the palette of each kept figure, once, from its pixels"
    )
    indexed.add_argument("--redo", action="store_true", help="read every figure again")
    pruned = actions.add_parser(
        "prune",
        help="delete a source's figures that were not kept (dropped or unreviewed)",
    )
    pruned.add_argument("source", help="e.g. paperbanana-ref")
    library.set_defaults(handler=_library)


def _consult(model: str | None) -> Any:
    """The library's reader: the named judge of ``[[eval.judges]]``, else the first."""
    from figo.evaluation.judge import Judge

    return Judge.from_config(model).consult


def _library(args: argparse.Namespace) -> int:
    from figo.library.store import Library

    library = Library.default()
    if args.action == "analyze":
        from figo.figure.prompts import SKILLS_DIR
        from figo.library.sources import analyze
        from figo.skills import load_skills, section

        # The figure task's skill says what to read, so the rule lives once.
        (reader,) = [s for s in load_skills(SKILLS_DIR) if s.name == "read-exemplar"]
        done = analyze(
            library,
            _consult(args.model),
            section(reader, "Read"),
            ids=args.id,
            redo=args.redo,
        )
        show(f"Read {done} figures.", {"analyzed": done})
    elif args.action == "prune":
        doomed = [
            e.id
            for e in library.all()
            if e.source == args.source and e.review != "keep"
        ]
        removed = library.remove(doomed)
        library.save()
        show(
            f"Removed {removed} figures of {args.source}.",
            {"removed": removed, "source": args.source},
        )
    elif args.action == "import":
        from figo.library.sources import import_figurebench_dev, import_paperbanana_ref

        if args.source == "figurebench-dev":
            if args.images is None:
                raise ValueError(
                    "figurebench-dev needs --images, the downloaded image folder"
                )
            added = import_figurebench_dev(library, args.images, since=args.since)
        else:
            added = import_paperbanana_ref(library)
        show(f"Imported {added} figures into {library.root}; review them before use.",
             {"imported": added, "library": str(library.root)})  # fmt: skip
    elif args.action == "index":
        from figo.library.look import index

        done = index(library, redo=args.redo)
        show(f"Read the palette of {done} figures.", {"indexed": done})
    elif args.action == "eval":
        from figo.library import evaluate

        root = evaluate.folder()
        labeled = evaluate.ingest(root)
        waiting = evaluate.write_sheets(library, root)
        rows = evaluate.report(library, root)
        note = (
            f"{waiting} figures await your label: see {root / 'answers.md'}."
            if waiting
            else "Every result is labeled."
        )
        columns = ["retriever", "structure", "topic", "usable", "unlabeled"]
        show(
            f"Labeled {labeled} figures. {note}\n\n{table(rows, columns)}",
            {"labeled": labeled, "waiting": waiting, "retrievers": rows},
        )
    elif args.action == "label":
        from figo.library.sources import label

        done = label(library, _consult(args.model), relabel=args.relabel)
        show(f"Labeled {done} figures.", {"labeled": done})
    else:
        items = library.all()
        counts = {
            "sources": Counter(e.source for e in items),
            "topics": Counter(e.topic for e in items),
            "structures": Counter(e.structure or "unlabeled" for e in items),
            "reviews": library.review_counts(),
        }
        parts = [f"**{len(items)} figures**"]
        for name, counter in counts.items():
            rows = [
                {name: key, "figures": n} for key, n in Counter(counter).most_common()
            ]
            parts.append(table(rows, [name, "figures"]))
        show("\n\n".join(parts), {"figures": len(items), **counts})
    return 0
