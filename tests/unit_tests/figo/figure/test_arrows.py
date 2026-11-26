"""Arrows, implied relations, layers, pictures as obstacles, cleaned crops, and depth."""

from __future__ import annotations

import io
import re

from PIL import Image, ImageDraw

from figo.canvas.measure import Pixels
from figo.figure.compile import compile_layout
from figo.figure.layout import Layout
from figo.figure.spec import FigureSpec
from tests.unit_tests.helpers import spec_data

SPEC = spec_data(
    components=[
        {"id": "node-a", "label": "Alpha", "ref": "s1"},
        {"id": "node-b", "label": "Beta", "ref": "s1"},
    ],
    relations=[{"source": "node-a", "target": "node-b", "ref": "s1"}],
)


def _png(draw) -> bytes:
    image = Image.new("RGB", (1000, 600), "white")
    draw(ImageDraw.Draw(image))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def _two_cards(pen: ImageDraw.ImageDraw) -> None:
    pen.rectangle(
        (100, 100, 300, 250), fill=(220, 230, 245), outline=(40, 60, 90), width=4
    )
    pen.rectangle(
        (600, 350, 800, 500), fill=(245, 230, 220), outline=(90, 60, 40), width=4
    )


def test_arrows_keep_their_angle_style_and_role() -> None:
    def blueprint(pen: ImageDraw.ImageDraw) -> None:
        _two_cards(pen)
        pen.line((300, 250, 600, 350), fill=(30, 30, 30), width=4)  # diagonal
        pen.polygon([(350, 60), (520, 60), (520, 40), (560, 75), (520, 110),
                     (520, 90), (350, 90)], fill=(90, 70, 200))  # fmt: skip

    layout = Layout.model_validate({
        "nodes": [{"id": "node-a", "box": [100, 100, 200, 150]},
                  {"id": "node-b", "box": [600, 350, 200, 150]}],
        "edges": [
            {"source": "node-a", "target": "node-b", "points": [[300, 250], [600, 350]],
             "head": "open", "both": True},
            {"source": "node-a", "target": "node-b", "extra": True, "block": True,
             "points": [[350, 75], [560, 75]]},
        ],
    })  # fmt: skip
    svg = compile_layout(
        layout,
        FigureSpec.model_validate(SPEC),
        Pixels(_png(blueprint)),
        [],
        canvas=(1000, 600),
    ).svg
    arrow = svg.split('id="edge-a-b"', 1)[1].split("</g>", 1)[0]
    # One diagonal segment, its ends snapped onto the frames: not squared off.
    assert re.search(r'd="M [\d.]+ [\d.]+ L [\d.]+ [\d.]+"', arrow)
    assert "marker-start" in arrow and "marker-end" in arrow
    head = svg.split("<marker", 1)[1].split("</marker>")[0]
    assert 'fill="none"' in head and "stroke=" in head  # an open head
    block = svg.split('ph-role="extra-edge"', 1)[1].split("</g>", 1)[0]
    assert " Z" in block and "marker-end" not in block  # a traced filled shape
    # Text goes in the last layer, owned by its node.
    assert svg.rstrip().endswith("</g>\n</svg>") or svg.index(
        'id="layer-text"'
    ) > svg.index('id="edge-a-b"')
    assert 'ph-owner="node-a"' in svg.split('id="layer-text"', 1)[1]


def test_an_arrowhead_is_measured_and_the_line_stops_inside_it() -> None:
    import xml.etree.ElementTree as ET

    from figo.canvas.svg import sub_element
    from figo.figure.arrows import Arrow, Markers, draw

    def arrow(pen: ImageDraw.ImageDraw) -> None:
        # A 4 px shaft and a head 24 px long, 16 px wide, tip at x = 600.
        pen.line((100, 300, 580, 300), fill=(20, 20, 20), width=4)
        pen.polygon([(576, 292), (600, 300), (576, 308)], fill=(20, 20, 20))

    style = Pixels(_png(arrow)).line([(100, 300), (600, 300)])
    length, width = style.head
    assert 18 <= length <= 30 and 13 <= width <= 20
    # Drawn: the line stops short of the tip, and the head's refX puts the
    # tip back at the arrow's end.
    root = ET.Element("svg")
    element = draw(root, Arrow([(0.0, 0.0), (100.0, 0.0)], "#000", 2.0, head_size=(12.0, 8.0)),
                   Markers(sub_element(root, "defs")))  # fmt: skip
    end = float(re.findall(r"[\d.]+", element.get("d"))[-2])
    marker = root.find(".//{*}marker")
    assert end == 90.0  # 100 - (12 - 2)
    assert abs(float(marker.get("refX")) - 10 * (1 - 10 / 12)) < 0.05
    assert (marker.get("markerWidth"), marker.get("markerHeight")) == ("12", "8")


def test_a_marker_name_already_in_defs_is_not_reused() -> None:
    import xml.etree.ElementTree as ET

    from figo.canvas.svg import sub_element
    from figo.figure.arrows import Markers

    root = ET.Element("svg")
    defs = sub_element(root, "defs")
    sub_element(defs, "marker", id="ph-arrow")
    defs.append(ET.Comment("a note between definitions"))
    marker = Markers(defs).ref("#000", (10.0, 10.0), "filled")
    assert marker == "url(#ph-arrow-2)"
    # The first marker keeps its id; the new one gets a free number.
    assert [item.get("id") for item in defs if item.get("id")] == [
        "ph-arrow",
        "ph-arrow-2",
    ]
