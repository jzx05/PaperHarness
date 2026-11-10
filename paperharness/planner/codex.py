"""OpenAI Codex SDK planner (Codex as the agent).

The harness tools are served by an in-process streamable-HTTP MCP server that
Codex reaches by URL. Domain instructions go in as ``developer_instructions``;
Codex edits the workspace with its own tools under a workspace-write sandbox.
Project docs (AGENTS.md) are disabled for the thread. User-level Codex
configuration under ``CODEX_HOME`` still applies; point ``CODEX_HOME`` at a
clean directory for controlled experiments.

The blocking SDK session runs on a worker thread so ``--timeout-s`` can bound
it: on timeout the turn is interrupted and the worker gets 15 s to stop.
``--max-turns`` is approximated by counting token-usage updates (see
:class:`_Recorder`); the turn is interrupted when the count reaches the limit.
Codex gets :func:`loopback_environment`, so a configured proxy does not
intercept the MCP URL.
"""

from __future__ import annotations

import dataclasses
import json
import os
import threading
import time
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
            timeout_s=context.timeout_s,
            effort=context.effort,
            transcript_path=context.transcript_path,
        )

    def __init__(
        self,
        *,
        cwd: Path,
        transcript_path: Path,
        model: str | None = None,
        timeout_s: int = 1800,
        effort: str | None = None,
        sandbox: str = "workspace_write",
    ) -> None:
        self._cwd = cwd
        self._transcript_path = transcript_path
        self._model = model
        self._timeout_s = timeout_s
        self._effort = effort
        self._sandbox = sandbox

    def solve(
        self,
        *,
        system_prompt: str,
        user_message: str,
        toolkit: Toolkit,
        max_turns: int,
    ) -> PlannerResult:
        server = HttpMcpServer(toolkit)
        url = server.start()
        recorder = _Recorder(self._transcript_path, max_turns=max_turns)
        # Shared with the worker: the running turn (for interrupts), whether the
        # turn budget interrupted it, and any error.
        state: dict[str, Any] = {}
        started = time.perf_counter()
        error: str | None = None
        worker = threading.Thread(
            target=self._run,
            args=(url, system_prompt, user_message, recorder, state),
            name="codex-sdk",
            daemon=True,
        )
        try:
            worker.start()
            worker.join(timeout=self._timeout_s)
            if worker.is_alive():
                error = f"Codex SDK timed out after {self._timeout_s}s"
                _interrupt(state)
                worker.join(timeout=15)
            elif "error" in state:
                error = f"{type(state['error']).__name__}: {state['error']}"
        finally:
            server.stop()
            recorder.close()
        return PlannerResult(
            finish_result=toolkit.finish_result,
            transcript_path=str(self._transcript_path),
            stats={
                "backend": "codex_sdk",
                "elapsed_s": round(time.perf_counter() - started, 1),
                **recorder.stats(),
            },
            error=error or recorder.error,
        )

    def _run(
        self,
        url: str,
        system_prompt: str,
        user_message: str,
        recorder: _Recorder,
        state: dict[str, Any],
    ) -> None:
        # Everything runs inside the try: any failure on this thread, including a
        # missing SDK or an invalid effort, must reach ``state`` for ``solve`` to
        # report it.
        try:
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
                recorder.user(user_message)
                turn = thread.turn(user_message, **turn_options)
                state["turn"] = turn
                for event in turn.stream():
                    recorder.observe(event)
                    if recorder.turns >= recorder.max_turns and not state.get(
                        "interrupted"
                    ):
                        state["interrupted"] = True
                        _interrupt(state)
        except Exception as exc:
            logger.exception("Codex SDK session failed")
            state["error"] = exc


def _interrupt(state: dict[str, Any]) -> None:
    """Interrupt the running turn, if one has started; failures are only logged."""
    if (turn := state.get("turn")) is not None:
        try:
            turn.interrupt()
        except Exception as exc:
            logger.debug("interrupt failed: %s", exc)


class _Recorder:
    """Write Codex notifications to JSONL and accumulate usage statistics.

    Each notification becomes one ``{"type": "event", "data": ...}`` record.
    Each token-usage update whose total was not seen before counts as one
    model turn; that count is what ``max_turns`` is checked against.
    """

    def __init__(self, path: Path, *, max_turns: int) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self._file = path.open("w", encoding="utf-8")
        self.max_turns = max_turns
        self.turns = 0
        self.tool_calls: dict[str, int] = {}
        self.usage: dict[str, int] = {}
        self.error: str | None = None
        self._seen_usage: set[tuple[int, ...]] = set()

    def user(self, text: str) -> None:
        self._write({"type": "user_input", "text": text})

    def observe(self, event: Any) -> None:
        data = _jsonable(event)
        self._write({"type": "event", "data": data})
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
        self._file.close()

    def _write(self, record: dict[str, Any]) -> None:
        self._file.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")
        self._file.flush()


def _get(value: Any, key: str, default: Any = None) -> Any:
    return value.get(key, default) if isinstance(value, dict) else default


def _jsonable(value: Any) -> Any:
    """Convert SDK notifications (dataclasses holding pydantic payloads) to JSON data."""
    dump = getattr(value, "model_dump", None)
    if callable(dump):
        try:
            return dump(mode="json")
        except Exception:
            return repr(value)[:1000]
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return {
            f.name: _jsonable(getattr(value, f.name)) for f in dataclasses.fields(value)
        }
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return repr(value)[:1000]
