"""Running a figure task for the dashboard.

A task is one pack plus the thread that drives it. The dashboard's event loop
never blocks: the pipeline runs on a worker thread because it is synchronous
from end to end (Playwright, file writes, agent sessions with their own event
loops), and the sink appends every event to the pack's ``events.jsonl`` before
live viewers see it.

The dashboard is not a terminal, so the spec session asks no clarifying
questions: ``AgentOptions.asker`` stays ``None`` and the report records that
nobody was asked (``figure.intent``). Asking is a terminal feature.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from paperharness.canvas.render import open_renderer
from paperharness.figure import pipeline
from paperharness.figure.pipeline import AgentOptions
from paperharness.pack import FigureOptions, Pack, new_pack_dir
from paperharness.session.control import RunControl, RunStopped
from paperharness.session.events import EVENTS_NAME, EventSink
from paperharness.utils.config import get_font_set_name, load_config, packs_dir
from paperharness.utils.logging import get_logger

logger = get_logger("dashboard.runner")


@dataclass
class Task:
    """One task the dashboard started, from upload to delivery."""

    id: str
    input_path: Path
    sketch_path: Path | None
    options: FigureOptions
    stop_after_spec: bool
    #: Which planner runs the sessions; the dashboard uses the default, and
    #: tests (and offline demos) use the scripted one.
    agent: AgentOptions = field(default_factory=lambda: default_agent())
    #: Set once the pack exists; events live in the pack from then on.
    pack: Pack | None = None
    sink: EventSink | None = None
    control: RunControl = field(default_factory=RunControl)
    status: str = "queued"
    error: str | None = None
    thread: threading.Thread | None = None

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
            "error": self.error,
            "pack": self.pack.root.name if self.pack else None,
            "cost_usd": round(cost, 2) if sessions else None,
            "started": self.pack.meta["created_at"] if self.pack else None,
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
        root = new_pack_dir(packs_dir(), task.input_path.stem)
        task.pack = pipeline.create_pack(
            task.input_path,
            options=options,
            sketch=task.sketch_path,
            root=root,
        )
        task.sink = EventSink(task.pack.state_dir / EVENTS_NAME)
        sink = task.sink

        def note(event_type: str, data: Any = None, **fields: Any) -> None:
            sink(event_type, data, **fields)

        task.status = "running"
        note("stage", {"stage": "pack", "done": True, "pack": task.pack.root.name})
        with open_renderer() as renderer:
            pipeline.run(
                task.pack,
                task.agent,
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
