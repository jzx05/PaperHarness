"""Browser-backed checks: exact geometry for SVG figures and HTML posters.

Requires the ``render`` extra and a Chromium/Chrome (``playwright install
chromium`` or ``PAPERHARNESS_BROWSER=/path/to/chrome``). Skipped otherwise.
Run with ``pytest tests/e2e_tests``.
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
