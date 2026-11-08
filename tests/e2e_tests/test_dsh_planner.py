"""DeepSeek Harness end to end: the real bundled dsh runtime with a scripted model.

The model is a local Cordis plugin (``tests/fixtures/dsh_scripted_model.mjs``),
so the test needs no network or credentials. It checks that dsh discovers the
harness tools over MCP, that tool calls reach the toolkit, that the harness's
domain instructions reach the model's system prompt, and that the run record
reports the environment verdict. Requires the ``dsh`` extra; skipped otherwise.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from paperharness.canvas.render import NullRenderer
from paperharness.planner.base import build_planner, mcp_tool_name
from paperharness.session.runner import prepare_workspace, run_session
from paperharness.tasks import RunConfig, get_task_spec
from paperharness.tools.profile import get_profile
from tests.unit_tests.helpers import TOY_PAPER, UnsetArgs, edge, node, svg_doc

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "dsh_scripted_model.mjs"
FIGURE = svg_doc(
    node("node-a", 40, 150, 160, 80, "Encoder")
    + node("node-b", 400, 150, 160, 80, "Decoder")
    + edge("edge-a-b", "node-a", "node-b", "M 200 190 L 400 190")
)


def _run(
    tmp_path: Path, profile: str, responses: list[dict]
) -> tuple[dict, list[dict]]:
    pytest.importorskip("deepseek_harness")
    requests = tmp_path / "requests.jsonl"
    patch = tmp_path / "model.patch.yml"
    patch.write_text(
        json.dumps(
            [
                {
                    "insert": [
                        {
                            "id": "paperharness-scripted-model",
                            "name": str(FIXTURE),
                            "config": {
                                "responses": responses,
                                "requestsPath": str(requests),
                            },
                        }
                    ]
                }
            ]
        )  # fmt: skip
    )
    spec = get_task_spec("figure")
    options = spec.parse_options(UnsetArgs(), {})
    workspace, paper = prepare_workspace(
        spec, tmp_path / "ws", options=options, paper_file=TOY_PAPER
    )
    run_dir = tmp_path / "run"
    config = RunConfig(
        task="figure", mode="generate", run_tag="dsh-e2e", run_dir=run_dir,
        profile=get_profile(profile), options=options, paper=paper,
    )  # fmt: skip
    planner = build_planner(
        "dsh",
        cwd=workspace.root,
        run_dir=run_dir,
        model="scripted",
        timeout_s=180,
        direct_writes=config.profile.direct_writes,
        run_tag="dsh-e2e",
        options={
            "dsh_home": str(tmp_path / "dsh-home"),
            "provider": "paperharness-scripted",
            "patch": str(patch),
        },
    )
    record = run_session(
        spec=spec, workspace=workspace, config=config, planner=planner,
        renderer=NullRenderer(), max_turns=20,
    )  # fmt: skip
    sent = [
        json.loads(line) for line in requests.read_text().splitlines() if line.strip()
    ]
    return record.to_dict(), sent


def test_dsh_drives_harness_tools_over_mcp(tmp_path: Path) -> None:
    record, sent = _run(tmp_path, "inspect", [
        {"calls": [{"name": mcp_tool_name("write_text_file"),
                    "arguments": {"path": "figure.svg", "content": FIGURE}}]},
        {"calls": [{"name": mcp_tool_name("render"), "arguments": {"note": "draft"}}]},
        {"calls": [{"name": mcp_tool_name("finish"),
                    "arguments": {"status": "success", "summary": "drew it"}}]},
        {"text": "Done."},
    ])  # fmt: skip
    assert record["agent_error"] is None, record["agent_error"]
    assert record["agent_finish"]["status"] == "success"
    assert record["verdict"]["passed"] is True
    assert record["tool_calls"] == {"write_text_file": 1, "render": 1, "finish": 1}
    assert record["planner_stats"]["backend"] == "deepseek_harness"
    first_request = json.dumps(sent[0])
    # Domain instructions arrive through MCP server instructions in the system prompt.
    assert "scientific-figure engineer" in first_request
    assert mcp_tool_name("render") in first_request


def test_ops_only_removes_native_write_tools(tmp_path: Path) -> None:
    record, sent = _run(tmp_path, "ops_only", [
        {"calls": [{"name": mcp_tool_name("finish"),
                    "arguments": {"status": "failure", "summary": "nothing to do"}}]},
        {"text": "Stopped."},
    ])  # fmt: skip
    assert record["agent_error"] is None, record["agent_error"]
    advertised = {tool["name"] for tool in sent[0]["tools"]}
    assert mcp_tool_name("set_text") in advertised
    assert mcp_tool_name("write_text_file") not in advertised
    assert not advertised & {
        "bash",
        "write",
        "edit",
        "multi_edit",
        "spawn_agent",
        "jobs",
    }
