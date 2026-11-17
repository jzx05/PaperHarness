"""OpenAI Codex SDK planner (Codex as the agent).

The harness tools are served by an in-process streamable-HTTP MCP server that
Codex reaches by URL. Domain instructions go in as ``developer_instructions``;
Codex edits the pack with its own tools under a workspace-write sandbox.
Project docs (AGENTS.md) are disabled for the thread. User-level Codex
configuration under ``CODEX_HOME`` still applies; point ``CODEX_HOME`` at a
clean directory for controlled experiments.

Codex has no hooks, so its own edits are neither guarded nor recorded until
it calls a harness tool. The gate still decides when it may stop: when a turn
ends, :meth:`Toolkit.before_stop` judges it, and a failing gate starts a new
turn in the same thread with the findings. Codex gets
:func:`loopback_environment`, so a configured proxy does not intercept the
MCP URL.
"""

from __future__ import annotations

import json
import os
from collections.abc import Callable
from pathlib import Path
from typing import Any

from paperharness.planner.base import (
    MCP_SERVER_NAME,
    Planner,
    PlannerResult,
    loopback_environment,
    strip_mcp_prefix,
)
from paperharness.planner.mcp_server import HttpMcpServer
from paperharness.planner.registry import PlannerContext
from paperharness.planner.runtime import (
    TranscriptWriter,
    jsonable,
    recorded_session,
    until_gate,
)
from paperharness.tools.toolkit import Toolkit
from paperharness.utils.logging import get_logger

logger = get_logger("codex")

#: Completed thread items counted as tool calls: MCP and dynamic tool calls,
#: shell commands, and file changes.
_TOOL_ITEMS = {"mcpToolCall", "dynamicToolCall", "commandExecution", "fileChange"}


class CodexPlanner(Planner):
    """Planner backed by ``openai_codex``."""

    name = "codex"

    @classmethod
    def from_context(cls, context: PlannerContext) -> CodexPlanner:
        """Codex writes inside a workspace sandbox."""
        context.take_options({})
        return cls(
            cwd=context.cwd,
            model=context.model or os.environ.get("CODEX_MODEL"),
            effort=context.effort,
            transcript_path=context.transcript_path,
        )

    def __init__(
        self,
        *,
        cwd: Path,
        transcript_path: Path,
        model: str | None = None,
        effort: str | None = None,
        sandbox: str = "workspace_write",
    ) -> None:
        self._cwd = cwd
        self._transcript_path = transcript_path
        self._model = model
        self._effort = effort
        self._sandbox = sandbox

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
        recorder = _Recorder(self._transcript_path)
        with HttpMcpServer(toolkit) as url:
            return recorded_session(
                backend="codex_sdk",
                toolkit=toolkit,
                recorder=recorder,
                transcript_path=self._transcript_path,
                run=lambda: self._run(
                    url, system_prompt, user_message, toolkit, recorder
                ),
            )

    def _run(
        self,
        url: str,
        system_prompt: str,
        user_message: str,
        toolkit: Toolkit,
        recorder: _Recorder,
    ) -> None:
        import openai_codex
        from openai_codex.generated.v2_all import ReasoningEffort

        config = openai_codex.CodexConfig(
            # Mount the harness MCP server by URL; disable project docs.
            config_overrides=(
                f"mcp_servers.{MCP_SERVER_NAME}.url={json.dumps(url)}",
                "project_doc_max_bytes=0",
            ),
            cwd=str(self._cwd),
            env=loopback_environment(),
        )
        turn_options: dict[str, Any] = {}
        if self._effort:
            turn_options["effort"] = ReasoningEffort(self._effort)
        with openai_codex.Codex(config=config) as codex:
            thread = codex.thread_start(
                approval_mode=openai_codex.ApprovalMode.deny_all,
                cwd=str(self._cwd),
                model=self._model,
                sandbox=openai_codex.Sandbox[self._sandbox],
                developer_instructions=system_prompt,
            )

            def turn(message: str) -> None:
                recorder.user(message)
                for event in thread.turn(message, **turn_options).stream():
                    recorder.observe(event)

            until_gate(turn, user_message, toolkit)


class _Recorder:
    """Write Codex notifications to JSONL and accumulate usage statistics.

    Each notification becomes one ``{"type": "event", "data": ...}`` record.
    Each token-usage update whose total was not seen before counts as one
    model turn.
    """

    def __init__(self, path: Path) -> None:
        self._writer = TranscriptWriter(path)
        self.turns = 0
        self.tool_calls: dict[str, int] = {}
        self.usage: dict[str, int] = {}
        self.error: str | None = None
        self._seen_usage: set[tuple[int, ...]] = set()

    def user(self, text: str) -> None:
        self._writer.write("user_input", text=text)

    def observe(self, event: Any) -> None:
        data = jsonable(event)
        self._writer.write("event", data)
        method = str(_get(data, "method", ""))
        payload = _get(data, "payload", {}) or {}
        if method == "item/completed":
            item = _get(payload, "item", {}) or {}
            item_type = str(_get(item, "type", ""))
            if item_type in _TOOL_ITEMS:
                name = strip_mcp_prefix(str(_get(item, "tool", item_type)))
                self.tool_calls[name] = self.tool_calls.get(name, 0) + 1
            elif item_type == "agentMessage":
                logger.info("[codex] %s", str(_get(item, "text", "")).strip()[:500])
        elif method == "thread/tokenUsage/updated":
            usage = _get(payload, "token_usage", {}) or {}
            total = _get(usage, "total", usage) or {}
            numbers = (
                {k: int(v) for k, v in total.items() if isinstance(v, int)}
                if isinstance(total, dict)
                else {}
            )
            key = tuple(sorted(numbers.values()))
            if numbers and key not in self._seen_usage:
                self._seen_usage.add(key)
                self.usage = numbers
                self.turns += 1
        elif method in ("error", "fatal") and not _get(payload, "will_retry", False):
            # Errors that Codex will retry are not final; they don't fail the run.
            self.error = json.dumps(payload, ensure_ascii=False, default=str)[:500]

    def stats(self) -> dict[str, Any]:
        return {
            "turns_used": self.turns,
            "tool_calls": self.tool_calls,
            "usage": self.usage,
        }

    def close(self) -> None:
        self._writer.close()


def _get(value: Any, key: str, default: Any = None) -> Any:
    return value.get(key, default) if isinstance(value, dict) else default
