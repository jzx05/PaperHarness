"""Session transcripts and run recording."""

from __future__ import annotations

from figo.planner.transcript import jsonable


def test_transcripts_hold_plain_json() -> None:
    assert jsonable({"a": (1, "x" * 5)}, limit=3) == {"a": [1, "xxx...[truncated]"]}

