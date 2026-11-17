"""Make a picture's plain background transparent.

Image models without a transparent output draw assets on white (the prompt
asks for it). The background is the near-white region connected to the
picture's border: flood-filling from the border clears it and keeps white
inside the subject, such as the white of an eye or a page. A heavier remover
(rembg) can replace :func:`clear_background` behind the same signature.
"""

from __future__ import annotations

from paperharness.utils.images import encode_png, open_rgba

#: Largest per-channel distance from white that still counts as background:
#: above JPEG-like noise and anti-aliasing halos, below pale fills (#e8f0fb).
WHITE_TOLERANCE = 24
#: Border pixels flood-filled from, every this many pixels along each edge.
BORDER_STEP = 16


def clear_background(png: bytes) -> bytes:
    """``png`` with its near-white border region transparent, as RGBA PNG."""
    from PIL import ImageDraw

    image = open_rgba(png)
    width, height = image.size
    clear = (255, 255, 255, 0)
    seeds = [(x, y) for x in range(0, width, BORDER_STEP) for y in (0, height - 1)]
    seeds += [(x, y) for y in range(0, height, BORDER_STEP) for x in (0, width - 1)]
    for seed in seeds:
        r, g, b, a = image.getpixel(seed)
        # Only seeds on the background start a fill; a cleared pixel has alpha 0.
        if a and min(r, g, b) >= 255 - WHITE_TOLERANCE:
            ImageDraw.floodfill(image, seed, clear, thresh=WHITE_TOLERANCE)
    return encode_png(image)


def trim(png: bytes, margin: int = 4) -> bytes:
    """``png`` cropped to its visible pixels plus ``margin``, so a placed asset
    fills its box instead of floating in empty space."""
    image = open_rgba(png)
    box = image.getchannel("A").getbbox()
    if box is None:
        return png
    left, top, right, bottom = box
    box = (
        max(0, left - margin),
        max(0, top - margin),
        min(image.width, right + margin),
        min(image.height, bottom + margin),
    )
    return encode_png(image.crop(box))
