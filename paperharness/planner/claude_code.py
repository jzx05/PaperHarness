"""Claude Agent SDK planner (Claude Code as the agent).

The harness tools are served by an in-process SDK MCP server; Claude Code's
own file tools (Read/Write/Edit/Glob/Grep, optionally Bash) edit the
workspace directly. User/project settings are ignored (``setting_sources=[]``)
so runs do not depend on the operator's local configuration, with two
exceptions handled here:

* **Authentication and model routing.** Many users route Claude Code through
  an API relay configured in the ``env`` block of ``~/.claude/settings.json``.
  ``setting_sources=[]`` drops that block, so :func:`relay_environment` copies
  just the authentication and model variables into the SDK's ``env``.
  Variables already set in the process environment win. Values are never
  logged.
* **Domain instructions** are appended to Claude Code's default system prompt
  from a file (``--append-system-prompt-file``), which keeps long prompts clear
  of the Windows command-line length limit.
"""

from __future__ import annotations

import asyncio
import dataclasses
import json
import os
import re
import time
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from paperharness import __version__
from paperharness.planner.base import (
    MCP_SERVER_NAME,
    Planner,
    PlannerResult,
    call_tool_async,
    mcp_content,
    mcp_tool_name,
    strip_mcp_prefix,
)
from paperharness.planner.registry import PlannerContext
from paperharness.tools.toolkit import Toolkit
from paperharness.utils.logging import get_logger

logger = get_logger("claude_code")

#: ``settings.json`` env variables copied into the SDK environment: credentials,
#: the relay endpoint, model routing, and the Git Bash location on Windows.
RELAY_ENV_KEYS = re.compile(
    r"ANTHROPIC_(BASE_URL|AUTH_TOKEN|API_KEY|MODEL|SMALL_FAST_MODEL|DEFAULT_[A-Z]+_MODEL)"
    r"|CLAUDE_CODE_SUBAGENT_MODEL|CLAUDE_CODE_GIT_BASH_PATH"
)

#: File (next to the transcript) holding the appended domain instructions.
APPEND_PROMPT_FILE = "append_system_prompt.md"


def claude_settings_path() -> Path:
    """User settings file of Claude Code (honors ``CLAUDE_CONFIG_DIR``)."""
    config_dir = os.environ.get("CLAUDE_CONFIG_DIR")
    root = Path(config_dir) if config_dir else Path.home() / ".claude"
    return root / "settings.json"


def relay_environment(
    settings_path: Path | None = None, environ: Mapping[str, str] | None = None
) -> dict[str, str]:
    """Authentication and model variables from the ``env`` block of Claude Code's settings.

    The SDK merges its ``env`` over the inherited environment, so a key
    returned here would override the shell. Only names matching
    :data:`RELAY_ENV_KEYS` are taken, and only when the process environment
    does not already set them to a non-empty value. Missing or unreadable
    settings yield an empty mapping.

    Args:
        settings_path: Settings file; defaults to :func:`claude_settings_path`.
        environ: Process environment; defaults to ``os.environ``.
    """
    path = settings_path or claude_settings_path()
    environ = os.environ if environ is None else environ
    try:
        settings = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as exc:
        logger.warning("ignoring unreadable Claude settings %s (%s)", path, exc)
        return {}
    block = settings.get("env") if isinstance(settings, dict) else None
    if not isinstance(block, dict):
        return {}
    selected = {
        key: value
        for key, value in block.items()
        if isinstance(value, str)
        and RELAY_ENV_KEYS.fullmatch(key)
        and not environ.get(key)
    }
    if selected:
        # Key names only: the values include credentials.
        logger.info(
            "passing %s from %s to Claude Code", ", ".join(sorted(selected)), path
        )
    return selected


class ClaudeCodePlanner(Planner):
    """Planner backed by ``claude_agent_sdk``."""

    name = "claude_code"

    @classmethod
    def from_context(cls, context: PlannerContext) -> ClaudeCodePlanner:
        """Claude Code gets its file tools; Bash only with ``--allow-bash``."""
        context.take_options({})
        builtins = ["Read", "Write", "Edit", "Glob", "Grep"]
        if context.allow_bash:
            builtins.append("Bash")
        return cls(
            cwd=context.cwd,
            extra_dirs=context.extra_dirs,
            model=context.model,
            timeout_s=context.timeout_s,
            max_budget_usd=context.max_budget_usd,
            effort=context.effort,
            builtin_tools=builtins,
            transcript_path=context.transcript_path,
        )

    def __init__(
        self,
        *,
        cwd: Path,
        transcript_path: Path,
        extra_dirs: Sequence[Path] = (),
        model: str | None = None,
        timeout_s: int = 1800,
        max_budget_usd: float | None = None,
        effort: str | None = None,
        builtin_tools: Sequence[str] = ("Read", "Write", "Edit", "Glob", "Grep"),
        settings_path: Path | None = None,
        environ: Mapping[str, str] | None = None,
    ) -> None:
        self._cwd = cwd
        self._transcript_path = transcript_path
        self._extra_dirs = list(extra_dirs)
        self._model = model
        self._timeout_s = timeout_s
        self._max_budget_usd = max_budget_usd
        self._effort = effort
        self._builtin_tools = list(builtin_tools)
        self._settings_path = settings_path
        self._environ = environ

    def solve(
        self,
        *,
        system_prompt: str,
        user_message: str,
        toolkit: Toolkit,
        max_turns: int,
    ) -> PlannerResult:
        """Run the async session on its own event loop."""
        return asyncio.run(self._solve(system_prompt, user_message, toolkit, max_turns))

    def _options(
        self, sdk: Any, system_prompt: str, toolkit: Toolkit, max_turns: int
    ) -> Any:
        tool_names = [mcp_tool_name(item.name) for item in toolkit.list_tools()]
        prompt_file = self._transcript_path.with_name(APPEND_PROMPT_FILE)
        prompt_file.parent.mkdir(parents=True, exist_ok=True)
        prompt_file.write_text(system_prompt, encoding="utf-8")
        return sdk.ClaudeAgentOptions(
            cwd=str(self._cwd),
            model=self._model,
            system_prompt={"type": "preset", "preset": "claude_code"},
            extra_args={"append-system-prompt-file": str(prompt_file)},
            env=relay_environment(self._settings_path, self._environ),
            # `tools` limits Claude Code's built-in tools to these; `allowed_tools`
            # pre-approves them and every harness tool, so the unattended run never
            # waits on a permission prompt.
            tools=self._builtin_tools,
            allowed_tools=[*self._builtin_tools, *tool_names],
            mcp_servers={MCP_SERVER_NAME: _sdk_server(sdk, toolkit)},
            add_dirs=[str(path) for path in self._extra_dirs],
            setting_sources=[],
            max_turns=max_turns,
            max_budget_usd=self._max_budget_usd,
            effort=self._effort,
            stderr=lambda line: logger.debug("[claude] %s", line.rstrip()),
        )

    async def _solve(
        self,
        system_prompt: str,
        user_message: str,
        toolkit: Toolkit,
        max_turns: int,
    ) -> PlannerResult:
        import claude_agent_sdk as sdk

        options = self._options(sdk, system_prompt, toolkit, max_turns)
        recorder = _Recorder(self._transcript_path)
        started = time.perf_counter()
        error: str | None = None
        try:
            async with sdk.ClaudeSDKClient(options=options) as client:
                recorder.user(user_message)
                await client.query(user_message)
                # The response stream ends with the ResultMessage, so the timeout
                # covers the agent's whole run. Leaving the client context always
                # disconnects Claude Code, timeouts included.
                await asyncio.wait_for(
                    _drain(client, recorder), timeout=self._timeout_s
                )
        except TimeoutError:
            error = f"Claude Agent SDK timed out after {self._timeout_s}s"
        except Exception as exc:
            logger.exception("Claude Agent SDK session failed")
            error = f"{type(exc).__name__}: {exc}"
        finally:
            recorder.close()
        return PlannerResult(
            finish_result=toolkit.finish_result,
            transcript_path=str(self._transcript_path),
            stats={
                "backend": "claude_agent_sdk",
                "elapsed_s": round(time.perf_counter() - started, 1),
                **recorder.stats(),
            },
            error=error or recorder.error,
        )


async def _drain(client: Any, recorder: _Recorder) -> None:
    """Record every message; ``receive_response`` stops after the ResultMessage."""
    async for message in client.receive_response():
        recorder.observe(message)


def _sdk_server(sdk: Any, toolkit: Toolkit) -> Any:
    """In-process MCP server that exposes the toolkit's tools to Claude Code.

    Each handler binds its tool name through a default argument; a plain
    closure would see only the loop's last declaration.
    """
    tools = []
    for declaration in toolkit.list_tools():

        async def handler(
            arguments: dict[str, Any], *, _name: str = declaration.name
        ) -> dict[str, Any]:
            result = await call_tool_async(toolkit, _name, arguments or {})
            return {"content": mcp_content(result), "is_error": result.is_error}

        tools.append(
            sdk.tool(
                declaration.name, declaration.description, declaration.input_schema
            )(handler)
        )
    return sdk.create_sdk_mcp_server(
        name=MCP_SERVER_NAME, version=__version__, tools=tools
    )


class _Recorder:
    """Write the raw message stream to JSONL and accumulate usage statistics.

    Each SDK message becomes one record,
    ``{"type": <message class name>, "data": ...}``. ``tool_calls`` counts every
    tool-use block under its bare name, Claude Code's own file tools included;
    ``result.json`` also keeps the toolkit's count of harness tool calls.
    """

    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self._file = path.open("w", encoding="utf-8")
        self.tool_calls: dict[str, int] = {}
        self.turns = 0
        self.cost_usd: float | None = None
        self.usage: dict[str, Any] = {}
        self.error: str | None = None
        self.results = 0

    def user(self, text: str) -> None:
        self._write({"type": "user_input", "text": text})

    def observe(self, message: Any) -> None:
        kind = type(message).__name__
        self._write({"type": kind, "data": _jsonable(message)})
        if kind == "AssistantMessage":
            for block in getattr(message, "content", []) or []:
                if type(block).__name__ == "ToolUseBlock":
                    name = strip_mcp_prefix(getattr(block, "name", "tool"))
                    self.tool_calls[name] = self.tool_calls.get(name, 0) + 1
                elif type(block).__name__ == "TextBlock":
                    logger.info(
                        "[claude] %s", str(getattr(block, "text", "")).strip()[:500]
                    )
        elif kind == "ResultMessage":
            # A ResultMessage ends each response and carries its turn count,
            # cost, and token usage.
            self.results += 1
            self.turns += int(getattr(message, "num_turns", 0) or 0)
            if (cost := getattr(message, "total_cost_usd", None)) is not None:
                self.cost_usd = (self.cost_usd or 0.0) + float(cost)
            if usage := getattr(message, "usage", None):
                for key, value in usage.items():
                    if isinstance(value, int):
                        self.usage[key] = self.usage.get(key, 0) + value
            if getattr(message, "is_error", False):
                self.error = (
                    f"Claude Agent SDK result: {getattr(message, 'subtype', 'error')}"
                )

    def stats(self) -> dict[str, Any]:
        return {
            "turns_used": self.turns,
            "tool_calls": self.tool_calls,
            "total_cost_usd": self.cost_usd,
            "usage": self.usage,
            "rounds": self.results,
        }

    def close(self) -> None:
        self._file.close()

    def _write(self, record: dict[str, Any]) -> None:
        self._file.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")
        self._file.flush()


def _jsonable(value: Any) -> Any:
    """JSON form of SDK messages (dataclasses), with long values truncated."""
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return {
            f.name: _jsonable(getattr(value, f.name)) for f in dataclasses.fields(value)
        }
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    if isinstance(value, str) and len(value) > 20_000:
        return value[:20_000] + "...[truncated]"
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return repr(value)[:2000]
