"""Planner adapters that can be checked offline: MCP bridges and SDK option builders."""

from __future__ import annotations

import asyncio
import json
import logging
from pathlib import Path

import pytest

from tests.unit_tests.helpers import edge, node, svg_doc

FIGURE = svg_doc(
    node("node-a", 40, 150, 160, 80, "Encoder")
    + node("node-b", 400, 150, 160, 80, "Decoder")
    + edge("edge-a-b", "node-a", "node-b", "M 200 190 L 400 190")
)


def test_in_memory_mcp_session_lists_and_calls_tools(figure_toolkit) -> None:
    pytest.importorskip("mcp")
    from mcp.shared.memory import create_connected_server_and_client_session

    from paperharness.planner.mcp_server import build_server

    toolkit = figure_toolkit(FIGURE)

    async def exercise() -> tuple[set[str], dict, bool]:
        async with create_connected_server_and_client_session(
            build_server(toolkit)
        ) as client:
            listed = await client.list_tools()
            result = await client.call_tool("render", {"note": "via mcp"})
            bad = await client.call_tool("render", {"note": 3})
            return (
                {t.name for t in listed.tools},
                json.loads(result.content[0].text),
                bad.isError,
            )

    names, payload, bad_is_error = asyncio.run(exercise())
    assert {"render", "inspect_objects", "finish"} <= names
    assert payload["report"]["passed"] is True
    assert bad_is_error is True


def test_http_mcp_server_serves_over_loopback(figure_toolkit) -> None:
    pytest.importorskip("uvicorn")
    import httpx
    from mcp import ClientSession
    from mcp.client.streamable_http import streamable_http_client

    from paperharness.planner.mcp_server import HttpMcpServer

    toolkit = figure_toolkit(FIGURE)
    server = HttpMcpServer(toolkit)
    url = server.start()

    async def exercise() -> set[str]:
        # Ignore proxy variables: the server is on loopback.
        async with (
            httpx.AsyncClient(trust_env=False) as http,
            streamable_http_client(url, http_client=http) as (read, write, _),
            ClientSession(read, write) as session,
        ):
            await session.initialize()
            return {t.name for t in (await session.list_tools()).tools}

    try:
        assert "render" in asyncio.run(exercise())
    finally:
        server.stop()


def test_codex_reports_failures_before_its_session_starts(
    figure_toolkit, tmp_path: Path
) -> None:
    pytest.importorskip("uvicorn")
    from paperharness.planner.codex import CodexPlanner

    planner = CodexPlanner(
        cwd=tmp_path,
        transcript_path=tmp_path / "transcript.jsonl",
        effort="not-an-effort",
        timeout_s=60,
    )
    result = planner.solve(
        system_prompt="instructions",
        user_message="draw",
        toolkit=figure_toolkit(FIGURE),
        max_turns=3,
    )
    # Without the SDK the import fails; with it the effort is invalid. Either
    # way the failure must reach the run record instead of vanishing with the
    # worker thread.
    assert result.error is not None
    assert result.finish_result is None


def test_claude_options_match_the_installed_sdk(figure_toolkit, tmp_path: Path) -> None:
    sdk = pytest.importorskip("claude_agent_sdk")
    from paperharness.planner.base import mcp_tool_name
    from paperharness.planner.claude_code import ClaudeCodePlanner

    toolkit = figure_toolkit(FIGURE)
    planner = ClaudeCodePlanner(
        cwd=tmp_path,
        transcript_path=tmp_path / "run" / "t.jsonl",
        effort="low",
        settings_path=tmp_path / "no-settings.json",
        environ={},
    )
    options = planner._options(sdk, "domain instructions", toolkit, max_turns=5)
    assert options.setting_sources == []
    assert options.system_prompt == {"type": "preset", "preset": "claude_code"}
    prompt_file = Path(options.extra_args["append-system-prompt-file"])
    assert prompt_file.read_text(encoding="utf-8") == "domain instructions"
    assert options.env == {}
    assert mcp_tool_name("connect") in options.allowed_tools
    assert "paperharness" in options.mcp_servers


def test_relay_settings_reach_claude_code_without_overriding_the_shell(
    tmp_path: Path,
) -> None:
    from paperharness.planner.claude_code import relay_environment

    settings = tmp_path / "settings.json"
    settings.write_text(
        json.dumps(
            {
                "env": {
                    "ANTHROPIC_BASE_URL": "https://relay.example",
                    "ANTHROPIC_AUTH_TOKEN": "secret-token",
                    "ANTHROPIC_MODEL": "from-settings",
                    "ANTHROPIC_DEFAULT_OPUS_MODEL": "opus-x",
                    "CLAUDE_CODE_EFFORT_LEVEL": "max",
                }
            }
        ),
        encoding="utf-8",
    )
    records: list[logging.LogRecord] = []
    handler = logging.Handler()
    handler.emit = records.append  # type: ignore[method-assign]
    logger = logging.getLogger("paperharness.claude_code")
    level = logger.level
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    try:
        env = relay_environment(settings, environ={"ANTHROPIC_MODEL": "from-shell"})
    finally:
        logger.removeHandler(handler)
        logger.setLevel(level)
    # Relay and model routing pass through; the shell's own value wins.
    assert env == {
        "ANTHROPIC_BASE_URL": "https://relay.example",
        "ANTHROPIC_AUTH_TOKEN": "secret-token",
        "ANTHROPIC_DEFAULT_OPUS_MODEL": "opus-x",
    }
    logged = " ".join(record.getMessage() for record in records)
    assert "ANTHROPIC_AUTH_TOKEN" in logged and "secret-token" not in logged
    assert relay_environment(tmp_path / "missing.json", environ={}) == {}
    settings.write_text("{not json", encoding="utf-8")
    assert relay_environment(settings, environ={}) == {}
