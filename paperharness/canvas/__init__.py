"""The shared creation environment: workspace, scene model, rendering, checks, diffs.

Figures (SVG) and posters (HTML) use the same scene model, checks, and diff,
which is what lets a figure be edited, re-checked, and reused in a poster.
"""

from paperharness.canvas.checks import (
    CHECKS,
    FIGURE_CHECKS,
    POSTER_CHECKS,
    CheckContext,
    CheckReport,
    Finding,
    register_check,
    run_checks,
)
from paperharness.canvas.diff import SceneDiff, diff_scenes
from paperharness.canvas.geometry import Affine, BBox
from paperharness.canvas.render import Renderer, RenderOutput, make_renderer
from paperharness.canvas.scene import Scene, SceneObject, TextRun
from paperharness.canvas.svg import SvgParseError, parse_svg
from paperharness.canvas.workspace import Workspace

__all__ = [
    "CHECKS",
    "FIGURE_CHECKS",
    "POSTER_CHECKS",
    "Affine",
    "BBox",
    "CheckContext",
    "CheckReport",
    "Finding",
    "RenderOutput",
    "Renderer",
    "Scene",
    "SceneDiff",
    "SceneObject",
    "SvgParseError",
    "TextRun",
    "Workspace",
    "diff_scenes",
    "make_renderer",
    "parse_svg",
    "register_check",
    "run_checks",
]
