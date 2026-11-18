"""Planner protocol, result type, MCP naming, and backend construction.

A planner receives the rendered prompts and a toolkit, drives an agent until
it ends its session, and returns a :class:`PlannerResult`. There are no turn,
time, or cost limits (``docs/design.md`` §5): the agent ends the session, and
the toolkit's gate decides when it may. Model-backed agents reach the harness
tools through MCP, and the toolkit records ``finish``, tool counts, and
revisions itself. A backend only decides how to launch its agent, how to hand
it the MCP server, and how to deliver the domain instructions.
"""

from __future__ import annotations

import asyncio
import base64
import os
from abc import ABC, abstractmethod
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any

from paperharness.tools.base import ToolResult
from paperharness.tools.toolkit import Toolkit

#: Name of the MCP server that serves the harness tools.
MCP_SERVER_NAME = "paperharness"
#: Claude Code and dsh show MCP tools to the model as ``mcp__<server>__<tool>``;
#: the toolkit itself uses bare names.
MCP_TOOL_PREFIX = f"mcp__{MCP_SERVER_NAME}__"


#: Asks a fresh agent session one question about some files and returns its
#: answer: ``consult(prompt, {"render.png": data, ...})``. The files are the
#: only thing the session may read.
Consult = Callable[[str, Mapping[str, bytes]], str]


@dataclass
class PlannerResult:
    """Outcome of one planner session.

    The runner records it in ``result.json`` as ``agent_finish``,
    ``agent_error``, and ``planner_stats``.
    """

    #: The accepted ``finish`` call, read from ``toolkit.finish_result``;
    #: ``None`` if no ``finish`` was accepted. Never parsed from agent output.
    finish_result: dict[str, Any] | None = None
    #: JSONL transcript the backend wrote.
    transcript_path: str | None = None
    #: Backend-specific statistics (time, turns, tool calls, usage).
    stats: dict[str, Any] = field(default_factory=dict)
    #: What went wrong in the session (e.g. an exception, an SDK error result,
    #: or no accepted ``finish``), or ``None``.
    error: str | None = None


class Planner(ABC):
    """Drives an agent against a toolkit.

    Concrete backends also provide a ``from_context`` classmethod; see
    :mod:`paperharness.planner.registry`.
    """

    #: Registry name; recorded as ``planner`` in ``result.json``.
    name = "base"
    #: Whether the agent loads the context's skills itself; if not, the caller
    #: appends them to the system prompt, so every backend follows them.
    loads_skills = False
    #: Whether the agent's own file tools pass through the harness's hooks
    #: (guarded paths, a revision after each edit), which makes the shared
    #: file tools (:data:`~paperharness.tools.common.FILE_TOOLS`) duplicates.
    hooked_file_tools = False

    @classmethod
    def consultant(cls, model: str | None) -> Consult | None:
        """A fresh, tool-less session of this agent to ask one question about a
        few files (the visual review), or ``None`` if the backend has none."""
        return None

    @abstractmethod
    def solve(
        self,
        *,
        system_prompt: str,
        user_message: str,
        toolkit: Toolkit,
        events: Callable[[str, Any], None] | None = None,
    ) -> PlannerResult:
        """Run until the agent ends its session.

        Failures of the agent session (exceptions, error results) are reported
        in :attr:`PlannerResult.error` rather than raised, so the runner still
        judges the artifact and writes the run record.

        Args:
            system_prompt: Domain instructions; each backend delivers them
                through its own channel.
            user_message: The message that starts the session.
            toolkit: The harness tools. It records the accepted ``finish`` and
                judges whether the agent may stop.
            events: Optional live event channel (``session.events``); backends
                narrate the agent's text and tool intentions into it.
        """


def mcp_tool_name(name: str) -> str:
    """Namespaced tool name (``mcp__paperharness__<tool>``); idempotent."""
    return name if name.startswith(MCP_TOOL_PREFIX) else f"{MCP_TOOL_PREFIX}{name}"


def strip_mcp_prefix(name: str) -> str:
    """Bare tool name without the MCP namespace."""
    return name.removeprefix(MCP_TOOL_PREFIX)


def mcp_content(result: ToolResult) -> list[dict[str, Any]]:
    """Convert a tool result into MCP content blocks.

    The JSON payload comes first as one text block, then each PNG as a base64
    image block.
    """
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
    """Run a blocking toolkit call on a worker thread.

    Tool calls block on rendering, file I/O, and the toolkit's read/write lock.
    Running them off the event loop keeps the MCP transport responsive and lets
    readonly tools run concurrently.
    """
    return await asyncio.to_thread(toolkit.execute_tool, name, arguments)


def loopback_environment() -> dict[str, str]:
    """Child environment that reaches local MCP servers directly, bypassing proxies.

    A proxy configured in the environment would otherwise receive the requests
    meant for the loopback MCP server. Both spellings of ``NO_PROXY`` are set,
    keeping existing entries, because programs differ in which one they read.
    """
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
    (``cwd``, ``run_dir``, ``phase``, ``model``, ``options``, ...). Backends
    own their SDK configuration in ``from_context``; SDK imports happen inside
    the backends.
    """
    from paperharness.planner.registry import PlannerContext, resolve_planner_class

    context = PlannerContext(**settings)
    return resolve_planner_class(kind).from_context(context)
