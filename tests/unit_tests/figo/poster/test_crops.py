"""Figures cropped from a PDF page by their captions."""

from __future__ import annotations

from pathlib import Path

import pytest

pymupdf = pytest.importorskip("pymupdf")

from figo.poster.crops import crop_figures  # noqa: E402

BODY = "This sentence is running text in the body column of the paper here."


def _paper(path: Path) -> Path:
    """One page: a vector figure with labels, a raster figure, a text-only caption."""
    doc = pymupdf.open()
    page = doc.new_page(width=612, height=792)
    page.insert_text((72, 60), BODY, fontsize=10)
    page.insert_text(
        (72, 74), "as Figure 1 shows, a mention is not a caption.", fontsize=10
    )
    # Figure 1: two boxes and an arrow, with a small label under them.
    page.draw_rect(pymupdf.Rect(150, 100, 250, 160), color=(0, 0, 1))
    page.draw_rect(pymupdf.Rect(300, 100, 400, 160), color=(0, 0, 1))
    page.draw_line((250, 130), (300, 130), color=(0, 0, 0))
    page.insert_text((180, 176), "encoder", fontsize=7)
    page.insert_text((72, 200), "Figure 1: Two boxes joined by an arrow.", fontsize=10)
    page.insert_text((72, 212), BODY, fontsize=10)
    # Figure 2: a raster image.
    pixmap = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 40, 20), False)
    pixmap.set_rect(pixmap.irect, (200, 60, 60))
    page.insert_image(pymupdf.Rect(200, 260, 400, 360), pixmap=pixmap)
    page.insert_text((72, 380), "Fig. 2. A red picture.", fontsize=10)
    # Figure 3: a caption with nothing drawn above it.
    page.insert_text((72, 420), BODY, fontsize=10)
    page.insert_text((72, 440), "Figure 3: An algorithm set as text.", fontsize=10)
    out = path / "paper.pdf"
    doc.save(out)
    return out


def test_each_captioned_figure_is_cropped_above_its_caption(tmp_path: Path) -> None:
    crops = {c.label: c for c in crop_figures(_paper(tmp_path), dpi=72)}

    assert sorted(crops) == ["Figure 1", "Figure 2"]
    one, two = crops["Figure 1"], crops["Figure 2"]
    assert one.page == 1 and one.caption == "Figure 1: Two boxes joined by an arrow."
    x0, y0, x1, y1 = one.bbox
    # Both boxes, the label under them, and nothing of the caption or body text.
    assert x0 <= 150 and x1 >= 400 and y0 <= 100 and y1 >= 176
    assert y0 > 74 and y1 < 190
    assert two.bbox[1] <= 260 and two.bbox[3] >= 360 and two.bbox[3] < 370
    assert one.png[:4] == b"\x89PNG"


def test_a_caption_without_graphics_yields_no_crop(tmp_path: Path) -> None:
    assert "Figure 3" not in {c.label for c in crop_figures(_paper(tmp_path), dpi=72)}
