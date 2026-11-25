"""A planner that replays a fixed list of tool calls: the offline test double.

The product has one planner, pi. Tests still need to drive agent phases with
no model and no extension, so this file holds the replay the tests used to
get from a ``scripted`` backend, plus :class:`FakeBridge`, the extension's
side of the protocol. A script maps each phase to its steps::

    {"draw": [{"tool": "render"}, {"tool": "finish", "args": {"status": "success"}}]}

``content_file`` is resolved next to the script and inlined as ``content``.
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable, Mapping
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from figo.planner.base import Planner, PlannerResult
from figo.tools.toolkit import Toolkit


class FakePlanner(Planner):
    """Executes the phase's scripted tool calls in order; stops at an accepted ``finish``.

    Calls go straight to ``toolkit.execute_tool`` on the caller's thread, with
    no MCP layer.
    """

    name = "fake"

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
                "backend": "fake",
                "tool_calls": calls,
                "elapsed_s": round(time.perf_counter() - started, 2),
            },
            error=None
            if toolkit.finish_result
            else "script ended without an accepted finish",
        )


class FakeBridge:
    """The pi extension's side of the protocol, for tests: it answers every
    request the way a quiet extension would and records what figo sent.

    Questions (``ask``) take the recommended option unless ``answers`` holds a
    reply for the question's id (by its prefix, without the trailing number:
    ``{"mode": {"option": 1}}``).
    """

    def __init__(self, answers: Mapping[str, Mapping[str, Any]] | None = None) -> None:
        self.answers = dict(answers or {})
        self.requests: list[tuple[str, Any]] = []
        self.events: list[tuple[str, Any]] = []

    def request(self, method: str, params: Mapping[str, Any]) -> Any:
        self.requests.append((method, params))
        if method == "ask":
            key = str(params.get("id", "")).removeprefix("q-").rstrip("-0123456789")
            if key in self.answers:
                return dict(self.answers.pop(key))
            if params.get("options"):
                return {"option": int(params.get("recommended") or 0), "default": True}
            return {"text": "done"}
        if method == "consult":
            return ""
        return {}

    def notify(self, method: str, params: Mapping[str, Any]) -> None:
        self.requests.append((method, params))

    def event(self, event_type: str, data: Any = None, **fields: Any) -> None:
        self.events.append((event_type, data))

    @contextmanager
    def serving(self, handlers: Mapping[str, Any]):
        yield
