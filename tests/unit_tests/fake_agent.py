"""A fake Codex CLI for offline tests of the external-agent planner.

Run as ``codex`` (``FIGO_CODEX=<this file>``). It reads the codex argv figo
builds, starts the MCP server named by ``-c mcp_servers.figo.*``, speaks MCP
to it over stdio, and prints codex-style JSONL events. What it calls comes
from ``FAKE_AGENT_PLAN``, a JSON list per turn of tool names:
``[["finish"], ["fix", "finish"]]`` calls ``finish`` on the first turn and
``fix`` then ``finish`` on the resumed one. ``FAKE_AGENT_FAIL=1`` exits 1 with
an error message instead.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from typing import Any


def _override(argv: list[str], key: str) -> str | None:
    for index, arg in enumerate(argv):
        if arg == "-c" and index + 1 < len(argv):
            pair = argv[index + 1]
            if pair.startswith(key + "="):
                return pair[len(key) + 1 :]
    return None


def _mcp_call(
    process: subprocess.Popen[str], request_id: int, method: str, params: dict[str, Any]
) -> dict[str, Any]:
    assert process.stdin is not None and process.stdout is not None
    message = {"jsonrpc": "2.0", "id": request_id, "method": method, "params": params}
    process.stdin.write(json.dumps(message) + "\n")
    process.stdin.flush()
    return json.loads(process.stdout.readline())


def main() -> int:
    argv = sys.argv[1:]
    if os.environ.get("FAKE_AGENT_FAIL"):
        print("fake agent: model request failed", file=sys.stderr)
        return 1
    command = json.loads(_override(argv, "mcp_servers.figo.command") or '"figo"')
    args = json.loads(_override(argv, "mcp_servers.figo.args") or "[]")
    plan = json.loads(os.environ.get("FAKE_AGENT_PLAN") or "[[]]")
    turn = 1 if "resume" in argv else 0
    calls = plan[turn] if turn < len(plan) else []
    thread = argv[argv.index("resume") + 1] if "resume" in argv else "thread-1"
    print(json.dumps({"type": "thread.started", "thread_id": thread}), flush=True)

    server = subprocess.Popen(
        [command, *args],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
        encoding="utf-8",
    )
    try:
        _mcp_call(server, 1, "initialize", {"protocolVersion": "2025-06-18"})
        listed = _mcp_call(server, 2, "tools/list", {})
        names = {tool["name"] for tool in listed["result"]["tools"]}
        for offset, name in enumerate(calls):
            if name not in names:
                print(
                    json.dumps({"type": "error", "message": f"no tool {name}"}),
                    flush=True,
                )
                return 1
            arguments = (
                {"status": "success", "summary": "done"} if name == "finish" else {}
            )
            reply = _mcp_call(
                server,
                3 + offset,
                "tools/call",
                {"name": name, "arguments": arguments},
            )
            print(
                json.dumps(
                    {
                        "type": "item.completed",
                        "item": {
                            "type": "mcp_tool_call",
                            "server": "figo",
                            "tool": name,
                            "arguments": arguments,
                            "result": reply["result"],
                        },
                    }
                ),
                flush=True,
            )
    finally:
        assert server.stdin is not None
        server.stdin.close()
        server.wait(timeout=10)
    print(
        json.dumps(
            {
                "type": "item.completed",
                "item": {"type": "agent_message", "text": "done"},
            }
        ),
        flush=True,
    )
    print(
        json.dumps(
            {"type": "turn.completed", "usage": {"input_tokens": 3, "output_tokens": 2}}
        ),
        flush=True,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
