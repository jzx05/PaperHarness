"""The relay between pi and the page.

One reader thread takes pi's records in order and turns them into items the
page understands, each ``{"seq": n, "kind": ..., ...}``:

- ``event``: a session event, passed through as ``record`` (assistant text,
  tool calls, turns; pi's ``docs/json.md``);
- ``note``: a figo note (``entry_appended`` with ``customType`` "figo-note"),
  its data flattened in;
- ``dialog`` / ``dialog_closed``: a dialog the extension opened (``select``,
  ``confirm``, ``input``, ``editor``), and when it is answered or dropped;
- ``status``: a status line by key; ``notify``: a notification;
- ``pi``: pi stopped or (re)started.

A figo question reaches pi as notes followed by a dialog: a note with the
question's body (``markdown``) and, for a question with pictures, a note
titled "Candidates" or "Picture" with their paths; then the dialog itself,
whose title is only the question's first paragraph (pi/figo/ui.ts,
``dialog``). The relay holds those notes and gives them to the next dialog
as its ``question``, so the page draws a picture question with its pictures.

Thread safety: the reader thread and the server's request threads share the
open dialog, the pending question, the history, and the subscribers; one
lock guards them all.
"""

from __future__ import annotations

import itertools
import queue
import re
import threading
from collections import deque
from typing import Any

from figo.web.rpc import PiProcess

#: The extension's note type (pi/figo/ui.ts, ``NOTE``).
NOTE = "figo-note"
#: Titles of the note the extension writes with a question's pictures.
PICTURE_NOTES = ("Candidates", "Picture")
DIALOGS = ("select", "confirm", "input", "editor")
#: The extension's status key while a figo task runs (pi/figo/task.ts).
RUN_STATUS = "figo-run"


#: Streaming increments a page shows live but never needs again: the
#: ``message_end`` and ``tool_execution_end`` that follow hold the whole
#: content, and the deltas would push older notes out of the bounded history.
DELTAS = frozenset({"message_update", "tool_execution_update"})
#: Terminal color codes: the extension styles its status for pi's footer.
ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


def _plain(text: str | None) -> str | None:
    return None if text is None else ANSI.sub("", text)


class DialogGone(Exception):
    """The dialog was already answered, or pi dropped it."""


class Relay:
    def __init__(self, pi: PiProcess, history: int = 500) -> None:
        self.pi = pi
        self._lock = threading.Lock()
        self._seq = itertools.count(1)
        self._history: deque[dict] = deque(maxlen=history)
        self._subscribers: list[queue.Queue[dict]] = []
        self._dialog: dict | None = None
        self._question: dict | None = None
        self._status: dict[str, str] = {}
        self._streaming = False
        self._stopping = False
        self._reader: threading.Thread | None = None
        self._commands = itertools.count(1)

    # -- life -------------------------------------------------------------

    def start(self) -> None:
        self.pi.start()
        self._reader = threading.Thread(target=self._read, name="pi-relay", daemon=True)
        self._reader.start()

    def stop(self) -> None:
        self._stopping = True
        self.pi.stop()
        if self._reader is not None:
            self._reader.join(5)

    def _read(self) -> None:
        # pi gets one restart: a second exit in a row means something is wrong
        # with pi itself, and the page says so rather than looping.
        restarts = 1
        while True:
            for record in self.pi.records():
                self._take(record)
                restarts = 1
            if self._stopping:
                return
            with self._lock:
                self._dialog = None
                self._question = None
                self._streaming = False
                self._status.clear()
            self._publish({"kind": "pi", "state": "stopped"})
            if restarts == 0:
                return
            restarts -= 1
            self.pi.stop()
            self.pi.start()
            self._publish({"kind": "pi", "state": "running"})

    # -- pi to page -------------------------------------------------------

    def _take(self, record: dict) -> None:
        kind = record.get("type")
        if kind == "entry_appended":
            entry = record.get("entry") or {}
            if entry.get("customType") == NOTE:
                self._note(entry.get("data") or {})
            return
        if kind == "extension_ui_request":
            self._ui(record)
            return
        if kind == "response":
            return
        if kind == "agent_start":
            self._streaming = True
        elif kind == "agent_settled":
            self._streaming = False
        self._publish({"kind": "event", "record": record}, keep=kind not in DELTAS)

    def _note(self, data: dict) -> None:
        with self._lock:
            if data.get("images") and data.get("title") in PICTURE_NOTES:
                self._pending()["images"] = list(data["images"])
            elif data.get("markdown"):
                pending = self._pending()
                pending["title"] = data.get("title", "")
                pending["markdown"] = data["markdown"]
        self._publish({"kind": "note", **data})

    def _pending(self) -> dict:
        if self._question is None:
            self._question = {"title": "", "markdown": "", "images": []}
        return self._question

    def _ui(self, record: dict) -> None:
        method = record.get("method")
        if method in DIALOGS:
            with self._lock:
                dialog = {
                    "id": record["id"],
                    "method": method,
                    "title": record.get("title", ""),
                    "message": record.get("message", ""),
                    "options": list(record.get("options") or []),
                    "placeholder": record.get("placeholder", ""),
                    "prefill": record.get("prefill", ""),
                    "question": self._question,
                }
                self._question = None
                self._dialog = dialog
            self._publish({"kind": "dialog", **dialog})
        elif method == "setStatus":
            key = record.get("statusKey", "")
            text = _plain(record.get("statusText"))
            with self._lock:
                if text is None:
                    self._status.pop(key, None)
                else:
                    self._status[key] = text
            self._publish({"kind": "status", "key": key, "text": text})
        elif method == "notify":
            self._publish({"kind": "notify", "message": record.get("message", ""),
                           "level": record.get("notifyType", "info")})  # fmt: skip
        elif method == "setWidget":
            self._publish({"kind": "widget", "key": record.get("widgetKey", ""),
                           "lines": [_plain(line) for line in lines]
                                    if isinstance(lines := record.get("widgetLines"), list)
                                    else None})  # fmt: skip

    # -- fan-out ----------------------------------------------------------

    def _publish(self, item: dict, keep: bool = True) -> None:
        """Send ``item`` to every page; ``keep`` also adds it to the history a
        page draws itself from when it (re)connects."""
        with self._lock:
            item = {"seq": next(self._seq), **item}
            if keep:
                self._history.append(item)
            subscribers = list(self._subscribers)
        for subscriber in subscribers:
            subscriber.put(item)

    def subscribe(self) -> queue.Queue[dict]:
        subscriber: queue.Queue[dict] = queue.Queue()
        with self._lock:
            self._subscribers.append(subscriber)
        return subscriber

    def unsubscribe(self, subscriber: queue.Queue[dict]) -> None:
        with self._lock:
            if subscriber in self._subscribers:
                self._subscribers.remove(subscriber)

    def state(self) -> dict[str, Any]:
        """What a page needs to draw itself from nothing."""
        with self._lock:
            return {
                "dialog": self._dialog,
                "history": list(self._history),
                "busy": self._streaming or RUN_STATUS in self._status,
                "status": dict(self._status),
                "pi": "running" if self.pi.alive else "stopped",
            }

    # -- page to pi -------------------------------------------------------

    def _send(self, record: dict) -> None:
        self.pi.send({"id": f"web-{next(self._commands)}", **record})

    def prompt(self, text: str) -> None:
        """A message or a slash command. While the agent streams it is queued
        as a steer: pi refuses a bare prompt then (pi's ``rpc-commands.md``)."""
        record: dict[str, Any] = {"type": "prompt", "message": text}
        if self._streaming:
            record["streamingBehavior"] = "steer"
        self._send(record)

    def abort(self) -> None:
        self._send({"type": "abort"})

    def answer(
        self,
        dialog_id: str,
        value: str | None = None,
        confirmed: bool | None = None,
        cancelled: bool = False,
    ) -> None:
        """Answer the open dialog, once.

        Raises:
            DialogGone: If ``dialog_id`` is not the open dialog.
        """
        with self._lock:
            if self._dialog is None or self._dialog["id"] != dialog_id:
                raise DialogGone(dialog_id)
            self._dialog = None
        response: dict[str, Any] = {"type": "extension_ui_response", "id": dialog_id}
        if cancelled:
            response["cancelled"] = True
        elif confirmed is not None:
            response["confirmed"] = confirmed
        else:
            response["value"] = value
        self.pi.send(response)
        self._publish({"kind": "dialog_closed", "id": dialog_id})
