"""Planner registry and the shared session helpers."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from figo.planner.base import build_planner
from figo.planner.helpers import jsonable
from figo.planner.registry import PLANNERS, resolve_planner_class
from figo.tools.toolkit import MAX_GATE_REFUSALS
from tests.unit_tests.helpers import GOOD


def test_the_planners_resolve() -> None:
    assert set(PLANNERS) == {"pi", "scripted"}
    for name in PLANNERS:
        assert hasattr(resolve_planner_class(name), "from_context")
    with pytest.raises(ValueError, match="unknown planner"):
        resolve_planner_class("nope")


def test_the_scripted_planner_replays_one_phase(tmp_path: Path) -> None:
    script = tmp_path / "script.json"
    script.write_text(
        json.dumps({"spec": [{"tool": "list_dir"}], "draw": []}), encoding="utf-8"
    )
    planner = build_planner(
        "scripted", cwd=tmp_path, run_dir=tmp_path, phase="spec", script=script
    )
    assert len(planner._steps) == 1
    script.write_text(json.dumps([{"tool": "list_dir"}]), encoding="utf-8")
    with pytest.raises(ValueError, match="each phase"):
        build_planner("scripted", cwd=tmp_path, run_dir=tmp_path, script=script)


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
