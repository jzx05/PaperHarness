"""Poster fill feedback and PDF printing through the toolkit, with a stub renderer."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from paperharness.canvas.render import (
    NullRenderer,
    PdfOutput,
    Renderer,
    RenderOutput,
    pdf_page_sizes,
)

PANEL_B = '<section id="panel-b" data-ph-role="panel"><h2>Results</h2><p>Few words.</p></section>'
POSTER = (
    '<!doctype html><html><body><main data-ph-canvas data-ph-width="1684" data-ph-height="2380">'
    '<div id="column-1">'
    '<section id="panel-a" data-ph-role="panel"><h2>Method</h2><p>Text.</p></section>'
    f"{PANEL_B}</div></main></body></html>"
)

FILL = {
    "columns": [
        {"id": "column-1", "inner_height": 800, "used": 780, "panels": ["panel-a", "panel-b"]}
    ],
    "panels": [
        {"id": "panel-a", "column": "column-1", "height": 400, "content": 390},
        {"id": "panel-b", "column": "column-1", "height": 300, "content": 150},
    ],
    "figures": [],
}  # fmt: skip


class StubRenderer(Renderer):
    """Pretends to be a browser: fixed boxes and fill, a one-page PDF."""

    name = "stub"
    exact_geometry = True

    def render_svg(self, svg_text: str, **kwargs: Any) -> RenderOutput:
        return RenderOutput(backend=self.name)

    def render_html(self, html_path: Path, **kwargs: Any) -> RenderOutput:
        objects = [
            {"id": panel, "role": "panel", "tag": "section", "bbox": [0, top, 400, 300],
             "parent": None, "label": panel, "text": "text", "min_font_size": 26,
             "overflow": False, "source": None}
            for panel, top in (("panel-a", 0), ("panel-b", 400))
        ]  # fmt: skip
        probe = {
            "canvas": [1684, 2380],
            "objects": objects,
            "unnamed": [],
            "assets": [],
        }
        return RenderOutput(backend=self.name, png=b"\x89PNG", probe=probe, fill=FILL)

    def print_pdf(self, path: Path, *, width=None, height=None) -> PdfOutput:
        assert path.exists() and path.suffix == ".html"
        data = f"%PDF-1.4 /MediaBox [0 0 {width * 0.75} {height * 0.75}]".encode()
        return PdfOutput(
            backend=self.name,
            pdf=data,
            pages=pdf_page_sizes(data),
            canvas=(width, height),
        )


def test_fill_profile_returns_off_band_panels_with_exact_source(poster_toolkit) -> None:
    toolkit = poster_toolkit(POSTER, profile="fill", renderer=StubRenderer())
    assert "measure_fill" in toolkit.tool_names()
    observation = toolkit.execute_tool("render", {})
    assert observation.data["fill"]["panels"] == {"FULL": 1, "EMPTY": 1}
    result = toolkit.execute_tool("measure_fill", {}).data
    assert [(entry["kind"], entry["id"]) for entry in result["off_band"]] == [
        ("panel", "panel-b")
    ]
    assert result["off_band"][0]["need_px"] == 135
    assert result["sources"] == {"panel-b": PANEL_B}
    assert "stale" not in result
    toolkit.workspace.write_source(POSTER.replace("Few words.", "More words."))
    assert "stale" in toolkit.execute_tool("measure_fill", {}).data


def test_fill_is_held_back_when_the_profile_hides_it(poster_toolkit) -> None:
    toolkit = poster_toolkit(POSTER, profile="inspect", renderer=StubRenderer())
    assert "measure_fill" not in toolkit.tool_names()
    observation = toolkit.execute_tool("render", {})
    assert "fill" not in observation.data
    latest = toolkit.history.latest()
    assert "report.json" in latest.files and "fill.json" not in latest.files
    toolkit.close()
    assert "fill.json" in toolkit.history.get(latest.index).files


def test_measure_fill_needs_a_browser(poster_toolkit) -> None:
    toolkit = poster_toolkit(POSTER, profile="fill", renderer=NullRenderer())
    toolkit.execute_tool("render", {})
    error = toolkit.execute_tool("measure_fill", {}).data["error"]
    assert error["code"] == "no_fill"


def test_print_pdf_stores_the_pdf_with_the_revision(poster_toolkit) -> None:
    toolkit = poster_toolkit(POSTER, renderer=StubRenderer())
    revision, output = toolkit.print_pdf()
    assert output.fits_canvas() and output.canvas == (1684, 2380)
    assert "print.pdf" in revision.files
    assert revision.summary["print"] == {"pages": 1, "fits_canvas": True}
    assert not list(toolkit.workspace.root.glob(".ph-print-*"))
    _, failed = poster_toolkit(POSTER).print_pdf()
    assert failed.pdf is None and "cannot print" in failed.error
