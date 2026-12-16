"""Stage events: the plan, enter and leave, and a missing sink."""

from __future__ import annotations

import ast
from pathlib import Path

import figo
from figo.session.events import enter, leave, plan


def test_stage_events_carry_the_name_and_done() -> None:
    seen: list[tuple[str, dict]] = []
    emit = lambda kind, data: seen.append((kind, data))  # noqa: E731

    enter(emit, "spec")
    leave(emit, "spec")

    assert seen == [
        ("stage", {"stage": "spec"}),
        ("stage", {"stage": "spec", "done": True}),
    ]


def test_the_plan_lists_the_stages_in_order_and_those_done() -> None:
    seen: list[tuple[str, dict]] = []
    plan(
        lambda kind, data: seen.append((kind, data)),
        ["a", "b", "c"],
        done={"c", "a", "x"},
    )

    # Done stages keep the plan's order; a name outside the plan is dropped.
    assert seen == [("plan", {"stages": ["a", "b", "c"], "done": ["a", "c"]})]


def test_no_events_means_no_calls() -> None:
    plan(None, ["spec"])
    enter(None, "spec")
    leave(None, "spec")


def test_the_event_channel_is_defined_once() -> None:
    """Every pipeline names the same channel, so a front end gets one shape."""
    defined = [
        str(path.relative_to(Path(figo.__file__).parent))
        for path in Path(figo.__file__).parent.rglob("*.py")
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
        if isinstance(node, ast.Assign)
        and any(isinstance(t, ast.Name) and t.id == "Emit" for t in node.targets)
    ]
    assert defined == ["session/events.py"]
