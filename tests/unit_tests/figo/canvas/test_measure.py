"""Pixel measurement: line dashes from the ink."""

from __future__ import annotations

import io

import numpy as np
from PIL import Image, ImageDraw

from figo.canvas.geometry import BBox
from figo.canvas.measure import Pixels


def _png(draw) -> bytes:
    image = Image.new("RGB", (1000, 600), "white")
    draw(ImageDraw.Draw(image))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def test_content_box_finds_what_is_drawn_inside_a_region() -> None:
    image = np.full((200, 300, 3), 235, dtype=np.uint8)
    image[50:120, 80:210] = (20, 20, 20)
    buffer = io.BytesIO()
    Image.fromarray(image).save(buffer, format="PNG")
    found = Pixels(buffer.getvalue()).content_box(BBox(0, 0, 300, 200))
    assert found is not None and found.to_list() == [80, 50, 130, 70]
    # A region holding only its background has no content.
    assert Pixels(buffer.getvalue()).content_box(BBox(0, 0, 20, 20)) is None


def test_arrow_dashes_are_measured() -> None:
    def dashed(pen: ImageDraw.ImageDraw) -> None:
        for x in range(100, 700, 20):
            pen.line((x, 300, x + 10, 300), fill=(20, 20, 20), width=3)
        pen.line((100, 400, 700, 400), fill=(20, 20, 20), width=3)

    pixels = Pixels(_png(dashed))
    dashed_line = pixels.line([(100, 300), (700, 300)])
    solid_line = pixels.line([(100, 400), (700, 400)])
    assert dashed_line is not None and dashed_line.dash is not None
    assert solid_line is not None and solid_line.dash is None
