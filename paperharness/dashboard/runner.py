"""Running a figure task for the dashboard.

A task is one pack plus the thread that drives it. The dashboard's event loop
never blocks: the pipeline runs on a worker thread because it is synchronous
from end to end (Playwright, file writes, agent sessions with their own event
loops), and the sink appends every event to the pack's ``events.jsonl`` before
live viewers see it.

The dashboard is not a terminal, so the spec session asks no clarifying
questions: ``AgentOptions.asker`` stays ``None`` and the report records that
nobody was asked (``figure.intent``). The blueprint is chosen in the browser
instead: :class:`PageAsker` posts the choice as a ``question`` event and
waits until the page answers it (``POST /api/tasks/<id>/answer``).
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from paperharness.canvas.render import open_renderer
from paperharness.figure import pipeline
from paperharness.figure.intent import Answer, Brief, Question
from paperharness.figure.pipeline import AgentOptions
from paperharness.pack import FigureOptions, Pack
from paperharness.session.control import RunControl, RunStopped
from paperharness.session.events import EVENTS_NAME, EventSink
from paperharness.sources.arxiv import ArxivId
from paperharness.utils.config import get_font_set_name, load_config
from paperharness.utils.logging import get_logger

logger = get_logger("dashboard.runner")


#: Seconds a pending question waits between looks at the stop flag.
POLL_S = 0.5


class PageAsker:
    """Put a question to the dashboard page and wait for its answer.

    The pipeline's worker thread blocks in :meth:`ask`; the server thread
    calls :meth:`answer`. Stopping the task ends the wait with ``RunStopped``.
    """

    def __init__(self, control: RunControl, emit: Callable[..., None]) -> None:
        self._control = control
        #: The task's event sink: the page learns of the question from it.
        self._emit = emit
        self._lock = threading.Lock()
        self._answered = threading.Event()
        self.pending: Question | None = None
        self._reply: Answer | None = None

    def ask(self, question: Question, *, accepted: Brief) -> Answer:
        with self._lock:
            self.pending, self._reply = question, None
            self._answered.clear()
        self._emit("question", question.model_dump())
        while not self._answered.wait(POLL_S):
            self._control.raise_if_stopped()
        with self._lock:
            reply, self.pending = self._reply, None
        assert reply is not None
        self._emit("answer", {"id": question.id, "answer": reply.answer})
        return reply

    def answer(self, question_id: str, *, option: int | None, text: str) -> str | None:
        """Answer the pending question; returns why it was refused, if it was."""
        with self._lock:
            question = self.pending
            if question is None or question.id != question_id:
                return "no such question is waiting"
            if option is not None:
                if not 0 <= option < len(question.options):
                    return f"option {option} is not one of {len(question.options)}"
                self._reply = Answer(
                    question.id, question.options[option], option=option
                )
            elif text.strip():
                self._reply = Answer(question.id, text.strip())
            else:
                return "give an option or some text"
            self._answered.set()
        return None


@dataclass
class Task:
    """One task the dashboard started, from upload to delivery."""

    id: str
    #: The paper: an uploaded file, or an arXiv ID or URL as the user typed it.
    source: str | Path
    sketch_path: Path | None
    options: FigureOptions
    stop_after_spec: bool
    #: Uploaded style reference images (``create_pack(references=...)``).
    references: tuple[Path, ...] = ()
    #: Which planner runs the sessions; the dashboard uses the default, and
    #: tests (and offline demos) use the scripted one.
    agent: AgentOptions = field(default_factory=lambda: default_agent())
    #: Set once the pack exists; events live in the pack from then on.
    pack: Pack | None = None
    sink: EventSink | None = None
    control: RunControl = field(default_factory=RunControl)
    #: Picks the blueprint on the page; created with the task.
    chooser: PageAsker | None = None
    status: str = "queued"
    #: What the worker is doing before the pack, and its event log, exist: the
    #: download of an arXiv paper alone can take a minute.
    phase: str = ""
    error: str | None = None
    thread: threading.Thread | None = None

    @property
    def label(self) -> str:
        """The paper as a short name for logs."""
        return self.source.name if isinstance(self.source, Path) else str(self.source)

    @property
    def events_path(self) -> Path | None:
        return self.pack.state_dir / EVENTS_NAME if self.pack else None

    def summary(self) -> dict[str, Any]:
        """What the task list shows; the pack adds detail once it exists."""
        result = (self.pack.meta["result"] if self.pack else None) or {}
        sessions = (self.pack.meta["sessions"] if self.pack else []) or []
        cost = sum(item.get("cost_usd") or 0 for item in sessions)
        return {
            "id": self.id,
            "status": self.status,
            "phase": self.phase,
            "error": self.error,
            "pack": self.pack.root.name if self.pack else None,
            "cost_usd": round(cost, 2) if sessions else None,
            "started": self.pack.meta["created_at"] if self.pack else None,
            "question": self.chooser.pending.model_dump()
            if self.chooser is not None and self.chooser.pending is not None
            else None,
            "result": {
                "status": result.get("status"),
                "gate_passed": (result.get("verdict") or {}).get("passed"),
                "exports": result.get("exports"),
            }
            if result
            else None,
        }


def default_agent() -> AgentOptions:
    """The agent a dashboard task runs with: the product's default backend.

    A function rather than a literal so an offline test can substitute the
    scripted planner without touching the server.
    """
    return AgentOptions()


def start_task(task: Task) -> None:
    """Run the task on a worker thread; the caller keeps the ``Task`` to watch it."""
    task.thread = threading.Thread(
        target=_run, args=(task,), name=f"task-{task.id}", daemon=True
    )
    task.thread.start()


def _run(task: Task) -> None:
    """The worker: create the pack, then run it to delivery under the event sink."""
    try:
        config = load_config()
        options = FigureOptions(
            **{
                **task.options.__dict__,
                "font": task.options.font or get_font_set_name(config),
            }
        )
        task.phase = (
            f"Fetching {task.source} from arXiv and reading it"
            if not isinstance(task.source, Path) and ArxivId.parse(task.source)
            else "Reading the paper"
        )
        # Named after the paper's title, as the command line does.
        task.pack = pipeline.create_pack(
            task.source,
            options=options,
            sketch=task.sketch_path,
            references=[str(path) for path in task.references],
        )
        task.phase = ""
        task.sink = EventSink(task.pack.state_dir / EVENTS_NAME)
        sink = task.sink

        def note(event_type: str, data: Any = None, **fields: Any) -> None:
            sink(event_type, data, **fields)

        task.status = "running"
        note("stage", {"stage": "pack", "done": True, "pack": task.pack.root.name})
        task.chooser = PageAsker(task.control, note)
        agent = replace(task.agent, chooser=task.agent.chooser or task.chooser)
        with open_renderer() as renderer:
            pipeline.run(
                task.pack,
                agent,
                renderer=renderer,
                stop_after_spec=task.stop_after_spec,
                events=note,
                control=task.control,
            )
        task.status = task.pack.status
        note("status", {"status": task.status})
    except RunStopped:
        # The pack keeps what it reached; the viewer says why it ended.
        task.status = "stopped"
        _note(task, "stopped", {"stage": "run"})
    except Exception as exc:
        logger.exception("task %s failed", task.id)
        task.status = "failed"
        task.error = f"{type(exc).__name__}: {exc}"
        _note(task, "failed", {"error": task.error})
    finally:
        logger.info("task %s ended: %s", task.id, task.status)


def _note(task: Task, event_type: str, data: dict[str, Any]) -> None:
    """Record an event with the task's sink when one exists (failures before the pack do not)."""
    if task.sink is not None:
        task.sink(event_type, data)
