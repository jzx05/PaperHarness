"""Task descriptor and per-run configuration.

A task (``tasks/<name>/``) is the analogue of a robot in RPent: it owns its
prompts, CLI options, source template, tools, and checks, and plugs into the
shared runner through :class:`TaskSpec` and a ``get_toolkit`` factory.

Contract of a task package: ``get_task_spec()`` returns its :class:`TaskSpec`
and ``get_toolkit(*, workspace, config, renderer, trace_path)`` builds the
toolkit for one session. The toolkit borrows the renderer; the caller owns
it.
"""

from __future__ import annotations

import argparse
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

from paperharness.prompt.utils import PromptNode, format_prompt
from paperharness.sources.paper import Paper

#: Builds a prompt tree from the run variables (see ``paperharness.prompt.utils``).
PromptFactory = Callable[[Mapping[str, Any]], PromptNode]


@dataclass(frozen=True)
class PromptBundle:
    """System and user prompt factories of one task."""

    system: PromptFactory
    user: PromptFactory

    def render(
        self, variant: Literal["system", "user"], variables: Mapping[str, Any]
    ) -> str:
        """Build and render one prompt; unknown placeholders raise ``KeyError``."""
        return format_prompt(getattr(self, variant)(variables), variables=variables)


@dataclass(frozen=True)
class RunConfig:
    """Everything a task needs to build its toolkit and prompts for one run."""

    task: str
    #: Tag of the run, e.g. ``figure-20261108-213000``; recorded in ``result.json``.
    run_tag: str
    #: Receives the rendered prompts, tool list, trace, and ``result.json`` of an
    #: agent session.
    run_dir: Path
    #: Task-specific options parsed by ``TaskSpec.parse_options``.
    options: dict[str, Any] = field(default_factory=dict)
    #: The workspace's normalized paper; ``None`` when the task brief stands
    #: alone.
    paper: Paper | None = None


@dataclass(frozen=True)
class TaskSpec:
    """Static description of a task plugin."""

    #: Package name under ``tasks/``. Workspaces record it, and later commands
    #: use it to find the task again.
    name: str
    #: One line shown by ``paperharness tasks``.
    description: str
    #: Workspace-relative file that holds the editable source.
    source_name: str
    prompts: PromptBundle
    #: Register task options on a subcommand parser. Options default to
    #: ``None`` so values stored with the workspace apply unless overridden.
    add_cli_args: Callable[[argparse.ArgumentParser], None]
    #: Merge parsed arguments over stored workspace options, validate, fill defaults.
    parse_options: Callable[[argparse.Namespace, Mapping[str, Any]], dict[str, Any]]
    #: Initial source text for a new workspace, given task options.
    new_source: Callable[[Mapping[str, Any]], str]
    #: Model-facing guides the agent may read; the CLI also opens this directory
    #: to planners that accept extra directories.
    guides_dir: Path | None = None
