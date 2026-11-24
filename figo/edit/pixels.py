"""Pixel work of the revise stage: the canvas gpt-image edits, pasting the
edit back, and checking that the model did not move the image.

All boxes are ``BBox`` in the original image's pixels. gpt-image redraws the
whole image, so only the regions are taken from its answer:
outside the regions every pixel is the original's, by construction, and
:func:`changed_outside` only confirms it. One edit may change several regions
(one per change of its plan).

No mask is sent. With one, the relay's gpt-image inpaints: it no longer sees
what lies under the mask, so it cannot recolor or restyle an element, only
draw something new there. On 2026-11-24 a request to turn a green block deep
blue came back as a black hole three times, and once was refused as "I can't
find the green Decoder block in the figure"; the same request without the
mask recolored it. Pasting back already confines the edit to the regions.

Pillow, NumPy, and OpenCV come with the ``blueprint`` extra and are imported
at their use sites.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from figo.canvas.geometry import BBox
from figo.imagegen import (
    OPENAI_MAX_EDGE,
    OPENAI_MAX_PIXELS,
    OPENAI_MAX_RATIO,
    OPENAI_MIN_PIXELS,
)
from figo.utils.images import encode_png

#: Pixels the located element is grown by on each side, so its outline and
#: antialiased edge lie inside the region.
MARGIN = 12
#: Width, in pixels, of the band inside the region's edge over which the edit
#: fades into the original, so the seam does not show.
FEATHER = 6
#: Below this per-channel difference two pixels count as the same: the PNG
#: round trip and resampling leave a level or two.
SAME = 8
#: Largest per-channel shade the model's repaint may be off by and still be
#: corrected as a tint when pasting (:func:`paste`).
MAX_TINT = 24
RED = (230, 0, 0)


@dataclass(frozen=True)
class Canvas:
    """The image gpt-image edits: the original scaled by ``scale`` at the top
    left, padded right and bottom to sizes the API takes."""

    width: int
    height: int
    scale: float
    #: The scaled original's size on the canvas.
    content: tuple[int, int]


def canvas_for(width: int, height: int) -> Canvas:
    """The canvas for a ``width`` x ``height`` original.

    gpt-image takes edges in multiples of 16, at most 3840, long:short at most
    3, and a pixel count in a range (``figo.imagegen``). The original is scaled
    into the pixel range, then padded up to the next multiples of 16 and, if it
    is longer than 3:1, to 3:1. Padding instead of stretching keeps its shapes.
    """
    scale = min(
        max(1.0, math.sqrt(OPENAI_MIN_PIXELS / (width * height))),
        math.sqrt(OPENAI_MAX_PIXELS / (width * height)),
        OPENAI_MAX_EDGE / max(width, height),
    )
    while True:
        content = (math.ceil(width * scale), math.ceil(height * scale))
        w, h = (_sixteen(v) for v in content)
        if w > OPENAI_MAX_RATIO * h:
            h = _sixteen(w / OPENAI_MAX_RATIO)
        elif h > OPENAI_MAX_RATIO * w:
            w = _sixteen(h / OPENAI_MAX_RATIO)
        if w * h <= OPENAI_MAX_PIXELS and max(w, h) <= OPENAI_MAX_EDGE:
            return Canvas(w, h, scale, content)
        scale *= 0.98  # padding pushed it over a limit; shrink a little


def _sixteen(value: float) -> int:
    return max(16, math.ceil(value / 16) * 16)


def on_canvas(image: Any, canvas: Canvas) -> Any:
    """``image`` placed on ``canvas``, the padding in its background color."""
    from PIL import Image

    scaled = image.resize(canvas.content, Image.Resampling.LANCZOS)
    placed = Image.new("RGB", (canvas.width, canvas.height), background(image))
    placed.paste(scaled, (0, 0))
    return placed


def background(image: Any) -> tuple[int, int, int]:
    """The median color of the image's border: its background, so the padding
    reads as more of it and not as something to draw on."""
    import numpy as np

    pixels = np.asarray(image)
    border = np.concatenate(
        [pixels[0], pixels[-1], pixels[:, 0], pixels[:, -1]]
    ).reshape(-1, 3)
    return tuple(int(v) for v in np.median(border, axis=0))  # type: ignore[return-value]


def from_canvas(edited: Any, canvas: Canvas, size: tuple[int, int]) -> Any:
    """The model's answer back in the original's pixels: brought to the canvas
    size (a relay may answer at another), the padding cut, scaled to ``size``."""
    from PIL import Image

    full = edited.convert("RGB").resize(
        (canvas.width, canvas.height), Image.Resampling.LANCZOS
    )
    return full.crop((0, 0, *canvas.content)).resize(size, Image.Resampling.LANCZOS)


def shift(original: Any, edited: Any, regions: Sequence[BBox]) -> tuple[float, float]:
    """How far, in pixels, ``edited`` lies moved against ``original`` (dx, dy).

    Phase correlation over the whole image, with the regions filled from the
    original in both, so the wanted change does not count as a move.
    """
    import cv2
    import numpy as np

    before = np.asarray(original.convert("L"), dtype=np.float32)
    after = np.asarray(edited.convert("L"), dtype=np.float32).copy()
    for region in regions:
        x0, y0, x1, y1 = _corners(region)
        after[y0:y1, x0:x1] = before[y0:y1, x0:x1]
    window = cv2.createHanningWindow(before.shape[::-1], cv2.CV_32F)
    (dx, dy), _ = cv2.phaseCorrelate(before, after, window)
    return float(dx), float(dy)


def paste(original: Any, edited: Any, regions: Sequence[BBox]) -> Any:
    """``original`` with each region taken from ``edited``; outside them, untouched.

    gpt-image repaints the whole canvas a shade off (a white of 253 for 255),
    which shows as a faint frame where an edit is pasted in. So each region of
    ``edited`` is first shifted by the median difference along its rim, where
    both images show the same surroundings, then faded in over :data:`FEATHER`
    pixels inside the region's edge.
    """
    import numpy as np
    from PIL import Image

    before = np.asarray(original, dtype=np.float32)
    result = before.copy()
    after = np.asarray(edited, dtype=np.float32)
    height, width = before.shape[:2]
    ys, xs = np.mgrid[0:height, 0:width]
    for region in regions:
        x0, y0, x1, y1 = _corners(region)
        # Distance of each pixel inside the region to its nearest edge, in
        # pixels: 1 on the edge's pixels, 0 and below outside the region.
        inside = np.minimum.reduce([xs - x0 + 1, x1 - xs, ys - y0 + 1, y1 - ys])
        rim = (inside >= 1) & (inside <= FEATHER)
        offset = np.median(before[rim] - after[rim], axis=0) if rim.any() else 0
        # A large offset is a real difference, not a tint; leave it to the checks.
        offset = np.where(np.abs(offset) <= MAX_TINT, offset, 0)
        alpha = np.clip(inside / FEATHER, 0.0, 1.0)[..., None]
        result = result * (1 - alpha) + np.clip(after + offset, 0, 255) * alpha
    return Image.fromarray(np.rint(result).astype(np.uint8), "RGB")


def changed_outside(original: Any, result: Any, regions: Sequence[BBox]) -> int:
    """Pixels outside the regions that differ from the original."""
    import numpy as np

    before = np.asarray(original, dtype=np.int16)
    after = np.asarray(result, dtype=np.int16)
    changed = np.abs(before - after).max(axis=2) > SAME
    for region in regions:
        x0, y0, x1, y1 = _corners(region)
        changed[y0:y1, x0:x1] = False
    return int(changed.sum())


def marked(image: Any, regions: Sequence[BBox], labels: Sequence[str] = ()) -> bytes:
    """``image`` with each region outlined in red and, if given, its label
    (``c1``) written at its top left, for the agent and the user to check."""
    from PIL import ImageDraw, ImageFont

    copy = image.convert("RGB")
    draw = ImageDraw.Draw(copy)
    width = max(2, round(max(copy.size) / 400))
    font = ImageFont.load_default(size=max(14, round(max(copy.size) / 60)))
    for region, label in zip(regions, [*labels, *[""] * len(regions)], strict=False):
        x0, y0, x1, y1 = _corners(region)
        draw.rectangle((x0, y0, x1, y1), outline=RED, width=width)
        if label:
            left, top, right, bottom = draw.textbbox((x0, y0), label, font=font)
            pad = width + 2
            draw.rectangle((left, top, right + 2 * pad, bottom + 2 * pad), fill=RED)
            draw.text((x0 + pad, y0 + pad), label, fill="white", font=font)
    return encode_png(copy)


def crop(image: Any, region: BBox) -> bytes:
    """The region of ``image`` as PNG (for reading its text)."""
    return encode_png(image.crop(_corners(region)))


def grown(region: BBox, size: tuple[int, int], margin: int = MARGIN) -> BBox:
    """``region`` grown by ``margin`` on each side, inside the image."""
    width, height = size
    x0, y0 = max(0.0, region.x - margin), max(0.0, region.y - margin)
    x1 = min(float(width), region.x2 + margin)
    y1 = min(float(height), region.y2 + margin)
    return BBox(x0, y0, x1 - x0, y1 - y0)


def _corners(region: BBox, scale: float = 1.0) -> tuple[int, int, int, int]:
    """The region as whole pixels (x0, y0, x1, y1), grown outward to cover it."""
    return (
        math.floor(region.x * scale),
        math.floor(region.y * scale),
        math.ceil(region.x2 * scale),
        math.ceil(region.y2 * scale),
    )
