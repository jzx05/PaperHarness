"""Planner adapters that can be checked offline: MCP bridges and SDK option builders."""

from __future__ import annotations

import asyncio
import json
import logging
from pathlib import Path

import pytest

from tests.unit_tests.helpers import GOOD as FIGURE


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
    )
    result = planner.solve(
        system_prompt="instructions",
        user_message="draw",
        toolkit=figure_toolkit(FIGURE),
    )
    # Without the SDK the import fails; with it the effort is invalid. Either
    # way the failure must reach the run record.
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
    options = planner._options(sdk, "domain instructions", toolkit)
    assert options.setting_sources == []
    assert options.max_turns is None and options.max_budget_usd is None
    assert set(options.hooks) == {"PreToolUse", "PostToolUse", "Stop"}
    assert options.system_prompt == {"type": "preset", "preset": "claude_code"}
    prompt_file = Path(options.extra_args["append-system-prompt-file"])
    assert prompt_file.read_text(encoding="utf-8") == "domain instructions"
    assert options.env == {
        "CLAUDE_CODE_EFFORT_LEVEL": "low",
        "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1",
    }
    assert mcp_tool_name("set_attributes") in options.allowed_tools
    assert "paperharness" in options.mcp_servers
    assert "Skill" not in options.tools  # no skills, nothing to load


def test_a_session_with_skills_can_load_them(figure_toolkit, tmp_path: Path) -> None:
    sdk = pytest.importorskip("claude_agent_sdk")
    from paperharness.figure.prompts import phase_skills
    from paperharness.planner.claude_code import ClaudeCodePlanner

    planner = ClaudeCodePlanner(
        cwd=tmp_path, transcript_path=tmp_path / "run" / "t.jsonl",
        builtin_tools=["Read"], skills=phase_skills("spec"),
        settings_path=tmp_path / "no-settings.json", environ={},
    )  # fmt: skip
    options = planner._options(sdk, "x", figure_toolkit(FIGURE))
    # `tools` restricts the built-in tools: without Skill the skills never load.
    assert options.tools == ["Read", "Skill"] and "Skill" in options.allowed_tools
    assert options.skills == ["intent:intent", "image-prompt:image-prompt"]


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


def test_hook_paths_cover_every_file_tool() -> None:
    from paperharness.planner.claude_code import tool_paths

    assert tool_paths("Write", {"file_path": "figure.svg"}) == [Path("figure.svg")]
    assert tool_paths("NotebookEdit", {"notebook_path": "C:/x.ipynb"}) == [
        Path("C:/x.ipynb")
    ]
    assert tool_paths("Grep", {"pattern": "node-"}) == []  # searches the pack itself
    pattern = r"C:\data\papers\**\*.pdf"
    assert tool_paths("Glob", {"pattern": pattern}) == [Path(r"C:\data\papers")]
    assert tool_paths("Glob", {"pattern": "**/*.png", "path": "extracted"}) == [
        Path("extracted")
    ]
    assert tool_paths("Bash", {"command": "ls"}) == []


def test_the_three_hooks_enforce_the_harness_rules(figure_toolkit) -> None:
    sdk = pytest.importorskip("claude_agent_sdk")
    from paperharness.planner.claude_code import harness_hooks

    toolkit = figure_toolkit(FIGURE.replace('x="390"', 'x="100"'), spec=True)
    hooks = harness_hooks(sdk, toolkit)
    pre_edit, pre_read = (matcher.hooks[0] for matcher in hooks["PreToolUse"])
    post, stop = hooks["PostToolUse"][0].hooks[0], hooks["Stop"][0].hooks[0]
    assert hooks["PreToolUse"][0].matcher == "Write|Edit|NotebookEdit"

    def call(hook, data):
        return asyncio.run(hook(data, None, None))

    spec = str(toolkit.pack.spec_path)
    denied = call(pre_edit, {"tool_name": "Write", "tool_input": {"file_path": spec}})
    assert denied["hookSpecificOutput"]["permissionDecision"] == "deny"
    assert (
        call(pre_edit, {"tool_name": "Edit", "tool_input": {"file_path": "figure.svg"}})
        == {}
    )
    outside = str(toolkit.pack.root.parent / "paper.pdf")
    read = call(pre_read, {"tool_name": "Read", "tool_input": {"file_path": outside}})
    assert read["hookSpecificOutput"]["permissionDecision"] == "deny"
    # An edit of the source is recorded and its findings go back to the agent.
    toolkit.pack.source_path.write_text(
        FIGURE.replace("Decoder", "Dec"), encoding="utf-8"
    )
    edited = call(
        post, {"tool_name": "Write", "tool_input": {"file_path": "figure.svg"}}
    )
    assert "error" in edited["hookSpecificOutput"]["additionalContext"]
    assert toolkit.history.latest().action == "edit"
    blocked = call(stop, {"stop_hook_active": False})
    assert blocked["decision"] == "block" and "refusal 1 of 3" in blocked["reason"]


def test_agents_without_hooks_are_sent_back_by_the_gate(figure_toolkit) -> None:
    from paperharness.tools.toolkit import MAX_GATE_REFUSALS

    toolkit = figure_toolkit(FIGURE.replace('x="390"', 'x="100"'), spec=True)
    # What the Codex and dsh loops do after each turn: ask the gate for the next message.
    messages = []
    while (message := toolkit.before_stop()) is not None:
        messages.append(message)
    assert len(messages) == MAX_GATE_REFUSALS
    assert all("node-a and node-b overlap" in m for m in messages)


def test_claude_code_defaults_to_medium_effort(tmp_path: Path) -> None:
    from paperharness.planner.base import build_planner

    assert (
        build_planner("claude_code", cwd=tmp_path, run_dir=tmp_path)._effort == "medium"
    )
    assert (
        build_planner(
            "claude_code", cwd=tmp_path, run_dir=tmp_path, effort="high"
        )._effort
        == "high"
    )


def test_thinking_progress_is_logged_not_recorded(tmp_path: Path) -> None:
    from dataclasses import dataclass

    from paperharness.planner.claude_code import _Recorder

    @dataclass
    class SystemMessage:  # the SDK's message classes are dataclasses too
        subtype: str
        data: dict

    recorder = _Recorder(tmp_path / "transcript.jsonl")
    for tokens in (150, 20_100, 40_200):
        recorder.observe(SystemMessage("thinking_tokens", {"estimated_tokens": tokens}))
    recorder.observe(SystemMessage("api_retry", {"attempt": 1}))
    recorder.close()
    records = [
        json.loads(line)
        for line in (tmp_path / "transcript.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    assert [record["data"]["subtype"] for record in records] == ["api_retry"]


def test_a_parent_claude_session_does_not_leak_into_the_agent(tmp_path: Path) -> None:
    from paperharness.planner.claude_code import ClaudeCodePlanner

    # What a harness run inherits when it is started from inside Claude Code.
    parent = {
        "CLAUDE_CODE_EFFORT_LEVEL": "max",
        "CLAUDE_EFFORT": "max",
        "CLAUDE_CODE_CHILD_SESSION": "1",
        "CLAUDE_CODE_SESSION_ID": "parent-session",
        "CLAUDE_CODE_MESSAGING_SOCKET": r"\.\pipe\parent",
        "CLAUDE_CODE_MESSAGING_TOKEN": "parent-token",
        "PATH": "C:/Windows",
    }
    planner = ClaudeCodePlanner(
        cwd=tmp_path,
        transcript_path=tmp_path / "t.jsonl",
        settings_path=tmp_path / "no-settings.json",
        environ=parent,
    )
    env = planner._environment()
    assert env["CLAUDE_CODE_EFFORT_LEVEL"] == "medium"
    for key in (
        "CLAUDE_EFFORT",
        "CLAUDE_CODE_CHILD_SESSION",
        "CLAUDE_CODE_SESSION_ID",
        "CLAUDE_CODE_MESSAGING_SOCKET",
        "CLAUDE_CODE_MESSAGING_TOKEN",
    ):
        assert env[key] == ""
    assert "PATH" not in env  # everything else is inherited unchanged


def test_a_dropped_stream_continues_the_session(
    figure_toolkit, tmp_path: Path, monkeypatch
) -> None:
    sdk = pytest.importorskip("claude_agent_sdk")
    from paperharness.planner import claude_code
    from paperharness.planner.runtime import MAX_RECONNECTS, RECONNECT_MESSAGE

    class AssistantMessage:
        def __init__(self, error: str | None) -> None:
            self.content: list = []
            self.error = error

    class ResultMessage:
        subtype = "success"
        num_turns = 1
        total_cost_usd = 0.1
        usage: dict = {}

        def __init__(self, is_error: bool) -> None:
            self.is_error = is_error

    queries: list[str] = []
    # The first two responses drop; the third ends well.
    replies = iter([True, True, False])

    class FakeClient:
        def __init__(self, options) -> None:
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc) -> None:
            return None

        async def query(self, text: str) -> None:
            queries.append(text)

        async def receive_response(self):
            dropped = next(replies)
            yield AssistantMessage("server_error" if dropped else None)
            yield ResultMessage(is_error=dropped)

    monkeypatch.setattr(sdk, "ClaudeSDKClient", FakeClient)
    planner = claude_code.ClaudeCodePlanner(
        cwd=tmp_path, transcript_path=tmp_path / "transcript.jsonl"
    )
    result = planner.solve(
        system_prompt="s", user_message="draw", toolkit=figure_toolkit(FIGURE)
    )
    assert queries == [
        "draw",
        RECONNECT_MESSAGE,
        RECONNECT_MESSAGE,
    ]
    assert result.error is None and result.stats["rounds"] == 3
    # It gives up after MAX_RECONNECTS continuations.
    replies = iter([True] * (MAX_RECONNECTS + 1))
    queries.clear()
    result = planner.solve(
        system_prompt="s", user_message="draw", toolkit=figure_toolkit(FIGURE)
    )
    assert len(queries) == MAX_RECONNECTS + 1 and result.error
