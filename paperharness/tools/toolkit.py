"""Agent-facing tool container: registration, validation, dispatch, observation.

``Toolkit`` mirrors the contract RPent uses for robots, adapted to a creation
environment:

- Planners discover declarations with :meth:`Toolkit.list_tools` and call
  :meth:`Toolkit.execute_tool`. Arguments are validated strictly before any
  handler runs, and handler exceptions become structured errors.
- Readonly tools run concurrently. Stateful tools run exclusively and are
  followed by :meth:`Toolkit.observe`, which records the new state and returns
  the observation (for figures: a new revision with render and checks).
- :meth:`Toolkit.verdict` is the environment's judgement of the artifact. The
  agent's ``finish`` call is a claim; results report both separately. A
  ``success`` claim is refused while the verdict fails, at most
  :data:`MAX_FINISH_REFUSALS` times per session.
- Validated calls are counted against an optional tool-call budget and, when a
  trace path is set, appended to a JSONL trace.
"""

from __future__ import annotations

import json
import threading
import time
import traceback
from collections import Counter
from collections.abc import Generator, Iterable, Mapping
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, Literal

from pydantic import ValidationError

from paperharness.tools.base import Tool, ToolResult, iter_tools, tool, tool_error
from paperharness.tools.common import FileAccess, FileTools
from paperharness.utils.logging import get_logger
from paperharness.utils.templates import substitute

logger = get_logger("toolkit")

#: ``finish(status="success")`` is refused at most this many times per session
#: when checks fail, so imperfect checks cannot trap the agent.
MAX_FINISH_REFUSALS = 2


@dataclass
class Verdict:
    """Environment judgement of the current artifact."""

    #: No ``error`` findings and no render or parse error.
    passed: bool
    #: Findings per severity: ``error``, ``warning``, ``info``.
    counts: dict[str, int] = field(default_factory=dict)
    #: Findings as dicts (``check``, ``severity``, ``message``, optional ``ids``),
    #: errors first.
    findings: list[dict[str, Any]] = field(default_factory=list)
    #: Revision that was judged.
    revision: int | None = None
    #: Geometry source of the judged scene: "exact", "approx", or "none".
    geometry: str | None = None

    def to_dict(self, *, limit: int = 20) -> dict[str, Any]:
        """Return a JSON-serializable summary with at most ``limit`` findings."""
        return {
            "passed": self.passed,
            "counts": self.counts,
            "revision": self.revision,
            "geometry": self.geometry,
            "findings": self.findings[:limit],
        }


class _ReadWriteLock:
    """Shared readers, exclusive writers; waiting writers block new readers.

    Writer preference keeps a stream of readonly calls from starving a stateful
    one. The lock is not reentrant: a handler must not dispatch another tool.
    """

    def __init__(self) -> None:
        self._condition = threading.Condition()
        self._readers = 0
        self._writer = False
        self._waiting_writers = 0

    @contextmanager
    def read(self) -> Generator[None, None, None]:
        with self._condition:
            while self._writer or self._waiting_writers:
                self._condition.wait()
            self._readers += 1
        try:
            yield
        finally:
            with self._condition:
                self._readers -= 1
                if not self._readers:
                    self._condition.notify_all()

    @contextmanager
    def write(self) -> Generator[None, None, None]:
        with self._condition:
            self._waiting_writers += 1
            while self._writer or self._readers:
                self._condition.wait()
            self._waiting_writers -= 1
            self._writer = True
        try:
            yield
        finally:
            with self._condition:
                self._writer = False
                self._condition.notify_all()


class Toolkit:
    """Base toolkit: common file tools, ``finish``, and dispatch.

    Task toolkits call ``super().__init__()`` first, register their tools with
    :meth:`add_tool`/:meth:`add_tools`, and implement :meth:`observe` and
    :meth:`verdict`. Override :meth:`close` to release resources the toolkit
    owns; the renderer belongs to the caller, which closes it.
    """

    def __init__(
        self,
        *,
        access: FileAccess,
        variables: Mapping[str, Any] | None = None,
        trace_path: Path | None = None,
    ) -> None:
        self._tools: dict[str, Tool] = {}
        self._lock = _ReadWriteLock()
        self._access = access
        self._variables = dict(variables or {})
        self._trace_path = trace_path
        self._trace_lock = threading.Lock()
        self._finish: dict[str, Any] | None = None
        self._finish_refusals = 0
        #: Calls per tool name: every validated call and every budget refusal.
        #: Unknown tools and invalid arguments are rejected before counting.
        self.tool_counts: Counter[str] = Counter()
        #: Maximum tool calls per session, enforced here for every planner alike
        #: to stop runaway sessions; ``finish`` is always allowed. ``None`` means
        #: unlimited.
        self.tool_budget: int | None = None
        self.add_tools(iter_tools(FileTools(access)))
        self.add_tool(self.finish)

    # ------------------------------------------------------------------
    # Registration
    # ------------------------------------------------------------------

    def add_tool(self, declaration: Tool, *, replace_existing: bool = False) -> None:
        """Register a bound tool; replacing a name must be explicit."""
        if declaration.unbound_method:
            raise TypeError(
                "register an instance's tool method, not the unbound method"
            )
        if declaration.name in self._tools and not replace_existing:
            raise ValueError(f"tool already registered: {declaration.name}")
        self._tools[declaration.name] = declaration

    def add_tools(self, declarations: Iterable[Tool]) -> None:
        """Register several tools."""
        for declaration in declarations:
            self.add_tool(declaration)

    def tool_names(self) -> list[str]:
        """Return registered tool names in registration order."""
        return list(self._tools)

    # ------------------------------------------------------------------
    # Planner-facing API
    # ------------------------------------------------------------------

    def list_tools(self) -> tuple[Tool, ...]:
        """Return declarations with run variables substituted into descriptions.

        Substitution is lenient: unknown ``{{placeholders}}`` stay as written.
        """
        return tuple(
            replace(item, description=substitute(item.description, self._variables))
            for item in self._tools.values()
        )

    def execute_tool(
        self, name: str, arguments: Mapping[str, Any] | None
    ) -> ToolResult:
        """Validate and run one call; observe the state after stateful tools.

        Never raises for agent mistakes: an unknown tool, a spent budget, invalid
        arguments, and handler exceptions all come back as structured errors.
        """
        declaration = self._tools.get(name)
        if declaration is None:
            return tool_error(
                "unknown_tool", f"unknown tool: {name}", available=sorted(self._tools)
            )
        arguments = dict(arguments or {})
        # The budget never blocks ``finish``, so a spent agent can still end the
        # session and state what remains. Calls are counted when they complete,
        # so concurrent readonly calls can overshoot the budget by a few; it only
        # guards against runaway sessions.
        spent = sum(self.tool_counts.values())
        if (
            self.tool_budget is not None
            and spent >= self.tool_budget
            and name != "finish"
        ):
            result = tool_error(
                "budget_exhausted",
                f"The tool-call budget ({self.tool_budget}) is spent. Call finish now.",
            )
            self._trace(name, arguments, result, 0.0)
            return result
        try:
            parsed = declaration.args_model.model_validate(arguments, strict=True)
        except ValidationError as exc:
            return tool_error(
                "bad_arguments",
                f"bad arguments for {name}",
                errors=exc.errors(include_url=False, include_context=False),
            )
        kwargs = {key: getattr(parsed, key) for key in type(parsed).model_fields}
        started = time.perf_counter()
        # Readonly calls share the lock and may run in parallel: the MCP bridges
        # run each call on a worker thread. A stateful call holds the lock
        # exclusively through its handler and the observation, so no other
        # harness tool can change the source before its revision is recorded.
        guard = self._lock.read() if declaration.readonly else self._lock.write()
        with guard:
            result = self._call(declaration, kwargs)
            if not declaration.readonly:
                command = {"tool": name, "arguments": arguments}
                try:
                    result = self.observe(command=command, result=result)
                except Exception as exc:
                    # Keep the tool's own outcome; a failed capture must not hide it.
                    logger.exception("observation failed after %s", name)
                    result.data["observation_error"] = f"{type(exc).__name__}: {exc}"
        result = _ensure_serializable(result)
        self._trace(name, arguments, result, time.perf_counter() - started)
        return result

    def _call(self, declaration: Tool, kwargs: dict[str, Any]) -> ToolResult:
        # ``PermissionError`` is how the file policy refuses a path (the OS may
        # raise it too): an expected outcome, returned without a traceback.
        try:
            return declaration(**kwargs)
        except PermissionError as exc:
            return tool_error("permission_denied", str(exc))
        except Exception as exc:
            logger.exception("tool %s failed", declaration.name)
            return tool_error(
                "tool_exception",
                f"{type(exc).__name__}: {exc}",
                traceback=traceback.format_exc(limit=4)[-2000:],
            )

    # ------------------------------------------------------------------
    # Environment hooks implemented by task toolkits
    # ------------------------------------------------------------------

    def observe(self, *, command: dict[str, Any], result: ToolResult) -> ToolResult:
        """Record and return the state after a stateful tool. Default: no-op.

        Runs right after the handler, still under the exclusive lock.
        ``command`` holds the tool name and its raw arguments, for storing with
        the revision the observation records.
        """
        return result

    def verdict(self) -> Verdict | None:
        """Judge the current artifact with the environment's own checks.

        The base toolkit has no artifact to judge and returns ``None``; task
        toolkits override this.
        """
        return None

    def close(self) -> None:
        """Release resources the toolkit owns; the base toolkit holds none."""

    # ------------------------------------------------------------------
    # Finish protocol
    # ------------------------------------------------------------------

    # Readonly, so no ``observe`` follows the claim and records another
    # revision; ``verdict`` captures one itself when the source has changed.
    @tool(readonly=True)
    def finish(
        self, status: Literal["success", "failure", "stuck"], summary: str
    ) -> ToolResult:
        """End the current task. Use status 'success' only when the artifact is complete and the latest render has no check errors.

        Args:
            status: 'success', 'failure', or 'stuck'.
            summary: What was produced or changed, and any known remaining problems.
        """
        verdict: Verdict | None = None
        # Only a success claim is checked against the environment. Refusals are
        # capped so imperfect checks cannot trap the agent; past the cap the
        # claim is accepted, and the run record still reports the verdict.
        if status == "success":
            verdict = self.verdict()
            if (
                verdict is not None
                and not verdict.passed
                and self._finish_refusals < MAX_FINISH_REFUSALS
            ):
                self._finish_refusals += 1
                return tool_error(
                    "finish_refused",
                    "Checks still report errors. Fix them and render again, or "
                    "finish with status 'failure' and explain what remains.",
                    verdict=verdict.to_dict(limit=10),
                )
        # The latest accepted call wins. Planners read it from ``finish_result``;
        # ``_finish`` only marks the payload.
        self._finish = {"status": status, "summary": summary}
        data: dict[str, Any] = {"_finish": True, "status": status, "summary": summary}
        if verdict is not None:
            data["verdict"] = verdict.to_dict(limit=5)
        return ToolResult(data=data)

    @property
    def finish_result(self) -> dict[str, Any] | None:
        """The accepted ``finish`` call of this session, if any."""
        return self._finish

    # ------------------------------------------------------------------
    # Trace
    # ------------------------------------------------------------------

    def _trace(
        self, name: str, arguments: dict[str, Any], result: ToolResult, elapsed: float
    ) -> None:
        """Count a call and, with a trace path, append one JSON line for it.

        Counting lives here so calls are counted with or without a trace file.
        Arguments are shortened; a revision recorded by a stateful call keeps
        the full arguments in the manifest.
        """
        self.tool_counts[name] += 1
        if self._trace_path is None:
            return
        error = result.data.get("error")
        record = {
            "time": round(time.time(), 3),
            "tool": name,
            "arguments": _shorten(arguments),
            "error": error.get("code") if isinstance(error, dict) else error,
            "revision": result.data.get("revision"),
            "images": len(result.images),
            "elapsed_s": round(elapsed, 3),
        }
        line = json.dumps(record, ensure_ascii=False, default=str)
        with self._trace_lock:
            self._trace_path.parent.mkdir(parents=True, exist_ok=True)
            with self._trace_path.open("a", encoding="utf-8") as file:
                file.write(line + "\n")


def _shorten(value: Any, limit: int = 300) -> Any:
    """Cut long strings and lists (at most 50 items) so trace lines stay small."""
    if isinstance(value, str) and len(value) > limit:
        return value[:limit] + f"...[{len(value)} chars]"
    if isinstance(value, dict):
        return {key: _shorten(item, limit) for key, item in value.items()}
    if isinstance(value, list):
        return [_shorten(item, limit) for item in value[:50]]
    return value


def _ensure_serializable(result: ToolResult) -> ToolResult:
    """Replace a payload that is not strict JSON (e.g. NaN) with an error.

    Uses the same encoding rules as :meth:`ToolResult.to_text`, so planners
    never fail while encoding a result. Images are kept.
    """
    try:
        json.dumps(result.data, allow_nan=False, default=str)
    except (TypeError, ValueError) as exc:
        return ToolResult(
            data={"error": {"code": "serialization", "message": str(exc)}},
            images=result.images,
        )
    return result
