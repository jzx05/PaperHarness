"""Pixel measurement: line dashes from the ink."""

from __future__ import annotations

import io

from PIL import Image, ImageDraw

from figo.canvas.measure import Pixels


def _png(draw) -> bytes:
    image = Image.new("RGB", (1000, 600), "white")
    draw(ImageDraw.Draw(image))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def test_arrow_dashes_are_measured() -> None:
    def dashed(pen: ImageDraw.ImageDraw) -> None:
        for x in range(100, 700, 20):
            pen.line((x, 300, x + 10, 300), fill=(20, 20, 20), width=3)
        pen.line((100, 400, 700, 400), fill=(20, 20, 20), width=3)

    pixels = Pixels(_png(dashed))
    assert pixels.line([(100, 300), (700, 300)]).dash is not None
    assert pixels.line([(100, 400), (700, 400)]).dash is None

