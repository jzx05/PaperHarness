"""Planner protocol, result type, MCP naming, and backend construction.

A planner receives the rendered prompts and a toolkit, drives an agent until
it finishes (or a budget runs out), and returns a :class:`PlannerResult`.
Interactive sessions pass ``followups``: after each round the planner asks it
for the next user instruction and continues the same conversation until it
returns ``None``.
"""

from __future__ import annotations

import asyncio
import base64
import os
from abc import ABC, abstractmethod
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from paperharness.tools.base import ToolResult
from paperharness.tools.toolkit import Toolkit

MCP_SERVER_NAME = "paperharness"
MCP_TOOL_PREFIX = f"mcp__{MCP_SERVER_NAME}__"
PLANNERS = ("claude_code", "codex", "scripted")

Followups = Callable[[], "str | None"]


@dataclass
class PlannerResult:
    """Outcome of one planner session."""

    finish_result: dict[str, Any] | None = None
    transcript_path: str | None = None
    stats: dict[str, Any] = field(default_factory=dict)
    error: str | None = None


class Planner(ABC):
    """Drives an agent against a toolkit."""

    name = "base"

    @abstractmethod
    def solve(
        self,
        *,
        system_prompt: str,
        user_message: str,
        toolkit: Toolkit,
        max_turns: int,
        followups: Followups | None = None,
    ) -> PlannerResult:
        """Run until the agent finishes, a budget is exhausted, or ``followups`` returns ``None``."""


def mcp_tool_name(name: str) -> str:
    """Namespaced tool name as Claude Code exposes MCP tools."""
    return name if name.startswith(MCP_TOOL_PREFIX) else f"{MCP_TOOL_PREFIX}{name}"


def strip_mcp_prefix(name: str) -> str:
    """Bare tool name without the MCP namespace."""
    return name.removeprefix(MCP_TOOL_PREFIX)


def mcp_content(result: ToolResult) -> list[dict[str, Any]]:
    """Convert a tool result into MCP content blocks (text plus PNG images)."""
    return [
        {"type": "text", "text": result.to_text()},
        *(
            {
                "type": "image",
                "data": base64.b64encode(png).decode("ascii"),
                "mimeType": "image/png",
            }
            for png in result.images
        ),
    ]


async def call_tool_async(
    toolkit: Toolkit, name: str, arguments: dict[str, Any]
) -> ToolResult:
    """Run a blocking tool call off the event loop."""
    return await asyncio.to_thread(toolkit.execute_tool, name, arguments)


def loopback_environment() -> dict[str, str]:
    """Child environment that reaches local MCP servers directly, bypassing proxies."""
    env = dict(os.environ)
    entries = [
        item.strip()
        for key in ("NO_PROXY", "no_proxy")
        for item in env.get(key, "").split(",")
    ]
    merged = ",".join(
        dict.fromkeys(e for e in (*entries, "127.0.0.1", "localhost") if e)
    )
    env["NO_PROXY"] = env["no_proxy"] = merged
    return env


def build_planner(
    kind: str,
    *,
    cwd: Path,
    run_dir: Path,
    extra_dirs: Sequence[Path] = (),
    model: str | None = None,
    timeout_s: int = 1800,
    max_budget_usd: float | None = None,
    effort: str | None = None,
    allow_bash: bool = False,
    direct_writes: bool = True,
    script: Path | None = None,
) -> Planner:
    """Construct a planner backend. SDK imports happen inside the backends.

    ``direct_writes=False`` removes the agent's own write tools (Claude: no
    Write/Edit/Bash; Codex: read-only sandbox) so harness tools are the only
    way to change files.
    """
    if allow_bash and not direct_writes:
        raise ValueError("--allow-bash would bypass a profile without direct writes")
    if kind == "scripted":
        from paperharness.planner.scripted import ScriptedPlanner

        if script is None:
            raise ValueError("the scripted planner needs --script")
        return ScriptedPlanner(script, transcript_path=run_dir / "transcript.jsonl")
    if kind == "claude_code":
        from paperharness.planner.claude_code import ClaudeCodePlanner

        builtins = ["Read", "Glob", "Grep"]
        if direct_writes:
            builtins[1:1] = ["Write", "Edit"]
        if allow_bash:
            builtins.append("Bash")
        return ClaudeCodePlanner(
            cwd=cwd,
            extra_dirs=extra_dirs,
            model=model,
            timeout_s=timeout_s,
            max_budget_usd=max_budget_usd,
            effort=effort,
            builtin_tools=builtins,
            transcript_path=run_dir / "transcript.jsonl",
        )
    if kind == "codex":
        from paperharness.planner.codex import CodexPlanner

        return CodexPlanner(
            cwd=cwd,
            model=model or os.environ.get("CODEX_MODEL"),
            timeout_s=timeout_s,
            effort=effort,
            sandbox="workspace_write" if direct_writes else "read_only",
            transcript_path=run_dir / "transcript.jsonl",
        )
    raise ValueError(f"unknown planner {kind!r}; choose from {', '.join(PLANNERS)}")
