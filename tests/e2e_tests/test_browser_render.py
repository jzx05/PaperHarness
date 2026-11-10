"""Browser-backed checks: exact geometry for SVG figures and HTML posters.

Requires the ``render`` extra and a Chromium-based browser: the system Edge or
Chrome, or Playwright's pinned build (``playwright install chromium``). Set
``PAPERHARNESS_BROWSER`` (``msedge``, ``chrome``, ``chromium``, or a path) to
pick one. Skipped when none starts. Run with ``pytest tests/e2e_tests``.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from paperharness.canvas.checks import FIGURE_CHECKS, CheckContext, run_checks
from paperharness.canvas.html import scene_from_probe
from paperharness.canvas.svg import annotate_indices, parse_svg
from tests.unit_tests.helpers import edge, node, svg_doc


@pytest.fixture(scope="module")
def renderer():
    pytest.importorskip("playwright")
    from paperharness.canvas.render import PlaywrightRenderer

    instance = PlaywrightRenderer()
    try:
        instance.start()
    except Exception as exc:
        instance.close()
        pytest.skip(f"no browser for Playwright: {exc}")
    yield instance
    instance.close()


def test_the_browser_in_use_is_reported(renderer) -> None:
    from paperharness.canvas.render import BROWSER_CHANNELS

    info = renderer.browser_info
    assert info is not None
    assert info["name"] in (*BROWSER_CHANNELS, "custom")
    assert info["version"]


def test_svg_geometry_is_measured(renderer, tmp_path: Path) -> None:
    source = svg_doc(
        node("node-a", 40, 150, 120, 80, "A label much too long for this box")
        + node("node-b", 400, 150, 160, 80, "Decoder")
        + edge("edge-a-b", "node-a", "node-b", "M 160 190 L 400 190")
    )
    output = renderer.render_svg(annotate_indices(source), base_dir=tmp_path)
    assert output.error is None
    assert output.png and output.png.startswith(b"\x89PNG")
    scene = parse_svg(source, exact_boxes=output.boxes)
    assert scene.geometry == "exact"
    assert scene.objects["node-b"].frame.to_list(0) == [400, 150, 160, 80]
    report = run_checks(scene, FIGURE_CHECKS, CheckContext())
    severities = {f.check: f.severity for f in report.findings}
    assert severities["text_overflow"] == "error"


def test_html_probe_measures_panels_and_overflow(renderer, tmp_path: Path) -> None:
    page = tmp_path / "poster.html"
    page.write_text(
        '<html><body style="margin:0"><main data-ph-canvas style="width:400px;height:300px">'
        '<section id="panel-a" data-ph-role="panel" style="height:60px;overflow:hidden;font-size:20px">'
        + "word "
        * 200
        + '</section><section id="panel-b" data-ph-role="panel" style="font-size:14px">ok</section>'
        "</main></body></html>",
        encoding="utf-8",
    )
    output = renderer.render_html(page, width=400, height=300, overlay=True)
    assert output.error is None and output.overlay_png
    scene = scene_from_probe(output.probe)
    assert scene.objects["panel-a"].overflow is True
    assert scene.objects["panel-b"].overflow is False
    assert scene.objects["panel-b"].min_font_size == 14


FILL_PAGE = """<!doctype html><html><body style="margin:0">
<main data-ph-canvas style="width:600px;height:400px;box-sizing:border-box;padding:20px;
  display:grid;grid-template-columns:1fr 1fr 1fr;gap:20px;font:16px/1.3 sans-serif">
  <div id="col-a" class="col" style="display:flex;flex-direction:column;gap:10px;min-height:0">
    <section id="panel-fit" data-ph-role="panel" style="padding:10px"><p style="margin:0">Fits its content.</p></section>
    <section id="panel-grow" data-ph-role="panel" style="flex:1;padding:10px"><p style="margin:0">Little.</p></section>
  </div>
  <div id="col-b" class="col" style="display:flex;flex-direction:column;gap:10px;min-height:0">
    <section id="panel-clipped" data-ph-role="panel" style="height:100px;overflow:hidden;padding:10px">
      <p style="margin:0">__WORDS__</p>
      <img id="figure-tiny" src="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='10' height='10'/%3E" width="20" height="20">
    </section>
  </div>
  <div id="col-c" class="col"></div>
</main></body></html>""".replace("__WORDS__", "word " * 300)


def test_fill_probe_classifies_panels_and_columns(renderer, tmp_path: Path) -> None:
    from paperharness.canvas.fill import fill_report

    page = tmp_path / "poster.html"
    page.write_text(FILL_PAGE, encoding="utf-8")
    output = renderer.render_html(page, width=600, height=400)
    assert output.error is None and output.fill is not None
    report = fill_report(output.fill)
    panels = {item.id: item.band for item in report.panels}
    columns = {item.id: item.band for item in report.columns}
    assert panels == {
        "panel-fit": "FULL",
        "panel-grow": "EMPTY",
        "panel-clipped": "OVERFLOW",
    }
    # The growing panel fills its column; the other column has a short panel.
    assert columns == {"col-a": "FULL", "col-b": "EMPTY", "col-c": "EMPTY"}
    assert [item.id for item in report.columns] == ["col-a", "col-b", "col-c"]
    assert [figure.id for figure in report.figures if not figure.ok] == ["figure-tiny"]
    # Measuring restored the page: a second render gives the same boxes.
    again = renderer.render_html(page, width=600, height=400)
    assert again.probe == output.probe


def test_print_pdf_matches_the_canvas(renderer, tmp_path: Path) -> None:
    page = tmp_path / "poster.html"
    page.write_text(
        '<!doctype html><html><body style="margin:0"><main data-ph-canvas style="'
        'width:1684px;height:2380px;box-sizing:border-box;padding:40px;overflow:hidden">'
        "<h1>Title</h1></main></body></html>",
        encoding="utf-8",
    )
    html_pdf = renderer.print_pdf(page, width=1684, height=2380)
    assert html_pdf.error is None and html_pdf.pdf.startswith(b"%PDF")
    assert html_pdf.fits_canvas(), html_pdf.pages
    figure = tmp_path / "figure.svg"
    figure.write_text(
        svg_doc(node("node-a", 40, 40, 160, 80, "Encoder")), encoding="utf-8"
    )
    svg_pdf = renderer.print_pdf(figure)
    assert svg_pdf.error is None and svg_pdf.fits_canvas(), svg_pdf.pages
