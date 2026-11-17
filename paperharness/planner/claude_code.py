"""Claude Agent SDK planner (Claude Code as the agent).

The harness tools are served by an in-process SDK MCP server; Claude Code's
own file tools (Read/Write/Edit/Glob/Grep, optionally Bash) work in the pack
directly. Three hooks enforce the harness rules on those tools
(``docs/design.md`` §5), so they hold however the agent edits:

* **PreToolUse** checks every path a file tool is about to touch against the
  toolkit's policy (:meth:`Toolkit.guard_edit`, :meth:`Toolkit.guard_read`):
  writes stay in the pack and off its read-only parts (inputs, harness state,
  the frozen spec); reads stay in the pack and the guides, which also keeps
  an evaluation run from finding the paper's unmasked original elsewhere.
* **PostToolUse** records a revision after each edit of the figure source and
  returns the check findings to the agent (:meth:`Toolkit.after_edit`).
* **Stop** judges the gate when the agent tries to end its turn and sends it
  back with the failing findings (:meth:`Toolkit.before_stop`), at most
  ``MAX_GATE_REFUSALS`` times.

Bash (``--allow-bash``) is not guarded. User/project settings are ignored
(``setting_sources=[]``; hooks given here still run) so runs do not depend on
the operator's local configuration, with two exceptions handled here:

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
import functools
import json
import os
import re
import tempfile
import time
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path, PureWindowsPath
from typing import Any

from paperharness import __version__
from paperharness.planner.base import (
    MCP_SERVER_NAME,
    Consult,
    Planner,
    PlannerResult,
    call_tool_async,
    mcp_content,
    mcp_tool_name,
    strip_mcp_prefix,
)
from paperharness.planner.registry import PlannerContext
from paperharness.planner.runtime import converse
from paperharness.tools.toolkit import Toolkit
from paperharness.utils.logging import get_logger

logger = get_logger("claude_code")

#: ``settings.json`` env variables copied into the SDK environment: credentials,
#: the relay endpoint, model routing, and the Git Bash location on Windows.
RELAY_ENV_KEYS = re.compile(
    r"ANTHROPIC_(BASE_URL|AUTH_TOKEN|API_KEY|MODEL|SMALL_FAST_MODEL|DEFAULT_[A-Z]+_MODEL)"
    r"|CLAUDE_CODE_SUBAGENT_MODEL|CLAUDE_CODE_GIT_BASH_PATH"
)
#: Variables a running Claude Code sets for the processes it starts. A harness
#: run launched from inside a Claude Code session inherits them, and the agent
#: would take that session's effort level and attach to its session. They are
#: blanked for the agent; Claude Code treats an empty value as unset.
PARENT_SESSION_KEYS = re.compile(
    r"CLAUDE_EFFORT|CLAUDE_CODE_(EFFORT_LEVEL|CHILD_SESSION|SESSION_ID|SESSION_ATTENDED"
    r"|ENTRYPOINT|EXECPATH|MESSAGING_\w+)"
)

#: File (next to the transcript) holding the appended domain instructions.
APPEND_PROMPT_FILE = "append_system_prompt.md"

#: Claude Code's file tools and the input fields that hold their paths. An
#: absolute Glob pattern is checked as well (see ``tool_paths``).
WRITE_TOOLS = {
    "Write": "file_path",
    "Edit": "file_path",
    "NotebookEdit": "notebook_path",
}
READ_TOOLS = {"Read": "file_path", "Glob": "path", "Grep": "path"}
#: Seconds a hook may take. Recording an edit renders it, and judging a stop
#: also prints the PDF; the session's first render starts the browser.
GUARD_TIMEOUT_S = 60
JUDGE_TIMEOUT_S = 600
#: Claude Code caps hook feedback at 10,000 characters.
MAX_FEEDBACK_CHARS = 9_000
#: Bytes the SDK may buffer for one message from Claude Code. One message can
#: hold several page images and renders read in parallel, far beyond the SDK's
#: 1 MB default, which ends the session with a JSON decode error.
MAX_MESSAGE_BYTES = 64 * 1024 * 1024
#: Reasoning effort unless ``--effort`` says otherwise. At the SDK's default
#: (``high``) one response can think for over ten minutes, longer than API
#: relays commonly keep a stream open; a cut stream is retried from the start
#: and the thinking is lost. The harness's measured feedback makes such long
#: single-shot planning unnecessary.
DEFAULT_EFFORT = "medium"


def claude_settings_path() -> Path:
    """User settings file of Claude Code (honors ``CLAUDE_CONFIG_DIR``)."""
    config_dir = os.environ.get("CLAUDE_CONFIG_DIR")
    root = Path(config_dir) if config_dir else Path.home() / ".claude"
    return root / "settings.json"


def session_environment(
    effort: str,
    settings_path: Path | None = None,
    environ: Mapping[str, str] | None = None,
) -> dict[str, str]:
    """Variables the SDK sets for Claude Code over the inherited environment.

    The relay settings from ``settings.json``; a parent session's variables
    blanked; the effort level, which Claude Code takes from the environment
    before its ``--effort`` flag; and auto memory off, which would keep a
    folder per pack under ``~/.claude``, outside the pack the hooks confine
    the agent to.
    """
    inherited = os.environ if environ is None else environ
    blanked = {key: "" for key in inherited if PARENT_SESSION_KEYS.fullmatch(key)}
    return {
        **blanked,
        **relay_environment(settings_path, environ),
        "CLAUDE_CODE_EFFORT_LEVEL": effort,
        "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1",
    }


def consult(
    prompt: str,
    files: Mapping[str, bytes],
    *,
    model: str | None = None,
    effort: str = "low",
) -> str:
    """Ask a fresh Claude Code session about ``files``; its final answer.

    The files go into a scratch folder that is the session's working
    directory, and Read is its only tool. It uses the drawing agent's relay
    (``settings.json``), so it needs no key of its own.
    """
    import claude_agent_sdk as sdk

    async def ask(folder: Path) -> str:
        options = sdk.ClaudeAgentOptions(
            cwd=str(folder),
            model=model,
            tools=["Read"],
            allowed_tools=["Read"],
            setting_sources=[],
            env=session_environment(effort),
        )
        answer = ""
        async for message in sdk.query(prompt=prompt, options=options):
            # The ResultMessage closes the session with the final answer.
            if isinstance(message, sdk.ResultMessage):
                answer = message.result or ""
        return answer

    with tempfile.TemporaryDirectory(prefix="paperharness-consult-") as scratch:
        folder = Path(scratch)
        for name, data in files.items():
            (folder / name).write_bytes(data)
        return asyncio.run(ask(folder))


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
    loads_skills = True

    @classmethod
    def consultant(cls, model: str | None) -> Consult:
        return functools.partial(consult, model=model)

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
            effort=context.effort,
            builtin_tools=builtins,
            transcript_path=context.transcript_path,
            skills=context.skills,
        )

    def __init__(
        self,
        *,
        cwd: Path,
        transcript_path: Path,
        extra_dirs: Sequence[Path] = (),
        model: str | None = None,
        effort: str | None = None,
        builtin_tools: Sequence[str] = ("Read", "Write", "Edit", "Glob", "Grep"),
        settings_path: Path | None = None,
        environ: Mapping[str, str] | None = None,
        skills: Sequence[Path] = (),
    ) -> None:
        self._cwd = cwd
        #: Skill directories this session loads, each as a local plugin.
        self._skills = list(skills)
        self._transcript_path = transcript_path
        self._extra_dirs = list(extra_dirs)
        self._model = model
        self._effort = effort or DEFAULT_EFFORT
        self._builtin_tools = list(builtin_tools)
        self._settings_path = settings_path
        self._environ = environ

    def solve(
        self,
        *,
        system_prompt: str,
        user_message: str,
        toolkit: Toolkit,
        events: Callable[[str, Any], None] | None = None,
    ) -> PlannerResult:
        """Run the async session on its own event loop."""
        return asyncio.run(
            self._solve(system_prompt, user_message, toolkit, events=events)
        )

    def _environment(self) -> dict[str, str]:
        return session_environment(self._effort, self._settings_path, self._environ)

    def _options(self, sdk: Any, system_prompt: str, toolkit: Toolkit) -> Any:
        tool_names = [mcp_tool_name(item.name) for item in toolkit.list_tools()]
        prompt_file = self._transcript_path.with_name(APPEND_PROMPT_FILE)
        prompt_file.parent.mkdir(parents=True, exist_ok=True)
        prompt_file.write_text(system_prompt, encoding="utf-8")
        return sdk.ClaudeAgentOptions(
            cwd=str(self._cwd),
            model=self._model,
            system_prompt={"type": "preset", "preset": "claude_code"},
            extra_args={"append-system-prompt-file": str(prompt_file)},
            env=self._environment(),
            # `tools` limits Claude Code's built-in tools to these; `allowed_tools`
            # pre-approves them, every harness tool, and the skills, so the
            # unattended run never waits on a permission prompt.
            tools=self._builtin_tools,
            allowed_tools=[*self._builtin_tools, *tool_names, "Skill"],
            mcp_servers={MCP_SERVER_NAME: _sdk_server(sdk, toolkit)},
            hooks=harness_hooks(sdk, toolkit),
            add_dirs=[str(path) for path in self._extra_dirs],
            # Skills are local plugins: the only skill source that works with no
            # setting sources, and one that never reads the caller's own
            # configuration. Each plugin and its skill share the directory's
            # name, so the session sees ``intent`` as ``intent:intent``.
            plugins=[{"type": "local", "path": str(path)} for path in self._skills],
            skills=[f"{path.name}:{path.name}" for path in self._skills],
            setting_sources=[],
            effort=self._effort,
            max_buffer_size=MAX_MESSAGE_BYTES,
            stderr=lambda line: logger.debug("[claude] %s", line.rstrip()),
        )

    async def _solve(
        self,
        system_prompt: str,
        user_message: str,
        toolkit: Toolkit,
        *,
        events: Callable[[str, Any], None] | None = None,
    ) -> PlannerResult:
        import claude_agent_sdk as sdk

        options = self._options(sdk, system_prompt, toolkit)
        recorder = _Recorder(self._transcript_path, events=events)
        started = time.perf_counter()
        error: str | None = None
        try:
            async with sdk.ClaudeSDKClient(options=options) as client:

                async def turn(text: str) -> bool:
                    recorder.user(text)
                    await client.query(text)
                    # The response stream ends with the ResultMessage, once the
                    # Stop hook has let the agent stop, or once Claude Code
                    # gave up on a dropped stream (it retries twice itself).
                    return await _drain(client, recorder)

                await converse(turn, user_message)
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


async def _drain(client: Any, recorder: _Recorder) -> bool:
    """Record every message of one response; whether its stream dropped.

    ``receive_response`` stops after the ResultMessage.
    """
    recorder.dropped = False
    async for message in client.receive_response():
        recorder.observe(message)
    return recorder.dropped


def harness_hooks(sdk: Any, toolkit: Toolkit) -> dict[str, list[Any]]:
    """The three hooks that hold Claude Code's own tools to the harness rules.

    Callbacks run on the SDK's event loop, so toolkit calls that render or
    judge run on worker threads. A callback with no objection returns ``{}``.
    A path that cannot be checked is refused; a failed recording or stop
    judgement is logged and lets the agent go on, since the final verdict
    judges the end state anyway.
    """

    async def pre_tool_use(
        data: Any, tool_use_id: str | None, context: Any
    ) -> dict[str, Any]:
        name, arguments = data.get("tool_name", ""), data.get("tool_input") or {}
        guard = toolkit.guard_edit if name in WRITE_TOOLS else toolkit.guard_read
        try:
            reasons = [
                reason
                for path in tool_paths(name, arguments)
                if (reason := guard(path))
            ]
        except Exception as exc:
            reasons = [f"the harness could not check this path: {exc}"]
        if not reasons:
            return {}
        logger.info("refused %s: %s", name, reasons[0])
        return {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": reasons[0],
            }
        }

    async def post_tool_use(
        data: Any, tool_use_id: str | None, context: Any
    ) -> dict[str, Any]:
        feedback = []
        try:
            for path in tool_paths(
                data.get("tool_name", ""), data.get("tool_input") or {}
            ):
                if text := await asyncio.to_thread(toolkit.after_edit, path):
                    feedback.append(text)
        except Exception:
            logger.exception("recording the edit failed")
        if not feedback:
            return {}
        return {
            "hookSpecificOutput": {
                "hookEventName": "PostToolUse",
                "additionalContext": "\n".join(feedback)[:MAX_FEEDBACK_CHARS],
            }
        }

    async def stop(data: Any, tool_use_id: str | None, context: Any) -> dict[str, Any]:
        try:
            reason = await asyncio.to_thread(toolkit.before_stop)
        except Exception:
            logger.exception("judging the stop failed")
            return {}
        if reason is None:
            return {}
        logger.info("the gate sent the agent back (refusal %d)", toolkit.gate_refusals)
        return {"decision": "block", "reason": reason[:MAX_FEEDBACK_CHARS]}

    edits, reads = "|".join(WRITE_TOOLS), "|".join(READ_TOOLS)
    return {
        "PreToolUse": [
            sdk.HookMatcher(
                matcher=edits, hooks=[pre_tool_use], timeout=GUARD_TIMEOUT_S
            ),
            sdk.HookMatcher(
                matcher=reads, hooks=[pre_tool_use], timeout=GUARD_TIMEOUT_S
            ),
        ],
        "PostToolUse": [
            sdk.HookMatcher(
                matcher=edits, hooks=[post_tool_use], timeout=JUDGE_TIMEOUT_S
            )
        ],
        "Stop": [sdk.HookMatcher(hooks=[stop], timeout=JUDGE_TIMEOUT_S)],
    }


def tool_paths(name: str, arguments: Mapping[str, Any]) -> list[Path]:
    """Paths a Claude Code file tool call touches, as given (absolute or relative to the pack).

    Glob and Grep without a ``path`` search the working directory, the pack.
    An absolute Glob pattern searches from its fixed leading part.
    """
    field = WRITE_TOOLS.get(name) or READ_TOOLS.get(name)
    paths = [Path(value)] if field and (value := arguments.get(field)) else []
    if name == "Glob" and (pattern := arguments.get("pattern")):
        head = re.split(r"[*?\[{]", pattern, maxsplit=1)[0].rstrip("\\/")
        # Claude Code runs on Windows too, where an absolute pattern starts
        # with a drive or UNC anchor that POSIX `Path` does not see; a drive
        # letter is absolute on every platform this function has to judge.
        if head and (Path(head).anchor or PureWindowsPath(head).anchor):
            paths.append(Path(head))
    return paths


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

    def __init__(
        self, path: Path, *, events: Callable[[str, Any], None] | None = None
    ) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self._file = path.open("w", encoding="utf-8")
        self._events = events
        self.tool_calls: dict[str, int] = {}
        self.turns = 0
        self.cost_usd: float | None = None
        self.usage: dict[str, Any] = {}
        self.error: str | None = None
        #: Whether the last response ended because the stream dropped: Claude
        #: Code then answers with a synthetic assistant message carrying an
        #: ``error`` instead of the model's reply.
        self.dropped = False
        self.results = 0
        #: The model Claude Code reports at start, which a relay may choose.
        self.model: str | None = None
        #: Thinking tokens of the response in progress, as last reported.
        self._thinking = 0

    def user(self, text: str) -> None:
        self._write({"type": "user_input", "text": text})

    def observe(self, message: Any) -> None:
        kind = type(message).__name__
        subtype = getattr(message, "subtype", None) if kind == "SystemMessage" else None
        if subtype == "thinking_tokens":
            # Claude Code reports thinking progress every ~150 tokens. Each
            # report would bury the transcript; a log line every 20k tokens
            # shows that a long silence is thinking, not a hang.
            tokens = int(
                (getattr(message, "data", None) or {}).get("estimated_tokens", 0)
            )
            if tokens // 20_000 > self._thinking // 20_000:
                logger.info("[claude] thinking: %dk tokens so far", tokens // 1000)
                self._emit("thinking", {"tokens": tokens})
            self._thinking = tokens
            return
        if subtype == "api_retry":
            # A stream the relay cut off is retried from the start of the response.
            logger.warning(
                "[claude] the API connection dropped; Claude Code is retrying"
            )
        elif subtype == "init":
            self.model = (getattr(message, "data", None) or {}).get("model")
            self._emit("message", {"kind": "init", "model": self.model})
        self._write({"type": kind, "data": _jsonable(message)})
        if kind == "AssistantMessage":
            if getattr(message, "error", None):
                self.dropped = True
            for block in getattr(message, "content", []) or []:
                if type(block).__name__ == "ToolUseBlock":
                    name = strip_mcp_prefix(getattr(block, "name", "tool"))
                    self.tool_calls[name] = self.tool_calls.get(name, 0) + 1
                    self._emit(
                        "message",
                        {
                            "kind": "tool_use",
                            "tool": name,
                            "arguments": _short_arguments(
                                getattr(block, "input", None)
                            ),
                        },
                    )
                elif type(block).__name__ == "TextBlock":
                    text = str(getattr(block, "text", "")).strip()
                    logger.info("[claude] %s", text[:500])
                    if text:
                        self._emit("message", {"kind": "text", "text": text})
                elif type(block).__name__ == "ThinkingBlock":
                    thought = str(getattr(block, "thinking", "")).strip()
                    if thought:
                        self._emit("message", {"kind": "thinking", "text": thought})
        elif kind == "ResultMessage":
            self._emit(
                "message",
                {
                    "kind": "result",
                    "turns": int(getattr(message, "num_turns", 0) or 0),
                    "cost_usd": getattr(message, "total_cost_usd", None),
                    "is_error": bool(getattr(message, "is_error", False)),
                },
            )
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
            # The last response decides: one that continued after a dropped
            # stream and ended well clears the earlier error.
            self.error = (
                f"Claude Agent SDK result: {getattr(message, 'subtype', 'error')}"
                if getattr(message, "is_error", False)
                else None
            )

    def _emit(self, event_type: str, data: dict[str, Any]) -> None:
        if self._events is not None:
            self._events(event_type, data)

    def stats(self) -> dict[str, Any]:
        return {
            "model": self.model,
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


def _short_arguments(value: Any, limit: int = 300) -> Any:
    """A tool call's arguments, small enough for a live view and its log."""
    if value is None:
        return None
    text = value if isinstance(value, str) else json.dumps(value, default=str)
    return text if len(text) <= limit else text[: limit - 1] + "…"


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
