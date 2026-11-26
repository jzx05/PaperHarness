"""Stage events: enter and leave, and a missing sink."""

from __future__ import annotations

from figo.session.events import enter, leave


def test_stage_events_carry_the_name_and_done() -> None:
    seen: list[tuple[str, dict]] = []
    emit = lambda kind, data: seen.append((kind, data))  # noqa: E731

    enter(emit, "spec")
    leave(emit, "spec")

    assert seen == [
        ("stage", {"stage": "spec"}),
        ("stage", {"stage": "spec", "done": True}),
    ]


def test_no_events_means_no_calls() -> None:
    enter(None, "spec")
    leave(None, "spec")
