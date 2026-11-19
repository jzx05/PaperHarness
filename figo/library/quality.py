"""Quality signals of a library figure, to put the doubtful ones first in review.

They only order and flag the review page; a person decides. Both are
measured on the stored PNG:

- ``short_side``: pixels of the shorter edge. A figure saved small cannot
  show its labels when the image model looks at it.
- ``edge``: how crisp its edges are, the 90th percentile of the brightness
  step between neighboring pixels (0 to 255), over the pixels on an edge
  (a step above :data:`EDGE_FLOOR`; a figure is mostly blank page). A
  vector-rendered line steps by 200 or more; a blur spreads each edge over
  several pixels, so its steps shrink: a 2-pixel Gaussian blur of a black
  frame measures 36.
"""

from __future__ import annotations

from pathlib import Path

#: Below these a figure is flagged in review; a flag is a hint, never a
#: verdict. On PaperBanana's reference figures, all sharp by eye, ``edge``
#: runs from 73 (pale pastel ones) to 255, median 163.
MIN_SHORT_SIDE = 400
MIN_EDGE = 60.0
#: A step this small is shading or compression noise, not an edge.
EDGE_FLOOR = 8


def measure(path: Path) -> dict[str, float]:
    import numpy as np
    from PIL import Image

    gray = np.asarray(Image.open(path).convert("L"), dtype=np.int16)
    steps = np.concatenate(
        [np.abs(np.diff(gray, axis=0)).ravel(), np.abs(np.diff(gray, axis=1)).ravel()]
    )
    edges = steps[steps > EDGE_FLOOR]
    return {
        "short_side": float(min(gray.shape)),
        "edge": float(np.percentile(edges, 90)) if edges.size else 0.0,
    }


def flags(quality: dict[str, float]) -> list[str]:
    """What looks wrong, by name; empty when nothing does or nothing is measured."""
    found = []
    if quality.get("short_side", MIN_SHORT_SIDE) < MIN_SHORT_SIDE:
        found.append("small")
    if quality.get("edge", MIN_EDGE) < MIN_EDGE:
        found.append("blurry")
    return found


def doubt(quality: dict[str, float]) -> tuple[int, float, float]:
    """Sort key for review: flagged figures first, then the least crisp, then
    the smallest."""
    return (
        -len(flags(quality)),
        quality.get("edge", 0.0),
        quality.get("short_side", 0.0),
    )
