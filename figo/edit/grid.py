"""``trace_grid``: a grid of the original redrawn as editable vector cells.

Token rows, similarity matrices, score strips, color bars, legend swatches:
figures draw them as rows and columns of flat boxes. Each box is easy to draw
and tedious in bulk, so an agent left to it crops the grid as a picture,
which the user cannot recolor and which arrows then cross (``docs/edit.md``).
This tool measures every cell from the original and writes the grid as one
SVG group of ``<rect>``s, one per cell, at the original's place.

Measurement, per cell, in the original's pixels (the agent gives the region,
the rows and columns, and the gap between cells):

- **fill**: the median color of the cell's middle;
- **outline**: walking inward from the cell's edge, the run of pixels that
  differ from the fill (and from the background, which a cell boxed a little
  wide starts with); its median color, and its width as the widest seen in the
  grid, since a line shared by two cells shows each only half of it;
- **corner radius**: how far along the diagonal from a corner the background
  reaches before the cell begins (a circle of radius r leaves r(1 - 1/sqrt 2)).
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from figo.canvas.geometry import BBox
from figo.canvas.svg import iter_elements
from figo.figure.layout_tools import layout_scale
from figo.figure.ops import FigureOps, parse_fragment
from figo.tools.base import ToolResult, tool, tool_error
from figo.utils.images import open_rgb

if TYPE_CHECKING:
    from figo.figure.toolkit import FigureToolkit

#: Color distance (RGB, 0-255 a channel) past which two pixels differ.
DIFFERENT = 40.0
#: The outline is looked for this deep into a cell, at most, in pixels.
MAX_DEPTH = 8
#: Share of a side the outline is sampled on, around its middle (the corners
#: are rounded or shared).
SIDE = 0.6


@dataclass(frozen=True)
class Cell:
    """One measured cell, in the original's pixels."""

    #: The cell's outer edge (the outline's outer side, else the fill's).
    box: BBox
    fill: str
    stroke: str | None
    stroke_width: float
    radius: float


def measure_grid(
    image: Any, region: BBox, rows: int, cols: int, gap: float = 0.0
) -> list[list[Cell]]:
    """The cells of the grid in ``region`` of ``image`` (a Pillow RGB image),
    row by row. ``gap`` is the space between neighboring cells, in pixels.

    Raises:
        ValueError: If the cells come out smaller than 4 pixels.
    """
    import numpy as np

    pixels = np.asarray(image.convert("RGB"), dtype=np.float32)
    width = (region.w - (cols - 1) * gap) / cols
    height = (region.h - (rows - 1) * gap) / rows
    if width < 4 or height < 4:
        raise ValueError(
            f"cells of {width:.1f} x {height:.1f} px: check the region, rows, cols, and gap"
        )
    background = _ring(pixels, region, outside=True)
    measured = [
        [
            _cell(
                pixels,
                BBox(
                    region.x + c * (width + gap),
                    region.y + r * (height + gap),
                    width,
                    height,
                ),
                background,
                gap > 0,
            )  # fmt: skip
            for c in range(cols)
        ]
        for r in range(rows)
    ]
    if gap <= 0:
        # Cells that touch share their lines: read the lines off the boundaries.
        lines = _grid_lines(pixels, region, rows, cols, measured)
        if lines is None:
            return [[Cell(c.box, c.fill, None, 0, 0) for c in row] for row in measured]
        color, line = lines
    else:
        # One line width and color for the grid: the widest seen, in its most
        # common color.
        strokes = [c for row in measured for c in row if c.stroke]
        if not strokes:
            return measured
        line = max(c.stroke_width for c in strokes)
        colors = [c.stroke for c in strokes]
        color = max(set(colors), key=colors.count)
    return [
        [
            Cell(c.box, c.fill, color, line, c.radius) if c.stroke or gap <= 0 else c
            for c in row
        ]
        for row in measured
    ]


def _cell(pixels: Any, box: BBox, background: Any, gapped: bool) -> Cell:
    import numpy as np

    x0, y0, x1, y1 = _ints(box)
    middle = pixels[
        y0 + (y1 - y0) * 3 // 10 : y1 - (y1 - y0) * 3 // 10 or y0 + 1,
        x0 + (x1 - x0) * 3 // 10 : x1 - (x1 - x0) * 3 // 10 or x0 + 1,
    ]
    fill = np.median(middle.reshape(-1, 3), axis=0)
    depth = min(MAX_DEPTH, (x1 - x0) // 3, (y1 - y0) // 3)
    rings = [_ring(pixels, box.inset(d)) for d in range(depth)]
    # Skip the background a cell boxed a little wide starts with.
    start = 0
    while (
        gapped
        and start < depth
        and _near(rings[start], background)
        and not _near(rings[start], fill)
    ):
        start += 1
    outline = []
    for color in rings[start:]:
        if _near(color, fill):
            break
        outline.append(color)
    stroke = _hex(np.median(outline, axis=0)) if outline else None
    return Cell(
        box=box.inset(start),
        fill=_hex(fill),
        stroke=stroke,
        stroke_width=float(len(outline)),
        radius=_radius(pixels, box.inset(start), background) if gapped else 0.0,
    )


def _grid_lines(
    pixels: Any, region: BBox, rows: int, cols: int, cells: list[list[Cell]]
) -> tuple[str, float] | None:
    """The color and width of the lines between touching cells, or ``None``
    when the cells meet with no line. Across each inner boundary, the pixel
    farthest from both neighbors' fills is the line's; the run of such pixels
    is its width."""
    import numpy as np

    width, height = region.w / cols, region.h / rows
    reach = MAX_DEPTH // 2
    picked, widths = [], []

    def across(strip: Any, a: str, b: str) -> None:
        fills = np.array([_rgb(a), _rgb(b)], dtype=np.float32)
        far = np.linalg.norm(strip[:, None, :] - fills[None], axis=2).min(axis=1)
        if far.max() > DIFFERENT:
            picked.append(strip[int(far.argmax())])
            widths.append(int((far > DIFFERENT).sum()))

    for r in range(rows):
        for c in range(1, cols):
            x = round(region.x + c * width)
            for y in range(
                round(region.y + (r + 0.3) * height),
                round(region.y + (r + 0.7) * height),
                3,
            ):
                across(
                    pixels[y, x - reach : x + reach + 1],
                    cells[r][c - 1].fill,
                    cells[r][c].fill,
                )
    for r in range(1, rows):
        y = round(region.y + r * height)
        for c in range(cols):
            for x in range(
                round(region.x + (c + 0.3) * width),
                round(region.x + (c + 0.7) * width),
                3,
            ):
                across(
                    pixels[y - reach : y + reach + 1, x],
                    cells[r - 1][c].fill,
                    cells[r][c].fill,
                )
    samples = (rows * (cols - 1) + cols * (rows - 1)) or 1
    # Lines are seen at most boundaries, or there are none.
    if len(picked) < samples:
        return None
    return _hex(np.median(picked, axis=0)), float(np.median(widths))


def _rgb(color: str) -> tuple[int, int, int]:
    return tuple(int(color[i : i + 2], 16) for i in (1, 3, 5))  # type: ignore[return-value]


def _ring(pixels: Any, box: BBox, *, outside: bool = False) -> Any:
    """The median color of a one-pixel ring on ``box``'s edge (just outside it
    with ``outside``), sampled on the middle of each side."""
    import numpy as np

    height, width = pixels.shape[:2]
    x0, y0, x1, y1 = _ints(box)
    if outside:
        x0, y0, x1, y1 = x0 - 2, y0 - 2, x1 + 1, y1 + 1
    x0, x1 = max(0, x0), min(width - 1, x1 - 1)
    y0, y1 = max(0, y0), min(height - 1, y1 - 1)
    cut_x = int((x1 - x0) * (1 - SIDE) / 2)
    cut_y = int((y1 - y0) * (1 - SIDE) / 2)
    sides = [
        pixels[y0, x0 + cut_x : x1 - cut_x + 1],
        pixels[y1, x0 + cut_x : x1 - cut_x + 1],
        pixels[y0 + cut_y : y1 - cut_y + 1, x0],
        pixels[y0 + cut_y : y1 - cut_y + 1, x1],
    ]
    return np.median(np.concatenate([s.reshape(-1, 3) for s in sides]), axis=0)


def _radius(pixels: Any, box: BBox, background: Any) -> float:
    """The corner radius: background pixels along each corner's diagonal."""
    x0, y0, x1, y1 = _ints(box)
    limit = min(x1 - x0, y1 - y0) // 2
    steps = []
    for (cx, cy), (dx, dy) in [
        ((x0, y0), (1, 1)), ((x1 - 1, y0), (-1, 1)),
        ((x0, y1 - 1), (1, -1)), ((x1 - 1, y1 - 1), (-1, -1)),
    ]:  # fmt: skip
        k = 0
        while k < limit and _near(pixels[cy + k * dy, cx + k * dx], background):
            k += 1
        steps.append(k)
    steps.sort()
    # A circle of radius r leaves r (1 - 1/sqrt 2) of its corner's diagonal
    # to the background; the median corner, against a stray pixel.
    return round((steps[1] + steps[2]) / 2 / (1 - 1 / math.sqrt(2)), 1)


def _near(a: Any, b: Any) -> bool:
    import numpy as np

    return float(np.linalg.norm(np.asarray(a) - np.asarray(b))) <= DIFFERENT


def _hex(color: Any) -> str:
    return "#" + "".join(f"{int(round(v)):02x}" for v in color)


def _ints(box: BBox) -> tuple[int, int, int, int]:
    return round(box.x), round(box.y), round(box.x2), round(box.y2)


def grid_svg(grid_id: str, cells: list[list[Cell]], scale: Any) -> str:
    """The grid as one ``<g>`` of ``<rect>``s in canvas units; ``scale`` maps
    the original's pixels to the canvas (``figure.layout.Scale``). Each rect's
    stroke is centered on its geometry, so the geometry sits half a line in."""
    rects = []
    for r, row in enumerate(cells, 1):
        for c, cell in enumerate(row, 1):
            width = cell.stroke_width * scale.mean
            placed = scale.box(cell.box).inset(width / 2)
            radius = max(0.0, cell.radius * scale.mean - width / 2)
            stroke = (
                f' stroke="{cell.stroke}" stroke-width="{width:.2f}"'
                if cell.stroke
                else ""
            )
            corner = f' rx="{radius:.1f}"' if radius >= 0.5 else ""
            rects.append(
                f'<rect id="{grid_id}-r{r}c{c}" x="{placed.x:.1f}" y="{placed.y:.1f}" '
                f'width="{placed.w:.1f}" height="{placed.h:.1f}"{corner} '
                f'fill="{cell.fill}"{stroke}/>'
            )
    return f'<g id="{grid_id}">' + "".join(rects) + "</g>"


#: A grid's id: ``grid-`` plus lowercase words; its cells add ``-r<row>c<col>``.
GRID_ID = re.compile(r"grid-[a-z0-9][a-z0-9-]*")


class GridTools:
    """``trace_grid``, bound to a reconstruction's figure toolkit."""

    def __init__(self, toolkit: FigureToolkit) -> None:
        self._toolkit = toolkit
        self._ops = FigureOps(toolkit)

    @tool
    def trace_grid(
        self,
        id: str,
        region: list[float],
        rows: int,
        cols: int,
        into: str,
        gap: float = 0.0,
    ) -> ToolResult:
        """Redraw a grid of the original as vector cells: token rows, matrices, heatmaps, score strips, color bars, legend swatches. Each cell's fill, outline, and corner radius are measured from the original; the grid is written into an element of figure.svg as one group, one <rect> per cell (id-r1c1, id-r1c2, ...), at the original's place. Tracing the same id again replaces it. Use it instead of cropping anything made of flat boxes.

        Args:
            id: The grid's id, `grid-` plus lowercase words, e.g. grid-similarity.
            region: [x, y, w, h] of the whole grid in the original's pixels, outer outline included.
            rows: Number of rows of cells.
            cols: Number of columns of cells.
            into: Id of the element it belongs to (a node, group, or extra).
            gap: Pixels between neighboring cells; 0 when they touch and share their lines.
        """
        if not GRID_ID.fullmatch(id):
            return tool_error(
                "invalid_id", f"{id!r}: the id is grid- plus lowercase words"
            )
        if len(region) != 4 or rows < 1 or cols < 1 or gap < 0:
            return tool_error(
                "invalid_grid",
                "region is [x, y, w, h]; rows and cols at least 1; gap >= 0",
            )
        pack = self._toolkit.pack
        image = open_rgb(pack.blueprint_path.read_bytes())
        try:
            cells = measure_grid(image, BBox.from_list(region), rows, cols, gap)
        except ValueError as exc:
            return tool_error("invalid_grid", str(exc))
        root = self._ops.load()
        target = next((e for e in iter_elements(root) if e.get("id") == into), None)
        if target is None:
            return tool_error("unknown_id", f"no element with id {into!r}")
        parents = {child: parent for parent in iter_elements(root) for child in parent}
        for element in [e for e in parents if e.get("id") == id]:
            parents[element].remove(element)
        scale = layout_scale(self._toolkit, image.size)
        target.append(parse_fragment(root, grid_svg(id, cells, scale)))
        self._ops.save(root)
        first = cells[0][0]
        return ToolResult(data={
            "placed": id, "cells": rows * cols, "into": into,
            "outline": f"{first.stroke} {first.stroke_width:g}px" if first.stroke else None,
            "fills": sorted({c.fill for row in cells for c in row}),
        })  # fmt: skip
