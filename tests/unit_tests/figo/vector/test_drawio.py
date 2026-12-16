"""The draw.io export: objects keep their meaning, everything drawn is kept,
and draw.io's own viewer draws it like the figure."""

from __future__ import annotations

import base64
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from figo.canvas.svg import annotate_indices
from figo.vector.drawio import compare, engine
from figo.vector.drawio.compile import to_drawio
from tests.unit_tests.helpers import DEMO_DIR

PNG = (DEMO_DIR / "blueprint.png").read_bytes()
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
    return {c.attrib["id"]: c for c in root.iter("mxCell")}


def _find(element: ET.Element, path: str) -> ET.Element:
    """The element at ``path``; a test fails when the export left it out."""
    found = element.find(path)
    assert found is not None, path
    return found


def _style(cell: ET.Element) -> dict[str, str]:
    pairs = (item.partition("=") for item in cell.get("style", "").split(";") if item)
    return {key: value for key, _, value in pairs}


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
        c.get("value"): c for c in cells.values() if c.attrib["id"].startswith("text-")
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
        _style(t)["html"] == "0" and "\n" not in t.attrib["value"]
        for t in texts.values()
    )
    # An edge's label is written free, marked for draw.io to hang on its edge.
    assert texts["latent"].get("parent") == "1"
    assert _style(texts["latent"])["figoEdge"] == "edge-encoder-decoder"
    crop = _style(cells["illus-crop"])["image"]
    assert crop.startswith("data:image/svg+xml,")
    assert "data:image/png;base64," in base64.b64decode(crop.split(",", 1)[1]).decode()
    # A formula is draw.io's own math, editable there, at the size it was set at.
    (formula,) = [c for c in cells.values() if c.attrib["id"].startswith("formula-")]
    assert (
        formula.get("value") == "\\(x_t\\)" and formula.get("parent") == "node-encoder"
    )
    assert _style(formula)["html"] == "1"
    assert float(_style(formula)["fontSize"]) == pytest.approx(12 / 0.9, abs=0.01)
    assert _find(drawio, ".//mxGraphModel").get("math") == "1"


def test_text_the_figure_hides_is_not_drawn(renderer, tmp_path: Path) -> None:
    source = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 60" width="120" height="60">
  <g id="node-a" ph-role="node"><rect x="5" y="5" width="110" height="50" fill="#ffffff" stroke="#000000"/></g>
  <g id="layer-text">
    <text x="20" y="25" font-size="12" ph-owner="node-a">shown<tspan x="20" y="40" font-size="10" opacity="0">hidden line</tspan></text>
    <text x="60" y="25" font-size="12" opacity="0" ph-owner="node-a">hidden fallback</text>
    <svg x="80" y="15" width="10" height="10" viewBox="0 0 10 10" ph-formula="a" ph-owner="node-a"><path d="M0 0 L10 10"/></svg>
  </g>
</svg>"""
    output = renderer.render_svg(annotate_indices(source), base_dir=tmp_path)
    cells = _cells(ET.fromstring(to_drawio(source, output.measured, tmp_path)))
    texts = {
        c.get("value")
        for c in cells.values()
        if (c.get("id") or "").startswith("text-")
    }
    # An invisible fallback (a formula's words, a line kept for measuring) is
    # not drawn; the figure shows the formula, and draw.io draws that too.
    assert texts == {"shown"}
    assert any((c.get("id") or "").startswith("formula-") for c in cells.values())


def test_the_page_and_the_stacking_follow_the_figure(drawio: ET.Element) -> None:
    model = _find(drawio, ".//mxGraphModel")
    assert model.get("background") == "#fafafa"  # the canvas-wide rect
    assert (model.get("pageWidth"), model.get("pageHeight")) == ("400", "200")
    order = [c.get("id") for c in drawio.iter("mxCell")]
    # Every parent is written before its children, in the figure's paint order.
    assert all(order.index(c.get("parent")) < order.index(c.get("id"))
               for c in drawio.iter("mxCell") if c.get("parent"))  # fmt: skip
    # The unowned square painted last stays on top.
    assert order[-1] == "art-page"
    geometry = _find(_cells(drawio)["node-encoder"], "mxGeometry")
    # A child's box is relative to its parent's: (30, 60) in a group at (10, 10).
    assert (geometry.get("x"), geometry.get("y")) == ("20", "50")


def test_an_unmeasured_figure_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="not measured"):
        to_drawio(FIGURE, {}, tmp_path)


def test_the_viewer_in_the_checkout_is_the_pinned_one(tmp_path: Path) -> None:
    script = engine.viewer_script()
    assert b'EditorUi.VERSION="32.7.5"' in script.read_bytes()
    # MathJax is pinned beside it, and the page points the viewer at it.
    assert engine.viewer_script(engine.MATHJAX).parent == script.parent
    assert f'DRAW_MATH_URL = "{script.parent.as_uri()}"' in engine.page()
    # A changed copy is refused, not used.
    changed = tmp_path / "viewer.js"
    changed.write_bytes(script.read_bytes() + b";")
    viewer = engine.Viewer("32.7.5", changed, engine.VIEWER.sha256)
    with pytest.raises(ValueError, match="SHA-256 differs"):
        engine.viewer_script(viewer)
    with pytest.raises(ValueError, match="missing"):
        engine.viewer_script(engine.Viewer("32.7.5", tmp_path / "no.js", ""))


def test_drawios_viewer_draws_it_like_the_figure(renderer, tmp_path: Path) -> None:
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "crop.png").write_bytes(PNG)
    output = renderer.render_svg(annotate_indices(FIGURE), base_dir=tmp_path, scale=2.0)
    xml = to_drawio(FIGURE, output.measured, tmp_path)
    assert compare.check(renderer, xml, output.png, (400, 200)) == []
    # A node dropped from the export is found.
    broken = re.sub(r'<mxCell id="node-decoder".*?</mxCell>', "", xml, flags=re.DOTALL)
    broken = re.sub(
        r'<mxCell id="(illus-crop|text-\d+)" [^>]*parent="node-decoder".*?</mxCell>',
        "",
        broken,
        flags=re.DOTALL,
    )
    found = compare.check(renderer, broken, output.png, (400, 200))
    # Where the decoder was, the group's fill shows instead of the node's blue.
    assert any(f.startswith("canvas [14") for f in found), found


def test_drawio_hangs_an_edge_label_on_its_edge_where_it_sits(
    renderer, tmp_path: Path
) -> None:
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "crop.png").write_bytes(PNG)
    output = renderer.render_svg(annotate_indices(FIGURE), base_dir=tmp_path, scale=2.0)
    free = to_drawio(FIGURE, output.measured, tmp_path)
    hung = engine.attach_labels(renderer, free)
    label = next(
        c for c in ET.fromstring(hung).iter("mxCell") if c.get("value") == "latent"
    )
    # On its edge, at a place along it and an offset draw.io computed.
    assert label.get("parent") == "edge-encoder-decoder"
    assert "figoEdge" not in label.attrib["style"]
    geometry = _find(label, "mxGeometry")
    assert geometry.get("relative") == "1" and geometry.find("mxPoint") is not None
    # draw.io draws it where the figure does.
    assert compare.check(renderer, hung, output.png, (400, 200)) == []
    # Without labels to hang, the file is left as it is.
    assert engine.attach_labels(renderer, "<mxfile/>") == "<mxfile/>"


def test_formulas_are_sized_by_drawios_mathjax_and_checked(
    renderer, tmp_path: Path
) -> None:
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "crop.png").write_bytes(PNG)
    output = renderer.render_svg(annotate_indices(FIGURE), base_dir=tmp_path, scale=2.0)
    xml = to_drawio(FIGURE, output.measured, tmp_path)
    fitted = engine.fit_formulas(renderer, xml, (400, 200))
    # MathJax, offline from the checkout, typesets the formula as tall as the figure's.
    (want,) = engine.formula_boxes(fitted)
    drawn = engine.render(renderer, fitted, (400, 200))
    assert drawn is not None  # the viewer drew the export
    _, typeset = drawn
    assert len(typeset) == 1 and typeset[0][3] == pytest.approx(want.h, rel=0.1)
    # (The pictures differ where it is: this figure's "formula" is a stroke,
    # not glyphs; real ones are typeset, see docs/drawio.md.)
    found = compare.check(renderer, fitted, output.png, (400, 200))
    assert not [f for f in found if "formula" in f]
    # A formula typeset far too large is found, though the picture compares alike.
    large = re.sub(r'(id="formula-[^>]*fontSize=)([\d.]+)',
                   lambda m: f"{m.group(1)}{float(m.group(2)) * 2.5}", fitted)  # fmt: skip
    assert any(
        "formula" in f for f in compare.check(renderer, large, output.png, (400, 200))
    )
