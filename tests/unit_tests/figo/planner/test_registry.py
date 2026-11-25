"""The planner seam and the shared session helpers."""

from __future__ import annotations

from pathlib import Path

from figo.planner.base import build_planner
from figo.planner.helpers import jsonable
from figo.planner.pi import PiPlanner
from figo.tools.toolkit import MAX_GATE_REFUSALS
from tests.unit_tests.helpers import GOOD


def test_the_planner_is_pi(tmp_path: Path) -> None:
    planner = build_planner(cwd=tmp_path, run_dir=tmp_path, phase="spec")
    assert isinstance(planner, PiPlanner)
    assert planner._phase == "spec"
    assert planner._transcript_path == tmp_path / "transcript.jsonl"


def test_transcripts_hold_plain_json() -> None:
    assert jsonable({"a": (1, "x" * 5)}, limit=3) == {"a": [1, "xxx...[truncated]"]}


def test_an_agent_that_keeps_stopping_is_sent_back_until_the_limit(
    figure_toolkit,
) -> None:
    toolkit = figure_toolkit(GOOD.replace('x="390"', 'x="100"'), spec=True)
    # What pi's settle hook does each time the agent would stop.
    messages = []
    while (message := toolkit.before_stop()) is not None:
        messages.append(message)
    assert len(messages) == MAX_GATE_REFUSALS
    assert all("node-a and node-b overlap" in m for m in messages)
