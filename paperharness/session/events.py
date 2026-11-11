"""The run's event stream: one JSON line per event, replayed and followed live.

A run produces events from several threads: tool calls run on worker threads,
the planner's message stream arrives on its own event loop, and the pipeline
emits stage boundaries on the thread that called it. :class:`EventSink`
serializes them all behind one lock, appends each to
``.paperharness/events.jsonl``, and hands it to every subscriber.

The file is the durable part and the reason it exists: ``seq`` is monotonic
per run, so a dashboard reconnecting with ``Last-Event-ID`` replays exactly
what it missed, a refreshed page rebuilds a finished run's history, and a
dashboard restarted mid-run still has the whole story on disk. Live
subscribers are best effort; the file is the record.

Event types, by producer:

* ``stage``    the pipeline: a stage started or ended, and why it ended;
* ``log``      the harness: one line of what it is doing;
* ``message``  the planner: the agent's text, and its reasoning when reported;
* ``tool``     the toolkit: one tool call, its arguments' shape, and its outcome;
* ``revision`` the toolkit: a measured revision, with the render to show;
* ``gate``     the toolkit: the verdict of one revision;
* ``session``  the runner: a session ended, with its claim and the gate's;
* ``result``   the pipeline: the run delivered, and how it ended;
* ``stopped``  the pipeline: the user stopped the run.
"""

from __future__ import annotations

import itertools
import json
import threading
import time
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

from paperharness.utils.logging import get_logger

logger = get_logger("events")

#: Name of the event log inside a pack's ``.paperharness/``.
EVENTS_NAME = "events.jsonl"

#: A subscriber: called with each event, ``{"seq", "time", "type", ...}``.
Subscriber = Callable[[dict[str, Any]], None]


class EventSink:
    """Append events to a pack's event log and fan them out to subscribers.

    One sink belongs to one run. ``__call__`` is the whole interface the
    pipeline, toolkits, and planners use, so a sink can be passed where an
    ``emit`` callable is expected and dropped where eventing is unwanted.
    """

    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._subscribers: list[Subscriber] = []
        self._seq = itertools.count(_count(path) + 1)

    def __call__(self, event_type: str, data: Any = None, **fields: Any) -> None:
        """Record one event.

        ``data`` is the payload; extra keyword fields sit beside it, for
        values every event of a type carries (a revision number, an index).
        """
        event: dict[str, Any] = {
            "seq": next(self._seq),
            "time": round(time.time(), 3),
            "type": event_type,
            **fields,
        }
        if data is not None:
            event["data"] = data
        line = json.dumps(event, ensure_ascii=False, default=str)
        with self._lock:
            with self.path.open("a", encoding="utf-8") as file:
                file.write(line + "\n")
            subscribers = list(self._subscribers)
        for subscriber in subscribers:
            try:
                subscriber(event)
            except Exception:
                # A broken viewer must never end the run it is watching.
                logger.exception("event subscriber failed on %s", event_type)

    def subscribe(self, subscriber: Subscriber) -> Callable[[], None]:
        """Follow live events from now on; returns an unsubscribe callable."""
        with self._lock:
            self._subscribers.append(subscriber)

        def unsubscribe() -> None:
            with self._lock:
                if subscriber in self._subscribers:
                    self._subscribers.remove(subscriber)

        return unsubscribe


def read_events(path: Path, *, after: int = 0) -> Iterator[dict[str, Any]]:
    """Replay the events with ``seq`` greater than ``after``.

    A line that does not parse (a half-written tail from a killed process) is
    skipped rather than failing the replay.
    """
    if not path.is_file():
        return
    with path.open(encoding="utf-8") as file:
        for line in file:
            line = line.strip()
            if not line:
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(event, dict) and event.get("seq", 0) > after:
                yield event


def _count(path: Path) -> int:
    """Highest ``seq`` already in the file, so a resumed run keeps counting up."""
    highest = 0
    for event in read_events(path):
        highest = max(highest, int(event.get("seq", 0)))
    return highest
