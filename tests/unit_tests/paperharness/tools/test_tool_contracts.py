"""Tool declaration and toolkit dispatch contracts."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field

from paperharness.tools import (
    FileAccess,
    Toolkit,
    ToolResult,
    Verdict,
    iter_tools,
    tool,
)
from paperharness.tools.toolkit import MAX_GATE_REFUSALS


class _Owner:
    def __init__(self) -> None:
        self.calls = 0

    @tool(readonly=True)
    def greet(
        self, name: str, times: Annotated[int, Field(ge=1, le=3)] = 1
    ) -> ToolResult:
        """Say hello.

        Args:
            name: Who to greet.
            times: How many
                times to repeat.
        """
        return ToolResult(data={"text": " ".join([f"hi {name}"] * times)})

    @tool
    def advance(self, mode: Literal["fast", "slow"]) -> ToolResult:
        """Change the state."""
        self.calls += 1
        return ToolResult(data={"mode": mode})

    @tool(readonly=True)
    def explode(self) -> ToolResult:
        """Always fails."""
        raise RuntimeError("boom")


class _Toolkit(Toolkit):
    def __init__(self, tmp: Path, *, passed: bool = True) -> None:
        super().__init__(
            access=FileAccess(base_dir=tmp, read_roots=(tmp,), write_roots=(tmp,)),
        )
        self.owner = _Owner()
        self.add_tools(iter_tools(self.owner))
        self.observed: list[dict] = []
        self.passed = passed

    def observe(self, *, command, result):
        self.observed.append(command)
        result.data["observed"] = True
        return result

    def verdict(self) -> Verdict:
        return Verdict(passed=self.passed, counts={"error": 0 if self.passed else 1})


def test_docstring_and_signature_become_schema(tmp_path: Path) -> None:
    declaration = next(t for t in iter_tools(_Owner()) if t.name == "greet")
    assert declaration.description == "Say hello."
    schema = declaration.input_schema
    assert schema["required"] == ["name"]
    assert schema["properties"]["name"]["description"] == "Who to greet."
    assert schema["properties"]["times"]["description"] == "How many times to repeat."
    assert schema["properties"]["times"]["maximum"] == 3
    assert "title" not in schema


def test_execute_validates_strictly_and_reports_errors(tmp_path: Path) -> None:
    toolkit = _Toolkit(tmp_path)
    assert (
        toolkit.execute_tool("greet", {"name": "a", "times": 2}).data["text"]
        == "hi a hi a"
    )
    bad = toolkit.execute_tool("greet", {"name": "a", "times": "2"})
    assert bad.data["error"]["code"] == "bad_arguments"
    extra = toolkit.execute_tool("greet", {"name": "a", "unknown": 1})
    assert extra.data["error"]["code"] == "bad_arguments"
    assert toolkit.execute_tool("nope", {}).data["error"]["code"] == "unknown_tool"
    failed = toolkit.execute_tool("explode", {})
    assert failed.data["error"]["code"] == "tool_exception"
    assert "boom" in failed.data["error"]["message"]


def test_only_stateful_tools_are_observed(tmp_path: Path) -> None:
    toolkit = _Toolkit(tmp_path)
    toolkit.execute_tool("greet", {"name": "a"})
    result = toolkit.execute_tool("advance", {"mode": "fast"})
    assert result.data == {"mode": "fast", "observed": True}
    assert [c["tool"] for c in toolkit.observed] == ["advance"]
    assert toolkit.tool_counts == {"greet": 1, "advance": 1}


def test_finish_is_refused_while_the_gate_fails_at_most_three_times(
    tmp_path: Path,
) -> None:
    toolkit = _Toolkit(tmp_path, passed=False)
    # Every claim is judged, whatever its status.
    for status in ("success", "failure", "stuck"):
        refused = toolkit.execute_tool("finish", {"status": status, "summary": "done"})
        assert refused.data["error"]["code"] == "finish_refused"
        assert toolkit.finish_result is None
    assert toolkit.gate_refusals == MAX_GATE_REFUSALS
    accepted = toolkit.execute_tool("finish", {"status": "success", "summary": "done"})
    assert accepted.data["_finish"] is True
    assert toolkit.finish_result == {"status": "success", "summary": "done"}
    assert toolkit.before_stop() is None


def test_ending_the_turn_without_finish_is_judged_too(tmp_path: Path) -> None:
    toolkit = _Toolkit(tmp_path, passed=False)
    assert "refusal 1 of 3" in toolkit.before_stop()
    toolkit.passed = True
    assert toolkit.before_stop() is None


def test_success_is_accepted_when_nothing_is_judged(tmp_path: Path) -> None:
    toolkit = Toolkit(access=FileAccess(base_dir=tmp_path, read_roots=(tmp_path,)))
    accepted = toolkit.execute_tool("finish", {"status": "success", "summary": "ok"})
    assert accepted.data["_finish"] is True
    assert "verdict" not in accepted.data


def test_file_tools_respect_access_policy(tmp_path: Path) -> None:
    workspace = tmp_path / "ws"
    (workspace / ".paperharness").mkdir(parents=True)
    access = FileAccess(
        base_dir=workspace,
        read_roots=(workspace,),
        write_roots=(workspace,),
        protected=lambda: (workspace / ".paperharness",),
    )
    toolkit = Toolkit(access=access)
    assert (
        toolkit.execute_tool("write_text_file", {"path": "a.txt", "content": "x"}).data[
            "bytes_written"
        ]
        == 1
    )
    assert (
        toolkit.execute_tool("read_text_file", {"path": "a.txt"}).data["content"] == "x"
    )
    denied = toolkit.execute_tool(
        "write_text_file", {"path": ".paperharness/x", "content": "x"}
    )
    assert denied.data["error"]["code"] == "permission_denied"
    outside = toolkit.execute_tool(
        "read_text_file", {"path": str(tmp_path / "secret.txt")}
    )
    assert outside.data["error"]["code"] == "permission_denied"


def test_an_agent_with_hooked_file_tools_gets_no_duplicates(tmp_path: Path) -> None:
    import json

    from paperharness.planner.base import Planner, PlannerResult
    from paperharness.session.history import RevisionHistory
    from paperharness.session.runner import run_session
    from paperharness.tools.common import FILE_TOOLS

    class Hooked(Planner):
        name = "hooked"
        hooked_file_tools = True

        def solve(self, **kwargs) -> PlannerResult:
            return PlannerResult()

    toolkit = _Toolkit(tmp_path)
    assert set(FILE_TOOLS) <= set(toolkit.tool_names())
    run_session(
        phase="draw", workdir=tmp_path, history=RevisionHistory(tmp_path / "h"),
        run_dir=tmp_path / "run", toolkit=toolkit, planner=Hooked(),
        system_prompt="s", user_message="u", model=None,
    )  # fmt: skip
    published = json.loads(
        (tmp_path / "run" / "tools.json").read_text(encoding="utf-8")
    )
    assert not set(FILE_TOOLS) & {tool["name"] for tool in published}
