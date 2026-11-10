"""The shared creation environment: workspace, scene model, rendering, checks, diffs.

Figures (SVG) and posters (HTML) use the same scene model, checks, and diff,
which is what lets a figure be re-checked later and reused in a poster.

Each capture runs one pass through the modules: ``svg`` or ``html`` parses the
source into a ``scene`` (objects, text runs, boxes from ``geometry``),
``render`` measures it exactly in a browser when one is available, ``checks``
reports findings on it (posters also get panel ratios from ``fill``), and
``toolkit`` stores the result as a revision of the ``workspace``. ``diff``
compares two revisions object by object, and ``overlay`` draws object IDs over
a figure's render for the agent.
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
