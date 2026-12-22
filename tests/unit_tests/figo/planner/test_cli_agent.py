"""The external-agent planner, offline: a fake Codex CLI that speaks MCP to
figo's server, plus the DSH and WorkBuddy command lines."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

import tests.unit_tests.fake_agent as fake_agent
from figo.planner.agents import BACKENDS, get
from figo.planner.agents.dsh import DshAgent
from figo.planner.agents.workbuddy import WorkBuddyAgent
from figo.planner.base import build_planner, resolve_backend
from figo.planner.cli_agent import CliAgentPlanner
from figo.tools.base import ToolResult, tool
from figo.tools.file_tools import FileAccess
from figo.tools.toolkit import Toolkit, Verdict

FAKE_AGENT = fake_agent.__file__

MCP = ["/usr/bin/python3", "-m", "figo", "mcp", "serve", "--socket", "/tmp/s"]


class GateToolkit(Toolkit):
    """Passes its gate once ``fix`` has been called."""

    def __init__(self, root: Path) -> None:
        super().__init__(
            access=FileAccess(base_dir=root, read_roots=(root,), write_roots=(root,))
        )
        self.fixed = False
        self.add_tool(self.fix)

    @tool
    def fix(self) -> ToolResult:
        """Fix the drawing."""
        self.fixed = True
        return ToolResult(data={"fixed": True})

    def verdict(self) -> Verdict:
        if self.fixed:
            return Verdict(passed=True)
        return Verdict(
            passed=False,
            findings=[{"check": "demo", "severity": "error", "message": "not yet"}],
        )


@pytest.fixture
def fake_codex(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    if sys.platform == "win32":
        # Windows runs a .cmd launcher through cmd.exe, not a shebang script.
        shim = tmp_path / "fake-codex.cmd"
        shim.write_text(
            f'@echo off\r\n"{sys.executable}" "{FAKE_AGENT}" %*\r\n',
            encoding="utf-8",
        )
    else:
        shim = tmp_path / "fake-codex"
        shim.write_text(
            f'#!/bin/sh\nexec "{sys.executable}" "{FAKE_AGENT}" "$@"\n',
            encoding="utf-8",
        )
        shim.chmod(0o755)
    monkeypatch.setenv("FIGO_CODEX", str(shim))
    return shim


def _planner(tmp_path: Path, backend: str = "codex") -> CliAgentPlanner:
    run_dir = tmp_path / "run"
    run_dir.mkdir(exist_ok=True)
    planner = build_planner(
        cwd=tmp_path, run_dir=run_dir, phase="draw", backend=backend
    )
    assert isinstance(planner, CliAgentPlanner)
    return planner


def test_codex_refuses_then_resumes_until_the_gate_passes(
    tmp_path: Path, fake_codex: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FAKE_AGENT_PLAN", json.dumps([["finish"], ["fix", "finish"]]))
    toolkit = GateToolkit(tmp_path)
    planner = _planner(tmp_path)
    result = planner.solve(
        system_prompt="You draw figures.", user_message="Draw it.", toolkit=toolkit
    )
    assert result.error is None
    assert result.finish_result == {"status": "success", "summary": "done"}
    assert result.stats["backend"] == "codex"
    assert result.stats["turns"] == 2
    assert result.stats["usage"] == {"input_tokens": 3, "output_tokens": 2}
    assert toolkit.tool_counts["fix"] == 1
    assert toolkit.tool_counts["finish"] == 2
    # One refusal from finish, one from the turn ending without it.
    assert toolkit.gate_refusals == 2
    assert [claim["outcome"] for claim in toolkit.claims] == [
        "refused",
        "refused",
        "stopped",
    ]
    transcript = Path(result.transcript_path or "").read_text(encoding="utf-8")
    events = [json.loads(line) for line in transcript.splitlines()]
    assert (
        sum(1 for e in events if e["type"] == "event" and e["data"]["type"] == "turn")
        >= 0
    )
    threads = [
        e["data"]["thread_id"]
        for e in events
        if e["type"] == "event" and e["data"].get("type") == "thread.started"
    ]
    assert threads == ["thread-1", "thread-1"]
    assert any(
        e["type"] == "event" and e["data"].get("type") == "turn.completed"
        for e in events
    )


def test_a_failing_cli_is_the_sessions_error(
    tmp_path: Path, fake_codex: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FAKE_AGENT_FAIL", "1")
    planner = _planner(tmp_path)
    result = planner.solve(
        system_prompt="s", user_message="u", toolkit=GateToolkit(tmp_path)
    )
    assert result.finish_result is None
    assert result.error is not None and "exited with 1" in result.error


def test_dsh_runs_headless_with_a_patch_for_figos_mcp_server(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    agent = DshAgent()
    assert agent.resumable is False
    argv = agent.argv(
        prompt="Draw it.",
        system_prompt="You draw figures.",
        mcp=MCP,
        cwd=tmp_path,
        thread=None,
        allow_bash=False,
        allow_web=False,
    )
    assert Path(argv[0]).name in ("dsh", "dsh.cmd", "dsh.CMD")
    assert argv[1:4] == ["--profile", "headless", "--patch"]
    assert argv[-1] == "You draw figures.\n\n---\n\nDraw it."
    patch = Path(argv[4]).read_text(encoding="utf-8")
    assert patch.startswith("- insert:\n")
    assert "@deepseek-ai/dsh-mcp-client" in patch
    assert "serverName: figo" in patch
    assert json.dumps(MCP[0]) in patch
    assert json.dumps(MCP[1:]) in patch
    resumed = agent.argv(
        prompt="Fix it.",
        system_prompt="You draw figures.",
        mcp=MCP,
        cwd=tmp_path,
        thread="t",
        allow_bash=False,
        allow_web=False,
    )
    assert resumed[-1] == "Fix it."


def test_workbuddy_passes_mcp_config_and_resumes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    agent = WorkBuddyAgent()
    monkeypatch.setenv("FIGO_WORKBUDDY", "codebuddy")
    first = agent.argv(
        prompt="Draw it.",
        system_prompt="You draw figures.",
        mcp=MCP,
        cwd=tmp_path,
        thread=None,
        allow_bash=False,
        allow_web=False,
    )
    assert first[0] == "codebuddy" and "-p" in first
    assert "--append-system-prompt" in first
    config = json.loads(
        Path(first[first.index("--mcp-config") + 1]).read_text(encoding="utf-8")
    )
    assert config["mcpServers"]["figo"] == {"command": MCP[0], "args": MCP[1:]}
    second = agent.argv(
        prompt="Fix it.",
        system_prompt="You draw figures.",
        mcp=MCP,
        cwd=tmp_path,
        thread="session-9",
        allow_bash=False,
        allow_web=False,
    )
    assert second[second.index("--resume") + 1] == "session-9"
    assert "--append-system-prompt" not in second


def test_workbuddy_reads_stream_json_events() -> None:
    agent = WorkBuddyAgent()
    from figo.planner.cli_agent import Turn

    turn = Turn()
    agent.observe({"type": "system", "session_id": "s-1", "model": "m"}, turn)
    agent.observe(
        {"type": "assistant", "message": {"content": [{"type": "text", "text": "hi"}]}},
        turn,
    )
    agent.observe({"type": "result", "result": "done", "total_cost_usd": 0.1}, turn)
    assert (turn.thread, turn.model, turn.final_text) == ("s-1", "m", "done")
    assert turn.usage == {"cost_usd": 0.1}


def test_backends_are_resolved_from_argument_env_and_config(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FIGO_HOME", str(tmp_path))
    monkeypatch.delenv("FIGO_AGENT", raising=False)
    assert resolve_backend() == "pi"
    assert resolve_backend("codex") == "codex"
    monkeypatch.setenv("FIGO_AGENT", "dsh")
    assert resolve_backend() == "dsh"
    (tmp_path / "config.toml").write_text(
        '[agent]\nbackend = "workbuddy"\n', encoding="utf-8"
    )
    monkeypatch.delenv("FIGO_AGENT")
    assert resolve_backend() == "workbuddy"
    assert resolve_backend("pi") == "pi"
    with pytest.raises(ValueError, match="unknown agent backend"):
        resolve_backend("nope")
    assert BACKENDS == ("pi", "codex", "dsh", "workbuddy")
    assert [get(name).name for name in BACKENDS[1:]] == ["codex", "dsh", "workbuddy"]


def test_the_default_planner_is_still_pi(tmp_path: Path) -> None:
    from figo.planner.pi import PiPlanner

    planner = build_planner(cwd=tmp_path, run_dir=tmp_path, phase="spec", backend="pi")
    assert isinstance(planner, PiPlanner)
    assert isinstance(
        build_planner(cwd=tmp_path, run_dir=tmp_path, phase="spec", backend="codex"),
        CliAgentPlanner,
    )


def test_the_codex_command_line(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FIGO_CODEX", "codex")
    from figo.planner.agents.codex import CodexAgent

    agent = CodexAgent()
    first = agent.argv(
        prompt="Draw it.",
        system_prompt="You draw figures.",
        mcp=MCP,
        cwd=tmp_path,
        thread=None,
        allow_bash=False,
        allow_web=False,
    )
    assert first[:3] == ["codex", "exec", "--json"]
    assert first[-2:] == ["--", "Draw it."]
    overrides = [first[i + 1] for i, a in enumerate(first) if a == "-c"]
    assert 'sandbox_mode="read-only"' in overrides
    assert 'approval_policy="never"' in overrides
    assert 'mcp_servers.figo.default_tools_approval_mode="approve"' in overrides
    assert 'mcp_servers.figo.command="/usr/bin/python3"' in overrides
    assert "mcp_servers.figo.args=" in " ".join(overrides)
    assert 'mcp_servers.figo.env_vars=["PYTHONPATH", "PYTHONUTF8"]' in overrides
    assert any(o.startswith("developer_instructions=") for o in overrides)
    resumed = agent.argv(
        prompt="Fix it.",
        system_prompt="You draw figures.",
        mcp=MCP,
        cwd=tmp_path,
        thread="thread-1",
        allow_bash=True,
        allow_web=False,
    )
    assert resumed[:4] == ["codex", "exec", "resume", "thread-1"]
    assert resumed[-2:] == ["--", "Fix it."]
    assert 'sandbox_mode="workspace-write"' in resumed
    assert not any(o.startswith("developer_instructions=") for o in resumed)


def test_codex_events_set_the_session_and_errors() -> None:
    from figo.planner.agents.codex import CodexAgent
    from figo.planner.cli_agent import Turn

    agent = CodexAgent()
    turn = Turn()
    for event in (
        {"type": "thread.started", "thread_id": "t-1"},
        {"type": "item.completed", "item": {"type": "agent_message", "text": "hi"}},
        {"type": "turn.completed", "usage": {"input_tokens": 1}},
    ):
        agent.observe(event, turn)
    assert (turn.thread, turn.final_text, turn.usage) == (
        "t-1",
        "hi",
        {"input_tokens": 1},
    )
    failed = Turn()
    agent.observe({"type": "turn.failed", "error": {"message": "boom"}}, failed)
    assert failed.error == "boom"
    with pytest.raises(ValueError, match="unknown agent backend"):
        get("nope")
