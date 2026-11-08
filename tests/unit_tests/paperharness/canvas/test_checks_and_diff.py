"""Deterministic checks and scene diffs."""

from __future__ import annotations

from pathlib import Path

from paperharness.canvas.checks import FIGURE_CHECKS, CheckContext, run_checks
from paperharness.canvas.diff import diff_scenes
from paperharness.canvas.geometry import BBox
from paperharness.canvas.svg import annotate_indices, parse_svg, parse_tree
from tests.unit_tests.helpers import edge, node, svg_doc


def _findings(
    svg: str, context: CheckContext | None = None, **kwargs
) -> dict[str, str]:
    """Most severe finding per check."""
    report = run_checks(
        parse_svg(svg, **kwargs), FIGURE_CHECKS, context or CheckContext()
    )
    rank = {"error": 0, "warning": 1, "info": 2}
    worst: dict[str, str] = {}
    for finding in report.findings:
        if (
            finding.check not in worst
            or rank[finding.severity] < rank[worst[finding.check]]
        ):
            worst[finding.check] = finding.severity
    return worst


def test_clean_figure_passes() -> None:
    svg = svg_doc(
        node("node-a", 40, 150, 160, 80, "Encoder")
        + node("node-b", 400, 150, 160, 80, "Decoder")
        + edge("edge-a-b", "node-a", "node-b", "M 200 190 L 400 190")
    )
    report = run_checks(parse_svg(svg), FIGURE_CHECKS, CheckContext(print_width_pt=800))
    assert report.passed, report.to_dict()
    assert report.findings == []


def test_structural_errors() -> None:
    found = _findings(svg_doc(
        node("node-a", 0, 0, 100, 50, "A")
        + edge("edge-x", "node-a", "node-missing", "M 100 25 L 200 25")
        + '<g data-ph-role="node"><rect x="1" y="1" width="2" height="2"/></g>'
    ))  # fmt: skip
    assert found["edge_references"] == "error"
    assert found["semantic_ids"] == "error"


def test_overlap_and_bounds_are_errors() -> None:
    found = _findings(svg_doc(
        node("node-a", 0, 0, 200, 100, "A") + node("node-b", 150, 50, 200, 100, "B")
        + node("node-c", 700, 300, 200, 200, "C")
    ))  # fmt: skip
    assert found["node_overlap"] == "error"
    assert found["canvas_bounds"] == "error"


def test_text_findings_depend_on_geometry_source() -> None:
    source = svg_doc(node("node-a", 10, 10, 60, 40, "A label far too long for its box"))
    assert _findings(source)["text_overflow"] == "warning"
    root = parse_tree(annotate_indices(source))
    index = {e.tag.rsplit("}", 1)[-1]: int(e.get("data-ph-idx")) for e in root.iter()}
    exact = {index["rect"]: BBox(10, 10, 60, 40), index["text"]: BBox(0, 20, 300, 20)}
    assert _findings(source, exact_boxes=exact)["text_overflow"] == "error"


def test_floating_edges_are_errors_and_buried_tips_are_warnings() -> None:
    nodes = node("node-a", 0, 100, 100, 50, "A") + node(
        "node-b", 300, 100, 100, 50, "B"
    )
    floating = _findings(
        svg_doc(nodes + edge("edge-a-b", "node-a", "node-b", "M 100 125 L 250 125"))
    )
    assert floating["edge_anchors"] == "error"
    buried = _findings(
        svg_doc(nodes + edge("edge-a-b", "node-a", "node-b", "M 100 125 L 350 125"))
    )
    assert buried["edge_anchors"] == "warning"


def test_required_labels_and_min_font(tmp_path: Path) -> None:
    svg = svg_doc(
        node("node-a", 10, 10, 200, 60, "Encoder", size=8), width=1200, height=400
    )
    found = _findings(
        svg, CheckContext(required_labels=("Encoder", "Critic"), print_width_pt=400)
    )
    assert found["required_labels"] == "error"
    assert found["min_font_size"] == "warning"


def test_missing_assets(tmp_path: Path) -> None:
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "ok.png").write_bytes(b"x")
    svg = svg_doc(
        '<image href="assets/ok.png" x="0" y="0" width="1" height="1"/>'
        '<image href="assets/missing.png" x="0" y="0" width="1" height="1"/>'
    )
    report = run_checks(
        parse_svg(svg), ["missing_assets"], CheckContext(base_dir=tmp_path)
    )
    assert len(report.findings) == 1 and "missing.png" in report.findings[0].message


def test_diff_tracks_changes_and_preservation() -> None:
    before = parse_svg(
        svg_doc(
            node("node-a", 0, 0, 100, 50, "A") + node("node-b", 200, 0, 100, 50, "B")
        )
    )
    after = parse_svg(svg_doc(
        node("node-a", 0, 0, 100, 50, "A2") + node("node-c", 400, 0, 100, 50, "C")
    ))  # fmt: skip
    diff = diff_scenes(before, after)
    assert diff.added == ["node-c"]
    assert diff.removed == ["node-b"]
    assert diff.changed == {"node-a": ["label", "texts"]}
    assert diff.preservation(targets=["node-a", "node-b"]) is None
    assert diff.to_dict(targets=["node-a"])["off_target_changes"] == [
        "node-b",
        "node-c",
    ]


def test_diff_ignores_containers_of_changed_objects() -> None:
    def figure(label: str) -> str:
        return svg_doc(
            '<g id="group-g" data-ph-role="group"><rect x="0" y="0" width="400" height="200"/>'
            + node("node-a", 10, 10, 100, 50, label)
            + "</g>"
        )

    diff = diff_scenes(parse_svg(figure("Encoder")), parse_svg(figure("Tokenizer")))
    assert diff.changed == {"node-a": ["label", "texts"]}
    assert diff.preservation(targets=["node-a"]) == 1.0
