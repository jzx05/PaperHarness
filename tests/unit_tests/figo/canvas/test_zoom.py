"""Zoomed views of a region, and the pixel change map: two pictures of one
region compared."""

from __future__ import annotations

from PIL import Image, ImageDraw

from figo.canvas.diff import change_map
from figo.canvas.geometry import BBox
from figo.canvas.zoom import MAX_ZOOM, SIZE, view
from figo.utils.images import encode_png, open_rgb


def picture(size=(120, 80), color="white") -> bytes:
    return encode_png(Image.new("RGB", size, color))


def test_a_wide_region_stacks_its_pictures_with_a_grid() -> None:
    area = BBox(400, 200, 300, 100)
    width, height = open_rgb(
        view([(picture(), "original"), (picture(), "render")], area, 2.0)
    ).size
    # Wide: stacked, and the long side fills the view.
    assert width == SIZE and height == 2 * round(width * 100 / 300) + 12


def test_a_tall_region_puts_its_pictures_side_by_side() -> None:
    area = BBox(0, 0, 100, 300)
    width, height = open_rgb(view([(picture(), "a"), (picture(), "b")], area, 1.0)).size
    assert height == SIZE and width == 2 * round(height * 100 / 300) + 12


def test_one_picture_uses_the_whole_view() -> None:
    width, height = open_rgb(
        view([(picture(), "only")], BBox(0, 0, 160, 120), 1.0)
    ).size
    # One picture is enlarged to the view (capped by MAX_ZOOM), not half of it.
    assert (width, height) == (round(160 * MAX_ZOOM), round(120 * MAX_ZOOM))


def test_a_change_map_tints_what_moved() -> None:
    before = picture((200, 100))
    after = Image.new("RGB", (200, 100), "white")
    ImageDraw.Draw(after).rectangle((50, 25, 90, 65), fill=(200, 0, 0))
    same, share = change_map(before, before)
    assert share == 0.0 and open_rgb(same).getpixel((10, 10))[0] > 200
    changed, share = change_map(before, encode_png(after))
    assert 0.05 < share < 0.25
    assert open_rgb(changed).getpixel((70, 45))[0] > 200  # the moved square, red
    assert open_rgb(changed).getpixel((5, 5))[0] > 200  # untouched, pale
