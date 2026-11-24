"""draw.io's own engine, in the renderer's Chromium (``docs/drawio.md``).

draw.io's viewer (``vendor/drawio/``, pinned by version and SHA-256) carries
draw.io's graph engine. Running it lets figo ask draw.io itself where things
go instead of re-deriving its rules: :func:`attach_labels` hangs each edge's
label on the edge with draw.io's own geometry (``drawio_engine.js``), and
:mod:`figo.figure.drawio_check` draws whole exports with it.

diagrams.net serves only its current viewer, at an address without a
version, so the checkout keeps a copy: every clone works offline, at the same
version. ``vendor/drawio/README.md`` says how to move to a newer one.
"""

from __future__ import annotations

import tempfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

from figo.canvas.render import Renderer
from figo.figure.drawio_style import fmt
from figo.session.history import sha256
from figo.utils.config import CHECKOUT

#: The style key :mod:`figo.figure.drawio` marks an edge's label with.
EDGE_KEY = "figoEdge"
SCRIPT = Path(__file__).with_name("drawio_engine.js")


@dataclass(frozen=True)
class Viewer:
    version: str
    path: Path
    sha256: str


VIEWER = Viewer(
    version="32.7.5",
    path=CHECKOUT / "vendor" / "drawio" / "viewer-static.min.js",
    sha256="e6223a15cdd7df2012b618102456360747844c6c7e8f2c7be692bb4b4eea541f",
)


def viewer_script(viewer: Viewer = VIEWER) -> Path:
    """The pinned viewer in the checkout.

    Raises:
        ValueError: If it is missing or not the pinned version.
    """
    if not viewer.path.is_file():
        raise ValueError(f"draw.io's viewer is missing: {viewer.path}")
    if sha256(viewer.path.read_bytes()) != viewer.sha256:
        raise ValueError(
            f"{viewer.path} is not draw.io viewer {viewer.version}: its SHA-256 differs "
            "from the pin in figo/figure/drawio_engine.py (vendor/drawio/README.md)"
        )
    return viewer.path


def page(body: str = "") -> str:
    """An HTML page with draw.io's engine and figo's functions on it, then ``body``.

    Raises:
        ValueError: If the viewer is not the pinned one.
    """
    scripts = "".join(
        f"<script src='{path.as_uri()}'></script>" for path in (viewer_script(), SCRIPT)
    )
    return (
        "<!doctype html><html><body style='margin:0;background:#fff'>"
        f"{body}{scripts}</body></html>"
    )


def attach_labels(renderer: Renderer, drawio: str) -> str:
    """``drawio`` with each label marked ``figoEdge`` hung on its edge where it
    sits, by draw.io's own geometry, so it travels with the edge; unchanged
    if the engine cannot run (the labels then stay where they are, free)."""
    if f"{EDGE_KEY}=" not in drawio:
        return drawio
    try:
        html = page()
    except ValueError:
        return drawio
    with tempfile.TemporaryDirectory() as scratch:
        placed = renderer.evaluate_page(
            html, "xml => figoAttachLabels(xml)", drawio, base_dir=Path(scratch),
            ready="typeof figoAttachLabels === 'function'",
        )  # fmt: skip
    if not placed:
        return drawio
    root = ET.fromstring(drawio)
    for cell in root.iter("mxCell"):
        where = placed.get(cell.get("id") or "")
        if where is None:
            continue
        geometry = cell.find("mxGeometry")
        width, height = geometry.get("width"), geometry.get("height")
        cell.set("parent", where["edge"])
        cell.set("connectable", "0")
        cell.set("style", _without(cell.get("style") or "", EDGE_KEY))
        cell.remove(geometry)
        geometry = ET.SubElement(cell, "mxGeometry", {
            "x": fmt(where["x"]), "relative": "1", "width": width or "1",
            "height": height or "1", "as": "geometry",
        })  # fmt: skip
        ET.SubElement(geometry, "mxPoint", {
            "x": fmt(where["dx"]), "y": fmt(where["dy"]), "as": "offset",
        })  # fmt: skip
    return ET.tostring(root, encoding="unicode") + "\n"


def _without(style: str, key: str) -> str:
    return "".join(
        f"{item};"
        for item in style.split(";")
        if item and not item.startswith(f"{key}=")
    )
