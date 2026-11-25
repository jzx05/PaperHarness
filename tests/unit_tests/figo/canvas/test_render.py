"""The browser renderer: which browser runs, rasterizing, and printing to PDF."""

from __future__ import annotations

from pathlib import Path

from figo.canvas.render import BROWSER_CHANNELS, Renderer
from figo.canvas.svg import annotate_indices
from tests.unit_tests.helpers import node, svg_doc


def test_the_browser_in_use_is_reported(renderer) -> None:
    info = renderer.browser_info
    assert info is not None
    assert info["name"] in (*BROWSER_CHANNELS, "custom")
    assert info["version"]


def test_render_returns_a_png_and_measurements(renderer, tmp_path: Path) -> None:
    source = svg_doc(node("node-a", 40, 150, 120, 80, "Encoder"))
    output = renderer.render_svg(annotate_indices(source), base_dir=tmp_path, scale=2)
    assert output.error is None
    assert output.png and output.png.startswith(b"\x89PNG")
    assert any(item.box is not None for item in output.measured.values())
    # Rendering leaves no temporary files beside the source.
    assert list(tmp_path.iterdir()) == []


def test_print_pdf_matches_the_canvas(renderer, tmp_path: Path) -> None:
    figure = tmp_path / "figure.svg"
    figure.write_text(
        svg_doc(node("node-a", 40, 40, 160, 80, "Encoder"), width=1200, height=500),
        encoding="utf-8",
    )
    output = renderer.print_pdf(figure)
    assert output.error is None and output.pdf.startswith(b"%PDF")
    assert output.fits_canvas(), output.pages


def test_a_configured_browser_never_falls_back(monkeypatch) -> None:
    monkeypatch.setenv("FIGO_BROWSER", "chrome")
    assert [label for label, _ in Renderer()._candidates()] == ["chrome"]
    monkeypatch.setenv("FIGO_BROWSER", r"C:\browsers\edge.exe")
    assert Renderer()._candidates() == [
        ("custom", {"executable_path": r"C:\browsers\edge.exe"})
    ]
    monkeypatch.delenv("FIGO_BROWSER")
    assert [label for label, _ in Renderer()._candidates()] == list(BROWSER_CHANNELS)


def test_a_page_never_reaches_the_network(renderer, tmp_path: Path) -> None:
    import time

    # An address nothing answers: without the block, the font would hold the
    # page's load until the 30 s timeout.
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 50" width="100" '
        'height="50"><style>@font-face{font-family:V;src:url(http://10.255.255.1/v.woff2)}'
        '</style><text y="30" font-family="V">Line</text>'
        '<image href="https://10.255.255.1/x.png" width="9" height="9"/></svg>'
    )
    start = time.monotonic()
    output = renderer.render_svg(svg, base_dir=tmp_path)
    assert output.error is None and output.png and time.monotonic() - start < 5
