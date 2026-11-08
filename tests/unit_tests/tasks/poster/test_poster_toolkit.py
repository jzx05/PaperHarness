"""Poster task without a browser: structure-only scenes and figure reuse."""

from __future__ import annotations

from pathlib import Path

from paperharness.canvas.html import parse_html_structure
from paperharness.canvas.render import NullRenderer
from paperharness.session.runner import prepare_workspace
from paperharness.tasks import RunConfig, get_task_spec, get_toolkit
from paperharness.tools.profile import get_profile
from tests.unit_tests.helpers import UnsetArgs, edge, node, svg_doc


def test_structure_parser_reads_objects_text_and_assets() -> None:
    scene = parse_html_structure(
        '<main data-ph-canvas data-ph-width="100" data-ph-height="200">'
        '<section id="panel-a" data-ph-role="panel"><h2>Method</h2><p>Text <b>bold</b></p>'
        '<img src="assets/x.svg"></section><section data-ph-role="panel"></section></main>'
    )
    assert (scene.width, scene.height) == (100, 200)
    assert scene.objects["panel-a"].texts == ["Method", "Text", "bold"]
    assert scene.objects["panel-a"].label == "Method"
    assert scene.assets == ["assets/x.svg"]
    assert scene.unnamed_semantic == ["<section>"]
    assert scene.geometry == "none"


def test_import_figure_records_provenance(tmp_path: Path) -> None:
    figure_spec, poster_spec = get_task_spec("figure"), get_task_spec("poster")
    figure_ws, _ = prepare_workspace(
        figure_spec,
        tmp_path / "fig",
        options=figure_spec.parse_options(UnsetArgs(), {}),
        paper_file=None,
    )
    figure_ws.write_source(
        svg_doc(
            node("node-a", 0, 0, 100, 50, "Encoder")
            + edge("edge-x", "node-a", "node-a", "M 0 0 L 1 1")
        )
    )
    options = poster_spec.parse_options(UnsetArgs(), {})
    poster_ws, _ = prepare_workspace(
        poster_spec, tmp_path / "poster", options=options, paper_file=None
    )
    config = RunConfig(
        task="poster", mode="generate", run_tag="t", run_dir=tmp_path / "run",
        profile=get_profile("inspect"), options=options,
    )  # fmt: skip
    toolkit = get_toolkit(
        "poster", workspace=poster_ws, config=config, renderer=NullRenderer()
    )
    try:
        result = toolkit.execute_tool(
            "import_figure", {"workspace": "../fig", "name": "overview"}
        )
        assert result.data["asset"] == "assets/overview.svg"
        assert result.data["node_labels"] == ["Encoder"]
        assert result.data["provenance"]["matches_latest_revision"] is False
        assert (poster_ws.assets_dir / "overview.source.json").is_file()
        not_figure = toolkit.execute_tool("import_figure", {"workspace": "."})
        assert not_figure.data["error"]["code"] == "wrong_task"
        verdict = toolkit.verdict()
        assert verdict.passed, verdict.findings
    finally:
        toolkit.close()
