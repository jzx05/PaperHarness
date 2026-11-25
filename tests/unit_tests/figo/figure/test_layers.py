"""Pictures as obstacles, and their order in the figure."""

from __future__ import annotations

from tests.unit_tests.helpers import edge, node, svg_doc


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

