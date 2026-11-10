"""Helpers shared by agent adapters: transcripts, JSON conversion, usage totals.

Adapters differ in how they launch an agent and read its events; they should
not differ in how runs are recorded. New adapters use these helpers so every
backend leaves the same kind of transcript in the run directory. The DeepSeek
Harness adapter uses them; the Claude Code and Codex adapters have their own
recorders that write records of the same shape.
"""

from __future__ import annotations

import dataclasses
import json
import threading
from collections.abc import Mapping
from pathlib import Path
from typing import Any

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
