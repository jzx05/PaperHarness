"""Helpers shared by agent adapters: transcripts, JSON conversion, usage totals,
and keeping a session going after a dropped stream (:func:`converse`).

Adapters differ in how they launch an agent and read its events; they should
not differ in how runs are recorded. New adapters use these helpers so every
backend leaves the same kind of transcript in the run directory. Each adapter
keeps a small recorder of its own, for what its events mean (turns, tool
calls, cost), and writes through :class:`TranscriptWriter`.
"""

from __future__ import annotations

import dataclasses
import json
import threading
import time
from collections.abc import Awaitable, Callable, Mapping
from pathlib import Path
from typing import Any, Protocol

from paperharness.planner.base import PlannerResult
from paperharness.tools.toolkit import Toolkit
from paperharness.utils.logging import get_logger

logger = get_logger("planner")

#: Times a session continues after a response was lost to a dropped stream.
#: The agent's client has given up on it by then (Claude Code retries a cut
#: response twice); the session's context, the files, and the revisions are
#: intact, so the agent is asked to go on instead of the run ending.
MAX_RECONNECTS = 2
#: What the agent is told when its session continues after a dropped stream.
RECONNECT_MESSAGE = (
    "The connection to the model dropped and your last response was lost; "
    "nothing in it was applied. The files are as your last successful tool call "
    "left them: look at them before you continue. Then continue the task in "
    "smaller steps: one bounded edit per response, never the whole figure at once."
)

#: Strings longer than this are truncated in transcripts.
_MAX_STRING = 20_000


def jsonable(value: Any, *, limit: int = _MAX_STRING) -> Any:
    """Convert SDK objects (pydantic models, dataclasses, containers) to JSON data.

    Long strings are truncated so transcripts stay readable; unknown objects
    become their ``repr``.
    """
    dump = getattr(value, "model_dump", None)
    if callable(dump) and not isinstance(value, type):
        try:
            return jsonable(dump(mode="json"), limit=limit)
        except Exception:
            return repr(value)[:2000]
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return {
            f.name: jsonable(getattr(value, f.name), limit=limit)
            for f in dataclasses.fields(value)
        }
    if isinstance(value, Mapping):
        return {str(k): jsonable(v, limit=limit) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [jsonable(v, limit=limit) for v in value]
    if isinstance(value, str):
        return value if len(value) <= limit else value[:limit] + "...[truncated]"
    if isinstance(value, (int, float, bool)) or value is None:
        return value
    return repr(value)[:2000]


class TranscriptWriter:
    """Append JSON records to a run's ``transcript.jsonl`` (thread-safe).

    The file is truncated on open, and each record is flushed as it is written,
    so the transcript stays readable while the run is in progress and after a
    crash. Writes and ``close`` are serialized, so any thread may write.
    """

    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self._file = path.open("w", encoding="utf-8")
        self._lock = threading.Lock()

    def write(self, record_type: str, data: Any = None, **fields: Any) -> None:
        """Write one record ``{"type": ..., **fields, "data": ...}``."""
        record: dict[str, Any] = {"type": record_type, **fields}
        if data is not None:
            record["data"] = jsonable(data)
        line = json.dumps(record, ensure_ascii=False, default=str)
        with self._lock:
            self._file.write(line + "\n")
            self._file.flush()

    def close(self) -> None:
        with self._lock:
            self._file.close()


def add_usage(totals: dict[str, int], value: Any) -> None:
    """Add every integer field of each ``usage`` mapping found in ``value`` to ``totals``.

    Agents report usage in different shapes (``input_tokens``,
    ``inputTokens``, nested totals); summing whatever integer counters appear
    keeps the record agent-neutral. Key names are kept as reported.
    """
    if isinstance(value, Mapping):
        for key, item in value.items():
            if key == "usage" and isinstance(item, Mapping):
                for name, count in item.items():
                    if isinstance(count, int) and not isinstance(count, bool):
                        totals[name] = totals.get(name, 0) + count
            else:
                add_usage(totals, item)
    elif isinstance(value, list):
        for item in value:
            add_usage(totals, item)


async def converse(turn: Callable[[str], Awaitable[bool]], message: str) -> None:
    """Send ``message`` and keep the session going while responses are lost.

    ``turn`` sends one user message and waits for the whole response; it
    returns whether the response's stream dropped before the agent was done.
    Then the session continues with :data:`RECONNECT_MESSAGE`, at most
    :data:`MAX_RECONNECTS` times.
    """
    for reconnect in range(MAX_RECONNECTS + 1):
        if not await turn(message):
            return
        if reconnect < MAX_RECONNECTS:
            logger.warning(
                "the stream dropped for good; continuing the session (%d of %d)",
                reconnect + 1,
                MAX_RECONNECTS,
            )
        message = RECONNECT_MESSAGE


class SessionRecorder(Protocol):
    """What :func:`recorded_session` needs of an adapter's recorder."""

    #: A failure the agent reported (an error result), as opposed to raising.
    error: str | None

    def stats(self) -> dict[str, Any]: ...

    def close(self) -> None: ...


def recorded_session(
    *,
    backend: str,
    toolkit: Toolkit,
    recorder: SessionRecorder,
    transcript_path: Path,
    run: Callable[[], None],
    **stats: Any,
) -> PlannerResult:
    """Run one agent session and report it the way every backend does.

    ``run`` drives the agent; an exception it raises is the session's error,
    not the caller's, so the runner still judges the artifact. The transcript
    is closed either way. ``stats`` are backend settings worth recording.
    """
    started = time.perf_counter()
    error: str | None = None
    try:
        run()
    except Exception as exc:
        logger.exception("%s session failed", backend)
        error = f"{type(exc).__name__}: {exc}"
    finally:
        recorder.close()
    return PlannerResult(
        finish_result=toolkit.finish_result,
        transcript_path=str(transcript_path),
        stats={
            "backend": backend,
            "elapsed_s": round(time.perf_counter() - started, 1),
            **stats,
            **recorder.stats(),
        },
        error=error or recorder.error,
    )


def until_gate(turn: Callable[[str], None], message: str, toolkit: Toolkit) -> None:
    """Run turns until the gate lets the agent stop, for agents without hooks.

    ``turn`` sends one message and waits for the agent's whole turn. After it,
    :meth:`Toolkit.before_stop` judges the artifact and returns the message
    that sends the agent back, or ``None``.
    """
    next_message: str | None = message
    while next_message is not None:
        turn(next_message)
        next_message = toolkit.before_stop()
