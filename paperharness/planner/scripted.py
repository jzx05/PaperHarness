"""Scripted planner: replays a fixed list of tool calls.

It exercises the full runner, toolkit, and environment without a model, which
makes it the backbone of offline tests and demos (like RPent's offline planner
and Flash replay). A script is JSON::

    {"steps": [
      {"tool": "paper_outline"},
      {"tool": "write_text_file", "args": {"path": "figure.svg", "content_file": "v1.svg"}},
      {"tool": "render", "args": {"note": "first draft"}},
      {"tool": "finish", "args": {"status": "success", "summary": "..."}}
    ]}

``content_file`` is resolved relative to the script and inlined as ``content``.
A bare list of steps is accepted too. Each step writes one summary line to the
transcript: tool, argument names, error code, revision, check counts, and the
number of images.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from paperharness.planner.base import Planner, PlannerResult
from paperharness.planner.registry import PlannerContext
from paperharness.tools.toolkit import Toolkit


class ScriptedPlanner(Planner):
    """Executes scripted tool calls in order and stops at an accepted ``finish``.

    Calls go straight to ``toolkit.execute_tool`` on the caller's thread, with
    no MCP layer. Each step counts as one turn, so ``max_turns`` truncates the
    script.
    """

    name = "scripted"

    @classmethod
    def from_context(cls, context: PlannerContext) -> ScriptedPlanner:
        context.take_options({})
        if context.script is None:
            raise ValueError("the scripted planner needs --script")
        return cls(context.script, transcript_path=context.transcript_path)

    def __init__(self, script: Path, *, transcript_path: Path) -> None:
        self._script_path = script
        self._transcript_path = transcript_path
        data = json.loads(script.read_text(encoding="utf-8"))
        self._steps: list[dict[str, Any]] = (
            data["steps"] if isinstance(data, dict) else data
        )

    def _arguments(self, step: dict[str, Any]) -> dict[str, Any]:
        arguments = dict(step.get("args", {}))
        if "content_file" in arguments:
            path = self._script_path.parent / arguments.pop("content_file")
            arguments["content"] = path.read_text(encoding="utf-8")
        return arguments

    def solve(
        self,
        *,
        system_prompt: str,
        user_message: str,
        toolkit: Toolkit,
        max_turns: int,
    ) -> PlannerResult:
        started = time.perf_counter()
        calls = 0
        self._transcript_path.parent.mkdir(parents=True, exist_ok=True)
        with self._transcript_path.open("w", encoding="utf-8") as transcript:
            for step in self._steps[:max_turns]:
                arguments = self._arguments(step)
                result = toolkit.execute_tool(step["tool"], arguments)
                calls += 1
                error = result.data.get("error")
                report = result.data.get("report") or {}
                # Argument names only: file contents would bloat the transcript.
                record = {
                    "tool": step["tool"],
                    "arguments": sorted(arguments),
                    "error": error.get("code") if isinstance(error, dict) else error,
                    "revision": result.data.get("revision"),
                    "counts": report.get("counts"),
                    "images": len(result.images),
                }
                transcript.write(
                    json.dumps(record, ensure_ascii=False, default=str) + "\n"
                )
                # A refused finish leaves finish_result unset, so the script
                # continues with its next step.
                if toolkit.finish_result is not None:
                    break
        return PlannerResult(
            finish_result=toolkit.finish_result,
            transcript_path=str(self._transcript_path),
            stats={
                "backend": "scripted",
                "turns_used": calls,
                "tool_calls": calls,
                "elapsed_s": round(time.perf_counter() - started, 2),
            },
            error=None
            if toolkit.finish_result
            else "script ended without an accepted finish",
        )
