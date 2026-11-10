"""Deterministic checks and scene diffs on browser-measured scenes."""

from __future__ import annotations

from pathlib import Path

from paperharness.canvas.checks import FIGURE_CHECKS, CheckContext, run_checks
from paperharness.canvas.diff import diff_scenes
from tests.unit_tests.helpers import edge, node, svg_doc

#: A canvas the two-node figures below fill, so canvas_fill stays quiet.
WIDE = {"width": 560, "height": 230}


def _findings(scene, context: CheckContext | None = None) -> dict[str, str]:
    """Most severe finding per check."""
    report = run_checks(scene, FIGURE_CHECKS, context or CheckContext())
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
    report = run_checks(measure(svg), FIGURE_CHECKS, CheckContext())
    assert report.passed, report.to_dict()
    assert report.findings == []
    assert all(entry["passed"] for entry in report.classes().values())


def test_structural_errors(measure) -> None:
    found = _findings(measure(svg_doc(
        node("node-a", 0, 0, 100, 50, "A")
        + edge("edge-x", "node-a", "node-missing", "M 100 25 L 200 25")
        + '<g data-ph-role="node"><rect x="1" y="1" width="2" height="2"/></g>'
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


def test_small_text_fails_legibility(measure) -> None:
    svg = svg_doc(
        node("node-a", 10, 10, 200, 60, "Encoder", size=8), width=1200, height=400
    )
    report = run_checks(measure(svg), ["min_font_size"], CheckContext())
    assert report.classes()["legibility"]["passed"] is False
    assert "Encoder" in report.findings[0].message


def test_content_must_fill_the_canvas(measure) -> None:
    sparse = svg_doc(
        node("node-a", 10, 150, 160, 100, "A")
        + node("node-b", 1000, 150, 160, 100, "B"),
        width=1200,
        height=400,
    )
    report = run_checks(measure(sparse), ["canvas_fill"], CheckContext())
    assert len(report.findings) == 1
    assert "25% of its height" in report.findings[0].message
    # A full-canvas background is not content.
    padded = sparse.replace(
        "</svg>", '<rect x="0" y="0" width="1200" height="400" fill="#fff"/></svg>'
    )
    assert run_checks(measure(padded), ["canvas_fill"], CheckContext()).findings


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
            '<g id="group-g" data-ph-role="group"><rect x="0" y="0" width="400" height="200"/>'
            + node("node-a", 10, 10, 150, 50, label)
            + "</g>"
        )

    diff = diff_scenes(measure(figure("Encoder")), measure(figure("Tokenizer")))
    assert diff.changed == {"node-a": ["label", "texts"]}
    assert diff.unchanged == ["group-g"]
