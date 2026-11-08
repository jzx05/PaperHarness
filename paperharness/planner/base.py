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
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from paperharness.tools.base import ToolResult
from paperharness.tools.toolkit import Toolkit

MCP_SERVER_NAME = "paperharness"
MCP_TOOL_PREFIX = f"mcp__{MCP_SERVER_NAME}__"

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


def build_planner(kind: str, **settings: Any) -> Planner:
    """Construct a registered planner backend.

    Keyword arguments become a :class:`~paperharness.planner.registry.PlannerContext`
    (``cwd``, ``run_dir``, ``model``, ``timeout_s``, ``direct_writes``, ``options``,
    ...). Backends own their SDK configuration in ``from_context``; SDK imports
    happen inside the backends.

    ``direct_writes=False`` must remove the agent's own write tools so harness
    tools are the only way to change files; backends that cannot guarantee
    this raise ``ValueError``.
    """
    from paperharness.planner.registry import PlannerContext, resolve_planner_class

    context = PlannerContext(**settings)
    if context.allow_bash and not context.direct_writes:
        raise ValueError("--allow-bash would bypass a profile without direct writes")
    return resolve_planner_class(kind).from_context(context)
