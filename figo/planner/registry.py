"""Planner registry: the agent backends behind one construction contract.

A backend is a :class:`~figo.planner.base.Planner` subclass with a
``from_context(context)`` classmethod. Two exist: ``pi``, the agent the user
works with (figo runs as the pi extension's child process), and
``scripted``, which replays fixed tool calls for offline tests and demos.
"""

from __future__ import annotations

import importlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

#: Backends as ``module:Class`` strings, imported only when chosen.
PLANNERS: dict[str, str] = {
    "pi": "figo.planner.pi:PiPlanner",
    "scripted": "figo.planner.scripted:ScriptedPlanner",
}


@dataclass(frozen=True)
class PlannerContext:
    """Everything a backend may need to construct itself for one session.

    Built by the pipeline for each agent session from the command's agent
    options (see :func:`~figo.planner.base.build_planner`).
    """

    #: Agent working directory: the pack root.
    cwd: Path
    #: Run directory for the transcript and backend files.
    run_dir: Path
    #: The session's phase: ``spec`` or ``draw``.
    phase: str = "draw"
    #: Give the agent a shell (``--allow-bash``). A shell is not held to the
    #: path policy, so it weakens the read-only and evaluation-masking rules.
    allow_bash: bool = False
    #: Tool-call script for the ``scripted`` backend: one list of steps per phase.
    script: Path | None = None

    @property
    def transcript_path(self) -> Path:
        return self.run_dir / "transcript.jsonl"


def resolve_planner_class(kind: str) -> Any:
    """Import a backend class by name."""
    if kind not in PLANNERS:
        raise ValueError(f"unknown planner {kind!r}; choose from {', '.join(PLANNERS)}")
    module_name, _, class_name = PLANNERS[kind].partition(":")
    return getattr(importlib.import_module(module_name), class_name)
