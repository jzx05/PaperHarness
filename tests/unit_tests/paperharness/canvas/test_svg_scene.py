"""SVG parsing: objects, approximate geometry, and exact-box mapping."""

from __future__ import annotations

import pytest

from paperharness.canvas.geometry import BBox
from paperharness.canvas.svg import (
    SvgParseError,
    annotate_indices,
    parse_svg,
    parse_tree,
    path_points,
)
from tests.unit_tests.helpers import edge, node, svg_doc


def test_objects_roles_and_frames() -> None:
    scene = parse_svg(svg_doc(
        node("node-a", 10, 10, 100, 50, "A")
        + '<g id="node-b" data-ph-role="node" transform="translate(300 20)">'
        '<rect width="80" height="40"/><text x="40" y="20" font-size="10">B</text></g>'
        + edge("edge-a-b", "node-a", "node-b", "M 110 35 L 300 40")
        + '<rect id="plain" x="0" y="0" width="5" height="5"/>'
    ))  # fmt: skip
    assert {o.id: o.role for o in scene.objects.values()} == {
        "node-a": "node", "node-b": "node", "edge-a-b": "edge", "plain": "element",
    }  # fmt: skip
    assert scene.objects["node-b"].frame == BBox(300, 20, 80, 40)
    assert scene.objects["node-a"].label == "A"
    assert scene.objects["edge-a-b"].endpoints == ((110.0, 35.0), (300.0, 40.0))
    assert scene.objects["edge-a-b"].edge_to == "node-b"
    assert scene.geometry == "approx"


def test_viewbox_origin_is_normalized() -> None:
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="-50 -20 400 200">'
        + node("n", -40, -10, 20, 20, "x")
        + "</svg>"
    )
    scene = parse_svg(svg)
    assert (scene.width, scene.height) == (400, 200)
    assert scene.objects["n"].frame == BBox(10, 10, 20, 20)


def test_problems_are_recorded_not_raised() -> None:
    scene = parse_svg(svg_doc(
        node("dup", 0, 0, 10, 10, "a") + node("dup", 20, 0, 10, 10, "b")
        + '<g data-ph-role="label"><text x="1" y="1">x</text></g>'
        + '<image href="assets/missing.png" x="0" y="0" width="10" height="10"/>'
    ))  # fmt: skip
    assert scene.duplicate_ids == ["dup"]
    assert scene.unnamed_semantic
    assert scene.assets == ["assets/missing.png"]


def test_malformed_source_raises() -> None:
    with pytest.raises(SvgParseError):
        parse_svg("<svg><g></svg>")
    with pytest.raises(SvgParseError):
        parse_svg("<html></html>")


def test_relative_path_commands() -> None:
    points = path_points("m 10 10 h 20 v 5 l -5 5 z")
    assert points[0] == (10, 10)
    assert points[1] == (30, 10)
    assert points[2] == (30, 15)
    assert points[3] == (25, 20)
    assert points[-1] == (10, 10)


def test_exact_boxes_replace_estimates() -> None:
    source = svg_doc(node("node-a", 10, 10, 100, 50, "A long label that overflows"))
    annotated = parse_tree(annotate_indices(source))
    indices = {
        e.get("id"): int(e.get("data-ph-idx")) for e in annotated.iter() if e.get("id")
    }
    text_index = next(
        int(e.get("data-ph-idx")) for e in annotated.iter() if e.tag.endswith("text")
    )
    boxes = {indices["node-a"]: BBox(10, 10, 100, 50), text_index: BBox(20, 25, 80, 20)}
    scene = parse_svg(source, exact_boxes=boxes)
    assert scene.geometry == "exact"
    assert scene.texts[0].bbox == BBox(20, 25, 80, 20)
    assert scene.objects["node-a"].bbox == BBox(10, 10, 100, 50)
