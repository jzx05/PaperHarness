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

from paperharness.figure.pipeline import create_pack, figure_toolkit
from paperharness.figure.spec import FigureSpec
from paperharness.pack import FigureOptions
from paperharness.planner.base import build_planner, mcp_tool_name
from paperharness.session.runner import run_session
from tests.unit_tests.helpers import GOOD, TOY_PAPER, spec_data

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "dsh_scripted_model.mjs"


def _run(tmp_path: Path, renderer, responses: list[dict]) -> tuple[dict, list[dict]]:
    pytest.importorskip("deepseek_harness")
    requests = tmp_path / "requests.jsonl"
    patch = tmp_path / "model.patch.yml"
    rows = [
        {
            "insert": [
                {
                    "id": "paperharness-scripted-model",
                    "name": str(FIXTURE),
                    "config": {"responses": responses, "requestsPath": str(requests)},
                }
            ]
        }
    ]
    patch.write_text(json.dumps(rows), encoding="utf-8")
    pack = create_pack(TOY_PAPER, options=FigureOptions(), root=tmp_path / "pack")
    pack.spec_path.write_text(json.dumps(spec_data()), encoding="utf-8")
    pack.freeze_spec(by="user")
    run_dir = pack.new_run_dir("draw")
    toolkit = figure_toolkit(
        pack,
        FigureSpec.model_validate(spec_data()),
        renderer,
        trace_path=run_dir / "trace.jsonl",
    )
    planner = build_planner(
        "dsh",
        cwd=pack.root,
        run_dir=run_dir,
        model="scripted",
        options={
            "dsh_home": str(tmp_path / "dsh-home"),
            "provider": "paperharness-scripted",
            "patch": str(patch),
        },
    )
    try:
        record = run_session(
            phase="draw", workdir=pack.root, history=pack.history, run_dir=run_dir, toolkit=toolkit, planner=planner,
            system_prompt="You are a scientific-figure engineer.", user_message="Draw.",
            model="scripted",
        )  # fmt: skip
    finally:
        toolkit.close()
    lines = requests.read_text(encoding="utf-8").splitlines()
    sent = [json.loads(line) for line in lines if line.strip()]
    return record.to_dict(), sent


def test_dsh_drives_harness_tools_over_mcp(tmp_path: Path, renderer) -> None:
    record, sent = _run(tmp_path, renderer, [
        {"calls": [{"name": mcp_tool_name("write_text_file"),
                    "arguments": {"path": "figure.svg", "content": GOOD}}]},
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


def test_semantic_operations_are_advertised(tmp_path: Path, renderer) -> None:
    record, sent = _run(tmp_path, renderer, [
        {"calls": [{"name": mcp_tool_name("write_text_file"),
                    "arguments": {"path": "figure.svg", "content": GOOD}}]},
        {"calls": [{"name": mcp_tool_name("finish"),
                    "arguments": {"status": "failure", "summary": "nothing to do"}}]},
        {"text": "Stopped."},
    ])  # fmt: skip
    assert record["agent_error"] is None, record["agent_error"]
    advertised = {tool["name"] for tool in sent[0]["tools"]}
    assert mcp_tool_name("set_attributes") in advertised
    assert mcp_tool_name("write_text_file") in advertised
