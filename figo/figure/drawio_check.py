"""Checking a draw.io export against the figure it came from (``docs/drawio.md``).

The export is drawn by draw.io's own viewer (``viewer-static.min.js``, the
script diagrams.net embeds diagrams with; :mod:`figo.figure.drawio_engine`)
in the same Chromium that renders the figure, and the two pictures are
compared region by region (:func:`figo.figure.regions.differences`): what the figure draws and the
export lacks, what the export adds, and where the colors differ. The
findings are warnings for the report; the gate judges the SVG alone.
"""

from __future__ import annotations

import html
import io
import json
import re
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

from figo.canvas.render import Renderer
from figo.figure.drawio_engine import page
from figo.figure.regions import differences

#: What each kind of region means here (the figure is the reference).
MEANINGS = {
    "missing": "the figure draws something here that the draw.io export lacks",
    "added": "the draw.io export draws something here that the figure does not",
    "color": "the draw.io export's colors here differ from the figure's",
}


#: The color of the mark the check puts at the canvas origin.
MARK = "#fe01fe"


def render(renderer: Renderer, drawio: str, size: tuple[float, float]) -> bytes | None:
    """The export as draw.io's viewer draws it, cropped to the canvas;
    ``None`` if the viewer never finished.

    Raises:
        ValueError: If the viewer is not the pinned one.

    The viewer draws a diagram from the top-left corner of all it paints,
    which a title's text may push above or left of the canvas. So this copy
    carries a one-unit mark at the canvas origin, and the screenshot starts
    where the mark lands.
    """
    mark = (
        f'<mxCell id="figo-origin" style="fillColor={MARK};strokeColor=none;" '
        'vertex="1" parent="1"><mxGeometry width="1" height="1" as="geometry"/></mxCell>'
    )
    # After the default layer: written `parent="0"/>` or, re-serialized, `parent="0" />`.
    drawio = re.sub(
        r'(<mxCell id="1" parent="0"\s*/>)',
        lambda m: m.group(1) + mark,
        drawio,
        count=1,
    )
    pictures = drawio.count("shape=image;")
    config = {"xml": drawio, "toolbar": "", "nav": False, "resize": False,
              "lightbox": False, "border": 0}  # fmt: skip
    diagram = f"<div class='mxgraph' data-mxgraph=\"{html.escape(json.dumps(config))}\"></div>"
    # Ready once the diagram is drawn with every picture in it.
    ready = (
        "(() => { const svg = document.querySelector('.mxgraph svg');"
        f" return !!svg && svg.querySelectorAll('image').length >= {pictures}; }})()"
    )
    origin = (
        f"(() => {{ const r = document.querySelector('.mxgraph svg [fill=\"{MARK}\"]')"
        ".getBoundingClientRect(); return [r.x + scrollX, r.y + scrollY]; })()"
    )
    # The page links the viewer by its absolute URL, so it is written apart
    # from the checkout.
    html_page = page(diagram)  # raises if the viewer is not the pinned one
    with tempfile.TemporaryDirectory() as scratch:
        return renderer.screenshot_page(
            html_page, base_dir=Path(scratch), width=round(size[0]),
            height=round(size[1]), ready=ready, origin=origin,
        )  # fmt: skip


def check(
    renderer: Renderer, drawio: str, figure_png: bytes, size: tuple[float, float]
) -> list[str]:
    """Warnings where the export looks unlike the figure; empty if alike.

    Formulas are left out of the comparison: draw.io typesets them with
    MathJax, which its viewer loads from diagrams.net, so the check draws
    them empty and masks them in the figure.

    Args:
        figure_png: The figure's render, at any scale.
        size: The canvas, in units (= the export's px).
    """
    # Without its value a formula draws nothing, and nothing loads MathJax.
    offline = re.sub(r'(<mxCell id="formula-\d+" value=")[^"]*"', r'\1"', drawio)
    try:
        picture = render(renderer, offline, size)
    except ValueError as exc:
        return [f"The draw.io export was not checked: {exc}"]
    if picture is None:
        return [
            "The draw.io export was not checked: its viewer did not finish drawing it."
        ]
    formulas = _formula_boxes(drawio)
    return [
        f"canvas {[round(v) for v in d.canvas.to_list()]}: {MEANINGS[d.kind]}"
        for d in differences(_masked(figure_png, formulas, size), picture, size)
    ]


def _formula_boxes(drawio: str) -> list[tuple[float, float, float, float]]:
    """The canvas boxes of the export's formulas (``x, y, w, h``)."""
    cells = {c.get("id"): c for c in ET.fromstring(drawio).iter("mxCell")}

    def corner(cell_id: str | None) -> tuple[float, float]:
        """A vertex's top-left corner on the canvas: its parents' plus its own."""
        cell = cells.get(cell_id or "")
        geometry = cell.find("mxGeometry") if cell is not None else None
        if geometry is None or cell.get("vertex") != "1":
            return 0.0, 0.0
        x, y = corner(cell.get("parent"))
        return x + float(geometry.get("x", 0)), y + float(geometry.get("y", 0))

    boxes = []
    for cell_id, cell in cells.items():
        geometry = cell.find("mxGeometry")
        if cell_id and cell_id.startswith("formula-") and geometry is not None:
            x, y = corner(cell_id)
            boxes.append(
                (
                    x,
                    y,
                    float(geometry.get("width", 0)),
                    float(geometry.get("height", 0)),
                )
            )
    return boxes


def _masked(
    png: bytes,
    boxes: list[tuple[float, float, float, float]],
    size: tuple[float, float],
) -> bytes:
    """``png`` with ``boxes`` (canvas units, padded a little) painted white."""
    if not boxes:
        return png
    from PIL import Image, ImageDraw

    picture = Image.open(io.BytesIO(png)).convert("RGB")
    sx, sy = picture.width / size[0], picture.height / size[1]
    pen = ImageDraw.Draw(picture)
    for x, y, w, h in boxes:
        pen.rectangle([(x - 3) * sx, (y - 3) * sy, (x + w + 3) * sx, (y + h + 3) * sy],
                      fill="white")  # fmt: skip
    buffer = io.BytesIO()
    picture.save(buffer, format="PNG")
    return buffer.getvalue()
