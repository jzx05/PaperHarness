"""Stage events shared by the figure, edit, and poster pipelines.

A stage is a long step a front end can show; :func:`enter` and :func:`leave`
are the only two events a stage has, so every pipeline says it the same way.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

Emit = Callable[[str, Any], None]


def enter(events: Emit | None, stage: str) -> None:
    """Announce that ``stage`` started."""
    if events is not None:
        events("stage", {"stage": stage})


def leave(events: Emit | None, stage: str) -> None:
    """Announce that ``stage`` finished."""
    if events is not None:
        events("stage", {"stage": stage, "done": True})
