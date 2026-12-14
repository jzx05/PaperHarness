"""The gate's export checks on the printed PDF."""

from __future__ import annotations

from pathlib import Path

from figo.canvas.render import PdfOutput
from figo.vector.gate import export_findings
from tests.unit_tests.helpers import GOOD


def test_a_chromium_print_of_svg_passes_the_export_checks(
    renderer, tmp_path: Path
) -> None:
    source = tmp_path / "figure.svg"
    source.write_text(GOOD, encoding="utf-8")
    assert export_findings(renderer.print_pdf(source)) == []


def test_export_checks_catch_raster_pages_and_missing_fonts(tmp_path: Path) -> None:
    import pymupdf

    assert export_findings(PdfOutput(error="TimeoutError"))[0].check == "export"
    document = pymupdf.open()
    page = document.new_page(width=420, height=172.5)
    pixmap = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 40, 20), 0)
    page.insert_image(page.rect, pixmap=pixmap)
    page.insert_text(
        (10, 20), "Encoder", fontname="helv"
    )  # a base-14 font, not embedded
    data = document.tobytes()
    output = PdfOutput(pdf=data, pages=[(420.0, 172.5)], canvas=(560, 230))
    messages = " ".join(f.message for f in export_findings(output))
    assert "raster image" in messages and "not embedded" in messages
    wrong_size = PdfOutput(pdf=data, pages=[(420.0, 172.5)] * 2, canvas=(560, 230))
    assert any("2 page(s)" in f.message for f in export_findings(wrong_size))
