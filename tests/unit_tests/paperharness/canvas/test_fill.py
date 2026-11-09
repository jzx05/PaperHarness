"""Fill classification, source spans, and PDF page parsing (no browser)."""

from __future__ import annotations

from paperharness.canvas.fill import (
    FillReport,
    classify,
    element_sources,
    element_spans,
    fill_report,
    need_px,
)
from paperharness.canvas.render import PdfOutput, pdf_page_sizes


def test_bands_and_signed_need_px() -> None:
    assert classify(95, 100) == "FULL"
    assert classify(100.5, 100) == "FULL"
    assert classify(80, 100) == "SPARSE"
    assert classify(50, 100) == "EMPTY"
    assert classify(105, 100) == "SPILLAGE"
    assert classify(130, 100) == "OVERFLOW"
    assert need_px(95, 100) is None
    assert need_px(50, 100) == (45, (40, 50))
    assert need_px(130, 100) == (-35, (-40, -30))


PROBE = {
    "columns": [
        {"id": "column-1", "inner_height": 1000, "used": 600, "panels": ["panel-a", "panel-b"]},
        {"id": "column-2", "inner_height": 1000, "used": 990, "panels": ["panel-c"]},
        {"id": "column-3", "inner_height": 1000, "used": 0, "panels": []},
    ],
    "panels": [
        {"id": "panel-a", "column": "column-1", "height": 300, "content": 300},
        {"id": "panel-b", "column": "column-1", "height": 250, "content": 250},
        {"id": "panel-c", "column": "column-2", "height": 400, "content": 520},
    ],
    "figures": [
        {"id": "figure-x", "panel": "panel-a", "width": 200, "height": 100,
         "inner_width": 400, "inner_height": 300},
    ],
}  # fmt: skip


def test_report_lists_only_off_band_items_with_edit_targets() -> None:
    report = fill_report(PROBE)
    off = {(entry["kind"], entry["id"]): entry for entry in report.off_band()}
    # Content-sized panels read full; the empty column bottom shows on the column,
    # and the panel to grow is the column's last one.
    assert set(off) == {
        ("column", "column-1"),
        ("column", "column-3"),
        ("panel", "panel-c"),
        ("figure", "figure-x"),
    }
    column = off[("column", "column-1")]
    assert column["band"] == "EMPTY" and column["edit"] == "panel-b"
    assert column["need_px"] == 350 and column["need_px_range"] == [300, 400]
    assert off[("column", "column-3")]["edit"] == "column-3"
    panel = off[("panel", "panel-c")]
    assert panel["band"] == "OVERFLOW" and panel["need_px"] < 0
    assert off[("figure", "figure-x")]["band"] == "SMALL"
    assert report.counts() == {
        "panels": {"FULL": 2, "OVERFLOW": 1},
        "columns": {"EMPTY": 2, "FULL": 1},
        "small_figures": 1,
    }
    restored = FillReport.from_dict(report.to_dict())
    assert restored.off_band() == report.off_band()


def test_element_spans_return_exact_source() -> None:
    html = (
        '<main data-ph-canvas><div id="column-1">\n'
        '  <section id="panel-a" data-ph-role="panel"><h2>A</h2>'
        '<section id="inner"><p>x > y</p></section><img id="pic" src="a.png"></section>\n'
        '  <section id="panel-b" data-ph-role="panel"><p>unclosed</section>\n'
        "</div></main>"
    )
    spans = element_spans(html)
    assert html[slice(*spans["panel-a"])].startswith('<section id="panel-a"')
    assert html[slice(*spans["panel-a"])].endswith("</section>")
    assert html[slice(*spans["inner"])] == '<section id="inner"><p>x > y</p></section>'
    assert html[slice(*spans["pic"])] == '<img id="pic" src="a.png">'
    sources = element_sources(html, ["panel-b", "missing", "panel-b"])
    assert sources == {
        "panel-b": '<section id="panel-b" data-ph-role="panel"><p>unclosed</section>'
    }
    assert element_sources(html, ["panel-a"], limit=10)["panel-a"].endswith(
        "[truncated] -->"
    )


def test_pdf_page_sizes_and_canvas_fit() -> None:
    pdf = b"%PDF-1.4\n1 0 obj << /Type /Page /MediaBox [0 0 1263.12 1784.88] >> endobj"
    assert pdf_page_sizes(pdf) == [(1263.12, 1784.88)]
    output = PdfOutput(
        backend="x", pdf=pdf, pages=pdf_page_sizes(pdf), canvas=(1684, 2380)
    )
    assert output.fits_canvas()
    output.pages.append((1263.12, 1784.88))
    assert not output.fits_canvas()
