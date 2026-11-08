"""DeepSeek Harness planner (``dsh`` as the agent).

Drives the official Python SDK (``deepseek-harness-sdk``), which launches the
bundled ``dsh`` runtime over JSON-RPC. The harness tools reach the agent
through dsh's own MCP client: a Cordis patch inserts a
``@deepseek-ai/dsh-mcp-client`` row pointing at an in-process streamable-HTTP
MCP server, so dsh sees them as ``mcp__paperharness__<tool>`` beside its
native tools. Domain instructions travel as MCP server instructions, which
dsh adds to the system prompt (``--planner-option system_prompt=message``
prepends them to the first message instead).

Options (``--planner-option KEY=VALUE``): see :data:`OPTIONS`.

Approvals: the SDK does not ask the client for approvals unless requested, so
actions that need one fail closed instead of blocking an unattended run.
"""

from __future__ import annotations

import json
import os
import threading
import time
from pathlib import Path
from typing import Any

from paperharness.planner.base import (
    MCP_SERVER_NAME,
    Followups,
    Planner,
    PlannerResult,
    loopback_environment,
)
from paperharness.planner.mcp_server import HttpMcpServer
from paperharness.planner.registry import PlannerContext
from paperharness.planner.runtime import TranscriptWriter, add_usage
from paperharness.tools.toolkit import Toolkit
from paperharness.utils.logging import get_logger

logger = get_logger("dsh")

OPTIONS = {
    "dsh_home": "Harness home holding profiles, credentials, sessions "
    "(default $PAPERHARNESS_DSH_HOME or ~/.paperharness/dsh-home)",
    "provider": "provider route (default deepseek-official)",
    "profile": "dsh profile (default sdk)",
    "max_tokens": "per-request output token cap",
    "patch": "extra Cordis patch files, comma-separated",
    "system_prompt": "'instructions' (MCP server instructions, default) or 'message'",
    "session_id": "dsh session id (default paperharness-<run tag>)",
}

#: Native rows that can change files or spawn writers; disabled for ``ops_only``.
WRITE_CAPABLE_ROWS = (
    "tool-bash",
    "tool-pwsh",
    "tool-jobs",
    "tool-fs",
    "tool-subagent",
    "tool-subagent-fork",
    "tool-workflow",
    "tool-plugin-manager",
)


def default_dsh_home() -> Path:
    """A home shared by PaperHarness runs, separate from a personal ``~/.dsh``."""
    env = os.environ.get("PAPERHARNESS_DSH_HOME")
    return Path(env).expanduser() if env else Path.home() / ".paperharness" / "dsh-home"


def mcp_patch_rows(
    url: str, *, tool_timeout_s: float, direct_writes: bool
) -> list[dict[str, Any]]:
    """Cordis patch operations that mount the harness MCP server (and lock writes)."""
    rows: list[dict[str, Any]] = [
        {
            "insert": [
                {
                    "id": f"mcp-{MCP_SERVER_NAME}",
                    "name": "@deepseek-ai/dsh-mcp-client",
                    "config": {
                        "serverName": MCP_SERVER_NAME,
                        "transport": "streamable-http",
                        "url": url,
                        "toolCallTimeoutMs": int(tool_timeout_s * 1000),
                        "failOnStartupError": True,
                        "reconnect": {"enabled": False},
                    },
                }
            ]
        }
    ]
    if not direct_writes:
        rows.extend({"id": row, "disabled": True} for row in WRITE_CAPABLE_ROWS)
    return rows


class DeepSeekHarnessPlanner(Planner):
    """Planner backed by ``deepseek_harness`` (DeepSeek Harness SDK)."""

    name = "dsh"

    @classmethod
    def from_context(cls, context: PlannerContext) -> DeepSeekHarnessPlanner:
        options = context.take_options(OPTIONS)
        channel = options.get("system_prompt", "instructions")
        if channel not in ("instructions", "message"):
            raise ValueError("system_prompt must be 'instructions' or 'message'")
        patches = tuple(
            str(Path(item).expanduser().resolve())
            for item in options.get("patch", "").split(",")
            if item.strip()
        )
        return cls(
            cwd=context.cwd,
            run_dir=context.run_dir,
            transcript_path=context.transcript_path,
            dsh_home=Path(options["dsh_home"]).expanduser()
            if "dsh_home" in options
            else default_dsh_home(),
            provider=options.get("provider", "deepseek-official"),
            model=context.model,
            reasoning_effort=context.effort,
            max_tokens=int(options["max_tokens"]) if "max_tokens" in options else None,
            profile=options.get("profile", "sdk"),
            extra_patches=patches,
            system_prompt_channel=channel,
            session_id=options.get("session_id", f"paperharness-{context.run_tag}"),
            timeout_s=context.timeout_s,
            direct_writes=context.direct_writes,
        )

    def __init__(
        self,
        *,
        cwd: Path,
        run_dir: Path,
        transcript_path: Path,
        dsh_home: Path,
        provider: str = "deepseek-official",
        model: str | None = None,
        reasoning_effort: str | None = None,
        max_tokens: int | None = None,
        profile: str = "sdk",
        extra_patches: tuple[str, ...] = (),
        system_prompt_channel: str = "instructions",
        session_id: str = "paperharness",
        timeout_s: int = 1800,
        direct_writes: bool = True,
    ) -> None:
        self._cwd = cwd
        self._run_dir = run_dir
        self._transcript_path = transcript_path
        self._dsh_home = dsh_home
        self._provider = provider
        self._model = model
        self._reasoning_effort = reasoning_effort
        self._max_tokens = max_tokens
        self._profile = profile
        self._extra_patches = extra_patches
        self._channel = system_prompt_channel
        self._session_id = session_id
        self._timeout_s = timeout_s
        self._direct_writes = direct_writes

    def harness_config(self, patch_path: Path) -> dict[str, Any]:
        """Keyword arguments for ``DeepSeekHarness``; unset options keep SDK defaults."""
        env = loopback_environment()
        config: dict[str, Any] = {
            "dsh_home": str(self._dsh_home),
            "cwd": str(self._cwd),
            "provider": self._provider,
            "profile": self._profile,
            "patches": (str(patch_path), *self._extra_patches),
            "env": {"NO_PROXY": env["NO_PROXY"], "no_proxy": env["no_proxy"]},
        }
        for key, value in (
            ("model", self._model),
            ("reasoning_effort", self._reasoning_effort),
            ("max_tokens", self._max_tokens),
        ):
            if value is not None:
                config[key] = value
        return config

    def solve(
        self,
        *,
        system_prompt: str,
        user_message: str,
        toolkit: Toolkit,
        max_turns: int,
        followups: Followups | None = None,
    ) -> PlannerResult:
        self._dsh_home.mkdir(parents=True, exist_ok=True)
        server = HttpMcpServer(
            toolkit,
            instructions=system_prompt if self._channel == "instructions" else None,
        )
        url = server.start()
        patch_path = self._run_dir / "dsh-mcp.patch.yml"
        patch_path.parent.mkdir(parents=True, exist_ok=True)
        rows = mcp_patch_rows(
            url,
            tool_timeout_s=min(self._timeout_s, 600),
            direct_writes=self._direct_writes,
        )
        # JSON is valid YAML, and Cordis reads patch files as YAML.
        patch_path.write_text(json.dumps(rows, indent=2), encoding="utf-8")
        first = (
            user_message
            if self._channel == "instructions"
            else f"{system_prompt}\n\n{user_message}"
        )
        recorder = _Recorder(self._transcript_path)
        state: dict[str, Any] = {}
        started = time.perf_counter()
        worker = threading.Thread(
            target=self._run,
            args=(patch_path, first, recorder, state, followups),
            name="dsh-sdk",
            daemon=True,
        )
        error: str | None = None
        try:
            worker.start()
            worker.join(timeout=self._timeout_s)
            if worker.is_alive():
                error = f"DeepSeek Harness timed out after {self._timeout_s}s"
                if (harness := state.get("harness")) is not None:
                    try:
                        harness.close()
                    except Exception as exc:
                        logger.debug("closing dsh after timeout failed: %s", exc)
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
                "backend": "deepseek_harness",
                "elapsed_s": round(time.perf_counter() - started, 1),
                "provider": self._provider,
                "profile": self._profile,
                **recorder.stats(),
            },
            error=error,
        )

    def _run(
        self,
        patch_path: Path,
        message: str | None,
        recorder: _Recorder,
        state: dict[str, Any],
        followups: Followups | None,
    ) -> None:
        try:
            from deepseek_harness import DeepSeekHarness

            with DeepSeekHarness(**self.harness_config(patch_path)) as harness:
                state["harness"] = harness
                session = harness.start_session(self._session_id)
                while message is not None:
                    recorder.user(message)
                    result = session.run(message, on_notification=recorder.notification)
                    recorder.result(result)
                    message = followups() if followups else None
        except Exception as exc:
            logger.exception("DeepSeek Harness session failed")
            state["error"] = exc


class _Recorder:
    """Write notifications and run results; tally turns, event types, and usage."""

    def __init__(self, path: Path) -> None:
        self._writer = TranscriptWriter(path)
        self.rounds: list[dict[str, Any]] = []
        self.event_types: dict[str, int] = {}
        self.usage: dict[str, int] = {}

    def user(self, text: str) -> None:
        self._writer.write("user_input", text=text)

    def notification(self, notification: Any) -> None:
        payload = getattr(notification, "payload", {}) or {}
        self._writer.write(
            "notification", payload, method=getattr(notification, "method", None)
        )
        event = payload.get("event") if isinstance(payload, dict) else None
        if isinstance(event, dict):
            kind = str(event.get("type", "?"))
            self.event_types[kind] = self.event_types.get(kind, 0) + 1
            if kind == "assistant/message":
                # Each model response reports its own usage once, on this event.
                add_usage(self.usage, {"usage": (event.get("data") or {}).get("usage")})

    def result(self, result: Any) -> None:
        summary = {
            "finish_reason": getattr(result, "finish_reason", None),
            "final_response": (getattr(result, "final_response", "") or "")[:2000],
            "events": len(getattr(result, "events", []) or []),
        }
        self.rounds.append(summary)
        self._writer.write("run_result", summary)
        if summary["final_response"]:
            logger.info("[dsh] %s", summary["final_response"][:500])

    def stats(self) -> dict[str, Any]:
        return {
            "rounds": self.rounds,
            "turns_used": self.event_types.get("turn/end", 0),
            "event_types": self.event_types,
            "usage": self.usage,
        }

    def close(self) -> None:
        self._writer.close()
