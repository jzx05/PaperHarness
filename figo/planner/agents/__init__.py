"""External agent CLIs figo can run: Codex, DSH, and WorkBuddy (CodeBuddy).

Each adapter is a :class:`~figo.planner.cli_agent.CliAgent`: it knows the
CLI's command line for a first and a resumed turn, how to point it at figo's
stdio MCP server, and how to read its output. pi stays the default backend;
these run when ``[agent] backend`` in ``config.toml``, ``FIGO_AGENT``, or
``--agent`` names one.
"""

from __future__ import annotations

from figo.planner.cli_agent import CliAgent

#: The backends ``build_planner`` can construct, pi first.
BACKENDS = ("pi", "codex", "dsh", "workbuddy")


def get(name: str) -> CliAgent:
    """The adapter for one external CLI backend."""
    if name == "codex":
        from figo.planner.agents.codex import CodexAgent

        return CodexAgent()
    if name == "dsh":
        from figo.planner.agents.dsh import DshAgent

        return DshAgent()
    if name == "workbuddy":
        from figo.planner.agents.workbuddy import WorkBuddyAgent

        return WorkBuddyAgent()
    raise ValueError(
        f"unknown agent backend {name!r}; choose from {', '.join(BACKENDS)}"
    )
