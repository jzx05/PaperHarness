"""Figure toolkit: revisions, feedback, the gate, the hook entry points, and semantic operations."""

from __future__ import annotations

import pytest

from paperharness.canvas.render import Renderer, RenderOutput
from paperharness.tools.toolkit import MAX_GATE_REFUSALS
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
        "legibility",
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
# What Claude Code's hooks call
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


def test_semantic_ops_edit_by_id(figure_toolkit) -> None:
    toolkit = figure_toolkit(svg_doc(
        node("node-a", 10, 10, 160, 150, "Encoder") + node("node-b", 390, 10, 160, 150, "Decoder")
        + edge("edge-a-b", "node-a", "node-b", "M 170 85 L 390 85"),
        width=560, height=380,
    ))  # fmt: skip
    added = toolkit.execute_tool(
        "add_node",
        {
            "id": "node-c",
            "label": "Critic",
            "x": 390,
            "y": 250,
            "width": 160,
            "height": 120,
        },
    )
    assert added.data["added"] == ["node-c"]
    # ``connect`` attaches the arrow to the measured frames, so it passes.
    connected = toolkit.execute_tool(
        "connect", {"id": "edge-b-c", "source": "node-b", "target": "node-c"}
    )
    assert connected.data["report"]["passed"] is True, connected.data["report"]
    toolkit.execute_tool("set_text", {"id": "node-a", "text": "Image\nEncoder"})
    assert "<tspan" in toolkit.pack.read_source()
    deleted = toolkit.execute_tool("delete_objects", {"ids": ["node-b"]})
    assert set(deleted.data["removed"]) == {"node-b", "edge-a-b", "edge-b-c"}
    protected = toolkit.execute_tool(
        "set_attributes", {"id": "node-a", "attributes": {"id": "x"}}
    )
    assert protected.data["error"]["code"] == "protected_attribute"
    unknown = toolkit.execute_tool("move_objects", {"ids": ["ghost"], "dx": 1, "dy": 1})
    assert unknown.data["error"]["code"] == "unknown_id"


def test_hidden_labels_cover_the_spec_without_visible_text(figure_toolkit) -> None:
    # A node may show an icon instead of its name; data-ph-label carries the label.
    icon_only = GOOD.replace(
        '<g id="node-b" data-ph-role="node">',
        '<g id="node-b" data-ph-role="node" data-ph-label="Decoder">',
    ).replace(">Decoder</text>", ">→</text>")
    assert figure_toolkit(icon_only, spec=True).verdict().passed


def test_relations_may_connect_groups(figure_toolkit) -> None:
    grouped = svg_doc(
        '<g id="group-x" data-ph-role="group"><rect x="5" y="5" width="300" height="220"/>'
        + node("node-a", 20, 30, 260, 180, "Encoder")
        + "</g>"
        + node("node-b", 390, 10, 160, 210, "Decoder")
        + edge("edge-x-b", "group-x", "node-b", "M 305 115 L 390 115"),
        width=560,
        height=230,
    )
    spec = spec_data(
        components=[
            {"id": "node-a", "label": "Encoder", "group": "group-x", "ref": "s1"},
            {"id": "node-b", "label": "Decoder", "ref": "s1"},
        ],
        relations=[{"source": "group-x", "target": "node-b", "ref": "s1"}],
        groups=[{"id": "group-x", "label": "Stage", "ref": "s1"}],
    )
    verdict = figure_toolkit(grouped, spec=spec).verdict()
    assert verdict.passed, verdict.findings
