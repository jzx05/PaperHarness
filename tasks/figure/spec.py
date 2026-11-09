"""Figure task spec, options, and toolkit factory."""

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
from tasks.figure.prompt_bundle import system_prompt, user_prompt

PACKAGE_DIR = Path(__file__).resolve().parent
GUIDES_DIR = PACKAGE_DIR / "guides"
TEMPLATE = PACKAGE_DIR / "templates" / "blank.svg"

DEFAULTS: dict[str, Any] = {
    "canvas_width": 1200,
    "canvas_height": 600,
    "brief": "",
    "print_width_pt": 400.0,
    "min_font_pt": 6.0,
    "render_scale": 1.0,
    "required_labels": [],
}


def get_task_spec() -> TaskSpec:
    """Return the figure task descriptor."""
    return TaskSpec(
        name="figure",
        description="Method/framework figures as annotated SVG",
        source_name="figure.svg",
        prompts=PromptBundle(system=system_prompt, user=user_prompt),
        add_cli_args=_add_cli_args,
        parse_options=_parse_options,
        new_source=_new_source,
        guides_dir=GUIDES_DIR,
        default_profile="ops",
    )


def get_toolkit(
    *,
    workspace: Workspace,
    config: RunConfig,
    renderer: Renderer,
    trace_path: Path | None = None,
):
    """Build the figure toolkit for one session."""
    from paperharness.session.runner import prompt_variables
    from tasks.figure.toolkit import FigureToolkit

    if config.profile.name == "fill":
        raise ValueError(
            "the figure task has no panels to fill; profile 'fill' is not available "
            "(use code, render, inspect, or ops)"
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
    return FigureToolkit(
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
    group = parser.add_argument_group("figure options")
    group.add_argument(
        "--canvas", help="canvas size WxH in SVG units (default 1200x600)"
    )
    group.add_argument(
        "--brief", help="what the figure should show (default: the method overview)"
    )
    group.add_argument(
        "--print-width-pt", type=float, help="printed figure width (default 400)"
    )
    group.add_argument(
        "--min-font-pt", type=float, help="smallest printed font size (default 6)"
    )
    group.add_argument(
        "--required-label",
        action="append",
        help="label the figure must contain (repeatable)",
    )
    group.add_argument(
        "--render-scale", type=float, help="device pixel ratio of renders (default 1.0)"
    )


def _parse_options(
    args: argparse.Namespace, stored: Mapping[str, Any]
) -> dict[str, Any]:
    options = {**DEFAULTS, **stored}
    if canvas := getattr(args, "canvas", None):
        match = re.fullmatch(r"\s*(\d+)\s*[xX×]\s*(\d+)\s*", canvas)
        if not match:
            raise ValueError(f"--canvas must look like 1200x600, got {canvas!r}")
        options["canvas_width"], options["canvas_height"] = (
            int(match.group(1)),
            int(match.group(2)),
        )
    for key in ("brief", "print_width_pt", "min_font_pt", "render_scale"):
        if (value := getattr(args, key, None)) is not None:
            options[key] = value
    if labels := getattr(args, "required_label", None):
        options["required_labels"] = list(labels)
    for key in (
        "canvas_width",
        "canvas_height",
        "print_width_pt",
        "min_font_pt",
        "render_scale",
    ):
        if float(options[key]) <= 0:
            raise ValueError(f"{key} must be positive")
    return options


def _new_source(options: Mapping[str, Any]) -> str:
    return substitute_text(TEMPLATE.read_text(encoding="utf-8"), options, strict=True)
