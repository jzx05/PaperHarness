"""Checking a draw.io export against the figure it came from (``docs/drawio.md``).

The export is drawn by draw.io's own viewer (``viewer-static.min.js``, the
script diagrams.net embeds diagrams with) in the same Chromium that renders
the figure, and the two pictures are compared region by region
(:func:`figo.figure.regions.differences`): what the figure draws and the
export lacks, what the export adds, and where the colors differ. The
findings are warnings for the report; the gate judges the SVG alone.

The viewer is pinned by version and SHA-256 and kept in ``<home>/cache``.
diagrams.net serves only its current viewer, so a newer one fails the hash:
then the pin below is moved to it, after checking an export by eye.
"""

from __future__ import annotations

import hashlib
import html
import json
import re
from dataclasses import dataclass
from pathlib import Path

import httpx

from figo.canvas.render import Renderer
from figo.figure.regions import differences
from figo.utils.config import cache_dir
from figo.utils.io import write_bytes_atomic


@dataclass(frozen=True)
class Viewer:
    version: str
    url: str
    sha256: str


VIEWER = Viewer(
    version="32.7.5",
    url="https://viewer.diagrams.net/js/viewer-static.min.js",
    sha256="e6223a15cdd7df2012b618102456360747844c6c7e8f2c7be692bb4b4eea541f",
)
#: What each kind of region means here (the figure is the reference).
MEANINGS = {
    "missing": "the figure draws something here that the draw.io export lacks",
    "added": "the draw.io export draws something here that the figure does not",
    "color": "the draw.io export's colors here differ from the figure's",
}


def viewer_script(transport: httpx.BaseTransport | None = None) -> Path:
    """The pinned viewer, downloaded once.

    Raises:
        httpx.HTTPError: If it cannot be downloaded.
        ValueError: If what diagrams.net serves is not the pinned version.
    """
    path = cache_dir() / "drawio" / f"viewer-{VIEWER.version}.min.js"
    if path.is_file() and _digest(path.read_bytes()) == VIEWER.sha256:
        return path
    with httpx.Client(
        transport=transport, timeout=120, follow_redirects=True
    ) as client:
        response = client.get(VIEWER.url)
        response.raise_for_status()
    if _digest(response.content) != VIEWER.sha256:
        served = re.search(rb'EditorUi\.VERSION="([^"]+)"', response.content)
        raise ValueError(
            f"diagrams.net serves draw.io viewer "
            f"{served.group(1).decode() if served else '(unknown)'}, not the pinned "
            f"{VIEWER.version}: update VIEWER in figo/figure/drawio_check.py"
        )
    write_bytes_atomic(path, response.content)
    return path


#: The color of the mark the check puts at the canvas origin.
MARK = "#fe01fe"


def render(
    renderer: Renderer, drawio: str, size: tuple[float, float], script: Path
) -> bytes | None:
    """The export as draw.io's viewer draws it, cropped to the canvas;
    ``None`` if the viewer never finished.

    The viewer draws a diagram from the top-left corner of all it paints,
    which a title's text may push above or left of the canvas. So this copy
    carries a one-unit mark at the canvas origin, and the screenshot starts
    where the mark lands.
    """
    mark = (
        f'<mxCell id="figo-origin" style="fillColor={MARK};strokeColor=none;" '
        'vertex="1" parent="1"><mxGeometry width="1" height="1" as="geometry"/></mxCell>'
    )
    drawio = drawio.replace('parent="0"/>', 'parent="0"/>' + mark, 1)
    pictures = drawio.count("shape=image;")
    config = {"xml": drawio, "toolbar": "", "nav": False, "resize": False,
              "lightbox": False, "border": 0}  # fmt: skip
    page = (
        "<!doctype html><html><body style='margin:0;background:#fff'>"
        f"<div class='mxgraph' data-mxgraph=\"{html.escape(json.dumps(config))}\"></div>"
        f"<script src='{script.as_uri()}'></script></body></html>"
    )
    # Ready once the diagram is drawn with every picture in it.
    ready = (
        "(() => { const svg = document.querySelector('.mxgraph svg');"
        f" return !!svg && svg.querySelectorAll('image').length >= {pictures}; }})()"
    )
    origin = (
        f"(() => {{ const r = document.querySelector('.mxgraph svg [fill=\"{MARK}\"]')"
        ".getBoundingClientRect(); return [r.x + scrollX, r.y + scrollY]; })()"
    )
    return renderer.screenshot_page(
        page, base_dir=script.parent, width=round(size[0]), height=round(size[1]),
        ready=ready, origin=origin,
    )  # fmt: skip


def check(
    renderer: Renderer, drawio: str, figure_png: bytes, size: tuple[float, float]
) -> list[str]:
    """Warnings where the export looks unlike the figure; empty if alike.

    Args:
        figure_png: The figure's render, at any scale.
        size: The canvas, in units (= the export's px).
    """
    try:
        script = viewer_script()
    except (httpx.HTTPError, ValueError) as exc:
        return [f"The draw.io export was not checked: {exc}"]
    picture = render(renderer, drawio, size, script)
    if picture is None:
        return [
            "The draw.io export was not checked: its viewer did not finish drawing it."
        ]
    return [
        f"canvas {[round(v) for v in d.canvas.to_list()]}: {MEANINGS[d.kind]}"
        for d in differences(figure_png, picture, size)
    ]


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
