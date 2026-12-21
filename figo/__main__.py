"""``python -m figo``: the CLI, so an external agent can start figo's MCP
server as ``<figo's python> -m figo mcp serve ...`` (``figo.planner.mcp``)."""

from __future__ import annotations

import sys

from figo.cli.main import main

if __name__ == "__main__":
    sys.exit(main())
