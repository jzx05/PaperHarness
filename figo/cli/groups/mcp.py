"""``figo mcp serve``: figo's toolkit as an MCP stdio server.

Not for people to run: an external agent CLI (Codex, DSH, WorkBuddy) starts
it as its MCP server when figo runs that CLI as the planner
(``figo.planner.mcp``). It has no catalog action and no help entry.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

HELP: dict[str, str] = {}
ACTIONS: tuple = ()

_INTERNAL = "internal: set by the figo process that owns the toolkit"


def register(commands: Any) -> None:
    mcp = commands.add_parser("mcp", help="figo's MCP server for external agents")
    steps = mcp.add_subparsers(dest="action", required=True)
    serve = steps.add_parser("serve", help="serve the toolkit over stdio (internal)")
    serve.add_argument("--socket", type=Path, help=_INTERNAL)
    serve.add_argument("--host", help=_INTERNAL)
    serve.add_argument("--port", type=int, help=_INTERNAL)
    serve.add_argument("--token", required=True, help=_INTERNAL)
    serve.add_argument("--tools", type=Path, required=True, help=_INTERNAL)
    serve.set_defaults(handler=_serve)


def _serve(args: Any) -> int:
    from figo.planner.mcp import serve

    if args.socket is None and args.port is None:
        raise ValueError("figo mcp serve needs --socket or --port")
    return serve(args.token, args.tools, args.socket, args.host, args.port)
