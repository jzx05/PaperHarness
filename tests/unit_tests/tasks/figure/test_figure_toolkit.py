"""Figure toolkit: revisions, profiles, manual edits, rounds, and the offline CLI run."""

from __future__ import annotations

import json
from pathlib import Path

from paperharness.cli.main import main
from tests.unit_tests.helpers import DEMO_DIR, TOY_PAPER, edge, node, svg_doc

GOOD = svg_doc(
    node("node-a", 40, 150, 160, 80, "Encoder")
    + node("node-b", 400, 150, 160, 80, "Decoder")
    + edge("edge-a-b", "node-a", "node-b", "M 200 190 L 400 190"),
    width=800,
    height=400,
)


def test_profiles_control_tools_and_observations(figure_toolkit) -> None:
    code = figure_toolkit(GOOD, profile="code")
    assert {"render", "restore_revision"} <= set(code.tool_names())
    assert "inspect_objects" not in code.tool_names()
    observation = code.execute_tool("render", {})
    assert observation.data["rendered"] is True
    assert "report" not in observation.data
    code.close()

    ops = figure_toolkit(GOOD, profile="ops")
    assert {"inspect_objects", "diff_revisions", "add_node", "connect"} <= set(
        ops.tool_names()
    )
    observation = ops.execute_tool("render", {"note": "x"})
    assert observation.data["report"]["passed"] is True
    assert observation.data["scene"]["objects_by_role"] == {"node": 2, "edge": 1}


def test_verdict_is_profile_independent(figure_toolkit) -> None:
    broken = GOOD.replace('x="400"', 'x="100"')
    for profile in ("code", "inspect"):
        toolkit = figure_toolkit(broken, profile=profile)
        assert toolkit.verdict().passed is False
        toolkit.close()


def test_hidden_feedback_stays_off_disk_until_the_session_ends(figure_toolkit) -> None:
    toolkit = figure_toolkit(GOOD, profile="code")
    revision = toolkit.execute_tool("render", {}).data["revision"]
    stored = toolkit.history.get(revision)
    directory = toolkit.history.directory(revision)
    assert (
        not (directory / "report.json").exists()
        and not (directory / "scene.json").exists()
    )
    assert "counts" not in stored.summary
    assert toolkit.verdict().passed is True
    toolkit.close()
    assert (directory / "report.json").exists()
    assert toolkit.history.get(revision).summary["counts"]["error"] == 0


def test_ops_only_removes_direct_writes(figure_toolkit, tmp_path: Path) -> None:
    toolkit = figure_toolkit(GOOD, profile="ops_only")
    assert "write_text_file" not in toolkit.tool_names()
    assert "set_text" in toolkit.tool_names()
    from paperharness.planner.base import build_planner

    planner = build_planner(
        "claude_code", cwd=tmp_path, run_dir=tmp_path, direct_writes=False
    )
    assert planner._builtin_tools == ["Read", "Glob", "Grep"]
    codex = build_planner("codex", cwd=tmp_path, run_dir=tmp_path, direct_writes=False)
    assert codex._sandbox == "read_only"


def test_parse_errors_reach_the_agent(figure_toolkit) -> None:
    toolkit = figure_toolkit(GOOD, profile="code")
    toolkit.execute_tool(
        "write_text_file", {"path": "figure.svg", "content": "<svg><g></svg>"}
    )
    result = toolkit.execute_tool("render", {})
    assert result.data["error"]["code"] == "parse_error"
    assert toolkit.verdict().passed is False


def test_manual_edits_become_revisions_and_unchanged_render_is_reused(
    figure_toolkit,
) -> None:
    toolkit = figure_toolkit(GOOD)
    first = toolkit.execute_tool("render", {})
    again = toolkit.execute_tool("render", {})
    assert again.data["revision"] == first.data["revision"]
    assert "unchanged" in again.data["note"]
    toolkit.workspace.write_source(GOOD.replace("Decoder", "Generator"))
    toolkit.begin_round("rename the decoder")
    latest = toolkit.history.latest()
    assert latest.action == "manual_edit"
    assert toolkit.round_baseline == latest.index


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
    restored = toolkit.execute_tool("restore_revision", {"revision": base})
    assert restored.data["restored_from"] == base
    assert "Encoder" in toolkit.workspace.read_source()


def test_semantic_ops_edit_by_id(figure_toolkit) -> None:
    toolkit = figure_toolkit(GOOD, profile="ops")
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


def test_offline_cli_run_and_edit(tmp_path: Path) -> None:
    workspace, run_dir = tmp_path / "ws", tmp_path / "run"
    status = main([
        "--log-level", "WARNING", "run", "--task", "figure", "--workspace", str(workspace),
        "--paper", str(TOY_PAPER), "--planner", "scripted", "--script", str(DEMO_DIR / "script.json"),
        "--renderer", "null", "--run-dir", str(run_dir),
    ])  # fmt: skip
    assert status == 0
    record = json.loads((run_dir / "result.json").read_text())
    assert record["agent_finish"]["status"] == "success"
    assert record["verdict"]["passed"] is True
    # The baseline (template) is recorded before the session; the agent's two renders follow.
    assert record["revisions"]["session_baseline"] == 0
    assert record["revisions"]["created"] == 2
    assert (run_dir / "trace.jsonl").read_text().count("\n") == 7
    assert (
        "paper_outline"
        in (run_dir / "system_prompt.md").read_text()
        + (run_dir / "tools.json").read_text()
    )

    script = tmp_path / "edit.json"
    script.write_text(json.dumps({"steps": [
        {"tool": "set_text", "args": {"id": "node-critic", "text": "Scorer"}},
        {"tool": "finish", "args": {"status": "success", "summary": "renamed critic"}},
    ]}))  # fmt: skip
    edit_dir = tmp_path / "edit"
    status = main([
        "--log-level", "WARNING", "run", "--workspace", str(workspace), "--planner", "scripted",
        "--script", str(script), "--renderer", "null", "--profile", "ops", "--run-dir", str(edit_dir),
        "--instruction", "Rename the critic to Scorer", "--edit-target", "node-critic",
    ])  # fmt: skip
    assert status == 0
    edit = json.loads((edit_dir / "result.json").read_text())
    assert edit["mode"] == "edit"
    session_edit = edit["metrics"]["session_edit"]
    # Only the renamed node changed; its enclosing group is not counted as changed.
    assert session_edit["changed"] == {"node-critic": ["label", "texts"]}
    assert session_edit["off_target_changes"] == []
    assert session_edit["preservation"] == 1.0
