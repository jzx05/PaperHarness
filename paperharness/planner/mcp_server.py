"""Expose a toolkit as an MCP server over stdio or streamable HTTP.

* stdio: lets any MCP client (an interactive Claude Code or Codex session,
  an IDE) use the harness tools on a workspace. See ``paperharness mcp``.
* HTTP: an in-process server for the Codex SDK, which reaches MCP servers by
  URL; the toolkit and its renderer stay in this process.

Both serve the same declarations; the toolkit validates arguments.
"""

from __future__ import annotations

import socket
import threading
import time
from typing import Any

from paperharness import __version__
from paperharness.planner.base import (
    MCP_SERVER_NAME,
    call_tool_async,
    mcp_content,
    strip_mcp_prefix,
)
from paperharness.tools.toolkit import Toolkit
from paperharness.utils.logging import get_logger

logger = get_logger("mcp")


def build_server(toolkit: Toolkit, *, instructions: str | None = None) -> Any:
    """Build a low-level MCP server whose tools are the toolkit's declarations.

    ``instructions`` is sent in the MCP initialize result; clients such as
    DeepSeek Harness add it to the system prompt.
    """
    from mcp import types
    from mcp.server.lowlevel import Server

    server: Server = Server(
        MCP_SERVER_NAME, version=__version__, instructions=instructions
    )

    @server.list_tools()
    async def _list_tools() -> list[types.Tool]:
        return [
            types.Tool(
                name=item.name,
                description=item.description,
                inputSchema=item.input_schema,
            )
            for item in toolkit.list_tools()
        ]

    @server.call_tool(validate_input=False)
    async def _call_tool(name: str, arguments: dict[str, Any]) -> types.CallToolResult:
        result = await call_tool_async(toolkit, strip_mcp_prefix(name), arguments or {})
        return types.CallToolResult(
            content=mcp_content(result), isError=result.is_error
        )

    return server


async def serve_stdio(toolkit: Toolkit) -> None:
    """Serve the toolkit over stdio until the client disconnects."""
    from mcp.server.stdio import stdio_server

    server = build_server(toolkit)
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream, write_stream, server.create_initialization_options()
        )


class HttpMcpServer:
    """Streamable-HTTP MCP server on a background thread bound to 127.0.0.1."""

    def __init__(
        self,
        toolkit: Toolkit,
        *,
        host: str = "127.0.0.1",
        path: str = "/mcp",
        instructions: str | None = None,
    ) -> None:
        self._toolkit = toolkit
        self._instructions = instructions
        self._host = host
        self._path = path
        self._port = _free_port(host)
        self._server: Any = None
        self._thread: threading.Thread | None = None

    @property
    def url(self) -> str:
        return f"http://{self._host}:{self._port}{self._path}"

    def start(self, *, timeout_s: float = 30.0) -> str:
        """Start serving and return the URL once the server accepts connections."""
        import uvicorn
        from mcp.server.streamable_http_manager import StreamableHTTPSessionManager

        manager = StreamableHTTPSessionManager(
            app=build_server(self._toolkit, instructions=self._instructions),
            stateless=True,
            json_response=True,
        )

        async def app(scope: dict[str, Any], receive: Any, send: Any) -> None:
            if scope["type"] == "lifespan":
                await receive()
                async with manager.run():
                    await send({"type": "lifespan.startup.complete"})
                    await receive()
                    await send({"type": "lifespan.shutdown.complete"})
            elif scope["type"] == "http":
                await manager.handle_request(scope, receive, send)

        config = uvicorn.Config(
            app,
            host=self._host,
            port=self._port,
            log_level="warning",
            access_log=False,
            lifespan="on",
        )
        self._server = uvicorn.Server(config)
        self._thread = threading.Thread(
            target=self._server.run, name="mcp-http", daemon=True
        )
        self._thread.start()
        deadline = time.monotonic() + timeout_s
        while not self._server.started:
            if not self._thread.is_alive() or time.monotonic() > deadline:
                raise RuntimeError("MCP HTTP server failed to start")
            time.sleep(0.05)
        logger.info("MCP HTTP server ready at %s", self.url)
        return self.url

    def stop(self, *, timeout_s: float = 5.0) -> None:
        """Stop the server and join its thread."""
        if self._server is not None:
            self._server.should_exit = True
        if self._thread is not None:
            self._thread.join(timeout=timeout_s)
        self._server = self._thread = None


def _free_port(host: str) -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind((host, 0))
        return int(probe.getsockname()[1])
