"""Arrows, implied relations, layers, pictures as obstacles, cleaned crops, and depth."""

from __future__ import annotations

import io
import re

import numpy as np
from PIL import Image, ImageDraw

from figo.canvas.geometry import BBox
from figo.figure.compile import compile_layout
from figo.figure.crops import clean
from figo.figure.fills import gradient, shadow
from figo.figure.layout import Layout, layout_problems
from figo.figure.measure import Pixels
from figo.figure.spec import FigureSpec
from figo.figure.structure import Structure
from tests.unit_tests.helpers import GOOD, edge, node, spec_data, svg_doc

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


def test_implied_relations_are_checked_on_the_geometry(figure_toolkit) -> None:
    near = {"nodes": [{"id": "node-a", "box": [100, 100, 200, 150]},
                      {"id": "node-b", "box": [310, 100, 200, 150]}],
            "implied": [{"source": "node-a", "target": "node-b", "by": "adjacent"}]}  # fmt: skip
    spec = FigureSpec.model_validate(SPEC)
    assert layout_problems(Layout.model_validate(near), spec, (1000, 600)) == []
    far = {
        **near,
        "nodes": [near["nodes"][0], {"id": "node-b", "box": [700, 100, 200, 150]}],
    }
    assert any(
        "not side by side" in p
        for p in layout_problems(Layout.model_validate(far), spec, (1000, 600))
    )
    backwards = {
        **near,
        "implied": [{**near["implied"][0], "source": "node-b", "target": "node-a"}],
    }
    spec_back = FigureSpec.model_validate({**SPEC, "relations": [
        {"source": "node-b", "target": "node-a", "ref": "s1"}]})  # fmt: skip
    assert any("does not follow" in p for p in layout_problems(
        Layout.model_validate(backwards), spec_back, (1000, 600)))  # fmt: skip

    # The gate checks the drawing: cards side by side pass, apart they fail.
    for gap, ok in ((5, True), (200, False)):
        svg = svg_doc(
            node("node-a", 10, 10, 160, 210, "Alpha")
            + node("node-b", 170 + gap, 10, 160, 210, "Beta"),
            width=600, height=230,
        )  # fmt: skip
        toolkit = figure_toolkit(svg, spec={**SPEC, "aspect_ratio": 600 / 230})
        toolkit.check_context.implied = [("adjacent", "node-a", "node-b")]
        toolkit.check_context.structure = Structure({}, {})
        toolkit.capture("check")
        coverage = [
            f for f in toolkit.verdict().findings if f["check"] == "spec_coverage"
        ]
        assert (coverage == []) is ok, coverage


def test_pictures_are_obstacles_and_stay_below(figure_toolkit) -> None:
    picture = '<image id="illus-x" href="data:image/png;base64,AAAA" x="250" y="60" width="80" height="110"/>'
    over = svg_doc(
        node("node-a", 10, 10, 160, 210, "Encoder")
        + node("node-b", 390, 10, 160, 210, "Decoder")
        + picture
        + edge("edge-a-b", "node-a", "node-b", "M 170 115 L 390 115")
        + '<text x="290" y="160" font-size="14">note</text>',
        width=560, height=230,
    )  # fmt: skip
    findings = {f["check"]: f for f in figure_toolkit(over).verdict().findings}
    assert findings["edge_crosses_image"]["severity"] == "error"
    assert findings["text_over_image"]["severity"] == "warning"
    drawn_last = over.replace(picture, "").replace("</svg>", picture + "</svg>")
    order = [
        f
        for f in figure_toolkit(drawn_last).verdict().findings
        if f["check"] == "image_order"
    ]
    assert order and "edge-a-b" in order[0]["message"]


def test_crops_lose_the_arrows_and_text_the_svg_draws() -> None:
    picture = np.full((100, 200, 3), 230.0)
    picture[:, :, 2] = np.linspace(150, 255, 200)  # a gradient behind
    picture[48:52, :] = (20, 20, 20)  # an arrow across it
    picture[10:20, 20:60:6] = (0, 0, 0)  # a word: thin strokes on the background
    origin = BBox(1000, 500, 200, 100)
    cleaned = clean(
        picture,
        origin,
        [BBox(1018, 508, 44, 14)],
        [([(1000, 550), (1200, 550)], 4, "#141414")],
    ).astype(float)
    assert cleaned[48:52].min() > 120 and cleaned[10:20, 20:60].min() > 120
    # The gradient under them is filled back, not flattened.
    assert abs(cleaned[50, 190, 2] - picture[30, 190, 2]) < 12


def test_depth_is_read_as_a_gradient_and_a_shadow() -> None:
    interior = np.zeros((60, 120, 3))
    interior[:] = np.linspace(200, 250, 120)[None, :, None]
    found = gradient(interior, np.array([225.0, 225, 225]))
    assert found and found.direction == (1, 0) and found.start < found.end
    assert gradient(np.full((60, 120, 3), 230.0), np.array([230.0, 230, 230])) is None

    reach = 14
    around = np.full((100 + 2 * reach, 150 + 2 * reach, 3), 255.0)
    around[reach + 5 : reach + 105, reach + 5 : reach + 155] = 200  # offset dark copy
    around[reach : reach + 100, reach : reach + 150] = 240  # the card
    cast = shadow(around, np.array([255.0, 255, 255]))
    assert cast and cast.dx >= 3 and cast.dy >= 3


def test_arrow_dashes_are_measured() -> None:
    def dashed(pen: ImageDraw.ImageDraw) -> None:
        for x in range(100, 700, 20):
            pen.line((x, 300, x + 10, 300), fill=(20, 20, 20), width=3)
        pen.line((100, 400, 700, 400), fill=(20, 20, 20), width=3)

    pixels = Pixels(_png(dashed))
    assert pixels.line([(100, 300), (700, 300)]).dash is not None
    assert pixels.line([(100, 400), (700, 400)]).dash is None


def test_unused_construction_tools_are_gone(figure_toolkit) -> None:
    names = set(figure_toolkit(GOOD).tool_names())
    assert not names & {
        "add_node",
        "connect",
        "move_objects",
        "set_text",
        "delete_objects",
    }
    assert "set_attributes" in names


def test_a_crop_takes_in_the_outline_it_stops_short_of() -> None:
    def card(pen: ImageDraw.ImageDraw) -> None:
        pen.rounded_rectangle((200, 150, 500, 400), radius=12, fill=(220, 235, 250),
                              outline=(40, 60, 90), width=4)  # fmt: skip
        pen.line((240, 270, 460, 270), fill=(30, 90, 200), width=6)  # the picture

    pixels = Pixels(_png(card))
    grown = pixels.grow_to_outline(BBox(206, 156, 288, 238))  # just inside the outline
    # PIL draws the outline on pixels 200..500, so its outer edge is at 501.
    assert grown.x <= 200 and grown.y <= 150 and grown.x2 >= 501 and grown.y2 >= 401
    # A crop with no outline around it stays as it is.
    assert pixels.grow_to_outline(BBox(600, 450, 100, 80)).to_list() == [
        600,
        450,
        100,
        80,
    ]


def test_the_inset_direction_wins_a_near_tie() -> None:
    from figo.figure.blueprint import _ranked

    def drawn(name: str, direction: int, score: float) -> dict:
        return {
            "name": name,
            "image": "x",
            "direction": direction,
            "screening": {"score": score},
        }

    panels, inset = drawn("c1", 1, 0.97), drawn("c2", 0, 0.95)
    assert [c["name"] for c in _ranked([panels, inset])] == ["c2", "c1"]
    clearly_better = drawn("c1", 1, 0.99)
    assert _ranked([clearly_better, drawn("c2", 0, 0.80)])[0]["name"] == "c1"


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
