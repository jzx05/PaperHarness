"""Figure toolkit: revisions, feedback, the gate, the hook entry points, and semantic operations."""

from __future__ import annotations

import pytest

from figo.canvas.render import Renderer, RenderOutput
from figo.tools.toolkit import MAX_GATE_REFUSALS
from tests.unit_tests.helpers import GOOD, edge, node, spec_data, svg_doc


def test_render_returns_scene_and_findings(figure_toolkit) -> None:
    toolkit = figure_toolkit(GOOD)
    assert {"inspect_objects", "diff_revisions", "view_revision"} <= set(
        toolkit.tool_names()
    )
    observation = toolkit.execute_tool("render", {"note": "x"})
    assert observation.data["rendered"] is True
    assert observation.data["report"]["passed"] is True
    assert observation.data["scene"]["objects_by_role"] == {"node": 2, "edge": 1}
    assert len(observation.images) == 2  # the render and the ID overlay


def test_the_gate_judges_all_six_classes(figure_toolkit) -> None:
    toolkit = figure_toolkit(GOOD, spec=True)
    verdict = toolkit.verdict()
    assert verdict.passed, verdict.findings
    assert set(verdict.classes) == {
        "coverage",
        "layout",
        "size",
        "assets",
        "export",
    }
    # The printed PDF is stored with the judged revision.
    stored = toolkit.history.get(verdict.revision)
    assert "print.pdf" in stored.files and "export.json" in stored.files


def test_verdict_fails_on_a_broken_figure(figure_toolkit) -> None:
    broken = GOOD.replace('x="390"', 'x="100"')
    verdict = figure_toolkit(broken).verdict()
    assert verdict.passed is False
    assert verdict.classes["layout"]["passed"] is False


def test_a_blank_figure_fails_once_there_is_a_spec(figure_toolkit) -> None:
    blank = svg_doc(
        '<rect x="0" y="0" width="560" height="230" fill="#fff"/>', 560, 230
    )
    verdict = figure_toolkit(blank, spec=True).verdict()
    assert verdict.passed is False
    assert verdict.classes["coverage"]["errors"] == 3  # two nodes and one relation


def test_a_spec_changed_after_freezing_fails_the_gate(figure_toolkit) -> None:
    toolkit = figure_toolkit(GOOD, spec=True)
    toolkit.pack.spec_path.write_text("{}", encoding="utf-8")
    verdict = toolkit.verdict()
    assert verdict.passed is False
    assert any("changed after it was frozen" in f["message"] for f in verdict.findings)


def test_scene_and_report_are_stored_with_each_revision(figure_toolkit) -> None:
    toolkit = figure_toolkit(GOOD)
    revision = toolkit.execute_tool("render", {}).data["revision"]
    directory = toolkit.history.directory(revision)
    assert (directory / "report.json").exists() and (directory / "scene.json").exists()
    assert toolkit.history.get(revision).summary["counts"]["error"] == 0
    assert toolkit.history.get(revision).summary["browser"]["name"]


@pytest.mark.parametrize(
    "source", ["<svg><g></svg>", "<html><body/></html>"], ids=["xml", "root"]
)
def test_parse_errors_reach_the_agent(figure_toolkit, source: str) -> None:
    toolkit = figure_toolkit(GOOD)
    toolkit.execute_tool("write_text_file", {"path": "figure.svg", "content": source})
    result = toolkit.execute_tool("render", {})
    assert result.data["error"]["code"] == "parse_error"
    assert toolkit.verdict().passed is False


class _CrashingRenderer(Renderer):
    """A browser that fails on every page; it never starts one."""

    def render_svg(self, svg_text: str, **kwargs: object) -> RenderOutput:
        return RenderOutput(error="TargetClosedError: page crashed")


def test_render_errors_are_told_apart_from_parse_errors(figure_toolkit) -> None:
    crashing = _CrashingRenderer()
    try:
        toolkit = figure_toolkit(GOOD, renderer=crashing)
        result = toolkit.execute_tool("render", {})
        assert result.data["error"]["code"] == "render_error"
        assert "scene" not in result.data
        assert toolkit.verdict().passed is False
    finally:
        crashing.close()


def test_unchanged_render_is_reused(figure_toolkit) -> None:
    toolkit = figure_toolkit(GOOD)
    first = toolkit.execute_tool("render", {})
    again = toolkit.execute_tool("render", {})
    assert again.data["revision"] == first.data["revision"]
    assert "unchanged" in again.data["note"]
    assert len(again.images) == 2


def test_each_session_starts_from_a_baseline_revision(
    figure_toolkit, make_pack
) -> None:
    pack = make_pack()
    first = figure_toolkit(GOOD, pack=pack)
    assert first.baseline == 0
    first.close()
    # A source that changed between sessions becomes the next session's baseline.
    second = figure_toolkit(GOOD.replace("Decoder", "Generator"), pack=pack)
    assert second.baseline == 1
    assert [r.action for r in second.history.all()] == ["baseline", "baseline"]
    second.close()
    assert figure_toolkit(pack=pack).baseline == 1


def test_restore_and_diff(figure_toolkit) -> None:
    toolkit = figure_toolkit(GOOD)
    base = toolkit.execute_tool("render", {}).data["revision"]
    toolkit.execute_tool(
        "write_text_file",
        {"path": "figure.svg", "content": GOOD.replace("Encoder", "Tokenizer")},
    )
    toolkit.execute_tool("render", {})
    diff = toolkit.execute_tool("diff_revisions", {"base": base}).data
    assert diff["changed"] == {"node-a": ["label", "texts"]}
    # Without a base, the diff starts from the session's baseline revision.
    assert base == toolkit.baseline
    assert toolkit.execute_tool("diff_revisions", {}).data == diff
    restored = toolkit.execute_tool("restore_revision", {"revision": base})
    assert restored.data["restored_from"] == base
    assert "Encoder" in toolkit.pack.read_source()


# ---------------------------------------------------------------------------
# What pi's hooks call
# ---------------------------------------------------------------------------


def test_edits_with_the_agents_own_tools_are_recorded_once(figure_toolkit) -> None:
    toolkit = figure_toolkit(GOOD, spec=True)
    toolkit.pack.source_path.write_text(
        GOOD.replace('x="390"', 'x="100"'), encoding="utf-8"
    )
    feedback = toolkit.after_edit(toolkit.pack.source_path)
    assert feedback is not None and "error" in feedback
    latest = toolkit.history.latest()
    assert latest.action == "edit" and "render.png" in latest.files
    # The same state is not recorded twice, and other files are not recorded.
    assert toolkit.after_edit(toolkit.pack.source_path) is None
    assert toolkit.after_edit(toolkit.pack.root / "notes" / "plan.md") is None
    # A relative path means the pack's file.
    toolkit.pack.write_source(GOOD)
    assert toolkit.after_edit(toolkit.pack.source_path.relative_to(toolkit.pack.root))


def test_the_agent_may_not_write_inputs_harness_state_or_the_frozen_spec(
    figure_toolkit,
) -> None:
    toolkit = figure_toolkit(GOOD, spec=True)
    pack = toolkit.pack
    assert toolkit.guard_edit(pack.source_path) is None
    assert toolkit.guard_edit(pack.notes_dir / "plan.md") is None
    for path in (
        pack.spec_path,
        pack.input_dir / "idea.md",
        pack.state_dir / "x",
        pack.meta_path,
    ):
        assert "read-only" in toolkit.guard_edit(path)
    assert "outside" in toolkit.guard_edit(pack.root.parent / "elsewhere.svg")
    assert toolkit.guard_read(pack.extracted_dir / "paper.md") is None
    assert "outside" in toolkit.guard_read(pack.root.parent / "original.pdf")


def test_stopping_is_refused_while_the_gate_fails_then_allowed(figure_toolkit) -> None:
    toolkit = figure_toolkit(GOOD.replace('x="390"', 'x="100"'), spec=True)
    for refusal in range(1, MAX_GATE_REFUSALS + 1):
        message = toolkit.before_stop()
        assert (
            message is not None
            and f"refusal {refusal} of {MAX_GATE_REFUSALS}" in message
        )
    assert toolkit.before_stop() is None
    # A finish after the refusals are spent is accepted with the failing verdict.
    accepted = toolkit.execute_tool(
        "finish", {"status": "stuck", "summary": "could not fix"}
    )
    assert accepted.data["verdict"]["passed"] is False


def test_an_accepted_finish_lets_the_agent_stop(figure_toolkit) -> None:
    toolkit = figure_toolkit(GOOD, spec=True)
    assert toolkit.execute_tool("finish", {"status": "success", "summary": "ok"}).data[
        "_finish"
    ]
    assert toolkit.before_stop() is None
    assert toolkit.gate_refusals == 0


# ---------------------------------------------------------------------------
# Semantic operations
# ---------------------------------------------------------------------------


def test_set_attributes_edits_by_id_and_keeps_identity(figure_toolkit) -> None:
    toolkit = figure_toolkit(GOOD)
    changed = toolkit.execute_tool(
        "set_attributes", {"id": "node-a", "attributes": {"opacity": "0.5"}}
    )
    assert not changed.is_error and 'opacity="0.5"' in toolkit.pack.read_source()
    protected = toolkit.execute_tool(
        "set_attributes", {"id": "node-a", "attributes": {"id": "x"}}
    )
    assert protected.data["error"]["code"] == "protected_attribute"
    unknown = toolkit.execute_tool("set_attributes", {"id": "ghost", "attributes": {}})
    assert unknown.is_error


def test_draw_arrow_snaps_the_ends_and_sizes_the_head(figure_toolkit) -> None:
    toolkit = figure_toolkit(GOOD)
    result = toolkit.execute_tool(
        "draw_arrow",
        {
            "id": "edge-note",
            "source": "node-a",
            "target": "node-b",
            "points": [[100, 115], [500, 115]],
            "width": 3.0,
        },
    )
    assert not result.is_error, result.data
    # The ends sit on the frames; the head is five line widths long and wide.
    assert result.data["points"] == [[170.0, 115.0], [390.0, 115.0]]
    assert result.data["head"] == [15.0, 15.0]
    source = toolkit.pack.read_source()
    group = source.split('id="edge-note"', 1)[1].split("</g>", 1)[0]
    assert 'ph-role="extra-edge"' in group
    assert 'ph-from="node-a"' in group and 'ph-to="node-b"' in group
    assert 'marker-end="url(#ph-arrow)"' in group
    assert 'markerWidth="15"' in source and 'markerHeight="15"' in source


def test_draw_arrow_does_not_shadow_an_existing_marker(figure_toolkit) -> None:
    source = GOOD.replace(
        ">",
        '><defs><marker id="ph-arrow" markerWidth="4" markerHeight="4"></marker></defs>',
        1,
    )
    toolkit = figure_toolkit(source)
    result = toolkit.execute_tool(
        "draw_arrow", {"id": "edge-note", "source": "node-a", "target": "node-b"}
    )
    assert not result.is_error, result.data
    assert result.data["marker"] == "url(#ph-arrow-2)"
    assert toolkit.pack.read_source().count('id="ph-arrow"') == 1


def test_draw_arrow_rejects_a_non_edge_and_a_bad_route(figure_toolkit) -> None:
    toolkit = figure_toolkit(GOOD)
    wrong = toolkit.execute_tool(
        "draw_arrow", {"id": "node-a", "source": "node-a", "target": "node-b"}
    )
    assert wrong.data["error"]["code"] == "not_an_edge"
    short = toolkit.execute_tool(
        "draw_arrow",
        {
            "id": "edge-note",
            "source": "node-a",
            "target": "node-b",
            "points": [[100, 115]],
        },
    )
    assert short.data["error"]["code"] == "bad_arrow"


def test_hidden_labels_cover_the_spec_without_visible_text(figure_toolkit) -> None:
    # A node may show an icon instead of its name; ph-label carries the label.
    icon_only = GOOD.replace(
        '<g id="node-b" ph-role="node">',
        '<g id="node-b" ph-role="node" ph-label="Decoder">',
    ).replace(">Decoder</text>", ">→</text>")
    assert figure_toolkit(icon_only, spec=True).verdict().passed


def test_relations_may_connect_groups(figure_toolkit) -> None:
    grouped = svg_doc(
        '<g id="group-x" ph-role="group"><rect x="5" y="5" width="300" height="220"/>'
        + node("node-a", 20, 30, 260, 180, "Encoder")
        + "</g>"
        + node("node-b", 390, 10, 160, 210, "Decoder")
        + edge("edge-x-b", "group-x", "node-b", "M 305 115 L 390 115"),
        width=560,
        height=230,
    )
    spec = spec_data(
        components=[
            {"id": "node-a", "label": "Encoder", "ref": "s1"},
            {"id": "node-b", "label": "Decoder", "ref": "s1"},
        ],
        relations=[{"source": "group-x", "target": "node-b", "ref": "s1"}],
        groups=[{"id": "group-x", "label": "Stage", "ref": "s1"}],
    )
    verdict = figure_toolkit(grouped, spec=spec).verdict()
    assert verdict.passed, verdict.findings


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

