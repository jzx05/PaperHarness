"""``figo`` command line.

Command groups (:mod:`figo.cli.groups`): ``new`` and ``resume`` run a pack
(pi does, as ``/figo-paper``); ``status`` reads where one stands; ``check``,
``decide``, ``favorite`` act on a pack; ``icons``, ``library``, and
``doctor`` look after everything around runs. ``commands`` and ``choices`` describe them
for the pi extension (:mod:`figo.cli.catalog`), which offers each group as
``/figo-<group>``.

Every handler reports through :func:`figo.cli.output.show`: Markdown in a
terminal, one JSON object with ``--json``. Commands that render own their
renderer: each opens one with ``open_renderer`` before any work starts, so a
missing browser fails before a paid agent session. Exit codes report the
environment's judgement, never the agent's claim; usage and input errors exit
with 2.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections.abc import Sequence

from figo import __version__
from figo.cli import catalog, output
from figo.cli.groups import GROUPS
from figo.utils.logging import get_logger, setup_logging

logger = get_logger("cli")


def main(argv: Sequence[str] | None = None) -> int:
    """Entry point of the ``figo`` command."""
    _utf8_console()
    parser = build_parser()
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    if not getattr(args, "command", None):
        parser.print_help()
        return 2
    output.JSON = args.json
    setup_logging(args.log_level)
    if getattr(args, "agent", None):
        # The backend for every planner this command builds (``build_planner``
        # reads FIGO_AGENT), including sessions started by the pipelines.
        os.environ["FIGO_AGENT"] = args.agent
    if getattr(args, "runs_in_pi", False):
        from figo.planner.base import resolve_backend

        if resolve_backend() == "pi":
            if sys.stdin.isatty():
                # The extension starts figo with pipes; a terminal on stdin
                # means a person typed the command, and the bridge would wait
                # on them forever.
                where = "paper" if args.command in ("new", "resume") else args.command
                parser.error(
                    f"{args.command} runs inside pi: type `/figo-{where} ...` there"
                )
            # Claim stdout for the protocol before anything else writes there.
            from figo.planner.pi import connect

            connect()
        elif sys.stdin.isatty() and not (
            getattr(args, "no_ask", False) or getattr(args, "svg_only", False)
        ):
            # The external CLI runs with stdin closed and there are no pi
            # dialogs, so a person at a terminal must say the defaults answer.
            flag = "--svg-only" if args.command == "edit" else "--no-ask"
            parser.error(
                f"{args.command} with an external agent asks no questions: pass {flag}"
            )
    try:
        return int(args.handler(args) or 0)
    except (ValueError, OSError, RuntimeError) as exc:
        # Expected failures (bad inputs, a missing file or browser, an invalid
        # spec) print one line and exit 2 like argparse errors; the traceback
        # goes to the debug log.
        logger.debug("command failed", exc_info=True)
        parser.exit(2, f"figo: error: {exc}\n")
    return 0


def _utf8_console() -> None:
    """Use UTF-8 on stdin, stdout and stderr, whatever the locale, so paths
    like ``科研项目`` survive pipes (Windows pipes default to the ANSI code
    page, and the pi bridge's JSON lines travel over them)."""
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8", errors="replace")


def build_parser() -> argparse.ArgumentParser:
    assert __doc__ is not None  # the module docstring above
    parser = argparse.ArgumentParser(prog="figo", description=__doc__.splitlines()[0])
    parser.add_argument("--version", action="version", version=f"figo {__version__}")
    parser.add_argument("--log-level", default="INFO")
    parser.add_argument(
        "--json",
        action="store_true",
        help="print one JSON object (how pi runs commands)",
    )
    commands = parser.add_subparsers(dest="command")
    for group in GROUPS:
        group.register(commands)

    described = commands.add_parser("commands", help="the commands pi offers, as JSON")
    described.set_defaults(handler=_commands)
    chosen = commands.add_parser(
        "choices", help="the values a pi picker offers, as JSON"
    )
    chosen.add_argument("source", help=f"one of {', '.join(catalog.SOURCES)}")
    chosen.add_argument("--pack", help="the pack, for choices that depend on it")
    chosen.set_defaults(handler=_choices)
    return parser


def _commands(args: argparse.Namespace) -> int:
    print(json.dumps(catalog.catalog()))
    return 0


def _choices(args: argparse.Namespace) -> int:
    print(json.dumps(catalog.choices(args.source, args.pack), ensure_ascii=False))
    return 0
