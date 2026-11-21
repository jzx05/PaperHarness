"""Deterministic checks and scene diffs on browser-measured scenes."""

from __future__ import annotations

from pathlib import Path

from figo.canvas.checks import SCENE_CHECKS, CheckContext, run_checks
from figo.canvas.diff import diff_scenes
from tests.unit_tests.helpers import edge, node, svg_doc

#: The canvas of the two-node figures below.
WIDE = {"width": 560, "height": 230}


def _findings(scene, context: CheckContext | None = None) -> dict[str, str]:
    """Most severe finding per check."""
    report = run_checks(scene, SCENE_CHECKS, context or CheckContext())
    rank = {"error": 0, "warning": 1, "info": 2}
    worst: dict[str, str] = {}
    for finding in report.findings:
        if (
            finding.check not in worst
            or rank[finding.severity] < rank[worst[finding.check]]
        ):
            worst[finding.check] = finding.severity
    return worst


def test_clean_figure_passes(measure) -> None:
    svg = svg_doc(
        node("node-a", 10, 10, 160, 210, "Encoder")
        + node("node-b", 390, 10, 160, 210, "Decoder")
        + edge("edge-a-b", "node-a", "node-b", "M 170 115 L 390 115"),
        **WIDE,
    )
    report = run_checks(measure(svg), SCENE_CHECKS, CheckContext())
    assert report.passed, report.to_dict()
    assert report.findings == []
    assert all(entry["passed"] for entry in report.classes().values())


def test_structural_errors(measure) -> None:
    found = _findings(measure(svg_doc(
        node("node-a", 0, 0, 100, 50, "A")
        + edge("edge-x", "node-a", "node-missing", "M 100 25 L 200 25")
        + '<g ph-role="node"><rect x="1" y="1" width="2" height="2"/></g>'
    )))  # fmt: skip
    assert found["edge_references"] == "error"
    assert found["semantic_ids"] == "error"


def test_overlap_and_bounds_are_errors(measure) -> None:
    found = _findings(measure(svg_doc(
        node("node-a", 0, 0, 200, 100, "A") + node("node-b", 150, 50, 200, 100, "B")
        + node("node-c", 700, 300, 200, 200, "C")
    )))  # fmt: skip
    assert found["node_overlap"] == "error"
    assert found["canvas_bounds"] == "error"


def test_text_overflow_names_the_overhang(measure) -> None:
    scene = measure(svg_doc(node("node-a", 10, 10, 60, 40, "A label far too long")))
    report = run_checks(scene, ["text_overflow"], CheckContext())
    assert [f.severity for f in report.findings] == ["error"]
    assert "outside its node frame by" in report.findings[0].message


def test_floating_edges_are_errors_and_buried_tips_are_warnings(measure) -> None:
    nodes = node("node-a", 0, 100, 100, 50, "A") + node(
        "node-b", 300, 100, 100, 50, "B"
    )
    floating = _findings(
        measure(
            svg_doc(nodes + edge("edge-a-b", "node-a", "node-b", "M 100 125 L 250 125"))
        )
    )
    assert floating["edge_anchors"] == "error"
    buried = _findings(
        measure(
            svg_doc(nodes + edge("edge-a-b", "node-a", "node-b", "M 100 125 L 350 125"))
        )
    )
    assert buried["edge_anchors"] == "warning"


def test_an_edge_through_another_node_fails(measure) -> None:
    svg = svg_doc(
        node("node-a", 10, 60, 120, 100, "A")
        + node("node-b", 220, 60, 120, 100, "B")
        + node("node-c", 430, 60, 120, 100, "C")
        + edge("edge-a-c", "node-a", "node-c", "M 130 110 L 430 110"),
        **WIDE,
    )
    report = run_checks(measure(svg), ["edge_crosses_node"], CheckContext())
    assert [f.ids for f in report.findings] == [("edge-a-c", "node-b")]
    assert "passes through node-b for 1" in report.findings[0].message  # ~116 units
    # Routed around B, the same edge is fine.
    around = svg.replace("M 130 110 L 430 110", "M 70 160 L 70 200 L 490 200 L 490 160")
    assert (
        run_checks(measure(around), ["edge_crosses_node"], CheckContext()).findings
        == []
    )


def test_an_edge_across_text_fails_and_labels_must_stay_off_lines(measure) -> None:
    text = '<g id="label-note" ph-role="label"><text x="250" y="200" font-size="20">a note here</text></g>'
    svg = svg_doc(
        node("node-a", 10, 10, 120, 100, "A")
        + node("node-b", 430, 10, 120, 100, "B")
        + edge("edge-a-b", "node-a", "node-b", "M 70 110 L 70 195 L 490 195 L 490 110")
        + text,
        **WIDE,
    )
    findings = run_checks(measure(svg), ["edge_crosses_text"], CheckContext()).findings
    assert len(findings) == 1 and "a note here" in findings[0].message
    # An edge's own label lying on another edge.
    labelled = svg_doc(
        node("node-a", 10, 10, 120, 80, "A")
        + node("node-b", 430, 10, 120, 80, "B")
        + node("node-c", 430, 140, 120, 80, "C")
        + '<g id="edge-a-b" ph-role="edge" ph-from="node-a" ph-to="node-b">'
        '<path d="M 130 50 L 430 50"/><text x="280" y="185" font-size="16">ab</text></g>'
        + edge("edge-a-c", "node-a", "node-c", "M 130 180 L 430 180"),
        **WIDE,
    )
    findings = run_checks(
        measure(labelled), ["edge_label_overlap"], CheckContext()
    ).findings
    assert [f.ids for f in findings] == [("edge-a-b", "edge-a-c")]


def test_crossing_edges_and_group_reentry_are_warnings(measure) -> None:
    svg = svg_doc(
        node("node-a", 10, 10, 100, 60, "A")
        + node("node-b", 450, 160, 100, 60, "B")
        + node("node-c", 10, 160, 100, 60, "C")
        + node("node-d", 450, 10, 100, 60, "D")
        + edge("edge-a-b", "node-a", "node-b", "M 110 40 L 280 40 L 280 190 L 450 190")
        + edge(
            "edge-c-d",
            "node-c",
            "node-d",
            "M 110 190 L 230 190 L 230 80 L 270 80 L 270 120 L 320 120 L 320 40 L 450 40",
        )
        + '<g id="group-g" ph-role="group"><rect x="200" y="100" width="100" height="40"/></g>',
        **WIDE,
    )
    report = run_checks(
        measure(svg), ["edge_crossing", "edge_group_reentry"], CheckContext()
    )
    assert report.passed
    crossing = [f for f in report.findings if f.check == "edge_crossing"]
    assert len(crossing) == 1 and crossing[0].severity == "warning"
    assert "cross 1 time(s)" in crossing[0].message
    reentry = [f for f in report.findings if f.check == "edge_group_reentry"]
    assert [f.ids for f in reentry] == [("edge-c-d", "group-g")]


def test_missing_assets(measure, tmp_path: Path) -> None:
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "ok.png").write_bytes(b"x")
    svg = svg_doc(
        '<image href="assets/ok.png" x="0" y="0" width="1" height="1"/>'
        '<image href="assets/missing.png" x="0" y="0" width="1" height="1"/>'
    )
    report = run_checks(
        measure(svg), ["missing_assets"], CheckContext(base_dir=tmp_path)
    )
    assert len(report.findings) == 1 and "missing.png" in report.findings[0].message


def test_diff_tracks_added_removed_and_changed_objects(measure) -> None:
    before = measure(
        svg_doc(
            node("node-a", 0, 0, 100, 50, "A") + node("node-b", 200, 0, 100, 50, "B")
        )
    )
    after = measure(svg_doc(
        node("node-a", 0, 0, 100, 50, "A2") + node("node-c", 400, 0, 100, 50, "C")
    ))  # fmt: skip
    diff = diff_scenes(before, after)
    assert diff.to_dict() == {
        "added": ["node-c"],
        "removed": ["node-b"],
        "changed": {"node-a": ["label", "texts"]},
        "unchanged_count": 0,
    }


def test_diff_ignores_containers_of_changed_objects(measure) -> None:
    def figure(label: str) -> str:
        return svg_doc(
            '<g id="group-g" ph-role="group"><rect x="0" y="0" width="400" height="200"/>'
            + node("node-a", 10, 10, 150, 50, label)
            + "</g>"
        )

    diff = diff_scenes(measure(figure("Encoder")), measure(figure("Tokenizer")))
    assert diff.changed == {"node-a": ["label", "texts"]}
    assert diff.unchanged == ["group-g"]


def _bare(node_id: str, x: float, y: float, w: float, h: float, inner: str) -> str:
    """A node whose frame paints nothing, holding ``inner``."""
    return (
        f'<g id="{node_id}" ph-role="node"><rect x="{x}" y="{y}" width="{w}" '
        f'height="{h}" fill="none" stroke="none"/>{inner}</g>'
    )


def _disc(cx: float, cy: float, r: float) -> str:
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#88aadd"/>'


def test_an_unpainted_frame_is_measured_by_what_it_paints(measure) -> None:
    # Frames apart, drawings overlapping: resizing an invisible box hides nothing.
    found = _findings(measure(svg_doc(
        _bare("node-a", 0, 0, 100, 100, _disc(150, 50, 40))
        + _bare("node-b", 200, 0, 100, 100, _disc(200, 50, 40))
    )))  # fmt: skip
    assert found.get("node_overlap") == "error"
    # Frames overlapping, drawings apart: no false overlap from empty boxes.
    found = _findings(measure(svg_doc(
        _bare("node-a", 0, 0, 300, 100, _disc(50, 50, 40))
        + _bare("node-b", 100, 0, 300, 100, _disc(350, 50, 40))
    )))  # fmt: skip
    assert "node_overlap" not in found
    # An arrow that meets the empty box stops short of the drawing.
    scene = measure(svg_doc(
        _bare("node-a", 0, 0, 100, 100, _disc(50, 50, 10))
        + node("node-b", 300, 0, 100, 100, "B")
        + edge("edge-a-b", "node-a", "node-b", "M 100 50 L 300 50")
    ))  # fmt: skip
    assert _findings(scene)["edge_anchors"] == "error"
    assert scene.objects["node-a"].frame.to_list() == [40.0, 40.0, 20.0, 20.0]


def test_transparent_and_hidden_frames_paint_nothing(measure) -> None:
    for frame in (
        '<rect x="0" y="0" width="300" height="100" fill="transparent"/>',
        '<g opacity="0"><rect x="0" y="0" width="300" height="100" fill="red"/></g>',
    ):
        scene = measure(svg_doc(
            f'<g id="node-a" ph-role="node">{frame}{_disc(50, 50, 10)}</g>'
        ))  # fmt: skip
        assert scene.objects["node-a"].frame.to_list() == [40.0, 40.0, 20.0, 20.0]
    # A painted frame is the frame, whatever it holds.
    scene = measure(svg_doc(node("node-a", 0, 0, 300, 100, "A")))
    assert scene.objects["node-a"].frame.to_list() == [0.0, 0.0, 300.0, 100.0]
