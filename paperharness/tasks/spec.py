"""Task descriptor and per-run configuration.

A task (``tasks/<name>/``) is the analogue of a robot in RPent: it owns its
prompts, CLI options, source template, tools, and checks, and plugs into the
shared runner through :class:`TaskSpec` and a ``get_toolkit`` factory.
"""

from __future__ import annotations

import argparse
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

from paperharness.memory import MemoryManager
from paperharness.prompt.utils import PromptNode, format_prompt
from paperharness.sources.paper import Paper
from paperharness.tools.profile import HarnessProfile

PromptFactory = Callable[[Mapping[str, Any]], PromptNode]
Mode = Literal["generate", "edit"]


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
    mode: Mode
    run_tag: str
    run_dir: Path
    profile: HarnessProfile
    #: Task-specific options parsed by ``TaskSpec.parse_options``.
    options: dict[str, Any] = field(default_factory=dict)
    instruction: str | None = None
    #: Object IDs an edit is expected to touch (for edit-locality metrics).
    edit_targets: tuple[str, ...] = ()
    paper: Paper | None = None
    memory: MemoryManager = field(default_factory=lambda: MemoryManager(None))


@dataclass(frozen=True)
class TaskSpec:
    """Static description of a task plugin."""

    name: str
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
    #: Model-facing guides the agent may read.
    guides_dir: Path | None = None
