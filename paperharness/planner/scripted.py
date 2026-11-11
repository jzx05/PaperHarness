"""Scripted planner: replays a fixed list of tool calls per session phase.

It exercises the full pipeline, toolkits, and environment without a model,
which makes it the backbone of offline tests and demos (like RPent's offline
planner and Flash replay). A script is JSON with one list of steps per
phase::

    {
      "spec": [
        {"tool": "write_text_file", "args": {"path": "figure_spec.json", "content_file": "spec.json"}},
        {"tool": "submit_spec"},
        {"tool": "finish", "args": {"status": "success", "summary": "spec frozen"}}
      ],
      "draw": [
        {"tool": "write_text_file", "args": {"path": "figure.svg", "content_file": "v1.svg"}},
        {"tool": "render", "args": {"note": "first draft"}},
        {"tool": "finish", "args": {"status": "success", "summary": "..."}}
      ]
    }

``content_file`` is resolved relative to the script and inlined as ``content``.
Each step writes one summary line to the transcript: tool, argument names,
error code, revision, check counts, and the number of images.
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from paperharness.planner.base import Planner, PlannerResult
from paperharness.planner.registry import PlannerContext
from paperharness.tools.toolkit import Toolkit


class ScriptedPlanner(Planner):
    """Executes the phase's scripted tool calls in order; stops at an accepted ``finish``.

    Calls go straight to ``toolkit.execute_tool`` on the caller's thread, with
    no MCP layer.
    """

    name = "scripted"

    @classmethod
    def from_context(cls, context: PlannerContext) -> ScriptedPlanner:
        context.take_options({})
        if context.script is None:
            raise ValueError("the scripted planner needs --script")
        return cls(
            context.script, phase=context.phase, transcript_path=context.transcript_path
        )

    def __init__(self, script: Path, *, phase: str, transcript_path: Path) -> None:
        self._script_path = script
        self._transcript_path = transcript_path
        data = json.loads(script.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or not isinstance(data.get(phase, []), list):
            raise ValueError(f"{script} must map each phase to a list of steps")
        #: A phase the script does not mention runs no steps.
        self._steps: list[dict[str, Any]] = data.get(phase, [])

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
        events: Callable[[str, Any], None] | None = None,
    ) -> PlannerResult:
        # No message stream here; the toolkit's tool events still narrate the
        # run, and gate verdicts still reach the viewer between rounds.
        started = time.perf_counter()
        calls = 0
        self._transcript_path.parent.mkdir(parents=True, exist_ok=True)
        with self._transcript_path.open("w", encoding="utf-8") as transcript:
            for step in self._steps:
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
                "tool_calls": calls,
                "elapsed_s": round(time.perf_counter() - started, 2),
            },
            error=None
            if toolkit.finish_result
            else "script ended without an accepted finish",
        )
