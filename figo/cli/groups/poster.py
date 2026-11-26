"""``figo poster``: the poster task (M11, design §21); for now its fill phase.

``figo poster fill <run>`` runs the fill loop's agent on a prepared run
directory (:mod:`figo.poster.pack`). It needs pi's agent, so it runs under pi
(``/figo-poster``) and has no catalog action;
``figo poster print <run>``
prints the run's current poster to PDF.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from figo.cli.output import fields, show
from figo.utils.logging import setup_logging

HELP: dict[str, str] = {}
ACTIONS: tuple = ()


def register(commands: Any) -> None:
    poster = commands.add_parser("poster", help="the poster task (in pi: /figo-poster)")
    steps = poster.add_subparsers(dest="action", required=True)
    fill = steps.add_parser(
        "fill", help="fill a prepared poster run until its gate passes"
    )
    fill.add_argument(
        "run", type=Path, help="the run folder (template.html, cards/, ...)"
    )
    fill.set_defaults(handler=_fill, runs_in_pi=True)
    printed = steps.add_parser(
        "print", help="print a poster run's current poster to PDF"
    )
    printed.add_argument("run", type=Path, help="the run folder")
    printed.set_defaults(handler=_print)


def _fill(args: argparse.Namespace) -> int:
    from figo.canvas.render import open_renderer
    from figo.poster.pack import PosterPack
    from figo.poster.session import fill_session

    run = PosterPack.open(args.run)
    setup_logging(args.log_level, run.root / "figo.log")
    from figo.planner.pi import connect

    bridge = connect()
    bridge.request("pack", {"pack": str(run.root), "progress": {"status": "filling"}})
    with open_renderer() as renderer:
        outcome = fill_session(run, renderer, events=bridge.event)
    picture = run.revision(outcome["rounds"]) / "poster.png"
    summary = {
        "status": "passed" if outcome["passed"] else "failed",
        "run": str(run.root),
        "rounds": outcome["rounds"],
        "gate": {"passed": outcome["passed"]},
        "elapsed_s": round(outcome["elapsed_s"], 1),
        "cost_usd": round(
            (outcome.get("planner_stats") or {}).get("total_cost_usd") or 0, 4
        ),
        "poster": str(picture),
        "next": f'`figo poster print "{run.root}"` prints it',
        "findings": outcome["findings"][:10],
    }
    if bridge is not None:
        bridge.notify("summary", summary)
    show(fields(summary), summary, images=[picture] if picture.is_file() else [])
    return 0 if outcome["passed"] else 1


def _print(args: argparse.Namespace) -> int:
    from figo.canvas.render import open_renderer
    from figo.poster.fill import print_page
    from figo.poster.pack import PosterPack

    run = PosterPack.open(args.run)
    with open_renderer() as renderer:
        output = print_page(run, renderer)
    if output.error:
        raise ValueError(f"printing failed: {output.error}")
    pdf = run.save_pdf(output.pdf)
    summary = {
        "pdf": str(pdf),
        "pages": len(output.pages),
        "fits": output.fits_canvas(),
    }
    show(fields(summary), summary)
    return 0 if output.fits_canvas() else 1
