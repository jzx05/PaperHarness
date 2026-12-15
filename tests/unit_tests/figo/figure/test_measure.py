"""Colors measured from a reference figure's pixels."""

from __future__ import annotations

import io

from figo.figure.measure import reference_colors


def _figure() -> bytes:
    """White paper; a large lavender panel and a smaller yellow card, both
    outlined in near-black, with dark text strokes and a thin grey fringe
    where antialiasing would blend outline into paper."""
    from PIL import Image, ImageDraw

    image = Image.new("RGB", (800, 400), (255, 255, 255))
    draw = ImageDraw.Draw(image)
    draw.rectangle(
        (20, 20, 420, 380), fill=(0xE8, 0xE4, 0xF3), outline=(0x22, 0x22, 0x22), width=4
    )
    draw.rectangle(
        (480, 60, 700, 260),
        fill=(0xFF, 0xF3, 0xC4),
        outline=(0x22, 0x22, 0x22),
        width=4,
    )
    draw.rectangle((476, 56, 704, 264), outline=(0xB0, 0xB0, 0xB0), width=1)  # fringe
    for y in range(300, 360, 12):
        draw.line((480, y, 700, y), fill=(0x22, 0x22, 0x22), width=3)  # "text"
    out = io.BytesIO()
    image.save(out, format="PNG")
    return out.getvalue()


def _close(hex_a: str, hex_b: str, tolerance: int = 12) -> bool:
    a = [int(hex_a[i : i + 2], 16) for i in (1, 3, 5)]
    b = [int(hex_b[i : i + 2], 16) for i in (1, 3, 5)]
    return all(abs(x - y) <= tolerance for x, y in zip(a, b, strict=True))


def test_a_reference_s_colors_are_its_fills_and_its_ink() -> None:
    colors = reference_colors(_figure())
    # Fills by area, largest first; the white paper is no fill.
    assert _close(colors.fills[0], "#E8E4F3") and _close(colors.fills[1], "#FFF3C4")
    assert not any(_close(fill, "#FFFFFF") for fill in colors.fills)
    # Outlines and text are one dark ink, not a fill.
    assert colors.ink is not None and _close(colors.ink, "#222222")
    assert not any(_close(fill, "#222222") for fill in colors.fills)
    # A one-pixel antialiasing fringe is too little area to be a color.
    assert not any(_close(fill, "#B0B0B0") for fill in colors.fills)


def test_a_blank_picture_has_no_colors() -> None:
    from PIL import Image

    out = io.BytesIO()
    Image.new("RGB", (50, 50), (255, 255, 255)).save(out, format="PNG")
    colors = reference_colors(out.getvalue())
    assert colors.fills == [] and colors.ink is None
