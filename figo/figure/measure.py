"""Colors measured from a reference figure's pixels.

When the user picks a library figure as a direction's reference, the image
request names that figure's own colors, so the prompt and the picture say
the same thing (``docs/design.md`` §9). The colors are measured, not asked of
a model: the paper (the color along the picture's edge) is set aside, the
darkest common color is the ink of outlines and text, and the rest, by area,
are the fills.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from figo.canvas.colors import hex_color

#: The picture is reduced to this longest side first: fills are large flat
#: areas, and a smaller picture measures them as well and much faster.
MEASURE_SIDE = 480
#: A pixel this close (RGB distance) to the paper is paper.
PAPER_DISTANCE = 24
#: Ink is darker than this (mean of the channels, 0-255).
INK_LEVEL = 90
#: Fills named at most, and the least share of the non-paper pixels a fill
#: covers: a one-pixel antialiasing fringe or a small icon stays out.
MAX_FILLS = 8
MIN_FILL_SHARE = 0.02
#: Two fills closer than this are one: a fill split across color bins.
SAME_FILL = 28
#: Bin width per channel, as :func:`figo.canvas.measure.colors` uses.
COLOR_BIN = 16


@dataclass(frozen=True)
class ReferenceColors:
    #: Fill colors as ``#rrggbb``, largest area first.
    fills: list[str] = field(default_factory=list)
    #: The color of outlines and text, or ``None`` if the figure has too
    #: little dark ink to tell.
    ink: str | None = None


def reference_colors(png: bytes) -> ReferenceColors:
    """The fills and the ink of the figure in ``png``."""
    import numpy as np

    from figo.canvas.measure import dominant
    from figo.utils.images import open_rgb

    image = open_rgb(png)
    scale = MEASURE_SIDE / max(image.size)
    if scale < 1:
        # Nearest neighbor: averaging would invent blends of neighboring colors.
        size = (max(1, round(image.width * scale)), max(1, round(image.height * scale)))
        image = image.resize(size, resample=0)
    grid = np.asarray(image, dtype=np.float64)
    pixels = grid.reshape(-1, 3)
    # The paper is what the edge shows: a figure has a margin, while its
    # largest panel can cover more area than the paper does.
    edge = np.concatenate([grid[0], grid[-1], grid[:, 0], grid[:, -1]])
    paper = dominant(edge)
    marks = pixels[np.linalg.norm(pixels - paper, axis=1) > PAPER_DISTANCE]
    if not len(marks):
        return ReferenceColors()
    dark = marks.mean(axis=1) < INK_LEVEL
    ink = hex_color(dominant(marks[dark])) if dark.mean() >= MIN_FILL_SHARE else None
    return ReferenceColors(fills=_fills(marks[~dark], len(marks)), ink=ink)


def _fills(region: Any, total: int) -> list[str]:
    """The main colors of ``region`` by area, merging near-identical ones."""
    import numpy as np

    if not len(region):
        return []
    bins = (region // COLOR_BIN).astype(np.int32)
    keys = bins[:, 0] * 65536 + bins[:, 1] * 256 + bins[:, 2]
    _values, inverse, counts = np.unique(keys, return_inverse=True, return_counts=True)
    found: list[Any] = []
    for index in np.argsort(counts)[::-1]:
        if counts[index] / total < MIN_FILL_SHARE or len(found) == MAX_FILLS:
            break
        mean = region[inverse.ravel() == index].mean(axis=0)
        if all(np.linalg.norm(mean - kept) >= SAME_FILL for kept in found):
            found.append(mean)
    return [hex_color(color) for color in found]
