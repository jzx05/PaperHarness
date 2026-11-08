"""Planner registry, backend options, and the harness-enforced tool budget."""

from __future__ import annotations

from pathlib import Path

import pytest

from paperharness.planner.base import build_planner
from paperharness.planner.deepseek_harness import (
    WRITE_CAPABLE_ROWS,
    DeepSeekHarnessPlanner,
    mcp_patch_rows,
)
from paperharness.planner.registry import (
    BUILTIN_PLANNERS,
    available_planners,
    parse_planner_options,
    resolve_planner_class,
)
from paperharness.planner.runtime import add_usage, jsonable
from tests.unit_tests.helpers import node, svg_doc


def test_builtin_planners_resolve_without_their_sdks() -> None:
    assert {"scripted", "claude_code", "codex", "dsh"} <= set(available_planners())
    for name in BUILTIN_PLANNERS:
        assert hasattr(resolve_planner_class(name), "from_context")
    with pytest.raises(ValueError, match="unknown planner"):
        resolve_planner_class("nope")


def test_planner_options_are_parsed_and_validated(tmp_path: Path) -> None:
    assert parse_planner_options(["a=1", "b=x=y"]) == {"a": "1", "b": "x=y"}
    with pytest.raises(ValueError, match="KEY=VALUE"):
        parse_planner_options(["novalue"])
    with pytest.raises(ValueError, match="unknown planner options"):
        build_planner("codex", cwd=tmp_path, run_dir=tmp_path, options={"bogus": "1"})
    with pytest.raises(ValueError, match="allow-bash"):
        build_planner(
            "claude_code",
            cwd=tmp_path,
            run_dir=tmp_path,
            allow_bash=True,
            direct_writes=False,
        )


def test_dsh_options_and_harness_config(tmp_path: Path) -> None:
    planner = build_planner(
        "dsh",
        cwd=tmp_path,
        run_dir=tmp_path / "run",
        model="deepseek-v4-pro",
        effort="max",
        run_tag="t1",
        options={
            "dsh_home": str(tmp_path / "home"),
            "max_tokens": "4096",
            "provider": "p",
        },
    )
    assert isinstance(planner, DeepSeekHarnessPlanner)
    config = planner.harness_config(tmp_path / "x.patch.yml")
    assert config["dsh_home"] == str(tmp_path / "home")
    assert config["model"] == "deepseek-v4-pro"
    assert config["reasoning_effort"] == "max"
    assert config["max_tokens"] == 4096
    assert config["provider"] == "p"
    assert config["patches"][0].endswith("x.patch.yml")
    assert "127.0.0.1" in config["env"]["NO_PROXY"]
    defaults = build_planner("dsh", cwd=tmp_path, run_dir=tmp_path).harness_config(
        tmp_path / "p"
    )
    assert "model" not in defaults and "max_tokens" not in defaults
    with pytest.raises(ValueError, match="system_prompt"):
        build_planner(
            "dsh", cwd=tmp_path, run_dir=tmp_path, options={"system_prompt": "x"}
        )


def test_dsh_patch_mounts_mcp_and_locks_writes() -> None:
    rows = mcp_patch_rows(
        "http://127.0.0.1:9/mcp", tool_timeout_s=30, direct_writes=True
    )
    client = rows[0]["insert"][0]
    assert client["name"] == "@deepseek-ai/dsh-mcp-client"
    assert client["config"]["url"] == "http://127.0.0.1:9/mcp"
    assert client["config"]["failOnStartupError"] is True
    assert client["config"]["toolCallTimeoutMs"] == 30_000
    assert len(rows) == 1
    locked = mcp_patch_rows("http://x", tool_timeout_s=1, direct_writes=False)
    assert {row["id"] for row in locked[1:]} == set(WRITE_CAPABLE_ROWS)
    assert all(row["disabled"] is True for row in locked[1:])


def test_tool_budget_applies_to_every_agent(figure_toolkit) -> None:
    toolkit = figure_toolkit(
        svg_doc(node("node-a", 10, 10, 100, 50, "A")), profile="code"
    )
    toolkit.tool_budget = 2
    assert "error" not in toolkit.execute_tool("list_dir", {}).data
    assert "error" not in toolkit.execute_tool("render", {}).data
    blocked = toolkit.execute_tool("list_dir", {})
    assert blocked.data["error"]["code"] == "budget_exhausted"
    assert toolkit.execute_tool("finish", {"status": "failure", "summary": "out"}).data[
        "_finish"
    ]


def test_runtime_helpers() -> None:
    totals: dict[str, int] = {}
    add_usage(
        totals,
        {
            "usage": {"input_tokens": 3, "flag": True},
            "nested": [{"usage": {"input_tokens": 2}}],
        },
    )
    assert totals == {"input_tokens": 5}
    assert jsonable({"a": (1, "x" * 5)}, limit=3) == {"a": [1, "xxx...[truncated]"]}
