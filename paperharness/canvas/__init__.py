"""The measurement environment: scene model, browser rendering, checks, diffs.

Each capture runs one pass through the modules: ``svg`` reads the source's
annotations, ``render`` measures every element in the browser, ``svg`` merges
the two into a ``scene`` (boxes from ``geometry``), and ``checks`` reports
findings on it, grouped by the gate's classes. ``diff`` compares two scenes
object by object, and ``overlay`` draws object IDs over a render for the agent.
"""

from paperharness.canvas.checks import (
    CHECKS,
    FIGURE_CHECKS,
    GATE_CLASSES,
    CheckContext,
    CheckReport,
    Finding,
    register_check,
    run_checks,
)
from paperharness.canvas.diff import SceneDiff, diff_scenes
from paperharness.canvas.geometry import BBox
from paperharness.canvas.render import Renderer, RenderOutput, open_renderer
from paperharness.canvas.scene import Scene, SceneObject, TextRun
from paperharness.canvas.svg import SvgParseError, parse_svg

__all__ = [
    "CHECKS",
    "FIGURE_CHECKS",
    "GATE_CLASSES",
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
    "diff_scenes",
    "open_renderer",
    "parse_svg",
    "register_check",
    "run_checks",
]
