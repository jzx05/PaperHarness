"""Figure toolkit: SVG measurement plus semantic operations.

A measurement parses the source first, so a malformed SVG is reported as an
error without starting the browser. The source is then rendered with
``data-ph-idx`` on every element; when the renderer measures boxes, they
replace the approximate geometry (``exact``), otherwise geometry stays
``approx``.
"""

from __future__ import annotations

from typing import Any

from paperharness.canvas.checks import FIGURE_CHECKS
from paperharness.canvas.overlay import overlay_svg
from paperharness.canvas.svg import SvgParseError, annotate_indices, parse_svg
from paperharness.canvas.toolkit import CanvasToolkit, Measurement
from paperharness.tools.base import iter_tools
from tasks.figure.ops import FigureOps


class FigureToolkit(CanvasToolkit):
    """Toolkit for ``figure.svg`` workspaces."""

    checks = FIGURE_CHECKS

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.add_tools(iter_tools(FigureOps(self)))

    def measure(self, source: str, *, rasterize: bool, overlay: bool) -> Measurement:
        try:
            scene = parse_svg(source)
        except SvgParseError as exc:
            return Measurement(scene=None, error=str(exc), backend=self.renderer.name)
        # The indices map each measured box back to its element; they exist only
        # in the rendered copy, never in the workspace source.
        output = self.renderer.render_svg(
            annotate_indices(source),
            base_dir=self.workspace.root,
            scale=self.render_scale,
            rasterize=rasterize,
        )
        # Without measured boxes (null renderer, failed render) the approximate
        # scene stands; a render error still fails the verdict on its own.
        if output.boxes:
            scene = parse_svg(source, exact_boxes=output.boxes)
        overlay_png = None
        if overlay and output.png is not None:
            # The overlay is a second render of the source with ID boxes drawn
            # on top, so it shares the figure's coordinates exactly.
            overlay_png = self.renderer.render_svg(
                overlay_svg(source, scene),
                base_dir=self.workspace.root,
                scale=self.render_scale,
                rasterize=True,
            ).png
        return Measurement(
            scene=scene,
            png=output.png,
            overlay_png=overlay_png,
            error=output.error,
            backend=output.backend,
        )
