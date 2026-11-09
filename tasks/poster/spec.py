"""Poster task spec, options, and toolkit factory."""

from __future__ import annotations

import argparse
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from paperharness.canvas.checks import CheckContext
from paperharness.canvas.render import Renderer
from paperharness.canvas.workspace import Workspace
from paperharness.tasks.spec import PromptBundle, RunConfig, TaskSpec
from paperharness.tools.common import FileAccess
from paperharness.utils.templates import substitute_text
from tasks.poster.prompt_bundle import system_prompt, user_prompt

PACKAGE_DIR = Path(__file__).resolve().parent
GUIDES_DIR = PACKAGE_DIR / "guides"
TEMPLATE = PACKAGE_DIR / "templates" / "poster.html"

#: A0 portrait proportions (841 x 1189 mm) at 2 CSS px per mm.
DEFAULTS: dict[str, Any] = {
    "page_width": 1684,
    "page_height": 2380,
    "brief": "",
    "print_width_pt": 2384.0,
    "min_font_pt": 18.0,
    "render_scale": 0.5,
    "required_labels": [],
}


def get_task_spec() -> TaskSpec:
    """Return the poster task descriptor."""
    return TaskSpec(
        name="poster",
        description="Academic posters as a single annotated HTML page",
        source_name="poster.html",
        prompts=PromptBundle(system=system_prompt, user=user_prompt),
        add_cli_args=_add_cli_args,
        parse_options=_parse_options,
        new_source=_new_source,
        guides_dir=GUIDES_DIR,
        default_profile="fill",
    )


def get_toolkit(
    *,
    workspace: Workspace,
    config: RunConfig,
    renderer: Renderer,
    trace_path: Path | None = None,
):
    """Build the poster toolkit for one session."""
    from paperharness.session.runner import prompt_variables
    from tasks.poster.toolkit import PosterToolkit

    if config.profile.semantic_ops:
        raise ValueError(
            f"the poster task has no semantic operations yet; profile {config.profile.name!r} "
            "is not available (use code, render, inspect, or fill)"
        )
    options = config.options
    memory = config.memory
    access = FileAccess(
        base_dir=workspace.root,
        read_roots=(workspace.root, GUIDES_DIR, *memory.read_roots()),
        write_roots=(workspace.root, *memory.write_roots()),
        protected=(workspace.state_dir, *memory.protected()),
    )
    context = CheckContext(
        print_width_pt=float(options["print_width_pt"]),
        min_font_pt=float(options["min_font_pt"]),
        required_labels=tuple(options.get("required_labels") or ()),
        base_dir=workspace.root,
    )
    return PosterToolkit(
        page_size=(int(options["page_width"]), int(options["page_height"])),
        workspace=workspace,
        renderer=renderer,
        profile=config.profile,
        check_context=context,
        access=access,
        paper=config.paper,
        variables=prompt_variables(get_task_spec(), workspace, config),
        trace_path=trace_path,
        render_scale=float(options["render_scale"]),
    )


def _add_cli_args(parser: argparse.ArgumentParser) -> None:
    group = parser.add_argument_group("poster options")
    group.add_argument(
        "--page", help="page size WxH in CSS px (default 1684x2380, A0 portrait)"
    )
    group.add_argument("--brief", help="extra guidance for the poster's content")
    group.add_argument(
        "--print-width-pt", type=float, help="printed page width (default 2384, A0)"
    )
    group.add_argument(
        "--min-font-pt", type=float, help="smallest printed font size (default 18)"
    )
    group.add_argument(
        "--required-label",
        action="append",
        help="text the poster must contain (repeatable)",
    )
    group.add_argument(
        "--render-scale", type=float, help="device pixel ratio of renders (default 0.5)"
    )


def _parse_options(
    args: argparse.Namespace, stored: Mapping[str, Any]
) -> dict[str, Any]:
    options = {**DEFAULTS, **stored}
    if page := getattr(args, "page", None):
        match = re.fullmatch(r"\s*(\d+)\s*[xX×]\s*(\d+)\s*", page)
        if not match:
            raise ValueError(f"--page must look like 1684x2380, got {page!r}")
        options["page_width"], options["page_height"] = (
            int(match.group(1)),
            int(match.group(2)),
        )
    for key in ("brief", "print_width_pt", "min_font_pt", "render_scale"):
        if (value := getattr(args, key, None)) is not None:
            options[key] = value
    if labels := getattr(args, "required_label", None):
        options["required_labels"] = list(labels)
    for key in (
        "page_width",
        "page_height",
        "print_width_pt",
        "min_font_pt",
        "render_scale",
    ):
        if float(options[key]) <= 0:
            raise ValueError(f"{key} must be positive")
    return options


def _new_source(options: Mapping[str, Any]) -> str:
    return substitute_text(TEMPLATE.read_text(encoding="utf-8"), options, strict=True)
