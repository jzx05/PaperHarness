"""Figure toolkit: revisions, feedback, semantic operations, and the offline CLI run."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from paperharness.canvas.render import NullRenderer, RenderOutput
from paperharness.cli.main import main
from tests.unit_tests.helpers import DEMO_DIR, TOY_PAPER, edge, node, svg_doc

GOOD = svg_doc(
    node("node-a", 40, 150, 160, 80, "Encoder")
    + node("node-b", 400, 150, 160, 80, "Decoder")
    + edge("edge-a-b", "node-a", "node-b", "M 200 190 L 400 190"),
    width=800,
    height=400,
)


def test_render_returns_scene_and_findings(figure_toolkit) -> None:
    toolkit = figure_toolkit(GOOD)
    assert {"inspect_objects", "diff_revisions", "view_revision"} <= set(
        toolkit.tool_names()
    )
    observation = toolkit.execute_tool("render", {"note": "x"})
    assert observation.data["rendered"] is True
    assert observation.data["report"]["passed"] is True
    assert observation.data["scene"]["objects_by_role"] == {"node": 2, "edge": 1}


def test_verdict_fails_on_a_broken_figure(figure_toolkit) -> None:
    broken = GOOD.replace('x="400"', 'x="100"')
    assert figure_toolkit(broken).verdict().passed is False


def test_scene_and_report_are_stored_with_each_revision(figure_toolkit) -> None:
    toolkit = figure_toolkit(GOOD)
    revision = toolkit.execute_tool("render", {}).data["revision"]
    directory = toolkit.history.directory(revision)
    assert (directory / "report.json").exists() and (directory / "scene.json").exists()
    assert toolkit.history.get(revision).summary["counts"]["error"] == 0


def test_operations_and_file_writes_are_both_available(
    figure_toolkit, tmp_path: Path
) -> None:
    toolkit = figure_toolkit(GOOD)
    assert {"write_text_file", "set_text", "connect"} <= set(toolkit.tool_names())
    from paperharness.planner.base import build_planner

    planner = build_planner("claude_code", cwd=tmp_path, run_dir=tmp_path)
    assert planner._builtin_tools == ["Read", "Write", "Edit", "Glob", "Grep"]
    codex = build_planner("codex", cwd=tmp_path, run_dir=tmp_path)
    assert codex._sandbox == "workspace_write"


@pytest.mark.parametrize(
    "source", ["<svg><g></svg>", "<html><body/></html>"], ids=["xml", "root"]
)
def test_parse_errors_reach_the_agent(figure_toolkit, source: str) -> None:
    toolkit = figure_toolkit(GOOD)
    toolkit.execute_tool("write_text_file", {"path": "figure.svg", "content": source})
    result = toolkit.execute_tool("render", {})
    assert result.data["error"]["code"] == "parse_error"
    assert toolkit.verdict().passed is False


class _CrashingRenderer(NullRenderer):
    """A browser that fails on every page."""

    name = "crashing"

    def render_svg(self, svg_text: str, **kwargs: object) -> RenderOutput:
        return RenderOutput(backend=self.name, error="TargetClosedError: page crashed")


def test_render_errors_are_told_apart_from_parse_errors(figure_toolkit) -> None:
    toolkit = figure_toolkit(GOOD, renderer=_CrashingRenderer())
    result = toolkit.execute_tool("render", {})
    assert result.data["error"]["code"] == "render_error"
    # The source still parsed, so the agent keeps the scene and the findings.
    assert result.data["scene"]["objects_by_role"] == {"node": 2, "edge": 1}
    assert toolkit.verdict().passed is False


def test_unchanged_render_is_reused(figure_toolkit) -> None:
    toolkit = figure_toolkit(GOOD)
    first = toolkit.execute_tool("render", {})
    again = toolkit.execute_tool("render", {})
    assert again.data["revision"] == first.data["revision"]
    assert "unchanged" in again.data["note"]


def test_each_session_starts_from_a_baseline_revision(figure_toolkit) -> None:
    first = figure_toolkit(GOOD)
    assert first.baseline == 0
    first.close()
    # A source that changed between sessions becomes the next session's baseline.
    second = figure_toolkit(GOOD.replace("Decoder", "Generator"))
    assert second.baseline == 1
    assert [r.action for r in second.history.all()] == ["baseline", "baseline"]
    second.close()
    assert figure_toolkit().baseline == 1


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
    assert "Encoder" in toolkit.workspace.read_source()


def test_semantic_ops_edit_by_id(figure_toolkit) -> None:
    toolkit = figure_toolkit(GOOD)
    added = toolkit.execute_tool(
        "add_node",
        {
            "id": "node-c",
            "label": "Critic",
            "x": 400,
            "y": 300,
            "width": 160,
            "height": 60,
        },
    )
    assert added.data["added"] == ["node-c"]
    connected = toolkit.execute_tool(
        "connect", {"id": "edge-b-c", "source": "node-b", "target": "node-c"}
    )
    assert connected.data["report"]["passed"] is True, connected.data["report"]
    toolkit.execute_tool("set_text", {"id": "node-a", "text": "Image\nEncoder"})
    assert "<tspan" in toolkit.workspace.read_source()
    deleted = toolkit.execute_tool("delete_objects", {"ids": ["node-b"]})
    assert set(deleted.data["removed"]) == {"node-b", "edge-a-b", "edge-b-c"}
    assert (
        toolkit.execute_tool(
            "set_attributes", {"id": "node-a", "attributes": {"id": "x"}}
        ).data["error"]["code"]
        == "protected_attribute"
    )
    assert (
        toolkit.execute_tool("move_objects", {"ids": ["ghost"], "dx": 1, "dy": 1}).data[
            "error"
        ]["code"]
        == "unknown_id"
    )


@pytest.mark.parametrize("folder", ["plain", "科研 项目"])
def test_offline_cli_run(tmp_path: Path, folder: str) -> None:
    # Non-ASCII paths with spaces are the norm on the user's machine.
    workspace, run_dir = tmp_path / folder / "ws", tmp_path / folder / "run"
    status = main([
        "--log-level", "WARNING", "run", "--task", "figure", "--workspace", str(workspace),
        "--paper", str(TOY_PAPER), "--planner", "scripted", "--script", str(DEMO_DIR / "script.json"),
        "--renderer", "null", "--run-dir", str(run_dir),
    ])  # fmt: skip
    assert status == 0
    record = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
    assert re.fullmatch(r"figure-\d{8}-\d{6}", record["run_tag"])
    assert record["agent_finish"]["status"] == "success"
    assert record["verdict"]["passed"] is True
    # The baseline (template) is recorded before the session; the agent's two renders follow.
    assert record["revisions"]["baseline"] == 0
    assert record["revisions"]["created"] == 2
    assert (run_dir / "trace.jsonl").read_text(encoding="utf-8").count("\n") == 7
    assert "paper_outline" in (run_dir / "system_prompt.md").read_text(
        encoding="utf-8"
    ) + (run_dir / "tools.json").read_text(encoding="utf-8")
