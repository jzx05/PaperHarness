"""The draw.io export: objects keep their meaning, everything drawn is kept,
and draw.io's own viewer draws it like the figure."""

from __future__ import annotations

import base64
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import httpx
import pytest

from figo.canvas.svg import annotate_indices
from figo.figure import drawio_check
from figo.figure.drawio import to_drawio
from tests.unit_tests.helpers import DEMO_DIR, REPO_ROOT

PNG = (DEMO_DIR / "blueprint.png").read_bytes()
#: The real download, before the offline fixture stands in for it.
VIEWER_SCRIPT = drawio_check.viewer_script
CACHED_VIEWER = REPO_ROOT / "cache" / "drawio"
FIGURE = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 200" width="400" height="200">
  <defs><marker id="arrow" viewBox="0 0 10 10" refX="10" refY="5" markerUnits="userSpaceOnUse" markerWidth="16" markerHeight="16" orient="auto-start-reverse"><path fill="#010001" d="M 0 0 L 10 5 L 0 10 z"/></marker></defs>
  <rect x="0" y="0" width="400" height="200" fill="#fafafa"/>
  <g id="group-stage" ph-role="group">
    <rect x="10" y="10" width="250" height="180" rx="8" fill="#fdf1cf" stroke="#999999" stroke-dasharray="6 4"/>
    <g id="node-encoder" ph-role="node">
      <rect x="30" y="60" width="80" height="60" fill="#dde9f6" stroke="#333333" stroke-width="2"/>
      <circle cx="100" cy="70" r="4" fill="#ff0000"/>
    </g>
    <g id="node-decoder" ph-role="node">
      <path d="M 150 60 L 230 70 L 230 110 L 150 120 Z" fill="#a9c1e6" stroke="#6386c1"/>
      <image id="illus-crop" href="assets/crop.png" x="170" y="75" width="30" height="30"/>
    </g>
  </g>
  <g id="edge-encoder-decoder" ph-role="edge" ph-from="node-encoder" ph-to="node-decoder">
    <path d="M 110 90 L 150 90" fill="none" stroke="#010001" stroke-width="3" marker-end="url(#arrow)"/>
  </g>
  <g id="layer-text">
    <text x="70" y="90" font-size="14" font-weight="bold" text-anchor="middle" ph-owner="node-encoder">Encoder</text>
    <text x="190" y="65" font-size="20" font-style="italic" ph-owner="node-decoder">h<tspan font-size="13" dy="4">i</tspan></text>
    <text x="130" y="80" font-size="10" ph-owner="edge-encoder-decoder">latent</text>
    <svg x="40" y="125" width="20" height="12" viewBox="0 0 10 6" ph-formula="x_t" ph-owner="node-encoder"><path d="M0 0 L10 6"/></svg>
  </g>
  <rect x="300" y="40" width="60" height="60" fill="#c5e0b2"/>
</svg>"""


@pytest.fixture
def drawio(renderer, tmp_path: Path) -> ET.Element:
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "crop.png").write_bytes(PNG)
    output = renderer.render_svg(annotate_indices(FIGURE), base_dir=tmp_path)
    return ET.fromstring(to_drawio(FIGURE, output.measured, tmp_path))


def _cells(root: ET.Element) -> dict[str, ET.Element]:
    return {c.get("id"): c for c in root.iter("mxCell")}


def _style(cell: ET.Element) -> dict[str, str]:
    return dict(
        item.split("=", 1) if "=" in item else (item, "")
        for item in (cell.get("style") or "").split(";")
        if item
    )


def test_objects_keep_their_meaning(drawio: ET.Element) -> None:
    cells = _cells(drawio)
    # Members live inside their group, so dragging the group drags them.
    assert cells["group-stage"].get("parent") == "1"
    assert cells["node-encoder"].get("parent") == "group-stage"
    group = _style(cells["group-stage"])
    assert group["fillColor"] == "#fdf1cf" and group["dashed"] == "1"
    assert group["arcSize"] == "16"  # a corner radius of 8
    encoder = _style(cells["node-encoder"])
    assert encoder["fillColor"] == "#dde9f6" and encoder["strokeWidth"] == "2"
    # A straight-sided shape stays an editable shape, not a picture.
    assert _style(cells["node-decoder"])["shape"].startswith("stencil(")
    # The edge is a connector glued to the nodes it joins.
    edge = cells["edge-encoder-decoder"]
    assert edge.get("edge") == "1"
    assert (edge.get("source"), edge.get("target")) == ("node-encoder", "node-decoder")
    assert _style(edge)["endArrow"] == "block" and _style(edge)["strokeWidth"] == "3"
    # The node's frame is not drawn twice.
    assert "art-node-encoder" in cells  # only its red dot is left over
    art = _style(cells["art-node-encoder"])["image"]
    picture = base64.b64decode(art.split(",", 1)[1]).decode()
    assert "<circle" in picture and "<rect" not in picture


def test_texts_are_editable_and_pictures_embedded(drawio: ET.Element) -> None:
    cells = _cells(drawio)
    texts = {
        c.get("value"): c for c in cells.values() if c.get("id").startswith("text-")
    }
    assert set(texts) == {"Encoder", "hᵢ", "latent"}  # a subscript in Unicode
    encoder = texts["Encoder"]
    assert encoder.get("parent") == "node-encoder"
    assert _style(encoder)["fontStyle"] == "1" and _style(encoder)["align"] == "center"
    assert _style(encoder)["fontFamily"] == "Times New Roman"
    assert (
        _style(texts["hᵢ"])["fontSize"] == "20"
    )  # the text's size, not the subscript's
    # Never a label of several lines or HTML: draw.io's viewer drops pictures after one.
    assert all(
        _style(t)["html"] == "0" and "\n" not in t.get("value") for t in texts.values()
    )
    # An edge's label stays where the figure draws it.
    assert texts["latent"].get("parent") == "1"
    crop = _style(cells["illus-crop"])["image"]
    assert crop.startswith("data:image/svg+xml,")
    assert "data:image/png;base64," in base64.b64decode(crop.split(",", 1)[1]).decode()
    formulas = [c for c in cells.values() if c.get("id").startswith("formula-")]
    assert len(formulas) == 1 and formulas[0].get("parent") == "node-encoder"


def test_the_page_and_the_stacking_follow_the_figure(drawio: ET.Element) -> None:
    model = drawio.find(".//mxGraphModel")
    assert model.get("background") == "#fafafa"  # the canvas-wide rect
    assert (model.get("pageWidth"), model.get("pageHeight")) == ("400", "200")
    order = [c.get("id") for c in drawio.iter("mxCell")]
    # Every parent is written before its children, in the figure's paint order.
    assert all(order.index(c.get("parent")) < order.index(c.get("id"))
               for c in drawio.iter("mxCell") if c.get("parent"))  # fmt: skip
    # The unowned square painted last stays on top.
    assert order[-1] == "art-page"
    geometry = _cells(drawio)["node-encoder"].find("mxGeometry")
    # A child's box is relative to its parent's: (30, 60) in a group at (10, 10).
    assert (geometry.get("x"), geometry.get("y")) == ("20", "50")


def test_an_unmeasured_figure_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="not measured"):
        to_drawio(FIGURE, {}, tmp_path)


def test_the_viewer_is_pinned_by_its_hash(isolated_home: Path, monkeypatch) -> None:
    script = b'EditorUi.VERSION="1.0.0";'
    monkeypatch.setattr(
        drawio_check, "VIEWER",
        drawio_check.Viewer("1.0.0", "https://viewer.example/v.js",
                            drawio_check._digest(script)),
    )  # fmt: skip
    served = [script]
    transport = httpx.MockTransport(
        lambda request: httpx.Response(200, content=served[0])
    )
    path = VIEWER_SCRIPT(transport)
    assert path.read_bytes() == script and path.is_relative_to(isolated_home / "cache")
    # Kept: no second download.
    served[0] = b"changed"
    assert VIEWER_SCRIPT(transport) == path
    path.unlink()
    served[0] = b'EditorUi.VERSION="2.0.0";'
    with pytest.raises(
        ValueError, match=re.escape("viewer 2.0.0, not the pinned 1.0.0")
    ):
        VIEWER_SCRIPT(transport)


@pytest.mark.skipif(
    not CACHED_VIEWER.is_dir(),
    reason="draw.io's viewer is not downloaded (figo export downloads it)",
)
def test_drawios_viewer_draws_it_like_the_figure(renderer, tmp_path: Path) -> None:
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "crop.png").write_bytes(PNG)
    output = renderer.render_svg(annotate_indices(FIGURE), base_dir=tmp_path, scale=2.0)
    xml = to_drawio(FIGURE, output.measured, tmp_path)
    assert drawio_check.check(renderer, xml, output.png, (400, 200)) == []
    # A node dropped from the export is found.
    broken = re.sub(r'<mxCell id="node-decoder".*?</mxCell>', "", xml, flags=re.S)
    broken = re.sub(
        r'<mxCell id="(illus-crop|text-\d+)" [^>]*parent="node-decoder".*?</mxCell>',
        "",
        broken,
        flags=re.S,
    )
    found = drawio_check.check(renderer, broken, output.png, (400, 200))
    # Where the decoder was, the group's fill shows instead of the node's blue.
    assert any(f.startswith("canvas [14") for f in found), found
