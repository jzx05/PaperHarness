"""Figure task spec, options, and toolkit factory.

Options resolve in three layers: the ``DEFAULTS`` below, then the options
stored when the workspace was created (``.paperharness/options.json``), then
the flags of the current command. The merged options are stored only when the
command creates the workspace; later flags apply to that command alone.
Numeric options must be positive.
"""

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

#: Option defaults. Canvas sizes are in SVG user units. ``print_width_pt`` is
#: the width the figure is assumed to print at; with ``min_font_pt`` it sets the
#: legibility floor of the ``min_font_size`` check. ``render_scale`` is the
#: device pixel ratio of renders. ``brief`` and ``required_labels`` describe
#: what to draw and which labels must appear.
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
    )


def get_toolkit(
    *,
    workspace: Workspace,
    config: RunConfig,
    renderer: Renderer,
    trace_path: Path | None = None,
):
    """Build the figure toolkit for one session.

    The harness file tools (``read_text_file``, ``write_text_file``,
    ``list_dir``) may read the workspace and the guides and may write the
    workspace; ``.paperharness/`` (revision history and stored options) stays
    read-only. The agent's own file tools are outside this policy.
    """
    # Imported here so task discovery and CLI help stay cheap.
    from paperharness.session.runner import prompt_variables
    from tasks.figure.toolkit import FigureToolkit

    options = config.options
    access = FileAccess(
        base_dir=workspace.root,
        read_roots=(workspace.root, GUIDES_DIR),
        write_roots=(workspace.root,),
        protected=(workspace.state_dir,),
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
        check_context=context,
        access=access,
        paper=config.paper,
        variables=prompt_variables(get_task_spec(), workspace, config),
        trace_path=trace_path,
        render_scale=float(options["render_scale"]),
    )


def _add_cli_args(parser: argparse.ArgumentParser) -> None:
    # Every option defaults to None so the stored workspace options apply unless
    # a flag overrides them (see ``TaskSpec.add_cli_args``).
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
        # Accepts "1200x600", "1200 X 600", or "1200×600".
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
    # Strict: a placeholder in the template without a matching option raises
    # instead of reaching the workspace as literal ``{{name}}`` text.
    return substitute_text(TEMPLATE.read_text(encoding="utf-8"), options, strict=True)
