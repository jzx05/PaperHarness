"""Crops from the blueprint: the marks they lose, and the outline they take in."""

from __future__ import annotations

import io

import numpy as np
from PIL import Image, ImageDraw

from figo.canvas.geometry import BBox
from figo.canvas.measure import Pixels
from figo.vector.crops import clean


def _png(draw) -> bytes:
    image = Image.new("RGB", (1000, 600), "white")
    draw(ImageDraw.Draw(image))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def test_crops_lose_the_arrows_and_text_the_svg_draws() -> None:
    picture = np.full((100, 200, 3), 230.0)
    picture[:, :, 2] = np.linspace(150, 255, 200)  # a gradient behind
    picture[48:52, :] = (20, 20, 20)  # an arrow across it
    picture[10:20, 20:60:6] = (0, 0, 0)  # a word: thin strokes on the background
    origin = BBox(1000, 500, 200, 100)
    cleaned = clean(
        picture,
        origin,
        [BBox(1018, 508, 44, 14)],
        [([(1000, 550), (1200, 550)], 4, "#141414")],
    ).astype(float)
    assert cleaned[48:52].min() > 120 and cleaned[10:20, 20:60].min() > 120
    # The gradient under them is filled back, not flattened.
    assert abs(cleaned[50, 190, 2] - picture[30, 190, 2]) < 12


def test_a_crop_takes_in_the_outline_it_stops_short_of() -> None:
    def card(pen: ImageDraw.ImageDraw) -> None:
        pen.rounded_rectangle((200, 150, 500, 400), radius=12, fill=(220, 235, 250),
                              outline=(40, 60, 90), width=4)  # fmt: skip
        pen.line((240, 270, 460, 270), fill=(30, 90, 200), width=6)  # the picture

    pixels = Pixels(_png(card))
    grown = pixels.grow_to_outline(BBox(206, 156, 288, 238))  # just inside the outline
    # PIL draws the outline on pixels 200..500, so its outer edge is at 501.
    assert grown.x <= 200 and grown.y <= 150 and grown.x2 >= 501 and grown.y2 >= 401
    # A crop with no outline around it stays as it is.
    assert pixels.grow_to_outline(BBox(600, 450, 100, 80)).to_list() == [
        600,
        450,
        100,
        80,
    ]
