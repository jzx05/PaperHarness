"""The figure spec and the gate's figure-specific checks: coverage, size, export."""

from __future__ import annotations

from pathlib import Path

from figo.canvas.checks import run_checks
from figo.canvas.render import PdfOutput
from figo.figure.gate import SPEC_CHECKS, FigureContext, export_findings
from figo.figure.spec import FigureSpec
from tests.unit_tests.helpers import GOOD, node, spec_data, svg_doc


def _findings(measure, svg: str, **overrides):
    context = FigureContext(spec=FigureSpec.model_validate(spec_data(**overrides)))
    return run_checks(measure(svg), SPEC_CHECKS, context).findings


def test_coverage_names_each_missing_or_mislabeled_part(measure) -> None:
    assert _findings(measure, GOOD) == []
    svg = svg_doc(
        node("node-a", 10, 10, 160, 210, "Encoder")
        + node("node-x", 390, 10, 160, 210, "Extra"),
        560,
        230,
    )
    findings = _findings(measure, svg)
    messages = " ".join(f.message for f in findings)
    assert "node-b" in messages and "is missing" in messages
    assert "node-a -> node-b" in messages
    # A node the spec does not list is only a warning.
    assert [f.severity for f in findings if "node-x" in f.ids] == ["warning"]
    relabeled = GOOD.replace(">Decoder<", ">Generator<")
    assert any("Generator" in f.message for f in _findings(measure, relabeled))


def test_the_canvas_keeps_the_spec_aspect_ratio(measure) -> None:
    assert _findings(measure, GOOD, aspect_ratio=560 / 230 * 1.02) == []
    findings = _findings(measure, GOOD, aspect_ratio=2.0)
    assert [f.check for f in findings] == ["aspect_ratio"]
    assert 'viewBox="0 0 560 280"' in findings[0].message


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
