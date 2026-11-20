"""SVG parsing and browser measurement: objects, frames, text, and edge ends."""

from __future__ import annotations

import pytest

from figo.canvas.geometry import BBox
from figo.canvas.svg import SvgParseError, parse_tree
from tests.unit_tests.helpers import edge, node, svg_doc


def test_objects_roles_and_frames(measure) -> None:
    scene = measure(svg_doc(
        node("node-a", 10, 10, 100, 50, "A")
        + '<g id="node-b" ph-role="node" transform="translate(300 20) scale(2)">'
        '<rect width="40" height="20"/><text x="20" y="10" font-size="10">B</text></g>'
        + edge("edge-a-b", "node-a", "node-b", "M 110 35 L 300 40")
        + '<rect id="plain" x="0" y="0" width="5" height="5"/>'
    ))  # fmt: skip
    assert {o.id: o.role for o in scene.objects.values()} == {
        "node-a": "node", "node-b": "node", "edge-a-b": "edge", "plain": "element",
    }  # fmt: skip
    # Transforms are applied: the scaled node's frame and font double.
    assert scene.objects["node-b"].frame == BBox(300, 20, 80, 40)
    assert {r.font_size for r in scene.texts if r.owner == "node-b"} == {20}
    assert scene.objects["node-a"].label == "A"
    assert scene.objects["edge-a-b"].endpoints == ((110.0, 35.0), (300.0, 40.0))
    assert scene.objects["edge-a-b"].edge_to == "node-b"


def test_a_frame_marked_inside_a_member_is_not_the_groups_frame(measure) -> None:
    # A member with a shadow marks its own frame with ph-frame. The group
    # around it has none: its frame is still its own first shape, not the
    # member's (on 2026-11-19 every member "stuck out" of that small frame).
    scene = measure(svg_doc(
        '<g id="group-g" ph-role="group"><rect x="0" y="0" width="300" height="200"/>'
        '<g id="node-a" ph-role="node"><rect x="22" y="22" width="80" height="40"/>'
        '<rect x="20" y="20" width="80" height="40" ph-frame="true"/></g></g>'
    ))  # fmt: skip
    assert scene.objects["group-g"].frame == BBox(0, 0, 300, 200)
    assert scene.objects["node-a"].frame == BBox(20, 20, 80, 40)


def test_viewbox_origin_is_normalized(measure) -> None:
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="-50 -20 400 200" '
        'width="400" height="200">' + node("n", -40, -10, 20, 20, "x") + "</svg>"
    )
    scene = measure(svg)
    assert (scene.width, scene.height) == (400, 200)
    assert scene.objects["n"].frame == BBox(10, 10, 20, 20)


def test_curved_and_relative_paths_have_exact_ends(measure) -> None:
    scene = measure(svg_doc(
        node("node-a", 0, 0, 100, 50, "A") + node("node-b", 300, 100, 100, 50, "B")
        + '<g id="edge-a-b" ph-role="edge" ph-from="node-a" ph-to="node-b" '
        'transform="translate(10 0)"><path d="m 90 25 c 50 0 100 100 200 100" fill="none"/></g>'
    ))  # fmt: skip
    start, end = scene.objects["edge-a-b"].endpoints
    assert start == pytest.approx((100, 25), abs=0.01)
    assert end == pytest.approx((300, 125), abs=0.01)


def test_font_sizes_come_from_computed_styles(measure) -> None:
    scene = measure(svg_doc(
        "<style>.tiny { font-size: 7px; }</style>"
        '<g id="node-a" ph-role="node"><rect x="0" y="0" width="200" height="60"/>'
        '<text x="10" y="30" font-size="18">Encoder<tspan class="tiny">sub</tspan></text></g>'
    ))  # fmt: skip
    run = scene.texts[0]
    assert run.text == "Encodersub"
    assert run.font_size == pytest.approx(7)
    assert run.bbox is not None and run.bbox.w > 0


def test_problems_are_recorded_not_raised(measure) -> None:
    scene = measure(svg_doc(
        node("dup", 0, 0, 10, 10, "a") + node("dup", 20, 0, 10, 10, "b")
        + '<g ph-role="label"><text x="1" y="1">x</text></g>'
        + '<image href="assets/missing.png" x="0" y="0" width="10" height="10"/>'
    ))  # fmt: skip
    assert scene.duplicate_ids == ["dup"]
    assert scene.unnamed_semantic
    assert scene.assets == ["assets/missing.png"]


def test_malformed_source_raises() -> None:
    with pytest.raises(SvgParseError):
        parse_tree("<svg><g></svg>")
    with pytest.raises(SvgParseError):
        parse_tree("<html></html>")
