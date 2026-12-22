"""figo's MCP server, offline: a real ``figo mcp serve`` child over stdio,
talking to a live toolkit through the unix socket."""

from __future__ import annotations

import json
import subprocess
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from figo.planner.mcp import McpBridge
from figo.tools.base import ToolResult, tool
from figo.tools.file_tools import FileAccess
from figo.tools.toolkit import Toolkit, Verdict


class DemoToolkit(Toolkit):
    """One image tool and a gate that always fails, to see both cross MCP."""

    def __init__(self, access: FileAccess) -> None:
        super().__init__(access=access)
        self.add_tool(self.look)

    @tool(readonly=True)
    def look(self) -> ToolResult:
        """Show a picture."""
        return ToolResult(data={"seen": True}, images=[b"\x89PNG\r\n\x1a\n"])

    def verdict(self) -> Verdict:
        return Verdict(passed=False, findings=[{"check": "demo", "severity": "error",
                                                "message": "not yet"}])  # fmt: skip


class McpClient:
    """An MCP stdio client for the test: one JSON-RPC request per call."""

    def __init__(self, bridge: McpBridge, cwd: Path) -> None:
        self._process = subprocess.Popen(
            bridge.command(),
            cwd=cwd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
            encoding="utf-8",
        )
        self._id = 0

    def request(self, method: str, params: dict[str, Any] | None = None) -> Any:
        assert self._process.stdin is not None and self._process.stdout is not None
        self._id += 1
        message = {"jsonrpc": "2.0", "id": self._id, "method": method}
        if params is not None:
            message["params"] = params
        self._process.stdin.write(json.dumps(message) + "\n")
        self._process.stdin.flush()
        reply = json.loads(self._process.stdout.readline())
        assert reply["id"] == self._id
        return reply

    def close(self) -> None:
        assert self._process.stdin is not None
        self._process.stdin.close()
        self._process.wait(timeout=10)


@contextmanager
def _client(bridge: McpBridge, cwd: Path) -> Iterator[McpClient]:
    client = McpClient(bridge, cwd)
    try:
        yield client
    finally:
        client.close()


def _toolkit(root: Path) -> DemoToolkit:
    access = FileAccess(
        base_dir=root,
        read_roots=(root,),
        write_roots=(root,),
        protected=lambda: (root / "spec.json",),
    )
    return DemoToolkit(access)


def test_the_mcp_server_lists_and_calls_the_toolkit(tmp_path: Path) -> None:
    root = tmp_path / "pack"
    root.mkdir()
    toolkit = _toolkit(root)
    with (
        McpBridge(toolkit, tmp_path).serving() as bridge,
        _client(bridge, tmp_path) as client,
    ):
        init = client.request(
            "initialize",
            {"protocolVersion": "2025-06-18", "capabilities": {},
             "clientInfo": {"name": "test", "version": "0"}},
        )  # fmt: skip
        assert init["result"]["protocolVersion"] == "2025-06-18"
        assert init["result"]["capabilities"]["tools"] == {"listChanged": False}

        listed = client.request("tools/list")
        names = [tool["name"] for tool in listed["result"]["tools"]]
        assert names == [t.name for t in toolkit.list_tools()]
        assert "finish" in names and "write_text_file" in names

        image = client.request(
            "tools/call", {"name": "look", "arguments": {}}
        )  # fmt: skip
        content = image["result"]["content"]
        assert content[0]["type"] == "text"
        assert json.loads(content[0]["text"]) == {"seen": True}
        assert content[1] == {
            "type": "image",
            "data": "iVBORw0KGgo=",
            "mimeType": "image/png",
        }
        assert image["result"]["isError"] is False

        wrote = client.request(
            "tools/call",
            {
                "name": "write_text_file",
                "arguments": {"path": "a.txt", "content": "hi"},
            },
        )
        assert wrote["result"]["isError"] is False
        assert (root / "a.txt").read_text(encoding="utf-8") == "hi"

        refused = client.request(
            "tools/call",
            {"name": "write_text_file",
             "arguments": {"path": "spec.json", "content": "{}"}},
        )  # fmt: skip
        assert refused["result"]["isError"] is True
        assert json.loads(refused["result"]["content"][0]["text"])["error"]["code"] == (
            "permission_denied"
        )
        assert not (root / "spec.json").exists()

        finished = client.request(
            "tools/call",
            {"name": "finish", "arguments": {"status": "success", "summary": "done"}},
        )
        assert finished["result"]["isError"] is True
        assert "finish_refused" in finished["result"]["content"][0]["text"]
        assert toolkit.finish_result is None


def test_the_socket_refuses_a_bad_token(tmp_path: Path) -> None:
    toolkit = _toolkit(tmp_path)
    with McpBridge(toolkit, tmp_path).serving() as bridge:
        from figo.planner.mcp import call_bridge

        reply = call_bridge(bridge.endpoint, "wrong", "finish", {})
    assert reply["isError"] is True
    assert "bad token" in reply["content"][0]["text"]
    assert toolkit.tool_counts["finish"] == 0


def test_an_unknown_mcp_method_is_an_error(tmp_path: Path) -> None:
    toolkit = _toolkit(tmp_path)
    with (
        McpBridge(toolkit, tmp_path).serving() as bridge,
        _client(bridge, tmp_path) as client,
    ):
        reply = client.request("resources/list")
    assert reply["error"]["code"] == -32601


def test_on_windows_the_bridge_uses_loopback_tcp(
    tmp_path: Path, monkeypatch: Any
) -> None:
    """Windows has no reliable unix socket path; the bridge binds 127.0.0.1."""
    import figo.planner.mcp as mcp_module

    monkeypatch.setattr(mcp_module, "_use_tcp", lambda: True)
    toolkit = _toolkit(tmp_path)
    with McpBridge(toolkit, tmp_path).serving() as bridge:
        assert bridge._address is not None
        assert bridge._address[0] == "127.0.0.1"
        command = bridge.command()
        assert "--host" in command and "--port" in command
        assert "--socket" not in command
        with _client(bridge, tmp_path) as client:
            listed = client.request("tools/list")
            assert "look" in [tool["name"] for tool in listed["result"]["tools"]]
            image = client.request("tools/call", {"name": "look", "arguments": {}})
            assert image["result"]["content"][1]["type"] == "image"
    assert not bridge.socket_path.exists()
