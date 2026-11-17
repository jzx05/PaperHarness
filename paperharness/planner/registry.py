"""Planner registry: every agent backend behind one construction contract.

A backend is a :class:`~paperharness.planner.base.Planner` subclass with a
``from_context(context)`` classmethod. Built-in backends are listed in
:data:`BUILTIN_PLANNERS`; other packages can add agents without changing this
repository by declaring an entry point::

    [project.entry-points."paperharness.planners"]
    my_agent = "my_package.planner:MyAgentPlanner"

Agent-specific settings travel as ``--planner-option KEY=VALUE`` pairs in
:attr:`PlannerContext.options`; each backend validates its own keys.
"""

from __future__ import annotations

import importlib
from collections.abc import Mapping
from dataclasses import dataclass, field
from importlib.metadata import entry_points
from pathlib import Path
from typing import Any

#: Built-in backends as ``module:Class`` strings, imported only when chosen.
BUILTIN_PLANNERS: dict[str, str] = {
    "scripted": "paperharness.planner.scripted:ScriptedPlanner",
    "claude_code": "paperharness.planner.claude_code:ClaudeCodePlanner",
    "codex": "paperharness.planner.codex:CodexPlanner",
    "dsh": "paperharness.planner.deepseek_harness:DeepSeekHarnessPlanner",
}
ENTRY_POINT_GROUP = "paperharness.planners"


@dataclass(frozen=True)
class PlannerContext:
    """Everything a backend may need to construct itself for one run.

    Built by the pipeline for each agent session from the command's agent
    options (see :func:`~paperharness.planner.base.build_planner`). Each
    backend reads the fields it supports and ignores the rest.
    """

    #: Agent working directory: the pack root.
    cwd: Path
    #: Run directory for the transcript and backend files.
    run_dir: Path
    #: The session's phase: ``spec`` or ``draw``.
    phase: str = "draw"
    #: Extra directories the agent may read (the task guides).
    extra_dirs: tuple[Path, ...] = ()
    #: The session's skills, one directory with a ``SKILL.md`` each. A backend
    #: that loads skills (:attr:`~paperharness.planner.base.Planner.loads_skills`)
    #: takes them; for the others the caller appends them to the system prompt.
    skills: tuple[Path, ...] = ()
    model: str | None = None
    effort: str | None = None
    #: Give Claude Code its Bash tool (``--allow-bash``). Bash is not guarded
    #: by the hooks, so it weakens the read-only and evaluation-masking rules.
    allow_bash: bool = False
    #: Tool-call script for the ``scripted`` backend: one list of steps per phase.
    script: Path | None = None
    #: Backend-specific settings from ``--planner-option KEY=VALUE``.
    options: Mapping[str, str] = field(default_factory=dict)

    @property
    def transcript_path(self) -> Path:
        return self.run_dir / "transcript.jsonl"

    def take_options(self, accepted: Mapping[str, str]) -> dict[str, str]:
        """Return the options, rejecting keys a backend does not accept.

        Args:
            accepted: Accepted keys mapped to one-line descriptions.

        Returns:
            The options as a plain dict.

        Raises:
            ValueError: If an option is unknown to the backend.
        """
        unknown = sorted(set(self.options) - set(accepted))
        if unknown:
            known = ", ".join(f"{k} ({v})" for k, v in accepted.items()) or "none"
            raise ValueError(f"unknown planner options {unknown}; accepted: {known}")
        return dict(self.options)


def available_planners() -> dict[str, str]:
    """Built-in and entry-point backends, name to ``module:Class``.

    A built-in name wins over an entry point that reuses it.
    """
    planners = dict(BUILTIN_PLANNERS)
    for point in entry_points(group=ENTRY_POINT_GROUP):
        planners.setdefault(point.name, point.value)
    return planners


def resolve_planner_class(kind: str) -> Any:
    """Import a backend class by registered name."""
    planners = available_planners()
    if kind not in planners:
        raise ValueError(f"unknown planner {kind!r}; choose from {', '.join(planners)}")
    module_name, _, class_name = planners[kind].partition(":")
    return getattr(importlib.import_module(module_name), class_name)


def parse_planner_options(pairs: list[str] | None) -> dict[str, str]:
    """Parse ``KEY=VALUE`` strings from the command line.

    Values keep any further ``=`` and surrounding spaces; the last value for a
    repeated key wins.
    """
    options: dict[str, str] = {}
    for pair in pairs or ():
        key, sep, value = pair.partition("=")
        if not sep or not key.strip():
            raise ValueError(f"--planner-option must look like KEY=VALUE, got {pair!r}")
        options[key.strip()] = value
    return options
