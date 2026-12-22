"""The toolkit as an MCP server, for external agent CLIs (Codex, DSH, WorkBuddy).

A planner that runs an external agent CLI (``figo.planner.cli_agent``) hands
the agent figo's tools the standard way: the CLI starts ``figo mcp serve`` as
its MCP server over stdio, and that process answers ``tools/list`` from the
run's ``mcp_tools.json`` and forwards every ``tools/call`` to the figo process,
which owns the live :class:`~figo.tools.toolkit.Toolkit`.

The two processes talk over a unix socket in the run directory, one JSON
object per line: the child sends ``{"token", "name", "arguments"}`` and the
parent answers ``{"content": [...], "is_error": bool}`` (or ``{"error": ...}``).
The child only forwards; every call runs on the parent's toolkit, so the
toolkit's lock, validation, observation, gate and revision history are the
same ones pi uses. The figo file tools (``read_text_file``, ``write_text_file``,
``list_dir``, ``view_image``) enforce the path policy themselves through
:class:`~figo.tools.file_tools.FileAccess`, so no host hook is needed for it.

The MCP stdio protocol is newline-delimited JSON-RPC 2.0; only the methods an
agent needs are answered (``initialize``, ``ping``, ``tools/list``,
``tools/call``). It is implemented here without the ``mcp`` SDK so figo keeps
its dependencies and works offline.
"""

from __future__ import annotations

import json
import os
import secrets
import socket
import sys
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from figo import __version__
from figo.planner.base import content_blocks
from figo.tools.toolkit import Toolkit
from figo.utils.logging import get_logger

logger = get_logger("mcp")

#: Protocol revisions this server speaks. The client proposes one in
#: ``initialize``; it is echoed when known, else the first is returned.
PROTOCOL_VERSIONS = ("2025-06-18", "2025-03-26", "2024-11-05")
LATEST_PROTOCOL = PROTOCOL_VERSIONS[0]


def _use_tcp() -> bool:
    """Windows listens on loopback TCP; everywhere else a unix socket."""
    return os.name == "nt"


class McpBridge:
    """Serves one toolkit to ``figo mcp serve`` children for one agent session.

    On Linux and macOS the listener is a unix socket under the run directory
    (mode 0600); on Windows it is a loopback TCP port, because AF_UNIX paths
    are limited to 108 characters there and may be blocked by policy. Either
    way the token is checked on every call. :meth:`command` is the agent
    CLI's stdio MCP server argv; leaving the context stops the listener.
    """

    def __init__(self, toolkit: Toolkit, run_dir: Path) -> None:
        self._toolkit = toolkit
        self._run_dir = run_dir
        self.socket_path = run_dir / "mcp.sock"
        self.tools_path = run_dir / "mcp_tools.json"
        self._token = secrets.token_urlsafe(24)
        self._server: socket.socket | None = None
        self._address: tuple[str, int] | None = None
        self._stop = threading.Event()
        self._threads: list[threading.Thread] = []

    @property
    def endpoint(self) -> Path | tuple[str, int]:
        """Where the bridge listens while serving: a TCP address on Windows,
        the unix socket path elsewhere."""
        return self._address if self._address is not None else self.socket_path

    def command(self) -> list[str]:
        """The argv of the MCP server the agent CLI starts (figo's own Python)."""
        if self._address is not None:
            endpoint = ["--host", self._address[0], "--port", str(self._address[1])]
        else:
            endpoint = ["--socket", str(self.socket_path)]
        return [
            sys.executable,
            "-m",
            "figo",
            "mcp",
            "serve",
            *endpoint,
            "--token",
            self._token,
            "--tools",
            str(self.tools_path),
        ]

    @contextmanager
    def serving(self) -> Iterator[McpBridge]:
        self._run_dir.mkdir(parents=True, exist_ok=True)
        tools = [
            {
                "name": t.name,
                "description": t.description,
                "inputSchema": t.input_schema,
            }
            for t in self._toolkit.list_tools()
        ]
        self.tools_path.write_text(
            json.dumps(tools, ensure_ascii=False), encoding="utf-8"
        )
        if _use_tcp():
            server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            server.bind(("127.0.0.1", 0))
            self._address = server.getsockname()[:2]
        else:
            if self.socket_path.exists():
                self.socket_path.unlink()
            server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            server.bind(str(self.socket_path))
            self.socket_path.chmod(0o600)
        server.listen(8)
        server.settimeout(0.2)
        self._server = server
        self._stop.clear()
        listener = threading.Thread(target=self._accept, name="figo-mcp", daemon=True)
        listener.start()
        try:
            yield self
        finally:
            self._stop.set()
            listener.join(timeout=5)
            for thread in self._threads:
                thread.join(timeout=5)
            server.close()
            self._address = None
            if not _use_tcp() and self.socket_path.exists():
                self.socket_path.unlink()

    def _accept(self) -> None:
        assert self._server is not None
        while not self._stop.is_set():
            try:
                connection, _ = self._server.accept()
            except TimeoutError:
                continue
            except OSError:
                return
            thread = threading.Thread(
                target=self._serve_connection, args=(connection,), daemon=True
            )
            self._threads.append(thread)
            thread.start()

    def _serve_connection(self, connection: socket.socket) -> None:
        with connection, connection.makefile("r", encoding="utf-8") as reader:
            for line in reader:
                if not line.strip():
                    continue
                try:
                    reply = self._answer(json.loads(line))
                except Exception as exc:
                    logger.exception("MCP call failed")
                    reply = {"error": f"{type(exc).__name__}: {exc}"}
                connection.sendall(
                    (json.dumps(reply, ensure_ascii=False, default=str) + "\n").encode()
                )

    def _answer(self, message: dict[str, Any]) -> dict[str, Any]:
        if not secrets.compare_digest(str(message.get("token", "")), self._token):
            return {"error": "bad token"}
        result = self._toolkit.execute_tool(
            str(message.get("name", "")), message.get("arguments") or {}
        )
        return {"content": content_blocks(result), "is_error": result.is_error}


Endpoint = Path | tuple[str, int]


def call_bridge(
    endpoint: Endpoint, token: str, name: str, arguments: dict[str, Any]
) -> dict[str, Any]:
    """One ``tools/call`` forwarded to the figo process; the MCP result."""
    request = {"token": token, "name": name, "arguments": arguments}
    if isinstance(endpoint, tuple):
        family = socket.AF_INET
        target: str | tuple[str, int] = endpoint
    else:
        family = socket.AF_UNIX
        target = str(endpoint)
    with socket.socket(family, socket.SOCK_STREAM) as client:
        client.settimeout(600)
        client.connect(target)
        client.sendall((json.dumps(request, ensure_ascii=False) + "\n").encode())
        with client.makefile("r", encoding="utf-8") as reader:
            reply = json.loads(reader.readline())
    if "error" in reply:
        return {
            "content": [
                {"type": "text", "text": json.dumps({"error": reply["error"]})}
            ],
            "isError": True,
        }
    return {"content": reply["content"], "isError": bool(reply.get("is_error"))}


def serve(
    token: str,
    tools_path: Path,
    socket_path: Path | None = None,
    host: str | None = None,
    port: int | None = None,
) -> int:
    """The MCP stdio server process: the agent CLI's ``tools`` server.

    Reads JSON-RPC messages from stdin and writes answers to stdout, one JSON
    object per line. Nothing else may be written to stdout in this process.
    """
    tools = json.loads(tools_path.read_text(encoding="utf-8"))
    endpoint: Endpoint = (
        (host or "127.0.0.1", int(port)) if port is not None else Path(str(socket_path))
    )
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            continue
        method = message.get("method")
        request_id = message.get("id")
        if method is None:
            continue  # a response to something we never sent
        if request_id is None:
            continue  # a notification (``notifications/initialized``, ...)
        try:
            result = _handle(
                method, message.get("params") or {}, tools, endpoint, token
            )
            reply: dict[str, Any] = {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": result,
            }
        except _MethodNotFound as exc:
            reply = {
                "jsonrpc": "2.0",
                "id": request_id,
                "error": {"code": -32601, "message": str(exc)},
            }
        except Exception as exc:
            reply = {
                "jsonrpc": "2.0",
                "id": request_id,
                "error": {"code": -32603, "message": f"{type(exc).__name__}: {exc}"},
            }
        sys.stdout.write(json.dumps(reply, ensure_ascii=False, default=str) + "\n")
        sys.stdout.flush()
    return 0


class _MethodNotFound(LookupError):
    pass


def _handle(
    method: str,
    params: dict[str, Any],
    tools: list[dict[str, Any]],
    endpoint: Endpoint,
    token: str,
) -> dict[str, Any]:
    if method == "initialize":
        requested = params.get("protocolVersion")
        version = requested if requested in PROTOCOL_VERSIONS else LATEST_PROTOCOL
        return {
            "protocolVersion": version,
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": "figo", "version": __version__},
        }
    if method == "ping":
        return {}
    if method == "tools/list":
        return {"tools": tools}
    if method == "tools/call":
        return call_bridge(
            endpoint,
            token,
            str(params.get("name", "")),
            params.get("arguments") or {},
        )
    raise _MethodNotFound(f"method not found: {method}")
