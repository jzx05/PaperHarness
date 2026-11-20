"""Planner protocol, result type, and backend construction.

A planner receives the rendered prompts and a toolkit, drives an agent until
it ends its session, and returns a :class:`PlannerResult`. There are no turn,
time, or cost limits (``docs/design.md`` §5): the agent ends the session, and
the toolkit's gate decides when it may. The toolkit records ``finish``, tool
counts, and revisions itself; a backend only decides how to run its agent
and how to hand it the tools and the domain instructions.
"""

from __future__ import annotations

import base64
from abc import ABC, abstractmethod
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any

from figo.tools.base import ToolResult
from figo.tools.toolkit import Toolkit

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
    #: What went wrong in the session (an exception, or no accepted
    #: ``finish``), or ``None``.
    error: str | None = None


class Planner(ABC):
    """Drives an agent against a toolkit.

    Concrete backends also provide a ``from_context`` classmethod; see
    :mod:`figo.planner.registry`.
    """

    #: Registry name; recorded as ``planner`` in ``result.json``.
    name = "base"
    #: Whether the agent's own file tools pass through the harness's hooks
    #: (guarded paths, a revision after each edit), which makes the shared
    #: file tools (:data:`~figo.tools.common.FILE_TOOLS`) duplicates.
    hooked_file_tools = False

    @classmethod
    def consultant(cls) -> Consult | None:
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

        Failures of the agent session are reported in
        :attr:`PlannerResult.error` rather than raised, so the runner still
        judges the artifact and writes the run record.

        Args:
            system_prompt: Domain instructions; each backend delivers them
                through its own channel.
            user_message: The message that starts the session.
            toolkit: The harness tools. It records the accepted ``finish`` and
                judges whether the agent may stop.
            events: Optional live event channel; backends narrate the agent's
                text and tool intentions into it.
        """


def content_blocks(result: ToolResult) -> list[dict[str, Any]]:
    """A tool result as content blocks: the JSON payload as one text block,
    then each PNG as a base64 image block (the shape pi's tools return)."""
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


def build_planner(kind: str, **settings: Any) -> Planner:
    """Construct a registered planner backend.

    Keyword arguments become a :class:`~figo.planner.registry.PlannerContext`
    (``cwd``, ``run_dir``, ``phase``, ...).
    """
    from figo.planner.registry import PlannerContext, resolve_planner_class

    context = PlannerContext(**settings)
    return resolve_planner_class(kind).from_context(context)
